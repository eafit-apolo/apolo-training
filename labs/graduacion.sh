#!/bin/bash
# Graduación del curso de inducción de Apolo: tu primer trabajo en tu clúster
# real. La partición no va en este script: se da al enviarlo, la de tu clúster.
#   Apolo II:   sbatch -p learning graduacion.sh
#   Apolo III:  sbatch -p bigmem graduacion.sh
# Cuando termine: apolo-training verificar graduacion JOBID
#SBATCH --job-name=curso-graduacion      # no lo cambies: el verificador lo busca así
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=2
#SBATCH --mem=1G
#SBATCH --time=00:05:00
#SBATCH --output=%x-%j.out               # queda como curso-graduacion-JobID.out

module load py3-numpy/1.26.4

echo "Graduación de $USER | partición: $SLURM_JOB_PARTITION"
python3 pi.py paralelo 400000000 2
