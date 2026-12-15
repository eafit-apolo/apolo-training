"""Por qué se cerró cada sesión y la alarma de reuso del refresh (B-09).

Hasta la B-09, un refresh de una sesión cerrada que volvía a llegar se trataba
igual sin importar quién la cerró: dentro de 30 s, 204 sin cookies; después,
401 con una fila `reuso_refresh` en la auditoría y todas las sesiones cerradas,
como si le hubieran robado el refresh. Eso era cierto solo para las sesiones
cerradas al rotar. Ahora cada cierre guarda su motivo, y solo «rotacion» (o una
sesión cerrada antes de la B-09, sin motivo) sigue esa regla; las demás
responden 401 `sin_sesion` enseguida y sin alarma.
"""

from datetime import timedelta
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path

import pytest
from fastapi import FastAPI
from httpx import AsyncClient
from sqlalchemy import func, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.seguridad import ahora
from app.models import Auditoria, Sesion, Usuario
from app.models.valores import MOTIVOS_CIERRE
from tests.ayuda_servicio import con_token
from tests.ayuda_sesion import CLAVE, con_csrf, crear_usuario, ingresar

NUEVA = "otra-clave-de-prueba-2"
MIGRACIONES = Path(__file__).resolve().parents[1] / "migrations" / "versions"


async def motivos(bd: AsyncSession, usuario: Usuario) -> list[str | None]:
    """Los motivos de las sesiones cerradas, en orden de creación."""
    filas = await bd.scalars(
        select(Sesion.motivo_cierre)
        .where(Sesion.usuario_id == usuario.id, Sesion.revocada_en.is_not(None))
        .order_by(Sesion.id)
    )
    return list(filas)


async def abiertas(bd: AsyncSession, usuario: Usuario) -> int:
    return await bd.scalar(
        select(func.count())
        .select_from(Sesion)
        .where(Sesion.usuario_id == usuario.id, Sesion.revocada_en.is_(None))
    )


async def alarmas(bd: AsyncSession) -> int:
    return await bd.scalar(
        select(func.count())
        .select_from(Auditoria)
        .where(Auditoria.accion == "reuso_refresh")
    )


async def renovar_con(cliente: AsyncClient, cookies: dict[str, str]):
    """Renueva con un refresh guardado antes (el de un navegador viejo)."""
    cliente.cookies.set("rt", cookies["rt"], path="/api/auth")
    cliente.cookies.set("csrf", cookies["csrf"])
    return await cliente.post(
        "/api/auth/refresh", headers={"X-CSRF-Token": cookies["csrf"]}
    )


# --- Cada cierre guarda su motivo ---------------------------------------------


async def test_rotar_guarda_rotacion(
    cliente_bd: AsyncClient, sesion_bd: AsyncSession
) -> None:
    usuario = await crear_usuario(sesion_bd)
    await ingresar(cliente_bd)

    await cliente_bd.post("/api/auth/refresh", headers=con_csrf(cliente_bd))

    assert await motivos(sesion_bd, usuario) == ["rotacion"]
    assert await abiertas(sesion_bd, usuario) == 1


async def test_logout_guarda_logout(
    cliente_bd: AsyncClient, sesion_bd: AsyncSession
) -> None:
    usuario = await crear_usuario(sesion_bd)
    await ingresar(cliente_bd)

    await cliente_bd.post("/api/auth/logout", headers=con_csrf(cliente_bd))

    assert await motivos(sesion_bd, usuario) == ["logout"]


async def test_cambiar_la_clave_cierra_las_otras_con_cambio_clave(
    crear_cliente, app_bd: FastAPI, cliente_bd: AsyncClient, sesion_bd: AsyncSession
) -> None:
    usuario = await crear_usuario(sesion_bd)
    await ingresar(crear_cliente(app_bd))
    await ingresar(cliente_bd)

    await cliente_bd.post(
        "/api/auth/cambiar-clave",
        json={"clave_actual": CLAVE, "clave_nueva": NUEVA},
        headers=con_csrf(cliente_bd),
    )

    assert await motivos(sesion_bd, usuario) == ["cambio_clave"]
    assert await abiertas(sesion_bd, usuario) == 1


async def test_la_baja_guarda_baja(
    vm: AsyncClient, cliente_bd: AsyncClient, sesion_bd: AsyncSession
) -> None:
    usuario = await crear_usuario(sesion_bd, "ana")
    await ingresar(cliente_bd, "ana")

    await vm.patch(
        "/api/internal/usuarios/ana", json={"activo": False}, headers=con_token()
    )

    assert await motivos(sesion_bd, usuario) == ["baja"]


async def test_el_reinicio_de_clave_guarda_reinicio_clave(
    crear_cliente, app_bd: FastAPI, cliente_bd: AsyncClient, sesion_bd: AsyncSession
) -> None:
    usuario = await crear_usuario(sesion_bd, "ana")
    await ingresar(crear_cliente(app_bd), "ana")
    await crear_usuario(sesion_bd, "diego", rol="admin")
    await ingresar(cliente_bd, "diego")

    await cliente_bd.post(
        "/api/admin/usuarios/ana/reiniciar-clave", headers=con_csrf(cliente_bd)
    )

    assert await motivos(sesion_bd, usuario) == ["reinicio_clave"]


# --- Un refresh de una sesión cerrada sin rotar: 401 sin alarma ----------------


async def test_el_refresh_despues_del_logout_da_401_sin_alarma(
    cliente_bd: AsyncClient, sesion_bd: AsyncSession
) -> None:
    usuario = await crear_usuario(sesion_bd)
    await ingresar(cliente_bd)
    viejas = dict(cliente_bd.cookies)
    await cliente_bd.post("/api/auth/logout", headers=con_csrf(cliente_bd))

    # Enseguida, dentro de los 30 s de gracia: ya no es 204.
    respuesta = await renovar_con(cliente_bd, viejas)

    assert respuesta.status_code == 401
    assert respuesta.json()["codigo"] == "sin_sesion"
    assert "set-cookie" not in respuesta.headers
    assert await alarmas(sesion_bd) == 0
    assert await motivos(sesion_bd, usuario) == ["logout"]


async def test_el_refresh_de_otro_equipo_tras_cambiar_la_clave_da_401_sin_alarma(
    crear_cliente, app_bd: FastAPI, cliente_bd: AsyncClient, sesion_bd: AsyncSession
) -> None:
    usuario = await crear_usuario(sesion_bd)
    otro_equipo = crear_cliente(app_bd)
    await ingresar(otro_equipo)
    await ingresar(cliente_bd)
    await cliente_bd.post(
        "/api/auth/cambiar-clave",
        json={"clave_actual": CLAVE, "clave_nueva": NUEVA},
        headers=con_csrf(cliente_bd),
    )
    # Un minuto después, fuera de la gracia: antes era la alarma.
    await sesion_bd.execute(
        update(Sesion)
        .where(Sesion.motivo_cierre == "cambio_clave")
        .values(revocada_en=ahora() - timedelta(minutes=1))
    )

    respuesta = await otro_equipo.post(
        "/api/auth/refresh", headers=con_csrf(otro_equipo)
    )

    assert respuesta.status_code == 401
    assert respuesta.json()["codigo"] == "sin_sesion"
    assert await alarmas(sesion_bd) == 0
    # La sesión de quien cambió la clave sigue abierta.
    assert await abiertas(sesion_bd, usuario) == 1
    assert (await cliente_bd.get("/api/me")).status_code == 200


async def test_el_refresh_tras_la_baja_da_401_sin_alarma(
    vm: AsyncClient, cliente_bd: AsyncClient, sesion_bd: AsyncSession
) -> None:
    await crear_usuario(sesion_bd, "ana")
    await ingresar(cliente_bd, "ana")
    await vm.patch(
        "/api/internal/usuarios/ana", json={"activo": False}, headers=con_token()
    )

    respuesta = await cliente_bd.post("/api/auth/refresh", headers=con_csrf(cliente_bd))

    assert respuesta.status_code == 401
    assert respuesta.json()["codigo"] == "sin_sesion"
    assert await alarmas(sesion_bd) == 0


async def test_el_refresh_tras_el_reinicio_de_clave_da_401_sin_alarma(
    crear_cliente, app_bd: FastAPI, cliente_bd: AsyncClient, sesion_bd: AsyncSession
) -> None:
    await crear_usuario(sesion_bd, "ana")
    navegador_de_ana = crear_cliente(app_bd)
    await ingresar(navegador_de_ana, "ana")
    await crear_usuario(sesion_bd, "diego", rol="admin")
    await ingresar(cliente_bd, "diego")
    await cliente_bd.post(
        "/api/admin/usuarios/ana/reiniciar-clave", headers=con_csrf(cliente_bd)
    )

    respuesta = await navegador_de_ana.post(
        "/api/auth/refresh", headers=con_csrf(navegador_de_ana)
    )

    assert respuesta.status_code == 401
    assert respuesta.json()["codigo"] == "sin_sesion"
    assert await alarmas(sesion_bd) == 0


# --- La rotación sigue con la regla de la B-03 -----------------------------------


async def test_el_reuso_cierra_las_demas_con_reuso_y_avisa_una_sola_vez(
    crear_cliente, app_bd: FastAPI, cliente_bd: AsyncClient, sesion_bd: AsyncSession
) -> None:
    usuario = await crear_usuario(sesion_bd)
    otro_equipo = crear_cliente(app_bd)
    await ingresar(otro_equipo)
    await ingresar(cliente_bd)
    viejas = dict(cliente_bd.cookies)
    await cliente_bd.post("/api/auth/refresh", headers=con_csrf(cliente_bd))
    await sesion_bd.execute(
        update(Sesion)
        .where(Sesion.motivo_cierre == "rotacion")
        .values(revocada_en=ahora() - timedelta(minutes=1))
    )

    robo = await renovar_con(crear_cliente(app_bd), viejas)

    assert robo.status_code == 401
    assert robo.json()["codigo"] == "token_invalido"
    assert await alarmas(sesion_bd) == 1
    assert await abiertas(sesion_bd, usuario) == 0
    assert sorted(await motivos(sesion_bd, usuario)) == ["reuso", "reuso", "rotacion"]
    # El otro equipo, cerrado por el reuso, ya no avisa otra vez.
    segundo = await otro_equipo.post("/api/auth/refresh", headers=con_csrf(otro_equipo))
    assert segundo.status_code == 401
    assert segundo.json()["codigo"] == "sin_sesion"
    assert await alarmas(sesion_bd) == 1


async def test_una_sesion_cerrada_antes_de_la_b09_sigue_la_regla_de_siempre(
    cliente_bd: AsyncClient, sesion_bd: AsyncSession
) -> None:
    usuario = await crear_usuario(sesion_bd)
    await ingresar(cliente_bd)
    viejas = dict(cliente_bd.cookies)
    await cliente_bd.post("/api/auth/refresh", headers=con_csrf(cliente_bd))
    # Como quedaron en la 117 las cerradas antes de la migración: sin motivo.
    await sesion_bd.execute(
        update(Sesion)
        .where(Sesion.motivo_cierre == "rotacion")
        .values(motivo_cierre=None, revocada_en=ahora() - timedelta(minutes=1))
    )

    respuesta = await renovar_con(cliente_bd, viejas)

    assert respuesta.status_code == 401
    assert respuesta.json()["codigo"] == "token_invalido"
    assert await alarmas(sesion_bd) == 1
    assert await abiertas(sesion_bd, usuario) == 0


async def test_una_sesion_sin_motivo_dentro_de_la_gracia_responde_204(
    cliente_bd: AsyncClient, sesion_bd: AsyncSession
) -> None:
    usuario = await crear_usuario(sesion_bd)
    await ingresar(cliente_bd)
    viejas = dict(cliente_bd.cookies)
    await cliente_bd.post("/api/auth/refresh", headers=con_csrf(cliente_bd))
    await sesion_bd.execute(
        update(Sesion)
        .where(Sesion.motivo_cierre == "rotacion")
        .values(motivo_cierre=None)
    )

    respuesta = await renovar_con(cliente_bd, viejas)

    assert respuesta.status_code == 204
    assert await alarmas(sesion_bd) == 0
    assert await abiertas(sesion_bd, usuario) == 1


# --- Los CHECK de la columna ----------------------------------------------------


async def test_un_motivo_desconocido_no_se_guarda(sesion_bd: AsyncSession) -> None:
    usuario = await crear_usuario(sesion_bd)
    sesion_bd.add(
        Sesion(
            usuario_id=usuario.id,
            refresh_hash="h" * 64,
            expira_en=ahora() + timedelta(days=7),
            revocada_en=ahora(),
            motivo_cierre="olvido",
        )
    )

    with pytest.raises(IntegrityError, match="ck_sesiones_motivo_cierre"):
        await sesion_bd.flush()


async def test_un_motivo_sin_cierre_no_se_guarda(sesion_bd: AsyncSession) -> None:
    usuario = await crear_usuario(sesion_bd)
    sesion_bd.add(
        Sesion(
            usuario_id=usuario.id,
            refresh_hash="h" * 64,
            expira_en=ahora() + timedelta(days=7),
            motivo_cierre="logout",
        )
    )

    with pytest.raises(IntegrityError, match="ck_sesiones_motivo_con_cierre"):
        await sesion_bd.flush()


def test_la_migracion_tiene_los_motivos_del_modelo() -> None:
    """La migración copia la lista: si MOTIVOS_CIERRE cambia, hace falta otra."""
    (archivo,) = MIGRACIONES.glob("*_86656e2cfa36_*.py")
    spec = spec_from_file_location("migracion_86656e2cfa36", archivo)
    modulo = module_from_spec(spec)
    spec.loader.exec_module(modulo)

    assert modulo.MOTIVOS == MOTIVOS_CIERRE
