---
id: m09/cierre
titulo: Cierre y quiz final
orden: 1
duracion: 5
quiz_final: true
quiz:
  # ─── Pregunta 1 · Conexión: la huella del servidor cambió ─────────────────

  - clave: m09-huella
    enunciado: >-
      Un día, al conectarte a tu clúster, `ssh` dice
      `REMOTE HOST IDENTIFICATION HAS CHANGED` y no te deja entrar. ¿Qué haces?
    opciones:
      - texto: Borro la huella guardada con `ssh-keygen -R` y vuelvo a conectarme.
      - texto: No sigo y le escribo al equipo de Apolo.
        correcta: true
      - texto: Acepto la huella nueva, como la primera vez que me conecté.
      - texto: Apago la VPN y vuelvo a intentarlo sin ella.
    explicacion: >-
      La huella identifica al servidor. Si cambia sin aviso, puede que no estés
      hablando con el servidor de Apolo, y lo que escribas, como tu contraseña,
      le llegaría a otro. Borrar la huella o aceptar la nueva quita justo esa
      protección, y sin la VPN no llegas al clúster. El equipo de Apolo te
      confirma si hubo un cambio.

  # ─── Pregunta 2 · Terminal y Linux: buscar un texto en una carpeta ────────

  - clave: m09-grep
    enunciado: >-
      Tienes una carpeta `resultados/` con muchos archivos y quieres saber en
      cuáles aparece la palabra `ERROR`. ¿Qué comando usas?
    opciones:
      - texto: "`cat resultados/ ERROR`"
      - texto: "`ls -l resultados/ > ERROR`"
      - texto: "`grep -r ERROR resultados/`"
        correcta: true
      - texto: "`grep ERROR resultados`"
    explicacion: >-
      `grep` busca un texto, y con `-r` entra en la carpeta y en sus
      subcarpetas: muestra cada archivo y la línea donde lo encontró. Sin `-r`,
      `grep` responde que `resultados` es una carpeta. `cat` solo muestra
      archivos, y `>` guarda la salida de un comando en un archivo: aquí
      crearía uno llamado `ERROR`.

  # ─── Pregunta 3 · Archivos y transferencia: bajar un resultado ────────────

  - clave: m09-scp
    enunciado: >-
      Tu trabajo dejó `salida.csv` en tu carpeta personal del clúster y lo
      quieres en tu computador. ¿Qué haces?
    opciones:
      - texto: >-
          En una terminal de tu computador:
          `scp <usuario>@<servidor>:salida.csv .`
        correcta: true
      - texto: "En la terminal del clúster: `scp salida.csv .`"
      - texto: >-
          En una terminal de tu computador:
          `scp <usuario>@<servidor> salida.csv .`
      - texto: "En la terminal del clúster: `rsync -av salida.csv ~/`"
    explicacion: >-
      Las copias se corren en tu computador: el clúster no ve los archivos de
      tu computador. Los dos puntos después del servidor dicen que el archivo
      está allá; sin ellos, `scp` toma `<usuario>@<servidor>` como el nombre de
      un archivo de tu propio computador. El punto del final es la carpeta
      donde estás.

  # ─── Pregunta 4 · Software con módulos: una versión exacta ────────────────

  - clave: m09-version
    enunciado: >-
      `module avail` muestra dos versiones de un programa: `programa/1.4 (D)` y
      `programa/2.0`. Tu cálculo necesita la 2.0. ¿Qué escribes?
    opciones:
      - texto: "`module load programa`"
      - texto: "`module list programa/2.0`"
      - texto: "`sudo dnf install programa-2.0`"
      - texto: "`module load programa/2.0`"
        correcta: true
    explicacion: >-
      Sin versión, `module load` carga la marcada con `(D)`, que aquí es la
      1.4. Para una versión exacta se escribe el nombre con la versión, tal como
      sale en `module avail`. `module list` solo muestra lo que ya está
      cargado, y en Apolo no instalas con `dnf`: no tienes permisos, y no hace
      falta.

  # ─── Pregunta 5 · Trabajos con Slurm: correr el cálculo ───────────────────

  - clave: m09-sbatch
    enunciado: >-
      Ya escribiste `analisis.sh` con `#SBATCH --partition`, `--mem` y
      `--time`. ¿Cómo corres tu cálculo?
    opciones:
      - texto: >-
          Con `bash analisis.sh` en el nodo de login: hace lo mismo sin esperar
          en la cola.
      - texto: Con `sbatch analisis.sh`, y lo sigo con `squeue -u $USER`.
        correcta: true
      - texto: Corro el programa directamente en el nodo de login, que es más rápido.
      - texto: Con `squeue analisis.sh`, que lo pone en la cola.
    explicacion: >-
      `sbatch` manda el script a la cola, y Slurm lo corre en un nodo de
      cómputo con lo que pediste en las líneas `#SBATCH`. Con `bash`, o
      corriendo el programa directamente, el cálculo se queda en el nodo de
      login, que es de todos y no es para cómputo. `squeue` solo muestra la
      cola.

  # ─── Pregunta 6 · Núcleos y paralelismo: un programa de 4 procesos ────────

  - clave: m09-nucleos
    enunciado: >-
      Tu programa, como `pi.py paralelo`, reparte el cálculo en 4 procesos que
      arranca él mismo. ¿Qué pides en el script?
    opciones:
      - texto: "`--ntasks=4` y `--cpus-per-task=1`."
      - texto: "`--ntasks=1` y `--cpus-per-task=1`: cada proceso usa poco."
      - texto: "`--ntasks=1` y `--cpus-per-task=4`."
        correcta: true
      - texto: "`--ntasks=1` y `--cpus-per-task=16`, para que termine más rápido."
    explicacion: >-
      Es una sola copia del programa que usa 4 núcleos: eso se pide con
      `--cpus-per-task`, y `--ntasks=1`. `--ntasks` es para varias copias del
      programa que arranca `srun`. Con 1 núcleo reservas menos de lo que tu
      programa usa, y con 16, los 12 que no usa quedan reservados sin hacer
      nada: la eficiencia lo muestra.

  # ─── Pregunta 7 · VS Code y graduación: dónde te gradúas ──────────────────

  - clave: m09-graduacion
    enunciado: Terminaste las siete prácticas en la VM. ¿Cómo haces la graduación?
    opciones:
      - texto: >-
          En tu clúster real: envío el trabajo de graduación con `sbatch`, lo
          reviso con `apolo-training verificar graduacion` y su JobID, y pego
          el resultado en Mi progreso.
        correcta: true
      - texto: >-
          En la VM de práctica, como las otras prácticas: se aprueba sola
          cuando el trabajo termina.
      - texto: >-
          En el nodo de login de mi clúster, con `bash`, para que termine rápido
          y sin cola.
      - texto: En la terminal de esta plataforma, que se conecta a mi clúster real.
    explicacion: >-
      La graduación es lo único del curso que pasa en tu clúster real, y como
      cualquier cálculo va por Slurm. El verificador revisa ese trabajo por su
      JobID, y un instructor aprueba lo que pegas en Mi progreso. La terminal
      de esta plataforma se conecta a la VM de práctica, no a tu clúster.

  # ─── Pregunta 8 · Ambientes de conda (la dejó la C-14) ────────────────────

  - clave: m09-conda
    enunciado: >-
      Necesitas un paquete de Python que no sale en `module avail`. ¿Qué haces?
    opciones:
      - texto: Lo instalo con `sudo dnf install`.
      - texto: >-
          Creo un ambiente de conda con conda-forge, instalo el paquete en él y
          lo activo en el script de mis trabajos.
        correcta: true
      - texto: Corro `conda init` y lo instalo en el ambiente `base`.
      - texto: No se puede, porque solo se usa el software de los módulos.
    explicacion: >-
      Si tu software se instala con conda, úsalo sin miedo: conda lo instala
      en tu carpeta personal, sin permisos de administrador, en un ambiente
      aparte. El ambiente se activa en el script del trabajo, después de
      `module load miniconda3`. `conda init` choca con los módulos, y en `base`
      no tienes permisos de escritura.

  # ─── Pregunta 9 · Integración: el recorrido completo ──────────────────────

  - clave: m09-flujo
    enunciado: >-
      Vas a correr tu propio análisis en Apolo por primera vez. ¿Cuál es el
      orden?
    opciones:
      - texto: >-
          Subo los datos, corro el programa en el nodo de login para ver si
          funciona con todos los datos y, si tarda mucho, lo paso a un script.
      - texto: >-
          Escribo el script, lo envío con `sbatch` y, mientras espera en la
          cola, subo los datos que necesita.
      - texto: >-
          Subo los datos con `scp` o `rsync`, escribo el script con la
          partición, la memoria y el `module load`, lo envío con `sbatch`, lo
          sigo con `squeue` y `sacct`, y bajo los resultados.
        correcta: true
      - texto: >-
          Instalo el programa con `sudo dnf`, subo los datos y lo corro con
          `bash` en el nodo de login.
    explicacion: >-
      Los datos tienen que estar en el clúster antes de que el trabajo
      arranque, y el cálculo siempre va por Slurm, en un nodo de cómputo: el
      nodo de login es de todos y no es para cómputo. El script dice qué pides
      (partición, memoria y tiempo) y qué carga (`module load` o tu ambiente de
      conda). Con `squeue` y `sacct` sabes cuándo y cómo terminó, y entonces
      bajas los resultados.
---

## Objetivos

Al terminar podrás:

- Pedirle ayuda al equipo de Apolo con lo que necesita para responderte
  rápido.
- Saber qué pasa cuando apruebas el curso.
- Repasar lo esencial de cada módulo antes del quiz final.

## Resumen

Llegaste al último módulo. Abajo está el quiz final: una pregunta de cada
módulo, del 1 al 8, y una que junta todo. Necesitas 8 de 9 para aprobarlo, y
puedes intentarlo las veces que quieras.

### 1. Cómo pedir ayuda

Escribe a `apolo@eafit.edu.co`. Para que te puedan responder sin preguntarte
más, incluye siempre:

- Tu clúster y tu usuario.
- El JobID, si el problema es con un trabajo.
- El comando que corriste o el script que enviaste.
- El mensaje de error completo, copiado como texto, no como foto de la
  pantalla.
- Qué esperabas que pasara.

Nunca envíes tu contraseña, ni por correo ni por chat: para ayudarte no hace
falta.

Con `sacct` sacas los datos del trabajo, y el error casi siempre está al final
de su archivo de salida:

```bash
sacct -j <JobID> -o JobID,JobName,Partition,State,ExitCode,Elapsed
tail -n 20 <archivo>.out
```

Un correo de ejemplo:

::: apolo2

```correo
Asunto: El trabajo 123456 terminó en FAILED

Hola. Soy <usuario>, de Apolo II (apolo.eafit.edu.co).

Envié mi trabajo con sbatch analisis.sh y terminó en FAILED.
JobID: 123456
Error, al final de slurm-123456.out:
ModuleNotFoundError: No module named 'scipy'

Esperaba que terminara en COMPLETED. Adjunto analisis.sh.
```

:::

::: apolo3

```correo
Asunto: El trabajo 123456 terminó en FAILED

Hola. Soy <usuario>, de Apolo III (apolo-3.eafit.edu.co).

Envié mi trabajo con sbatch analisis.sh y terminó en FAILED.
JobID: 123456
Error, al final de slurm-123456.out:
ModuleNotFoundError: No module named 'scipy'

Esperaba que terminara en COMPLETED. Adjunto analisis.sh.
```

:::

### 2. La documentación

En <https://apolo-docs.readthedocs.io> está la documentación del centro, en
inglés: primeros pasos, guías de software y de transferencia de archivos, el
catálogo del software instalado y los problemas frecuentes. Antes de escribir,
búscalo ahí: muchas respuestas ya están.

### 3. Qué pasa cuando apruebas

Apruebas el curso cuando tienes las tres cosas:

- Todas las lecciones completas, incluido este quiz final.
- Las siete prácticas aprobadas.
- La graduación aprobada por un instructor.

Entonces Mi progreso dice **¡Aprobaste el curso!** y falta un paso: que un
administrador active tu cuenta normal (la QOS) en tu clúster. Cuando lo hace,
Mi progreso dice **¡Terminaste el curso!** y tus trabajos ya no tienen los
límites del curso.

Desde ahí, tus trabajos de verdad van en tu clúster: escoge la partición con la
tabla del módulo 5 (sección 2), según lo que necesita cada trabajo. La VM de
práctica y `apolo-training` son solo del curso.

### 4. Repaso

Lo esencial de cada módulo, para repasar antes del quiz:

- **1 · Conexión:** con la VPN encendida, `ssh <usuario>@<servidor>`. Si `ssh`
  dice que la huella del servidor cambió, no sigas.
- **2 · Terminal y Linux:** `pwd`, `ls`, `cd`, `mkdir`, `cp`, `mv`, `cat`,
  `grep -r`, `nano`, `>` para guardar la salida en un archivo y `rm`, que no
  tiene papelera.
- **3 · Archivos y transferencia:** `scp` y `rsync -av` se corren en tu
  computador. `du -sh` te dice cuánto ocupa una carpeta en tu cuota.
- **4 · Software con módulos:** `module avail`, `module load`, `module list` y
  `module purge`. En un trabajo, `module load` va en el script.
- **5 · Trabajos con Slurm:** el script con `#SBATCH --partition`, `--mem` y
  `--time`; `sbatch`, `squeue -u $USER`, `sacct -j` y `scancel`. Nada de
  cómputo en el nodo de login.
- **6 · Núcleos y paralelismo:** pide con `--cpus-per-task` los núcleos que tu
  programa usa de verdad; la eficiencia te dice si sobran.
- **7 · VS Code y graduación:** VS Code para editar; el cómputo, siempre con
  Slurm. La graduación se hace en tu clúster real.
- **8 · Ambientes de conda:** `module load miniconda3`,
  `conda create -n <ambiente> -c conda-forge --override-channels`,
  `conda activate` (también en el script) y `conda clean --all`.

## Si algo falla

- **`sacct -j` solo muestra los títulos, sin ninguna fila:** el número no es el
  de tu trabajo. Es el que dijo `sbatch` al enviarlo (`Submitted batch job …`),
  o búscalo con `sacct -X` entre tus trabajos de hoy.
- **`tail: cannot open '…' for reading: No such file or directory`:** el
  archivo de salida tiene otro nombre o está en otra carpeta. Sin `--output`,
  Slurm lo llama `slurm-<JobID>.out` y lo deja en la carpeta desde donde
  enviaste el trabajo: búscalo ahí con `ls *.out`.
- **No apruebas el quiz final:** necesitas 8 de 9. Lee la explicación de cada
  pregunta, repasa el módulo que la trae y vuelve a intentarlo. No hay límite
  de intentos.
- **Mi progreso no dice «¡Aprobaste el curso!»:** el «Siguiente paso» de Mi
  progreso dice qué falta: una lección, una práctica o la graduación. Una
  práctica que acabas de aprobar en la VM puede tardar unos minutos en
  aparecer.
- **Tu graduación sigue en revisión o fue rechazada:** la revisa un instructor.
  Si la rechaza, Mi progreso muestra su comentario: corrige lo que dice y
  envíala otra vez.
- **Mi progreso dice «¡Terminaste el curso!», pero tus trabajos siguen con los
  límites del curso:** escribe a `apolo@eafit.edu.co` con tu usuario y el JobID
  de uno de esos trabajos.
