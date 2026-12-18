#!/bin/bash
# exemple_complet.sh — fait tourner toute la chaine MetaTrader 5 sur des donnees d'essai,
# hors ligne et sans compte (environ 2 minutes). A lancer apres installer_mt5.sh.
#
# Usage :
#   outils/mt5/essai/exemple_complet.sh
#
# Etapes :
#   1. fabrique un fichier de ticks ARTIFICIELS (5 jours, ~495 000 ticks) ;
#   2. compile l'EA d'essai EssaiMinimal.mq5 avec le vrai MetaEditor ;
#   3. importe les ticks dans le symbole personnalise ESSAI_SC (+ copie binaire) ;
#   4. lance le testeur en mode "calculs mathematiques" (modele 3) avec l'EA
#      EssaiRejeuMath.mq5 : c'est le seul mode qui demarre sans compte. L'EA relit
#      les ticks et simule lui-meme les ordres ; il ecrit la liste des trades ;
#   5. lance le meme genre de test en mode "ticks reels" (modele 4) avec EssaiMinimal :
#      SANS compte, le testeur refuse (code de retour 3). Cette etape montre la limite.
#
# Code de retour : 0 si les etapes 1 a 4 reussissent ET si l'etape 5 donne bien le
# refus attendu (3) ou un succes (0, le jour ou un compte existera dans le terminal).
set -u
ICI="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
MT5="$(dirname "$ICI")"
TRAVAIL="$(mktemp -d)"
trap 'rm -rf "$TRAVAIL"' EXIT
echec() { echo "[exemple] ECHEC : $*" >&2; exit 1; }

echo "[exemple] 1/5 fabrication des ticks d'essai"
python3 -I "${ICI}/generer_ticks_essai.py" --sortie "${TRAVAIL}/ticks_essai.csv" --debut 2026-11-02 --jours 5 \
    || echec "generation des ticks"

echo "[exemple] 2/5 compilation de EssaiMinimal.mq5"
"${MT5}/compiler.sh" "${ICI}/EssaiMinimal.mq5" | tail -4 || echec "compilation"
[ -f "${ICI}/EssaiMinimal.ex5" ] || echec "EssaiMinimal.ex5 absent"

echo "[exemple] 3/5 import des ticks dans le symbole personnalise ESSAI_SC"
"${MT5}/importer_ticks.sh" "${TRAVAIL}/ticks_essai.csv" ESSAI_SC --digits 2 --contrat 1 --binaire | tail -8
[ "${PIPESTATUS[0]}" = 0 ] || echec "import des ticks"

echo "[exemple] 4/5 testeur en mode calculs mathematiques (modele 3), sans compte"
SORTIE3="${TRAVAIL}/resultats_modele3"
"${MT5}/tester.sh" --expert "${ICI}/EssaiRejeuMath.mq5" --modele 3 --nom exemple_rejeu --sortie "$SORTIE3" \
    --param 'InpFichierTicks=scalpia\ESSAI_SC.ticks' --param 'InpFichierTrades=scalpia\exemple_rejeu_trades.csv' \
    | grep -E 'REJEU|RESULTAT|ERREUR' | cut -c1-240
[ "${PIPESTATUS[0]}" = 0 ] || echec "test en modele 3"
TRADES="${SORTIE3}/fichiers_ea/exemple_rejeu_trades.csv"
[ -s "$TRADES" ] || echec "liste des trades absente"
echo "[exemple]     liste des trades : $(( $(wc -l < "$TRADES") - 1 )) lignes ; les 3 premieres :"
head -4 "$TRADES" | sed 's/^/      /'
# on garde une copie des resultats dans le dossier des rapports
GARDE="${MT5_RACINE:-/opt/mt5_scalpia}/rapports/exemple_complet"
rm -rf "$GARDE"; mkdir -p "$GARDE"; cp -a "$SORTIE3/." "$GARDE/"

echo "[exemple] 5/5 testeur en mode ticks reels (modele 4) : refus attendu sans compte"
"${MT5}/tester.sh" --expert "${ICI}/EssaiMinimal.mq5" --modele 4 --symbole ESSAI_SC --du 2026.11.02 --au 2026.11.07 \
    --nom exemple_ticks_reels --sortie "${GARDE}/modele4" | grep -E 'RESULTAT : test|ERREUR' | cut -c1-200
code5="${PIPESTATUS[0]}"
case "$code5" in
    3) echo "[exemple]     refus confirme (code 3) : le testeur exige un compte pour les modeles 0, 1, 2 et 4" ;;
    0) echo "[exemple]     le test en ticks reels a fonctionne : un compte existe donc dans le terminal" ;;
    *) echec "etape 5 : code inattendu ${code5}" ;;
esac
echo "[exemple] TERMINE : resultats dans ${GARDE}"
exit 0
