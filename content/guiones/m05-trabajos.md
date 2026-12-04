# Guion: Trabajos con Slurm

| Dato              | Valor                                                               |
| ----------------- | ------------------------------------------------------------------- |
| Lección           | [`m05/trabajos`](../es/m05/trabajos.md)                             |
| Archivo del video | `m05-trabajos-es.mp4`                                               |
| Graba             | Juan                                                                |
| Escena de OBS     | `Terminal`                                                          |
| Duración estimada | **4 min 35 s** (≈ 461 palabras a 130 por minuto + 63 s de comandos) |

Un trabajo es un script con directivas `#SBATCH`; las particiones de cada
clúster; enviarlo con `sbatch`, seguirlo con `squeue` (estados y razón de
espera), cancelarlo con `scancel` y ver cómo terminó con `sacct`. Los comandos
y el orden son los de las seis partes del resumen de la lección.

## Antes de grabar

- Sesión en la VM de práctica con una cuenta de demostración del curso de
  perfil Apolo II (su partición es `learning`).
- **El ejemplo es un script propio, `hola.sh`, no `curso.sh`**, para no hacer
  el laboratorio de memoria en el video. Se escribe antes en `~/demo`
  (`mkdir -p ~/demo && cd ~/demo`), y se graba desde esa carpeta:

  ```bash
  #!/bin/bash
  #SBATCH --job-name=hola
  #SBATCH --partition=learning
  #SBATCH --mem=100M
  #SBATCH --time=00:02:00
  #SBATCH --output=%x-%j.out

  echo "Hola desde $(hostname -s)"
  sleep 60
  echo "Listo"
  ```

- Una lámina en Canva con las dos tablas de particiones del resumen (Apolo II
  y Apolo III), con el tiempo máximo de cada una.
- **Sin el aviso de Apolo III** (memoria sin límite y `sacct` sin `MaxRSS` ni
  `TotalCPU`): va solo en la pestaña de la lección, para que el video no quede
  viejo cuando se aplique la P-07 (nota del 9-nov en la M-09).
- **En la edición:** cortar la espera hasta que el trabajo termine.

## Guion

### 0:00 · Entrada

| Qué se dice                                                                                                                       | Qué se muestra                             |
| --------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------ |
| «Hola. En este video vas a escribir un script de Slurm, enviarlo con sbatch, seguirlo en la cola, cancelarlo y ver cómo terminó.» | La terminal en la VM, con el prompt corto. |

### 0:10 · El login y los nodos de cómputo

| Qué se dice                                                                                                                                     | Qué se muestra     |
| ----------------------------------------------------------------------------------------------------------------------------------------------- | ------------------ |
| «Cuando entras a Apolo estás en el nodo de login. Ahí escribes tus archivos y envías trabajos, pero no calculas: el login lo comparten todos.»  | La terminal vacía. |
| «El cálculo corre en un nodo de cómputo, cuando Slurm le da turno a tu trabajo. Para eso escribes un script que le dice a Slurm qué necesitas.» | La terminal vacía. |

### 0:35 · Un trabajo es un script

| Qué se dice                                                                                                                                                                   | Qué se muestra                                                 |
| ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------- |
| «Este es un script de Slurm. Las líneas que empiezan por numeral SBATCH son las directivas: lo que le pides. Van juntas, arriba, antes del primer comando.»                   | Se escribe `cat hola.sh`; se señala el bloque de `#SBATCH`.    |
| «job-name es el nombre del trabajo. partition, la partición donde va a correr. mem, la memoria de todo el trabajo: si el programa usa más, Slurm lo detiene.»                 | Se señalan `--job-name`, `--partition` y `--mem`, una por una. |
| «time es el tiempo máximo: al cumplirse, Slurm lo detiene. Y output, el archivo donde queda lo que imprime: por ciento x es el nombre y por ciento j, el número del trabajo.» | Se señalan `--time` y `--output`.                              |
| «Debajo van los comandos, como si los escribieras en la terminal. Pide siempre memoria y tiempo cercanos a lo que usas.»                                                      | Se señalan las líneas de `echo` y `sleep`.                     |

### 1:35 · Las particiones

| Qué se dice                                                                                                                                        | Qué se muestra                                        |
| -------------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------- |
| «Una partición es una cola con sus propias reglas, como el tiempo máximo. sinfo te muestra las de tu clúster.»                                     | Se escribe `sinfo`.                                   |
| «Cada clúster tiene las suyas. Escribe siempre la partición en tu script: en Apolo III no hay una por defecto, y sin ella el trabajo no se envía.» | La lámina de las particiones de Apolo II y Apolo III. |

### 2:00 · Enviar y seguir

| Qué se dice                                                                                                                                                                                | Qué se muestra                                                                |
| ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | ----------------------------------------------------------------------------- |
| «Para enviarlo, sbatch y el script. Slurm te responde con un número: el JobID. Con él sigues, cancelas y revisas tu trabajo.»                                                              | Se escribe `sbatch hola.sh`; se señala `Submitted batch job <JobID>`.         |
| «squeue guion u y tu usuario muestra tus trabajos en la cola. La columna ST es el estado: R, corriendo; PD, en espera.»                                                                    | Se escribe `squeue -u $USER`; se señala la `R` en la columna `ST`.            |
| «Si está en espera, la última columna dice por qué. Priority es que otros van primero; Resources, que no hay núcleos o memoria libres. Las dos son normales: arranca solo cuando le toca.» | Texto sobre la terminal (Canva) con una línea de `squeue` en `PD (Priority)`. |

### 2:50 · Cancelar

| Qué se dice                                                                     | Qué se muestra                                                                                            |
| ------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------- |
| «Si te equivocaste, scancel y el JobID lo cancela, esté en espera o corriendo.» | Se envía `sbatch hola.sh` otra vez, se escribe `scancel <JobID>` con el número nuevo y `squeue -u $USER`. |

### 3:10 · Ver cómo terminó

| Qué se dice                                                                                                                                                   | Qué se muestra                                                                                           |
| ------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------- |
| «Cuando termina, sale de squeue. sacct guion j y el JobID te dice cómo terminó.»                                                                              | (Espera cortada en la edición.) Se escribe `sacct -j <JobID>` del primer trabajo; se señala `COMPLETED`. |
| «COMPLETED es que terminó bien. FAILED, que el programa dio un error. OUT_OF_MEMORY, que usó más memoria de la pedida, y TIMEOUT, que se le acabó el tiempo.» | Texto sobre la terminal (Canva) con los estados.                                                         |
| «Si un estado sale cortado con un más, como OUT_OF_ME más, es que no cabe en la columna.»                                                                     | Se señala `CANCELLED+` del trabajo cancelado.                                                            |
| «Con guion o eliges las columnas. MaxRSS es la memoria máxima que usó, en la fila del script: te sirve para pedir mejor la próxima vez.»                      | Se escribe `sacct -j <JobID> -o JobID,JobName,State,Elapsed,ReqMem,MaxRSS`; se señala `MaxRSS`.          |
| «Y lo que imprimió el programa está en su archivo de salida.»                                                                                                 | Se escribe `cat hola-<JobID>.out`.                                                                       |

### 4:20 · Salida

| Qué se dice                                                                                                                                                                                         | Qué se muestra                                        |
| --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------- |
| «En la práctica vas a ver un trabajo en espera y, en el laboratorio de memoria, uno que se queda sin memoria y que corriges con guion guion mem. Al final, corre apolo-training verificar memoria.» | La sección «Práctica» de la lección en la plataforma. |

## Después de grabar

Borrar el ejemplo de la cuenta de demostración: `rm -r ~/demo`.

## Revisión

- [ ] `hola.sh`, `sinfo`, `squeue`, `scancel` y `sacct` probados en la VM con la cuenta de demostración.
- [ ] Revisado por Byron antes de grabar.
- [ ] Dura 5 minutos o menos ya editado.
