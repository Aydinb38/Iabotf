#!/bin/bash
# Scenarios de l'EA IABot_Scalper v2.03 dans l'emulateur MQL5 du projet (version ASan + UBSan).
# Prerequis, dans le dossier de travail $S :
#   - par_eurusd.csv : python3 -I outils/emu_csv.py --oanda EURUSD_EURUSD --digits 5 --spread-price 0.00001 \
#                        --from 2007-06-01 --to 2025-12-01 --out $S/par_eurusd.csv
#   - emu_v203/emu_san : bash tools/mql5emu/build.sh IABot_Scalper/mql5/IABot_Scalper/IABot_Scalper.mq5 $S/emu_v203
# Usage : S=/chemin/de/travail bash reports/fumee/scenarios_v203.sh > scenarios_v203.txt
# v2.03 : le solde doit etre explique par l'historique des deals avant tout pic, drawdown ou entree. Comme sur un vrai
# compte, l'historique commence donc par le depot initial (deal de solde) : l'emulateur l'ajoute a un demarrage neuf,
# les etats ecrits a la main ci-dessous le contiennent (ligne $DEP), sauf T34, T53 et T54 (historique archive).
# Ils contiennent aussi la reference du solde de la v2.03 finale (variable globale _ancb : solde a l'heure _since,
# apres le depot initial), sauf T54 (etat d'une version precedente) et t42_s0 (rearme au demarrage).
# T37 a T48 : constats de la troisieme revue (options de l'emulateur --timer-phase, --acct-op, --hist-deal, --reinit-at).
# T49 a T59 : verification ciblee de ces corrections (reference du solde enregistree, sortie d'urgence a chaque
# cotation ; option --fine-ticks : une cotation par seconde sur le trajet de la minute).
# T60 a T64 : contre-verification (operation pendant une attente de 24 h, attente reprise apres un redemarrage,
# reference prise dans la seconde d'entree, positions sans stop comptees des la reinitialisation, pas de seconde
# entree apres un redemarrage dans la minute d'entree).
# Verification des documents : T41b (correction de solde), export de T2 compare a export_trades_reel.csv, alerte de
# T50 affichee, et bilan final de chaque run (code retour, messages ASan/UBSan), l'affichage des blocs etant filtre.
set -u
S=${S:?definir S (dossier de travail)}
D=$S/scen203
mkdir -p $D
R=$(cd "$(dirname "$0")/../.." && pwd)   # dossier IABot_Scalper
B=$D/bilan_runs.txt; : > $B
E=$S/emu_v203/emu_san
DATA="--data $S/par_eurusd.csv --symbol EURUSD --deposit 5000 --leverage 30"
LIVE_LOG=IABot_Scalper_EURUSD_26120101_5012345_log.csv
TEST_LOG=IABot_Scalper_EURUSD_26120101_tester_log.csv
ETAT=IABot_Scalper_EURUSD_26120101_5012345_etat.csv
K=IABotScalper_5012345_EURUSD_26120101
DEP="deal 1 1 1759104000 1759104000000 2 0 0 0 0 0 5000 0 0 0 0 0 0 deposit"   # depot initial du 2025.09.29
DEP11="deal 1 1 1320105600 1320105600000 2 0 0 0 0 0 5000 0 0 0 0 0 0 deposit" # depot initial du 2011.11.01
etat() { # fichier, solde, pic, [lignes] : etat de la v2.03 finale, reference du solde (5000) juste apres le depot initial
  local f=$1 b=$2 pk=$3; shift 3
  { printf 'balance %s\nnext_ticket 2000\n%s\n' $b "$DEP"
    printf 'gv %s_peak %s\ngv %s_since 1759104001\ngv %s_balops 0\ngv %s_ancb 5000\n' $K $pk $K $K $K
    for l in "$@"; do echo "$l"; done; } > $f
}
show() { # $1 dossier, $2 journal, $3 motif
  if [ -f "$1/$2" ]; then grep -E "$3" "$1/$2" | head -${4:-12}; else echo "  (pas de journal $2)"; fi
}
bilan() { # nom, code retour : une ligne par run (code retour, messages ASan/UBSan de sa sortie), affichee a la fin
  echo "$1 rc=$2 asan_ubsan=$(grep -cE 'ERROR: (Address|Leak)Sanitizer|runtime error' $D/$1/out.txt)" >> $B
}
run() { # nom, arguments...
  local n=$1 rc; shift
  rm -rf $D/$n; mkdir -p $D/$n
  $E $DATA --files-dir $D/$n "$@" > $D/$n/out.txt 2>&1
  rc=$?; echo "rc=$rc" >> $D/$n/out.txt; bilan $n $rc
}
again() { # nom, dossier copie, arguments... : relance sur les fichiers (journal, etat) d'un scenario precedent
  local n=$1 src=$2 rc; shift 2
  rm -rf $D/$n && cp -r $D/$src $D/$n && rm -f $D/$n/out.txt $D/$n/state.txt $D/$n/trades.csv
  $E $DATA --files-dir $D/$n "$@" > $D/$n/out.txt 2>&1
  rc=$?; echo "rc=$rc" >> $D/$n/out.txt; bilan $n $rc
}
echo "### T1 fumee testeur oct. 2025"
run t1 --from 2025-10-01 --to 2025-11-01 --trades $D/t1/trades.csv
grep -E "trades  |profit factor|max equity|events|rc=" $D/t1/out.txt
ls $D/t1 | grep -v out.txt
show $D/t1 $TEST_LOG "ERREUR|ANOMALIE|REPRISE|ATTENTION" 5
echo "### T2 redemarrage en reel (arret 14:50 position ouverte, reprise)"
run t2a --live --from 2025-10-01 --stop-at "2025-10-08 14:50" --save-state $D/t2a/state.txt
grep -E "NOTIFICATION|state saved|pic d|rc=" $D/t2a/out.txt
grep -E "^deal 1 " $D/t2a/state.txt
rm -rf $D/t2b; mkdir -p $D/t2b; cp $D/t2a/$LIVE_LOG $D/t2b/ || echo "copie du journal de t2a impossible"
$E $DATA --files-dir $D/t2b --live --load-state $D/t2a/state.txt --from "2025-10-08 14:50" --to 2025-10-15 --trades $D/t2b/trades.csv > $D/t2b/out.txt 2>&1; rc=$?; echo "rc=$rc" >> $D/t2b/out.txt; bilan t2b $rc
grep -E "reprise|pic d|trades  |rc=" $D/t2b/out.txt
show $D/t2b $LIVE_LOG "2025.10.08 1[45]:|REPRISE" 8
ls $D/t2b | grep -v out.txt
if cmp -s $D/t2b/IABot_Scalper_EURUSD_26120101_5012345_trades.csv $R/reports/fumee/export_trades_reel.csv; then
  echo "export des trades identique octet pour octet a reports/fumee/export_trades_reel.csv (v2.01 et v2.02)"
else echo "export des trades DIFFERENT de reports/fumee/export_trades_reel.csv"; fi
echo "### T3 retraits en reel (Prudent : risque 0,25 %, arret a 10 %) : pic decale dans la proportion de l'equity"
run t3 --live --from 2025-10-01 --to 2025-10-20 --set InpMaxDDPct=10 --set InpRiskPct=0.25 --balance-op "2025-10-06 12:00=-600" --balance-op "2025-10-07 14:47=-300" --trades $D/t3/trades.csv
grep -E "balance operation|trades  |NOTIFICATION.*ARRET|rc=" $D/t3/out.txt
show $D/t3 $LIVE_LOG "SOLDE|ARRET|ATTENTION" 6
echo "### T4 arret de securite avec position ouverte et requotes (pic 6000) ; erreurs aussi dans l'onglet Experts"
sed -e "s/^gv ${K}_peak .*/gv ${K}_peak 6000/" $D/t2a/state.txt > $D/t4_state.txt
run t4 --live --load-state $D/t4_state.txt --from "2025-10-08 14:50" --to 2025-10-10 --requote-prob 0.9 --stop-at "2025-10-09 23:00" --save-state $D/t4/state.txt
grep -E "NOTIFICATION|IABot_Scalper: (ERREUR_ORDRE|ATTENTION|ANOMALIE)|rc=" $D/t4/out.txt | head -8
show $D/t4 $LIVE_LOG "ATTENTION|ARRET|SORTIE|ERREUR|REPRISE|REFUS" 14
echo "### T5 commentaire invalide"
run t5a --from 2025-10-01 --to 2025-10-03 --set "InpComment=IABot|Main"
grep -E "InpComment|OnInit|rc=" $D/t5a/out.txt
run t5b --from 2025-10-01 --to 2025-10-03 --set InpComment=ABCDEFGHIJKLMNOPQRSTUVWXYZ
grep -E "InpComment|OnInit|rc=" $D/t5b/out.txt
echo "### T6 netting avec une position manuelle"
printf 'balance 5000\nnext_ticket 2000\npos 900 900 0 0.10 1.17000 0 0 1759190400 1759190400000 0 0 0.10 0 0 manuel\n%s\n' "$DEP" > $D/t6_state.txt
run t6 --live --netting --load-state $D/t6_state.txt --from 2025-10-01 --to 2025-10-04
grep -E "netting|rc=" $D/t6/out.txt
show $D/t6 $LIVE_LOG "REFUS|ENTREE" 6
echo "### T7 courtier qui ignore le stop a l'ouverture"
run t7a --from 2025-10-01 --to 2025-10-08 --ignore-sltp-on-open
grep -E "trades  |exit reasons|rc=" $D/t7a/out.txt
show $D/t7a $TEST_LOG "STOP|ERREUR" 4
run t7b --from 2025-10-01 --to 2025-10-08 --ignore-sltp-on-open --reject-sltp
grep -E "trades  |exit reasons|NOTIFICATION|rc=" $D/t7b/out.txt | head -5
show $D/t7b $TEST_LOG "STOP|ERREUR" 4
echo "### T8a verrou perime (battement de plus de 180 s) : instance active"
printf 'balance 5000\nnext_ticket 2000\n%s\ngv %s_owner 999\ngv %s_beat 1759266000\n' "$DEP" $K $K > $D/t8a_state.txt
run t8a --live --load-state $D/t8a_state.txt --from 2025-10-01 --to 2025-10-03
grep -E "NOTIFICATION|verrou|rc=" $D/t8a/out.txt | head -4
show $D/t8a $LIVE_LOG "VERROU|ENTREE" 6
echo "### T9 raison d'arret 1 (retrait) puis 5 (parametres), position ouverte"
run t9a --live --from 2025-10-01 --stop-at "2025-10-08 14:50" --save-state $D/t9a/state.txt --deinit-reason 1
grep -E "NOTIFICATION.*raison|rc=" $D/t9a/out.txt
run t9b --live --from 2025-10-01 --stop-at "2025-10-08 14:50" --save-state $D/t9b/state.txt --deinit-reason 5
grep -E "NOTIFICATION.*raison|arret \(raison|rc=" $D/t9b/out.txt
echo "### T10 compte connecte a 10:00 seulement"
run t10 --live --from 2025-10-01 --to 2025-10-03 --login-from "2025-10-01 10:00"
grep -E "pas encore connecte|pic d.equity|rc=" $D/t10/out.txt
show $D/t10 $LIVE_LOG "ENTREE" 3
echo "### T11 dates BCE"
run t11a --from 2025-10-01 --to 2025-10-03 --set InpEcbExtraDates=2028.02.30
grep -E "BCE|OnInit|rc=" $D/t11a/out.txt
run t11b --from 2025-10-01 --to 2025-10-03 --set "InpEcbExtraDates=2028.01.27,2028-03-09"
grep -E "BCE|rc=" $D/t11b/out.txt
echo "### T12 horloge mal reglee (InpServerUtcWinter=3)"
run t12 --live --from 2025-10-01 --to 2025-10-04 --set InpServerUtcWinter=3
grep -E "ATTENTION|NOTIFICATION|rc=" $D/t12/out.txt | head -4
show $D/t12 $LIVE_LOG "REFUS|ENTREE" 4
echo "### T13 barre de 14:45 absente (2019-12-04)"
run t13 --from 2019-12-02 --to 2019-12-07
show $D/t13 $TEST_LOG "REFUS|ENTREE" 8
echo "### T14 semaines de decalage (mars 2025) en reel"
run t14 --live --from 2025-03-03 --to 2025-04-05 --trades $D/t14/trades.csv
grep -E "trades  |rc=" $D/t14/out.txt
show $D/t14 $LIVE_LOG "REFUS" 8
cut -d, -f3 $D/t14/trades.csv | cut -c12-16 | sort | uniq -c
echo "### T15 marge avant l'arret insuffisante (pic 5870, DD 14,8 %)"
printf 'balance 5000\nnext_ticket 2000\n%s\ngv %s_peak 5870\ngv %s_since 1759190400\ngv %s_balops 0\ngv %s_ancb 5000\n' "$DEP" $K $K $K $K > $D/t15_state.txt
run t15 --live --load-state $D/t15_state.txt --from 2025-10-01 --to 2025-10-03
grep -E "NOTIFICATION|rc=" $D/t15/out.txt | head -3
show $D/t15 $LIVE_LOG "REFUS|ARRET|ENTREE" 4
echo "### T8b verrou d'instance (battement de l'autre instance a 00:04 serveur = 21:04 UTC) : relais apres deux constats"
printf 'balance 5000\nnext_ticket 2000\n%s\ngv %s_owner 999\ngv %s_beat 1759266240\n' "$DEP" $K $K > $D/t8b_state.txt
run t8b --live --load-state $D/t8b_state.txt --from 2025-10-01 --to 2025-10-03
grep -E "NOTIFICATION.*(instance|relais)|verrou|rc=" $D/t8b/out.txt | head -4
show $D/t8b $LIVE_LOG "VERROU|ENTREE" 4
echo "### T8c meme jeton (meme graphique) : pas de mode passif"
printf 'balance 5000\nnext_ticket 2000\n%s\ngv %s_owner 2\ngv %s_beat 1759266240\n' "$DEP" $K $K > $D/t8c_state.txt
run t8c --live --load-state $D/t8c_state.txt --from 2025-10-01 --to 2025-10-02
show $D/t8c $LIVE_LOG "VERROU|ENTREE" 3
echo "### T17 commentaire illisible : reprise par l'heure d'ouverture"
sed -e 's/^\(pos .*\) IABot_Scalper|M1$/\1 xyz/' $D/t2a/state.txt > $D/t17_state.txt
grep "^pos" $D/t17_state.txt
run t17 --live --load-state $D/t17_state.txt --from "2025-10-08 14:50" --to 2025-10-09
show $D/t17 $LIVE_LOG "REPRISE|SORTIE" 4
echo "### T18 position de l'EA sans module (achat a 10:00) : fermee des la duree minimale, notifiee"
printf 'balance 5000\nnext_ticket 2000\npos 901 901 0 0.10 1.17300 1.16000 0 1759312800 1759312800000 26120101 0 0.10 1.16000 0 autre\n%s\n' "$DEP" > $D/t18_state.txt
run t18 --live --load-state $D/t18_state.txt --from "2025-10-01 10:02" --to 2025-10-02
grep -E "NOTIFICATION.*sans module|rc=" $D/t18/out.txt | head -2
show $D/t18 $LIVE_LOG "REPRISE|SORTIE|ENTREE" 5
echo "### T19 depot de 1000 pendant l'arret de l'EA (entre 14:50 et 15:10)"
awk '/^balance /{print "balance " $2+1000; next} {print}' $D/t2a/state.txt > $D/t19_state.txt
echo "deal 3000 3000 1759935300 1759935300000 2 0 0 0 0 0 1000 0 0 0 0 0 0 depot" >> $D/t19_state.txt
run t19 --live --load-state $D/t19_state.txt --from "2025-10-08 15:10" --to 2025-10-10
grep -E "pic d.equity|ARRET|rc=" $D/t19/out.txt | head -3
show $D/t19 $LIVE_LOG "SOLDE|ARRET|ATTENTION|REPRISE" 4
echo "### T19b retrait de 1000 pendant l'arret de l'EA"
awk '/^balance /{print "balance " $2-1000; next} {print}' $D/t2a/state.txt > $D/t19b_state.txt
echo "deal 3000 3000 1759935300 1759935300000 2 0 0 0 0 0 -1000 0 0 0 0 0 0 retrait" >> $D/t19b_state.txt
run t19b --live --load-state $D/t19b_state.txt --from "2025-10-08 15:10" --to 2025-10-10
grep -E "pic d.equity|ARRET|rc=" $D/t19b/out.txt | head -3
show $D/t19b $LIVE_LOG "SOLDE|ARRET|ATTENTION" 4
echo "### T20 position reprise sans stop (stop perdu) : stop recalcule et pose"
awk '/^pos /{ $7="0"; print; next } {print}' $D/t2a/state.txt > $D/t20_state.txt
grep "^pos" $D/t20_state.txt
run t20 --live --load-state $D/t20_state.txt --from "2025-10-08 14:50" --to 2025-10-09
show $D/t20 $LIVE_LOG "REPRISE|STOP|SORTIE" 4
echo "### T21 variables globales perdues, fichier d'etat avec arret de securite (compte de T4, historique complet)"
grep -v "^gv " $D/t4/state.txt > $D/t21_state.txt
grep -E "^balance" $D/t21_state.txt
again t21 t4 --live --load-state $D/t21_state.txt --from 2025-10-13 --to 2025-10-16
grep -E "etat relu|ARRET|pic d|rc=" $D/t21/out.txt | head -5; echo "entrees du 13 au 15 :"; grep -c "2025.10.1[345].*ENTREE" $D/t21/$LIVE_LOG
echo "### T22 rearmement (InpResetHalt=true) : une seule fois, marque rst dans les variables et le fichier"
again t22 t4 --live --load-state $D/t21_state.txt --from 2025-10-13 --to 2025-10-16 --set InpResetHalt=true --stop-at "2025-10-15 23:00" --save-state $D/t22/state.txt
grep -E "etat relu|rearme|pic d|rc=" $D/t22/out.txt | head -5; echo "entrees du 13 au 15 :"; grep -c "2025.10.1[345].*ENTREE" $D/t22/$LIVE_LOG
show $D/t22 $LIVE_LOG "REARMEMENT" 2
cat $D/t22/$ETAT
echo "### T23 depot un dimanche, sans cote (minuterie seule) : pic decale le jour meme"
run t23 --live --from 2025-10-01 --to 2025-10-08 --idle-timer --balance-op "2025-10-05 12:00=1000"
grep -E "balance (operation|deal)|^2025.10.0[67] 00:0.*NOTIFICATION|rc=" $D/t23/out.txt | head -6
show $D/t23 $LIVE_LOG "SOLDE|ARRET|ATTENTION" 4
echo "### T24 depot dans le solde 90 s avant l'historique : pic et drawdown attendent, un seul decalage"
run t24 --live --from 2025-10-01 --to 2025-10-08 --balance-op "2025-10-06 12:00=1000" --balance-lag 90
grep -E "balance (operation|deal)|^2025.10.0[67] 00:0.*NOTIFICATION|rc=" $D/t24/out.txt | head -6
show $D/t24 $LIVE_LOG "SOLDE|ARRET|ATTENTION" 4
echo "### T25 retrait de 2500 en drawdown de 9,1 % (pic 5500, solde 5000) : drawdown inchange, pas d'arret"
printf 'balance 5000\nnext_ticket 2000\n%s\ngv %s_peak 5500\ngv %s_since 1759190400\ngv %s_balops 0\ngv %s_ancb 5000\n' "$DEP" $K $K $K $K > $D/t25_state.txt
run t25 --live --load-state $D/t25_state.txt --from 2025-10-01 --to 2025-10-03 --balance-op "2025-10-01 12:00=-2500"
grep -E "balance operation|NOTIFICATION|rc=" $D/t25/out.txt | head -5
show $D/t25 $LIVE_LOG "SOLDE|ARRET|REFUS|ENTREE" 5
echo "### T26 InpResetHalt laisse a true : un nouvel arret n'est pas efface au redemarrage ; false puis true rearme"
{ grep -v "^gv ${K}_halt " $D/t22/state.txt; echo "gv ${K}_halt 1760572800"; } > $D/t26b_state.txt
grep -E "_(rst|halt) " $D/t26b_state.txt
again t26b t22 --live --load-state $D/t26b_state.txt --from 2025-10-16 --to 2025-10-18 --set InpResetHalt=true --stop-at "2025-10-17 12:00" --save-state $D/t26b/state.txt
grep -E "rearme|true|ARRET|rc=" $D/t26b/out.txt | head -4; echo "entrees du 16 :"; grep -c "2025.10.16.*ENTREE" $D/t26b/$LIVE_LOG
again t26c t26b --live --load-state $D/t26b/state.txt --from "2025-10-17 12:00" --to 2025-10-18 --stop-at "2025-10-17 13:00" --save-state $D/t26c/state.txt
echo "apres InpResetHalt=false :"; grep -E "_(rst|halt) " $D/t26c/state.txt
again t26d t26c --live --load-state $D/t26c/state.txt --from "2025-10-17 13:00" --to 2025-10-18 --set InpResetHalt=true
grep -E "rearme|rc=" $D/t26d/out.txt | head -3; echo "entrees du 17 :"; grep -c "2025.10.17.*ENTREE" $D/t26d/$LIVE_LOG
echo "### T27 relais d'une instance qui s'est arretee en ARRET DE SECURITE : arret maintenu"
printf 'balance 5000\nnext_ticket 2000\n%s\ngv %s_owner 999\ngv %s_beat 1759266240\ngv %s_peak 5200\ngv %s_since 1759190400\ngv %s_balops 0\ngv %s_ancb 5000\n' "$DEP" $K $K $K $K $K $K > $D/t27_state.txt
run t27 --live --load-state $D/t27_state.txt --from 2025-10-01 --to 2025-10-03 --gv-at "2025-10-01 00:06=${K}_halt=1759277160"
grep -E "NOTIFICATION.*(instance|relais)|verrou|gv op|rc=" $D/t27/out.txt | head -6
show $D/t27 $LIVE_LOG "VERROU|ENTREE|ARRET" 4
echo "### T28 demarrage refuse en reel : parametre invalide, autre symbole, position ouverte ; suffixe accepte"
run t28a --live --from 2025-10-01 --to 2025-10-02 --set InpRiskPct=5
grep -E "InpRiskPct|NOTIFICATION|OnInit|rc=" $D/t28a/out.txt | head -4
run t28b --live --from 2025-10-01 --to 2025-10-02 --symbol GBPUSD
grep -E "refuse|NOTIFICATION|OnInit|rc=" $D/t28b/out.txt | head -4
run t28c --live --load-state $D/t2a/state.txt --from "2025-10-08 14:50" --to 2025-10-09 --set InpRiskPct=5
grep -E "NOTIFICATION|rc=" $D/t28c/out.txt | head -3
run t28d --live --from 2025-10-01 --to 2025-10-02 --symbol EURUSD.a
grep -E "pret sur|rc=" $D/t28d/out.txt
echo "### T29 fichier d'etat illisible sans variables globales : copie .bak, ARRET DE SECURITE par prudence"
rm -rf $D/t29; mkdir -p $D/t29; printf 'peak,6000.00\nsince,17' > $D/t29/$ETAT
$E $DATA --files-dir $D/t29 --live --from 2025-10-01 --to 2025-10-03 > $D/t29/out.txt 2>&1; rc=$?; echo "rc=$rc"; bilan t29 $rc
grep -E "NOTIFICATION.*illisible|ANOMALIE|pic d" $D/t29/out.txt | head -4
ls $D/t29 | grep etat; echo "entrees :"; grep -c "ENTREE" $D/t29/$LIVE_LOG
echo "### T30 stop refuse par le courtier puis franchi (30/11/2011, une cotation par seconde) : fermeture par l'EA a la cotation qui franchit le stop voulu, notifiee"
run t30 --live --from 2011-11-30 --to "2011-11-30 23:00" --ignore-sltp-on-open --reject-sltp --fine-ticks 15
grep -E "NOTIFICATION.*(STOP ABSENT|fermee par l'EA)|rc=" $D/t30/out.txt | head -4
show $D/t30 $LIVE_LOG "SORTIE|ENTREE" 4
echo "### T31 date BCE ajoutee avec une faute de frappe (2082 pour 2028)"
run t31 --from 2025-10-01 --to 2025-10-03 --set InpEcbExtraDates=2082.01.27
grep -E "BCE|OnInit|rc=" $D/t31/out.txt
echo "### T32 vendredi saint 2019 (jour ferie TARGET) sans barre de 13:45"
run t32 --from 2019-04-15 --to 2019-04-23
show $D/t32 $TEST_LOG "REFUS|ENTREE" 8
echo "### T33 changement de compte avec une position ouverte"
run t33 --live --from 2025-10-01 --stop-at "2025-10-08 14:50" --save-state $D/t33/state.txt --deinit-reason 6 --deinit-login 7777
grep -E "login seen|NOTIFICATION.*raison|arret \(raison|rc=" $D/t33/out.txt
echo "### T34 historique sans le depot initial (archive) : reference prise au demarrage, entrees normales"
printf 'balance 5000\nnext_ticket 2000\n' > $D/t34_state.txt
run t34 --live --load-state $D/t34_state.txt --from 2025-10-01 --to 2025-10-03
grep -E "pic d|ATTENTION|rc=" $D/t34/out.txt | head -4
show $D/t34 $LIVE_LOG "ATTENTION|REFUS|ENTREE" 4
echo "### T35 premier demarrage a 14:50, apres l'heure d'entree"
run t35 --live --from "2025-10-08 14:50" --to 2025-10-10
show $D/t35 $LIVE_LOG "REFUS|ENTREE" 3
echo "### T36 modules 1 et 2 (la jambe 2 entre a la minute ou la 1 sort), deal de cloture en retard dans l'historique"
echo "retard de 0,8 s : entree apres la reprise de 2 s au plus"
run t36a --live --from 2025-10-01 --to 2025-10-02 --set InpM2Enabled=true --close-deal-lag-ms 800
show $D/t36a $LIVE_LOG "ENTREE|REFUS" 3
echo "retard de 5 s : entree refusee, motif ecrit"
run t36b --live --from 2025-10-01 --to 2025-10-02 --set InpM2Enabled=true --close-deal-lag-ms 5000
show $D/t36b $LIVE_LOG "ENTREE|REFUS" 3
echo "### T37 arret de securite avec une position sans stop, puis stop voulu franchi (30/11/2011, une cotation par seconde) : sortie d'urgence maintenue pendant l'arret"
printf 'balance 5000\nnext_ticket 2000\n%s\ngv %s_peak 5840\ngv %s_since 1320105601\ngv %s_balops 0\ngv %s_ancb 5000\n' "$DEP11" $K $K $K $K > $D/t37_state.txt
echo "a) vente ouverte a 15:00:00 sans stop (pose refusee), puis EA arrete (etat enregistre a 15:00:00)"
run t37a --live --ignore-sltp-on-open --reject-sltp --fine-ticks 15 --load-state $D/t37_state.txt --from "2011-11-30 10:00" --stop-at "2011-11-30 15:00:10" --save-state $D/t37a/state.txt
grep -E "NOTIFICATION.*STOP ABSENT|state saved|rc=" $D/t37a/out.txt
show $D/t37a $LIVE_LOG "ENTREE" 1
{ cat $D/t37a/state.txt; echo "gv ${K}_halt 1322665205"; } > $D/t37b_state.txt
echo "b) reprise depuis cet etat, arret de securite pose (premiere cotation a 15:00:16) : rappel ARRETE, puis sortie d'urgence pendant l'arret"
again t37b t37a --live --reject-sltp --fine-ticks 15 --load-state $D/t37b_state.txt --from "2011-11-30 15:00:10" --to "2011-11-30 16:00"
grep -E "final balance|NOTIFICATION.*(ARRET|fermee par l'EA)|rc=" $D/t37b/out.txt
show $D/t37b $LIVE_LOG "REPRISE|ARRET|SORTIE" 4
echo "c) meme jour, sans arret pose, quatre cotations par minute (ouverture, extremes, cloture) : fermeture a la cotation de :30, plus haut de la minute, puis arret de securite declenche par cette perte"
run t37c --live --ignore-sltp-on-open --reject-sltp --load-state $D/t37_state.txt --from "2011-11-30 10:00" --to "2011-11-30 16:00"
grep -E "final balance|NOTIFICATION.*(ARRET|fermee par l'EA)|rc=" $D/t37c/out.txt
echo "### T38 sortie d'urgence impossible (Algo Trading coupe apres un redemarrage) : notifiee tout de suite, sans stop chez le courtier"
printf 'balance 5000\nnext_ticket 2000\n%s\ngv %s_peak 5000\ngv %s_since 1320105601\ngv %s_balops 0\ngv %s_ancb 5000\n' "$DEP11" $K $K $K $K > $D/t38_state.txt
run t38a --live --ignore-sltp-on-open --reject-sltp --fine-ticks 15 --load-state $D/t38_state.txt --from "2011-11-30 10:00" --stop-at "2011-11-30 15:00:10" --save-state $D/t38a/state.txt
grep -E "NOTIFICATION|rc=" $D/t38a/out.txt
grep -E "^pos " $D/t38a/state.txt
again t38b t38a --live --reject-sltp --algo-off --fine-ticks 15 --load-state $D/t38a/state.txt --from "2011-11-30 15:00:10" --to "2011-11-30 15:10"
grep -E "NOTIFICATION|rc=" $D/t38b/out.txt | head -3
show $D/t38b $LIVE_LOG "REPRISE|ERREUR_ORDRE" 3
echo "### T39 operation de solde en transit plus de 10 min : jamais comptee deux fois, pas de faux arret"
echo "a) depot de 1000, historique 15 min en retard (EA en marche)"
run t39a --live --from 2025-10-01 --to 2025-10-11 --balance-op "2025-10-08 12:00=1000" --balance-lag 900
grep -E "balance (operation|deal)|NOTIFICATION.*(ecartes|ARRET)|trades  |rc=" $D/t39a/out.txt | head -6
show $D/t39a $LIVE_LOG "SOLDE|ATTENTION|ARRET" 4
echo "b) retrait de 600, profil Prudent (arret a 10 %), historique 15 min en retard"
run t39b --live --from 2025-10-01 --to 2025-10-11 --balance-op "2025-10-08 12:00=-600" --balance-lag 900 --set InpMaxDDPct=10 --set InpRiskPct=0.25
grep -E "NOTIFICATION.*(ecartes|ARRET)|trades  |rc=" $D/t39b/out.txt | head -4
show $D/t39b $LIVE_LOG "SOLDE|ATTENTION|ARRET" 4
echo "c) depot de 1000 fait EA arrete, visible dans l'historique 15 min apres le redemarrage"
etat $D/t39c_state.txt 6000 5000
run t39c --live --load-state $D/t39c_state.txt --from "2025-10-08 10:00" --to 2025-10-10 --hist-deal "2025-10-08 10:15:00|2025-10-07 20:00:00|1000|2"
grep -E "pic d|hist deal|NOTIFICATION.*ARRET|trades  |rc=" $D/t39c/out.txt | head -5
show $D/t39c $LIVE_LOG "SOLDE|ATTENTION|ARRET|ENTREE" 6
echo "d) historique en avance de 15 min sur le solde"
run t39d --live --from 2025-10-01 --to 2025-10-11 --hist-deal "2025-10-08 12:00:00|2025-10-08 12:00:00|1000|2" --acct-op "2025-10-08 12:15:00|1000|2|99999999"
grep -E "NOTIFICATION.*(ecartes|ARRET)|trades  |rc=" $D/t39d/out.txt | head -4
show $D/t39d $LIVE_LOG "SOLDE|ATTENTION|ARRET" 4
echo "### T40 premier demarrage, retrait de la veille pas encore dans l'historique : pic = equity, pas de faux arret"
printf 'balance 4000\nnext_ticket 2000\n%s\n' "$DEP" > $D/t40_state.txt
run t40 --live --load-state $D/t40_state.txt --from "2025-10-08 10:00" --to 2025-10-10 --hist-deal "2025-10-08 10:05:00|2025-10-07 20:00:00|-1000|2"
grep -E "pic d|NOTIFICATION|trades  |rc=" $D/t40/out.txt | head -6
show $D/t40 $LIVE_LOG "SOLDE|ATTENTION|ARRET|ENTREE" 5
echo "### T41 bonus de 1000 puis bonus retire : traites comme un depot et un retrait ; b) correction de solde : comptee dans le resultat"
run t41 --live --from 2025-10-01 --to 2025-10-11 --acct-op "2025-10-06 12:00:00|1000|6" --acct-op "2025-10-08 12:00:00|-1000|6"
grep -E "acct op|NOTIFICATION.*ARRET|trades  |rc=" $D/t41/out.txt | head -4
show $D/t41 $LIVE_LOG "SOLDE|ATTENTION|ARRET" 4
echo "b) correction de solde de -300 le 01 a 16:30 (deal de type correction) : pas de ligne SOLDE, drawdown de 6 %, entrees maintenues"
run t41b --live --from 2025-10-01 --to 2025-10-04 --acct-op "2025-10-01 16:30:00|-300|5"
grep -E "acct op|NOTIFICATION.*DD|final balance|rc=" $D/t41b/out.txt | head -6
show $D/t41b $LIVE_LOG "SOLDE|ATTENTION|ARRET|ENTREE" 5
echo "### T42 changement de compte avec InpResetHalt laisse a true : l'autre compte n'est pas rearme"
printf 'balance 5000\nnext_ticket 1000\ngv %s_halt 1759190400\ngv %s_peak 6000\ngv %s_since 1759104000\ngv %s_balops 0\n%s\n' $K $K $K $K "$DEP" > $D/t42_s0.txt
run t42a --live --from 2025-10-01 --stop-at "2025-10-01 12:00" --load-state $D/t42_s0.txt --set InpResetHalt=true --deinit-reason 6 --deinit-login 7000001 --save-state $D/t42a/state.txt
grep -E "NOTIFICATION.*rearme|rc=" $D/t42a/out.txt | head -2
grep -E "_rst " $D/t42a/state.txt
K2=IABotScalper_7000001_EURUSD_26120101
{ cat $D/t42a/state.txt; printf 'gv %s_halt 1759190400\ngv %s_peak 6000\ngv %s_since 1759190400\ngv %s_balops 0\ngv %s_ancb 5000\n' $K2 $K2 $K2 $K2 $K2; } > $D/t42b_state.txt
run t42b --live --login 7000001 --from 2025-10-01 --to 2025-10-04 --load-state $D/t42b_state.txt --set InpResetHalt=true --stop-at "2025-10-03 12:00" --save-state $D/t42b/state.txt
grep -E "NOTIFICATION.*(rearme|ARRETE)|trades  |rc=" $D/t42b/out.txt | head -3
echo "puis false et true sur ce compte : rearme"
again t42c t42b --live --login 7000001 --from "2025-10-03 12:00" --to 2025-10-04 --load-state $D/t42b/state.txt --stop-at "2025-10-03 13:00" --save-state $D/t42c/state.txt
again t42d t42c --live --login 7000001 --from "2025-10-03 13:00" --to 2025-10-04 --load-state $D/t42c/state.txt --set InpResetHalt=true
grep -E "NOTIFICATION.*rearme|trades  |rc=" $D/t42d/out.txt | head -3
echo "### T43 demarrage refuse sur un autre graphique pendant qu'une instance active tient la position"
{ cat $D/t2a/state.txt; echo "gv ${K}_owner 999"; echo "gv ${K}_beat 1759924170"; } > $D/t43_state.txt
run t43 --live --load-state $D/t43_state.txt --from "2025-10-08 14:50" --to 2025-10-09 --set InpRiskPct=5
grep -E "NOTIFICATION|rc=" $D/t43/out.txt
echo "### T44 redemarrage apres une entree du jour deja fermee au stop (16/04/2024) : pas de fausse ligne REFUS"
run t44a --live --from 2024-04-15 --stop-at "2024-04-16 14:55" --save-state $D/t44a/state.txt
again t44b t44a --live --load-state $D/t44a/state.txt --from "2024-04-16 14:55" --to 2024-04-18
grep -E "entree du jour deja faite|rc=" $D/t44b/out.txt
show $D/t44b $LIVE_LOG "2024.04.16 1[45]:.*(ENTREE|FERMEE|REFUS)" 4
echo "### T45 instance active retiree (verrou libere a 00:10) : relais dans la minute"
printf 'balance 5000\nnext_ticket 1000\ngv %s_owner 999\ngv %s_beat 1759266540\n%s\n' $K $K "$DEP" > $D/t45_state.txt
run t45 --live --load-state $D/t45_state.txt --from 2025-10-01 --to "2025-10-01 00:30" --gv-at "2025-10-01 00:10=${K}_owner=DEL" --gv-at "2025-10-01 00:10=${K}_beat=DEL"
grep -E "gv op|verrou libre|NOTIFICATION.*relais|rc=" $D/t45/out.txt | head -4
echo "### T46 devise ajoutee a InpNewsCurrencies sans redemarrer (changement de parametre) : annonces rechargees"
printf '2025-10-07 14:50,GBP,3,Annonce GBP test\n' > $D/t46_news.txt
run t46 --live --from 2025-10-06 --to 2025-10-08 --news $D/t46_news.txt --set InpNewsFilter=true --set InpNewsCurrencies=USD --reinit-at "2025-10-07 10:00|5|InpNewsCurrencies=USD,GBP"
grep -E "reinit at|rc=" $D/t46/out.txt
show $D/t46 $LIVE_LOG "2025.10.07 14:45" 2
echo "### T47 date BCE ajoutee avec une annee trop petite (2027.03.09 pour 2028.03.09) : demarrage refuse"
run t47 --from 2025-10-01 --to 2025-10-03 --set "InpEcbExtraDates=2028.01.27;2027.03.09;2028.04.13"
grep -E "BCE|OnInit|rc=" $D/t47/out.txt
echo "### T48 fichier d'etat illisible et copie .bak impossible : la notification le dit"
rm -rf $D/t48; mkdir -p $D/t48/IABot_Scalper_EURUSD_26120101_5012345_etat.bak; printf 'peak,6000.00\nsince,17' > $D/t48/$ETAT
$E $DATA --files-dir $D/t48 --live --from 2025-10-01 --to 2025-10-03 > $D/t48/out.txt 2>&1; rc=$?; echo "rc=$rc"; bilan t48 $rc
grep -E "NOTIFICATION.*illisible" $D/t48/out.txt | head -2
echo "### T49 depot de 1000 fait EA arrete en drawdown de 14,6 % (pic 5855), arrive dans l'historique 15 min apres le redemarrage : drawdown garde, arret anticipe a 14:45"
etat $D/t49_state.txt 6000 5855
run t49 --live --load-state $D/t49_state.txt --from "2025-10-08 10:00" --to 2025-10-10 --hist-deal "2025-10-08 10:15:00|2025-10-07 20:00:00|1000|2"
grep -E "pic d|NOTIFICATION.*(ecartes|ARRET)|trades  |rc=" $D/t49/out.txt | head -5
show $D/t49 $LIVE_LOG "SOLDE|ARRET" 3
echo "### T50 idem, changement de parametre a 10:12 pendant l'attente (depot visible a 10:25) : reference gardee"
run t50 --live --load-state $D/t49_state.txt --from "2025-10-08 10:00" --to 2025-10-10 --hist-deal "2025-10-08 10:25:00|2025-10-07 20:00:00|1000|2" --reinit-at "2025-10-08 10:12|5|InpNotify=true"
grep -E "reinit at|pic d|NOTIFICATION.*(ARRET|ecartes de)|trades  |rc=" $D/t50/out.txt | head -8
show $D/t50 $LIVE_LOG "SOLDE|ATTENTION|ARRET" 4
echo "### T51 deux operations proches : a) depot en transit (visible 10:15) puis depot de 500 a 10:20 ; b) depot visible a 10:30 et retrait de 500 a 10:20 (historique 15 min en retard) : deux operations en transit, reportees ensemble (+500)"
etat $D/t51_state.txt 6000 5000
run t51a --live --load-state $D/t51_state.txt --from "2025-10-08 10:00" --to 2025-10-11 --hist-deal "2025-10-08 10:15:00|2025-10-07 20:00:00|1000|2" --acct-op "2025-10-08 10:20:00|500|2"
grep -E "NOTIFICATION.*ARRET|trades  |rc=" $D/t51a/out.txt | head -3
show $D/t51a $LIVE_LOG "SOLDE|ARRET" 3
run t51b --live --load-state $D/t51_state.txt --from "2025-10-08 10:00" --to 2025-10-11 --hist-deal "2025-10-08 10:30:00|2025-10-07 20:00:00|1000|2" --acct-op "2025-10-08 10:20:00|-500|2|900"
grep -E "NOTIFICATION.*ARRET|trades  |rc=" $D/t51b/out.txt | head -3
show $D/t51b $LIVE_LOG "SOLDE|ARRET" 3
echo "### T52 depot de 1000 et frais de 10 faits EA arrete, arrives ensemble dans l'historique : depot reporte une fois, frais dans le resultat"
etat $D/t52_state.txt 5990 5000
run t52 --live --load-state $D/t52_state.txt --from "2025-10-08 10:00" --to 2025-10-11 --hist-deal "2025-10-08 10:15:00|2025-10-07 20:00:00|1000|2" --hist-deal "2025-10-08 10:15:00|2025-10-07 20:00:00|-10|4"
grep -E "NOTIFICATION.*ARRET|trades  |rc=" $D/t52/out.txt | head -3
show $D/t52 $LIVE_LOG "SOLDE|ARRET" 3
echo "### T53 premier demarrage sans historique (archive), Prudent : retrait de 600 dans l'historique 15 min avant le solde, pas de faux arret"
printf 'balance 5000\nnext_ticket 2000\n' > $D/t53_state.txt
run t53 --live --load-state $D/t53_state.txt --from 2025-10-01 --to 2025-10-13 --set InpMaxDDPct=10 --set InpRiskPct=0.25 --hist-deal "2025-10-08 12:00:00|2025-10-08 12:00:00|-600|2" --acct-op "2025-10-08 12:15:00|-600|2|99999999"
grep -E "pic d|NOTIFICATION.*ARRET|trades  |rc=" $D/t53/out.txt | head -3
show $D/t53 $LIVE_LOG "SOLDE|ATTENTION|ARRET" 3
echo "### T54 etat d'une version precedente (sans reference du solde), drawdown de 12,3 % (pic 5700), historique archive, depot dans l'historique 15 min avant le solde : drawdown garde"
printf 'balance 5000\nnext_ticket 2000\ngv %s_peak 5700\ngv %s_since 1759104000\ngv %s_balops 0\n' $K $K $K > $D/t54_state.txt
run t54 --live --load-state $D/t54_state.txt --from 2025-10-01 --to 2025-10-13 --hist-deal "2025-10-08 12:00:00|2025-10-08 12:00:00|1000|2" --acct-op "2025-10-08 12:15:00|1000|2|99999999"
grep -E "pic d|NOTIFICATION.*ARRET|^2025.10.09 00:05.*NOTIFICATION|rc=" $D/t54/out.txt | head -4
show $D/t54 $LIVE_LOG "SOLDE|ARRET" 3
echo "### T55 relais pris pendant un retrait de 1000 en transit (instance active muette depuis 00:04) : drawdown annonce en attente, pas de faux arret"
etat $D/t55_state.txt 5000 5000 "gv ${K}_owner 999" "gv ${K}_beat 1759266240"
run t55 --live --load-state $D/t55_state.txt --from 2025-10-01 --to 2025-10-02 --balance-op "2025-10-01 00:05=-1000" --balance-lag 900
grep -E "NOTIFICATION.*(relais|ARRET)|trades  |rc=" $D/t55/out.txt | head -3
show $D/t55 $LIVE_LOG "VERROU|SOLDE|ARRET" 3
echo "### T56 depot en transit pendant l'arret de securite : la notification ne promet pas la reprise des entrees"
etat $D/t56_state.txt 5000 6000 "gv ${K}_halt 1759190400"
run t56 --live --load-state $D/t56_state.txt --from "2025-10-08 10:00" --to 2025-10-09 --balance-op "2025-10-08 12:00=1000" --balance-lag 900
grep -E "NOTIFICATION.*ecartes|rc=" $D/t56/out.txt | head -2
show $D/t56 $LIVE_LOG "SOLDE" 2
echo "### T57 ecart permanent de -100 (deal annule par le courtier) : 24 h sans entree une seule fois, reference gardee apres un redemarrage"
etat $D/t57_state.txt 4900 5000
run t57a --live --load-state $D/t57_state.txt --from 2025-10-01 --stop-at "2025-10-03 12:00" --save-state $D/t57a/state.txt
grep -E "NOTIFICATION.*(ecartes|ARRET)|rc=" $D/t57a/out.txt | head -3
grep -E "_(ancb|since) " $D/t57a/state.txt
again t57b t57a --live --load-state $D/t57a/state.txt --from "2025-10-03 12:00" --to 2025-10-06
grep -E "pic d|NOTIFICATION.*ecartes|trades  |rc=" $D/t57b/out.txt | head -3
echo "### T58 changement de compte avec une position sans stop (stop refuse par le courtier) : le message la compte"
etat $D/t58_state.txt 5000 5000
run t58 --live --ignore-sltp-on-open --reject-sltp --load-state $D/t58_state.txt --from "2025-10-08 10:00" --stop-at "2025-10-08 14:50" --deinit-reason 6 --deinit-login 7777
grep -E "NOTIFICATION.*(STOP ABSENT|EA arrete)|rc=" $D/t58/out.txt
echo "### T59 instance redevenue active apres une periode passive pendant laquelle un depot est arrive et a ete reporte : pas de double compte"
etat $D/t59_state.txt 6000 5000
GV=(); b=1759907460; for m in $(seq 11 40); do GV+=(--gv-at "2025-10-08 10:$m=${K}_beat=$b"); b=$((b+60)); done
run t59 --live --load-state $D/t59_state.txt --from "2025-10-08 10:00" --to 2025-10-10 --hist-deal "2025-10-08 10:15:00|2025-10-07 20:00:00|1000|2" --gv-at "2025-10-08 10:11=${K}_owner=999" "${GV[@]}" --gv-at "2025-10-08 10:30=${K}_balops=1000" --gv-at "2025-10-08 10:30=${K}_peak=6000"
grep -E "pic d|NOTIFICATION.*(relais|passive|ARRET)|trades  |rc=" $D/t59/out.txt | head -5
show $D/t59 $LIVE_LOG "VERROU|SOLDE|ARRET" 4
echo "### T60 ecart permanent de -100 et operation pendant l'attente de 24 h : reportee avec l'ecart, ni faux arret ni drawdown efface"
echo "a) retrait de 1000 a 16:30 (pic 5000) : pic 3900 attendu, DD 0 %"
etat $D/t60a_state.txt 4900 5000
run t60a --live --load-state $D/t60a_state.txt --from 2025-10-01 --to 2025-10-04 --acct-op "2025-10-01 16:30:00|-1000|2"
grep -E "NOTIFICATION.*(ecartes|ARRET)|^2025.10.02 00:05.*NOTIFICATION|rc=" $D/t60a/out.txt | head -4
show $D/t60a $LIVE_LOG "ATTENTION|ARRET|ENTREE" 5
echo "b) depot de 1000 a 16:30 (pic 5500, DD 10,9 %) : pic 6490 attendu, DD 9,09 %"
etat $D/t60b_state.txt 4900 5500
run t60b --live --load-state $D/t60b_state.txt --from 2025-10-01 --to 2025-10-04 --acct-op "2025-10-01 16:30:00|1000|2"
grep -E "NOTIFICATION.*(depuis 24 h|ARRET)|^2025.10.02 00:05.*NOTIFICATION|rc=" $D/t60b/out.txt | head -3
show $D/t60b $LIVE_LOG "ATTENTION|ARRET" 3
echo "### T61 ecart permanent de -100 : attente de 24 h reprise apres un changement de parametre ou un redemarrage (une seule alerte, decision le 02 a 00:04)"
echo "a) changement de parametre a 18:30"
etat $D/t61_state.txt 4900 5000
run t61a --live --load-state $D/t61_state.txt --from 2025-10-01 --to 2025-10-04 --reinit-at "2025-10-01 18:30|5|InpNotify=true"
grep -E "reinit at|NOTIFICATION.*ecartes|rc=" $D/t61a/out.txt | head -4
show $D/t61a $LIVE_LOG "ATTENTION|ENTREE" 5
echo "b) EA arrete a 00:09 (avant l'alerte des 10 min), relance a 00:30 : observation gardee"
run t61b --live --load-state $D/t61_state.txt --from 2025-10-01 --stop-at "2025-10-01 00:09" --save-state $D/t61b/state.txt
grep -E "_gap[tvn] " $D/t61b/state.txt
again t61c t61b --live --load-state $D/t61b/state.txt --from "2025-10-01 00:30" --to 2025-10-04
grep -E "NOTIFICATION.*ecartes|rc=" $D/t61c/out.txt | head -3
show $D/t61c $LIVE_LOG "ATTENTION|ENTREE" 5
echo "### T62 reference du solde prise dans la seconde de l'entree : entree du jour refusee, pas d'ecart parasite (commission hors de la somme)"
echo "a) fin d'un ecart de 24 h a 14:45:00"
etat $D/t62_state.txt 4900 5000
run t62a --live --load-state $D/t62_state.txt --from "2025-10-01 14:45" --to 2025-10-06
grep -E "NOTIFICATION.*ecartes|rc=" $D/t62a/out.txt | head -4
show $D/t62a $LIVE_LOG "ATTENTION|REFUS|ENTREE" 6
echo "b) premier demarrage a 14:45:00 (compte connecte a l'heure d'entree)"
run t62b --live --from "2025-10-08 14:30" --login-from "2025-10-08 14:45" --to 2025-10-11
grep -E "pic d|NOTIFICATION.*ecartes|rc=" $D/t62b/out.txt | head -3
show $D/t62b $LIVE_LOG "ATTENTION|REFUS|ENTREE" 5
echo "### T63 changement de parametre a 15:00:16 avec une position sans stop (stop refuse) : sortie d'urgence a la cotation qui franchit le stop voulu (15:00:22)"
run t63a --live --ignore-sltp-on-open --reject-sltp --fine-ticks 15 --load-state $D/t38_state.txt --from "2011-11-30 10:00" --to "2011-11-30 16:00" --reinit-at "2011-11-30 15:00:16|5|InpNotify=true"
grep -E "reinit at|final balance|NOTIFICATION.*fermee par l'EA|rc=" $D/t63a/out.txt
echo "puis changement de compte a 15:00:19 : le message compte la position sans stop"
run t63b --live --ignore-sltp-on-open --reject-sltp --fine-ticks 15 --load-state $D/t38_state.txt --from "2011-11-30 10:00" --reinit-at "2011-11-30 15:00:16|5|InpNotify=true" --stop-at "2011-11-30 15:00:19" --deinit-reason 6 --deinit-login 7777
grep -E "NOTIFICATION.*EA arrete|rc=" $D/t63b/out.txt
echo "### T64 redemarrage dans la minute d'entree apres une entree deja fermee (sortie d'urgence a 15:00:22) : pas de seconde entree"
run t64a --live --ignore-sltp-on-open --reject-sltp --fine-ticks 15 --load-state $D/t38_state.txt --from "2011-11-30 10:00" --stop-at "2011-11-30 15:00:39" --save-state $D/t64a/state.txt
grep -E "NOTIFICATION.*fermee par l'EA|state saved|rc=" $D/t64a/out.txt
again t64b t64a --live --reject-sltp --fine-ticks 15 --load-state $D/t64a/state.txt --from "2011-11-30 15:00:40" --to "2011-11-30 16:00"
grep -E "entree du jour deja faite|final balance|rc=" $D/t64b/out.txt
echo "entrees au journal :"; grep -c "ENTREE" $D/t64b/$LIVE_LOG
echo "### Bilan des runs : code retour et messages ASan/UBSan de chaque run"
cat $B
echo "runs : $(wc -l < $B) ; codes retour non nuls : $(grep -v ' rc=0 ' $B | cut -d' ' -f1 | tr '\n' ' '); messages ASan/UBSan : $(awk -F'asan_ubsan=' '{s += $2} END {print s + 0}' $B)"
echo FIN
