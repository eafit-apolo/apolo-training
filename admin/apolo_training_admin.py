#!/usr/bin/env python3
"""apolo-training-admin: altas y bajas del curso en la VM de práctica y la plataforma.

Corre como root en la VM de práctica (116), con el Python 3.9 de Rocky 9, y solo
usa la biblioteca estándar. Se instala como /usr/sbin/apolo-training-admin.

  alta USUARIO --cluster apolo2|apolo3 --nombre "..." --correo ...
      Cuenta Unix con el grupo del clúster y una clave temporal vencida
      (chage -d 0), asociación de Slurm en curso-<cluster>, perfil, material
      del curso y usuario en la plataforma con la misma clave temporal. Si un
      paso falla, deshace los anteriores: no quedan cuentas a medias.

  baja USUARIO
      Vence la cuenta Unix, corta sus procesos y trabajos, quita la asociación
      de Slurm, desactiva al usuario en la plataforma y deja la marca para
      archivar el home a los 30 días. Se puede repetir: completa lo que falte.

  archivar
      Empaqueta y borra el home de las bajas con 30 días o más. Lo corre el
      timer diario apolo-training-admin-archivar.timer.

  reporte [--json | --enviar]
      El mejor estado de cada práctica de cada usuario del curso, con el
      verificador instalado y una sola consulta sacct -a de las cuentas
      curso-*. --json imprime el ReporteLabs de api/openapi.yaml y --enviar lo
      manda a POST /internal/labs, con reintentos si la plataforma no
      responde. Lo corre cada 5 minutos apolo-training-admin-labs.timer.

La configuración está en /etc/apolo-training/admin.conf (ver admin.conf.example)
y el token de servicio en /etc/apolo-training/token (root, 600).
"""

import argparse
import collections
import configparser
import datetime
import functools
import grp
import importlib.machinery
import importlib.util
import json
import os
import pwd
import re
import secrets
import select
import shlex
import shutil
import signal
import string
import struct
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

CONFIG = "/etc/apolo-training/admin.conf"
CLUSTERS = ("apolo2", "apolo3")
IDIOMAS = ("es", "en")
PATRON_USUARIO = re.compile(r"^[a-z_][a-z0-9_-]{0,31}$")  # el Username de la API
PATRON_CORREO = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
DIAS_ARCHIVO = 30
LARGO_CLAVE = 14
# Sin los caracteres que se confunden al dictar o copiar la clave: 0 O 1 l I
ALFABETO_CLAVE = "".join(
    c for c in string.ascii_letters + string.digits if c not in "0O1lI"
)
# Hosts a los que se permite hablar por http (sin TLS): solo pruebas locales
HOSTS_LOCALES = ("localhost", "127.0.0.1", "::1")
# sacctmgr no deja quitar una asociación con trabajos vivos; scancel tarda un
# poco en terminarlos, así que se reintenta.
INTENTOS_SACCTMGR = 10
ESPERA_SACCTMGR = 2

# --- reporte de prácticas (V-05) ---
# Las prácticas que el verificador revisa en archivos del home; conexion sale
# de lastlog y las demás de sacct (trabajos curso-<práctica>).
PRACTICAS_ARCHIVOS = {
    "terminal": "terminal/respuesta.txt",
    "archivos": "archivos/vuelta.txt",
}
PRACTICAS_SIN_TRABAJO = ("conexion", *PRACTICAS_ARCHIVOS)
CAMPOS_SACCT = (
    "JobID",
    "JobName",
    "User",
    "State",
    "AllocCPUS",
    "Elapsed",
    "TotalCPU",
    "Submit",
    "End",
)
PATRON_JOBID = re.compile(r"^[0-9]+(_[0-9]+)?$")  # el de RegistroLab
LARGO_DETALLE = 200
# sshd escribe la última entrada de cada UID en /var/log/lastlog: registros de
# 292 bytes (int32 de la fecha, terminal y host) en la posición uid * 292.
LASTLOG = "/var/log/lastlog"
FORMATO_LASTLOG = struct.Struct("=i32s256s")
# Segundos para revisar los archivos de un usuario antes de darlo por colgado.
ESPERA_ARCHIVOS = 20
# Registros por envío (maxItems de ReporteLabs).
POR_ENVIO = 5000
# Si la plataforma no responde: 4 intentos, esperando 15, 30 y 60 s. Con el
# timeout de 15 s son menos de 3 minutos, antes del siguiente disparo.
INTENTOS_ENVIO = 4
ESPERA_ENVIO = 15
ESTADOS_REINTENTO = (429, 502, 503, 504)

PREDETERMINADOS = {
    "url": "",  # https://<plataforma>/api, obligatorio para alta y baja
    "token": "/etc/apolo-training/token",
    "timeout": "15",
    "verificador": "/opt/ohpc/pub/apps/apolo-training/1.0",
    "perfiles": "/etc/apolo-training/usuarios",
    "bajas": "/var/lib/apolo-training/bajas",
    "archivo": "/var/lib/apolo-training/archivo",
}


class Error(Exception):
    """Error que se le muestra al administrador, sin traza."""


class ErrorAPI(Error):
    """La plataforma respondió con error o no respondió."""

    def __init__(self, estado, codigo, detalle):
        self.estado = estado  # código HTTP, o None si no hubo respuesta
        self.codigo = codigo
        texto = f"HTTP {estado}" if estado else "sin respuesta"
        super().__init__(f"plataforma: {texto} ({codigo}): {detalle}")


# --- salida ---------------------------------------------------------------


def paso(texto):
    print(f"· {texto}", flush=True)


def aviso(texto):
    print(f"  aviso: {texto}", file=sys.stderr, flush=True)


# --- configuración y validaciones -----------------------------------------


def leer_config(ruta):
    parser = configparser.ConfigParser(interpolation=None)
    if not parser.read(ruta, encoding="utf-8"):
        raise Error(f"no se pudo leer la configuración {ruta}")
    conf = dict(PREDETERMINADOS)
    if parser.has_section("admin"):
        conf.update(parser["admin"])
    return conf


def validar_url(conf):
    """La URL base de la API: https, o http solo hacia la propia máquina."""
    url = conf["url"].rstrip("/")
    partes = urllib.parse.urlsplit(url)
    if not url:
        raise Error("falta url en la configuración")
    if partes.scheme == "https" or (
        partes.scheme == "http" and partes.hostname in HOSTS_LOCALES
    ):
        return url
    raise Error(f"url debe ser https://…: {url}")


def leer_token(conf):
    """Token de servicio; se exige que solo root lo pueda leer."""
    ruta = conf["token"]
    try:
        info = os.stat(ruta)
    except FileNotFoundError:
        raise Error(f"falta el token de servicio {ruta}") from None
    if info.st_mode & 0o077:
        raise Error(f"{ruta} debe ser solo de root: chmod 600 {ruta}")
    with open(ruta, encoding="utf-8") as f:
        token = f.read().strip()
    if not token:
        raise Error(f"{ruta} está vacío")
    return token


def validar_usuario(usuario):
    if not PATRON_USUARIO.match(usuario):
        raise Error(
            f"usuario inválido: {usuario!r} (minúsculas, números, _ y -; máximo 32)"
        )
    return usuario


def validar_nombre(nombre):
    nombre = nombre.strip()
    # Va también al campo GECOS de /etc/passwd, que separa con : y ,
    if not nombre or len(nombre) > 120 or any(c in nombre for c in ":,\n"):
        raise Error("nombre inválido: de 1 a 120 caracteres, sin : , ni saltos")
    return nombre


def validar_correo(correo):
    correo = correo.strip()
    if len(correo) > 254 or not PATRON_CORREO.match(correo):
        raise Error(f"correo inválido: {correo!r}")
    return correo


# --- sistema (se reemplazan en las pruebas) --------------------------------


def es_root():
    return os.geteuid() == 0


def existe_en_vm(usuario):
    try:
        pwd.getpwnam(usuario)
    except KeyError:
        return False
    return True


def home_de(usuario):
    try:
        return pwd.getpwnam(usuario).pw_dir
    except KeyError:
        return None


def es_del_curso(usuario):
    """True si está en el grupo apolo2 o apolo3 (protege a los administradores)."""
    for cluster in CLUSTERS:
        try:
            if usuario in grp.getgrnam(cluster).gr_mem:
                return True
        except KeyError:
            continue
    return False


def correr(cmd, entrada=None, aceptar=(0,), **kwargs):
    """Corre un comando sin shell y devuelve el CompletedProcess.

    Si el código de salida no está en aceptar, lanza Error con la salida del
    comando. La entrada (stdin) nunca se imprime: ahí va la clave temporal.
    """
    print(f"    $ {shlex.join(cmd)}", flush=True)
    # Se busca con el PATH de este proceso aunque el comando lleve otro env.
    ejecutable = shutil.which(cmd[0]) or cmd[0]
    proceso = subprocess.run(
        [ejecutable, *cmd[1:]],
        input=entrada,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        check=False,
        **kwargs,
    )
    if proceso.returncode not in aceptar:
        salida = proceso.stdout.strip()
        mensaje = f"{cmd[0]} terminó con código {proceso.returncode}"
        raise Error(f"{mensaje}: {salida}" if salida else mensaje)
    return proceso


def clave_temporal():
    """Clave aleatoria con al menos una minúscula, una mayúscula y un número."""
    while True:
        clave = "".join(secrets.choice(ALFABETO_CLAVE) for _ in range(LARGO_CLAVE))
        if (
            any(c.islower() for c in clave)
            and any(c.isupper() for c in clave)
            and any(c.isdigit() for c in clave)
        ):
            return clave


def hoy():
    return datetime.datetime.now(datetime.timezone.utc).date()


# --- plataforma -------------------------------------------------------------


def llamar_api(conf, token, metodo, ruta, cuerpo):
    """Llama una ruta /internal/* y devuelve el JSON de la respuesta."""
    url = validar_url(conf) + ruta
    # S310: el esquema ya lo limitó validar_url a https (o http local)
    pedido = urllib.request.Request(  # noqa: S310
        url,
        data=json.dumps(cuerpo).encode("utf-8"),
        method=metodo,
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "Accept": "application/json",
        },
    )
    try:
        with urllib.request.urlopen(  # noqa: S310
            pedido, timeout=float(conf["timeout"])
        ) as respuesta:
            datos = respuesta.read()
    except urllib.error.HTTPError as e:
        codigo, detalle = "desconocido", e.reason
        try:
            error = json.loads(e.read().decode("utf-8"))
            codigo = error.get("codigo", codigo)
            detalle = error.get("detail", detalle)
        except (ValueError, AttributeError):
            pass
        raise ErrorAPI(e.code, codigo, detalle) from None
    except (urllib.error.URLError, OSError) as e:
        raise ErrorAPI(None, "sin_conexion", getattr(e, "reason", e)) from None
    return json.loads(datos.decode("utf-8")) if datos else None


# --- alta -------------------------------------------------------------------


def escribir_perfil(conf, usuario, cluster):
    """El archivo que lee /etc/profile.d/apolo-training.sh (P-03)."""
    carpeta = conf["perfiles"]
    os.makedirs(carpeta, mode=0o755, exist_ok=True)
    ruta = os.path.join(carpeta, usuario)
    with open(ruta, "w", encoding="utf-8") as f:
        f.write(cluster + "\n")
    os.chmod(ruta, 0o644)  # lo lee la shell del usuario; solo root lo cambia
    return ruta


def revertir(deshacer):
    """Corre las acciones de deshacer en orden inverso; devuelve las que fallaron."""
    fallos = []
    if deshacer:
        paso("revirtiendo lo hecho en la VM")
    for descripcion, accion in reversed(deshacer):
        try:
            accion()
        except Exception as e:
            fallos.append(f"{descripcion}: {e}")
    return fallos


def alta(args, conf):
    usuario = validar_usuario(args.usuario)
    nombre = validar_nombre(args.nombre)
    correo = validar_correo(args.correo)
    cluster = args.cluster

    # Todo lo que puede fallar sin tocar nada se revisa antes de empezar.
    if existe_en_vm(usuario):
        raise Error(
            f"{usuario} ya existe en la VM (para reactivarlo, ver el runbook de altas y bajas)"
        )
    validar_url(conf)
    token = leer_token(conf)
    verificador = os.path.join(conf["verificador"], "bin", "apolo-training")
    if not os.access(verificador, os.X_OK):
        raise Error(f"no se encuentra el verificador {verificador}")

    clave = clave_temporal()
    deshacer = []  # (descripción, acción) de cada paso que ya se hizo
    print(f"Alta de {usuario} ({cluster})")
    try:
        paso("cuenta Unix con clave temporal")
        correr(["useradd", "-m", "-G", cluster, "-c", nombre, usuario])
        deshacer.append(
            (
                "borrar la cuenta Unix",
                functools.partial(correr, ["userdel", "-r", usuario]),
            )
        )
        correr(["chpasswd"], entrada=f"{usuario}:{clave}\n")
        correr(["chage", "-d", "0", usuario])  # la pide cambiar al primer ingreso

        paso(f"asociación de Slurm en curso-{cluster}")
        correr(["sacctmgr", "-i", "add", "user", usuario, f"Account=curso-{cluster}"])
        deshacer.append(
            (
                "quitar la asociación de Slurm",
                functools.partial(
                    correr, ["sacctmgr", "-i", "delete", "user", usuario]
                ),
            )
        )

        paso("perfil")
        perfil = escribir_perfil(conf, usuario, cluster)
        deshacer.append(("borrar el perfil", functools.partial(os.remove, perfil)))

        paso("material del curso (apolo-training preparar)")
        correr(
            ["runuser", "-u", usuario, "--", verificador, "preparar"],
            env={
                "PATH": "/usr/local/bin:/usr/bin:/bin",
                "LANG": "C.UTF-8",
                "APOLO_TRAINING": conf["verificador"],
                "APOLO_TRAINING_CLUSTER": cluster,
            },
            cwd="/",
        )
        # El home y el material se van con userdel -r.

        paso("usuario en la plataforma")
        cuerpo = {
            "username": usuario,
            "nombre": nombre,
            "correo": correo,
            "cluster": cluster,
            "clave_temporal": clave,
        }
        if args.idioma:
            cuerpo["idioma"] = args.idioma
        llamar_api(conf, token, "POST", "/internal/usuarios", cuerpo)
    except BaseException as e:  # también Ctrl+C: nada de cuentas a medias
        fallos = revertir(deshacer)
        if fallos:
            raise Error(
                f"la alta falló ({e}) y la reversión quedó incompleta; revisar a mano:\n  "
                + "\n  ".join(fallos)
            ) from e
        if isinstance(e, Exception):
            raise Error(f"la alta falló y se revirtió: {e}") from e
        raise

    print(f"\nListo: {usuario} ({cluster}) en la VM y en la plataforma.")
    print(f"Clave temporal: {clave}")
    print("Sirve para SSH y para la plataforma; se cambia en el primer ingreso.")


# --- baja -------------------------------------------------------------------


def quitar_asociacion(usuario):
    for _ in range(INTENTOS_SACCTMGR):
        proceso = correr(["sacctmgr", "-i", "delete", "user", usuario], aceptar=(0, 1))
        salida = proceso.stdout
        if "Nothing deleted" in salida:
            aviso("no tenía asociación en Slurm")
            return
        if proceso.returncode == 0:
            return
        if "active" not in salida.lower():  # «Job(s) active, cancel job(s)…»
            raise Error(f"sacctmgr: {salida.strip()}")
        time.sleep(ESPERA_SACCTMGR)
    raise Error("sacctmgr: el usuario sigue con trabajos activos; reintentar la baja")


def marcar_baja(conf, usuario):
    """Deja la fecha de la baja para el archivado; si ya existe, la conserva."""
    carpeta = conf["bajas"]
    os.makedirs(carpeta, mode=0o700, exist_ok=True)
    ruta = os.path.join(carpeta, usuario)
    if os.path.exists(ruta):
        with open(ruta, encoding="utf-8") as f:
            return f.read().strip()
    fecha = hoy().isoformat()
    with open(ruta, "w", encoding="utf-8") as f:
        f.write(fecha + "\n")
    return fecha


def baja(args, conf):
    usuario = validar_usuario(args.usuario)
    validar_url(conf)
    token = leer_token(conf)

    print(f"Baja de {usuario}")
    en_vm = existe_en_vm(usuario)
    if en_vm:
        if not es_del_curso(usuario):
            raise Error(f"{usuario} no está en apolo2 ni apolo3: no es del curso")
        paso("cuenta Unix vencida y bloqueada")
        # -e 1 vence la cuenta: PAM rechaza todo ingreso, también con llave SSH.
        # -L solo bloquea la clave; se deja por si alguien quita el vencimiento.
        correr(["usermod", "-L", "-e", "1", usuario])
        correr(["pkill", "-KILL", "-u", usuario], aceptar=(0, 1))  # 1: sin procesos

        paso("trabajos y asociación de Slurm")
        correr(["scancel", "-u", usuario])
        quitar_asociacion(usuario)

        fecha = marcar_baja(conf, usuario)
        paso(f"home marcado para archivar ({fecha} + {DIAS_ARCHIVO} días)")
    else:
        aviso("no existe en la VM; solo se desactiva en la plataforma")

    paso("usuario desactivado en la plataforma")
    try:
        llamar_api(
            conf, token, "PATCH", f"/internal/usuarios/{usuario}", {"activo": False}
        )
    except ErrorAPI as e:
        if e.estado != 404:
            raise Error(
                f"{e}\nLa VM ya quedó de baja; repetir la baja para completar."
            ) from None
        if not en_vm:
            raise Error(
                f"{usuario} no existe ni en la VM ni en la plataforma"
            ) from None
        aviso("no existía en la plataforma")

    print(f"\nListo: {usuario} ya no puede entrar por SSH ni a la plataforma.")


# --- archivar ---------------------------------------------------------------


def sigue_de_baja(usuario):
    """True si la cuenta sigue vencida o bloqueada (nadie la reactivó)."""
    proceso = correr(["getent", "shadow", usuario], aceptar=(0, 2))
    if proceso.returncode == 2:  # ya no existe
        return True
    campos = proceso.stdout.strip().split(":")
    clave, vence = campos[1], campos[7]
    return clave.startswith("!") or vence == "1"


def archivar_uno(conf, usuario, fecha):
    home = home_de(usuario)
    if home and not sigue_de_baja(usuario):
        raise Error(f"{usuario}: la cuenta ya no está de baja; no se archiva")
    if home and os.path.isdir(home):
        if os.path.dirname(home.rstrip("/")) in ("", "/"):
            raise Error(f"{usuario}: home sospechoso {home}; no se archiva")
        os.makedirs(conf["archivo"], mode=0o700, exist_ok=True)
        destino = os.path.join(conf["archivo"], f"{usuario}-{fecha}.tar.gz")
        correr(
            [
                "tar",
                "--numeric-owner",
                "-czf",
                destino,
                "-C",
                os.path.dirname(home),
                os.path.basename(home),
            ]
        )
        os.chmod(destino, 0o600)
        shutil.rmtree(home)
        paso(f"{usuario}: home archivado en {destino}")
    else:
        paso(f"{usuario}: no tenía home")
    perfil = os.path.join(conf["perfiles"], usuario)
    if os.path.exists(perfil):
        os.remove(perfil)
    os.remove(os.path.join(conf["bajas"], usuario))


def archivar(args, conf):
    carpeta = conf["bajas"]
    if not os.path.isdir(carpeta):
        return
    errores = []
    for usuario in sorted(os.listdir(carpeta)):
        if not PATRON_USUARIO.match(usuario):
            continue
        with open(os.path.join(carpeta, usuario), encoding="utf-8") as f:
            texto = f.read().strip()
        try:
            fecha = datetime.date.fromisoformat(texto)
        except ValueError:
            errores.append(f"{usuario}: fecha inválida {texto!r}")
            continue
        if (hoy() - fecha).days < DIAS_ARCHIVO:
            continue
        try:
            archivar_uno(conf, usuario, fecha.isoformat())
        except Error as e:
            errores.append(str(e))
    if errores:
        raise Error("no se pudo archivar:\n  " + "\n  ".join(errores))


# --- reporte de prácticas (V-05) --------------------------------------------


def cargar_verificador(conf):
    """El módulo del verificador instalado (bin/apolo-training, sin .py).

    Así el reporte aplica exactamente los mismos criterios que ve el usuario
    con apolo-training verificar.
    """
    ruta = os.path.join(conf["verificador"], "bin", "apolo-training")
    if not os.path.isfile(ruta):
        raise Error(f"no se encuentra el verificador {ruta}")
    sys.dont_write_bytecode = True  # nada de __pycache__ en la carpeta compartida
    cargador = importlib.machinery.SourceFileLoader("apolo_training", ruta)
    modulo = importlib.util.module_from_spec(
        importlib.util.spec_from_loader("apolo_training", cargador)
    )
    cargador.exec_module(modulo)
    return modulo


def usuarios_del_curso():
    """{usuario: cluster} de los miembros de los grupos apolo2 y apolo3."""
    usuarios = {}
    for cluster in CLUSTERS:
        try:
            miembros = grp.getgrnam(cluster).gr_mem
        except KeyError:
            continue
        for usuario in miembros:
            usuarios.setdefault(usuario, cluster)
    return usuarios


def cuenta_de(usuario):
    try:
        return pwd.getpwnam(usuario)
    except KeyError:
        return None


def consultar(cmd, **kwargs):
    """Corre una consulta (sacct, squeue) y devuelve su salida.

    A diferencia de correr(), no imprime el comando (ensuciaría el --json) y
    deja stderr aparte para que los avisos no se mezclen con los datos.
    """
    try:
        proceso = subprocess.run(
            [shutil.which(cmd[0]) or cmd[0], *cmd[1:]],
            capture_output=True,
            text=True,
            check=False,
            **kwargs,
        )
    except OSError as e:
        raise Error(f"{cmd[0]}: {e}") from None
    if proceso.returncode != 0:
        raise Error(
            f"{cmd[0]} terminó con código {proceso.returncode}: {proceso.stderr.strip()}"
        )
    return proceso.stdout


def trabajos_del_curso(at):
    """Trabajos de las cuentas curso-* de la ventana del verificador, por usuario.

    Una sola consulta sacct -a para todos. Devuelve {usuario: [(trabajo,
    pasos)]}, con cada fila como diccionario campo -> valor. Los pasos no
    traen User ni el nombre del trabajo, por eso se agrupan antes de repartir.
    """
    salida = consultar(
        [
            "sacct",
            "-a",
            "-n",
            "-P",
            "-A",
            ",".join(f"curso-{c}" for c in CLUSTERS),
            "-S",
            at.VENTANA,
            "-o",
            ",".join(CAMPOS_SACCT),
        ],
        env=dict(os.environ, SLURM_TIME_FORMAT="standard"),
    )
    filas = []
    for linea in salida.splitlines():
        campos = linea.split("|")
        if len(campos) == len(CAMPOS_SACCT):  # un | en el nombre la descuadra
            filas.append(campos)
    por_usuario = collections.defaultdict(list)
    for trabajo, pasos in at.agrupar(filas):
        trabajo = dict(zip(CAMPOS_SACCT, trabajo))
        pasos = [dict(zip(CAMPOS_SACCT, p)) for p in pasos]
        por_usuario[trabajo["User"]].append((trabajo, pasos))
    return por_usuario


def trabajos_vivos():
    """JobID que Slurm todavía tiene, de todos los usuarios, o None si squeue
    no responde (el verificador descarta con esto los trabajos fantasma)."""
    try:
        salida = consultar(["squeue", "-h", "-r", "-t", "all", "-o", "%i"])
    except Error as e:
        aviso(str(e))
        return None
    return {j for j in salida.split() if j}


def sacct_en_memoria(grupos, *args):
    """Hace las veces de Contexto.sacct con los trabajos ya leídos.

    Las prácticas de Slurm piden --name=curso-<práctica> y -o con los campos;
    se responde con esos campos de los trabajos (y sus pasos) con ese nombre.
    """
    nombre = campos = None
    for i, arg in enumerate(args):
        if arg.startswith("--name="):
            nombre = arg.split("=", 1)[1]
        elif arg == "-o" and i + 1 < len(args):
            campos = args[i + 1].split(",")
    if nombre is None or campos is None or not set(campos) <= set(CAMPOS_SACCT):
        raise Error(f"el verificador pidió a sacct algo que el reporte no lee: {args}")
    return [
        [fila[c] for c in campos]
        for trabajo, pasos in grupos
        if trabajo["JobName"] == nombre
        for fila in (trabajo, *pasos)
    ]


def fecha_sacct(texto):
    """'2026-11-26T09:58:12' (hora local de sacct) con zona horaria, o None."""
    try:
        return datetime.datetime.fromisoformat(texto).astimezone()
    except ValueError:  # Unknown, None: no ha terminado o no empezó
        return None


def hora_local(segundos):
    """Segundos de la época como fecha en la zona de la VM, igual que sacct."""
    return datetime.datetime.fromtimestamp(
        segundos, tz=datetime.timezone.utc
    ).astimezone()


def orden_de_fin(grupo):
    """Los terminados por hora de fin y después los que siguen en cola o corriendo."""
    trabajo = grupo[0]
    if fecha_sacct(trabajo["End"]):
        return (0, trabajo["End"])
    return (1, trabajo["Submit"])


def detalle(at, clave, params):
    """El mensaje del verificador (en español, el idioma de la plataforma)."""
    try:
        texto = at.texto("es", clave, **params)
    except (KeyError, IndexError, ValueError):
        return None
    if len(texto) > LARGO_DETALLE:
        texto = texto[: LARGO_DETALLE - 1] + "…"
    return texto


def registro(usuario, lab, estado, fecha, mensaje, jobid=None):
    return {
        "usuario": usuario,
        "lab": lab,
        "estado": estado,
        "jobid": jobid if jobid and PATRON_JOBID.match(jobid) else None,
        "fecha": fecha.isoformat(timespec="seconds"),
        "detalle": mensaje,
    }


def practica_slurm(at, ctx, lab, grupos):
    """Mejor estado de una práctica de Slurm y el trabajo que lo decidió.

    El verificador solo dice si aprueba. Para saber con qué trabajo, se le
    muestran los trabajos de a uno en orden de fin: el primero con el que
    aprueba es el que la aprobó (en memoria, el COMPLETED después del
    OUT_OF_MEMORY). Sin aprobar, el último intento. None si no hay trabajos.
    """
    propios = sorted(
        (g for g in grupos if g[0]["JobName"] == f"curso-{lab}"), key=orden_de_fin
    )
    if not propios:
        return None
    for n in range(1, len(propios) + 1):
        ctx.sacct = functools.partial(sacct_en_memoria, propios[:n])
        aprobada, clave, params = at.VERIFICADORES[lab](ctx)
        if aprobada:
            break
    trabajo = propios[n - 1][0]
    fecha = fecha_sacct(trabajo["End"]) or fecha_sacct(trabajo["Submit"])
    if fecha is None:
        return None
    return registro(
        ctx.usuario,
        lab,
        "aprobado" if aprobada else "intentado",
        fecha,
        detalle(at, clave, params),
        jobid=trabajo["JobID"],
    )


def ultima_conexion(uid):
    """Última entrada por SSH (también la terminal de la plataforma), o None."""
    try:
        with open(LASTLOG, "rb") as f:
            f.seek(uid * FORMATO_LASTLOG.size)
            datos = f.read(FORMATO_LASTLOG.size)
    except FileNotFoundError:
        return None
    if len(datos) < FORMATO_LASTLOG.size:
        return None
    segundos = FORMATO_LASTLOG.unpack(datos)[0]
    if segundos <= 0:
        return None
    return hora_local(segundos)


def revisar_archivos(at, ctx):
    """terminal y archivos: [aprobada, clave, params, mtime del archivo o None]."""
    resultado = {}
    for lab, relativa in PRACTICAS_ARCHIVOS.items():
        aprobada, clave, params = at.VERIFICADORES[lab](ctx)
        try:
            mtime = os.lstat(os.path.join(ctx.carpeta, relativa)).st_mtime
        except OSError:
            mtime = None
        resultado[lab] = [aprobada, clave, params, mtime]
    return resultado


def como_usuario(cuenta, funcion):
    """Corre funcion() en un proceso hijo con los permisos del usuario.

    El reporte corre como root y lee archivos que el usuario controla: un
    enlace a /etc/shadow no debe servirle de nada, y un FIFO o un archivo
    enorme no deben colgar el timer (a los ESPERA_ARCHIVOS s se mata al hijo).
    El resultado vuelve en JSON por un pipe.
    """
    lectura, escritura = os.pipe()
    pid = os.fork()
    if pid == 0:  # hijo
        codigo = 1
        try:
            os.close(lectura)
            if os.geteuid() == 0:  # en las pruebas ya es un usuario cualquiera
                os.setgroups(os.getgrouplist(cuenta.pw_name, cuenta.pw_gid))
                os.setgid(cuenta.pw_gid)
                os.setuid(cuenta.pw_uid)
            datos = json.dumps(funcion()).encode("utf-8")
            with os.fdopen(escritura, "wb") as f:
                f.write(datos)
            codigo = 0
        except BaseException as e:
            os.write(2, f"  aviso: {cuenta.pw_name}: {e}\n".encode())
        finally:
            os._exit(codigo)
    os.close(escritura)
    with os.fdopen(lectura, "rb") as f:
        listo, _, _ = select.select([f], [], [], ESPERA_ARCHIVOS)
        if not listo:
            os.kill(pid, signal.SIGKILL)
            os.waitpid(pid, 0)
            raise Error(f"revisar sus archivos tardó más de {ESPERA_ARCHIVOS} s")
        datos = f.read()
    _, estado = os.waitpid(pid, 0)
    if estado != 0 or not datos:
        raise Error("no se pudieron revisar sus archivos")
    return json.loads(datos.decode("utf-8"))


def registros_de(at, conf, usuario, cluster, grupos, vivos):
    """Los registros de un usuario: solo las prácticas intentadas o aprobadas."""
    cuenta = cuenta_de(usuario)
    if cuenta is None:
        aviso(f"{usuario}: está en el grupo {cluster} pero no tiene cuenta")
        return []
    registros = []

    fecha = ultima_conexion(cuenta.pw_uid)
    if fecha:
        registros.append(
            registro(
                usuario, "conexion", "aprobado", fecha, detalle(at, "conexion_ok", {})
            )
        )

    ctx = at.Contexto(
        usuario=usuario,
        home=cuenta.pw_dir,
        base=conf["verificador"],
        entorno={},
        cluster=cluster,
        vivos=vivos,
    )
    try:
        archivos = como_usuario(cuenta, functools.partial(revisar_archivos, at, ctx))
    except Error as e:
        aviso(f"{usuario}: {e}")
        archivos = {}
    for lab, (aprobada, clave, params, mtime) in archivos.items():
        if aprobada or mtime is not None:  # sin archivo: ni lo ha intentado
            fecha = hora_local(mtime if mtime is not None else time.time())
            registros.append(
                registro(
                    usuario,
                    lab,
                    "aprobado" if aprobada else "intentado",
                    fecha,
                    detalle(at, clave, params),
                )
            )

    for lab in at.VERIFICADORES:
        if lab in PRACTICAS_SIN_TRABAJO:
            continue
        try:
            r = practica_slurm(at, ctx, lab, grupos)
        except (Error, at.ErrorUso) as e:
            aviso(f"{usuario}/{lab}: {e}")
            continue
        if r:
            registros.append(r)

    orden = list(at.VERIFICADORES)
    return sorted(registros, key=lambda r: orden.index(r["lab"]))


def armar_reporte(conf, at):
    """El ReporteLabs completo: el mejor estado de cada práctica de cada usuario."""
    generado_en = datetime.datetime.now().astimezone()
    trabajos = trabajos_del_curso(at)
    vivos = trabajos_vivos()
    registros = []
    for usuario, cluster in sorted(usuarios_del_curso().items()):
        if os.path.exists(os.path.join(conf["bajas"], usuario)):
            continue  # dado de baja: la plataforma ya no lo muestra
        registros.extend(
            registros_de(at, conf, usuario, cluster, trabajos.get(usuario, []), vivos)
        )
    return {
        "generado_en": generado_en.isoformat(timespec="seconds"),
        "registros": registros,
    }


def con_reintentos(funcion):
    """Reintenta si la plataforma no responde o está reiniciando (502, 503…).

    Un 401 o un 422 no se arreglan solos: fallan de una vez. Si se acaban los
    intentos no pasa nada grave: el reporte es completo y el siguiente envío
    pone todo al día.
    """
    espera = ESPERA_ENVIO
    for intento in range(1, INTENTOS_ENVIO):
        try:
            return funcion()
        except ErrorAPI as e:
            if e.estado not in (None, *ESTADOS_REINTENTO):
                raise
            aviso(f"{e}; reintento {intento} de {INTENTOS_ENVIO - 1} en {espera} s")
            time.sleep(espera)
            espera *= 2
    return funcion()  # el último intento: si falla, el error sale tal cual


def enviar_reporte(conf, token, reporte):
    registros = reporte["registros"]
    aceptados = 0
    ignorados = collections.Counter()
    # Aunque no haya registros se envía: así la plataforma sabe que la VM está viva.
    for inicio in range(0, max(len(registros), 1), POR_ENVIO):
        lote = dict(reporte, registros=registros[inicio : inicio + POR_ENVIO])
        resultado = con_reintentos(
            functools.partial(llamar_api, conf, token, "POST", "/internal/labs", lote)
        )
        aceptados += resultado["aceptados"]
        ignorados.update(i["motivo"] for i in resultado["ignorados"])
    resumen = f"reporte enviado: {len(registros)} registros, {aceptados} aceptados"
    if ignorados:
        resumen += ", ignorados: " + ", ".join(
            f"{motivo} {n}" for motivo, n in sorted(ignorados.items())
        )
    print(resumen, flush=True)


def imprimir_tabla(reporte, labs):
    """Resumen para el administrador: ✓ aprobado, ~ intentado, · nada."""
    marcas = {"aprobado": "✓", "intentado": "~"}
    por_usuario = collections.defaultdict(dict)
    for r in reporte["registros"]:
        por_usuario[r["usuario"]][r["lab"]] = marcas[r["estado"]]
    ancho = max([len("usuario"), *map(len, por_usuario)])
    print("usuario".ljust(ancho), *labs)
    for usuario in sorted(por_usuario):
        celdas = (por_usuario[usuario].get(lab, "·").ljust(len(lab)) for lab in labs)
        print(usuario.ljust(ancho), *celdas)
    print(f"\n{len(por_usuario)} usuarios con alguna práctica intentada.")


def reporte(args, conf):
    token = None
    if args.enviar:  # antes de consultar nada: sin url o token no tiene sentido
        validar_url(conf)
        token = leer_token(conf)
    at = cargar_verificador(conf)
    datos = armar_reporte(conf, at)
    if args.json:
        json.dump(datos, sys.stdout, ensure_ascii=False, indent=2)
        print()
    elif args.enviar:
        enviar_reporte(conf, token, datos)
    else:
        imprimir_tabla(datos, list(at.VERIFICADORES))


# --- línea de comandos ------------------------------------------------------


def crear_parser():
    parser = argparse.ArgumentParser(
        prog="apolo-training-admin",
        description="Altas y bajas del curso en la VM de práctica y la plataforma.",
    )
    parser.add_argument(
        "--config", default=CONFIG, help=f"archivo de configuración ({CONFIG})"
    )
    sub = parser.add_subparsers(dest="comando", required=True)

    p = sub.add_parser("alta", help="crear el usuario en la VM y en la plataforma")
    p.add_argument("usuario", help="el mismo usuario de su clúster")
    p.add_argument("--cluster", choices=CLUSTERS, required=True)
    p.add_argument("--nombre", required=True, help="nombre completo, entre comillas")
    p.add_argument("--correo", required=True)
    p.add_argument("--idioma", choices=IDIOMAS, help="idioma de la plataforma (es)")
    p.set_defaults(funcion=alta)

    p = sub.add_parser("baja", help="impedir el ingreso por SSH y a la plataforma")
    p.add_argument("usuario")
    p.set_defaults(funcion=baja)

    p = sub.add_parser(
        "archivar",
        help=f"archivar el home de las bajas de hace {DIAS_ARCHIVO} días o más",
    )
    p.set_defaults(funcion=archivar)

    p = sub.add_parser(
        "reporte", help="estado de las prácticas de cada usuario del curso"
    )
    salida = p.add_mutually_exclusive_group()
    salida.add_argument(
        "--json", action="store_true", help="imprimir el ReporteLabs de la API"
    )
    salida.add_argument(
        "--enviar", action="store_true", help="enviarlo a POST /internal/labs"
    )
    p.set_defaults(funcion=reporte)
    return parser


def main(argv=None):
    args = crear_parser().parse_args(argv)
    try:
        if not es_root():
            raise Error("hay que correrlo como root")
        conf = leer_config(args.config)
        args.funcion(args, conf)
    except Error as e:
        print(f"apolo-training-admin: {e}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
