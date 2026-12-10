# modulefiles

Modulefiles de Lmod.

- `apolo-training/1.0.lua`: pone `apolo-training` en el `PATH` y define
  `APOLO_TRAINING` con la carpeta de instalación,
  `/opt/ohpc/pub/apps/apolo-training/1.0` (la misma en la VM, Apolo II y
  Apolo III). En Apolo II y Apolo III también define `APOLO_TRAINING_CLUSTER`
  con el archivo `cluster` de la instalación. Se instala en
  `/opt/ohpc/pub/modulefiles`, que ya está en el `MODULEPATH` de OpenHPC: se
  ve sin `module use`. Cómo se instala: «Instalación» en `verifier/README.md`
  (V-06).
