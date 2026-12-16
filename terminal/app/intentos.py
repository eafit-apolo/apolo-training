"""Límite de claves erradas por usuario (T-07).

Todas las terminales de la plataforma llegan a la VM de práctica desde la IP
de la 117, y esa IP está en la lista blanca de fail2ban de la 116 (I-09): si
fail2ban la bloqueara, cortaría la terminal a todos. Por eso el límite lo pone
el gateway, por usuario, con la misma regla que fail2ban y que el login de la
plataforma: 5 claves erradas en 10 minutos bloquean 15 minutos.

sshd deja probar varias claves por conexión (MaxAuthTries, 6 por defecto) y
sin este límite bastaba reabrir la terminal para tener otras tantas.

Vive en memoria, como el registro de sesiones (un solo proceso): si el gateway
se reinicia, los contadores vuelven a cero.
"""

import logging
import math
import time
from collections.abc import Callable

log = logging.getLogger("terminal")


class LimiteIntentos:
    def __init__(
        self,
        maximo: int = 5,
        ventana: float = 10 * 60,
        bloqueo: float = 15 * 60,
        reloj: Callable[[], float] = time.monotonic,
    ) -> None:
        self.maximo = maximo
        self.ventana = ventana
        self.bloqueo = bloqueo
        self._reloj = reloj
        # Momentos de los fallos recientes y fin del bloqueo, por usuario.
        self._fallos: dict[str, list[float]] = {}
        self._bloqueado_hasta: dict[str, float] = {}

    def fallo(self, usuario: str) -> None:
        """Una clave errada. Al llegar al máximo dentro de la ventana, bloquea."""
        ahora = self._reloj()
        recientes = [
            t for t in self._fallos.get(usuario, []) if ahora - t < self.ventana
        ]
        recientes.append(ahora)
        if len(recientes) >= self.maximo:
            # Como en la plataforma: al bloquear, el contador vuelve a cero.
            self._bloqueado_hasta[usuario] = ahora + self.bloqueo
            recientes = []
            log.warning("bloqueo usuario=%s claves_erradas=%d", usuario, self.maximo)
        self._fallos[usuario] = recientes

    def exito(self, usuario: str) -> None:
        """Entró: los fallos anteriores ya no cuentan."""
        self._fallos.pop(usuario, None)

    def minutos_restantes(self, usuario: str) -> int:
        """0 si puede intentar; si no, los minutos (redondeados hacia arriba)."""
        hasta = self._bloqueado_hasta.get(usuario)
        if hasta is None:
            return 0
        resta = hasta - self._reloj()
        if resta <= 0:
            del self._bloqueado_hasta[usuario]
            return 0
        return math.ceil(resta / 60)
