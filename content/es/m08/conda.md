---
id: m08/conda
titulo: Ambientes de conda
orden: 1
duracion: 9
video: m08-conda
quiz:
  # ─── Pregunta 1: dónde se activa el ambiente ───────────────────────────────

  - clave: m08-activar-en-script
    enunciado: >-
      Creaste el ambiente `analisis` y lo activaste en la terminal. Tu trabajo
      de Slurm falla con `ModuleNotFoundError`. ¿Qué te falta?
    opciones:
      # Correcta
      - texto: >-
          Activar el ambiente dentro del script, antes del programa, con
          `module load miniconda3` y `conda activate analisis`.
        correcta: true

      # Incorrecta
      - texto: Correr `conda init` una vez para que conda quede activo siempre.

      # Incorrecta
      - texto: Instalar otra vez el paquete, ahora en el nodo de login.

      # Incorrecta
      - texto: Enviar el trabajo sin `-p`, para que corra donde está el ambiente.

    explicacion: >-
      El trabajo corre en un nodo de cómputo, no en tu terminal: lo que
      activaste ahí no le llega. Por eso el script carga `miniconda3` y activa
      el ambiente antes de correr tu programa. `conda init` cambia tu `.bashrc` y choca con los módulos, y
      `-p` solo dice en qué partición corre el trabajo.

  # ─── Pregunta 2: los ambientes llenan la cuota ─────────────────────────────

  - clave: m08-conda-cuota
    enunciado: >-
      `du -sh ~/.conda` dice que tus ambientes ocupan 40 GB y te acercas al
      aviso de la cuota. ¿Qué haces? Marca todas las correctas.
    opciones:
      # Correcta
      - texto: Correr `conda clean --all` para borrar las copias de lo que descargó conda.
        correcta: true

      # Correcta
      - texto: Borrar los ambientes que ya no uso con `conda env remove -n <ambiente>`.
        correcta: true

      # Incorrecta
      - texto: Nada, porque los ambientes de conda no cuentan en la cuota.

      # Incorrecta
      - texto: Crear un ambiente nuevo para cada trabajo que envío.

    explicacion: >-
      Los ambientes viven en tu carpeta personal, en `~/.conda`, y cuentan en
      tu cuota como cualquier otro archivo. `conda clean --all` borra los
      paquetes descargados que conda guarda aunque ya estén instalados, y
      `conda env remove` borra un ambiente completo. Reutiliza un ambiente
      para todos los trabajos del mismo proyecto.
---

## Objetivos

Al terminar podrás:

- Saber qué es conda y cuándo usarlo en lugar de un módulo.
- Crear un ambiente con conda-forge, activarlo e instalar tu software en él.
- Usar el ambiente dentro de un trabajo de Slurm.
- Liberar espacio de tu cuota con `conda clean --all`.

## Resumen

Los módulos traen el software que instaló el equipo de Apolo. Cuando necesitas
un paquete que no está, o una versión distinta, usa conda: instala software en
tu carpeta personal, sin permisos de administrador. Lo organiza en
**ambientes**: cada uno tiene su propio Python y sus propios paquetes, así que
un proyecto no le cambia las versiones a otro.

**Si tu software se puede instalar con conda, úsalo sin miedo.** Es la forma
recomendada de tener tu propio software en Apolo.

**Cuándo es mejor pedir un módulo.** Conda trae el software compilado para
funcionar en cualquier computador, no para Apolo. En paquetes de Python o R, y
en lo que calcula en la GPU (como PyTorch), no se nota. Sí se nota en dos
casos:

- **Programas que usan MPI para repartirse entre varios nodos.** El MPI que
  instala conda no está hecho para la red ni para el Slurm del clúster: puede
  no funcionar o correr mucho más lento. Usa el MPI del _toolchain_ que ya
  tienes cargado (módulo 4).
- **Programas compilados que hacen el cálculo en la CPU**, como las
  simulaciones (OpenFOAM, por ejemplo). Conda no aprovecha las instrucciones de
  los procesadores del clúster; compilados para Apolo, como módulos, corren más
  rápido.

**Antes de crear un ambiente, revisa tu proyecto:** qué programas usa, si se
instalan con conda (su documentación suele decirlo) y si alguno cae en esos dos
casos. Si todo se instala con conda y nada cae ahí, usa conda. Si no, busca en
`module avail` y, si no está, escribe a `apolo@eafit.edu.co` para pedirlo.

### 1. Cargar conda

Conda viene en el módulo `miniconda3`. En el nodo de login:

```bash
module load miniconda3
conda --version
```

No corras `conda init`: cambia tu `.bashrc`, activa conda en cada sesión y
choca con los módulos.

::: apolo2

`module load miniconda3` carga `miniconda3/25.11.1`.

:::

::: apolo3

`module load miniconda3` carga `miniconda3/25.5.1`, la versión por defecto.
También está `miniconda3/25.11.1`, la misma de Apolo II.

:::

### 2. Crear un ambiente

```bash
conda create -n <ambiente> -c conda-forge --override-channels <paquetes>
```

Por ejemplo, un ambiente `analisis` con Python 3.12 y pandas:

```bash
conda create -n analisis -c conda-forge --override-channels python=3.12 pandas
```

- `-n` es el nombre del ambiente; escoge uno corto, sin espacios.
- `-c conda-forge --override-channels` baja los paquetes solo de conda-forge,
  el canal libre de la comunidad, con casi todo el software científico.
- Al final van los paquetes, con la versión si la necesitas
  (`python=3.12`).
- Conda muestra todo lo que va a instalar y pregunta `Proceed ([y]/n)?`:
  escribe `y`. Resolver y descargar puede tardar unos minutos.

### 3. Activarlo, instalar y salir

```bash
conda activate analisis
python -c "import pandas; print(pandas.__version__)"
conda install -c conda-forge --override-channels <paquete>
conda deactivate
```

- Con el ambiente activo, el prompt empieza por `(analisis)` y `python` es el
  del ambiente.
- `conda install` agrega paquetes al ambiente activo. Usa siempre
  `-c conda-forge --override-channels`.
- `conda deactivate` sale del ambiente. `conda env list` muestra los que
  tienes.

### 4. Dentro de un trabajo

Como con los módulos, el trabajo corre en un nodo de cómputo y tiene que
activar el ambiente por su cuenta. En el script, después de las directivas:

```bash
#!/bin/bash
#SBATCH --job-name=conda-prueba
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=1
#SBATCH --mem=1G
#SBATCH --time=00:05:00

module load miniconda3
conda activate analisis

python -c "import pandas; print(pandas.__version__)"
```

Envíalo con la partición de tu clúster:

::: apolo2

```bash
sbatch -p learning conda.sh
```

:::

::: apolo3

```bash
sbatch -p bigmem conda.sh
```

:::

Lo sigues con `squeue -u $USER` y, cuando termina, la salida queda en
`slurm-<JobID>.out`.

### 5. Cuidar la cuota

Los ambientes viven en tu carpeta personal, en `~/.conda`, y cuentan en tu
cuota (módulo 3). Uno con solo Python y pandas ya ocupa cientos de megas, y
conda guarda además una copia de todo lo que descarga.

```bash
du -sh ~/.conda                 # cuánto ocupan tus ambientes y el caché
conda clean --all               # borra las copias de lo descargado
conda env remove -n <ambiente>  # borra un ambiente que ya no usas
```

`conda clean --all` pregunta antes de borrar: escribe `y`. No toca tus
ambientes. Usa un ambiente por proyecto, no uno por trabajo.

## Práctica

En **tu clúster real**, no en la VM de práctica. Esta práctica no la revisa el
verificador; el resultado lo ves tú en la salida del trabajo.

1. Con la VPN encendida, conéctate por SSH al login de tu clúster, como en la
   graduación.
2. Carga conda y anota la versión:

   ```bash
   module load miniconda3
   conda --version
   ```

3. Crea el ambiente `analisis` y acepta con `y`:

   ```bash
   conda create -n analisis -c conda-forge --override-channels python=3.12 pandas
   ```

4. Actívalo y revisa que pandas esté. Debe imprimir su versión:

   ```bash
   conda activate analisis
   python -c "import pandas; print(pandas.__version__)"
   conda deactivate
   ```

5. Crea el script con `nano conda.sh`, copia el de la sección 4 y guarda.
6. Envíalo con la partición de tu clúster (sección 4) y síguelo con
   `squeue -u $USER`.
7. Cuando termine, mira la salida. Debe tener la misma versión de pandas del
   paso 4:

   ```bash
   cat slurm-<JobID>.out
   ```

8. Mira cuánto ocupa conda, límpialo y vuelve a medir:

   ```bash
   du -sh ~/.conda
   conda clean --all
   du -sh ~/.conda
   ```

Si no vas a usar el ambiente `analisis`, bórralo con
`conda env remove -n analisis`.

## Si algo falla

- **`conda: command not found`:** falta `module load miniconda3`, en la
  terminal o en el script.
- **Conda te pide aceptar los términos de servicio de Anaconda:** el comando
  no llevaba `-c conda-forge --override-channels` y conda intentó usar el canal
  de Anaconda. Cancela con `Ctrl+C` y repítelo con esas opciones.
- **`EnvironmentNameNotFound`:** el nombre del ambiente está mal escrito o no
  existe. Revísalo con `conda env list`.
- **El trabajo terminó con `ModuleNotFoundError`:** el script no activó el
  ambiente. Revisa que tenga `module load miniconda3` y
  `conda activate <ambiente>`, en ese orden, antes del programa.
- **`Disk quota exceeded`** al crear o instalar: llenaste la cuota. Corre
  `conda clean --all`, borra los ambientes que no uses y revisa con
  `du -h -d 1 ~ | sort -h` qué más ocupa espacio (módulo 3).
- **El trabajo no entra en la cola o se queja de la partición:** falta `-p`, o
  la partición está mal escrita. Usa la de tu clúster (sección 4).

¿Sigue sin funcionar? Escribe a `apolo@eafit.edu.co` con tu clúster, tu
usuario, el JobID, el comando que corriste y el mensaje de error.
