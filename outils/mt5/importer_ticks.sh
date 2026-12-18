#!/bin/bash
# importer_ticks.sh — cree un SYMBOLE PERSONNALISE dans le terminal MetaTrader 5 et y
# importe des ticks lus dans un fichier CSV. Tout se passe hors ligne, sans compte.
#
# Usage :
#   outils/mt5/importer_ticks.sh <ticks.csv> <SYMBOLE> [options]
#   outils/mt5/importer_ticks.sh --supprimer <SYMBOLE>      (efface le symbole et son historique)
#
# Format du CSV : une ligne par tick, dans l'ordre du temps :   temps_ms,bid,ask
#   temps_ms = millisecondes depuis le 01/01/1970 ; bid et ask avec un point decimal.
#   Les lignes qui ne commencent pas par un chiffre (en-tete) sont ignorees.
#
# Options :
#   --digits N        nombre de decimales des prix (defaut 2)
#   --contrat X       taille du contrat, en unites par lot (defaut 1)
#   --devise XXX      devise de base, de profit et de marge (defaut USD)
#   --volume-min X    volume minimal en lots (defaut 0.01)
#   --volume-pas X    pas de volume en lots (defaut 0.01)
#   --volume-max X    volume maximal en lots (defaut 100)
#   --decalage-s N    secondes ajoutees a tous les temps (defaut 0)
#   --garder          ne pas effacer l'historique deja present pour ce symbole
#   --binaire         ecrit aussi les ticks en binaire dans Common\Files\scalpia\<SYMBOLE>.ticks
#                     (24 octets par tick : temps_ms, bid, ask) pour le rejeu en mode
#                     "calculs mathematiques" du testeur (voir tester.sh)
#   --delai S         delai maximal en secondes (defaut 1800)
#
# Comment ca marche : le terminal est lance avec un fichier .ini dont la section
# [StartUp] execute le script MQL5 essai/ImporterTicks.mq5 puis ferme le terminal
# (ShutdownTerminal=1). Le script appelle CustomSymbolCreate puis CustomTicksReplace
# jour par jour ; le terminal construit lui-meme les barres M1 a partir des ticks.
#
# Codes de retour : 0 = import reussi ; 1 = import refuse ou incomplet ; 2 = usage/installation.
set -u
ICI="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
. "${ICI}/commun.sh"

usage() { sed -n '2,31p' "${BASH_SOURCE[0]}" | sed 's/^# \{0,1\}//'; }

CSV=""; SYM=""; DIGITS=2; CONTRAT=1; DEVISE=USD; VMIN=0.01; VPAS=0.01; VMAX=100
DECALAGE=0; PURGER=true; BINAIRE=0; DELAI=1800; SUPPRIMER=false
while [ $# -gt 0 ]; do
    case "$1" in
        --digits)     DIGITS="${2:-}"; shift 2 ;;
        --contrat)    CONTRAT="${2:-}"; shift 2 ;;
        --devise)     DEVISE="${2:-}"; shift 2 ;;
        --volume-min) VMIN="${2:-}"; shift 2 ;;
        --volume-pas) VPAS="${2:-}"; shift 2 ;;
        --volume-max) VMAX="${2:-}"; shift 2 ;;
        --decalage-s) DECALAGE="${2:-}"; shift 2 ;;
        --garder)     PURGER=false; shift ;;
        --binaire)    BINAIRE=1; shift ;;
        --supprimer)  SUPPRIMER=true; SYM="${2:-}"; shift 2 ;;
        --delai)      DELAI="${2:-}"; shift 2 ;;
        -h|--help)    usage; exit 0 ;;
        -*)           erreur "option inconnue : $1"; usage; exit 2 ;;
        *)  if [ -z "$CSV" ]; then CSV="$1"; elif [ -z "$SYM" ]; then SYM="$1"
            else erreur "argument en trop : $1"; exit 2; fi; shift ;;
    esac
done
if [ "$SUPPRIMER" = true ]; then
    [ -n "$SYM" ] && [ -z "$CSV" ] || { usage; exit 2; }
else
    [ -n "$CSV" ] && [ -n "$SYM" ] || { usage; exit 2; }
    [ -f "$CSV" ] || { erreur "fichier introuvable : $CSV"; exit 2; }
fi
if ! printf '%s' "$SYM" | grep -Eq '^[A-Za-z0-9._-]{1,31}$'; then
    erreur "nom de symbole refuse : '$SYM' (1 a 31 caracteres parmi lettres, chiffres, . _ -)"
    exit 2
fi
for v in "$DIGITS" "$DECALAGE" "$DELAI"; do
    printf '%s' "$v" | grep -Eq '^-?[0-9]+$' || { erreur "nombre entier attendu : '$v'"; exit 2; }
done
for v in "$CONTRAT" "$VMIN" "$VPAS" "$VMAX"; do
    printf '%s' "$v" | grep -Eq '^[0-9]+(\.[0-9]+)?$' || { erreur "nombre attendu : '$v'"; exit 2; }
done
[ "$SUPPRIMER" = true ] || CSV="$(cd "$(dirname "$CSV")" && pwd)/$(basename "$CSV")"

verifier_installation || exit 2
prendre_verrou 1800 || exit 2

# --- le script d'import doit etre compile dans le terminal ---------------------
SRC_SCRIPT="${ICI}/essai/ImporterTicks.mq5"
EX5_SCRIPT="${MT5_DOSSIER}/MQL5/Scripts/ScalpIA/essai/ImporterTicks.ex5"
if [ ! -f "$EX5_SCRIPT" ] || [ "$SRC_SCRIPT" -nt "$EX5_SCRIPT" ]; then
    info "compilation du script d'import (une seule fois)"
    "${ICI}/compiler.sh" "$SRC_SCRIPT" > "${MT5_JOURNAUX}/import_compilation.log" 2>&1
    if [ ! -f "$EX5_SCRIPT" ]; then
        erreur "le script d'import ne compile pas : voir ${MT5_JOURNAUX}/import_compilation.log"
        exit 2
    fi
fi
arreter_wine

# --- fichiers lus par le terminal ----------------------------------------------
mkdir -p "${MT5_DOSSIER}/MQL5/Files/scalpia" "${MT5_DOSSIER}/MQL5/Presets" \
         "${MT5_DOSSIER}/scalpia" "${MT5_COMMUN}/scalpia"
CSV_TERM="${MT5_DOSSIER}/MQL5/Files/scalpia/${SYM}.csv"
RESULTAT="${MT5_DOSSIER}/MQL5/Files/scalpia/${SYM}_import.txt"
rm -f "$CSV_TERM" "$RESULTAT"
if [ "$SUPPRIMER" = true ]; then
    rm -f "${MT5_COMMUN}/scalpia/${SYM}.ticks"
else
    # lien materiel si possible (pas de copie de plusieurs Go), sinon copie
    ln "$CSV" "$CSV_TERM" 2>/dev/null || cp "$CSV" "$CSV_TERM"
fi

FICHIER_BIN=""
if [ "$BINAIRE" = 1 ]; then
    FICHIER_BIN="scalpia\\${SYM}.ticks"
    rm -f "${MT5_COMMUN}/scalpia/${SYM}.ticks"
fi

# parametres du script (fichier .set dans MQL5\Presets, une ligne Nom=Valeur)
ecrire_dos "${MT5_DOSSIER}/MQL5/Presets/scalpia_import_${SYM}.set" <<FIN
InpFichier=scalpia\\${SYM}.csv
InpSymbole=${SYM}
InpGroupe=ScalpIA
InpDigits=${DIGITS}
InpTailleContrat=${CONTRAT}
InpDevise=${DEVISE}
InpVolumeMin=${VMIN}
InpVolumePas=${VPAS}
InpVolumeMax=${VMAX}
InpModeCalcul=4
InpDecalageSec=${DECALAGE}
InpPurger=${PURGER}
InpFichierResultat=scalpia\\${SYM}_import.txt
InpFichierBinaire=${FICHIER_BIN}
InpSupprimer=${SUPPRIMER}
FIN

# configuration de demarrage : lancer le script puis fermer le terminal
ecrire_dos "${MT5_DOSSIER}/scalpia/import_${SYM}.ini" <<FIN
[StartUp]
Script=ScalpIA\\essai\\ImporterTicks
ScriptParameters=scalpia_import_${SYM}.set
Symbol=EURUSD
Period=M1
ShutdownTerminal=1
FIN

ETAT="$(mktemp)"
marquer_journaux "$ETAT" "${MT5_DOSSIER}/logs" "${MT5_DOSSIER}/MQL5/logs"

if [ "$SUPPRIMER" = true ]; then
    info "suppression du symbole personnalise ${SYM}"
else
    info "import de $(basename "$CSV") ($(stat -c %s "$CSV") octets) vers le symbole ${SYM}"
fi
debut=$(date +%s.%N)
code=0
lancer_terminal "$DELAI" "${MT5_WIN}\\scalpia\\import_${SYM}.ini" || code=$?
duree=$(echo "$(date +%s.%N) - $debut" | bc -l | awk '{printf "%.1f", $1}')
arreter_wine
rm -f "$CSV_TERM"     # le CSV n'est plus utile dans le terminal (les ticks sont dans Bases\Custom)

COPIE="${MT5_JOURNAUX}/import_${SYM}_$(date +%Y%m%d_%H%M%S).log"
{
    echo "=== journal du terminal (logs) ==="
    nouveautes_journal "$ETAT" "${MT5_DOSSIER}/logs"
    echo "=== journal des programmes MQL5 (MQL5/logs) ==="
    nouveautes_journal "$ETAT" "${MT5_DOSSIER}/MQL5/logs"
} > "$COPIE" 2>&1
rm -f "$ETAT"

echo "----- journal du script d'import -----"
grep -E 'ImporterTicks|Propriete refusee|Purge|Symbole (personnalise|deja)|Attention' "$COPIE" | cut -f3- | sed 's/^/  /'
echo "--------------------------------------"

if [ "$code" = 124 ] || [ "$code" = 137 ]; then
    erreur "le terminal n'a pas fini en ${DELAI} s (arrete de force) ; journal : ${COPIE}"
    exit 1
fi
if [ ! -f "$RESULTAT" ]; then
    erreur "le script n'a pas ecrit son compte rendu (code terminal ${code}) ; journal : ${COPIE}"
    exit 1
fi
echo "----- compte rendu -----"
tr -d '\r' < "$RESULTAT" | sed 's/^/  /'
echo "------------------------"
cp "$RESULTAT" "${MT5_JOURNAUX}/import_${SYM}_dernier.txt"
info "journal complet : ${COPIE}"
info "duree totale (demarrage du terminal compris) : ${duree} s"
if [ "$BINAIRE" = 1 ] && [ -f "${MT5_COMMUN}/scalpia/${SYM}.ticks" ]; then
    info "ticks binaires : ${MT5_COMMUN}/scalpia/${SYM}.ticks ($(stat -c %s "${MT5_COMMUN}/scalpia/${SYM}.ticks") octets)"
fi
if tr -d '\r' < "$RESULTAT" | grep -q '^statut=OK$'; then
    if [ "$SUPPRIMER" = true ]; then
        # le terminal laisse des dossiers vides : on les enleve (rmdir ne supprime que du vide)
        rmdir "${MT5_DOSSIER}/Bases/Custom/ticks/${SYM}" "${MT5_DOSSIER}/Bases/Custom/history/${SYM}/cache" \
              "${MT5_DOSSIER}/Bases/Custom/history/${SYM}" 2>/dev/null
        info "RESULTAT : symbole ${SYM} supprime"
    else info "RESULTAT : import reussi dans le symbole ${SYM}"; fi
    exit 0
fi
erreur "operation refusee : $(tr -d '\r' < "$RESULTAT" | grep '^erreur=' | cut -d= -f2-)"
exit 1
