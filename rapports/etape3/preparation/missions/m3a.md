# Mission M3a — tours, réserve, couverture, marche, plan des tours

À relire par le chef de projet au moment du lancement (rapports de M0, M1, M2 et du banc B2b, juges gelés).
Elle part quand M1, M2 et le banc B2b sont réunis et que les juges sont gelés, **en même temps que M3b**, avec laquelle elle
n'échange que par les formats de `occ_formats.py`.
Espace : `/tmp/claude-0/s/414212951476/scratchpad/wt/occ_m3a`, branche `etape3/m3a`. Verrou : celui du texte qui t'a lancé.

## À lire d'abord

`rapports/etape3/preparation/missions/CONSIGNES.md` ; `rapports/etape3/preparation/conception_labo.md` en entier (ta
mission : « M3a » ; sections 5.4, 6.1 à 6.4, 6.6 et 8) ; les rapports de M0, M1 et M2 et leur code (`occ_formats.py`,
`occ_fabrique.py`, `occ_cache.py`, `occ_issues.py`, `occ_mesures.py`, `occ_critere.py`, `occ_bruit.py`, `occ_regles.py`, les
deux bots) ; `outils/boucle.py` en entier, `outils/comparer.py`, `outils/essais.py`, `outils/score.py`, `outils/causalite.py`
et `outils/temoin.py` (leurs minimums de décisions) ; `labo/banc/tour_etape2.py` et le rapport du banc B2b (la mécanique d'un
tour qui survit aux coupures) ; `docs/recherche/catalogue_etape3.json` et le rapport de M2b s'il existe ; les décisions D109,
D110, D114, D119, D120, D129 à D131, D133, D135.

## Tes fichiers

`labo/experiences/occasions/occ_tour.py`, `occ_reserve.py`, `occ_couverture.py`, `occ_marche.py`, `occ_essais_tours.py` (ta
batterie), ton rapport `rapports/etape3/preparation/construction/m3a.md`, et **`rapports/etape3/plan_des_tours.json`**.

## Ce que tu livres

1. **`occ_tour.py`** (6.1, 6.3) : un tour du début à la fin — pari écrit, ouverture par la machine à boucles, grilles inscrites
   (par M1), mesures sur l'amorce, bruit, **liste désignée par la règle écrite** (signal admis, sinon liste du pari), contrôle
   « jugeable » sans aucun gain, liste produite par le bot sur la fenêtre jugée, comparaison par le juge, fermeture, rapport du
   tour. `--frequence` : la règle des reculs (6.1, avec le changement D131), sans aucun gain. `--premier` : la reprise du
   champion de l'étape 2. Le tour « ensemble » en mode réserve. Le tour d'information d'une famille sans rien de jouable.
   C'est ici que la règle de M2 rencontre la mesure de M1 : `occ_tour.py` donne à `occ_mesures` la fonction
   `masque(seuils)` faite avec `occ_regles` (D135).
2. **`occ_reserve.py`** (6.4) : la réserve et `signaux_admis.json` ; il appelle le critère de `occ_critere.py`, recalcule le
   taux à chaque tour sur toutes les valeurs p, gère doublons, « suspendu », niveau B à part ; refuse tout nom `bruit_…`.
3. **`occ_couverture.py`** (6.6, 5.4) : `--plan` écrit le plan des tours sur le vrai catalogue (ordre des hypothèses et des
   familles, nombre de tours, plafond d'essais et barre correspondante, lots de primitives attendus, tableau famille × tranche,
   règle des reculs, table de pause du bruit et critère étalonnés par M1) ; `--fin` vérifie les sept lignes de fin et refuse
   si l'une manque.
4. **`occ_marche.py`** (8) : `--suite` fait une action de moins de 20 minutes, l'écrit, s'arrête ; `--etat` dit où on en est ;
   l'état se déduit des fichiers et du journal ; chaque action peut être tuée et reprise.

## À prouver (batterie `occ_essais_tours.py` : « TOUT TIENT » ou le nom de l'échec ; tout en bac à sable, sur le marché fabriqué)

1. Un tour fabriqué **ouvert, coupé à chaque action, repris, fermé** : même résultat que d'un seul tenant, aucun essai compté deux fois.
2. Deux échecs identiques reconnus par la machine (même nom d'approche) ; trois tours sans progrès : autre famille imposée.
3. Recul annoncé par la règle (trades par jour, gagnants par jour, win rate, part de journées gagnantes selon 6.1) ; une liste
   gagnante mais moins fréquente est couronnée ; une liste qui recule sur `perte_max` ou sur le gain sans les 5 % de meilleures
   journées est annulée, et le rapport le dit.
4. Liste non jugeable (trop peu de décisions pour la causalité ou les témoins) : non présentée, le signal reste en réserve.
5. Bruit tenu dehors : jamais dans la réserve, la table des seuils ni une liste ; pause du tour au seuil écrit ; chaîne
   « fautive » : signaux suspendus, puis mêmes grilles remesurées sans rien recompter.
6. Réserve : planté gagnant en A, porteur en A porteur, bruit dehors, doublon reconnu, A qui redescend en B ; **réserve A vide
   écrite à zéro**, sans erreur.
7. Fin refusée si une des treize familles manque, si une hypothèse « élevé » ou « moyen » est « non essayée, faute de budget »,
   ou si le défi précède le dernier couronnement.
8. Le tour d'information (« avance ou retard ») se ferme sans candidat, avec sa raison, et n'est pas compté comme jugé.
9. Clés interdites absentes de tout fichier, sauf `essais` dans le rapport d'un tour.
10. Rien n'est écrit hors de `rapports/` et de `docs/IDEES.md` pendant un tour (la machine à boucles le vérifie : montre-le).
11. `plan_des_tours.json` calculé sur le vrai catalogue : relancé, il sort identique ; son tableau famille × tranche ; la
    durée prévue, à partir des durées mesurées par M0, M1 et M2.
12. Durées mesurées d'un tour complet en bac à sable (marché fabriqué aux vraies dates), action par action.
13. Mutations : une par protection.

## Ce que le vérificateur attaque

Un verdict que la machine n'a pas inscrit ; une liste désignée autrement que par la règle écrite ; un regard sur un gain de
la fenêtre jugée hors du verdict des juges ; un tour repris qui recompte ou qui oublie ; un nom d'approche qui change pour
échapper aux « deux échecs identiques » ; un recul annoncé qui ne devrait pas l'être (ou l'inverse) ; un signal de bruit qui
entre ; un critère différent de celui de `occ_critere.py` ; le plan qui dépend d'un souvenir de marché ou qui change quand on
le relance ; `--fin` accepté à tort ; une action de plus de 20 minutes ; un fichier écrit hors des dossiers permis.

## Interdits (en plus des consignes)

Ouvrir un vrai tour ; modifier `labo/banc/` ou un juge ; écrire hors de `rapports/` pendant un tour ; annoncer un verdict que
la machine n'a pas inscrit ; récrire le critère ou l'évaluation d'une règle.
