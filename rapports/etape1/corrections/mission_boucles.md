# Mission « boucles » (2e partie du groupe compteur) : la machine à boucles

Espace de travail : `/tmp/claude-0/s/414212951476/scratchpad/wt/compteur` (branche `corr/compteur`), APRÈS le correcteur « compteur » :
lis d'abord son rapport `rapports/etape1/corrections/compteur.md` et son travail (`git log`, `git diff 88c6575..HEAD`). Ton nom : `boucles`.
Fichiers à toi : `outils/boucle.py` (et, seulement si c'est indispensable pour brancher la boucle, de petites retouches dans
`outils/comparer.py` / `outils/essais.py`, à signaler). Pièges : famille F (`pieges_boucle`). Rapport : `rapports/etape1/corrections/boucles.md`.

Remarques à traiter :
1. **A08 = T106** : tout tour fermé compte au moins un essai, inscrit AVANT de juger (candidat refusé, trop proche, PANNE avec candidat,
   RIEN DE MIEUX sans liste : tout compte). Aux étapes 2 à 8, fermer un échec sans liste d'ordres demande une raison écrite (≥ 20 caractères).
   **T206** : à la fermeture, la boucle vérifie que des essais ont été inscrits pendant le tour (origine = identifiant du tour) et en
   inscrit un sinon ; elle écrit dans le tour le nombre d'essais inscrits pendant ce tour.
2. **A16 = N01 = S13** : le premier champion d'une étape n'est plus un « AMÉLIORÉ » sans comparaison. Règle : à l'étape 2 (aucun champion
   avant), `--premier` inscrit un POINT DE DÉPART (verdict de tour nouveau, qui ne compte pas comme une amélioration dans la ligne
   « plateau » mais compte comme tour et comme essai) ; aux étapes 3 et suivantes, le champion de départ est la table du champion de
   l'étape précédente (même empreinte, reprise sans comparaison) ou une table qui le bat par `comparer` (même période). Une période qui
   touche la zone scellée est refusée hors étape 10 ; la zone de contrôle exige un regard déclaré (le gardien est appelé par le juge du score).
3. **T108** : la période d'un candidat doit être celle du champion (sinon refus avec raison). Piège : même stratégie, période plus longue.
4. **N02** : la décision du juge est inscrite dans le tour (`decision_du_juge`, valeurs p, seuils, variantes). Un tour fermé
   « RIEN DE MIEUX » alors que le juge donnait le candidat gagnant est marqué (`progres_refuse_par_le_chercheur: true`) pour que la porte
   puisse refuser le plateau.
5. **N03** : l'étape d'un essai et d'une comparaison est celle du tour ouvert (lue dans le journal), jamais un numéro libre.
6. **A15** : familles et approches. Noms comparés après normalisation (casse, accents, chiffres, ponctuation, mots vides) : un nom
   quasi identique à une famille ou à une approche déjà interdite ou déjà tentée est refusé ; `--changement` d'au moins 20 caractères ;
   une approche qui a déjà fini en PANNE trois fois est interdite ; un candidat dont l'empreinte est celle d'un candidat déjà jugé est refusé.
   (La liste fermée de familles proposée par le relecteur est écartée : les familles d'idées se découvrent en cours de route ; dis-le.)
7. **A17** : avec `--sans-branche`, refuser de fermer un échec si des fichiers suivis par git hors de `rapports/` et de `docs/IDEES.md`
   ont changé ; dans tous les cas, lister dans le tour les fichiers ignorés par git modifiés pendant le tour (hors `donnees/`).
8. **A13** (partie boucle) : au couronnement, le tour porte l'empreinte de la table couronnée et `etat.json` porte l'identifiant du tour ;
   garde une copie de chaque table couronnée (par empreinte) pour que la comparaison puisse être refaite par la porte.
9. **T102** (partie boucle) : la boucle enregistre et affiche le score OFFICIEL rendu par `comparer` (voir le rapport « compteur »).
Chaque point a son piège en famille F. Les pièges F existants doivent rester attrapés (réécris ceux qui consacraient l'ancien comportement).
