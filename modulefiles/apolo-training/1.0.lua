-- apolo-training/1.0.lua
-- Verificador y material del curso de inducción de Apolo (V-06).
-- Va en /opt/ohpc/pub/modulefiles/apolo-training/1.0.lua, que ya está en el
-- MODULEPATH de la VM de práctica, Apolo II y Apolo III: se ve sin module use.

help([[
Verificador y material del curso de inducción de Apolo.
Apolo induction course checker and material.

  apolo-training preparar
  apolo-training verificar PRÁCTICA
  apolo-training progreso
  apolo-training ayuda
]])

whatis("Name: apolo-training")
whatis("Version: 1.0")
whatis("Description: verificador y material del curso de inducción de Apolo")

-- La misma ruta en los tres: bin/apolo-training y labs/.
local base = "/opt/ohpc/pub/apps/apolo-training/1.0"
prepend_path("PATH", pathJoin(base, "bin"))
setenv("APOLO_TRAINING", base)

-- En Apolo II y Apolo III, el archivo cluster de la instalación dice cuál es
-- (apolo2 o apolo3): el verificador lo usa para la partición de la graduación
-- y sus mensajes de Apolo III. En la VM no existe, porque ahí cada usuario
-- tiene su perfil y lo pone /etc/profile.d/apolo-training.sh (P-03).
local archivo = io.open(pathJoin(base, "cluster"), "r")
if archivo then
    local cluster = archivo:read("*l")
    archivo:close()
    if cluster == "apolo2" or cluster == "apolo3" then
        setenv("APOLO_TRAINING_CLUSTER", cluster)
    end
end
