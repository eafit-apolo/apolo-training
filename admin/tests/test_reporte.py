"""reporte (V-05): el progreso de las prácticas con el verificador real del repo.

sacct y squeue son dobles (tests/bin/falso), los usuarios del curso y lastlog
se reemplazan con monkeypatch, y los homes son carpetas temporales.
"""

import datetime
import json
import os
import time

import pytest

import apolo_training_admin as admin
from conftest import ADMIN, TOKEN

REPO = os.path.dirname(ADMIN)

# Una conexión SSH el 2026-11-23 a las 15:00 UTC.
CONEXION = 1_795_446_000

# Lo que da sacct -a -n -P -o JobID,JobName,User,State,AllocCPUS,Elapsed,
# TotalCPU,Submit,End. Los pasos no traen usuario ni nombre del trabajo.
SACCT_ANA = [
    # memoria: primero OUT_OF_MEMORY (solo en el paso batch), después COMPLETED
    "101|curso-memoria|ana|FAILED|1|00:00:01|00:00.500|2026-11-26T09:00:00|2026-11-26T09:00:01",
    "101.batch|batch||OUT_OF_MEMORY|1|00:00:01|00:00.500|2026-11-26T09:00:00|2026-11-26T09:00:01",
    "102|curso-memoria|ana|COMPLETED|1|00:00:02|00:01.400|2026-11-26T09:10:00|2026-11-26T09:10:02",
    "102.batch|batch||COMPLETED|1|00:00:02|00:01.400|2026-11-26T09:10:00|2026-11-26T09:10:02",
    # modulos: falló sin el módulo
    "103|curso-modulos|ana|FAILED|1|00:00:01|00:00.900|2026-11-26T08:00:00|2026-11-26T08:00:01",
    # nucleos: todavía corriendo (sin hora de fin)
    "104|curso-nucleos|ana|RUNNING|4|00:00:10|00:00:00|2026-11-26T10:00:00|Unknown",
    # un trabajo que no es de prácticas no cuenta
    "105|otra-cosa|ana|COMPLETED|1|00:00:01|00:00.100|2026-11-26T08:30:00|2026-11-26T08:30:01",
]
SACCT_BRUNO = [
    # paralelo con 4 núcleos al 94 %: aprobado
    "201|curso-paralelo|bruno|COMPLETED|4|00:00:13|00:48.900|2026-11-26T11:00:00|2026-11-26T11:00:13",
    "201.batch|batch||COMPLETED|4|00:00:13|00:48.900|2026-11-26T11:00:00|2026-11-26T11:00:13",
]


class Cuenta:
    def __init__(self, nombre, uid, home):
        self.pw_name = nombre
        self.pw_uid = uid
        self.pw_gid = os.getgid()
        self.pw_dir = str(home)


@pytest.fixture
def curso(tmp_path, conf, vm, comandos, monkeypatch):
    """Verificador real instalado, tres usuarios del curso y lastlog."""
    instalado = tmp_path / "apolo-training"
    (instalado / "bin").mkdir(parents=True)
    os.symlink(
        os.path.join(REPO, "verifier", "apolo_training.py"),
        instalado / "bin" / "apolo-training",
    )
    os.symlink(os.path.join(REPO, "labs"), instalado / "labs")
    conf.verificador = instalado  # también si una prueba reescribe la conf
    conf.escribir()

    usuarios = {"ana": "apolo2", "bruno": "apolo3", "carla": "apolo2"}
    cuentas = {}
    for uid, nombre in enumerate(usuarios, start=1001):
        home = tmp_path / "home" / nombre
        home.mkdir(parents=True)
        cuentas[nombre] = Cuenta(nombre, uid, home)
    monkeypatch.setattr(admin, "usuarios_del_curso", lambda: dict(usuarios))
    monkeypatch.setattr(admin, "cuenta_de", cuentas.get)

    # Solo ana entró por SSH.
    lastlog = tmp_path / "lastlog"
    vacio = admin.FORMATO_LASTLOG.pack(0, b"", b"")
    with open(lastlog, "wb") as f:
        for uid in range(1003 + 1):
            if uid == 1001:
                f.write(admin.FORMATO_LASTLOG.pack(CONEXION, b"pts/0", b"192.0.2.5"))
            else:
                f.write(vacio)
    monkeypatch.setattr(admin, "LASTLOG", str(lastlog))

    monkeypatch.setenv("FALSO_SALIDA_SACCT", "\n".join(SACCT_ANA + SACCT_BRUNO) + "\n")
    monkeypatch.setenv("FALSO_SALIDA_SQUEUE", "104\n")

    at = admin.cargar_verificador(admin.leer_config(str(conf.archivo_conf)))
    ctx = at.Contexto(usuario="ana", home=cuentas["ana"].pw_dir, base=str(instalado))
    clave = at.clave_original(ctx)
    return {"cuentas": cuentas, "clave": clave, "at": at}


def material(cuenta, respuesta=None, ida=None, vuelta=None):
    carpeta = os.path.join(cuenta.pw_dir, "apolo-training")
    for relativa, texto in (
        ("terminal/respuesta.txt", respuesta),
        ("archivos/ida.txt", ida),
        ("archivos/vuelta.txt", vuelta),
    ):
        if texto is not None:
            ruta = os.path.join(carpeta, relativa)
            os.makedirs(os.path.dirname(ruta), exist_ok=True)
            with open(ruta, "w", encoding="utf-8") as f:
                f.write(texto)


def por_lab(reporte, usuario):
    return {r["lab"]: r for r in reporte["registros"] if r["usuario"] == usuario}


def fecha(texto):
    return datetime.datetime.fromisoformat(texto)


def local(texto):
    """La hora local de sacct, como la da el reporte."""
    return datetime.datetime.fromisoformat(texto).astimezone()


# Como root, el hijo que revisa los archivos baja al UID del usuario (1001 en
# estas pruebas), que no puede leer las carpetas temporales de pytest.
COMO_ROOT = os.geteuid() == 0


# --- reporte --json ---------------------------------------------------------


@pytest.mark.skipif(
    COMO_ROOT, reason="como root lo cubre test_como_root_lee_con_el_uid_del_usuario"
)
def test_json_con_el_mejor_estado_de_cada_practica(correr, curso, comandos):
    ana = curso["cuentas"]["ana"]
    material(
        ana,
        respuesta=f"la clave es {curso['clave']}\n",
        ida="código / code: ARC-ABC123\n",
        vuelta="código / code: ARC-000000\n",  # no es el suyo
    )

    r = correr("reporte", "--json")

    assert r.codigo == 0, r.error
    reporte = json.loads(r.salida)
    assert fecha(reporte["generado_en"]).tzinfo is not None
    labs = por_lab(reporte, "ana")
    assert list(labs) == [
        "conexion",
        "terminal",
        "archivos",
        "modulos",
        "memoria",
        "nucleos",
    ]

    assert labs["conexion"]["estado"] == "aprobado"
    assert labs["conexion"]["jobid"] is None
    assert fecha(labs["conexion"]["fecha"]).timestamp() == CONEXION

    assert labs["terminal"]["estado"] == "aprobado"
    assert labs["archivos"]["estado"] == "intentado"
    assert "vuelta.txt" in labs["archivos"]["detalle"]

    assert labs["modulos"] == {
        "usuario": "ana",
        "lab": "modulos",
        "estado": "intentado",
        "jobid": "103",
        "fecha": local("2026-11-26T08:00:01").isoformat(),
        "detalle": labs["modulos"]["detalle"],
    }
    # El trabajo que la aprobó es el COMPLETED que siguió al OUT_OF_MEMORY.
    assert labs["memoria"]["estado"] == "aprobado"
    assert labs["memoria"]["jobid"] == "102"
    assert fecha(labs["memoria"]["fecha"]) == local("2026-11-26T09:10:02")
    # Corriendo: intentado, con la hora de envío.
    assert labs["nucleos"]["estado"] == "intentado"
    assert labs["nucleos"]["jobid"] == "104"
    assert fecha(labs["nucleos"]["fecha"]) == local("2026-11-26T10:00:00")

    for registro in reporte["registros"]:
        assert registro["detalle"] is None or len(registro["detalle"]) <= 200

    # Una sola consulta para todos, de las cuentas del curso, sin imprimir nada
    # más que el JSON.
    (sacct,) = [x["cmd"] for x in comandos.llamadas() if x["cmd"][0] == "sacct"]
    assert sacct[1:7] == ["-a", "-n", "-P", "-A", "curso-apolo2,curso-apolo3", "-S"]


@pytest.mark.skipif(not COMO_ROOT, reason="solo como root hay permisos que bajar")
def test_como_root_lee_con_el_uid_del_usuario(correr, curso):
    # La respuesta es correcta, pero está en un home que solo root puede leer
    # (como un enlace a /etc/shadow): con el UID del usuario no se ve.
    material(curso["cuentas"]["ana"], respuesta=f"la clave es {curso['clave']}\n")

    r = correr("reporte", "--json")

    assert r.codigo == 0, r.error
    labs = por_lab(json.loads(r.salida), "ana")
    assert "terminal" not in labs
    assert labs["memoria"]["estado"] == "aprobado"  # sacct sí se lee como root


def test_solo_lo_intentado_y_sin_las_bajas(correr, curso, conf):
    conf.bajas.mkdir()
    (conf.bajas / "ana").write_text("2026-11-20\n")

    r = correr("reporte", "--json")

    assert r.codigo == 0, r.error
    reporte = json.loads(r.salida)
    # ana está de baja; carla no ha hecho nada; bruno aprobó paralelo.
    assert {x["usuario"] for x in reporte["registros"]} == {"bruno"}
    (paralelo,) = reporte["registros"]
    assert paralelo["lab"] == "paralelo"
    assert paralelo["estado"] == "aprobado"
    assert paralelo["jobid"] == "201"


def test_fantasma_no_cuenta(correr, curso, monkeypatch):
    # 104 sale RUNNING en sacct pero squeue ya no lo tiene.
    monkeypatch.setenv("FALSO_SALIDA_SQUEUE", "")

    r = correr("reporte", "--json")

    assert r.codigo == 0, r.error
    # Es el único curso-nucleos: el verificador lo descarta y no hay intento...
    # pero el reporte sigue mostrando el último trabajo como intento.
    nucleos = por_lab(json.loads(r.salida), "ana")["nucleos"]
    assert nucleos["estado"] == "intentado"


def test_sacct_falla(correr, curso, monkeypatch):
    monkeypatch.setenv("FALSO_CODIGO_SACCT", "1")

    r = correr("reporte", "--json")

    assert r.codigo == 1
    assert "sacct" in r.error
    assert r.salida == ""


def test_archivos_que_cuelgan_no_detienen_el_reporte(correr, curso, monkeypatch):
    def colgado(at, ctx):
        time.sleep(30)

    monkeypatch.setattr(admin, "revisar_archivos", colgado)
    monkeypatch.setattr(admin, "ESPERA_ARCHIVOS", 0.5)

    inicio = time.monotonic()
    r = correr("reporte", "--json")

    assert r.codigo == 0, r.error
    assert time.monotonic() - inicio < 10
    assert "tardó más de" in r.error
    labs = por_lab(json.loads(r.salida), "ana")
    assert "terminal" not in labs
    assert labs["memoria"]["estado"] == "aprobado"


def test_tabla(correr, curso):
    r = correr("reporte")

    assert r.codigo == 0, r.error
    lineas = r.salida.splitlines()
    assert lineas[0].split() == [
        "usuario",
        "conexion",
        "terminal",
        "archivos",
        "modulos",
        "memoria",
        "nucleos",
        "paralelo",
    ]
    assert lineas[1].split() == ["ana", "✓", "·", "·", "~", "✓", "~", "·"]
    assert lineas[2].split() == ["bruno", "·", "·", "·", "·", "·", "·", "✓"]


# --- reporte --enviar -------------------------------------------------------


def test_enviar(correr, curso, plataforma):
    plataforma.responder(
        200,
        {
            "aceptados": 4,
            "ignorados": [
                {"usuario": "bruno", "lab": "paralelo", "motivo": "usuario_desconocido"}
            ],
        },
    )

    r = correr("reporte", "--enviar")

    assert r.codigo == 0, r.error
    (pedido,) = plataforma.pedidos
    assert pedido["metodo"] == "POST"
    assert pedido["ruta"] == "/api/internal/labs"
    assert pedido["auth"] == f"Bearer {TOKEN}"
    # ana: conexion, modulos, memoria y nucleos; bruno: paralelo.
    assert len(pedido["cuerpo"]["registros"]) == 5
    assert "5 registros, 4 aceptados" in r.salida
    assert "usuario_desconocido 1" in r.salida


def test_enviar_sin_registros_igual_avisa(correr, curso, plataforma, monkeypatch):
    monkeypatch.setattr(admin, "usuarios_del_curso", dict)
    plataforma.responder(200, {"aceptados": 0, "ignorados": []})

    r = correr("reporte", "--enviar")

    assert r.codigo == 0, r.error
    (pedido,) = plataforma.pedidos
    assert pedido["cuerpo"]["registros"] == []


def test_enviar_reintenta_si_la_plataforma_no_responde(correr, curso, plataforma):
    plataforma.responder(503, {"codigo": "no_disponible", "detail": "reiniciando"})
    plataforma.responder(502, {})
    plataforma.responder(200, {"aceptados": 5, "ignorados": []})

    r = correr("reporte", "--enviar")

    assert r.codigo == 0, r.error
    assert len(plataforma.pedidos) == 3
    assert r.error.count("reintento") == 2
    assert plataforma.pedidos[0]["cuerpo"] == plataforma.pedidos[2]["cuerpo"]


def test_enviar_se_rinde_despues_de_los_intentos(correr, curso, plataforma):
    for _ in range(admin.INTENTOS_ENVIO):
        plataforma.responder(503, {})

    r = correr("reporte", "--enviar")

    assert r.codigo == 1
    assert len(plataforma.pedidos) == admin.INTENTOS_ENVIO
    assert "HTTP 503" in r.error


def test_enviar_sin_conexion(correr, curso, conf):
    conf.escribir(url="http://127.0.0.1:9/api")  # puerto discard: nadie escucha

    r = correr("reporte", "--enviar")

    assert r.codigo == 1
    assert r.error.count("reintento") == admin.INTENTOS_ENVIO - 1
    assert "sin respuesta" in r.error


def test_enviar_no_reintenta_un_token_malo(correr, curso, plataforma):
    plataforma.responder(
        401, {"codigo": "token_servicio_invalido", "detail": "Token inválido"}
    )

    r = correr("reporte", "--enviar")

    assert r.codigo == 1
    assert len(plataforma.pedidos) == 1
    assert "token_servicio_invalido" in r.error


def test_enviar_exige_el_token_antes_de_consultar(correr, curso, conf, comandos):
    conf.token.chmod(0o644)

    r = correr("reporte", "--enviar")

    assert r.codigo == 1
    assert "chmod 600" in r.error
    assert comandos.llamadas() == []


def test_lotes_de_hasta_5000(correr, curso, plataforma, monkeypatch):
    monkeypatch.setattr(admin, "POR_ENVIO", 3)
    for _ in range(2):
        plataforma.responder(200, {"aceptados": 3, "ignorados": []})

    r = correr("reporte", "--enviar")

    assert r.codigo == 0, r.error
    assert [len(p["cuerpo"]["registros"]) for p in plataforma.pedidos] == [3, 2]
