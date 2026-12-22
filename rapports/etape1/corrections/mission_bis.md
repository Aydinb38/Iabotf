# Mission « bis » — causalité, témoin, stabilité, reproductibilité : restes de la vague 1 et réunion des branches

Espace de travail : `/tmp/claude-0/s/414212951476/scratchpad/wt/bis` (branche `corr/bis`), créé après la réunion des six branches
de la vague 1. Essais jetables : `/tmp/claude-0/s/414212951476/scratchpad/corrections/essais/bis/`.
Lis d'abord `rapports/etape1/corrections/CONSIGNES.md`, puis ce fichier, puis les rubriques « à faire ailleurs » des rapports
`rapports/etape1/corrections/{compteur,boucles,interdits,scelle,pieces,moteur}.md`.

Trois autres équipes travaillent en même temps, chacune dans ses fichiers : « portes » (`outils/porte.py`,
`outils/verdict_final.py`, `outils/verifier_livraison.py`, `outils/verif_mt5.py`, `outils/empreintes.py`, `outils/mt5/tester.sh`,
pièges G), « ter » (`outils/boucle.py`, `outils/essais.py`, `outils/comparer.py`, `outils/stats.py`, `outils/score.py`,
`outils/qualite_donnees.py`, pièges A, B et F) et l'équipe du banc de l'étape 2 (`labo/banc/`, `labo/mesures/`). Ne touche pas à
leurs fichiers ni à leurs familles de pièges. La branche « silence » est déjà réunie dans ta base.

## Tes fichiers
`outils/causalite.py`, `outils/temoin.py`, `outils/stabilite.py`, `outils/reproduire.py`, `outils/rejouer_ticks.py` (points 3 et 11
seulement), `labo/marche.py` (textes d'explication et, si c'est indispensable, une petite fonction d'accès ; aucun calcul existant
ne change), `labo/moteur.py` (point 12 seulement : un contrôle d'entrée, aucun calcul ne change), `outils/scelle.py` (point 3
seulement : la clé de compte des regards), `rapports/.gitignore` (à créer), `outils/tests_pieges.py` (pièges des familles D et I,
et le piège K ou E du point 3 s'il en faut un), et ton rapport `rapports/etape1/corrections/bis.md`.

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

7. **Témoin et pertes rares** (note du correcteur « compteur ») : vérifie par un essai que le témoin au hasard couvre le cas d'une
   stratégie dont les pertes sont trop rares pour figurer dans les journées jugées ; si ce n'est pas le cas, propose la correction
   la plus simple dans `outils/temoin.py`, avec son piège.

9. **Témoin (`outils/temoin.py`), note de l'équipe « silence ».** Le rapport donne aussi le nombre d'ordres exécutés des
   témoins ; `trades_moyens` ne se compare plus au nombre d'ordres de la stratégie (des ordres simultanés sont réunis en un
   trade). Vérifie par un essai, corrige si c'est fondé.

11. **Colonne `silence` dans les listes refaites par les juges (reste sans propriétaire relevé au contrôle des remarques).**
    Depuis la réunion de « silence », `moteur.vers_table(..., sec=marche["sec"])` marque les ordres piégés par un arrêt imprévu
    de la source, et le juge des interdits ne tolère une position gardée d'une séance à l'autre que si elle est marquée. Toute
    liste REFAITE par un juge (témoin au hasard, causalité `juger_champion`, stabilité, rejeu) doit donc porter la marque,
    sinon un champion honnête qui a un seul ordre marqué est refusé partout. Cherche tous les appels à `vers_table` et à
    `table_au_tick` dans tes fichiers, passe les secondes cotées, et écris le piège (un champion honnête avec un ordre piégé
    passe le témoin, la causalité et la stabilité ; le même sans la marque est refusé par les interdits).
12. **Marché aux coûts illisibles (doute relevé au contrôle des remarques, M13 et P7).** Une colonne `gliss` (ou `demi`,
    `agitation`) remplie de valeurs vides (NaN) ou infinies est acceptée sans erreur par le moteur rapide. Ajoute un contrôle
    d'entrée (erreur claire) là où le moteur reçoit le marché, sans changer aucun calcul ; piège en famille D ou C (dis à
    l'équipe concernée si c'est C). Le calibrage du moteur sera relancé par le chef de projet après la réunion.
13. **Regards sans empreinte (doute A09).** Cinq lectures de la zone de contrôle sur cinq indices avec la même étape et le même
    motif, sans empreinte de candidat, ne comptent qu'un regard. Un regard sans empreinte compte au moins un regard par indice
    et par jour : corrige la clé du compte dans `outils/scelle.py` (fonction du compte des regards seulement) et écris le piège.

14. **Stabilité et spread large (question posée par l'équipe « silence » sur SPN35).** Le juge des interdits refuse une liste
    dont la médiane des spreads déclarés dépasse 10 pb du prix (ou trop d'ordres au-dessus de 20 pb). Sur un indice au spread
    large (SPN35 : médiane 7,2 pb), la liste « frais × 1,5 » de la stabilité peut donc être refusée par ce juge alors que la
    stratégie est honnête. Vérifie par un essai sur un marché fabriqué au spread de 7 pb ce que rend `outils/stabilite.py` dans
    ce cas, et écris-le dans ton rapport (verdict, raison affichée). Ne change aucun seuil : c'est le chef de projet qui
    décidera, avec ton chiffre.

Précisions : pour la famille D, pars de ce que l'équipe « silence » a déjà réparé dans ta base (constante `FIN_JUGEE`, pièges
D8 et D17 à D19, fonction `_ordres_des_temoins`) : ne le refais pas. Les points 4, 5, 6, 8 et 10 de l'ancienne numérotation sont
passés à l'équipe « ter ».

## Limites
- Chaque point a son piège, qui RATE sur le code d'avant. Familles à garder entièrement attrapées : D et I (lourdes : derrière
  ton verrou, en arrière-plan).
- Rien d'autre ne change dans les juges. Ce qui concerne les portes, le verdict ou la livraison : « à faire ailleurs ».
