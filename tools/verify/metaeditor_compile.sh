#!/usr/bin/env bash
# Compile un fichier .mq5 avec le VRAI MetaEditor (celui de MetaTrader 5), sous Wine et sans écran, puis affiche le
# journal de compilation. Réussit seulement si MetaEditor annonce « 0 errors, 0 warnings » et produit le .ex5.
#   usage : tools/verify/metaeditor_compile.sh [fichier.mq5] [rapport.txt]      (défaut : IABot_OPR.mq5)
#
# À préparer une fois (Linux) :
#   - Wine 10 ou plus récent (dépôt WineHQ) et xvfb. Avec Wine 9, MetaEditor refuse de démarrer
#     (« A debugger has been found running in your system »).
#   - MetaTrader 5 dans un préfixe Wine :
#       export WINEPREFIX=$HOME/.mt5 WINEDLLOVERRIDES="mscoree=;mshtml="
#       curl -LO https://download.mql5.com/cdn/web/metaquotes.software.corp/mt5/mt5setup.exe
#       xvfb-run -a wine mt5setup.exe /auto ; wineserver -k
#   Variables : WINEPREFIX (défaut $HOME/.mt5), MT5_DIR (dossier de MetaTrader 5 dans le préfixe).
set -euo pipefail
[ -x /opt/wine-stable/bin/wine ] && PATH="/opt/wine-stable/bin:$PATH"      # Wine de WineHQ, s'il est installé
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
SRC="${1:-$ROOT/MQL5/Experts/IABot/IABot_OPR.mq5}"
REPORT="${2:-}"
export WINEPREFIX="${WINEPREFIX:-$HOME/.mt5}" WINEDEBUG=-all WINEDLLOVERRIDES="mscoree=;mshtml="
MT="${MT5_DIR:-$WINEPREFIX/drive_c/Program Files/MetaTrader 5}"
[ -f "$MT/MetaEditor64.exe" ] || { echo "MetaEditor introuvable dans « $MT » (voir l'en-tête de ce script)" >&2; exit 2; }
NAME="$(basename "$SRC" .mq5)"
WORK="$MT/MQL5/Experts/_verif"
mkdir -p "$WORK"
rm -f "$WORK/$NAME.ex5" "$WORK/$NAME.log"
cp "$SRC" "$WORK/$NAME.mq5"
# Le chemin donné à /compile ne doit contenir ni espace ni guillemet (sinon MetaEditor se ferme sans rien faire) :
# chemin relatif au dossier de MetaTrader, lancé en mode portable. Son code de sortie n'est pas fiable.
(cd "$MT" && timeout 300 xvfb-run -a wine MetaEditor64.exe /portable "/compile:MQL5\\Experts\\_verif\\$NAME.mq5" /log >/dev/null 2>&1) || true
for _ in $(seq 1 30); do [ -f "$WORK/$NAME.log" ] && break; sleep 1; done
[ -f "$WORK/$NAME.log" ] || { echo "MetaEditor n'a produit aucun journal de compilation" >&2; exit 2; }
BUILD="$(python3 - "$MT/MetaEditor64.exe" <<'PYEOF'
import sys
b = open(sys.argv[1], "rb").read()
k = "FileVersion".encode("utf-16le")
i = b.find(k)
print(b[i + len(k): i + len(k) + 80].decode("utf-16le", "ignore").lstrip("\x00").split("\x00")[0] if i >= 0 else "?")
PYEOF
)"
OUT="$(
  echo "MetaEditor $BUILD (MetaTrader 5), $(wine --version 2>/dev/null || echo wine)"
  echo "fichier : $(basename "$SRC")  sha256 $(sha256sum "$SRC" | cut -d' ' -f1)"
  iconv -f UTF-16LE -t UTF-8 "$WORK/$NAME.log" | tr -d '\r' | sed 's/^\xef\xbb\xbf//' | grep -v "generating code [0-9]" | grep -v '^[[:space:]]*$' | sed 's/, [0-9]* ms elapsed//'
  [ -f "$WORK/$NAME.ex5" ] && echo "$NAME.ex5 produit" || echo "AUCUN .ex5 produit"
)"
echo "$OUT"
[ -n "$REPORT" ] && echo "$OUT" > "$REPORT"
echo "$OUT" | grep -q "Result: 0 errors, 0 warnings" && [ -f "$WORK/$NAME.ex5" ]
