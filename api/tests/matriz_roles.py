"""Matriz de roles de docs/diseno/roles.md (B-09), sacada del OpenAPI de la app.

Una fila por operación, con quién la puede usar según su `x-roles` (el mismo de
api/openapi.yaml, lo revisa test_roles.py). La compara test_matriz_roles.py.
Si agregas o cambias una ruta, rehaz la tabla desde api/ y pasa prettier:

    python -m tests.matriz_roles
    pre-commit run prettier --files ../docs/diseno/roles.md
"""

import sys
from pathlib import Path

from fastapi import FastAPI

from app.core.config import Settings
from app.main import create_app
from tests.test_roles import CON_CAMBIO_PENDIENTE, CON_REFRESH, operaciones

ARCHIVO = Path(__file__).resolve().parents[2] / "docs" / "diseno" / "roles.md"
INICIO = "<!-- matriz-inicio: la escribe python -m tests.matriz_roles -->"
FIN = "<!-- matriz-fin -->"
COLUMNAS = (
    "Método",
    "Ruta",
    "Operación",
    "Sin sesión",
    "Estudiante",
    "Instructor",
    "Admin",
    "VM",
    "Clave temporal",
)
# Orden de las columnas de roles, con el valor de x-roles que les toca.
ROLES_COLUMNA = ("publico", "estudiante", "instructor", "admin", "servicio")
ORDEN_METODOS = ("GET", "POST", "PUT", "PATCH", "DELETE")


def filas(app: FastAPI) -> list[tuple[str, ...]]:
    def orden(clave: tuple[str, str]) -> tuple[str, int]:
        metodo, ruta = clave
        return ruta, ORDEN_METODOS.index(metodo)

    ops = operaciones(app)
    resultado = []
    for clave in sorted(ops, key=orden):
        op = ops[clave]
        metodo, ruta = clave
        permitidos = set(op["x-roles"])
        marcas = tuple("sí" if rol in permitidos else "" for rol in ROLES_COLUMNA)
        temporal = "sí" if clave in CON_CAMBIO_PENDIENTE | CON_REFRESH else ""
        resultado.append(
            (metodo, f"`{ruta}`", f"`{op['operationId']}`", *marcas, temporal)
        )
    return resultado


def tabla(app: FastAPI) -> str:
    def linea(celdas: tuple[str, ...]) -> str:
        return "| " + " | ".join(celdas) + " |"

    separador = tuple(
        "---" if columna in ("Método", "Ruta", "Operación") else ":-:"
        for columna in COLUMNAS
    )
    return "\n".join([linea(COLUMNAS), linea(separador), *map(linea, filas(app))])


def filas_del_archivo(texto: str) -> list[tuple[str, ...]]:
    """Las filas de la tabla entre las dos marcas, sin el encabezado."""
    bloque = texto.split(INICIO, 1)[1].split(FIN, 1)[0]
    lineas = [linea.strip() for linea in bloque.splitlines() if linea.strip()]
    return [
        tuple(celda.strip() for celda in linea.strip("|").split("|"))
        for linea in lineas[2:]
    ]


def app_sin_base() -> FastAPI:
    return create_app(
        Settings(
            database_url="postgresql+asyncpg://nadie@localhost:1/nada",
            secreto="matriz-" * 5,
        )
    )


def escribir() -> None:
    texto = ARCHIVO.read_text(encoding="utf-8")
    antes, resto = texto.split(INICIO, 1)
    despues = resto.split(FIN, 1)[1]
    nuevo = f"{antes}{INICIO}\n\n{tabla(app_sin_base())}\n\n{FIN}{despues}"
    ARCHIVO.write_text(nuevo, encoding="utf-8")
    sys.stdout.write(
        f"Escrita la matriz en {ARCHIVO}; pasa prettier antes del commit.\n"
    )


if __name__ == "__main__":
    escribir()
