"""Límite de claves erradas por usuario (T-07).

La 117 está en la lista blanca de fail2ban de la 116 (I-09), así que el
límite lo pone el gateway: 5 claves erradas en 10 minutos bloquean 15.
"""

import pytest
from fastapi import WebSocketDisconnect

from app.intentos import LimiteIntentos
from app.ssh import _Cliente


class Reloj:
    def __init__(self) -> None:
        self.ahora = 1000.0

    def __call__(self) -> float:
        return self.ahora


def test_cinco_fallos_bloquean_quince_minutos():
    reloj = Reloj()
    limite = LimiteIntentos(reloj=reloj)
    for _ in range(4):
        limite.fallo("ana")
    assert limite.minutos_restantes("ana") == 0
    limite.fallo("ana")
    assert limite.minutos_restantes("ana") == 15
    # Redondea hacia arriba: con 14 min y 1 s le dice 15.
    reloj.ahora += 59
    assert limite.minutos_restantes("ana") == 15
    reloj.ahora += 14 * 60 - 59
    assert limite.minutos_restantes("ana") == 1
    reloj.ahora += 60
    assert limite.minutos_restantes("ana") == 0


def test_es_por_usuario():
    limite = LimiteIntentos(reloj=Reloj())
    for _ in range(5):
        limite.fallo("ana")
    assert limite.minutos_restantes("ana") == 15
    assert limite.minutos_restantes("bruno") == 0


def test_los_fallos_viejos_no_cuentan():
    reloj = Reloj()
    limite = LimiteIntentos(reloj=reloj)
    for _ in range(4):
        limite.fallo("ana")
    reloj.ahora += 10 * 60  # salen de la ventana
    limite.fallo("ana")
    assert limite.minutos_restantes("ana") == 0


def test_al_bloquear_el_contador_vuelve_a_cero():
    reloj = Reloj()
    limite = LimiteIntentos(reloj=reloj)
    for _ in range(5):
        limite.fallo("ana")
    reloj.ahora += 15 * 60
    # Pasado el bloqueo tiene otras 5, como en el login de la plataforma.
    for _ in range(4):
        limite.fallo("ana")
    assert limite.minutos_restantes("ana") == 0


def test_entrar_borra_los_fallos():
    limite = LimiteIntentos(reloj=Reloj())
    for _ in range(4):
        limite.fallo("ana")
    limite.exito("ana")
    for _ in range(4):
        limite.fallo("ana")
    assert limite.minutos_restantes("ana") == 0


# Cómo cuenta el cliente SSH: asyncssh llama a sus métodos en este orden.


class TerminalMuda:
    def __init__(self) -> None:
        self.mostrado = ""
        self.se_fue = False  # el navegador se cerró

    async def mostrar(self, texto: str) -> None:
        self.mostrado += texto

    async def pedir(self, pregunta: str, eco: bool) -> str:
        if self.se_fue:
            raise WebSocketDisconnect(1001)
        return "respuesta"


CLAVE = [("Password: ", False)]


def _cliente() -> tuple[_Cliente, LimiteIntentos, TerminalMuda]:
    limite = LimiteIntentos(maximo=1, reloj=Reloj())  # bloquea al primer fallo
    terminal = TerminalMuda()
    return _Cliente(terminal, "ana", limite), limite, terminal


async def test_otro_intento_despues_de_responder_es_un_fallo():
    cliente, limite, terminal = _cliente()
    assert await cliente.kbdint_auth_requested() == ""
    await cliente.kbdint_challenge_received("", "", "", CLAVE)
    # Si la clave hubiera servido, no habría otro intento: falló y bloquea.
    assert await cliente.kbdint_auth_requested() is None
    assert "Demasiadas claves erradas: espera 15 min" in terminal.mostrado
    assert "Too many wrong passwords" in terminal.mostrado
    assert limite.minutos_restantes("ana") == 15


async def test_el_corte_de_sshd_tras_la_ultima_clave_cuenta():
    cliente, limite, _ = _cliente()
    await cliente.kbdint_auth_requested()
    await cliente.kbdint_challenge_received("", "", "", CLAVE)
    cliente.connection_lost(None)  # MaxAuthTries
    assert limite.minutos_restantes("ana") == 15


async def test_cerrar_sin_responder_no_cuenta():
    cliente, limite, _ = _cliente()
    await cliente.kbdint_auth_requested()
    cliente.connection_lost(None)  # cerró la pestaña con «Password:» en pantalla
    assert limite.minutos_restantes("ana") == 0


async def test_el_cambio_de_clave_del_primer_ingreso_es_un_solo_intento():
    cliente, limite, _ = _cliente()
    await cliente.kbdint_auth_requested()
    await cliente.kbdint_challenge_received("", "", "", CLAVE)
    # PAM sigue preguntando en el mismo intento: la temporal sirvió.
    await cliente.kbdint_challenge_received("", "", "", [("New password: ", False)])
    await cliente.kbdint_challenge_received(
        "", "", "", [("Retype new password: ", False)]
    )
    cliente.auth_completed()
    cliente.connection_lost(None)
    assert limite.minutos_restantes("ana") == 0


async def test_cerrar_en_medio_del_cambio_de_clave_no_cuenta():
    cliente, limite, terminal = _cliente()
    await cliente.kbdint_auth_requested()
    await cliente.kbdint_challenge_received("", "", "", CLAVE)
    # La temporal sirvió (PAM pide la nueva) y el usuario cerró la pestaña
    # mientras se le preguntaba: Sesion.pedir lanza WebSocketDisconnect.
    terminal.se_fue = True
    with pytest.raises(WebSocketDisconnect):
        await cliente.kbdint_challenge_received("", "", "", [("New password: ", False)])
    cliente.connection_lost(None)
    assert limite.minutos_restantes("ana") == 0


def test_el_contador_vuelve_a_cero_aunque_el_bloqueo_sea_corto():
    # Con un bloqueo más corto que la ventana, los 5 fallos seguirían dentro
    # de ella al terminar: si no se borraran, el sexto volvería a bloquear.
    reloj = Reloj()
    limite = LimiteIntentos(ventana=10 * 60, bloqueo=60, reloj=reloj)
    for _ in range(5):
        limite.fallo("ana")
    reloj.ahora += 61
    limite.fallo("ana")
    assert limite.minutos_restantes("ana") == 0
