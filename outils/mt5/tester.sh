#!/bin/bash
# tester.sh — lance le testeur de strategie de MetaTrader 5 HORS LIGNE et sans ecran,
# puis range le rapport et les journaux dans un dossier.
#
# Usage :
#   outils/mt5/tester.sh --expert <fichier.mq5 | Nom\Dans\MQL5\Experts> [options]
#
# Options :
#   --modele N         0 chaque tick ; 1 OHLC 1 minute ; 2 prix d'ouverture ;
#                      3 calculs mathematiques ; 4 chaque tick sur ticks reels (defaut 4)
#   --symbole NOM      symbole a tester (obligatoire sauf en modele 3)
#   --periode P        unite de temps du graphique (defaut M1)
#   --du AAAA.MM.JJ    debut de la periode testee (obligatoire sauf en modele 3)
#   --au AAAA.MM.JJ    fin de la periode testee   (obligatoire sauf en modele 3)
#   --depot N          capital de depart (defaut 2000)
#   --devise XXX       devise du compte simule (defaut USD)
#   --levier N         levier, pour 1:N (defaut 100)
#   --param Nom=Val    regle un parametre "input" de l'EA (option repetable). Pour une
#                      optimisation : Nom=valeur||debut||pas||fin||Y
#   --parametres F     fichier .set complet (remplace les --param)
#   --optimisation N   0 non (defaut) ; 1 complete ; 2 genetique
#   --critere N        critere d'optimisation (defaut 6 = valeur rendue par OnTester)
#   --nom NOM          nom du test, sert a nommer le dossier de resultats (defaut : nom de l'EA)
#   --sortie DOSSIER   dossier de resultats (defaut /opt/mt5_scalpia/rapports/<nom>_<date>)
#   --delai S          delai maximal en secondes (defaut 3600)
#
# Ce que fait le script :
#   1. si --expert est un fichier .mq5, il le compile avec compiler.sh ;
#   2. il ecrit le fichier de parametres (.set) et le fichier de configuration (.ini,
#      section [Tester]) puis lance  terminal64.exe /portable /config:...  sans reseau ;
#   3. il copie dans le dossier de resultats : la configuration, les lignes de journal
#      ecrites pendant le test (terminal, testeur, agents), le rapport d'origine, le
#      rapport converti (resume.txt, ordres.csv, transactions.csv ou optimisation.csv)
#      et les fichiers que l'EA a ecrits dans Common\Files\scalpia.
#
# Codes de retour :
#   0 = test termine et rapport obtenu ;
#   1 = echec (compilation, delai depasse, rapport absent...) ;
#   2 = probleme d'usage ou d'installation ;
#   3 = le testeur a REFUSE de demarrer parce qu'aucun compte n'est connu du terminal
#       (message "tester not started because the account is not specified"). C'est ce
#       qui arrive pour les modeles 0, 1, 2 et 4 tant qu'aucun compte n'existe : seul
#       le modele 3 (calculs mathematiques) fonctionne sans compte.
set -u
ICI="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
. "${ICI}/commun.sh"

# Les donnees scellees (labo/config/decoupage.json) ne servent qu'une fois : aucune date de cette zone n'est testee tant que
# l'ouverture n'est pas inscrite au registre et enregistree dans git. Le gardien decide (outils/scelle.py) ; s'il ne repond
# pas, le test est refuse. Seul le symbole artificiel ESSAI_SC (ticks inventes par EssaiMinimal.mq5) en est dispense.
refuser_le_scelle() {
    [ "$SYMBOLE" = "ESSAI_SC" ] && return 0
    local reponse
    # datetime.strptime refuse une date qui n'existe pas (2026.05.99) et tout ce qui suit une date (deuxieme ligne)
    reponse="$(cd "${ICI}/../.." && python3 -c 'import datetime, sys
from outils import scelle
du, au = (datetime.datetime.strptime(x, "%Y.%m.%d").date() for x in sys.argv[1:])
debut = scelle.date_debut("scelle")
if du > au:
    print("la fin est avant le debut")
else:
    print("permis" if au < debut or scelle.scelle_lisible() else f"scelle depuis le {debut}")' "$DU" "$AU" 2>&1 | tail -1)"
    [ "$reponse" = "permis" ] || { erreur "periode ${DU} -> ${AU} refusee : ${reponse}"; exit 2; }
}

usage() { sed -n '2,43p' "${BASH_SOURCE[0]}" | sed 's/^# \{0,1\}//'; }

EXPERT=""; MODELE=4; SYMBOLE=""; PERIODE=M1; DU=""; AU=""; DEPOT=2000; DEVISE=USD; LEVIER=100
FICHIER_SET=""; OPTIM=0; CRITERE=6; NOM=""; SORTIE=""; DELAI=3600
PARAMS=()
# Une valeur sur deux lignes ajouterait sa propre ligne au fichier de configuration du testeur (une autre date, par exemple).
for v in "$@"; do
    case "$v" in *$'\n'*|*$'\r'*) erreur "une option ne tient que sur une ligne"; exit 2 ;; esac
done
while [ $# -gt 0 ]; do
    case "$1" in
        --expert)       EXPERT="${2:-}"; shift 2 ;;
        --modele)       MODELE="${2:-}"; shift 2 ;;
        --symbole)      SYMBOLE="${2:-}"; shift 2 ;;
        --periode)      PERIODE="${2:-}"; shift 2 ;;
        --du)           DU="${2:-}"; shift 2 ;;
        --au)           AU="${2:-}"; shift 2 ;;
        --depot)        DEPOT="${2:-}"; shift 2 ;;
        --devise)       DEVISE="${2:-}"; shift 2 ;;
        --levier)       LEVIER="${2:-}"; shift 2 ;;
        --param)        PARAMS+=("${2:-}"); shift 2 ;;
        --parametres)   FICHIER_SET="${2:-}"; shift 2 ;;
        --optimisation) OPTIM="${2:-}"; shift 2 ;;
        --critere)      CRITERE="${2:-}"; shift 2 ;;
        --nom)          NOM="${2:-}"; shift 2 ;;
        --sortie)       SORTIE="${2:-}"; shift 2 ;;
        --delai)        DELAI="${2:-}"; shift 2 ;;
        -h|--help)      usage; exit 0 ;;
        *)              erreur "argument inconnu : $1"; usage; exit 2 ;;
    esac
done
[ -n "$EXPERT" ] || { usage; exit 2; }
case "$MODELE" in 0|1|2|3|4) ;; *) erreur "--modele doit valoir 0, 1, 2, 3 ou 4"; exit 2 ;; esac
case "$OPTIM" in 0|1|2) ;; *) erreur "--optimisation doit valoir 0, 1 ou 2"; exit 2 ;; esac
for v in "$DEPOT" "$LEVIER" "$CRITERE" "$DELAI"; do
    printf '%s' "$v" | grep -Eq '^[0-9]+$' || { erreur "nombre entier attendu : '$v'"; exit 2; }
done
if [ "$MODELE" != 3 ]; then
    [ -n "$SYMBOLE" ] || { erreur "--symbole est obligatoire (sauf en modele 3)"; exit 2; }
    for v in "$DU" "$AU"; do
        printf '%s' "$v" | grep -Eq '^[0-9]{4}\.[0-9]{2}\.[0-9]{2}$' || { erreur "--du et --au au format AAAA.MM.JJ"; exit 2; }
    done
    refuser_le_scelle
fi
[ -z "$FICHIER_SET" ] || [ -f "$FICHIER_SET" ] || { erreur "fichier introuvable : $FICHIER_SET"; exit 2; }

verifier_installation || exit 2
prendre_verrou 1800 || exit 2

# --- 1) l'EA : compilation si on a recu un source ------------------------------
if [ -f "$EXPERT" ] && [ "${EXPERT##*.}" = "mq5" ]; then
    info "compilation de $(basename "$EXPERT")"
    JC="$(mktemp)"
    "${ICI}/compiler.sh" "$EXPERT" > "$JC" 2>&1; code_c=$?
    grep -E '^Result:|RESULTAT|ERREUR' "$JC" | sed 's/^/  /'
    dans_terminal="$(grep -E 'dans le terminal : ' "$JC" | tail -1 | sed -E 's/.*dans le terminal : //')"
    if [ -z "$dans_terminal" ]; then
        erreur "pas de .ex5 : la compilation a echoue (code ${code_c})"
        sed 's/^/  /' "$JC" | tail -20; rm -f "$JC"
        exit 1
    fi
    rm -f "$JC"
    # C:\MT5\MQL5\Experts\ScalpIA\essai\X.ex5  ->  ScalpIA\essai\X
    EXPERT_MT5="${dans_terminal#"${MT5_WIN}"\\MQL5\\Experts\\}"
    EXPERT_MT5="${EXPERT_MT5%.ex5}"
    case "$dans_terminal" in
        "${MT5_WIN}"\\MQL5\\Experts\\*) ;;
        *) erreur "ce programme n'est pas un Expert Advisor (${dans_terminal})"; exit 2 ;;
    esac
else
    EXPERT_MT5="$(printf '%s' "$EXPERT" | tr '/' '\\')"
    EXPERT_MT5="${EXPERT_MT5%.ex5}"
    if [ ! -f "${MT5_DOSSIER}/MQL5/Experts/$(printf '%s' "$EXPERT_MT5" | tr '\\' '/').ex5" ]; then
        erreur "EA introuvable dans le terminal : MQL5\\Experts\\${EXPERT_MT5}.ex5 (donnez le fichier .mq5 pour le compiler)"
        exit 2
    fi
fi
NOM_EA="${EXPERT_MT5##*\\}"
[ -n "$NOM" ] || NOM="$NOM_EA"
printf '%s' "$NOM" | grep -Eq '^[A-Za-z0-9._-]+$' || { erreur "--nom : lettres, chiffres, . _ - seulement"; exit 2; }
arreter_wine

# --- 2) fichiers lus par le terminal -------------------------------------------
HORODATE="$(date +%Y%m%d_%H%M%S)"
[ -n "$SORTIE" ] || SORTIE="${MT5_RAPPORTS}/${NOM}_${HORODATE}"
mkdir -p "$SORTIE" "${MT5_DOSSIER}/scalpia/rapports" "${MT5_DOSSIER}/MQL5/Profiles/Tester" "${MT5_COMMUN}/scalpia"
SORTIE="$(cd "$SORTIE" && pwd)"

# parametres de l'EA : toujours un fichier .set a nous, pour ne jamais reprendre par
# accident les parametres du test precedent (MT5 les memorise dans <NomEA>.set)
SET_TERM="${MT5_DOSSIER}/MQL5/Profiles/Tester/scalpia_${NOM}.set"
rm -f "${MT5_DOSSIER}/MQL5/Profiles/Tester/${NOM_EA}.set"
if [ -n "$FICHIER_SET" ]; then
    ecrire_dos "$SET_TERM" < "$FICHIER_SET"
else
    { echo "; parametres ecrits par tester.sh (les autres gardent la valeur par defaut de l'EA)"
      for p in ${PARAMS[@]+"${PARAMS[@]}"}; do echo "$p"; done; } | ecrire_dos "$SET_TERM"
fi
cp "$SET_TERM" "${SORTIE}/parametres.set"

RAPPORT_REL="scalpia\\rapports\\${NOM}"
rm -f "${MT5_DOSSIER}/scalpia/rapports/${NOM}".htm "${MT5_DOSSIER}/scalpia/rapports/${NOM}".xml \
      "${MT5_DOSSIER}/scalpia/rapports/${NOM}"*.png "${MT5_DOSSIER}/scalpia/rapports/${NOM}".forward.xml

INI="${MT5_DOSSIER}/scalpia/test_${NOM}.ini"
{
    echo "[Tester]"
    echo "Expert=${EXPERT_MT5}"
    echo "ExpertParameters=scalpia_${NOM}.set"
    [ -n "$SYMBOLE" ] && echo "Symbol=${SYMBOLE}"
    echo "Period=${PERIODE}"
    echo "Model=${MODELE}"
    echo "ExecutionMode=0"
    echo "Optimization=${OPTIM}"
    echo "OptimizationCriterion=${CRITERE}"
    [ -n "$DU" ] && echo "FromDate=${DU}"
    [ -n "$AU" ] && echo "ToDate=${AU}"
    echo "ForwardMode=0"
    echo "Deposit=${DEPOT}"
    echo "Currency=${DEVISE}"
    echo "Leverage=1:${LEVIER}"
    echo "Report=${RAPPORT_REL}"
    echo "ReplaceReport=1"
    echo "ShutdownTerminal=1"
    echo "UseLocal=1"
    echo "UseRemote=0"
    echo "UseCloud=0"
    echo "Visual=0"
} | ecrire_dos "$INI"
cp "$INI" "${SORTIE}/config.ini"

ETAT="$(mktemp)"; MARQUE="$(mktemp)"
marquer_journaux "$ETAT" "${MT5_DOSSIER}/logs" "${MT5_DOSSIER}/MQL5/logs" "${MT5_DOSSIER}/Tester/logs" \
                 "${MT5_DOSSIER}"/Tester/Agent-*/logs

# --- 3) lancement ----------------------------------------------------------------
info "test de ${EXPERT_MT5} : modele ${MODELE}, symbole ${SYMBOLE:-(aucun)}, periode ${DU:-?} -> ${AU:-?}, optimisation ${OPTIM}"
debut=$(date +%s.%N)
code=0
lancer_terminal "$DELAI" "${MT5_WIN}\\scalpia\\test_${NOM}.ini" || code=$?
duree=$(echo "$(date +%s.%N) - $debut" | bc -l | awk '{printf "%.1f", $1}')
arreter_wine

# --- 4) journaux -----------------------------------------------------------------
JOURNAL="${SORTIE}/journal.txt"
{
    echo "=== terminal (logs) ==="
    nouveautes_journal "$ETAT" "${MT5_DOSSIER}/logs"
    echo "=== testeur (Tester/logs) ==="
    nouveautes_journal "$ETAT" "${MT5_DOSSIER}/Tester/logs"
    for d in "${MT5_DOSSIER}"/Tester/Agent-*/logs; do
        [ -d "$d" ] || continue
        lignes="$(nouveautes_journal "$ETAT" "$d")"
        [ -n "$lignes" ] || continue          # agent qui n'a rien ecrit pendant ce test
        echo "=== agent $(basename "$(dirname "$d")") ==="
        printf '%s\n' "$lignes"
    done
} > "$JOURNAL" 2>&1
info "code de retour du terminal : ${code} ; duree : ${duree} s"
echo "----- journal (lignes utiles) -----"
grep -E 'Tester|Terminal[[:space:]]+(exit|shutdown)|testing|optimization|REJEU|OnTester|OnInit|error|failed' "$JOURNAL" \
    | grep -v -E 'MQL5.community|Network' | cut -f3- | cut -c1-260 | tail -40 | sed 's/^/  /'
echo "-----------------------------------"

# fichiers ecrits par l'EA dans Common\Files\scalpia pendant le test
mkdir -p "${SORTIE}/fichiers_ea"
find "${MT5_COMMUN}/scalpia" -maxdepth 1 -type f -newer "$MARQUE" ! -name '*.ticks' \
     -exec cp -p {} "${SORTIE}/fichiers_ea/" \; 2>/dev/null
rmdir "${SORTIE}/fichiers_ea" 2>/dev/null || true
rm -f "$ETAT" "$MARQUE"

if grep -q 'tester not started because the account is not specified' "$JOURNAL"; then
    erreur "le testeur a refuse de demarrer : \"tester not started because the account is not specified\""
    erreur "sans compte connu du terminal, seul le modele 3 (calculs mathematiques) fonctionne"
    info "journal : ${JOURNAL}"
    exit 3
fi
if [ "$code" = 124 ] || [ "$code" = 137 ]; then
    erreur "le test n'a pas fini en ${DELAI} s (terminal arrete de force) ; journal : ${JOURNAL}"
    exit 1
fi

# --- 5) rapport ------------------------------------------------------------------
RAPPORT=""
for ext in htm xml; do
    if [ -f "${MT5_DOSSIER}/scalpia/rapports/${NOM}.${ext}" ]; then
        RAPPORT="${SORTIE}/rapport.${ext}"
        cp -p "${MT5_DOSSIER}/scalpia/rapports/${NOM}.${ext}" "$RAPPORT"
    fi
done
for img in "${MT5_DOSSIER}/scalpia/rapports/${NOM}"*.png; do
    [ -f "$img" ] && cp -p "$img" "${SORTIE}/rapport${img##*/"${NOM}"}"
done
if [ -z "$RAPPORT" ]; then
    erreur "aucun rapport ecrit par le testeur (code terminal ${code}) ; journal : ${JOURNAL}"
    exit 1
fi
python3 -I "${ICI}/rapport_vers_csv.py" "$RAPPORT" "$SORTIE" | sed 's/^/  /'
# valeur rendue par OnTester, lue dans le journal de l'agent de test
ONTESTER="$(grep -E 'OnTester result' "$JOURNAL" | tail -1 | sed -E 's/.*OnTester result[[:space:]]*//')"
{
    echo "expert=${EXPERT_MT5}"
    echo "modele=${MODELE}"
    echo "optimisation=${OPTIM}"
    echo "code_terminal=${code}"
    echo "duree_s=${duree}"
    echo "ontester=${ONTESTER}"
    echo "rapport=${RAPPORT}"
} > "${SORTIE}/resultat.txt"
if [ "$MODELE" = 3 ] && [ "$OPTIM" = 0 ]; then
    info "valeur rendue par OnTester (lue dans le journal) : ${ONTESTER:-absente}"
    info "note : en modele 3 le rapport HTML de MT5 reste vide (ni ordres ni transactions) ;"
    info "       les vrais resultats sont dans journal.txt et dans les fichiers ecrits par l'EA"
fi
[ -d "${SORTIE}/fichiers_ea" ] && info "fichiers ecrits par l'EA : $(ls "${SORTIE}/fichiers_ea" | tr '\n' ' ')"
info "resultats : ${SORTIE}"
info "RESULTAT : test termine en ${duree} s, rapport ${RAPPORT}"
exit 0
