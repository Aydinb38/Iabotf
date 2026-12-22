# Mission M3a — tours, réserve, couverture, marche, plan des tours

À relire par le chef de projet au moment du lancement (rapports de M0, M1, M2 et du banc B2b, juges gelés).
Elle part quand M1, M2 et le banc B2b sont réunis et que les juges sont gelés, **en même temps que M3b**, avec laquelle elle
n'échange que par les formats de `occ_formats.py` et par les commandes nommées ici. La batterie complète et les répétitions
de la porte viendront après vous deux (mission M3c).
Espace : `/tmp/claude-0/s/414212951476/scratchpad/wt/occ_m3a`, branche `etape3/m3a`. Verrou : celui du texte qui t'a lancé.

## À lire d'abord

`rapports/etape3/preparation/missions/CONSIGNES.md` ; `rapports/etape3/preparation/conception_labo.md` en entier (ta
mission : « M3a » ; sections 5.4, 6.1 à 6.4, 6.6 et 8) ; les fiches de mission `m1.md` et `m2.md` (leurs « définitions »
priment sur le plan) ; les rapports de M0, M1 et M2 et leur code (`occ_formats.py`, `occ_fabrique.py`, `occ_bac.py`,
`occ_cache.py`, `occ_issues.py`, `occ_mesures.py`, `occ_critere.py`, `occ_bruit.py`, `occ_regles.py`, les deux bots) ;
`outils/boucle.py` en entier, `outils/comparer.py`, `outils/essais.py`, `outils/score.py`, `outils/causalite.py` et
`outils/temoin.py` (leurs minimums de décisions) ; `labo/banc/tour_etape2.py` et le rapport du banc B2b (la mécanique d'un
tour qui survit aux coupures) ; `docs/recherche/catalogue_etape3.json` et, s'ils existent, le rapport de M2b et
`m2b_traduction.json` ; les décisions D109, D110, D114, D119, D120, D129 à D131, D133, D135 à D139, D141, D142.

## Tes fichiers

`labo/experiences/occasions/occ_tour.py`, `occ_reserve.py`, `occ_couverture.py`, `occ_marche.py`, `occ_essais_tours.py` (ta
batterie) et ton rapport `rapports/etape3/preparation/construction/m3a.md`.
**Tu n'écris pas `rapports/etape3/plan_des_tours.json`** : le vrai plan a besoin de l'indice du robot (porte 2) et de la
traduction du catalogue (M2b). Le chef de projet l'écrira ensuite, avec ta commande `--plan`, que tu prouves ici sur un cas
fabriqué.

## Le bac à sable

Tous tes essais tournent dans la **copie provisoire du projet** de M2 (`occ_bac.py` : un dépôt git à elle, avec `docs/` en
entier sauf les registres d'empreintes, que le gel de la copie refait ; tu ne modifies pas ce fichier) : données fabriquées par M0 aux vraies dates, compteur d'essais, journal des boucles
et `rapports/` de la copie. Les juges y lancent le bot dans des processus
neufs. Rien n'est écrit dans le vrai dépôt, et un essai le montre.

## Ce que tu livres

1. **`occ_tour.py`** (6.1, 6.3) : un tour du début à la fin — pari écrit, ouverture par la machine à boucles, **tri rapide**,
   grilles inscrites, mesures sur l'amorce, bruit, **liste désignée par la règle écrite** (signal admis, sinon liste du pari),
   contrôle « jugeable » sans aucun gain, liste produite par le bot sur la fenêtre jugée, comparaison par le juge, fermeture,
   rapport du tour, et, à la fermeture, **le résultat et la leçon de chaque hypothèse écrits dans `docs/IDEES.md`**.
   - L'ordre est imposé par M1 : tour ouvert → grille écrite et inscrite par `inscrire_la_grille` (fonction de M1, que tu
     appelles) → mesure. `occ_mesures` refuse autrement. Tu lui passes aussi `p_connues` (`{(alias, indice): p_ecart_corrigee}` des
     autres vrais signaux déjà mesurés, jamais la mesure jugée : m1, livrable 4), `taux` et `generable`, et, pour un masque
     de bruit, ses journées de départ (m1, définition 9) : l'état
     écrit dans un fichier de mesure est celui du jour de la mesure, et ce fichier n'est plus jamais récrit. **L'état qui
     vit est dans la réserve et la couverture.**
   - C'est ici que la règle de M2 rencontre la mesure de M1 (D135) : `occ_tour.py` donne à `occ_mesures` la fonction
     `masque(seuils)` faite avec l'évaluation de `occ_regles` sur les colonnes du cache, le `jouable` de la tranche pour les
     seuils de rareté, et `admis` (les masques des signaux déjà admis) pour le recouvrement.
   - **Tri rapide** (section 8), avant d'inscrire une grille, sans aucune issue, sur trois mois d'amorce tirés avec une
     graine écrite : jamais vrai, toujours vrai, trop rare, doublon, et la règle des 20 %
     (`occ_regles.condition_de_prix_utile`). **Trop rare** : le compte des trois mois, ramené à la durée de l'amorce, est
     sous la moitié du minimum d'occasions du critère de M1. **Doublon** : la part du critère (m1, définition 14 : situations de même sens à 300 s
     près) dépasse 80 % avec un signal admis ; avec un signal placé avant lui dans le tour, il n'est écarté que si **les
     deux** parts dépassent 80 % (c'est une copie : sinon, si l'autre était refusé, celui-ci ne serait jamais mesuré). Pour
     « trop rare » et « doublon », on compte la variante la plus fréquente de la grille. En cas de doute, le signal est
     mesuré. Un signal
     écarté ici a son état et sa raison, et rien n'est compté.
   - `--frequence` : la règle des reculs (6.1, avec le changement D131), sans aucun gain. `--premier` : la reprise du champion
     de l'étape 2. Le tour « ensemble » en mode réserve. Le tour d'information d'une famille sans rien de jouable.
2. **`occ_reserve.py`** (6.4) : la réserve et `signaux_admis.json` (un signal tout en constantes y figure avec `seuils`
   vide ; **réserve A vide** : `reserve.json` écrit à zéro, `signaux_admis.json` pas écrit — et retiré s'il existe d'un tour d'avant, ce qui est dit : son format refuse une liste
   vide, et le bot de réserve lirait un fichier périmé —, tour « ensemble » pas ouvert, et la raison est dite) ; il appelle le critère de `occ_critere.py`, recalcule le taux à chaque tour sur les valeurs p de tous les vrais
   signaux jouables mesurés, gère les deux cas de doublon (D137), pose « suspendu » et « non essayée », range le niveau B à
   part ; refuse tout nom `bruit_…`.
3. **`occ_couverture.py`** (6.6, 5.4) :
   - `--plan` écrit le plan des tours à partir de quatre fichiers de résultats et de rien d'autre : le catalogue,
     `m2b_traduction.json`, `rapports/etape3/etalonnage.json` (M1) et le classement de l'étape 2 (indice du robot,
     challenger) ; plus les configurations figées de `labo/config/` (heures, noms), lues par les fonctions du projet (les
     noms Fusion sont convertis par `labo/horaires.py`). Il donne : l'ordre des hypothèses et des familles (gain ÷ coût,
     puis fréquence, puis identifiant), les signaux de chaque tour, le nombre de tours, le plafond d'essais et la barre
     correspondante, les lots de primitives encore attendus, le tableau famille × tranche, la règle des reculs, le taux
     retenu (10 %, ou 5 % si l'étalonnage dit `durci`) et la table de pause du bruit (calculée avec le plus grand `q_pause`
     des formes de grille que le plan emploie).
   - **Budget (D141).** Un tour mesure 120 variantes au plus, dont 12 réservées au bruit (les signaux de bruit sont
     tirés, avec une graine écrite, parmi les vrais signaux du tour et gardent leur grille). Remplissage dans l'ordre
     « élevé », « moyen », « faible ». Chaque famille de la fiche a son tour de famille ; ce qui dépasse va dans des tours
     de contenu « complément ». Les tours de complément **se remplissent jusqu'à 108 variantes, toutes familles réunies**,
     dans l'ordre des hypothèses ; un tour de complément n'est ouvert que si le précédent est plein (sur le vrai
     catalogue : 32 tours ainsi, 38 avec un complément par famille).
     **Le total de l'étape = 120 × le nombre de tours qui mesurent** (familles, compléments, challenger et défi compris) :
     c'est le plafond que le format du plan exige. Si ce total dépasse 3 000 : (1) les hypothèses « faible » passent à une
     seule rareté (10 %), donc 3 variantes ; (2) si cela ne suffit pas, **le plafond monte à ce total, jusqu'à 4 200**, et
     le plan écrit la nouvelle barre (la correction suit le logarithme du nombre : 4,15 écarts-types pour 3 000, 4,23 pour
     4 200) ; (3) au-delà de 4 200, des hypothèses « faible » deviennent « non essayée, faute de budget », les moins
     fréquentes d'abord, puis par identifiant à rebours, en gardant au moins un signal dans chacune des treize familles qui
     en a un ; (4) seulement si « élevé » et « moyen » dépassent à eux seuls 4 200 : les « moyen » passent à une rareté, et
     si cela ne suffit pas le plafond monte à leur total, avec la barre écrite. Le plan écrit ce qu'il a fait, marche par
     marche (clé `budget`).
   - **Nom d'approche et famille d'un tour (D142)** : ils se déduisent de la ligne du tour dans le plan, par une seule
     fonction de `occ_couverture.py`. Nom : « <famille, ou complément> : <premier alias> à <dernier alias> sur <indice> »,
     sans aucun chiffre avant l'indice (le format du pari l'exige : `occ_formats._pari`). Famille d'un tour de complément,
     dans le plan, le pari, le rapport et la machine à boucles : la famille du catalogue qui y a le plus de variantes ; à
     égalité, celle du premier alias. Jamais deux tours de mesure de suite avec la même famille et le même indice.
     `--plan` compare tous les noms deux à deux avec `boucle.meme_nom` (pour elle, l'ordre des mots ne compte pas) ; si
     deux noms sont quasi identiques, il déplace d'un signal la coupure entre ces tours, et recommence. Tours sans alias
     dans le plan : « reprise du champion sur <indice> », « ensemble de la réserve sur <indice> » ; un tour de défi reçoit
     son nom par la même règle quand ses signaux sont écrits, avant son ouverture. Un nom ne change plus ensuite ; refaire
     les mêmes signaux garde le même nom (la machine à boucles interdit une approche après deux échecs identiques : une
     famille de plusieurs tours ne doit pas se bloquer elle-même, et un nom qui changerait pour y échapper serait une
     fuite).
   - Ce que le plan fait de chaque état de la traduction : `traduite` → mesurée au tour de sa famille ; `information
     seulement` → mesurée pour information, état « non générable » ; `non testable` → « non essayée », avec sa raison ;
     `attend une primitive` → « non essayée : primitive absente », et **la fin est refusée** si son gain attendu est « élevé »
     ou « moyen ». Une tranche où l'indice du robot ne cote pas : « non essayée : l'indice ne cote pas à cette heure ».
     `transposee` est posé ici : vrai quand les `indices` de l'hypothèse ne contiennent ni l'indice du robot (nom Fusion),
     ni « tous » ; une hypothèse transposée est mesurée comme les autres, et le rapport du tour le redit. Les familles hors
     des treize vont aux tours de complément ; un témoin négatif va dans le tour de la famille qu'il contrôle.
   - **État d'une hypothèse dans la couverture** : le meilleur de ses alias, dans l'ordre A gagnant, A porteur, B non
     tranché, suspendu, refusé, doublon, trop rare, non générable, non essayée ; `tour` est celui de cet alias ; `raison`
     donne le compte des autres.
   - Le **second indice** des variables d'information : celui que les hypothèses « avance ou retard » du catalogue nomment le
     plus souvent avec l'indice du robot ; à défaut, le challenger de l'étape 2. Le plan l'écrit avec sa raison.
   - `--fin` vérifie les sept lignes de fin (6.6) et refuse si l'une manque.
4. **`occ_marche.py`** (8) : `--suite` fait une action de moins de 20 minutes, l'écrit, s'arrête ; `--etat` dit où on en
   est ; l'état se déduit des fichiers et du journal ; chaque action peut être tuée et reprise. Tu livres aussi le petit
   script qui rappelle `--suite` sous l'un des deux verrous jusqu'à la fin ou jusqu'à une panne (plan, section 8). Après un
   couronnement (« AMÉLIORÉ »), `--suite` copie la config du tour dans `rapports/etape3/config_champion.json`, puis appelle
   `python3 -m labo.experiences.occasions.occ_pieces --juges-du-jour` (programme de M3b ; dans ta batterie, un remplaçant
   qui écrit ce qu'on lui a demandé suffit). **Le contrat de cette commande, écrit de la même façon dans la fiche de M3b** :
   sans argument ; elle lit le champion de l'étape 3 dans l'état de la machine à boucles et les pièces du tour qui l'a
   couronné, dont le fichier de décisions que `occ_tour.py` garde sous le nom
   `rapports/etape3/tours/t<tour>_decisions.npz` (pièce « decisions » du format commun ; même format que celui du banc de
   l'étape 2 : `rejouer_ticks.lire_decisions` le relit) ; elle écrit `temoin.json`, `causalite.json` et `rejeu_ticks.json` dans
   `rapports/etape3/juges_du_jour/t<tour>/`, **sans** la zone de contrôle. Code 0 : les trois juges acceptent ; 3 : un
   juge refuse (c'est écrit au rapport du tour, le champion reste, la marche continue) ; 1 : panne, à refaire. Elle n'est
   appelée qu'après « AMÉLIORÉ », jamais après la reprise du champion de l'étape 2. La causalité et le témoin sont les
   exceptions du plan à la limite de 20 minutes : faites d'un seul tenant.

## À prouver (batterie `occ_essais_tours.py` : « TOUT TIENT » ou le nom de l'échec ; tout dans la copie provisoire, sur le marché fabriqué)

1. Un tour fabriqué **ouvert, coupé à chaque action, repris, fermé** : même résultat que d'un seul tenant, aucun essai compté deux fois.
2. Deux échecs identiques reconnus par la machine (même nom d'approche) ; trois tours sans progrès : autre famille imposée.
3. Recul annoncé par la règle (trades par jour, gagnants par jour, win rate, part de journées gagnantes selon 6.1) ; une liste
   gagnante mais moins fréquente est couronnée ; une liste qui recule sur `perte_max` ou sur le gain sans les 5 % de meilleures
   journées est annulée, et le rapport le dit.
4. Liste non jugeable (trop peu de décisions pour la causalité ou les témoins) : non présentée, le signal reste en réserve.
5. Bruit tenu dehors : jamais dans la réserve, la table des seuils ni une liste ; pause du tour au seuil écrit ; chaîne
   « fautive » : signaux suspendus, puis mêmes grilles remesurées sans rien recompter, sauf la nouvelle ligne
   des Sharpe (un essai : plan, 6.1).
6. Réserve : planté gagnant en A, porteur en A porteur, bruit dehors, les deux cas de doublon, A qui redescend en B ;
   **réserve A vide** : `reserve.json` à zéro, pas de `signaux_admis.json`, pas de tour « ensemble », sans erreur ; une
   réserve qui se vide après avoir été pleine : l'ancien `signaux_admis.json` est retiré. Une
   hypothèse à plusieurs alias a dans la couverture l'état du meilleur.
7. Tri rapide : un essai par refus (jamais vrai, toujours vrai, trop rare au seuil écrit, doublon au seuil écrit, condition
   de prix vraie plus de 80 % du temps) ; un signal juste au-dessus de chaque seuil est mesuré ; aucun essai compté,
   aucune issue lue.
8. Fin refusée si une des treize familles manque, si une hypothèse « élevé » ou « moyen » est « non essayée, faute de budget »
   ou attend une primitive, ou si le défi précède le dernier couronnement.
9. Le tour d'information (« avance ou retard ») se ferme sans candidat, avec sa raison, et n'est pas compté comme jugé.
10. Clés interdites absentes de tout fichier, sauf `essais` dans le rapport d'un tour.
11. Rien n'est écrit hors de `rapports/` et de `docs/IDEES.md` pendant un tour (la machine à boucles le vérifie : montre-le) ;
    à la fermeture, chaque hypothèse du tour a son résultat et sa leçon dans `docs/IDEES.md` de la copie.
12. `--plan` sur un cas fabriqué (catalogue réduit, traduction, étalonnage et classement fabriqués) : relancé, il sort
    identique ; il passe le vérificateur de format du plan des tours ; chaque état de la traduction est rangé comme écrit
    plus haut ; une famille qui dépasse un tour continue en « complément » ; les quatre marches du budget sont montrées (une
    par cas fabriqué) ; chaque ligne du plan donne un pari que `occ_formats.defauts("pari", …)` accepte, et deux tours de
    la même famille s'ouvrent l'un après l'autre, même après deux échecs ; `transposee` et le second indice suivent leur règle ; un étalonnage `durci` change le taux et la
    table de pause ; un étalonnage qui dit `etalonne` = faux est refusé. Puis `--plan` sur le
    vrai catalogue avec un classement fabriqué, **vers un fichier provisoire** : il ne refuse pas, et le rapport donne ses
    comptes (tours, signaux-sens, essais prévus) comme un ordre de grandeur, pas comme le plan.
13. La durée prévue d'un tour et de l'étape, à partir des durées mesurées par M0, M1 et M2 ; durées mesurées d'un tour
    complet dans la copie provisoire (marché fabriqué aux vraies dates), action par action.
14. Mutations : une par protection.

## Ce que le vérificateur attaque

Un verdict que la machine n'a pas inscrit ; une liste désignée autrement que par la règle écrite ; un regard sur un gain de
la fenêtre jugée hors du verdict des juges ; un tour repris qui recompte ou qui oublie ; un nom d'approche qui change pour
échapper aux « deux échecs identiques » ; un recul annoncé qui ne devrait pas l'être (ou l'inverse) ; un signal de bruit qui
entre ; un critère différent de celui de `occ_critere.py` ; un tri rapide qui lit une issue, ou qui écarte un bon signal ;
le plan qui dépend d'un souvenir de marché, d'un autre fichier de résultats que les quatre nommés, ou qui change quand on le
relance ; `--fin` accepté à
tort ; une action de plus de 20 minutes ; un fichier écrit hors des dossiers permis, ou dans le vrai dépôt.

## Interdits (en plus des consignes)

Ouvrir un vrai tour ; écrire le vrai `plan_des_tours.json` ; modifier `labo/banc/` ou un juge ; écrire hors de `rapports/`
et de `docs/IDEES.md` pendant un tour ; annoncer un verdict que la machine n'a pas inscrit ; récrire le critère ou
l'évaluation d'une règle.
