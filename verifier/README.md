# verifier

Verificador `apolo-training`: revisa las siete prácticas del curso de
inducción en la máquina de práctica y la graduación en el clúster real del
usuario. Es un solo archivo,
`apolo_training.py`, que funciona con Python 3.6 o superior y usa solo la
biblioteca estándar.

## Uso

```bash
module load apolo-training
apolo-training preparar             # copia el material a ~/apolo-training
apolo-training verificar memoria    # revisa una práctica
apolo-training progreso             # las siete prácticas y su estado
apolo-training eficiencia 1234      # cuánto de lo reservado usó un trabajo
apolo-training verificar graduacion 1234   # la graduación, en Apolo II o Apolo III
apolo-training ayuda
```

`preparar` no sobrescribe lo que el usuario ya tiene: solo copia lo que falta.
`curso.sh` lo escribe desde `labs/curso.sh.j2` con la partición del perfil
(`APOLO_TRAINING_CLUSTER`, P-04): `learning` en `apolo2` y `bigmem` en
`apolo3`. Sin perfil deja `<partición>` y avisa cuál poner.

`verificar` termina con código 0 si la práctica (o la graduación) está
aprobada, 1 si está
pendiente y 2 si hubo un error de uso (práctica que no existe, sacct que no
responde, material que falta).

### Idioma

Español por defecto. Inglés con `--lang en` en cualquier posición del
comando, o con `export APOLO_TRAINING_LANG=en`. `--lang` manda sobre la
variable. No se usa `LANG`: Rocky trae `en_US.UTF-8` y cada cliente SSH envía
el suyo. Los nombres de los comandos y de las prácticas no se traducen.

## Cómo se verifica cada práctica

| Práctica   | Aprueba cuando…                                                                                            |
| ---------- | ---------------------------------------------------------------------------------------------------------- |
| `conexion` | el comando corre dentro de una sesión SSH (la terminal de la plataforma también entra por SSH).            |
| `terminal` | `~/apolo-training/terminal/respuesta.txt` contiene la clave escondida en el material original.             |
| `archivos` | `~/apolo-training/archivos/vuelta.txt` contiene el código de `ida.txt`, que `preparar` genera por usuario. |
| `modulos`  | hay un trabajo `curso-modulos` en estado `COMPLETED`.                                                      |
| `memoria`  | hay un `curso-memoria` en `OUT_OF_MEMORY` y otro en `COMPLETED`.                                           |
| `nucleos`  | un `curso-nucleos` con 4 núcleos o más usó menos del 50 % de lo reservado.                                 |
| `paralelo` | un `curso-paralelo` con 4 núcleos o más usó el 50 % o más de lo reservado.                                 |

Las prácticas de Slurm leen `sacct` del propio usuario en los últimos 30 días.
Si el clúster no registra el uso de CPU (como Apolo III), lo dicen en vez de
dar un resultado falso.

### Lo que puede confundir a `sacct` (V-09)

- **Números repetidos.** En Apolo II el contador de JobID se reinició, así que
  dos trabajos distintos pueden tener el mismo número. Cada trabajo se junta
  con sus pasos en el orden en que los da `sacct`, nunca por número. Para
  buscar un trabajo por su número (`eficiencia JOBID` y la graduación),
  `buscar_trabajo()` pide todos los registros con
  `sacct -D -j JOBID -u USUARIO` y se queda con el de envío (`Submit`) más
  reciente. Las fechas se piden con `SLURM_TIME_FORMAT=standard` para poder
  compararlas.
- **Trabajos fantasma (runaway).** Quedan en la base de datos como `RUNNING`
  sin hora de fin, así que salen en cualquier ventana de fechas, aunque Slurm
  ya no los tenga. Un trabajo `RUNNING` que `squeue -h -r -t all -u USUARIO`
  no conoce no cuenta para las prácticas, y `eficiencia` avisa que es un
  registro abierto. `squeue` se consulta una sola vez y solo si hay algún
  `RUNNING`; si no responde, no se descarta nada (mejor mostrar un trabajo
  como corriendo que esconder uno real).
- **Campos vacíos.** Apolo III no registra `TotalCPU` ni `MaxRSS`: ver arriba.

`archivos` se puede aprobar con un `cp ida.txt vuelta.txt` en el servidor; se
aceptó así. Queda como opción futura revisar el registro de SFTP de `sshd`.

## Graduación (V-07)

`apolo-training verificar graduacion JOBID` se corre en el login de Apolo II o
Apolo III, después de `sbatch -p learning graduacion.sh` (Apolo II) o
`sbatch -p bigmem graduacion.sh` (Apolo III). `labs/graduacion.sh` es el mismo
en los dos: trabajo `curso-graduacion`, 2 núcleos, `--mem=1G`, 5 minutos y
`pi.py paralelo` con `py3-numpy/1.26.4`, unos segundos; la partición va en la
línea de comandos. Revisa, en este orden, y se detiene en lo primero que falle:

1. **Que sea un clúster real.** Lo dice el archivo `cluster` de la instalación
   (`apolo2` o `apolo3`, de `verifier/instalar-cluster.sh`). En la VM no
   existe: aunque la VM tenga `learning`, `bigmem` y `APOLO_TRAINING_CLUSTER`,
   una graduación ahí no vale, y no se consulta `sacct`.
2. **Que el trabajo sea del usuario** y de los últimos 30 días:
   `buscar_trabajo()` con `sacct -D -j JOBID -u USUARIO` (el de otro usuario
   no aparece) y el envío más reciente si el número se repite.
3. Que no sea un **fantasma**.
4. Que se llame **`curso-graduacion`**.
5. Que **haya terminado** (si está en cola o corriendo, pide esperar).
6. Que haya corrido en la **partición del curso** de ese clúster (`learning` o
   `bigmem`); si no, dice con qué `-p` enviarlo.
7. Que haya terminado en **`COMPLETED`**; si no, dice el estado y el `.out`
   que hay que mirar.

No mide eficiencia: Apolo III no registra el uso real (P-05). Además del
resultado, imprime una línea con el JobID, el nombre, el usuario, la
partición, el estado, la duración y el nombre del clúster en Slurm, y, si se
aprueba, que se copie todo en Mi progreso. Es lo que el instructor compara con
el `sacct -D -j JOBID -u USUARIO` que le da el panel. No está entre las siete
prácticas (`PRACTICAS`, `VERIFICADORES`): no sale en `progreso` ni en el
reporte de la VM (V-05), porque necesita el JobID y se aprueba en la plataforma.

## Instalación

La misma ruta en la VM de práctica, Apolo II y Apolo III (V-06), todo de root:

| Ruta                                                       | Qué es                                                       |
| ---------------------------------------------------------- | ------------------------------------------------------------ |
| `/opt/ohpc/pub/apps/apolo-training/1.0/bin/apolo-training` | Copia de `apolo_training.py`, 755                            |
| `/opt/ohpc/pub/apps/apolo-training/1.0/labs/`              | Copia de `labs/`, 644 (carpetas 755)                         |
| `/opt/ohpc/pub/apps/apolo-training/1.0/cluster`            | Solo en Apolo II y Apolo III: `apolo2` o `apolo3`            |
| `/opt/ohpc/pub/modulefiles/apolo-training/1.0.lua`         | `modulefiles/apolo-training/1.0.lua`; se ve sin `module use` |

- **VM de práctica (116):** el rol `verificador` de Ansible (`site.yml`). Ahí
  no hay archivo `cluster`: cada usuario tiene su perfil y
  `APOLO_TRAINING_CLUSTER` la pone `/etc/profile.d/apolo-training.sh` (P-03).
  `apolo-training-admin` (altas y reporte) importa este mismo verificador.
- **Apolo II y Apolo III:** `verifier/instalar-cluster.sh apolo2|apolo3`, como
  root, desde una copia del repo, en el nodo donde se puede escribir
  `/opt/ohpc/pub`. Con `--simular` solo muestra los comandos (para que los
  revise la coordinación). No usa dnf ni toca nada fuera de esas dos carpetas,
  y se puede repetir.

El modulefile agrega `bin/` al `PATH`, define `APOLO_TRAINING` con la carpeta
de instalación y, si existe el archivo `cluster`, `APOLO_TRAINING_CLUSTER`.
Para actualizar, se repite la instalación; ni el rol ni el script borran de
`labs/` lo que se quite del repo. Sin `APOLO_TRAINING`, el verificador
busca `labs/` junto a su propia carpeta, así que en el repo funciona con
`python3 verifier/apolo_training.py`.

## Pruebas

```bash
python3 -m venv .venv
.venv/bin/pip install -r verifier/requirements-dev.txt
.venv/bin/python -m pytest verifier
```

- `tests/bin/sacct` es un sacct simulado que responde con los trabajos de
  `tests/escenarios/` (todo hecho, solo el fallo de memoria, nada hecho, un
  clúster como Apolo III, un contador de JobID reiniciado con fantasmas, la
  salida real de la VM 116, `vm116.json`, tomada en la V-03, y un trabajo de
  graduación por caso, `graduacion.json`). Con `-u`, las filas que traen
  `User` solo le salen a ese usuario.
- `tests/bin/squeue` es un squeue simulado: da los trabajos `RUNNING` y
  `PENDING` del mismo escenario, menos los marcados con `"Fantasma": true`.
- Cada prueba usa un `HOME` temporal, así que no toca tu carpeta.
- En CI corren con Python 3.12 y 3.6 (`.github/workflows/calidad.yml`).

## Para reusarlo desde el reporte de la plataforma

Cada práctica es una función que recibe un `Contexto` y devuelve
`(aprobada, clave_del_mensaje, parámetros)`, sin imprimir nada:

```python
import apolo_training as at

ctx = at.Contexto(usuario="ana", home="/home/ana")
aprobada, clave, params = at.VERIFICADORES["memoria"](ctx)
```

`conexion` depende del entorno de la sesión, así que desde otro proceso
(por ejemplo, como root) no sirve tal cual.

Para no preguntarle a `squeue` por cada usuario, el reporte puede pasar el
conjunto de JobID de una sola llamada (`squeue -h -r -t all -o %i`):

```python
vivos = {"1234", "1250_3"}  # lo que dio squeue
ctx = at.Contexto(usuario="ana", home="/home/ana", cluster="apolo2", vivos=vivos)
```

Para buscar un trabajo por su número, sin confundirse con otro que tenga el
mismo:

```python
trabajo, pasos = at.buscar_trabajo(
    ctx, "1234", ("JobID", "JobName", "State", "Partition")
)
```

Devuelve diccionarios campo → valor (más `Submit` y, en el trabajo,
`fantasma`), o `None` si el usuario no tiene ese trabajo en los últimos 30 días.

## Compatibilidad con Python 3.6

No uses `text=`, `capture_output=`, `dataclasses`, el operador `:=` ni nada
posterior a 3.6. `verifier/ruff.toml` apaga las reglas de ruff que propondrían
esos cambios, y el job `verificador (3.6)` lo comprueba en cada PR.
