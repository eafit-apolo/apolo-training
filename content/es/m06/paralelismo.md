---
id: m06/paralelismo
titulo: Núcleos y paralelismo
orden: 1
duracion: 14
video: m06-paralelismo
practicas: [nucleos, paralelo]
quiz:
  # ─── Pregunta 1: qué mide la eficiencia ────────────────────────────────────

  - clave: m06-eficiencia
    enunciado: >-
      Tu trabajo reservó 8 núcleos y `apolo-training eficiencia` dice 25 %.
      ¿Qué significa?

    opciones:
      # Correcta
      - texto: >-
          Trabajó como si tuviera 2 de los 8 núcleos: los otros 6 estuvieron
          reservados sin hacer nada.
        correcta: true

      # Incorrecta
      - texto: Alcanzó a hacer el 25 % del cálculo antes de terminar.

      # Incorrecta
      - texto: Usó el 25 % de la memoria que pidió.

    explicacion: >-
      La eficiencia compara cuánto usó tu trabajo los núcleos con lo que los
      tuvo reservados (duración × núcleos). Con 8 núcleos y 25 %, trabajó como
      si tuviera 2. No dice cuánto avanzó el cálculo, y la memoria sale en otra
      línea del mismo reporte.

  # ─── Pregunta 2: qué hacer si sale baja ────────────────────────────────────

  - clave: m06-baja
    enunciado: >-
      Tu programa es de un solo proceso y lo enviaste con `--cpus-per-task=8`.
      La eficiencia salió en 12 %. ¿Qué haces?

    opciones:
      # Correcta
      - texto: >-
          Bajar a `--cpus-per-task=1`: tu programa no usa más, y los otros 7
          núcleos quedan libres para los demás.
        correcta: true

      # Incorrecta
      - texto: Subir a `--cpus-per-task=16` para que termine más rápido.

      # Incorrecta
      - texto: Nada, porque reservar de más no le quita nada a nadie.

    explicacion: >-
      Un programa de un solo proceso usa un núcleo aunque reserves ocho: más
      núcleos no lo aceleran. Mientras tu trabajo corre, nadie más puede usar
      los que reservaste, y otros trabajos esperan en la cola. Reservar más
      núcleos solo sirve si el programa reparte el trabajo en varios procesos o
      hilos, y entonces tantos como use.
---

## Objetivos

Al terminar podrás:

- Distinguir los núcleos que reservas de los que tu programa usa de verdad.
- Elegir entre `--cpus-per-task` y `--ntasks`.
- Medir la eficiencia de un trabajo con `apolo-training eficiencia` y corregir
  la reserva cuando sale baja.

## Resumen

### 1. Reservar no es usar

`--cpus-per-task` reserva núcleos: quedan apartados para tu trabajo todo el
tiempo que dure, los use o no. Un programa de un solo proceso usa un núcleo
aunque reserves cuatro: no va más rápido, y los otros tres se quedan quietos
mientras otros trabajos esperan. Más núcleos solo le sirven a un programa que
reparte el trabajo en varios procesos o hilos, y entonces tantos como use.

`pi.py` te avisa al empezar si reservaste de más:

```text
Aviso: tienes 4 núcleos y usas 1; el resto queda ocioso.
```

### 2. `--cpus-per-task` o `--ntasks`

```bash
#SBATCH --ntasks=1           # una sola copia de tu programa
#SBATCH --cpus-per-task=4    # con 4 núcleos para ella
```

- **`--cpus-per-task`** es para un programa que usa varios núcleos del mismo
  nodo: con hilos (OpenMP) o con varios procesos (como `multiprocessing` de
  Python, o `pi.py paralelo`). Es lo que usa este curso, siempre con
  `--ntasks=1`.
- **`--ntasks`** es para varias copias de tu programa que trabajan juntas, como
  en MPI. Cada copia es una tarea, con sus propios núcleos, y pueden quedar en
  nodos distintos. Las arranca `srun` (o `mpirun`): sin él, tu script corre
  una sola vez. Con `--ntasks=4`, `srun` arranca 4 copias de 1 núcleo cada
  una; con `--ntasks=1 --cpus-per-task=4`, una sola copia con 4 núcleos.

### 3. Medir la eficiencia

```bash
apolo-training eficiencia <JobID>
```

```text
Trabajo <JobID> (curso-nucleos): COMPLETED
Núcleos reservados: 4 | Duración: 00:00:45
Eficiencia de núcleos: 25% (usó el equivalente a 1.0 de 4 núcleos)
Memoria máxima usada: 185 MB (pedida: 1024M)
```

- La eficiencia compara cuánto usó tu trabajo los núcleos con lo que los tuvo
  reservados (duración × núcleos). Cerca de 100 %, usó lo que pidió; baja,
  reservaste núcleos que no usó.
- Es la misma cuenta que puedes hacer con `sacct`: `TotalCPU` dividido entre
  `Elapsed` × `AllocCPUS`.

  ```bash
  sacct -j <JobID> -o JobID,AllocCPUS,Elapsed,TotalCPU
  ```

- Si sale baja, baja `--cpus-per-task` a los núcleos que tu programa usa, o haz
  que reparta el trabajo. Pedir más núcleos no ayuda.
- La última línea compara la memoria que usó con la que pediste en `--mem`
  (módulo 5): también ahí, pide cerca de lo que usas.

::: apolo2

Apolo II funciona como la VM: Slurm encierra tu trabajo en los núcleos que
reservaste y registra cuánto los usó, así que `apolo-training eficiencia` y
`sacct` te dan la eficiencia real.

:::

::: apolo3

**Diferencia con la VM:** hoy Apolo III no registra cuánto CPU usó tu trabajo,
así que ahí `apolo-training eficiencia JOBID` no puede calcular la eficiencia:
te avisa que no hay datos. Lo que comprobaste en los laboratorios `nucleos` y
`paralelo` vale igual para Apolo III.

- Slurm pone tu trabajo en los núcleos que reservaste, pero no lo encierra ahí:
  un programa que cambie su afinidad (por ejemplo, con `taskset`) puede usar
  núcleos de otros trabajos. Reserva con `--cpus-per-task` los núcleos que tu
  programa usa de verdad.
- `CPUTime` en `sacct` es lo reservado (duración × núcleos), no lo usado: no
  sirve para medir la eficiencia.

:::

### 4. Por qué les importa a los demás

Mientras tu trabajo corre, nadie más puede usar los núcleos que reservaste,
aunque estén quietos: otros trabajos esperan en `PD` con la razón
`(Resources)`. En la VM de práctica se nota enseguida: tiene 4 núcleos, así que
un trabajo de 4 la ocupa entera.

## Práctica

En la VM de práctica (`apolo-training.apolo.eafit.edu.co`), dentro de
`~/apolo-training`, con el `curso.sh` del módulo 5: la partición y la línea
`module load` se quedan como están. Vas a enviar el mismo cálculo tres veces.
Envía uno a la vez: la VM te deja usar 4 núcleos al mismo tiempo.

1. Entra a la carpeta del curso y abre `curso.sh`:

   ```bash
   cd ~/apolo-training
   nano curso.sh
   ```

   Cambia tres cosas y deja `--cpus-per-task=1`:

   - El nombre: `#SBATCH --job-name=curso-nucleos`.
   - La memoria: `#SBATCH --mem=1G`. Los dos laboratorios caben en 1 GB.
   - La última línea, para que el programa use un solo proceso:
     `python3 pi.py paralelo 3800000000 1`.

2. Envíalo y, cuando salga de `squeue`, mira su eficiencia. Tarda unos 45 s y
   usa casi el 100 % de su núcleo:

   ```bash
   sbatch curso.sh
   apolo-training eficiencia <JobID>
   ```

3. Cambia a `#SBATCH --cpus-per-task=4`, envíalo de nuevo y mira su
   eficiencia. Tarda lo mismo, pero ahora usa el 25 %: el equivalente a 1 de
   los 4 núcleos. El archivo de salida trae el aviso de `pi.py`:

   ```bash
   sbatch curso.sh
   apolo-training eficiencia <JobID>
   cat curso-nucleos-<JobID>.out
   ```

4. Verifica:

   ```bash
   apolo-training verificar nucleos
   ```

   ```text
   [APROBADO] Comprobaste que reservar más núcleos no acelera un programa de un solo proceso.
   ```

5. Ahora la corrección: que el programa use los 4 núcleos que reservaste.
   Cambia el nombre a `#SBATCH --job-name=curso-paralelo` y la última línea a
   `python3 pi.py paralelo 3800000000 4` (4 procesos). Deja los 4 núcleos.

6. Envíalo y mira su eficiencia. Tarda unos 13 s y pasa del 90 %:

   ```bash
   sbatch curso.sh
   apolo-training eficiencia <JobID>
   ```

7. Verifica:

   ```bash
   apolo-training verificar paralelo
   ```

   ```text
   [APROBADO] Tu trabajo en paralelo aprovechó el 94% de los núcleos reservados.
   ```

## Si algo falla

- **`PD` con `(QOSMaxCpuPerUserLimit)`:** tienes otro trabajo corriendo y la
  VM te deja 4 núcleos a la vez. Espera a que termine; no hace falta
  cancelarlo.
- **`PD` con `(Resources)`:** la VM está ocupada con trabajos de otras
  personas. Espera: si lo cancelas y lo reenvías, pierdes tu turno.
- **`Aviso: hay más procesos que núcleos; van a competir entre sí.`:** pusiste
  4 procesos con `--cpus-per-task=1`. Tarda lo mismo que con un proceso y
  `verificar paralelo` no lo cuenta. Sube a `--cpus-per-task=4`.
- **`Envía 'curso-nucleos' reservando 4 núcleos o más con un solo proceso…`:**
  falta el envío del paso 3, con 4 núcleos y 1 proceso, o le pusiste 4
  procesos. Revisa tus envíos:

  ```bash
  sacct -X --name=curso-nucleos -o JobID,AllocCPUS,State,Elapsed
  ```

- **`Aún no veo un 'curso-paralelo' que use bien sus núcleos (mejor: 25%)`:**
  el último número de la línea de `pi.py` sigue en 1: ponlo en 4. Con
  `(mejor: 0%)`, todavía no hay un `curso-paralelo` terminado con 4 núcleos.
- **`El trabajo no llegó a correr o duró menos de 2 segundos…`:** falló al
  empezar. Mira el archivo de salida: si dice
  `ModuleNotFoundError: No module named 'numpy'`, falta la línea
  `module load` (módulo 4).
- **`Espera a que termine para ver su eficiencia.`:** sigue en la cola o
  corriendo; míralo con `squeue -u $USER`.
- **`No encuentro el trabajo <JobID> entre tus trabajos de los últimos 30 días.`:**
  revisa el número con `sacct -X -o JobID,JobName,State`.
- **La eficiencia pasa un poco del 100 %** (por ejemplo, 103 %): la medición
  tiene un margen pequeño. Cuenta como 100 %.
- **`No hay datos del uso real de CPU de tu trabajo…`:** en Apolo III es
  normal, porque hoy no lo registra: estos laboratorios se hacen en la VM. Si
  te sale en la VM, escríbenos.

¿Sigue sin funcionar? Escribe a `apolo@eafit.edu.co` con tu usuario, el JobID y
el mensaje de error.
