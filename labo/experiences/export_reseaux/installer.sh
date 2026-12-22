#!/bin/bash
# Refait l'environnement d'entrainement des reseaux (question 6), a part du Python du systeme : rien n'est installe ailleurs.
# Usage : labo/experiences/export_reseaux/installer.sh [DOSSIER]
#   DOSSIER : par defaut la variable RESEAUX_ENV, sinon /tmp/scalpia_reseaux_env (jamais dans le depot git).
# Tout vient de l'index officiel des paquets Python (pypi.org), sans compte. TOUTES les versions sont figees, dependances comprises
# (verifie par la question 0 de essais.py). numpy et ml_dtypes sont ceux du systeme s'ils ont deja la version ecrite ici ;
# sinon la bonne version est installee dans l'environnement a part, sans toucher au systeme (scipy ne sert pas). Essaye avec Python 3.13.
# Code 0 : pret ; 1 : installation impossible (reseau refuse, place manquante) ou plus de 1,5 Go installes.
set -eu
DOSSIER="${1:-${RESEAUX_ENV:-/tmp/scalpia_reseaux_env}}"
PAQUETS="jax==0.12.2 jaxlib==0.12.2 optax==0.2.9 absl-py==2.5.1 opt_einsum==3.4.0 numpy==2.5.3 ml_dtypes==0.7.0"
[ -x "$DOSSIER/bin/python" ] || python3 -m venv --system-site-packages "$DOSSIER"
"$DOSSIER/bin/python" -m pip install --index-url https://pypi.org/simple --only-binary=:all: --no-cache-dir $PAQUETS || {
    echo "ECHEC : telechargement refuse ou impossible ; la question 6 (b) sera sautee" >&2; exit 1; }
MO=$(du -sm "$DOSSIER" | cut -f1)
echo "Installe dans $DOSSIER : $MO Mo"
[ "$MO" -lt 1500 ] || { echo "ECHEC : plus de 1,5 Go" >&2; exit 1; }
"$DOSSIER/bin/python" -m pip list --local
JAX_PLATFORMS=cpu "$DOSSIER/bin/python" -c "import jax, optax, numpy; print('jax', jax.__version__, 'numpy', numpy.__version__, jax.devices())"
