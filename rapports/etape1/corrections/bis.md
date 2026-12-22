# Corrections « bis » : témoin, causalité, stabilité, relance, regards

Fichiers changés : `outils/temoin.py`, `outils/causalite.py`, `outils/stabilite.py`, `outils/reproduire.py`, `outils/rejouer_ticks.py`,
`outils/scelle.py` (`noter_regard_controle`), `labo/moteur.py` (contrôle d'entrée de `simuler`), `labo/marche.py` (texte),
`rapports/.gitignore`, `outils/tests_pieges.py` (familles D et I, piège E11).
Scripts des essais : `/tmp/claude-0/s/414212951476/scratchpad/corrections/essais/bis/`. Cours lus : zone de recherche seulement.

## État des pièges

| Famille | Résultat |
|---|---|
| D | 48 sur 48 |
| I | 30 sur 30 |
| E | 10 sur 11. E2 rate aussi sur l'ancien code : il compte les fichiers de `donnees/scelle`, dossier absent exprès de cet espace de travail. À relancer dans le dépôt principal |

« Ancien code » : juges de la base `56e1454`, avec les pièges d'aujourd'hui. Pour la famille D, il a fallu lui rendre deux lignes du
témoin (voir point 0), sinon elle s'arrête au piège D2.

## Point par point

| Point | Statut | Pièges | Ratent sur l'ancien code ? |
|---|---|---|---|
| 0. familles D et I | corrigé | toutes | voir plus bas |
| 1. horaire habituel | corrigé | D44 (et D9 à D13) | oui, tous |
| 2. relance et copies de champions | corrigé | I27 | oui |
| 3. regards au nom du champion | corrigé | I25 | oui : 2 contrôles bons sur 10 |
| 7. pertes rares | pas de défaut trouvé | I26 (garde-fou) | non : il n'y avait rien à corriger |
| 9. nombre d'ordres des témoins | corrigé | D45 | oui |
| 11. marque « silence » | corrigé | I24 | oui : sans les secondes données à `vers_table`, trois refus à tort |
| 12. coûts illisibles | corrigé | D46 | oui : 9 mauvais marchés sur 9 acceptés |
| 13. regards sans empreinte | corrigé | E11 | oui : cinq indices lus = 1 regard |
| 14. spread large | mesuré | aucun (aucun seuil changé) | |

### 0. Familles D et I
La réunion des branches avait cassé trois juges, pas seulement les pièges :
- **Témoin** : la liste des tirages n'avait pas `frais_frac`, exigée par le score. Tous les tirages étaient refusés et aucune stratégie
  ne pouvait battre le hasard. `COLONNES_GARDEES` reprend maintenant `score.COLONNES`. Le rapport dit aussi pourquoi des tirages sont
  refusés (`refus_du_score`, `raison`).
- **Témoin** : `_blocs_du_marche` lisait une clé disparue. Il lit 7 jours après chaque mois (`JOURS_DE_SUITE`) ; l'arrêt le plus
  long mesuré dure 4,59 jours.
- **Causalité** : `score.gains_du_jour` n'existe plus, remplacé par `_gains_du_jour`, qui passe par `score.calculer` ; la fonction qui
  ferme les lectures suit la nouvelle signature du gardien.
- **Lecture de la zone de contrôle** : le témoin, le rejeu et la stabilité ne donnaient pas leur regard au juge du score.

Données fabriquées remises en règle, sans toucher à un seuil de juge :
- période de 107 journées (le score en exige 100), avec trois mois de cours seulement en mémoire : la source se tait ensuite ;
- listes fabriquées avec `motif`, `cout_spread_frac` et un stop à 9,9 % ;
- champion de départ couronné par la voie normale, donc une copie de plus à cacher dans I16, I17 et I23.

Seuils et attentes changés **dans les pièges** :
- I5 et I20 attendent cinq mois au lieu de trois ;
- I19 demandait un score de plus de 50 pb/j. Le score est maintenant étalé sur 107 journées dont 44 muettes : on demande le même gain total ;
- I11 exige en plus que la raison soit « liste recopiée » : sans cela, il restait attrapé même quand ce contrôle était coupé.

Défauts remis exprès, un par un : périodes toujours bonnes → I10, I12, I15 ratent ; rang du regard bloqué à 1 → I13 ; copie de la
recherche non vue → I11 ; décisions de contrôle non rejouées → I22 ; copies laissées en place → I16, I23 ; décisions du témoin non
comparées → I1. Mois non comparés et lectures permises → I5, I7, I19, I20.
Non refaits un par un : I3, I4, I14, I17, I18, I21 (attrapés, mais sans contre-épreuve de ma part).

### 1. Horaire habituel (`hab_jour`, `hab_fin`)
- `cles_refusees` accepte les deux clés ensemble et bien formées ; abîmées ou seules, elles sont refusées.
- Troncature : les lignes des journées après celle de la coupe sont retirées. Saut vers le haut : elles sont changées.
- Changer l'horaire change aussi l'admission des ordres. Un simple calendrier aurait pu alors passer pour un lecteur de prix. Le contrôle
  inverse ne compte donc que les essais où l'horaire est intact.
- `labo/marche.py` écrit que seule la ligne de la journée en cours, ou d'avant, se lit. Aucun calcul changé.
- D44 : ligne du lendemain et ligne de la semaine suivante détectées au premier essai ; générateur honnête, 0 écart en 126 essais.

### 2. Relance
- Toutes les listes de `rapports/boucles/champions/` sont hors d'atteinte pendant une relance.
- Si la liste d'origine manque, la relance est comparée à `copie_table` (empreinte vérifiée). Le rapport le dit : `compare_a`. Si elle est présente
  mais modifiée, la relance est refusée (corrigé après la contre-vérification, N2).
- `rapports/.gitignore` existait déjà : la ligne `.hors_d_atteinte/` y est ajoutée.

### 3 et 13. Regards
- `rejouer_ticks.regard_du_champion` fabrique (étape, « champion <12 caractères> : motif », empreinte de la liste). Témoin, causalité
  et rejeu l'appliquent eux-mêmes ; la stabilité écrit « champion <12> : contrôle de stabilité de la porte, liste de contrôle <12> ».
- Deux champions le même jour : deux regards. Le même rejugé par un autre juge : aucun de plus **dans le rang** (`rang_du_regard`). Le
  registre garde toutes les relectures (exigé par E4).
- La stabilité cherche son champion sur la zone de recherche : son empreinte est celle de cette liste. Un autre juge lancé sur la
  liste de contrôle porte l'empreinte de cette autre liste, et compte donc un regard de plus. C'est prudent (I25 : 3 regards au lieu de 2).
- Sans empreinte : un regard par indice et par jour au moins. Le regard porte alors un champ `indice`.
- Limite : le juge du score ne dit pas quel indice il lit (« ? »). Sans empreinte, il compte comme un indice à part.

### 7. Pertes rares
- Vrai témoin, vrai moteur, marché fabriqué : montée lente, et une chute de 150 points dans 6 journées sur 140. Douze stratégies sans talent,
  toutes au score positif, dont 4 sans aucune perte : **aucune ne bat le hasard**.
- Tirages au sort (I26) : pertes de 0,5 % à 0,01 % des ordres, meilleure de 1, 20 ou 100, 300 essais par cas. Pire taux d'erreur : 1,7 %.
- Raison : les témoins ont les mêmes journées, le même objectif et le même stop ; beaucoup n'ont pas de perte non plus, et une égalité
  compte contre la stratégie. I26 rate bien si les égalités comptent pour elle dans le rang, dans les tirages et dans le quantile.
- Limite : une perte qui n'est jamais arrivée dans les journées jugées reste invisible pour tous, témoins compris. Le témoin ne la
  mesure pas ; il refuse seulement d'appeler cela du talent.

### 9. Ordres des témoins
`ordres_moyens` par témoin, `ordres_strategie` et `trades_strategie` en tête. Essai : 11 538 ordres pour la stratégie, 11 254 et 11 258
pour les témoins, mais 9 386 et 9 399 trades, parce que leurs ordres se chevauchent.

### 11. Marque « silence »
Seul `temoin.rejouer_listes` l'oubliait ; la causalité et la stabilité passent par lui. I24 : source muette 5 secondes après une entrée,
jusqu'au lendemain. Le champion marqué passe les trois juges ; sans la marque, tous le refusent. Les listes des témoins n'ont pas de
marque : leur score ne passe pas par les interdits.

### 12. Coûts illisibles
`moteur.simuler` lève `ValueError` avec le nom de la colonne pour une valeur vide ou infinie dans `demi`, `gliss` ou `agitation`.

### 14. Spread large (SPN35, 7,2 pb en médiane)
Marché fabriqué, spread de 7 pb, liste jouée aux frais × 1 puis × 1,5 (`p14.py`) :

| Liste aux frais × 1,5 donnée comme | Verdict de `stabilite.py` | Raison affichée |
|---|---|---|
| aucune (tout aux frais × 1) | stable | |
| champion | refus | « entrée refusée : champion : le juge du score répond REJET : spread déclaré invraisemblable : médiane 10.5 pb du prix » |
| contrôle | refus | « liste de la zone de contrôle : … spread déclaré invraisemblable : médiane 10.5 pb » |
| voisins | refus | « voisin illisible (gains du jour illisibles : could not convert string to float : … médiane 10.5 pb …) » |

Au spread de 5 pb, tout est accepté. Le plafond de 10 pb de `outils/interdits.py` coupe donc dès **6,67 pb** de spread aux frais × 1.
**Aucune liste de SPN35 aux frais × 1,5 ne peut être notée**, quel que soit son mérite. Le problème est dans le juge des interdits, pas dans la
stabilité, qui ne demande elle-même aucune liste aux frais × 1,5. Aucun seuil changé.

## Après la contre-vérification

Rapport du contre-vérificateur : deux points « partiels » (2 et 3) et cinq défauts nouveaux (N1 à N5). Les cinq sont fondés et corrigés.
Essais : `n1.py`, `leg2.py`, `mut3.py`, `leg_d.py` (même dossier). « Ancien code » : ici, le commit `c394faf`.

| Défaut | Statut | Correction | Piège | Rate sur l'ancien code ? |
|---|---|---|---|---|
| N1 regards par tirage (point 3) | corrigé | `rejouer_ticks.un_seul_regard`, posé par le témoin, la causalité et le rejeu | I28 | oui |
| N2 liste modifiée relue (point 2) | corrigé | `reproduire._reproduire` : présente mais modifiée = refus ; copie du couronnement seulement si elle est absente | I29 | oui : 3 cas sur 3 rendaient « identique » |
| N3 `mois_absents` | corrigé | retiré de toutes les copies (`causalite.RETIRES`) | D47 | oui : le lecteur était dit causal |
| N4 coûts en colonne pandas | corrigé | `moteur.simuler` convertit la colonne avant de la contrôler | D48 | oui : colonne pandas refusée avec un message sans rapport |
| N5 fichiers cachés des champions | corrigé | `_champions_gardes` prend tous les fichiers du dossier | I30 | oui : `.cache.parquet` et `sous/.cache.parquet` lisibles |

**N1 : le défaut était plus large que le témoin.** Jugements entiers sur des cours inventés, datés de la zone de contrôle
(aucun vrai cours de cette zone n'est lu). Regards ajoutés au registre par un jugement :

| Juge | Ancien code | Maintenant |
|---|---|---|
| Témoin, 2 × 20 tirages (400 avec 2 × 200) | 41 | 1 |
| Causalité (une lecture par journée tirée) | 27, puis 28 en relance | 1 |
| Rejeu au tick (deux listes notées) | 2 | 1 |
| Stabilité | 1 | 1 (inchangé) |

- Pendant un jugement, ce que le juge a déjà fait inscrire pour le même champion n'est pas inscrit une deuxième fois. Seule
  l'inscription est omise : le gardien est toujours appelé et refuse toujours ce qu'il refusait (I28 le vérifie).
- Sans empreinte de champion, tout compte comme avant. Hors d'un jugement aussi (E4 inchangé).
- Chaque relance d'un juge ajoute encore un regard, et chaque juge le sien : le compteur ne regroupe pas par champion et par jour.
  C'est la prudence d'E4 ; le changer regarde `boucle.compte_essais`.
- Défauts remis : `un_seul_regard` sans effet (41, 11, 27 et 2 regards), ou qui oublie d'inscrire une plage nouvelle : I28 rate dans les deux cas.

**N5 : effet visible.** Le `.gitignore` que la machine à boucles pose dans `champions/` est retiré puis remis comme le reste. I16 et I23
attendent donc un fichier de plus parmi les copies retirées ; ils ratent si les fichiers cachés sont oubliés.

**Lancements.** D : 48 sur 48. I : 30 sur 30 ; I28 a ensuite reçu un contrôle de plus, et a été relancé seul (attrapé). E : 10 sur 11 (E2, comme avant).

**Restes signalés sans défaut.** I23, raté une fois chez le contre-vérificateur : passé à chaque lancement sain ici, cause toujours
inconnue. Les copies sous une autre forme (pickle, archive, lignes mélangées) ou hors du projet restent lisibles : limite écrite dans l'en-tête.

## Changements d'interface
- Regards : troisième élément (empreinte) et motif « champion <12> : … » ajoutés par les juges ; donner (étape, motif) suffit toujours.
- `rejouer_ticks.juger(..., empreinte_champion=None)` et `rejouer_ticks.regard_du_champion(regard, empreinte)` : nouveaux.
- `temoin` : nouvelles clés `ordres_moyens`, `refus_du_score`, `ordres_strategie`, `trades_strategie`, `raison` ; `COLONNES_GARDEES` = `score.COLONNES`.
- `temoin.py` en ligne de commande : le nombre de variantes est le plus grand de `essais.compte` et `essais.nombre_variantes`.
- `stabilite._motif` : nouveau texte ; un regard de stabilité se reconnaît à `MOTIF_REGARD` **dans** le motif, plus au début.
- `causalite.perturber_apres(..., horaire=True)` : nouveau réglage. `reproduire` : clé `compare_a` par fichier relancé.
- Registre du scellé : champ `indice` sur les regards sans empreinte.
- `moteur.simuler` : `ValueError` sur coûts illisibles.
- `rejouer_ticks.un_seul_regard()` : nouveau (à poser autour d'un jugement entier). Seuls les `juger_fichiers` le posent.
- `causalite` : les marchés donnés au générateur ne portent plus `mois_absents`.
- `reproduire` : liste du champion présente mais modifiée = refus ; `copies_mises_hors_d_atteinte` contient aussi `champions/.gitignore`.

## À faire ailleurs
- **portes** : exiger l'empreinte du champion dans les regards de ses pièces, avec le format ci-dessus ; lire `ordres_moyens`, pas
  `trades_moyens` ; accepter `compare_a` ; ne pas attendre un motif qui commence par `MOTIF_REGARD`. Les pièges G utilisent les listes
  fabriquées communes (`_liste_de_gains`, stop à 9,9 %, deux colonnes de plus). Je n'ai pas lancé G ; un essai séparé redonne les comptes de G14 (0, 2, 3).
- **ter** : `boucle.compte_essais` compte les regards du registre : un par jugement et par relance. Pour qu'un champion rejugé n'ajoute rien,
  regrouper par empreinte et par jour, comme `stabilite.rang_du_regard`. Donner l'indice au gardien quand `score.py` lit la zone. Rendre plus claire la raison d'un voisin
  refusé n'est pas urgent.
- **interdits** : décider du plafond de spread médian (10 pb) pour les indices à spread large aux frais × 1,5.
- **réunion** : relancer E dans le dépôt principal (E2) et les familles C et G, que je n'avais pas le droit de lancer.

## Décisions à noter dans docs/DECISIONS.md
- Un regard sur la zone de contrôle porte le nom et l'empreinte du champion ; sans empreinte, il compte au moins une fois par indice et par jour.
- De l'horaire habituel de la source, une stratégie ne lit que la journée en cours et les précédentes.
- Une relance est comparée à la copie gardée au couronnement quand la liste d'origine manque ; si la liste est là mais modifiée, la relance est refusée.
- Un jugement entier sur la zone de contrôle ajoute un seul regard au registre, quel que soit le nombre de tirages ou de journées relues.
- Le témoin ne reçoit pas de règle spéciale pour les pertes rares : l'essai n'a montré aucune fausse victoire.
- À trancher : SPN35 aux frais × 1,5 est refusé par le plafond de spread médian (limite réelle : 6,67 pb aux frais × 1).
