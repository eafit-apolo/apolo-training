"""V-07: la graduación en el clúster real (apolo-training verificar graduacion JOBID).

El escenario graduacion trae un trabajo por caso, con los campos que pide la
graduación (Partition y Cluster). Apolo II y Apolo III se distinguen como en la
instalación real: por el archivo cluster que deja verifier/instalar-cluster.sh
(V-06). Sin ese archivo es la VM, donde la graduación no vale.
"""

import os
import subprocess

import pytest

import apolo_training as at
from conftest import REPO

ESCENARIO = "graduacion"


@pytest.fixture
def instalacion(tmp_path):
    """Una instalación como la de la V-06: labs/ y, en un clúster real, cluster."""

    def crear(cluster=None):
        base = tmp_path / ("instalacion-" + (cluster or "vm"))
        if base.exists():
            return str(base)
        base.mkdir()
        os.symlink(os.path.join(REPO, "labs"), base / "labs")
        if cluster:
            (base / "cluster").write_text(cluster + "\n")
        return str(base)

    return crear


@pytest.fixture
def graduar(correr, instalacion):
    """Corre verificar graduacion como un usuario con el módulo cargado."""

    def ejecutar(jobid, cluster="apolo2", *extra, **entorno):
        base = instalacion(cluster)
        # getpass toma el usuario de LOGNAME o USER, como en una sesión real.
        variables = {"APOLO_TRAINING": base, "LOGNAME": "prueba", "USER": "prueba"}
        if cluster:
            variables["APOLO_TRAINING_CLUSTER"] = cluster
        variables.update(entorno)
        return correr(
            "verificar", "graduacion", jobid, *extra, escenario=ESCENARIO, **variables
        )

    return ejecutar


# --- Aprobada -------------------------------------------------------------


def test_aprobada_en_apolo2(graduar):
    r = graduar("601")
    assert r.codigo == 0, r.error
    lineas = r.salida.splitlines()
    assert lineas[0] == (
        "[APROBADO] Tu graduación en Apolo II: el trabajo 601 corrió en learning"
        " y terminó bien."
    )
    # La línea para el instructor: lo mismo que verá con su sacct -D -j.
    assert lineas[1] == (
        "Trabajo 601 | curso-graduacion | usuario prueba | partición learning"
        " | COMPLETED | duración 00:00:04 | clúster en Slurm: slurm-apolo"
    )
    assert "Mi progreso" in lineas[2]


def test_aprobada_en_apolo3(graduar):
    r = graduar("602", "apolo3")
    assert r.codigo == 0, r.error
    assert r.salida.startswith("[APROBADO] Tu graduación en Apolo III")
    assert "partición bigmem" in r.salida
    assert "clúster en Slurm: cluster" in r.salida


def test_en_ingles(graduar):
    r = graduar("601", "apolo2", "--lang", "en")
    assert r.codigo == 0, r.error
    assert r.salida.startswith("[PASSED] Your graduation on Apolo II")
    assert "Job 601 | curso-graduacion | user prueba" in r.salida
    assert "My progress" in r.salida


def test_numero_repetido_toma_el_envio_mas_reciente(graduar):
    # 613: un FAILED de antes del reinicio del contador y el COMPLETED de hoy.
    assert graduar("613").codigo == 0
    # 614: al revés, el de hoy es otro trabajo del curso.
    r = graduar("614")
    assert r.codigo == 1
    assert "se llama «curso-memoria»" in r.salida


def test_pregunta_por_el_jobid_del_usuario(graduar, llamadas_sacct):
    graduar("601")
    (args,) = llamadas_sacct()
    assert args[:4] == ["-n", "-P", "-u", "prueba"]
    assert "-D" in args
    assert args[args.index("-j") + 1] == "601"
    campos = args[args.index("-o") + 1].split(",")
    assert {"JobName", "State", "Partition", "Cluster"} <= set(campos)


# --- Pendiente ------------------------------------------------------------


def test_en_la_vm_no_vale_y_no_consulta_sacct(graduar, llamadas_sacct):
    # La VM tiene learning y bigmem y el perfil pone APOLO_TRAINING_CLUSTER,
    # pero su instalación no trae el archivo cluster.
    r = graduar("601", None, APOLO_TRAINING_CLUSTER="apolo2")
    assert r.codigo == 1
    assert r.salida.startswith("[PENDIENTE] La graduación se hace en tu clúster real")
    assert llamadas_sacct() == []


def test_archivo_cluster_con_otro_valor_es_como_la_vm(instalacion, contexto):
    base = instalacion()
    with open(os.path.join(base, "cluster"), "w") as f:
        f.write("cronos\n")
    ctx = contexto(ESCENARIO)
    ctx.base = base
    assert ctx.cluster_real is None
    assert at.verificar_graduacion(ctx, "601")[1] == "grad_en_vm"


def test_sin_p_en_apolo2_corre_en_longjobs(graduar):
    r = graduar("603")
    assert r.codigo == 1
    assert "corrió en la partición «longjobs»" in r.salida
    assert "sbatch -p learning graduacion.sh" in r.salida
    # La línea del trabajo sale igual: ayuda a quien le responda.
    assert "partición longjobs" in r.salida


def test_la_particion_de_un_cluster_no_vale_en_el_otro(graduar):
    r = graduar("602", "apolo2")
    assert r.codigo == 1
    assert "en Apolo II la graduación va en learning" in r.salida


@pytest.mark.parametrize(
    "jobid, estado",
    [
        ("604", "FAILED"),
        ("605", "OUT_OF_MEMORY"),
        ("606", "TIMEOUT"),
        ("607", "CANCELLED"),
    ],
)
def test_no_terminó_bien(graduar, jobid, estado):
    r = graduar(jobid)
    assert r.codigo == 1
    assert f"terminó en {estado}, no en COMPLETED" in r.salida
    assert f"curso-graduacion-{jobid}.out" in r.salida
    assert "Mi progreso" not in r.salida


@pytest.mark.parametrize("jobid, estado", [("608", "PENDING"), ("609", "RUNNING")])
def test_todavia_no_termina(graduar, jobid, estado):
    r = graduar(jobid)
    assert r.codigo == 1
    assert f"todavía está en {estado}" in r.salida


def test_fantasma(graduar):
    r = graduar("610")
    assert r.codigo == 1
    assert "quedó abierto" in r.salida


def test_otro_trabajo_del_curso(graduar):
    r = graduar("611")
    assert r.codigo == 1
    assert "se llama «curso-modulos», no curso-graduacion" in r.salida


@pytest.mark.parametrize("jobid", ["612", "999"])
def test_de_otro_usuario_o_que_no_existe(graduar, jobid):
    r = graduar(jobid)
    assert r.codigo == 1
    esperado = (
        f"[PENDIENTE] No encuentro el trabajo {jobid} entre tus trabajos de los"
        " últimos 30 días en Apolo II. Revisa el número (sale al enviarlo:"
        " «Submitted batch job …») y que lo enviaste con tu usuario en este clúster."
    )
    assert r.salida.splitlines() == [esperado]


def test_sacct_falla(graduar):
    r = graduar("601", "apolo2", SACCT_CODIGO="1")
    assert r.codigo == 2
    assert "sacct terminó con un error" in r.error


# --- Uso ------------------------------------------------------------------


@pytest.mark.parametrize(
    "args",
    [
        ("verificar", "graduacion"),
        ("verificar", "graduacion", "abc"),
        ("verificar", "graduacion", "601", "602"),
        ("verificar", "graduacion", "601.batch"),
    ],
)
def test_jobid_invalido(correr, args):
    r = correr(*args)
    assert r.codigo == 2
    assert "apolo-training verificar graduacion 1234" in r.error


def test_un_arreglo_es_un_jobid_valido(graduar):
    # 1234_5 pasa el patrón; aquí no existe, así que solo se busca.
    assert "No encuentro el trabajo 1234_5" in graduar("1234_5").salida


def test_la_ayuda_la_menciona(correr):
    assert "verificar graduacion JOBID" in correr("ayuda").salida
    assert "verificar graduacion JOBID" in correr("ayuda", "--lang", "en").salida


def test_no_es_una_de_las_siete_practicas():
    # El reporte de la VM (V-05) recorre VERIFICADORES y la plataforma espera
    # siete prácticas: la graduación va por su lado.
    assert "graduacion" not in at.VERIFICADORES
    assert "graduacion" not in at.PRACTICAS
    assert len(at.PRACTICAS) == 7


# --- graduacion.sh ----------------------------------------------------------


GRADUACION_SH = os.path.join(REPO, "labs", "graduacion.sh")


def directivas():
    with open(GRADUACION_SH, encoding="utf-8") as f:
        return [
            linea.split("#", 2)[1].split()[1]
            for linea in f
            if linea.startswith("#SBATCH")
        ]


def test_graduacion_sh_pide_lo_del_mapa():
    d = directivas()
    assert f"--job-name={at.NOMBRE_GRADUACION}" in d
    assert "--mem=1G" in d
    assert "--cpus-per-task=2" in d
    assert "--time=00:05:00" in d
    # La partición va en la línea de comandos (-p), para que el mismo script
    # sirva en los dos clústeres.
    assert not any(x.startswith(("--partition", "-p")) for x in d)


def test_graduacion_sh_es_bash_valido_y_usa_los_procesos_que_reserva():
    subprocess.run(["bash", "-n", GRADUACION_SH], check=True)
    with open(GRADUACION_SH, encoding="utf-8") as f:
        texto = f.read()
    assert "module load py3-numpy/1.26.4" in texto
    assert "python3 pi.py paralelo " in texto
    assert texto.rstrip().endswith(" 2")  # 2 procesos para los 2 núcleos


def test_preparar_copia_graduacion_sh(correr, home):
    correr("preparar")
    destino = os.path.join(home, "apolo-training", "graduacion.sh")
    assert os.access(destino, os.X_OK)
