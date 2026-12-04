# Guion: Archivos y transferencia

| Dato              | Valor                                                                   |
| ----------------- | ----------------------------------------------------------------------- |
| Lección           | [`m03/archivos`](../es/m03/archivos.md)                                 |
| Archivo del video | `m03-archivos-es.mp4`                                                   |
| Graba             | Juan                                                                    |
| Escena de OBS     | `Terminal` para la VM y el computador; `Pantalla completa` en FileZilla |
| Duración estimada | **3 min** (≈ 289 palabras a 130 por minuto + 49 s de comandos)          |

Dónde quedan los archivos y cuánto cabe en cada clúster, `du`, `quota`, `scp`,
`rsync -av` y FileZilla. Los comandos y el orden son los de las cinco partes
del resumen de la lección.

## Antes de grabar

- Dos ventanas de terminal con colores de fondo distintos, para que se vea
  dónde corre cada comando: una con una **sesión en la VM** con la cuenta de
  demostración del curso y otra **en el computador** que graba. En el
  computador, el prompt corto también (`export PS1='pc:\W\$ '`).
- En el computador, una carpeta de ejemplo, fuera de la toma:

  ```bash
  mkdir -p ~/demo-pc/resultados && cd ~/demo-pc
  printf 'Informe de prueba\n' > informe.txt
  for i in 1 2 3; do printf 'fila %s\n' "$i" > resultados/r$i.csv; done
  clear
  ```

- En la VM, una carpeta `~/demo` vacía (`mkdir -p ~/demo`).
- **`rsync` en la VM:** hoy no está (pedido a Byron en la V-06). Si sigue sin
  estar al grabar, la parte de `rsync` se graba contra el clúster con una
  cuenta de demostración, o se muestra el comando con texto sobre la terminal
  (Canva) sin correrlo.
- FileZilla instalado en el computador, con el gestor de sitios vacío.
- Una lámina en Canva con las cuotas de los dos clústeres, como las pestañas
  del resumen: Apolo II, cuota del grupo (aviso 180 GB, límite 200 GB),
  `quota -gs`; Apolo III, cuota tuya (aviso 150 GB, límite 200 GB, 7 días de
  gracia), `quota -s` y `/scratch/<usuario>`.
- **En la edición:** cortar los momentos en que se escribe una contraseña (OBS
  en pausa) y tapar la IP si sale en la pregunta de la huella de FileZilla.

## Guion

### 0:00 · Entrada

| Qué se dice                                                                                                                                                 | Qué se muestra                |
| ----------------------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------- |
| «Hola. En este video vas a ver cuánto espacio tienes en Apolo, y a subir y descargar archivos entre tu computador y el clúster con scp, rsync y FileZilla.» | La terminal de la VM, quieta. |

### 0:15 · Cuánto cabe

| Qué se dice                                                                                                                                                                               | Qué se muestra                                                                   |
| ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------- |
| «Tu carpeta personal tiene una cuota: en Apolo II, de tu grupo, con quota guion gs; en Apolo III, tuya, con quota guion s. Al llegar al límite no guardas nada más, ni desde un trabajo.» | La lámina de las cuotas, con «límite» resaltado al final.                        |
| «Para ver qué ocupa espacio, du. Con guion h guion d uno ves cada carpeta, también las ocultas, las que empiezan por punto.»                                                              | En la VM: `du -h -d 1 ~ \| sort -h`; se señala una carpeta con punto y el total. |

### 0:40 · Copiar con scp

| Qué se dice                                                                                                                                                       | Qué se muestra                                                                                            |
| ----------------------------------------------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------- |
| «Para copiar entre tu computador y el clúster, usa una terminal de tu computador, no la sesión en el clúster.»                                                    | Se pasa a la ventana del computador; se señala el prompt `pc:`.                                           |
| «Para subir: scp, el archivo, y tu usuario arroba el servidor, dos puntos y la carpeta. Lo que va después de los dos puntos se cuenta desde tu carpeta personal.» | Se escribe `scp informe.txt <usuario-demo>@apolo-training.apolo.eafit.edu.co:demo/`; contraseña en pausa. |
| «Para descargar, al revés. El punto del final quiere decir aquí.»                                                                                                 | Se escribe `scp <usuario-demo>@apolo-training.apolo.eafit.edu.co:demo/informe.txt .`                      |
| «Para una carpeta completa, scp guion r.»                                                                                                                         | Texto sobre la terminal (Canva): `scp -r <carpeta> <usuario>@<servidor>:<destino>/`.                      |

### 1:25 · Carpetas grandes con rsync

| Qué se dice                                                                                                                                                      | Qué se muestra                                                                                                       |
| ---------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------- |
| «Para carpetas grandes, rsync guion av. Ojo con la barra del final: con barra copia lo que hay adentro.»                                                         | Se escribe `rsync -av resultados/ <usuario-demo>@apolo-training.apolo.eafit.edu.co:demo/resultados/`; sale la lista. |
| «Si lo repites, solo manda lo que cambió. Por eso sirve para traer los resultados a medida que avanzan. Windows no trae rsync: ahí usa scp guion r o FileZilla.» | Se repite el mismo comando: ya no copia ningún archivo.                                                              |

### 2:05 · Con FileZilla, arrastrando

| Qué se dice                                                                                                                                                                                         | Qué se muestra                                                                                                                        |
| --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------- |
| «Si prefieres arrastrar, FileZilla sirve en Windows, macOS y Linux. Arriba escribes sftp dos puntos barra barra y el servidor, tu usuario, tu contraseña y el puerto veintidós, y Conexión rápida.» | Escena `Pantalla completa`: se llenan los cuatro campos (la contraseña en pausa) y se pulsa **Conexión rápida**; se acepta la huella. |
| «A la izquierda está tu computador y a la derecha el servidor. Arrastras de un lado al otro.»                                                                                                       | Se arrastra `informe.txt` de la izquierda a `demo` a la derecha.                                                                      |

### 2:45 · Salida

| Qué se dice                                                                                                                                                                                         | Qué se muestra                                        |
| --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------- |
| «Ahora, desde tu computador, descarga ida punto txt de la VM con scp, cámbiale el nombre a vuelta punto txt y súbelo a la misma carpeta. Luego, en la VM, corre apolo-training verificar archivos.» | La sección «Práctica» de la lección en la plataforma. |

## Después de grabar

Borrar las carpetas de ejemplo: `rm -r ~/demo` en la VM y `rm -r ~/demo-pc` en
el computador.

## Revisión

- [ ] `scp`, `rsync` y FileZilla probados contra la VM con la cuenta de demostración.
- [ ] Revisado por Byron antes de grabar.
- [ ] Dura 5 minutos o menos ya editado.
