# Guion: Módulos

| Dato              | Valor                                                          |
| ----------------- | -------------------------------------------------------------- |
| Lección           | `m04/modulos` (la escribe la C-06)                             |
| Archivo del video | `m04-modulos-es.mp4`                                           |
| Graba             | Byron                                                          |
| Escena de OBS     | `Terminal`                                                     |
| Duración estimada | **3 min** (≈ 270 palabras a 130 por minuto + 40 s de comandos) |

Qué es un módulo y por qué no se instala nada; `module avail`, `module load`,
`module list` y `module purge`; el paso extra de Apolo III; y dónde va el
`module load` para que funcione en un trabajo. Los comandos y el orden deben
coincidir con el resumen de la C-06. Sin `module spider`: el curso es de uso
básico y `module load` ya carga lo que cada módulo necesita.

## Antes de grabar

- Sesión en la VM de práctica con una cuenta de demostración.
- El ejemplo es **`py3-scipy`**, no el módulo de numpy del laboratorio, para no
  darle la respuesta al usuario. Por confirmar en la VM antes de grabar:
  - Que `module avail` lo muestre.
  - Que, con el módulo cargado, `python3 -c "import scipy"` funcione.
  - Si no está en la VM, cambiarlo por otro módulo que sí esté y no sea el del
    laboratorio, y ajustar el guion.
- Un script corto de ejemplo, `ejemplo.sh`, con un `module load` antes del
  programa (ver «Dentro de un trabajo»).
- **En la edición:** cortar la espera de `module avail` si tarda, y tapar
  nombres internos si alguno aparece en las rutas.

## Guion

### 0:00 · Entrada

| Qué se dice                                                                                          | Qué se muestra                             |
| ---------------------------------------------------------------------------------------------------- | ------------------------------------------ |
| «Hola. En este video vas a buscar y cargar el software que necesitas con module, sin instalar nada.» | La terminal en la VM, con el prompt corto. |

### 0:10 · Qué es un módulo

| Qué se dice                                                                                                                                                                 | Qué se muestra     |
| --------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------ |
| «En Apolo no instalas programas con dnf ni con apt: no tienes permisos de administrador, y no hace falta. El software ya está instalado, muchas veces en varias versiones.» | La terminal vacía. |
| «Para usarlo, cargas un módulo. Un módulo prepara tu sesión para un programa: lo cargas cuando lo necesitas y lo quitas cuando terminas.»                                   | La terminal vacía. |

### 0:35 · Ver lo que hay: module avail

| Qué se dice                                                                                                                             | Qué se muestra                                                                   |
| --------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------- |
| «module avail lista lo que puedes cargar ahora mismo. Los que tienen una L ya están cargados: vienen al entrar.»                        | Se escribe `module avail`; se sube despacio por la salida y se señala una `(L)`. |
| «Busca en la lista el programa que necesitas. Por ejemplo, scipy para Python.»                                                          | Se señala `py3-scipy` y su versión en la salida de `module avail`.               |
| «Algunos programas aparecen solo después de cargar otro módulo del que dependen. Si no encuentras lo que buscas, escríbenos a soporte.» | La salida de `module avail`, quieta.                                             |

### 1:20 · Cargar, ver y quitar

| Qué se dice                                                                                                          | Qué se muestra                                                                     |
| -------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------- |
| «Para cargarlo, module load y el nombre. Carga también lo que ese programa necesita: no tienes que cargar nada más.» | Se escribe `module load py3-scipy`.                                                |
| «module list muestra lo que tienes cargado. Ahí está.»                                                               | Se escribe `module list`; se señala `py3-scipy`.                                   |
| «Y ahora Python encuentra scipy.»                                                                                    | Se escribe `python3 -c "import scipy; print(scipy.__version__)"`; sale la versión. |
| «Si quieres empezar de cero, module purge quita todos los módulos cargados.»                                         | Se escribe `module purge` y luego `module list`, que ya no muestra nada.           |

### 2:00 · Dentro de un trabajo

| Qué se dice                                                                                                                                                        | Qué se muestra                                                                                           |
| ------------------------------------------------------------------------------------------------------------------------------------------------------------------ | -------------------------------------------------------------------------------------------------------- |
| «Lo más importante: tu trabajo de Slurm no corre en esta terminal, sino en un nodo de cómputo. Por eso el module load va dentro del script, antes de tu programa.» | Se escribe `cat ejemplo.sh`; se señala la línea `module load py3-scipy` encima de la línea de `python3`. |
| «Así el trabajo carga lo mismo cada vez, sin depender de lo que tengas cargado en la terminal cuando lo envías.»                                                   | El mismo script, quieto.                                                                                 |

### 2:15 · Salida

| Qué se dice                                                                                                                                                                   | Qué se muestra                                        |
| ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------- |
| «En el laboratorio de abajo hay un trabajo que falla porque le falta un módulo. Encuéntralo con module avail, cárgalo en el script y corre apolo-training verificar modulos.» | La sección «Práctica» de la lección en la plataforma. |

## Revisión

- [ ] Ejemplo de `py3-scipy` probado en la VM.
- [ ] Revisado por Juan antes de grabar.
- [ ] Dura 5 minutos o menos ya editado.
