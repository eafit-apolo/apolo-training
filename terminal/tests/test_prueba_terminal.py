"""Las piezas de pruebas/prueba_terminal.py que no necesitan red (T-07)."""

import pytest

from pruebas.prueba_terminal import (
    PREGUNTA,
    leer_cuentas,
    percentil,
    responder_con,
    url_ws,
)


@pytest.mark.parametrize(
    "salida",
    [
        "apolo-training: VM de práctica\r\nPassword: ",
        "Current password: ",
        "New password: ",
        "Retype new password: ",
        "Contraseña: ",
    ],
)
def test_reconoce_las_preguntas_de_sshd(salida):
    assert PREGUNTA.search(salida)


def test_no_confunde_la_salida_con_una_pregunta():
    assert not PREGUNTA.search("Password: \r\n[ana@apolo-training ~]$ ")


def test_primer_ingreso_responde_la_temporal_y_luego_la_nueva():
    responder = responder_con("nueva", "temporal")
    assert responder("Password: ") == "temporal"
    assert responder("Current password: ") == "temporal"
    assert responder("New password: ") == "nueva"
    assert responder("Retype new password: ") == "nueva"
    # Después del primer ingreso, siempre la clave.
    assert responder_con("nueva")("Password: ") == "nueva"


def test_url_del_websocket():
    assert url_ws("https://training.example") == "wss://training.example/ws/terminal"
    assert url_ws("http://127.0.0.1:8001") == "ws://127.0.0.1:8001/ws/terminal"


def test_percentil():
    datos = [float(i) for i in range(1, 101)]
    assert percentil(datos, 50) == 50
    assert percentil(datos, 95) == 95
    assert percentil([3.0], 95) == 3


def test_leer_cuentas(tmp_path):
    archivo = tmp_path / "cuentas.csv"
    archivo.write_text("usuario,clave,temporal\nana,a1,t1\nbruno,b2,\n")
    cuentas = leer_cuentas(archivo)
    assert [(c.usuario, c.clave, c.temporal) for c in cuentas] == [
        ("ana", "a1", "t1"),
        ("bruno", "b2", ""),
    ]
