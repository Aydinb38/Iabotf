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
`m2b_traduction.json` ; les décisions D109, D110, D114, D119, D120, D129 à D131, D133, D135 à D137.

## Tes fichiers

`labo/experiences/occasions/occ_tour.py`, `occ_reserve.py`, `occ_couverture.py`, `occ_marche.py`, `occ_essais_tours.py` (ta
batterie) et ton rapport `rapports/etape3/preparation/construction/m3a.md`.
**Tu n'écris pas `rapports/etape3/plan_des_tours.json`** : le vrai plan a besoin de l'indice du robot (porte 2) et de la
traduction du catalogue (M2b). Le chef de projet l'écrira ensuite, avec ta commande `--plan`, que tu prouves ici sur un cas
fabriqué.

## Le bac à sable

Tous tes essais tournent dans la **copie provisoire du projet** de M2 (`occ_bac.py`) : données fabriquées par M0 aux vraies
dates, compteur d'essais, journal des boucles et `rapports/` de la copie. Les juges y lancent le bot dans des processus
neufs. Rien n'est écrit dans le vrai dépôt, et un essai le montre.

## Ce que tu livres

1. **`occ_tour.py`** (6.1, 6.3) : un tour du début à la fin — pari écrit, ouverture par la machine à boucles, **tri rapide**,
   grilles inscrites, mesures sur l'amorce, bruit, **liste désignée par la règle écrite** (signal admis, sinon liste du pari),
   contrôle « jugeable » sans aucun gain, liste produite par le bot sur la fenêtre jugée, comparaison par le juge, fermeture,
   rapport du tour, et, à la fermeture, **le résultat et la leçon de chaque hypothèse écrits dans `docs/IDEES.md`**.
   - L'ordre est imposé par M1 : tour ouvert → grille écrite → `essais.noter(3, …)` → mesure. `occ_mesures` refuse autrement.
   - C'est ici que la règle de M2 rencontre la mesure de M1 (D135) : `occ_tour.py` donne à `occ_mesures` la fonction
     `masque(seuils)` faite avec l'évaluation de `occ_regles` sur les colonnes du cache, le `jouable` de la tranche pour les
     seuils de rareté, et `admis` (les masques des signaux déjà admis) pour le recouvrement.
   - **Tri rapide** (section 8), avant d'inscrire une grille, sans aucune issue, sur trois mois d'amorce tirés avec une
     graine écrite : jamais vrai, toujours vrai, trop rare, doublon, et la règle des 20 %
     (`occ_regles.condition_de_prix_utile`). Un signal écarté ici a son état et sa raison, et rien n'est compté.
   - `--frequence` : la règle des reculs (6.1, avec le changement D131), sans aucun gain. `--premier` : la reprise du champion
     de l'étape 2. Le tour « ensemble » en mode réserve. Le tour d'information d'une famille sans rien de jouable.
2. **`occ_reserve.py`** (6.4) : la réserve et `signaux_admis.json` (un signal tout en constantes y figure avec `seuils`
   vide) ; il appelle le critère de `occ_critere.py`, recalcule le taux à chaque tour sur les valeurs p de tous les vrais
   signaux jouables mesurés, gère les deux cas de doublon (D137), pose « suspendu » et « non essayée », range le niveau B à
   part ; refuse tout nom `bruit_…`.
3. **`occ_couverture.py`** (6.6, 5.4) :
   - `--plan` écrit le plan des tours à partir de quatre fichiers et de rien d'autre : le catalogue, `m2b_traduction.json`,
     `rapports/etape3/etalonnage.json` (M1) et le classement de l'étape 2 (indice du robot, challenger). Il donne : l'ordre
     des hypothèses et des familles (gain ÷ coût, puis fréquence, puis identifiant), les signaux-sens de chaque tour (18 au
     plus : une famille qui dépasse est coupée en deux tours, et c'est écrit), le nombre de tours, le plafond d'essais et la
     barre correspondante, les lots de primitives encore attendus, le tableau famille × tranche, la règle des reculs, le
     taux retenu (10 %, ou 5 % si l'étalonnage dit `durci`) et la table de pause du bruit.
   - Ce que le plan fait de chaque état de la traduction : `traduite` → mesurée au tour de sa famille ; `information
     seulement` → mesurée pour information, état « non générable » ; `non testable` → « non essayée », avec sa raison ;
     `attend une primitive` → « non essayée : primitive absente », et **la fin est refusée** si son gain attendu est « élevé »
     ou « moyen ». Une tranche où l'indice du robot ne cote pas : « non essayée : l'indice ne cote pas à cette heure ». Une
     hypothèse `transposee` est mesurée comme les autres, et le rapport du tour le redit. Les familles hors des treize vont
     aux tours de complément ; un témoin négatif va dans le tour de la famille qu'il contrôle.
   - Le **second indice** des variables d'information : celui que les hypothèses « avance ou retard » du catalogue nomment le
     plus souvent avec l'indice du robot ; à défaut, le challenger de l'étape 2. Le plan l'écrit avec sa raison.
   - `--fin` vérifie les sept lignes de fin (6.6) et refuse si l'une manque.
4. **`occ_marche.py`** (8) : `--suite` fait une action de moins de 20 minutes, l'écrit, s'arrête ; `--etat` dit où on en
   est ; l'état se déduit des fichiers et du journal ; chaque action peut être tuée et reprise. Après un couronnement,
   `--suite` copie la config du tour dans `rapports/etape3/config_champion.json`, puis appelle
   `python3 -m labo.experiences.occasions.occ_pieces --juges-du-jour` (programme de M3b : témoin, causalité, rejeu au tick,
   **sans** la zone de contrôle ; dans ta batterie, un remplaçant qui écrit ce qu'on lui a demandé suffit).

## À prouver (batterie `occ_essais_tours.py` : « TOUT TIENT » ou le nom de l'échec ; tout dans la copie provisoire, sur le marché fabriqué)

1. Un tour fabriqué **ouvert, coupé à chaque action, repris, fermé** : même résultat que d'un seul tenant, aucun essai compté deux fois.
2. Deux échecs identiques reconnus par la machine (même nom d'approche) ; trois tours sans progrès : autre famille imposée.
3. Recul annoncé par la règle (trades par jour, gagnants par jour, win rate, part de journées gagnantes selon 6.1) ; une liste
   gagnante mais moins fréquente est couronnée ; une liste qui recule sur `perte_max` ou sur le gain sans les 5 % de meilleures
   journées est annulée, et le rapport le dit.
4. Liste non jugeable (trop peu de décisions pour la causalité ou les témoins) : non présentée, le signal reste en réserve.
5. Bruit tenu dehors : jamais dans la réserve, la table des seuils ni une liste ; pause du tour au seuil écrit ; chaîne
   « fautive » : signaux suspendus, puis mêmes grilles remesurées sans rien recompter.
6. Réserve : planté gagnant en A, porteur en A porteur, bruit dehors, les deux cas de doublon, A qui redescend en B ;
   **réserve A vide écrite à zéro**, sans erreur.
7. Tri rapide : un essai par refus (jamais vrai, toujours vrai, trop rare, doublon, condition de prix vraie plus de 80 % du
   temps) ; aucun essai compté, aucune issue lue.
8. Fin refusée si une des treize familles manque, si une hypothèse « élevé » ou « moyen » est « non essayée, faute de budget »
   ou attend une primitive, ou si le défi précède le dernier couronnement.
9. Le tour d'information (« avance ou retard ») se ferme sans candidat, avec sa raison, et n'est pas compté comme jugé.
10. Clés interdites absentes de tout fichier, sauf `essais` dans le rapport d'un tour.
11. Rien n'est écrit hors de `rapports/` et de `docs/IDEES.md` pendant un tour (la machine à boucles le vérifie : montre-le) ;
    à la fermeture, chaque hypothèse du tour a son résultat et sa leçon dans `docs/IDEES.md` de la copie.
12. `--plan` sur un cas fabriqué (catalogue réduit, traduction, étalonnage et classement fabriqués) : relancé, il sort
    identique ; chaque état de la traduction est rangé comme écrit plus haut ; une famille de plus de 18 signaux-sens est
    coupée ; le second indice suit sa règle ; un étalonnage `durci` change le taux et la table de pause. Puis `--plan` sur le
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
le plan qui dépend d'un souvenir de marché, d'un cinquième fichier, ou qui change quand on le relance ; `--fin` accepté à
tort ; une action de plus de 20 minutes ; un fichier écrit hors des dossiers permis, ou dans le vrai dépôt.

## Interdits (en plus des consignes)

Ouvrir un vrai tour ; écrire le vrai `plan_des_tours.json` ; modifier `labo/banc/` ou un juge ; écrire hors de `rapports/`
et de `docs/IDEES.md` pendant un tour ; annoncer un verdict que la machine n'a pas inscrit ; récrire le critère ou
l'évaluation d'une règle.
