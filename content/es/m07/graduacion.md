---
id: m07/graduacion
titulo: Graduación en tu clúster real
orden: 2
duracion: 5
---

## Objetivos

Al terminar podrás:

- Enviar tu primer trabajo en tu clúster real, con lo de los módulos 4 a 6.
- Verificarlo con `apolo-training verificar graduacion` y su JobID.
- Enviar tu graduación desde Mi progreso para que la revise un instructor.

## Resumen

La graduación es lo único del curso que pasa en **tu clúster real**, no en la
VM de práctica: un trabajo corto que ya viene listo en `graduacion.sh`. Lo
envías, lo verificas con su JobID y pegas el resultado en Mi progreso. Un
instructor lo revisa.

### 1. El trabajo de graduación

`graduacion.sh` usa lo de los módulos 4 a 6: carga `py3-numpy/1.26.4`, pide 2
núcleos para un `pi.py` de 2 procesos, `--mem=1G` y 5 minutos. Corre unos
segundos. No lo edites: el verificador lo busca por su nombre,
`curso-graduacion`.

Es la excepción a la regla del módulo 5: no trae `#SBATCH --partition`. La
partición la das al enviarlo, con `-p`, para que el mismo script sirva en los
dos clústeres: `learning` en Apolo II y `bigmem` en Apolo III.

### 2. Qué revisa el verificador

`apolo-training verificar graduacion <JobID>`, en tu clúster, revisa que el
trabajo:

- Sea tuyo y de los últimos 30 días.
- Se llame `curso-graduacion`.
- Haya corrido en la partición del curso de tu clúster.
- Haya terminado en `COMPLETED`.

Si algo falta, te dice qué hacer. Si aprueba, imprime tres líneas: el
resultado, los datos del trabajo (los que el instructor compara en tu clúster)
y que las copies en Mi progreso. No mide la eficiencia.

### 3. Enviarla en Mi progreso

En **Mi progreso**, en la sección **Graduación en tu clúster real**, pegas el
JobID y toda la salida del verificador. Un instructor confirma el trabajo en tu
clúster y aprueba tu graduación, o la rechaza con un comentario que ves ahí
mismo. La puedes enviar aunque te falten prácticas en la VM, pero para aprobar
el curso necesitas todo (módulo 9).

## Práctica

En **tu clúster real**, con tu cuenta de Apolo, no la de la VM de práctica.

1. Con la VPN encendida, conéctate al login de tu clúster:

   ::: apolo2

   ```bash
   ssh <usuario>@apolo.eafit.edu.co
   ```

   :::

   ::: apolo3

   ```bash
   ssh <usuario>@apolo-3.eafit.edu.co
   ```

   :::

2. Carga el verificador y prepara tu carpeta:

   ```bash
   module load apolo-training
   apolo-training preparar
   ```

   ```text
   Listo: el material del curso quedó en ~/apolo-training
   ```

   También copia el material de las prácticas de la VM; para la graduación
   solo usas `graduacion.sh` y `pi.py`.

3. Entra a la carpeta y envía el trabajo con la partición de tu clúster.
   Anota el número que responde `sbatch`: es el JobID.

   ::: apolo2

   ```bash
   cd ~/apolo-training
   sbatch -p learning graduacion.sh
   ```

   :::

   ::: apolo3

   ```bash
   cd ~/apolo-training
   sbatch -p bigmem graduacion.sh
   ```

   :::

   ```text
   Submitted batch job <JobID>
   ```

4. Síguelo hasta que ya no aparezca. Corre unos segundos, pero si el clúster
   está ocupado espera en la cola con `PD`:

   ```bash
   squeue -u $USER
   ```

   Si quieres ver qué calculó, mira su archivo de salida:

   ```bash
   cat curso-graduacion-<JobID>.out
   ```

5. Verifícalo con su JobID:

   ```bash
   apolo-training verificar graduacion <JobID>
   ```

   ::: apolo2

   ```text
   [APROBADO] Tu graduación en Apolo II: el trabajo <JobID> corrió en learning y terminó bien.
   Trabajo <JobID> | curso-graduacion | usuario <usuario> | partición learning | COMPLETED | duración 00:00:05 | clúster en Slurm: <nombre>
   Copia el JobID y estas líneas en Mi progreso de la plataforma: un instructor revisará tu graduación.
   ```

   :::

   ::: apolo3

   ```text
   [APROBADO] Tu graduación en Apolo III: el trabajo <JobID> corrió en bigmem y terminó bien.
   Trabajo <JobID> | curso-graduacion | usuario <usuario> | partición bigmem | COMPLETED | duración 00:00:04 | clúster en Slurm: <nombre>
   Copia el JobID y estas líneas en Mi progreso de la plataforma: un instructor revisará tu graduación.
   ```

   :::

6. En la plataforma, abre **Mi progreso** y, en **Graduación en tu clúster
   real**, pega el JobID y las tres líneas. Pulsa **Enviar graduación**.
7. Marca esta lección como completada y sigue con el módulo 8: no hace falta
   esperar la revisión. Mi progreso te dice cuándo la aprueban, o te muestra el
   comentario si la rechazan.

## Si algo falla

- **`sbatch: error: Batch job submission failed: No partition specified or system default partition`:**
  en Apolo III faltó `-p bigmem`. Envíalo otra vez con la partición.
- **`[PENDIENTE] El trabajo <JobID> corrió en la partición «longjobs», y en Apolo II la graduación va en learning.`:**
  lo enviaste sin `-p` (en Apolo II, sin partición, va a `longjobs`) o con otra
  partición. Envíalo con `sbatch -p learning graduacion.sh` y verifica el
  número nuevo.
- **`El trabajo <JobID> todavía está en PENDING`** (o en `RUNNING`)**:** sigue
  en la cola o corriendo. Síguelo con `squeue -u $USER` y verifícalo cuando ya
  no aparezca.
- **`No encuentro el trabajo <JobID> entre tus trabajos de los últimos 30 días…`:**
  revisa el número: es el de `Submitted batch job …`. Si lo enviaste en otro
  clúster o con otro usuario, verifícalo allá.
- **`El trabajo <JobID> se llama «curso-memoria», no curso-graduacion.`:**
  enviaste otro script. Entra a `~/apolo-training` y envía `graduacion.sh`.
- **`El trabajo <JobID> terminó en FAILED, no en COMPLETED.`:** mira el error
  al final de `curso-graduacion-<JobID>.out`. Si dice
  `python3: can't open file '…/pi.py'`, lo enviaste desde otra carpeta: el
  trabajo corre en la carpeta desde donde lo envías. Entra a `~/apolo-training`
  y envíalo otra vez.
- **`La graduación se hace en tu clúster real (Apolo II o Apolo III), no en la máquina de práctica…`:**
  estás en la VM. Conéctate al login de tu clúster (paso 1).
- **`apolo-training: command not found`:** falta `module load apolo-training`.
  Cada sesión nueva empieza sin el módulo.
- **`Indica el número del trabajo de graduación…`:** falta el JobID después de
  `graduacion`.
- **Tu graduación fue rechazada:** Mi progreso muestra el comentario del
  instructor. Corrige lo que dice y envíala otra vez.

¿Sigue sin funcionar? Escribe a `apolo@eafit.edu.co` con tu clúster, tu
usuario, el JobID y el mensaje de error.
