"""Fixtures comunes.

Las pruebas que tocan PostgreSQL usan API_DATABASE_URL (en CI la pone el job
`api`; en local, el servicio `pruebas` de deploy/compose.dev.yaml). Si falta,
esas pruebas fallan con un mensaje claro en vez de saltarse: así nadie cree
que pasaron.
"""

import os
from collections.abc import AsyncIterator, Callable
from pathlib import Path

import pytest
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient
from pydantic import SecretStr
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.core.db import crear_engine, obtener_sesion
from app.core.limites import limitador
from app.main import create_app
from tests.ayuda_servicio import TOKEN

# Puerto 1 en localhost: nadie escucha ahí, así que la conexión falla al momento.
URL_SIN_BASE = "postgresql+asyncpg://nadie@localhost:1/nada"
# Solo para las pruebas (32 caracteres o más, como exige Settings).
SECRETO_PRUEBAS = "pruebas-" * 4


@pytest.fixture(autouse=True)
def limites_vacios() -> None:
    """Cada prueba empieza sin intentos contados (B-09): todas entran desde la
    misma IP de httpx y el límite de 10 logins por minuto es de todo el proceso."""
    limitador.reset()


@pytest.fixture
def settings_con_base(tmp_path: Path) -> Settings:
    if not os.environ.get("API_DATABASE_URL"):
        pytest.fail(
            "Falta API_DATABASE_URL. Corre las pruebas con "
            "`docker compose -f deploy/compose.dev.yaml run --rm pruebas` "
            "desde la raíz del repo (ver deploy/README.md)."
        )
    # Los videos que suba una prueba quedan en su carpeta temporal (B-05), y
    # la entrega es la de la 117 aunque tengas API_MEDIA_ENTREGA en el entorno.
    return Settings(
        version="pruebas",
        secreto=SECRETO_PRUEBAS,
        media_dir=tmp_path / "media",
        media_entrega="nginx",
    )


@pytest.fixture
def settings_sin_base(tmp_path: Path) -> Settings:
    return Settings(
        database_url=URL_SIN_BASE,
        db_timeout=2,
        version="pruebas",
        secreto=SECRETO_PRUEBAS,
        media_dir=tmp_path / "media",
        media_entrega="nginx",
    )


@pytest.fixture
async def crear_cliente() -> AsyncIterator[Callable[[FastAPI], AsyncClient]]:
    """Fábrica de clientes httpx contra una app, sin levantar un servidor."""
    apps: list[FastAPI] = []
    clientes: list[AsyncClient] = []

    def _crear(app: FastAPI) -> AsyncClient:
        apps.append(app)
        # raise_app_exceptions=False: que un 500 llegue como respuesta, igual
        # que lo vería el navegador, en vez de relanzar la excepción en la prueba.
        transporte = ASGITransport(app=app, raise_app_exceptions=False)
        # https: httpx no manda las cookies Secure (at, rt, csrf) por http.
        cliente = AsyncClient(transport=transporte, base_url="https://prueba")
        clientes.append(cliente)
        return cliente

    yield _crear
    for cliente in clientes:
        await cliente.aclose()
    for app in apps:
        await app.state.engine.dispose()


@pytest.fixture
def cliente(crear_cliente, settings_con_base: Settings) -> AsyncClient:
    return crear_cliente(create_app(settings_con_base))


@pytest.fixture
def cliente_sin_base(crear_cliente, settings_sin_base: Settings) -> AsyncClient:
    return crear_cliente(create_app(settings_sin_base))


@pytest.fixture
async def sesion_bd(settings_con_base: Settings) -> AsyncIterator[AsyncSession]:
    """Sesión dentro de una transacción que se deshace al final de la prueba.

    Lo que la prueba escriba (incluso con commit) no queda en la base: el
    commit de la sesión solo cierra un savepoint dentro de esa transacción.
    """
    engine = crear_engine(settings_con_base)
    async with engine.connect() as conexion:
        transaccion = await conexion.begin()
        sesion = AsyncSession(
            bind=conexion,
            join_transaction_mode="create_savepoint",
            expire_on_commit=False,
        )
        try:
            yield sesion
        finally:
            await sesion.close()
            await transaccion.rollback()
    await engine.dispose()


@pytest.fixture
def app_bd(settings_con_base: Settings, sesion_bd: AsyncSession) -> FastAPI:
    """App cuyas rutas usan la sesión de `sesion_bd`: lo que escriban se deshace
    al final de la prueba, y la prueba ve lo mismo que la app."""
    app = create_app(settings_con_base)

    async def _misma_sesion() -> AsyncIterator[AsyncSession]:
        yield sesion_bd

    app.dependency_overrides[obtener_sesion] = _misma_sesion
    return app


@pytest.fixture
def cliente_bd(crear_cliente, app_bd: FastAPI) -> AsyncClient:
    return crear_cliente(app_bd)


@pytest.fixture
def settings_con_token(settings_con_base: Settings) -> Settings:
    """La configuración de pruebas con el token de servicio (B-07, B-08)."""
    # model_copy no valida: el token va ya como SecretStr.
    return settings_con_base.model_copy(update={"token_servicio": SecretStr(TOKEN)})


@pytest.fixture
def vm(crear_cliente, settings_con_token: Settings, sesion_bd: AsyncSession):
    """Cliente de la VM de práctica: la app con token, sobre la sesión de la
    prueba. El token se pasa en cada pedido (`tests/ayuda_servicio.py`)."""
    app = create_app(settings_con_token)

    async def _misma_sesion():
        yield sesion_bd

    app.dependency_overrides[obtener_sesion] = _misma_sesion
    return crear_cliente(app)
