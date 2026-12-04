# Guion: VS Code

| Dato              | Valor                                                               |
| ----------------- | ------------------------------------------------------------------- |
| Lección           | `m07/vscode` (la escribe la C-09)                                   |
| Archivo del video | `m07-vscode-es.mp4`                                                 |
| Graba             | Juan                                                                |
| Escena de OBS     | `Pantalla completa`                                                 |
| Duración estimada | **2 min 25 s** (≈ 197 palabras a 130 por minuto + 56 s de comandos) |

Conectar VS Code a Apolo con la extensión Remote - SSH para editar archivos;
que lo que corre en VS Code corre en el nodo de login, así que el cómputo va
por Slurm; y cerrar la conexión al terminar. El resumen de la C-09 sigue este
orden. El aviso de OnDemand es texto de la lección, no va en el video.

## Antes de grabar

- VS Code en el computador que graba, con la extensión **Remote - SSH** (de
  Microsoft) ya instalada, la interfaz en español y el tema oscuro de alto
  contraste. Zoom de la ventana en 150 % (Ctrl + `+`), para que la letra se lea
  como en la terminal. Comprobar al grabar los nombres de los menús en español
  (_Abrir carpeta_, _Cerrar conexión remota_); la paleta encuentra los comandos
  también por su nombre en inglés, así que `remote-ssh connect` sirve en los
  dos idiomas.
- Sin conexiones guardadas: la lista de **Remote Explorer** vacía.
- La cuenta de demostración del curso en la VM, con una carpeta `~/demo` y un
  script cualquiera adentro (por ejemplo, el `hola.sh` del guion del módulo 5).
- **Probar antes la primera conexión a la VM:** la primera vez, VS Code instala
  su servidor en la carpeta personal (`~/.vscode-server`) y para eso lo
  descarga. Si la VM no tiene salida a internet y falla, anotarlo para la C-09
  (también le pasaría al usuario en la práctica opcional).
- **En la edición:** cortar los momentos en que se escribe una contraseña (OBS
  en pausa) y la espera de la instalación del servidor; tapar la IP si sale en
  la huella.

## Guion

### 0:00 · Entrada

| Qué se dice                                                                                                                     | Qué se muestra                |
| ------------------------------------------------------------------------------------------------------------------------------- | ----------------------------- |
| «Hola. En este video vas a conectar VS Code a Apolo con Remote-SSH para editar tus archivos, y a ver para qué no debes usarlo.» | VS Code abierto, sin carpeta. |

### 0:10 · Conectarte

| Qué se dice                                                                                                                                                          | Qué se muestra                                                                                                                                                                                                                         |
| -------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| «Con la extensión Remote - SSH, VS Code abre tus carpetas de Apolo como si estuvieran en tu computador.»                                                             | Se señala la extensión Remote - SSH, ya instalada, en la vista de extensiones.                                                                                                                                                         |
| «Con Control Shift P buscas Remote-SSH, conectar al host, y escribes tu usuario arroba el servidor. Luego, Linux, la huella y tu contraseña, como en el módulo uno.» | Ctrl+Shift+P, se escribe `remote-ssh connect`, se elige conectar al host (_Connect to Host_) y `<usuario-demo>@apolo-training.apolo.eafit.edu.co`; **Linux**, la huella y la contraseña (en pausa). Instalación cortada en la edición. |

### 0:55 · Editar

| Qué se dice                                                                                                                       | Qué se muestra                                                                                                          |
| --------------------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------- |
| «Abajo a la izquierda te dice dónde estás conectado. Abre tu carpeta y edita como siempre; con Control S guardas en el servidor.» | Se señala el indicador `SSH: apolo-training…`; **Abrir carpeta** → `~/demo`; se cambia una línea de `hola.sh` y Ctrl+S. |
| «La terminal de VS Code también es una sesión en el clúster: desde ahí envías el trabajo con sbatch.»                             | Se abre la terminal integrada y se escribe `sbatch hola.sh`.                                                            |

### 1:40 · Para qué no

| Qué se dice                                                                                                                                                                                   | Qué se muestra                                                        |
| --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------- |
| «Todo lo que corre en VS Code corre en el login, que comparten todos. No calcules ahí, ni en su terminal ni con el botón de ejecutar: usa sbatch. Y no abras carpetas con miles de archivos.» | Texto sobre la pantalla (Canva): «Editar sí. Calcular, con `sbatch`». |

### 2:00 · Cerrar al terminar

| Qué se dice                                                                                                                                                         | Qué se muestra                                                                                                                                                                        |
| ------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| «Al terminar, cierra la conexión: clic en el indicador de abajo a la izquierda y Cerrar conexión remota. Si la dejas abierta, VS Code sigue corriendo en el login.» | Clic en el indicador `SSH: …` → **Cerrar conexión remota**; el indicador vuelve a estar vacío. Texto sobre la pantalla (Canva): «Cerrar conexión remota · _Close Remote Connection_». |

### 2:20 · Salida

| Qué se dice                                                                                       | Qué se muestra                                        |
| ------------------------------------------------------------------------------------------------- | ----------------------------------------------------- |
| «Si quieres, pruébalo con la VM de práctica; es opcional. Luego responde las preguntas de abajo.» | La sección «Práctica» de la lección en la plataforma. |

## Después de grabar

Borrar el ejemplo de la cuenta de demostración (`rm -r ~/demo`) y la conexión
guardada en **Remote Explorer**.

## Revisión

- [ ] Primera conexión de Remote - SSH a la VM probada con la cuenta de demostración.
- [ ] Revisado por Byron antes de grabar.
- [ ] Dura 5 minutos o menos ya editado.
