---
id: m04/modulos
titulo: Software con módulos
orden: 1
duracion: 9
video: m04-modulos
practicas: [modulos]
quiz:
  # ─── Pregunta 1: cómo se usa el software instalado ─────────────────────────

  - clave: m04-usar-software
    enunciado: >-
      Necesitas un programa para tu cálculo en Apolo. ¿Qué haces primero?

    opciones:
      # Correcta
      - texto: Lo busco con `module avail` y lo cargo con `module load`.
        correcta: true

      # Incorrecta
      - texto: Lo instalo con `sudo dnf install`.

      # Incorrecta
      - texto: Lo descargo de internet y lo copio a mi home.

      # Incorrecta
      - texto: Le pido a otro usuario que me preste su sesión.

    explicacion: >-
      En Apolo el software ya está instalado y se usa con módulos:
      `module avail` lista lo que puedes cargar y `module load` lo carga, con
      todo lo que ese programa necesita. No tienes permisos para instalar con
      `dnf`, ni hace falta. Si lo que buscas no aparece, escribe a
      `apolo@eafit.edu.co`.

  # ─── Pregunta 2: dónde va el module load ───────────────────────────────────

  - clave: m04-load-en-script
    enunciado: >-
      Tu programa necesita `py3-numpy`. ¿Dónde pones `module load` para que
      funcione en tu trabajo de Slurm?

    opciones:
      # Correcta
      - texto: En el script del trabajo, antes de la línea que corre el programa.
        correcta: true

      # Incorrecta
      - texto: Al final del script, después de la línea que corre el programa.

      # Incorrecta
      - texto: Una sola vez en la terminal; queda cargado para siempre.

      # Incorrecta
      - texto: En una directiva, como `#SBATCH --module=py3-numpy`.

    explicacion: >-
      El trabajo corre en un nodo de cómputo, no en tu terminal. Con
      `module load` dentro del script, antes del programa, el trabajo carga lo
      mismo cada vez que lo envías, sin depender de lo que tengas cargado en
      la terminal. Lo que cargas en la terminal se pierde al cerrar la sesión,
      y `#SBATCH` no tiene una opción para módulos.
---

## Objetivos

Al terminar podrás:

- Ver qué software puedes cargar con `module avail`.
- Cargar, revisar y quitar módulos con `module load`, `module list` y
  `module purge`.
- Cargar un módulo dentro del script de un trabajo para que funcione en Slurm.

## Resumen

En Apolo no instalas programas con `dnf` ni con `apt`: no tienes permisos de
administrador, y no hace falta. El software ya está instalado, muchas veces en
varias versiones. Para usarlo, cargas un módulo: prepara tu sesión para ese
programa, y lo quitas cuando terminas.

### 1. Ver lo que puedes cargar

```bash
module avail
```

Lista los módulos que puedes cargar ahora mismo, agrupados por carpeta. Los que
tienen `(L)` ya están cargados: vienen al entrar. `(D)` marca la versión que se
carga si no dices cuál. Con la flecha hacia abajo avanzas y con `q` sales.

Algunos programas aparecen en `module avail` solo después de cargar otro
módulo del que dependen. Por ejemplo, en Apolo III `alphafold3` aparece después
de `module load apptainer`. Si no encuentras lo que buscas, escribe a
`apolo@eafit.edu.co`: te decimos qué cargar o si hay que instalarlo.

### 2. Cargar, ver y quitar

```bash
module load <módulo>
module list
module purge
```

- `module load` carga el módulo y, con él, todo lo que ese programa necesita:
  no tienes que cargar nada más. Sin versión, carga la marcada con `(D)`. Para
  una versión exacta: `module load <módulo>/<versión>`.
- `module list` muestra lo que tienes cargado.
- `module purge` quita todos los módulos cargados, también los que vienen al
  entrar. Para volver a tenerlos, cierra la sesión y entra de nuevo.

### 3. Lo que se carga al entrar

Al entrar ya tienes cargado un compilador y su MPI, el _toolchain_ del
clúster, y con él los módulos base `autotools`, `prun`, `hwloc`, `ucx`,
`libfabric` y `ohpc`. Lo ves con `module list`:

::: apolo2

`gnu15/15.2.0` y `openmpi5/5.0.10`.

**Diferencia con la VM:** en la VM de práctica todos tienen el de Apolo III,
`gnu14/14.2.0` y `openmpi5/5.0.7`, así que ahí verás `gnu14`. En Apolo II
verás `gnu15`. Para lo que hace este curso no cambia nada: `module load` se
usa igual en los dos.

:::

::: apolo3

`gnu14/14.2.0` y `openmpi5/5.0.7`, los mismos que en la VM de práctica.

:::

### 4. Dentro de un trabajo

Tu trabajo de Slurm no corre en tu terminal, sino en un nodo de cómputo. Por
eso `module load` va dentro del script, antes de tu programa:

```bash
#!/bin/bash
#SBATCH --job-name=<nombre>
#SBATCH --partition=<partición>
#SBATCH --mem=1G
#SBATCH --time=00:10:00

module load <módulo>

python3 <programa>.py
```

Así el trabajo carga lo mismo cada vez, sin depender de lo que tengas cargado
en la terminal cuando lo envías. Las directivas `#SBATCH` se explican en el
módulo 5.

## Práctica

En la VM de práctica (`apolo-training.apolo.eafit.edu.co`), dentro de
`~/apolo-training`. Usa esta partición:

::: apolo2

`learning`, la misma de tu graduación en Apolo II.

:::

::: apolo3

`bigmem`, la misma de tu graduación en Apolo III.

:::

1. Entra a la carpeta del curso y revisa que no tengas módulos de más
   cargados. Si en `module list` aparece `py3-numpy`, quítalo con
   `module unload py3-numpy`:

   ```bash
   cd ~/apolo-training
   module list
   ```

2. Abre `curso.sh` con `nano curso.sh` y mira la línea
   `#SBATCH --partition=`: ya trae la partición de arriba. Si en su lugar dice
   `<partición>`, cámbiala por la de arriba y guarda. Deja el resto como está.
3. Envía el trabajo:

   ```bash
   sbatch curso.sh
   ```

4. Cuando salga de `squeue -u $USER`, mira cómo terminó. Debe decir `FAILED`,
   y el archivo de salida, `ModuleNotFoundError: No module named 'numpy'`:

   ```bash
   sacct -j <JobID> -o JobID,JobName,State
   cat curso-modulos-<JobID>.out
   ```

5. Busca en `module avail` el módulo que trae numpy: su nombre empieza por
   `py3-`.

   ```bash
   module avail
   ```

6. Abre otra vez `curso.sh`. Ya trae la línea `module load` de ese módulo,
   pero comentada con `#`. Bórrale el `# ` del inicio y guarda.
7. Envíalo de nuevo y revisa con `sacct` que termine en `COMPLETED`. El
   archivo de salida termina con una línea `pi ≈ 3.14…`:

   ```bash
   sbatch curso.sh
   ```

8. Verifica:

   ```bash
   apolo-training verificar modulos
   ```

## Si algo falla

- **`The following module(s) are unknown`:** el nombre está mal escrito.
  Cópialo tal como sale en `module avail`. Si te pasa después de
  `module purge`, cierra la sesión y entra de nuevo.
- **`module avail` no muestra un programa que sabes que está instalado:**
  puede depender de otro módulo que no has cargado (sección 1). Escribe a
  soporte con el nombre del programa.
- **El primer envío terminó en `COMPLETED` sin descomentar la línea:** tenías
  `py3-numpy` cargado en la terminal y el trabajo lo heredó. Justo por eso
  `module load` va en el script. La práctica igual queda aprobada; si quieres
  verlo fallar, haz `module unload py3-numpy` y envíalo de nuevo.
- **`sbatch: error: invalid partition specified`:** la línea
  `#SBATCH --partition=` no tiene la partición de arriba (paso 2) o está mal
  escrita. Revisa los nombres con `sinfo`.
- **El trabajo terminó en `FAILED` después de descomentar la línea:** mira el
  `.out`. Si trae el error de Lmod de arriba, quedó un `#` o una letra de más
  en la línea `module load`.
- **`No veo un trabajo 'curso-modulos' completado.`:** el verificador no
  encuentra un trabajo con ese nombre que haya terminado en `COMPLETED`. Revisa
  que la línea `#SBATCH --job-name=curso-modulos` siga igual y que el último
  envío haya terminado bien.
- **`apolo-training: command not found`:** carga el verificador con
  `module load apolo-training` y vuelve a correr el comando.

¿Sigue sin funcionar? Escribe a `apolo@eafit.edu.co` con tu usuario, el JobID,
el comando que corriste y el mensaje de error.
