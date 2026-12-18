#!/bin/bash
# compiler.sh — compile un fichier .mq5 avec le VRAI MetaEditor (MetaTrader 5 sous Wine).
#
# Usage :
#   outils/mt5/compiler.sh <fichier.mq5> [--type experts|indicators|scripts|services|libraries]
#
# Ce que fait le script :
#   1. copie le dossier du source (le .mq5 et tous ses voisins : .mqh, ressources...)
#      dans le terminal de travail  C:\MT5\MQL5\<Type>\ScalpIA\<nom_du_dossier>\ ;
#      si le source est range dans une arborescence "MQL5/<Type>/..." , le meme chemin
#      relatif est garde et le dossier MQL5/Include voisin est copie aussi ;
#   2. lance  metaeditor64.exe /portable /compile:<chemin> /log  (sans reseau, sans ecran) ;
#   3. affiche le journal de compilation converti en UTF-8 ;
#   4. copie le .ex5 produit a cote du source ;
#   5. renvoie 0 seulement s'il y a 0 erreur ET 0 avertissement.
#
# Codes de retour : 0 = propre ; 1 = erreurs ou avertissements ; 2 = probleme d'usage
# ou d'installation (terminal absent, delai depasse, journal introuvable...).
#
# Le code de retour de MetaEditor lui-meme n'est pas fiable (il vaut 1 quand tout va
# bien) : seule la ligne "Result: N errors, M warnings" du journal fait foi.
set -u
ICI="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
. "${ICI}/commun.sh"

usage() { sed -n '2,20p' "${BASH_SOURCE[0]}" | sed 's/^# \{0,1\}//'; }

SOURCE=""; TYPE=""
while [ $# -gt 0 ]; do
    case "$1" in
        --type) TYPE="${2:-}"; shift 2 ;;
        -h|--help) usage; exit 0 ;;
        -*) erreur "option inconnue : $1"; usage; exit 2 ;;
        *) if [ -z "$SOURCE" ]; then SOURCE="$1"; shift; else erreur "un seul fichier a la fois"; exit 2; fi ;;
    esac
done
[ -n "$SOURCE" ] || { usage; exit 2; }
[ -f "$SOURCE" ] || { erreur "fichier introuvable : $SOURCE"; exit 2; }
case "$SOURCE" in *.mq5) ;; *) erreur "le fichier doit finir par .mq5 : $SOURCE"; exit 2 ;; esac

SOURCE="$(cd "$(dirname "$SOURCE")" && pwd)/$(basename "$SOURCE")"
DOSSIER_SRC="$(dirname "$SOURCE")"
NOM="$(basename "$SOURCE" .mq5)"

# MetaEditor decoupe mal sa ligne de commande quand le chemin contient un espace :
# on impose des noms simples (lettres, chiffres, point, tiret, souligne).
if ! printf '%s' "$NOM" | grep -Eq '^[A-Za-z0-9._-]+$'; then
    erreur "nom de fichier refuse : '$NOM.mq5' (lettres, chiffres, . _ - seulement, pas d'espace ni d'accent)"
    exit 2
fi

verifier_installation || exit 2

# --- ou ranger le source dans le terminal --------------------------------------
type_valide() { case "$1" in Experts|Indicators|Scripts|Services|Libraries) return 0 ;; *) return 1 ;; esac; }
normaliser_type() {
    case "$(printf '%s' "$1" | tr 'A-Z' 'a-z')" in
        experts|expert|ea) echo Experts ;; indicators|indicator|indicateur|indicateurs) echo Indicators ;;
        scripts|script) echo Scripts ;; services|service) echo Services ;;
        libraries|library|bibliotheque) echo Libraries ;; *) echo "" ;;
    esac
}

REL=""            # chemin relatif du dossier du source sous MQL5\<Type>\
DANS_ARBRE=0      # 1 si le source est deja range dans une arborescence MQL5/<Type>/...
INCLUDE_SRC=""    # dossier MQL5/Include a copier aussi (si le source est dans une arborescence MQL5)
case "$DOSSIER_SRC/" in
    */MQL5/*/*)
        apres="${DOSSIER_SRC#*/MQL5/}"            # ex. Experts/ScalpIA
        premier="${apres%%/*}"
        if type_valide "$premier"; then
            [ -z "$TYPE" ] && TYPE="$premier"
            DANS_ARBRE=1
            REL="${apres#"$premier"}"; REL="${REL#/}"
            racine_mql5="${DOSSIER_SRC%%/MQL5/*}/MQL5"
            [ -d "${racine_mql5}/Include" ] && INCLUDE_SRC="${racine_mql5}/Include"
        fi ;;
esac
if [ -n "$TYPE" ]; then
    T2="$(normaliser_type "$TYPE")"
    [ -n "$T2" ] || { erreur "type inconnu : $TYPE"; exit 2; }
    TYPE="$T2"
else
    # devine le type d'apres le contenu du source
    if grep -Eq '^[[:space:]]*#property[[:space:]]+service' "$SOURCE"; then TYPE=Services
    elif grep -Eq '^[[:space:]]*#property[[:space:]]+library' "$SOURCE"; then TYPE=Libraries
    elif grep -Eq '\bOnCalculate[[:space:]]*\(' "$SOURCE"; then TYPE=Indicators
    elif grep -Eq '\bOnTick[[:space:]]*\(|\bOnTester[[:space:]]*\(|\bOnTimer[[:space:]]*\(|\bOnTrade[[:space:]]*\(' "$SOURCE"; then TYPE=Experts
    elif grep -Eq '\bOnStart[[:space:]]*\(' "$SOURCE"; then TYPE=Scripts
    else TYPE=Experts
    fi
fi
[ "$DANS_ARBRE" = 1 ] || REL="ScalpIA/$(basename "$DOSSIER_SRC")"
if [ -n "$REL" ] && ! printf '%s' "$REL" | grep -Eq '^[A-Za-z0-9._/-]+$'; then
    erreur "chemin refuse dans le terminal : '$REL' (pas d'espace ni d'accent dans les noms de dossiers)"
    exit 2
fi

DEST="${MT5_DOSSIER}/MQL5/${TYPE}${REL:+/${REL}}"
DEST_WIN="${MT5_WIN}\\MQL5\\${TYPE}${REL:+\\$(printf '%s' "$REL" | tr '/' '\\')}"

prendre_verrou 1800 || exit 2
arreter_wine

mkdir -p "$DEST"
# on enleve les anciens produits pour ne jamais confondre un vieux .ex5 avec le nouveau
rm -f "${DEST}/${NOM}.ex5" "${DEST}/${NOM}.log"
# copie du dossier du source : seulement les fichiers utiles a la compilation
# (sources, en-tetes, ressources courantes), jamais les .ex5 ni les journaux,
# et pas les fichiers de plus de 64 Mo (donnees).
( cd "$DOSSIER_SRC" && find . -type f -size -64M \( -name '*.mq5' -o -name '*.mqh' -o -name '*.mqproj' \
        -o -name '*.onnx' -o -name '*.bmp' -o -name '*.wav' -o -name '*.png' -o -name '*.txt' \
        -o -name '*.bin' -o -name '*.dat' -o -name '*.json' -o -name '*.csv' -o -name '*.set' \) -print0 \
    | while IFS= read -r -d '' f; do
          mkdir -p "${DEST}/$(dirname "$f")" && cp -p "$f" "${DEST}/$f"
      done )
if [ -n "$INCLUDE_SRC" ]; then
    cp -a "${INCLUDE_SRC}/." "${MT5_DOSSIER}/MQL5/Include/"
    info "en-tetes copies : ${INCLUDE_SRC} -> MQL5\\Include"
fi

info "compilation de ${NOM}.mq5 (type ${TYPE}) dans ${DEST_WIN}"
debut=$(date +%s.%N)
code_wine=0
( cd "$MT5_DOSSIER" && hors_ligne "${MT5_DELAI_COMPILATION:-300}" \
    wine "${MT5_WIN}\\MetaEditor64.exe" /portable "/compile:${DEST_WIN}\\${NOM}.mq5" /log ) >/dev/null 2>&1 || code_wine=$?
duree=$(echo "$(date +%s.%N) - $debut" | bc -l | awk '{printf "%.1f", $1}')
arreter_wine

if [ "$code_wine" = 124 ] || [ "$code_wine" = 137 ]; then
    erreur "MetaEditor n'a pas fini en ${MT5_DELAI_COMPILATION:-300} s (arrete de force)"
    exit 2
fi

JOURNAL="${DEST}/${NOM}.log"
if [ ! -f "$JOURNAL" ]; then
    erreur "MetaEditor n'a pas ecrit de journal (${JOURNAL}) ; code de retour Wine = ${code_wine}"
    exit 2
fi

# journal en UTF-8, garde aussi dans /opt/mt5_scalpia/journaux
COPIE="${MT5_JOURNAUX}/compilation_${NOM}_$(date +%Y%m%d_%H%M%S).log"
journal_utf8 "$JOURNAL" > "$COPIE"
echo "----- journal MetaEditor (UTF-8) -----"
# les lignes "generating code NN%" n'apportent rien : on les masque a l'affichage
grep -v -E 'information: generating code( [0-9]+%)?$' "$COPIE" | sed '/^[[:space:]]*$/d'
echo "--------------------------------------"

resultat="$(grep -E '^Result: [0-9]+ errors?, [0-9]+ warnings?' "$COPIE" | tail -1)"
if [ -z "$resultat" ]; then
    erreur "ligne 'Result:' absente du journal : compilation non terminee"
    exit 2
fi
nb_err="$(printf '%s' "$resultat" | sed -E 's/^Result: ([0-9]+) errors?, ([0-9]+) warnings?.*/\1/')"
nb_avt="$(printf '%s' "$resultat" | sed -E 's/^Result: ([0-9]+) errors?, ([0-9]+) warnings?.*/\2/')"

EX5_SRC="${DOSSIER_SRC}/${NOM}.ex5"
if [ -f "${DEST}/${NOM}.ex5" ]; then
    cp -p "${DEST}/${NOM}.ex5" "$EX5_SRC"
    info "binaire : ${EX5_SRC} ($(stat -c %s "$EX5_SRC") octets)"
    info "dans le terminal : ${DEST_WIN}\\${NOM}.ex5"
else
    if [ -f "$EX5_SRC" ]; then
        rm -f "$EX5_SRC"
        info "aucun .ex5 produit : l'ancien ${EX5_SRC} a ete supprime (il ne correspondait plus au source)"
    else
        info "aucun .ex5 produit"
    fi
fi
info "journal complet : ${COPIE}"
info "RESULTAT : ${nb_err} erreur(s), ${nb_avt} avertissement(s), ${duree} s"

if [ "$nb_err" = 0 ] && [ "$nb_avt" = 0 ] && [ -f "$EX5_SRC" ]; then
    exit 0
fi
exit 1
