# Mission « compteur » (1re partie) : score, statistiques, comparaison, compteur d'essais

Espace de travail : `/tmp/claude-0/s/414212951476/scratchpad/wt/compteur` (branche `corr/compteur`). Ton nom : `compteur`.
Fichiers à toi : `outils/stats.py`, `outils/score.py`, `outils/comparer.py`, `outils/essais.py`, `labo/mesures/niveau_prudent.py`.
Pièges : familles A (`pieges_score`) et B (`pieges_stats`). Rapport : `rapports/etape1/corrections/compteur.md`.
Un second correcteur (« boucles ») passera après toi dans le même espace pour `outils/boucle.py` : n'y touche pas, mais écris
dans ton rapport tout ce que `boucle.py` doit appeler ou changer à cause de tes corrections.

Remarques à traiter (lis-les dans les rapports ; le même défaut porte parfois plusieurs numéros) :
1. **A01 = T101 = T201** (bloquant). Nombre de variantes d'une comparaison = TOUTES les variantes inscrites dans l'étape (genres
   « variantes » et « score », empreintes distinctes) depuis le dernier champion couronné de l'étape (ou le début de l'étape), sans
   remise à zéro par une comparaison perdue. Le total des essais (Deflated Sharpe) compte toutes les comparaisons (mise en garde n° 1
   de `machine_contre_verification.md`). Pièges : un banc de 200 puis 1000 variantes de bruit, un mauvais candidat puis le meilleur ;
   dix présentations successives.
2. **T102** (bloquant). Départage (« à score égal, le plus de trades gagnants par jour ») : il ne doit plus pouvoir faire monter le
   score par chance. Règle à mettre en place : le départage n'est accordé que si (a) la comparaison des scores est indéterminée,
   (b) le nombre de trades gagnants par jour du candidat est plus grand de façon significative (même test apparié, mêmes seuils,
   Šidák et rang compris), (c) le score du candidat n'est pas sous le score OFFICIEL du champion ; et (d) après un départage, le
   score officiel du champion reste celui de la référence : `comparer` rend ce score officiel (champ distinct du score mesuré de
   la table) pour que la boucle, la porte et le tableau de bord l'utilisent. Piège : 40 tours de bruit avec des gagnants en plus.
3. **T114 + T202** (bloquant), à traiter ensemble. (i) Quand le seuil exigé est hors de portée du bootstrap, décider avec une valeur p
   calculable et prudente, et le dire dans le résultat. (ii) Le Student par blocs est trop favorable pour un scalpeur (petits gains,
   rares grosses pertes, journées liées) : applique la correction essayée par le relecteur (blocs plus longs + correction d'asymétrie
   de Hall) ou mieux, et MESURE le taux de faux progrès sur les six lois du tableau de T202 (normale, journées liées, Student 3,
   scalpeurs 90, 95 et 98 %) à n = 60, 150, 300 : il doit rester sous le niveau annoncé (ou alors abaisse le niveau annoncé et écris-le).
   Mesure aussi la puissance (un vrai écart de Sharpe annuel 2 et 4). Corrige l'en-tête et dis ce que D039 doit devenir.
4. **A05 = T103**. Période donnée en liste de paires : refuser tout jour ouvrable manquant entre la première et la dernière journée,
   quelle que soit la forme ; refuser tout ordre hors des paires. Piège A27 avec des paires.
5. **S14** (non corrigée). `score.calculer` et `comparer.comparer` passent la période ET les dates des ordres au gardien
   (`outils/scelle.py`) : zone scellée verrouillée → REJET avec raison (sans planter) ; zone de contrôle → REJET sauf regard déclaré
   (ajoute un paramètre `regard_controle=(étape, motif)` transmis au gardien). Piège : ordres datés en zone scellée et en zone de contrôle.
6. **S01** : `frais_frac` obligatoire (colonne absente ou mal nommée → REJET). **S02** : lignes d'ordres identiques répétées → REJET.
   **T109** : deux ordres bout à bout de même sens (sortie de l'un = entrée du suivant à la même seconde) comptent pour un seul trade.
7. **S12** : la borne basse couvre mal à peu de journées (60 à 140) pour un scalpeur à pertes rares et journées liées. Ajoute ces cas à
   la mesure (`labo/mesures/niveau_prudent.py`), et règle le défaut par la voie la plus simple et prouvée (par exemple un nombre minimal
   de journées plus grand pour annoncer un score, ou un niveau plus sévère sous un certain nombre de journées). **T207** : le rapport
   `rapports/etape1/niveau_prudent.json` porte l'empreinte de `stats.py` ; retiens le niveau dont le taux + 2 erreurs de mesure reste
   sous 5 % ; relance la mesure (elle doit rester courte : quelques minutes, un seul cœur) et enregistre le rapport.
8. **S23** (restes) : `sharpe` d'une série constante, `sharpe_deflate(n_essais=None)`, texte dans `sl_initial` / `sl_final`, journal des
   essais abîmé : refus propre avec raison, jamais de plantage ni de valeur absurde.
9. **N03** (partie compteur) : `essais.noter` et `enregistrer_comparaison` refusent une étape hors de 1 à 11.
10. **S15** : expose dans `essais.py` de quoi connaître le nombre de variantes d'une étape (pour le témoin et la porte, corrigés par d'autres).
11. Limite signalée (statistiques 1, fin) : l'exposition est rapportée au capital du début de journée ; vérifie par un essai si, après une
    perte dans la journée, le levier réel peut dépasser 20 sans REJET ; corrige si c'est le cas.
Ne traite PAS : interdits.py (A02, A07, T104, T113 : autre correcteur), boucle.py, temoin.py, stabilite.py, portes.
