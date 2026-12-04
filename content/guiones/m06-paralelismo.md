# Guion: Núcleos y paralelismo

| Dato              | Valor                                                               |
| ----------------- | ------------------------------------------------------------------- |
| Lección           | [`m06/paralelismo`](../es/m06/paralelismo.md)                       |
| Archivo del video | `m06-paralelismo-es.mp4`                                            |
| Graba             | Juan                                                                |
| Escena de OBS     | `Terminal`                                                          |
| Duración estimada | **3 min 40 s** (≈ 357 palabras a 130 por minuto + 56 s de comandos) |

Reservar no es usar; `--cpus-per-task` frente a `--ntasks`; medir la
eficiencia con `apolo-training eficiencia`; y por qué reservar de más perjudica
a los demás. Los comandos y el orden son los de las cuatro partes del resumen
de la lección.

## Antes de grabar

- Sesión en la VM de práctica con una cuenta de demostración del curso de
  perfil Apolo II, que ya tenga el material (`apolo-training preparar`) para
  usar su `pi.py`.
- **El ejemplo es `demo.sh`, no `curso.sh`:** otro nombre de trabajo
  (`demo-nucleos`), para no llenar el historial de los laboratorios, y menos
  puntos (2 000 000 000), para que tarde unos 24 s con un proceso (25 %) y
  unos 7 s con cuatro (91–93 %), según la prueba de la C-08 en la VM. Se
  escribe antes en `~/apolo-training` y se graba desde esa carpeta:

  ```bash
  #!/bin/bash
  #SBATCH --job-name=demo-nucleos
  #SBATCH --partition=learning
  #SBATCH --ntasks=1
  #SBATCH --cpus-per-task=4
  #SBATCH --mem=1G
  #SBATCH --time=00:05:00
  #SBATCH --output=%x-%j.out

  module load py3-numpy/1.26.4
  python3 pi.py paralelo 2000000000 1
  ```

- Que la VM esté libre al grabar (`squeue` sin trabajos de otros): un trabajo
  de 4 núcleos la ocupa entera, y si hay otros, el ejemplo espera en la cola.
- Dos láminas en Canva: «Reservar no es usar» (cuatro núcleos reservados y uno
  solo trabajando) y «`--cpus-per-task` o `--ntasks`» (una copia con 4 núcleos
  frente a cuatro copias de 1 núcleo).
- **Sin el aviso de Apolo III** (sin `TotalCPU`, así que `eficiencia` no puede
  calcular): va solo en la pestaña de la lección, para que el video no quede
  viejo cuando se aplique la P-07 (nota del 9-nov en la M-09).
- **En la edición:** cortar las esperas de los trabajos.

## Guion

### 0:00 · Entrada

| Qué se dice                                                                                                                                                                      | Qué se muestra                             |
| -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------ |
| «Hola. En este video vas a ver la diferencia entre los núcleos que reservas y los que tu programa usa de verdad, cómo medirla, y por qué reservar de más perjudica a los demás.» | La terminal en la VM, con el prompt corto. |

### 0:15 · Reservar no es usar

| Qué se dice                                                                                                                   | Qué se muestra                                 |
| ----------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------- |
| «Con guion guion cpus-per-task reservas núcleos. Quedan apartados para tu trabajo todo el tiempo que dure, los use o no.»     | La lámina «Reservar no es usar».               |
| «Un programa de un solo proceso usa un núcleo, aunque reserves cuatro. No va más rápido, y los otros tres se quedan quietos.» | La misma lámina, con un solo núcleo encendido. |
| «Más núcleos solo le sirven a un programa que reparte el trabajo en varios procesos o hilos, y entonces tantos como use.»     | La misma lámina, con los cuatro encendidos.    |

### 0:45 · cpus-per-task o ntasks

| Qué se dice                                                                                                                                                                       | Qué se muestra                                              |
| --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------- |
| «cpus-per-task es para un programa que usa varios núcleos del mismo nodo, con hilos o con varios procesos. Es lo que usa este curso, siempre con guion guion ntasks igual a uno.» | La lámina «`--cpus-per-task` o `--ntasks`», lado izquierdo. |
| «ntasks es para varias copias de tu programa que trabajan juntas, como en MPI. Esas copias las arranca srun; sin él, tu script corre una sola vez.»                               | La misma lámina, lado derecho.                              |

### 1:15 · Medir: un proceso con cuatro núcleos

| Qué se dice                                                                                                                              | Qué se muestra                                                                                         |
| ---------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------ |
| «Este trabajo reserva cuatro núcleos y corre un programa con un solo proceso: el último número es la cantidad de procesos.»              | Se escribe `cat demo.sh`; se señalan `--cpus-per-task=4` y el `1` del final de la línea de `pi.py`.    |
| «Lo envío.»                                                                                                                              | Se escribe `sbatch demo.sh`. (Espera cortada en la edición.)                                           |
| «El programa ya avisa que reservé de más.»                                                                                               | Se escribe `cat demo-nucleos-<JobID>.out`; se señala `Aviso: tienes 4 núcleos y usas 1`.               |
| «apolo-training eficiencia y el JobID lo mide: veinticinco por ciento. Trabajó como si tuviera uno de los cuatro núcleos.»               | Se escribe `apolo-training eficiencia <JobID>`; se señalan la duración y `Eficiencia de núcleos: 25%`. |
| «La eficiencia compara cuánto usó los núcleos con lo que los tuvo reservados. Cerca de cien, usó lo que pidió; baja, reservaste de más.» | La salida de `eficiencia`, quieta.                                                                     |

### 2:15 · La corrección: cuatro procesos

| Qué se dice                                                                                                                     | Qué se muestra                                                                          |
| ------------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------- |
| «Si sale baja, hay dos caminos: bajar los núcleos a los que usa tu programa, o que el programa los use. Aquí, cuatro procesos.» | Se abre `nano demo.sh` y se cambia el `1` del final por `4`; se guarda y se sale.       |
| «Mismo trabajo, mismos núcleos.»                                                                                                | Se escribe `sbatch demo.sh`. (Espera cortada en la edición.)                            |
| «Ahora pasa del noventa por ciento, y terminó en mucho menos tiempo.»                                                           | Se escribe `apolo-training eficiencia <JobID>`; se señalan la duración y la eficiencia. |
| «Pedir más núcleos nunca arregla una eficiencia baja.»                                                                          | Texto sobre la terminal (Canva): «Más núcleos no arreglan una eficiencia baja».         |

### 3:10 · Por qué les importa a los demás

| Qué se dice                                                                                                                                                    | Qué se muestra                                                                 |
| -------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------ |
| «Mientras tu trabajo corre, nadie más puede usar los núcleos que reservaste, aunque estén quietos. Otros trabajos esperan en la cola, con la razón Resources.» | Texto sobre la terminal (Canva) con una línea de `squeue` en `PD (Resources)`. |
| «En la VM se nota enseguida: tiene cuatro núcleos, así que un trabajo de cuatro la ocupa entera.»                                                              | La terminal, quieta.                                                           |

### 3:25 · Salida

| Qué se dice                                                                                                                                                              | Qué se muestra                                        |
| ------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | ----------------------------------------------------- |
| «Ahora haz los dos laboratorios, núcleos y paralelo, con curso punto sh. Envía uno a la vez. Cada uno termina con apolo-training verificar y el nombre del laboratorio.» | La sección «Práctica» de la lección en la plataforma. |

## Después de grabar

Borrar el ejemplo de la cuenta de demostración: `rm ~/apolo-training/demo.sh ~/apolo-training/demo-nucleos-*.out`.

## Revisión

- [ ] `demo.sh` con 1 y con 4 procesos probado en la VM con la cuenta de demostración (tiempos y eficiencias).
- [ ] Revisado por Byron antes de grabar.
- [ ] Dura 5 minutos o menos ya editado.
