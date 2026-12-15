"""La matriz de docs/diseno/roles.md es la de la app (DoD 3 de la B-09).

Como test_diagrama.py: busca el archivo dos carpetas arriba de tests/ (la raíz
del repo, o / en el servicio `pruebas`, que monta docs/ en /docs).
"""

import pytest
from fastapi import FastAPI

from app.core.config import Settings
from app.main import create_app
from tests.matriz_roles import ARCHIVO, FIN, INICIO, filas, filas_del_archivo


@pytest.fixture
def app_real(settings_sin_base: Settings) -> FastAPI:
    return create_app(settings_sin_base)


def test_la_matriz_de_roles_esta_al_dia(app_real: FastAPI) -> None:
    if not ARCHIVO.is_file():
        pytest.fail(f"No encuentro {ARCHIVO}: corre las pruebas desde el repo completo")
    texto = ARCHIVO.read_text(encoding="utf-8")
    assert INICIO in texto
    assert FIN in texto

    assert filas_del_archivo(texto) == filas(app_real), (
        "La matriz de docs/diseno/roles.md no coincide con las rutas: "
        "rehazla desde api/ con `python -m tests.matriz_roles` y pasa prettier."
    )


def test_la_matriz_trae_todas_las_rutas(app_real: FastAPI) -> None:
    rutas = {fila[1] for fila in filas(app_real)}

    assert "`/api/auth/login`" in rutas
    assert "`/api/internal/labs`" in rutas
    assert len(filas(app_real)) >= 34
