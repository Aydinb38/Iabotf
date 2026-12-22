# Mission « bis » — points laissés « à faire ailleurs » par la vague 1 (hors portes)

Espace de travail : `/tmp/claude-0/s/414212951476/scratchpad/wt/bis` (branche `corr/bis`), créé après la réunion des six branches
de la vague 1. Essais jetables : `/tmp/claude-0/s/414212951476/scratchpad/corrections/essais/bis/`.
Lis d'abord `rapports/etape1/corrections/CONSIGNES.md`, puis ce fichier, puis les rubriques « à faire ailleurs » des rapports
`rapports/etape1/corrections/{compteur,boucles,interdits,scelle,pieces,moteur}.md`.

Deux autres équipes travaillent en même temps : « portes » (`outils/porte.py`, `outils/verdict_final.py`,
`outils/verifier_livraison.py`, `outils/verif_mt5.py`, `outils/empreintes.py`, pièges G) et « silence » (`outils/interdits.py`,
`labo/moteur.py::vers_table`, comparaison des listes dans `outils/rejouer_ticks.py`, pièges J et quelques pièges D). Ne touche pas à
leurs fichiers ni à leurs familles de pièges ; dans `outils/rejouer_ticks.py`, ne modifie que le passage du regard de contrôle (point 3).

## Tes fichiers
`outils/causalite.py`, `labo/marche.py` (textes d'explication et, si c'est indispensable, une petite fonction d'accès ; aucun calcul
existant ne change), `outils/reproduire.py`, `outils/temoin.py`, `outils/stabilite.py`, `outils/rejouer_ticks.py` (point 3 seulement),
`outils/boucle.py`, `outils/score.py` (commande et notice seulement), `labo/banc/jeu.py`, `outils/qualite_donnees.py`,
`rapports/.gitignore` (à créer), `outils/tests_pieges.py` (pièges des familles A, D, F et I liés à tes points), et ton rapport
`rapports/etape1/corrections/bis.md`.

## Points à traiter

0. **D'abord : remettre d'aplomb les familles D et I sur le code réuni.** Les branches ont été écrites séparément puis
   réunies ; leurs pièges ne s'accordent plus tous avec les juges des autres. Constaté sur la base réunie : la famille I
   s'arrête dès le premier piège (`_i_temoin`, `KeyError: 'memes_ordres_que_le_champion'` : le témoin refuse la liste avant de
   la comparer) ; la famille D doit être relancée (les pièges de « pièces » et ceux de « silence » s'y rencontrent pour la
   première fois). Causes déjà rencontrées dans les autres familles, réparées dans le PIÈGE et jamais dans le juge : le score
   exige 100 journées (`score.JOURS_MIN`), les listes d'ordres doivent porter `sl_final`, `motif`, `cout_spread_frac` et
   `frais_frac`, des lignes identiques sont refusées (« ordres répétés »), l'exposition se juge sur le capital restant du
   jour, la zone scellée ne s'ouvre que par `ouvrir_scelle(..., enregistrer=True)` avec 120 journées, les blocs du rejeu au
   tick ont changé de clés (`_fin_de_bloc`). Aucun seuil d'un juge ne bouge pour faire passer un piège : c'est la donnée
   fabriquée du piège qui s'adapte, et le piège doit continuer de rater quand on remet le défaut qu'il garde (vérifie-le pour
   chaque piège retouché). Enregistre dès que D et I sont de nouveau entières, avant les autres points.

1. **N104, défauts V1 et V2 du contre-vérificateur du moteur (IMPORTANT).** Le marché rendu par `labo.marche.charger` contient
   l'horaire habituel de chaque journée (`hab_jour`, `hab_fin`), calculé à partir des dix journées qui la précèdent. La ligne de la
   journée en cours est connue la veille : elle est lisible. Mais les lignes des journées **suivantes** dépendent de journées à
   venir : un générateur qui les lit lit le futur (preuve du contre-vérificateur : 7 % d'ordres piégés parmi ceux qu'un `hab_fin`
   futur signale, contre 0,6 % ailleurs, et le juge de causalité répond « causal »). À faire dans `outils/causalite.py` : dans les
   copies modifiées et dans les copies tronquées, changer ou retirer les lignes de `hab_jour` et `hab_fin` des journées
   postérieures à celle de la coupe, pour qu'un générateur qui les lit soit pris ; accepter ces deux clés dans la liste des clés
   connues (sinon tout marché du laboratoire est refusé : défaut V2) ; écrire dans `labo/marche.py` que seule la ligne de la
   journée en cours est lisible par une stratégie. Piège : un générateur qui lit `hab_fin` du lendemain est déclaré non causal
   (il RATE sur l'ancien code) ; un générateur honnête qui passe par `marche.limites` reste causal.

2. **Reproductibilité (`outils/reproduire.py`).** Pendant la relance, mettre aussi hors d'atteinte les copies des champions
   gardées par la boucle (`rapports/boucles/champions/`) ; quand la liste d'origine manque, utiliser la copie du champion
   (`etat.json` peut donner ce chemin). Créer `rapports/.gitignore` avec `.hors_d_atteinte/`.

3. **Regards sur la zone de contrôle.** `outils/rejouer_ticks.py`, `outils/temoin.py` et `outils/stabilite.py` passent l'empreinte
   du candidat comme troisième élément du regard (`regard_controle = (étape, motif, empreinte)`, voir `scelle.md`), et le motif
   commence par « champion <12 premiers caractères de l'empreinte de sa liste> » (voir `pieces.md`) : deux champions jugés le même
   jour comptent pour deux regards, le même champion rejugé par un autre juge n'en ajoute pas.

4. **Gardien.** `labo/banc/jeu.py` passe `indice=sym` à `scelle.verifier` ; `outils/qualite_donnees.py` lit les cartes des mois
   par `acces.meta_mois` (carte réduite pour les mois scellés ou de contrôle).

5. **Machine à boucles (`outils/boucle.py`).** Verrouiller les écritures du journal et de l'état (deux processus en même temps ne
   doivent ni coller deux lignes ni s'effacer) ; le retour en arrière de `cmd_fermer` ne doit pas effacer une ligne du compteur
   des essais écrite au même moment par un autre processus. Un piège à plusieurs processus, comme B21.

6. **Score (`outils/score.py`, commande).** La commande appelle `essais.etape_du_tour` avant de calculer (l'étape d'un essai est
   celle du tour ouvert) ; la notice dit quelles colonnes sont obligatoires (si l'équipe « silence » ne l'a pas déjà écrit dans
   ta base : ne duplique pas).

7. **Témoin et pertes rares** (note du correcteur « compteur ») : vérifie par un essai que le témoin au hasard couvre le cas d'une
   stratégie dont les pertes sont trop rares pour figurer dans les journées jugées ; si ce n'est pas le cas, propose la correction
   la plus simple dans `outils/temoin.py`, avec son piège.

8. **Levier par indice (décision D065, écrit par le chef de projet : à relire et à piéger).** `score.levier_du_compte(indice)`
   et `score.levier_de_taille(indice)` lisent `levier_retenu` dans `labo/config/indices_fusion.json` (20 pour les neuf
   grands indices, 10 pour HK50, NETH25, CA60, E35, CHINAH). Relis ces deux fonctions, ajoute à la commande
   `outils/score.py` une option `--indice` (le levier du juge devient celui de l'indice) et écris le piège en famille A :
   les 14 indices et les symboles du laboratoire rendent la bonne valeur ; un indice inconnu, un levier absent, en texte,
   en booléen, nul ou au-dessus de 20 est une erreur ; une liste d'un petit indice exposée à 15 fois le capital est refusée
   avec `levier_max=score.levier_du_compte("HK50")` et acceptée sur NAS100.
9. **Témoin (`outils/temoin.py`), note de l'équipe « silence ».** Le rapport donne aussi le nombre d'ordres exécutés des
   témoins ; `trades_moyens` ne se compare plus au nombre d'ordres de la stratégie (des ordres simultanés sont réunis en un
   trade). Vérifie par un essai, corrige si c'est fondé.
10. **Machine à boucles, note du réparateur « pièces ».** `boucle.compte_essais` compte encore la relance, un autre jour, d'un
    regard déjà inscrit sur la zone de contrôle : un même jugement refait ne doit pas compter un regard de plus.

Précisions : le point 4 est à moitié fait (`labo/banc/jeu.py` passe déjà `indice=sym`, reste `outils/qualite_donnees.py`).
Pour la famille D, pars de ce que l'équipe « silence » a déjà réparé dans ta base (constante `FIN_JUGEE`, pièges D8 et D17 à
D19, fonction `_ordres_des_temoins`) : ne le refais pas.

## Limites
- Chaque point a son piège, qui RATE sur le code d'avant. Familles à garder entièrement attrapées : D, F, I (lourdes : derrière
  le verrou, en arrière-plan), A et B si tu touches à `outils/score.py`.
- Rien d'autre ne change dans les juges. Ce qui concerne les portes, le verdict ou la livraison : « à faire ailleurs ».
