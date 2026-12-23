#!/usr/bin/env bash
# Télécharge les bougies M1 des indices (Dukascopy, cours acheteur et vendeur, 2012 -> aujourd'hui) et prépare :
#   data/idx/<INDICE>.parquet    fichiers de recherche (heure UTC, spread enregistré de chaque minute)
#   data/m1/<INDICE>_DUKA.csv    fichiers de l'émulateur (heure serveur = New York + 7 h, spread en points)
#   data/m1/US100_NOW.csv        le même US100 avec le spread d'aujourd'hui sur tout l'historique (0,5 pb du prix)
#   data/idx_hd/<INDICE>.parquet seconde source indépendante 2010-2018 (HistData), pour la carte de l'OPR classique
# usage : tools/data/fetch_indices.sh [US100 US500 ...]    (par défaut tous les indices : environ 1 Go, 30 à 60 minutes)
# DATA_DIR=<dossier> permet d'écrire ailleurs que dans data/.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
DATA="${DATA_DIR:-$ROOT/data}"
RAW="$DATA/raw"
mkdir -p "$RAW/duka" "$DATA/idx" "$DATA/m1"
python3 "$ROOT/tools/data/fetch_duka.py" "$RAW/duka" "$@"
python3 "$ROOT/tools/data/build_indices.py" "$RAW/duka" "$DATA/idx" "$DATA/m1" "$@"
if [ -f "$DATA/m1/US100_DUKA.csv" ]; then
  python3 "$ROOT/tools/data/make_now_csv.py" "$DATA/m1/US100_DUKA.csv" "$DATA/m1/US100_NOW.csv"
fi
# seconde source (facultative) : uniquement quand tous les indices sont demandés
if [ $# -eq 0 ]; then
  if [ ! -d "$RAW/fxm1" ]; then
    git clone --filter=blob:none --no-checkout --depth 1 https://github.com/riknv/fx-m1-data.git "$RAW/fxm1"
  fi
  (cd "$RAW/fxm1" && git checkout HEAD -- nsxusd spxusd grxeur frxeur ukxgbp jpxjpy)
  python3 "$ROOT/tools/data/build_histdata_idx.py" "$RAW/fxm1" "$DATA/idx_hd"
fi
