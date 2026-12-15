#!/bin/bash
# Profils .set de l'EA IABot_Scalper v2.03 (sets/) charges dans l'emulateur MQL5 du projet (version ASan + UBSan),
# en mode testeur, octobre 2025. Verifie : nombre de parametres lus, code retour, messages ASan/UBSan, reglages de
# risque annonces par l'EA, trades (dans les trois profils : memes heures, meme sens, memes prix, stop, tp, R et
# motif de sortie, volumes affiches ; profil Standard identique octet pour octet a un run sans aucun parametre,
# donc aux defauts de l'EA).
# Prerequis, dans le dossier de travail $S : par_eurusd.csv et emu_v203/emu_san (voir scenarios_v203.sh).
# Usage, depuis le dossier IABot_Scalper : S=/chemin/de/travail bash reports/fumee/profils_set_v203.sh > profils_set_v203.txt
set -u
S=${S:?definir S (dossier de travail)}
R=$(cd "$(dirname "$0")/../.." && pwd)
D=$S/sets203
E=$S/emu_v203/emu_san
P="Prudent Standard Dynamique"
rm -rf $D/Defauts; mkdir -p $D/Defauts
$E --data $S/par_eurusd.csv --symbol EURUSD --deposit 5000 --leverage 30 --from 2025-10-01 --to 2025-11-01 \
   --files-dir $D/Defauts --trades $D/Defauts/trades.csv > $D/Defauts/out.txt 2>&1
rc=$?
echo "### Defauts : aucun parametre passe ; rc=$rc ; messages ASan/UBSan : $(grep -cE 'ERROR: (Address|Leak)Sanitizer|runtime error' $D/Defauts/out.txt)"
grep -E "pret sur|^trades  |^profit factor|^final balance|rejected" $D/Defauts/out.txt
for p in $P; do
  rm -rf $D/$p; mkdir -p $D/$p
  mapfile -d '' A < <(python3 -I $R/outils/set_vers_args.py $R/sets/IABot_Scalper_$p.set 2> $D/$p/nparams.txt)
  $E --data $S/par_eurusd.csv --symbol EURUSD --deposit 5000 --leverage 30 --from 2025-10-01 --to 2025-11-01 \
     --files-dir $D/$p --trades $D/$p/trades.csv "${A[@]}" > $D/$p/out.txt 2>&1
  rc=$?
  echo "### $p : $(cat $D/$p/nparams.txt) lus dans sets/IABot_Scalper_$p.set ; rc=$rc ; messages ASan/UBSan : $(grep -cE 'ERROR: (Address|Leak)Sanitizer|runtime error' $D/$p/out.txt)"
  grep -E "pret sur|^trades  |^profit factor|^final balance|rejected" $D/$p/out.txt
done
C=2-4,6-9,12,13
echo "### Comparaison des trades (colonnes $(head -1 $D/Standard/trades.csv | cut -d, -f$C))"
ref=$(cut -d, -f$C $D/Standard/trades.csv | md5sum)
for p in $P; do
  n=$(($(wc -l < $D/$p/trades.csv) - 1))
  if [ $p = Standard ]; then r="(reference de la comparaison)"
  elif [ "$(cut -d, -f$C $D/$p/trades.csv | md5sum)" = "$ref" ]; then r="identiques a ceux de Standard"
  else r="DIFFERENTS de ceux de Standard"; fi
  echo "$p : $n trades ; heures, sens, prix, stop, tp, R et motif de sortie $r ; volumes : $(tail -n +2 $D/$p/trades.csv | cut -d, -f5 | sort -n | uniq -c | awk '{printf "%s x %s, ", $1, $2}' | sed 's/, $//')"
done
if cmp -s $D/Standard/trades.csv $D/Defauts/trades.csv; then
  echo "Standard : trades identiques octet pour octet a ceux du run sans parametre (defauts de l'EA)"
else
  echo "Standard : trades DIFFERENTS de ceux du run sans parametre"
fi
echo FIN
