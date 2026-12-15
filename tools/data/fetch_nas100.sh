#!/usr/bin/env bash
# Télécharge les données publiques utilisées pour le robot Nasdaq 100 et reconstruit les jeux de recherche.
#   usage : tools/data/fetch_nas100.sh [--sans-ticks]
# Tout provient de dépôts publics (GitHub, Hugging Face). Aucun accès direct au flux d'un courtier.
# Résultat : data/nas100/{cfd_m1,nq_m1,es_m1,ticks_m1}.parquet et data/m1/USTEC_MT5.csv (ignorés par git).
# Espace disque nécessaire : environ 5 Go (dont 3,7 Go de ticks). Durée : 10 à 30 minutes selon la connexion.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
RAW="$ROOT/data/raw"; OUT="$ROOT/data"
TICKS=1; [ "${1:-}" = "--sans-ticks" ] && TICKS=0
mkdir -p "$RAW/logs" "$OUT/nas100" "$OUT/m1"

clone_partial() {  # clone_partial <url> <dossier> <chemins...> : clone sans les fichiers, puis extrait seulement les chemins utiles
  local url="$1" dir="$2"; shift 2
  if [ ! -d "$RAW/$dir/.git" ]; then
    git clone --filter=blob:none --no-checkout --depth 1 "$url" "$RAW/$dir"
  fi
  (cd "$RAW/$dir" && git checkout HEAD -- "$@")
}

# 1) CFD NAS100 M1 2011-2015 : barres HistData NSXUSD (dépôt miroir public riknv/fx-m1-data)
clone_partial https://github.com/riknv/fx-m1-data.git fxm1 nsxusd
# 2) CFD NAS100 M1 2016-2026 : Darthh/Nasdaq-QQQ-Options-Data, dossier nasdaq100/nas100-m1
clone_partial https://github.com/Darthh/Nasdaq-QQQ-Options-Data.git darthh README.md nasdaq100
# 3) Contrats à terme NQ et ES M1 (contrôle croisé) : TamaraKGreen/nq-futures-stats-research
clone_partial https://github.com/TamaraKGreen/nq-futures-stats-research.git tkg README.md DATA.md research/data

# 4) Ticks achat/vente USTECH 2021-05 -> 2026-05 (CarlosSilva1/ustech-ticks, CC BY 4.0, 212 fichiers, 3,7 Go)
if [ "$TICKS" = 1 ]; then
  python3 -I - "$RAW/ustech-ticks" <<'PY'
import json, os, sys, time, urllib.request
out = sys.argv[1]
api = "https://huggingface.co/api/datasets/CarlosSilva1/ustech-ticks/tree/main?recursive=true&limit=1000"
tree = json.load(urllib.request.urlopen(api, timeout=60))
files = [(x["path"], x["size"]) for x in tree if x.get("type") == "file" and x["path"].endswith(".parquet")]
print(len(files), "fichiers de ticks,", round(sum(s for _, s in files) / 1e9, 2), "Go")
failed = []
for i, (path, size) in enumerate(files):
    dst = os.path.join(out, path)
    if os.path.exists(dst) and os.path.getsize(dst) == size:
        continue                                   # déjà présent : le téléchargement est reprenable
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    url = "https://huggingface.co/datasets/CarlosSilva1/ustech-ticks/resolve/main/" + path
    for attempt in range(4):
        try:
            with urllib.request.urlopen(url, timeout=120) as r, open(dst + ".part", "wb") as f:
                while True:
                    block = r.read(1 << 20)
                    if not block:
                        break
                    f.write(block)
            if os.path.getsize(dst + ".part") != size:
                raise IOError("taille inattendue")
            os.replace(dst + ".part", dst)
            break
        except Exception as e:                     # erreur réseau : attente croissante, 4 essais au plus
            time.sleep(5 * (attempt + 1))
    else:
        failed.append(path)
    if i % 20 == 0:
        print(i, "/", len(files), path, flush=True)
if failed:
    sys.exit("fichiers non téléchargés : " + ", ".join(failed))
PY
  python3 -I "$ROOT/tools/nas100/build_ticks_m1.py" "$RAW/ustech-ticks" "$OUT/nas100/ticks_m1.parquet"
fi

# 5) assemblage : série CFD en heure de New York, écart achat/vente par minute, fichier pour l'émulateur, NQ et ES
if [ ! -f "$OUT/nas100/ticks_m1.parquet" ]; then
  echo "data/nas100/ticks_m1.parquet manquant : relancer sans --sans-ticks (l'écart par minute en dépend)." >&2
  exit 1
fi
python3 -I "$ROOT/tools/nas100/build_data.py" --raw "$RAW" --out "$OUT"
echo "Terminé. Rappel : la période 2025-07 -> 2026-11 est une réserve verrouillée dans tools/nas100/nasdata.py."
