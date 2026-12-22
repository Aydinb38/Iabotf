#!/bin/bash
# compiler_options.sh — compile un essai avec des options de MetaEditor (/avx, /avx2, /avx512, /fast).
# Meme modele que outils/mt5/compiler.sh (meme prefixe Wine, meme verrou, sans reseau) ; ce dernier ne passe pas d'option.
# Usage : compiler_options.sh <export_xxx/export_xxx.mq5> [/avx2 ...]
# Affiche la ligne « Result: ... cpu='...' » du journal ; code 0 si le .ex5 est produit.
set -u
ICI="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
. "${ICI}/../../../outils/mt5/commun.sh"
SOURCE="$1"; shift
NOM="$(basename "$SOURCE" .mq5)"
case "$NOM" in export_*) ;; *) erreur "nom refuse : $NOM"; exit 2 ;; esac
verifier_installation || exit 2
prendre_verrou 1800 || exit 2
arreter_wine
DEST="${MT5_DOSSIER}/MQL5/Experts/ScalpIA/${NOM}"
mkdir -p "$DEST"
rm -f "${DEST}/${NOM}.ex5" "${DEST}/${NOM}.log"
cp "$SOURCE" "${DEST}/${NOM}.mq5"
( cd "$MT5_DOSSIER" && hors_ligne "${MT5_DELAI_COMPILATION:-280}" wine "${MT5_WIN}\\MetaEditor64.exe" /portable \
    "/compile:${MT5_WIN}\\MQL5\\Experts\\ScalpIA\\${NOM}\\${NOM}.mq5" "$@" /log ) >/dev/null 2>&1
arreter_wine
journal_utf8 "${DEST}/${NOM}.log" | grep -E '^Result:| error | warning '
[ -f "${DEST}/${NOM}.ex5" ]
