#!/usr/bin/env bash
# Instala el verificador apolo-training, el material del curso y su modulefile
# en un clúster real (V-06): Apolo II o Apolo III. La VM de práctica lo recibe
# con el rol verificador de Ansible; aquí no hay Ansible.
#
#   sudo verifier/instalar-cluster.sh apolo2 --simular   # solo muestra los comandos
#   sudo verifier/instalar-cluster.sh apolo2             # instala
#
# Se corre desde una copia del repo, como root, en el nodo donde
# /opt/ohpc/pub se puede escribir (el que lo comparte con los demás). No usa
# dnf ni toca nada fuera de /opt/ohpc/pub/apps/apolo-training y
# /opt/ohpc/pub/modulefiles/apolo-training. Se puede repetir.
set -euo pipefail

BASE=/opt/ohpc/pub/apps/apolo-training/1.0   # la de modulefiles/apolo-training/1.0.lua
MODULEFILES=/opt/ohpc/pub/modulefiles        # en el MODULEPATH de OpenHPC al entrar
REPO=$(cd "$(dirname "$0")/.." && pwd)

uso() {
    echo "uso: $0 apolo2|apolo3 [--simular]" >&2
    exit 2
}

[ $# -ge 1 ] || uso
CLUSTER=$1
case "$CLUSTER" in apolo2 | apolo3) ;; *) uso ;; esac
SIMULAR=false
if [ $# -eq 2 ]; then
    [ "$2" = "--simular" ] || uso
    SIMULAR=true
fi
[ $# -le 2 ] || uso

hacer() {
    echo "+ $*"
    if [ "$SIMULAR" = false ]; then
        "$@"
    fi
}

# Antes de tocar nada.
[ -f "$REPO/verifier/apolo_training.py" ] && [ -d "$REPO/labs" ] ||
    { echo "no encuentro verifier/ y labs/ en $REPO" >&2; exit 1; }
[ -d "$MODULEFILES" ] ||
    { echo "no existe $MODULEFILES: ¿es un clúster con OpenHPC?" >&2; exit 1; }
if [ "$SIMULAR" = false ] && [ "$(id -u)" -ne 0 ]; then
    echo "hay que correrlo como root (o con --simular)" >&2
    exit 1
fi

hacer install -d -o root -g root -m 0755 "$BASE/bin" "$BASE/labs" "$MODULEFILES/apolo-training"
hacer install -o root -g root -m 0755 "$REPO/verifier/apolo_training.py" "$BASE/bin/apolo-training"
# Material de solo lectura: apolo-training preparar lo copia al home.
hacer cp -R "$REPO/labs/." "$BASE/labs/"
# Antes de la P-04, curso.sh se instalaba tal cual; ahora sale de curso.sh.j2.
hacer rm -f "$BASE/labs/curso.sh"
hacer chown -R root:root "$BASE/labs"
hacer find "$BASE/labs" -type d -exec chmod 0755 {} +
hacer find "$BASE/labs" -type f -exec chmod 0644 {} +
# El modulefile lo lee para fijar APOLO_TRAINING_CLUSTER.
echo "+ echo $CLUSTER > $BASE/cluster"
if [ "$SIMULAR" = false ]; then
    echo "$CLUSTER" >"$BASE/cluster"
    chmod 0644 "$BASE/cluster"
fi
hacer install -o root -g root -m 0644 "$REPO/modulefiles/apolo-training/1.0.lua" \
    "$MODULEFILES/apolo-training/1.0.lua"

if [ "$SIMULAR" = false ]; then
    APOLO_TRAINING=$BASE "$BASE/bin/apolo-training" ayuda >/dev/null
    echo
    echo "Listo en $CLUSTER. Comprobar como un usuario cualquiera, en el nodo de login:"
    echo "  module avail apolo-training"
    echo "  module load apolo-training && apolo-training ayuda && echo \$APOLO_TRAINING_CLUSTER"
fi
