---
id: m03/archivos
titulo: Archivos y transferencia
orden: 1
duracion: 8
video: m03-archivos
practicas: [archivos]
quiz:
  # ─── Pregunta 1: scp frente a rsync ────────────────────────────────────────

  - clave: m03-rsync
    enunciado: >-
      Tienes en tu computador una carpeta de resultados de 30 GB que vas a
      seguir actualizando, y la quieres también en el clúster. ¿Cómo la copias?

    opciones:
      # Correcta
      - texto: >-
          Con `rsync -av`: la primera vez copia todo y las siguientes, solo lo
          que cambió.
        correcta: true

      # Incorrecta
      - texto: Con `scp`, sin `-r`, para que copie solo los archivos nuevos.

      # Incorrecta
      - texto: Con `cp -r`, desde la terminal del clúster.

    explicacion: >-
      `scp -r` también copia la carpeta, pero cada vez la manda completa.
      `rsync -av` compara las dos copias y solo manda lo que cambió; si la
      copia se corta, al repetirla no vuelve a mandar lo que ya llegó. Sin
      `-r`, `scp` no copia carpetas, y `cp` copia dentro de una misma máquina:
      desde el clúster no ve los archivos de tu computador. En Windows, que no
      trae `rsync`, usa `scp -r` o FileZilla.

  # ─── Pregunta 2: qué pasa al llegar al límite de la cuota ──────────────────

  - clave: m03-cuota
    enunciado: >-
      Tu carpeta personal llegó al límite de la cuota. ¿Qué pasa?

    opciones:
      # Correcta
      - texto: >-
          No puedes guardar nada más: las copias y los trabajos que escriben
          archivos fallan con `Disk quota exceeded` hasta que liberes espacio.
        correcta: true

      # Incorrecta
      - texto: >-
          Nada grave: el sistema borra tus archivos más viejos para hacer
          espacio.

      # Incorrecta
      - texto: >-
          Tus trabajos siguen igual; solo no puedes subir archivos nuevos con
          `scp`.

    explicacion: >-
      Al llegar al límite no se puede escribir nada más en tu carpeta personal,
      tampoco desde un trabajo de Slurm: su archivo de salida queda incompleto
      o el programa falla. Nada se borra solo. Busca qué pesa con `du`, borra
      lo que no necesites y descarga a tu computador lo que quieras guardar.
      Mejor no esperar al límite: al pasar el aviso de la cuota empieza a
      correr un plazo de gracia.
---

## Objetivos

Al terminar podrás:

- Saber dónde quedan tus archivos en tu clúster y cuánto espacio tienes.
- Ver cuánto ocupa una carpeta y cuánto te queda de cuota.
- Subir y descargar archivos y carpetas con `scp` y `rsync`, o con FileZilla si
  prefieres arrastrarlos.

## Resumen

### 1. Dónde quedan tus archivos y cuánto cabe

::: apolo2

Tu carpeta personal (`/home/<usuario>`) está en un servidor de almacenamiento:
la ves igual desde el nodo de login y desde los nodos de cómputo.

- **La cuota es de tu grupo**, no solo tuya: la comparten todos los usuarios de
  tu grupo principal, el que te muestra `id -gn`. Lo habitual es un aviso a los
  180 GB y un límite de 200 GB para todo el grupo.
- Si el grupo pasa el aviso, todavía puede guardar archivos durante un plazo
  de gracia; al cumplirse el plazo o al llegar al límite, nadie del grupo puede
  guardar nada más.
- `/scratch` y las carpetas compartidas (`/shared-dirs`) no vienen con la
  cuenta: si las necesitas, pídelas a `apolo@eafit.edu.co`.

:::

::: apolo3

Tu carpeta personal (`/home/<usuario>`) está en el nodo maestro del clúster:
la ves igual desde el nodo de login y desde los nodos de cómputo.

- **La cuota es tuya:** un aviso a los 150 GB y un límite de 200 GB.
- Si pasas el aviso, tienes 7 días para volver a bajar de 150 GB; al cumplirse
  el plazo o al llegar a 200 GB, ya no puedes guardar nada más.
- Para los datos grandes de tus trabajos está `/scratch/<usuario>`, que solo
  tú puedes abrir, con su propia cuota: un aviso a los 250 GB y un límite de
  300 GB. No viene con todas las cuentas: si `ls -d /scratch/$USER` dice que
  no existe, pídela a `apolo@eafit.edu.co`.

:::

### 2. Cuánto ocupan tus archivos y cuánto te queda

```bash
du -sh <carpeta>          # cuánto ocupa una carpeta, con todo lo que tiene
du -h -d 1 ~ | sort -h    # cuánto ocupa cada carpeta de tu carpeta personal
```

Lo que más llena la carpeta personal suele estar en carpetas ocultas, las que
empiezan por punto: `.conda` (los ambientes del módulo 8), `.cache` y
`.vscode-server` (módulo 7). `du -h -d 1` también las cuenta, y su última línea
es el total.

::: apolo2

```bash
quota -gs
```

```text
Disk quotas for group <grupo> (gid <número>):
     Filesystem   space   quota   limit   grace   files   quota   limit   grace
<servidor>:/export/home/<carpeta>
                    37G    180G    200G             412k       0       0
```

- `quota -s`, sin la `g`, no muestra nada: en Apolo II la cuota es del grupo.
- Sale un bloque por cada grupo al que perteneces; el que cuenta es el de tu
  grupo principal (`id -gn`). Si un grupo dice `no limited resources used`, no
  está usando espacio.
- `space` es lo que usa todo tu grupo; `quota`, el aviso; `limit`, el límite, y
  `grace`, el plazo que le queda al grupo si pasó el aviso. `files` cuenta los
  archivos, que aquí no tienen límite (`0`).
- No te preocupes por la ruta de `Filesystem`: es el disco donde están todas
  las carpetas personales y puede mostrar la de otro usuario.

:::

::: apolo3

```bash
quota -s
```

```text
Disk quotas for user <usuario> (uid <número>):
     Filesystem   space   quota   limit   grace   files   quota   limit   grace
/dev/mapper/vg_homes-lv_homes
                  9899M    150G    200G           60665       0       0
/dev/mapper/vg_scratch-lv_scratch
                   272K    250G    300G            2419       0       0
```

- La línea de `homes` es tu carpeta personal y la de `scratch`, tu
  `/scratch/<usuario>`.
- `space` es lo que usas; `quota`, el aviso; `limit`, el límite, y `grace`, el
  plazo que te queda si pasaste el aviso. `files` cuenta tus archivos, que aquí
  no tienen límite (`0`).

:::

En la VM de práctica no hay cuota: allá `quota` no existe.

### 3. Copiar con scp

Se copia **desde una terminal de tu computador** (PowerShell, Terminal o la de
tu escritorio, como en el módulo 1), no desde tu sesión en el clúster: si estás
conectado, abre otra ventana. Con la VPN encendida, como siempre.

```bash
scp <archivo> <usuario>@<servidor>:<carpeta>/      # sube un archivo
scp <usuario>@<servidor>:<ruta>/<archivo> .        # lo descarga aquí
scp -r <carpeta> <usuario>@<servidor>:<destino>/   # sube una carpeta completa
```

- `<servidor>` es el de tu clúster (`apolo.eafit.edu.co` en Apolo II,
  `apolo-3.eafit.edu.co` en Apolo III) o el de la VM de práctica. Cada `scp`
  te pide la contraseña de ese servidor.
- Lo que va después de los dos puntos es una ruta en el servidor, contada desde
  tu carpeta personal: `resultados/a.csv` es `~/resultados/a.csv`. No la
  empieces con `/`.
- El `.` del final quiere decir «aquí»: la carpeta donde estás en tu
  computador.
- Para copiar una carpeta hace falta `-r`.

### 4. Carpetas grandes con rsync

```bash
rsync -av <carpeta>/ <usuario>@<servidor>:<destino>/   # sube lo que hay dentro
rsync -av <usuario>@<servidor>:<carpeta>/ <destino>/   # lo descarga
```

- `-a` entra a las subcarpetas y conserva las fechas y los permisos; `-v`
  muestra cada archivo que copia.
- Si lo repites, `rsync` solo manda lo que cambió, y si la copia se corta, al
  repetirla no vuelve a mandar lo que ya llegó. Por eso sirve para carpetas
  grandes y para traer los resultados de un trabajo a medida que avanza.
- **La barra del final importa:** `<carpeta>/` copia lo que hay adentro;
  `<carpeta>`, sin barra, copia la carpeta misma y queda
  `<destino>/<carpeta>/`.
- Windows no trae `rsync`: usa `scp -r` o FileZilla.

### 5. Con FileZilla, arrastrando

FileZilla sirve en Windows, macOS y Linux. Bájalo de su página oficial,
`filezilla-project.org` (FileZilla Client); si el instalador te ofrece otros
programas, recházalos.

1. En la barra de arriba escribe en **Servidor** `sftp://<servidor>`, y tu
   usuario, tu contraseña y el puerto `22`.
2. Pulsa **Conexión rápida**. La primera vez te muestra la huella del servidor:
   acéptala, como en el módulo 1.
3. A la izquierda está tu computador y a la derecha el servidor, empezando por
   tu carpeta personal. Arrastra los archivos de un lado al otro.

## Práctica

`apolo-training preparar` (módulo 2) dejó en la VM de práctica un archivo
`ida.txt` con un código que es solo tuyo. Lo vas a descargar a tu computador y
a subirlo de vuelta con otro nombre.

1. En la VM de práctica (`apolo-training.apolo.eafit.edu.co`), mira que esté:

   ```bash
   ls ~/apolo-training/archivos
   ```

   ```text
   ida.txt  LEEME.txt
   ```

2. En una terminal **de tu computador** (la terminal de la plataforma es una
   sesión en la VM: aquí no sirve), descárgalo:

   ```bash
   scp <usuario>@apolo-training.apolo.eafit.edu.co:apolo-training/archivos/ida.txt .
   ```

3. Cámbiale el nombre, también en tu computador. Sirve igual en PowerShell,
   macOS y Linux:

   ```bash
   mv ida.txt vuelta.txt
   ```

4. Súbelo a la misma carpeta:

   ```bash
   scp vuelta.txt <usuario>@apolo-training.apolo.eafit.edu.co:apolo-training/archivos/
   ```

   Los pasos 2 a 4 también se pueden hacer con FileZilla.

5. En la VM, mira cuánto ocupa el material del curso:

   ```bash
   du -sh ~/apolo-training
   ```

6. Verifica, en la VM:

   ```bash
   apolo-training verificar archivos
   ```

   ```text
   [APROBADO] Descargaste y subiste el archivo: ya sabes mover archivos entre tu computador y el clúster.
   ```

## Si algo falla

- **Corriste el `scp` en la terminal de la VM o en la de la plataforma:** el
  archivo se copia dentro de la misma VM y nunca pasa por tu computador. Corre
  los pasos 2 a 4 en una terminal de tu computador.
- **`scp: <ruta>: No such file or directory`, al descargar:** esa ruta no
  existe en el servidor. Revísala en la VM con `ls` y fíjate en las mayúsculas.
  Va después de los dos puntos y sin `/` al principio: `/apolo-training/…` la
  busca fuera de tu carpeta personal.
- **`scp: dest open "<carpeta>/": Failure` y
  `scp: failed to upload file …`, al subir:** la carpeta de destino no existe
  en el servidor; revisa el nombre. Con un `scp` más viejo (el de algunos
  Windows 10) el mensaje es `scp: <carpeta>/: Not a directory`.
- **`scp: local "<carpeta>" is not a regular file`:** para copiar una carpeta
  hace falta `scp -r`.
- **`scp` no dio error, pero el archivo no llegó y en tu computador apareció
  uno llamado `<usuario>@<servidor>`:** te faltaron los dos puntos después del
  servidor. Borra ese archivo y repite con `:` al final del servidor.
- **`WARNING: connection is not using a post-quantum key exchange algorithm`:**
  es un aviso de las versiones más nuevas de SSH, no un error: la copia
  funciona igual.
- **`rsync` no se encuentra en tu computador** (`command not found`, o en
  PowerShell «no se reconoce como nombre de un cmdlet»): Windows no lo trae.
  Usa `scp -r` o FileZilla.
- **`bash: line 1: rsync: command not found` y
  `rsync error: remote command not found (code 127)`:** el que no tiene
  `rsync` es el servidor. Pasa en la VM de práctica: allá usa `scp`.
- **`Disk quota exceeded`, al copiar o en la salida de un trabajo:** llegaste
  al límite de la cuota. Busca qué pesa con `du -h -d 1 ~ | sort -h`, borra lo
  que no necesites y descarga lo que quieras guardar. En Apolo II la cuota es
  del grupo: puede que la haya llenado otra persona del grupo.
- **En Apolo II, `quota -s` no muestra nada:** es normal, la cuota es del
  grupo. Usa `quota -gs`.
- **`quota: command not found` en la VM de práctica:** allá no hay cuota;
  pruébalo en tu clúster.
- **`No encuentro ~/apolo-training/archivos/ida.txt. Corre: apolo-training preparar`:**
  corre `apolo-training preparar` en la VM: genera `ida.txt` sin tocar tus
  otros archivos.
- **`Descarga … a tu computador, cámbiale el nombre a vuelta.txt y súbelo a …`:**
  `vuelta.txt` no está en `~/apolo-training/archivos/`. Si lo subiste con
  FileZilla, revisa que no haya quedado suelto en tu carpeta personal.
- **`… vuelta.txt no tiene el código de tu ida.txt`:** subiste otro archivo, o
  un `ida.txt` de antes. Descárgalo de nuevo y repite los pasos 3 y 4.

¿Sigue sin funcionar? Escribe a `apolo@eafit.edu.co` con tu usuario, el comando
que corriste y el mensaje de error.
