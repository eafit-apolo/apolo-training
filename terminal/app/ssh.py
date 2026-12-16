"""Conexión SSH a la VM de práctica con keyboard-interactive.

El servidor (sshd con PAM) manda las preguntas: «Password:» y, en el primer
ingreso, las de cambio de clave. El gateway las muestra en la terminal del
navegador y devuelve lo que el usuario escribe. No guarda ni registra las
respuestas: solo existen en memoria mientras dura la autenticación.

Cada clave errada cuenta en el límite por usuario (intentos.LimiteIntentos):
con el usuario bloqueado, ni siquiera se abre la conexión.
"""

from typing import Protocol

import asyncssh

from app.config import Settings
from app.intentos import LimiteIntentos


def aviso_bloqueo(minutos: int) -> str:
    """Lo que ve el usuario bloqueado, en los dos idiomas (como el banner)."""
    return (
        f"\r\nDemasiadas claves erradas: espera {minutos} min para volver a intentarlo."
        f"\r\nToo many wrong passwords: try again in {minutos} min.\r\n"
    )


class Terminal(Protocol):
    """Lo que la conexión necesita del lado del navegador (ver sesion.Sesion)."""

    async def mostrar(self, texto: str) -> None: ...

    async def pedir(self, pregunta: str, eco: bool) -> str: ...


class _Cliente(asyncssh.SSHClient):
    """asyncssh llama a estos métodos durante la autenticación."""

    def __init__(
        self, terminal: Terminal, usuario: str, limite: LimiteIntentos
    ) -> None:
        self._terminal = terminal
        self._usuario = usuario
        self._limite = limite
        # El aviso de sshd (Banner, /etc/issue.net), pendiente de mostrar.
        self._banner = ""
        # True desde que se mandan respuestas hasta saber si sirvieron.
        self._respuesta_pendiente = False
        # sshd cortó la conexión justo después de una clave errada.
        self.corto_por_claves = False

    def _contar_si_fallo(self) -> None:
        """Había respuestas en camino y no entró: era una clave errada."""
        if self._respuesta_pendiente:
            self._respuesta_pendiente = False
            self._limite.fallo(self._usuario)

    def auth_completed(self) -> None:
        self._respuesta_pendiente = False
        self._limite.exito(self._usuario)

    def connection_lost(self, exc: Exception | None) -> None:
        # sshd corta después de la última clave errada (MaxAuthTries).
        self.corto_por_claves = self._respuesta_pendiente
        self._contar_si_fallo()

    def auth_banner_received(self, msg: str, lang: str) -> None:
        # Llega antes de la primera pregunta. Este método no es async: se
        # guarda y se muestra junto con la pregunta.
        self._banner += msg

    async def kbdint_auth_requested(self) -> str | None:
        # asyncssh la llama al empezar cada intento: si el anterior mandó
        # respuestas, falló (si hubiera servido, no habría otro intento).
        self._contar_si_fallo()
        minutos = self._limite.minutos_restantes(self._usuario)
        if minutos:
            # None: no intentar más. asyncssh cierra con PermissionDenied.
            await self._terminal.mostrar(aviso_bloqueo(minutos))
            return None
        # Cadena vacía: que el servidor decida qué preguntar (PAM).
        return ""

    async def kbdint_challenge_received(
        self,
        name: str,
        instructions: str,
        lang: str,
        prompts: list[tuple[str, bool]],
    ) -> list[str]:
        # Otra pregunta dentro del mismo intento (el cambio de clave del primer
        # ingreso): las respuestas anteriores fueron aceptadas.
        self._respuesta_pendiente = False
        if self._banner:
            # xterm necesita \r\n; el banner puede traer \n o \r\n.
            texto = self._banner.replace("\r\n", "\n").replace("\n", "\r\n")
            self._banner = ""
            await self._terminal.mostrar(texto)
        # instructions trae avisos de PAM, como el de clave vencida.
        if instructions:
            await self._terminal.mostrar(instructions.replace("\n", "\r\n"))
        # Cada pregunta viene con su eco: False para contraseñas.
        respuestas = [
            await self._terminal.pedir(pregunta, eco) for pregunta, eco in prompts
        ]
        self._respuesta_pendiente = True
        return respuestas


async def conectar_ssh(
    settings: Settings, username: str, terminal: Terminal, *, limite: LimiteIntentos
) -> asyncssh.SSHClientConnection:
    """Abre SSH a la VM de práctica como `username`.

    El host, el puerto y la llave del servidor salen de la configuración; el
    usuario, de la sesión de la plataforma. Nada de esto lo elige el navegador.
    """
    minutos = limite.minutos_restantes(username)
    if minutos:
        await terminal.mostrar(aviso_bloqueo(minutos))
        raise asyncssh.PermissionDenied("usuario bloqueado por claves erradas")
    cliente = _Cliente(terminal, username, limite)
    try:
        conexion, _ = await asyncssh.create_connection(
            lambda: cliente,
            settings.ssh_host,
            settings.ssh_puerto,
            username=username,
            known_hosts=settings.known_hosts,
            # Solo la contraseña que escribe el usuario: sin llaves ni agente.
            preferred_auth="keyboard-interactive",
            client_keys=None,
            agent_path=None,
            # Sin connect_timeout: en asyncssh incluye la autenticación, o sea,
            # el tiempo que el usuario tarda en escribir la clave (y en el primer
            # ingreso, la clave nueva dos veces). login_timeout cuenta solo desde
            # que hay conexión; 120 s, igual que LoginGraceTime de sshd.
            login_timeout=120,
        )
    except asyncssh.DisconnectError as exc:
        # OpenSSH corta tras MaxAuthTries con un error de protocolo («Too many
        # authentication failures»): para el usuario es una clave errada.
        if cliente.corto_por_claves:
            raise asyncssh.PermissionDenied(str(exc)) from exc
        raise
    return conexion
