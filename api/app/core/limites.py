"""Límite de peticiones por IP (B-09), con slowapi.

Por ahora solo en `POST /api/auth/login`: 10 en cualquier minuto desde la misma
IP (ventana móvil), cuente o no la clave. Frena a quien prueba muchas cuentas
desde un equipo; el bloqueo de cada cuenta (5 fallos, 15 minutos) sigue siendo
la barrera principal.

La cuenta vive en la memoria de cada proceso: con varios workers de gunicorn
cada uno lleva la suya (en la 117, con 2 workers, una IP puede llegar a unas 20
por minuto) y se pierde al reiniciar. Basta para el piloto; un límite exacto
pediría un almacén compartido (Redis) o el `limit_req` del nginx de borde.

La IP es la de `request.client`. Detrás del nginx de la 117 es la del cliente,
porque gunicorn corre con `--forwarded-allow-ips` y nginx reemplaza
`X-Forwarded-For` por `$remote_addr` (si la agregara al final de lo que mande el
cliente, uvicorn tomaría la primera y cualquiera podría inventarse la IP).
"""

import math
import time

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from slowapi import Limiter
from slowapi.errors import RateLimitExceeded

LIMITE_LOGIN = "10/minute"


def ip_cliente(request: Request) -> str:
    return request.client.host if request.client else "sin-ip"


# Uno solo por proceso: el decorador de slowapi se aplica al definir la ruta,
# antes de create_app(). Las pruebas lo vacían antes de cada una (conftest.py).
limitador = Limiter(
    key_func=ip_cliente,
    storage_uri="memory://",
    strategy="moving-window",
    # Retry-After lo pone el manejador de abajo, solo en el 429; así las rutas
    # limitadas no necesitan un parámetro `response`.
    headers_enabled=False,
)


def segundos_para_reintentar(request: Request) -> int:
    """Cuánto falta para que se libere un intento (1 como mínimo)."""
    limite = getattr(request.state, "view_rate_limit", None)
    if limite is None:
        return 60
    reinicio, _ = limitador.limiter.get_window_stats(limite[0], *limite[1])
    return max(1, math.ceil(reinicio - time.time()))


async def demasiadas_peticiones(request: Request, _: RateLimitExceeded) -> JSONResponse:
    """429 con el formato de error del contrato (`DemasiadasPeticiones`)."""
    return JSONResponse(
        status_code=429,
        content={
            "detail": "Demasiados intentos desde esta dirección; espera un momento",
            "codigo": "demasiadas_peticiones",
        },
        headers={"Retry-After": str(segundos_para_reintentar(request))},
    )


def registrar_limites(app: FastAPI) -> None:
    app.state.limiter = limitador
    app.add_exception_handler(RateLimitExceeded, demasiadas_peticiones)
