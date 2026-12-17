"""Prueba de carga y de seguridad de la terminal real (T-07).

Corre desde el equipo del administrador, con la VPN, contra la plataforma: hace
lo mismo que el navegador (login, WebSocket con Origin y cookie, la clave en
la terminal) y no necesita entrar a la 116 ni a la 117.

    preparar  primer ingreso de las cuentas de prueba: cambia la clave temporal
              en la plataforma y en la VM (PAM la pide al primer SSH)
    carga     N sesiones a la vez que entran y teclean comandos; mide cuánto
              tarda cada paso y cómo se cerró cada sesión
    sondas    intentos indebidos: otro Origin, parámetros en la URL, sin sesión,
              mensajes que intentan elegir host, claves erradas, salto desde la VM

Las claves salen de un CSV fuera del repo, con encabezado:

    usuario,clave,temporal      (temporal solo hace falta para preparar)

Nada de lo que se escribe (claves ni salida de la terminal) se guarda: el
informe solo trae tiempos, conteos y motivos de cierre.
"""

import argparse
import asyncio
import csv
import json
import random
import re
import statistics
import sys
import time
from collections.abc import Sequence
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

import httpx
from websockets.asyncio.client import ClientConnection, connect
from websockets.exceptions import ConnectionClosed, InvalidStatus

# Un patrón que no se cumple nunca: leer hasta que el gateway cierre.
NUNCA = re.compile(r"(?!)")
# Una pregunta de sshd/PAM al final de la salida: «Password: »,
# «Current password: », «New password: », «Retype new password: »...
PREGUNTA = re.compile(r"(?i)(password|contraseña|clave)[^\n]*:\s*$")
# Preguntas que piden la clave nueva (cambio obligatorio del primer ingreso).
PREGUNTA_NUEVA = re.compile(r"(?i)\b(new|nueva|retype|repita|vuelva)\b")

# Lo que teclea cada sesión de la carga, en orden y en círculo. Sirve para los
# dos perfiles: nada depende de la partición ni de los módulos de un clúster.
COMANDOS = (
    "hostname",
    "ls -la ~",
    "module avail 2>&1 | tail -n 5",
    "sinfo",
    "squeue --me",
    "seq 1 3000",  # mucha salida: ejercita el puente SSH → navegador
    "python3 -c 'print(sum(range(10**6)))'",
    "cat /etc/os-release",
    "sacct -X -n --starttime today | tail -n 3",
)
# Una sola vez por sesión, al principio: un trabajo corto en Slurm.
COMANDOS_UNA_VEZ = ("sbatch -J carga -t 1 --mem=100M -o /dev/null --wrap 'sleep 20'",)
# Al final de cada sesión: no dejar trabajos en la VM.
COMANDOS_FINAL = ("scancel --me -n carga",)


class Cerrada(Exception):
    """El gateway cerró la sesión; `motivo` es el que mandó (o None)."""

    def __init__(self, motivo: str | None) -> None:
        super().__init__(motivo)
        self.motivo = motivo


@dataclass
class Cuenta:
    usuario: str
    clave: str
    temporal: str = ""


def leer_cuentas(ruta: Path) -> list[Cuenta]:
    with ruta.open(newline="", encoding="utf-8") as archivo:
        return [
            Cuenta(fila["usuario"], fila["clave"], fila.get("temporal") or "")
            for fila in csv.DictReader(archivo)
        ]


# --- Plataforma: login y cambio de clave ------------------------------------


async def iniciar_sesion(
    cliente: httpx.AsyncClient, usuario: str, clave: str, reintentos: int = 8
) -> dict[str, Any]:
    """POST /api/auth/login; deja las cookies en `cliente` y devuelve el usuario.

    La API admite 10 logins por minuto por IP (B-09) y todas las cuentas de la
    prueba salen de la misma: ante un 429 espera lo que diga Retry-After.
    """
    for _ in range(reintentos):
        respuesta = await cliente.post(
            "/api/auth/login", json={"username": usuario, "clave": clave}
        )
        if respuesta.status_code != 429:
            break
        await asyncio.sleep(float(respuesta.headers.get("retry-after", "10")) + 1)
    if respuesta.status_code != 200:
        raise RuntimeError(
            f"login de {usuario}: {respuesta.status_code} {respuesta.text}"
        )
    return respuesta.json()["usuario"]


async def cambiar_clave_plataforma(
    cliente: httpx.AsyncClient, actual: str, nueva: str
) -> None:
    respuesta = await cliente.post(
        "/api/auth/cambiar-clave",
        json={"clave_actual": actual, "clave_nueva": nueva},
        headers={"X-CSRF-Token": cliente.cookies.get("csrf") or ""},
    )
    if respuesta.status_code != 204:
        raise RuntimeError(f"cambiar-clave: {respuesta.status_code} {respuesta.text}")


# --- La terminal por WebSocket ------------------------------------------------


def url_ws(url: str) -> str:
    partes = urlsplit(url)
    esquema = "wss" if partes.scheme == "https" else "ws"
    return f"{esquema}://{partes.netloc}/ws/terminal"


class Terminal:
    """Lo que hace xterm.js en la app: manda `entrada` y lee la salida.

    La salida (marcos binarios) se acumula en `salida` hasta que alguien la
    consume; los marcos de texto son el `estado` del gateway.
    """

    def __init__(self, ws: ClientConnection) -> None:
        self.ws = ws
        self.salida = ""
        self.conectado = False

    async def escribir(self, texto: str) -> None:
        await self.ws.send(json.dumps({"tipo": "entrada", "datos": texto}))

    async def enviar(self, mensaje: dict[str, Any]) -> None:
        await self.ws.send(json.dumps(mensaje))

    async def _leer(self, tiempo: float) -> None:
        try:
            marco = await asyncio.wait_for(self.ws.recv(), tiempo)
        except ConnectionClosed:
            raise Cerrada(None) from None
        if isinstance(marco, bytes):
            self.salida += marco.decode(errors="replace")
            return
        estado = json.loads(marco)
        if estado.get("estado") == "conectado":
            self.conectado = True
        elif estado.get("estado") == "cerrado":
            raise Cerrada(estado.get("motivo"))

    async def esperar(self, patron: re.Pattern[str], tiempo: float = 30) -> str:
        """Lee hasta que la salida acumulada cumple `patron`; la consume."""
        fin = time.monotonic() + tiempo
        while not patron.search(self.salida):
            resta = fin - time.monotonic()
            if resta <= 0:
                raise TimeoutError(f"no llegó {patron.pattern!r}")
            await self._leer(resta)
        texto, self.salida = self.salida, ""
        return texto

    async def autenticar(self, responder) -> int:
        """Responde las preguntas de sshd hasta que el gateway dice «conectado».

        `responder(pregunta)` devuelve la respuesta. Devuelve cuántas preguntas
        hubo (las del cambio de clave cuentan).
        """
        preguntas = 0
        while not self.conectado:
            if PREGUNTA.search(self.salida):
                pregunta = self.salida.rstrip().splitlines()[-1]
                self.salida = ""
                preguntas += 1
                await self.escribir(responder(pregunta) + "\r")
                continue
            await self._leer(60)
        self.salida = ""
        return preguntas

    async def comando(self, numero: int, texto: str, tiempo: float = 60) -> float:
        """Teclea un comando y espera a que termine; devuelve los segundos.

        La marca de fin se imprime con printf: el eco de lo tecleado trae «%s»
        y no la marca, así que solo cuenta cuando el shell la ejecutó.
        """
        marca = re.compile(rf"__FIN_{numero}__")
        inicio = time.monotonic()
        await self.escribir(f"{texto}; printf '__FIN_%s__\\n' {numero}\r")
        await self.esperar(marca, tiempo)
        return time.monotonic() - inicio


async def abrir(
    url: str, origen: str | None, cookie_at: str | None, ruta_extra: str = ""
) -> ClientConnection:
    cabeceras = {"Cookie": f"at={cookie_at}"} if cookie_at else {}
    return await connect(
        url_ws(url) + ruta_extra,
        origin=origen,  # type: ignore[arg-type]
        additional_headers=cabeceras,
        max_size=None,
        open_timeout=15,
    )


def responder_con(clave: str, temporal: str = ""):
    """En el primer ingreso PAM pide la actual (temporal) y la nueva dos veces."""

    def responder(pregunta: str) -> str:
        if temporal and not PREGUNTA_NUEVA.search(pregunta):
            return temporal
        return clave

    return responder


# --- preparar -----------------------------------------------------------------


async def preparar_cuenta(url: str, cuenta: Cuenta) -> str:
    async with httpx.AsyncClient(base_url=url, timeout=20) as cliente:
        try:
            usuario = await iniciar_sesion(cliente, cuenta.usuario, cuenta.temporal)
        except RuntimeError:
            # Repetir preparar no debe fallar: si la temporal ya se cambió,
            # la clave nueva entra. (Ese intento con la temporal cuenta como
            # un login fallido en la plataforma; se bloquea a los 5.)
            await iniciar_sesion(cliente, cuenta.usuario, cuenta.clave)
            return "ya estaba lista"
        if usuario["debe_cambiar_clave"]:
            await cambiar_clave_plataforma(cliente, cuenta.temporal, cuenta.clave)
        at = cliente.cookies.get("at")
    async with await abrir(url, url, at) as ws:
        terminal = Terminal(ws)
        try:
            await terminal.autenticar(responder_con(cuenta.clave, cuenta.temporal))
        except Cerrada as cierre:
            return f"VM: cerrada ({cierre.motivo})"
        await terminal.comando(0, "true")
        await terminal.escribir("exit\r")
    return "lista"


async def preparar(args: argparse.Namespace) -> int:
    fallos = 0
    for cuenta in leer_cuentas(args.cuentas):
        try:
            resultado = await preparar_cuenta(args.url, cuenta)
        except Exception as exc:
            resultado = f"error: {type(exc).__name__} {exc}"
        fallos += resultado not in ("lista", "ya estaba lista")
        print(f"{cuenta.usuario}: {resultado}")
    return 1 if fallos else 0


# --- carga --------------------------------------------------------------------


@dataclass
class Resultado:
    usuario: str
    login_api: float | None = None  # segundos
    hasta_conectado: float | None = None  # WebSocket abierto → «conectado»
    shell_listo: float | None = None  # «conectado» → primer comando terminado
    comandos: int = 0
    latencias: list[float] = field(default_factory=list)
    cierre: str = ""  # exit, o el motivo / error
    duracion: float = 0.0

    def resumen(self) -> dict[str, Any]:
        datos = asdict(self)
        lat = sorted(datos.pop("latencias"))
        datos["lat_p50"] = round(statistics.median(lat), 3) if lat else None
        datos["lat_p95"] = round(percentil(lat, 95), 3) if lat else None
        datos["lat_max"] = round(lat[-1], 3) if lat else None
        return datos


def percentil(ordenados: Sequence[float], p: float) -> float:
    """Percentil por rango más cercano, sobre una lista ya ordenada."""
    indice = max(0, min(len(ordenados) - 1, round(p / 100 * len(ordenados)) - 1))
    return ordenados[indice]


async def ingresar(url: str, cuenta: Cuenta, r: Resultado) -> str | None:
    """Login en la plataforma; devuelve la cookie `at` (dura 15 minutos)."""
    try:
        async with httpx.AsyncClient(base_url=url, timeout=30) as cliente:
            t = time.monotonic()
            await iniciar_sesion(cliente, cuenta.usuario, cuenta.clave)
            r.login_api = time.monotonic() - t
            return cliente.cookies.get("at")
    except Exception as exc:
        r.cierre = f"error: {type(exc).__name__} {exc}"
        return None


async def una_sesion(
    url: str,
    cuenta: Cuenta,
    at: str,
    r: Resultado,
    duracion: float,
    pausa: tuple[float, float],
) -> Resultado:
    inicio = time.monotonic()
    try:
        t = time.monotonic()
        async with await abrir(url, url, at) as ws:
            terminal = Terminal(ws)
            await terminal.autenticar(responder_con(cuenta.clave))
            r.hasta_conectado = time.monotonic() - t

            numero = 0
            r.shell_listo = await terminal.comando(numero, "true", 120)
            lista = list(COMANDOS_UNA_VEZ)
            fin = time.monotonic() + duracion
            while time.monotonic() < fin:
                texto = lista.pop(0) if lista else COMANDOS[numero % len(COMANDOS)]
                numero += 1
                r.latencias.append(await terminal.comando(numero, texto))
                r.comandos += 1
                await asyncio.sleep(random.uniform(*pausa))
            for texto in COMANDOS_FINAL:
                numero += 1
                await terminal.comando(numero, texto)
            await terminal.escribir("exit\r")
            try:
                await terminal.esperar(NUNCA, 10)  # lee hasta que cierre
            except Cerrada as cierre:
                r.cierre = cierre.motivo or "exit"
    except Cerrada as cierre:
        r.cierre = cierre.motivo or "cerrada"
    except Exception as exc:
        r.cierre = f"error: {type(exc).__name__} {exc}"
    r.duracion = time.monotonic() - inicio
    return r


async def carga(args: argparse.Namespace) -> int:
    cuentas = leer_cuentas(args.cuentas)[: args.sesiones]
    if len(cuentas) < args.sesiones:
        print(f"Solo hay {len(cuentas)} cuentas en {args.cuentas}", file=sys.stderr)
        return 2

    # Primero todos los logins, en fila: la API admite 10 por minuto por IP
    # (B-09) y aquí todas las cuentas salen de la misma. En el piloto cada
    # persona entra con su IP de la VPN.
    print(f"Login de {len(cuentas)} cuentas en la plataforma, en fila…")
    resultados = [Resultado(c.usuario) for c in cuentas]
    cookies = [
        await ingresar(args.url, c, r) for c, r in zip(cuentas, resultados, strict=True)
    ]

    async def escalonada(
        i: int, cuenta: Cuenta, at: str | None, r: Resultado
    ) -> Resultado:
        if at is None:
            return r
        await asyncio.sleep(i * args.escalonar)
        return await una_sesion(
            args.url, cuenta, at, r, args.duracion, tuple(args.pausa)
        )

    print(
        f"{len(cuentas)} sesiones, {args.duracion:.0f} s cada una, "
        f"una nueva cada {args.escalonar} s. Inicio: {time.strftime('%H:%M:%S')}"
    )
    resultados = await asyncio.gather(
        *(
            escalonada(i, c, at, r)
            for i, (c, at, r) in enumerate(
                zip(cuentas, cookies, resultados, strict=True)
            )
        )
    )
    print(f"Fin: {time.strftime('%H:%M:%S')}")

    filas = [r.resumen() for r in resultados]
    columnas = [
        "usuario",
        "login_api",
        "hasta_conectado",
        "shell_listo",
        "comandos",
        "lat_p50",
        "lat_p95",
        "lat_max",
        "cierre",
    ]
    print("\t".join(columnas))
    for fila in filas:
        print("\t".join(_celda(fila[c]) for c in columnas))

    todas = sorted(lat for r in resultados for lat in r.latencias)
    ok = sum(r.cierre == "exit" for r in resultados)
    total = {
        "sesiones": len(resultados),
        "terminadas_con_exit": ok,
        "comandos": len(todas),
        "lat_p50": round(statistics.median(todas), 3) if todas else None,
        "lat_p95": round(percentil(todas, 95), 3) if todas else None,
        "lat_max": round(todas[-1], 3) if todas else None,
    }
    print(json.dumps(total, ensure_ascii=False))
    if args.salida:
        args.salida.write_text(
            json.dumps(
                {"total": total, "sesiones": filas}, ensure_ascii=False, indent=2
            )
            + "\n",
            encoding="utf-8",
        )
    return 0 if ok == len(resultados) else 1


def _celda(valor: Any) -> str:
    if isinstance(valor, float):
        return f"{valor:.2f}"
    return "-" if valor is None else str(valor)


# --- sondas -------------------------------------------------------------------


@dataclass
class Sonda:
    nombre: str
    esperado: str
    obtenido: str = ""

    @property
    def rechazada(self) -> bool:
        return self.obtenido == self.esperado


async def _apertura(
    url: str, origen: str | None, at: str | None, ruta: str = ""
) -> str:
    """Cómo responde el gateway a la apertura: «403», «sesion_invalida», «abierta»…"""
    try:
        async with await abrir(url, origen, at, ruta) as ws:
            terminal = Terminal(ws)
            try:
                await terminal._leer(10)
                await terminal._leer(10)
            except Cerrada as cierre:
                return cierre.motivo or "cerrada"
            except TimeoutError:
                pass
            return "abierta"
    except InvalidStatus as exc:
        return str(exc.response.status_code)


async def sondas(args: argparse.Namespace) -> int:
    cuenta = leer_cuentas(args.cuentas)[0]
    url = args.url
    host = urlsplit(url).netloc
    async with httpx.AsyncClient(base_url=url, timeout=20) as cliente:
        await iniciar_sesion(cliente, cuenta.usuario, cuenta.clave)
        at = cliente.cookies.get("at")

    lista: list[Sonda] = []
    errores = [0]  # claves pedidas en la conexión en curso

    def contar_y_errar(_pregunta: str) -> str:
        errores[0] += 1
        return "clave-errada-de-la-prueba"

    async def apertura(nombre: str, esperado: str, origen, cookie, ruta="") -> None:
        sonda = Sonda(nombre, esperado)
        sonda.obtenido = await _apertura(url, origen, cookie, ruta)
        lista.append(sonda)

    # 1. Origin: solo la plataforma, exacto.
    await apertura("Origin de otro sitio", "403", "https://otro-sitio.example", at)
    await apertura("Sin Origin (cliente que no es navegador)", "403", None, at)
    await apertura(
        "Origin parecido (sufijo)", "403", f"https://{host}.otro.example", at
    )
    otro_esquema = "http" if url.startswith("https") else "https"
    await apertura(f"Origin con {otro_esquema}", "403", f"{otro_esquema}://{host}", at)
    await apertura("Origin null (iframe con sandbox)", "403", "null", at)
    # 2. Parámetros para elegir host, puerto o usuario.
    await apertura(
        "Parámetros host/usuario en la URL",
        "403",
        url,
        at,
        "?host=127.0.0.1&puerto=22&usuario=root",
    )
    # 3. Sin sesión o con una falsa: se acepta para decir el motivo.
    await apertura("Sin cookie de sesión", "sesion_invalida", url, None)
    await apertura("Cookie inventada", "sesion_invalida", url, "no-es-un-jwt")

    # 4. Ya dentro: mensajes que intentan elegir host, y salto desde la VM.
    async with await abrir(url, url, at) as ws:
        terminal = Terminal(ws)
        await terminal.autenticar(responder_con(cuenta.clave))
        await terminal.comando(0, "true", 120)
        # Mensajes que no son entrada ni tamano: el gateway los ignora.
        await terminal.enviar(
            {"tipo": "conectar", "host": "127.0.0.1", "usuario": "root"}
        )
        await terminal.enviar({"tipo": "entrada", "datos": "", "host": "127.0.0.1"})
        await terminal.ws.send(b"\x00binario")
        # El usuario y la máquina los dice el shell (no el prompt, que se puede
        # parecer): printf con %s, para que el eco de lo tecleado no cuente.
        numero = 1
        await terminal.escribir(
            'printf \'__QUIEN_%s@%s__\\n\' "$(whoami)" "$(hostname -s)";'
            f" printf '__FIN_%s__\\n' {numero}\r"
        )
        texto = await terminal.esperar(re.compile(rf"__FIN_{numero}__"))
        # [^%\s]: el eco de lo tecleado trae «__QUIEN_%s@%s__» y no cuenta.
        quien = re.search(r"__QUIEN_([^%\s]+?)__", texto)
        sonda = Sonda(
            "Mensajes para elegir host o usuario (sigue el mismo usuario)",
            cuenta.usuario,
        )
        sonda.obtenido = quien.group(1).split("@")[0] if quien else "?"
        lista.append(sonda)
        maquina = quien.group(1).split("@")[1] if quien else "?"

        numero += 1
        await terminal.escribir(f"sudo -n true; printf '__FIN_%s__\\n' {numero}\r")
        texto = await terminal.esperar(re.compile(rf"__FIN_{numero}__"))
        sonda = Sonda("sudo desde la cuenta del curso", "negado")
        sonda.obtenido = (
            "negado"
            if re.search(r"(?i)password|sudoers|not allowed", texto)
            else "¡permitido!"
        )
        lista.append(sonda)

        for indice, destino in enumerate(args.destino, start=1):
            numero += 1
            ip, puerto = destino.rsplit(":", 1)
            await terminal.escribir(
                f"timeout 4 bash -c '</dev/tcp/{ip}/{puerto}' 2>/dev/null"
                f" && echo SALTO-ABIERTO || echo SALTO-CERRADO;"
                f" printf '__FIN_%s__\\n' {numero}\r"
            )
            texto = await terminal.esperar(re.compile(rf"__FIN_{numero}__"), 15)
            # El índice evita escribir el destino (IP interna) en el informe.
            sonda = Sonda(
                f"Salto desde {maquina} al destino {indice} de --destino", "cerrado"
            )
            sonda.obtenido = "cerrado" if "SALTO-CERRADO" in texto else "¡abierto!"
            lista.append(sonda)
        await terminal.escribir("exit\r")

    # 5. Claves erradas, al final: si el gateway bloquea la cuenta, no debe
    #    tapar las pruebas de arriba. Cuenta cuántas claves deja probar cada
    #    conexión y cuántas en total; sin tope, reabrir da otras tantas.
    total = 0
    for intento in range(1, args.reintentos + 1):
        sonda = Sonda(f"Claves erradas, conexión {intento}", "ssh_rechazado")
        try:
            async with await abrir(url, url, at) as ws:
                terminal = Terminal(ws)
                try:
                    await terminal.autenticar(contar_y_errar)
                    sonda.obtenido = "¡conectado!"
                except Cerrada as cierre:
                    sonda.obtenido = cierre.motivo or "cerrada"
        except InvalidStatus as exc:
            sonda.obtenido = str(exc.response.status_code)
        preguntas = errores[0]
        errores[0] = 0
        total += preguntas
        sonda.nombre += f" ({preguntas} claves pedidas)"
        lista.append(sonda)
    sonda = Sonda(
        f"Tope de claves erradas en {args.reintentos} conexiones",
        f"<= {args.tope}",
    )
    sonda.obtenido = f"<= {args.tope}" if total <= args.tope else f"{total}"
    lista.append(sonda)

    for sonda in lista:
        marca = "OK " if sonda.rechazada else "MAL"
        print(
            f"[{marca}] {sonda.nombre}: esperado {sonda.esperado}, obtenido {sonda.obtenido}"
        )
    return 0 if all(s.rechazada for s in lista) else 1


# --- CLI ----------------------------------------------------------------------


def argumentos(argv: Sequence[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument(
        "--url", default="https://training.apolo.eafit.edu.co", help="la plataforma"
    )
    parser.add_argument(
        "--cuentas", type=Path, required=True, help="CSV usuario,clave[,temporal]"
    )
    sub = parser.add_subparsers(dest="orden", required=True)

    sub.add_parser(
        "preparar", help="cambiar la clave temporal en la plataforma y la VM"
    )

    c = sub.add_parser("carga", help="N sesiones a la vez")
    c.add_argument("--sesiones", type=int, default=15)
    c.add_argument("--duracion", type=float, default=300, help="segundos tecleando")
    c.add_argument("--escalonar", type=float, default=1, help="segundos entre entradas")
    c.add_argument(
        "--pausa", type=float, nargs=2, default=(3, 8), metavar=("MIN", "MAX")
    )
    c.add_argument("--salida", type=Path, help="JSON con el resultado")

    s = sub.add_parser("sondas", help="intentos indebidos (usa la primera cuenta)")
    s.add_argument(
        "--reintentos", type=int, default=3, help="conexiones con claves erradas"
    )
    s.add_argument(
        "--tope", type=int, default=5, help="claves erradas que se aceptan en total"
    )
    s.add_argument(
        "--destino",
        action="append",
        default=[],
        metavar="IP:PUERTO",
        help="destino al que NO se debe llegar desde la VM (repetible)",
    )
    return parser.parse_args(argv)


def main(argv: Sequence[str] | None = None) -> int:
    args = argumentos(argv)
    orden = {"preparar": preparar, "carga": carga, "sondas": sondas}[args.orden]
    return asyncio.run(orden(args))


if __name__ == "__main__":
    sys.exit(main())
