# Mission « pieces » : les juges liés au champion (témoin au hasard, causalité, stabilité, reproductibilité)

Espace de travail : `/tmp/claude-0/s/414212951476/scratchpad/wt/pieces` (branche `corr/pieces`). Ton nom : `pieces`.
Fichiers à toi : `outils/temoin.py`, `outils/causalite.py`, `outils/stabilite.py`, `outils/reproduire.py`.
Pièges : famille I (`pieges_pieces`, nouvelle : remplis la fonction déjà créée) ; dans les familles D et G, retouche seulement les pièges
qui appellent tes quatre juges et qui cassent (D6 à D19, G12 à G14). Rapport : `rapports/etape1/corrections/pieces.md`.
Principe : chacun de ces juges reçoit la liste d'ordres du champion (table), son fichier de décisions (.npz, format de
`outils/rejouer_ticks.lire_decisions`) et, pour la causalité, son générateur ; il doit PROUVER lui-même que ces entrées vont ensemble,
puis juger. Son rapport porte les empreintes de toutes ses entrées, la graine, les juges actuels, et tout ce qu'il faut pour que la
porte puisse le RELANCER par une fonction (`juger_fichiers(...)`, déterministe) et retrouver exactement le même verdict.

Remarques à traiter :
1. **T105 = T203** (bloquant) — témoin : rejouer les décisions dans le moteur (mois par mois) et exiger la liste d'ordres de la stratégie
   (`rejouer_ticks.meme_liste`) ; un fichier de décisions gonflé (décisions non exécutées) ou faussé (faux objectif) → refus. Le rapport
   porte `sha256_decisions` et `sha256_champion`.
2. **S15** — témoin et essais multiples : la meilleure de N stratégies au hasard ne doit plus « battre le hasard » plus souvent que le
   niveau annoncé. Le juge reçoit le nombre de variantes de l'étape (argument ; la commande le lit dans le compteur `outils/essais.py`)
   et corrige son seuil (Šidák). Quand le seuil corrigé est hors de portée du nombre de tirages, décide prudemment (aucun tirage ne fait
   mieux ET une valeur p calculable passe le seuil) ; mesure le taux d'erreur pour N = 1, 20, 50, 100.
3. **T205** — les témoins sont tirés par le juge, avec une graine écrite dans le rapport : aucune voie ne doit permettre de juger des
   tirages lus dans un fichier écrit avant (supprime ou borne `--sans-marche` : dis ce qui reste et pourquoi).
4. **N101** (bloquant) — causalité liée au champion : le juge relance le générateur sur des journées de séance entières réparties sur
   TOUTE la période du champion (fenêtres tirées avec une graine ; un « élan » de jours de marché avant chaque fenêtre, déclaré par le
   générateur) et exige que chaque ordre du champion pris dans ces fenêtres ait sa décision (instant, sens, objectif, stop) dans la
   sortie du générateur ; au moins 50 coupes au total ; période = celle du champion. Piège : bon générateur, liste d'un autre.
5. **N102** — contrôle inverse : après une coupe, la sortie du générateur DOIT changer dans la plupart des essais où le marché a été
   modifié ; si elle ne change jamais → refus (« le générateur ne lit pas le marché donné » : mémoire, relecture par `marche.charger`).
   Retire `debut` et `fin` des copies modifiées. **N103 = M03** — liste blanche des clés du marché donné au générateur ; toute clé inconnue
   ou donnée rangée autrement qu'en colonnes par seconde → refus.
6. **T110 = A03 (a3) = S10** — stabilité : le juge reçoit des listes d'ordres (champion sur la recherche, champion sur la zone de
   contrôle, voisins), calcule lui-même les gains par `outils/score.py`, vérifie les dates (blocs dans l'ordre du temps, contrôle dans
   la zone de contrôle et après la recherche), et durcit le contrôle selon le nombre de regards déjà faits (Šidák). Pièges : liste
   mélangée, contrôle recopié de la recherche, avantage éteint sur le dernier tiers.
7. **T111 = T204 = A19** — réglages et voisins : `_constantes` limité à une liste fermée de noms figée dans le juge (graine, version) ;
   un texte qui se lit comme un nombre et une clé « _nom » contenant un nombre comptent comme réglages ; réglage nul : écart absolu
   minimal ; borne déclarée : raison écrite exigée ; un voisin dont l'empreinte de table est celle du champion est refusé (**T107**).
8. **A03** — reproductibilité : pendant la relance, le fichier enregistré et toute copie de la table du champion (archive des tables
   couronnées) sont mis hors d'atteinte, puis remis ; une commande qui lit ou copie le fichier attendu échoue donc.
9. **Mémoire** : témoin et causalité travaillent mois par mois (ou fenêtre par fenêtre) ; cinq ans d'un indice ne se chargent jamais
   d'un seul bloc. Le résultat doit être identique au calcul d'un seul tenant sur une période courte (piège).
10. **S23** (restes) : réglage du champion en texte, voisin qui n'est pas un dictionnaire, pièces mal formées → refus propre, pas de plantage.
Les juges gardent une commande (`python3 outils/<juge>.py ... --sortie`) ; documente ses options dans l'en-tête de chaque fichier.
