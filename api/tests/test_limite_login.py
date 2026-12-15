"""Límite de 10 logins por minuto por IP (B-09, app/core/limites.py).

httpx entra siempre desde 127.0.0.1; conftest.py vacía la cuenta antes de cada
prueba. Para «otra IP» se arma un cliente con otra dirección de origen.
"""

import time
from types import SimpleNamespace

import limits.storage.memory
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Auditoria
from tests.ayuda_sesion import cookies_puestas, crear_usuario, ingresar

LIMITE = 10


async def gastar_intentos(cliente: AsyncClient, cuantos: int = LIMITE) -> None:
    """Prueba `cuantos` usuarios que no existen, como quien barre cuentas."""
    for numero in range(cuantos):
        respuesta = await ingresar(cliente, f"nadie{numero}", "no-es-la-clave")
        assert respuesta.status_code == 401


async def logins_ok(bd: AsyncSession) -> int:
    return await bd.scalar(
        select(func.count())
        .select_from(Auditoria)
        .where(Auditoria.accion == "login_ok")
    )


async def test_el_intento_11_desde_la_misma_ip_da_429(
    cliente_bd: AsyncClient, sesion_bd: AsyncSession
) -> None:
    await crear_usuario(sesion_bd)
    await gastar_intentos(cliente_bd)

    # Ni con la clave correcta: la API no llega a revisarla.
    respuesta = await ingresar(cliente_bd)

    assert respuesta.status_code == 429
    assert respuesta.json() == {
        "detail": "Demasiados intentos desde esta dirección; espera un momento",
        "codigo": "demasiadas_peticiones",
    }
    assert 1 <= int(respuesta.headers["retry-after"]) <= 60
    assert cookies_puestas(respuesta) == {}
    assert await logins_ok(sesion_bd) == 0


async def test_tambien_cuentan_los_que_entran_bien(
    cliente_bd: AsyncClient, sesion_bd: AsyncSession
) -> None:
    await crear_usuario(sesion_bd)
    for _ in range(LIMITE):
        assert (await ingresar(cliente_bd)).status_code == 200

    assert (await ingresar(cliente_bd)).status_code == 429


async def test_otra_ip_no_se_ve_afectada(
    app_bd: FastAPI, cliente_bd: AsyncClient, sesion_bd: AsyncSession
) -> None:
    await crear_usuario(sesion_bd)
    await gastar_intentos(cliente_bd)
    transporte = ASGITransport(
        app=app_bd, raise_app_exceptions=False, client=("192.0.2.20", 50000)
    )

    async with AsyncClient(transport=transporte, base_url="https://prueba") as otra:
        assert (await ingresar(otra)).status_code == 200
    assert (await ingresar(cliente_bd)).status_code == 429


async def test_pasado_el_minuto_se_puede_otra_vez(
    monkeypatch, cliente_bd: AsyncClient, sesion_bd: AsyncSession
) -> None:
    await crear_usuario(sesion_bd)
    await gastar_intentos(cliente_bd)
    assert (await ingresar(cliente_bd)).status_code == 429

    # El reloj del almacén en memoria de limits, 61 s después.
    reloj = limits.storage.memory.time.time
    monkeypatch.setattr(
        limits.storage.memory, "time", SimpleNamespace(time=lambda: reloj() + 61)
    )

    assert (await ingresar(cliente_bd)).status_code == 200


async def test_la_ventana_es_movil(
    monkeypatch, cliente_bd: AsyncClient, sesion_bd: AsyncSession
) -> None:
    """Cuenta los intentos de los últimos 60 s, no de un minuto fijo: así nadie
    gasta 10 al final de un minuto y otros 10 al empezar el siguiente."""
    await crear_usuario(sesion_bd)
    corrimiento = {"s": 0.0}
    monkeypatch.setattr(
        limits.storage.memory,
        "time",
        SimpleNamespace(time=lambda: time.time() + corrimiento["s"]),
    )
    await gastar_intentos(cliente_bd, 5)
    corrimiento["s"] = 50
    await gastar_intentos(cliente_bd, 5)

    # 61 s después de los primeros: esos 5 ya salieron, los otros 5 no.
    corrimiento["s"] = 61
    for _ in range(5):
        assert (await ingresar(cliente_bd)).status_code == 200
    assert (await ingresar(cliente_bd)).status_code == 429


async def test_solo_el_login_tiene_limite(
    cliente_bd: AsyncClient, sesion_bd: AsyncSession
) -> None:
    await crear_usuario(sesion_bd)
    await gastar_intentos(cliente_bd, LIMITE - 1)
    assert (await ingresar(cliente_bd)).status_code == 200

    for _ in range(LIMITE + 5):
        assert (await cliente_bd.get("/api/me")).status_code == 200
    assert (await ingresar(cliente_bd)).status_code == 429


async def test_un_cuerpo_mal_armado_no_gasta_intentos(
    cliente_bd: AsyncClient, sesion_bd: AsyncSession
) -> None:
    await crear_usuario(sesion_bd)
    for _ in range(LIMITE + 5):
        respuesta = await cliente_bd.post("/api/auth/login", json={"username": "x"})
        assert respuesta.status_code == 422

    assert (await ingresar(cliente_bd)).status_code == 200
