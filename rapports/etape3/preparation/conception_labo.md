# Conception du laboratoire de l'étape 3 : fabrique et réserve d'occasions
Base : `proposition_3.md`, la mieux notée des trois. Greffes : `proposition_1.md` et `proposition_2.md`, selon les trois critiques. Reprise après une relecture adverse (dernière section). Mots : **amorce** = les mois avant la fenêtre jugée ; **fenêtre jugée** = 2021-01-01 → 2025-12-01 (« long ») ou 2025-01-01 → 2025-12-01 (« court »), dernier jour exclu ; **u** = `u45` × prix, l'unité de volatilité du socle ; **SYM** = le nom d'un indice. Un nombre marqué *mesuré* vient d'un essai du projet, *compté* d'un calcul à partir de mesures, *estimé* de rien d'autre qu'un ordre de grandeur.
## Décisions du chef de projet sur ce texte (elles font foi)
Ce texte est adopté comme plan du laboratoire de l'étape 3 (`docs/DECISIONS.md`, D124 à D133). Quatre points diffèrent de la version rendue par l'équipe de conception ; ils sont déjà reportés dans le texte ci-dessous :
1. **Champion perdant (question A, D124).** Le rejeu au tick est coupé en deux lignes avant le gel des juges : la vérité du rejeu ne s'excuse jamais ; « score exact positif » s'excuse par la limite atteinte du §2, et seulement par elle. Les portes 2 et 3 peuvent donc s'ouvrir honnêtement avec un champion encore perdant, en le disant.
2. **Reculs annoncés (section 6.1, D131).** `part_journees_gagnantes` s'annonce aussi, par un compte sans gain des journées jouées. Restent sans annonce possible : la perte maximale et le gain sans les 5 % de meilleures journées.
3. **Liste jugeable (section 6.1, D131).** Une liste n'est présentée que si elle donne assez de décisions pour que les juges concluent.
4. **Les 12 variables hors de portée (question B, D127).** Elles restent de l'information, par choix et pas seulement par contrainte ; D117 est précisée ainsi.
La relecture adverse (20 défauts, tous traités) est dans `conception_relecture.md`.
## En bref
1. Une occasion est un **début** : la condition devient vraie à la fin d'une bougie d'une minute. Achat et vente sont deux signaux séparés.
2. Une règle est une **ligne de données**, avec une à quatre conditions sur les variables du socle. Python et MQL5 sortent de la même ligne.
3. La porte refait tourner le bot des milliers de fois. Le bot a donc **cinq réglages au plus**, même quand il joue cent signaux (section 2, « mode réserve »), et le socle doit garder ses calculs compilés.
4. Les variables sont calculées une fois par indice et par mois, puis gardées, une colonne par fichier.
5. Les issues utilisent trois sorties fixées d'avance (objectif = stop), nettes de tous les frais, pour toutes les minutes.
6. **Le tri se fait seulement sur l'amorce.** Pendant l'étape 3, les issues par signal de la fenêtre jugée ne sont même pas calculées.
7. Un signal est comparé aux autres minutes de même heure, même mois et même sens, sans sa propre journée.
8. Toute variante est inscrite au compteur **avant** d'être mesurée. Sans inscription, la mesure est refusée.
9. Un tour = une famille sur un indice. Le plan des tours est écrit avant le premier résultat.
10. La réserve a son propre critère d'entrée, distinct du champion : « gagnant » ou « porteur » (niveau A). Seul le niveau A compte pour la porte. Le « non tranché » (niveau B) est livré à part, avec sa part de bruit.
11. Douze tours sont un **minimum**. Les treize familles de la fiche passent toutes. La fin se montre par la couverture, la saturation, la puissance et le défi.
12. Un champion au score au tick nul ou négatif ne passe une porte que par la « limite atteinte » du §2, écrite avec ses preuves (D124). La vérité du rejeu (ordres retrouvés, ticks complets, score exact connu) ne s'excuse jamais.
13. 12 variables sur 103 ne peuvent pas être jouées par un bot jugé : elles servent d'information, jamais au bot.
14. **Cas le plus probable : le champion de l'étape 2 reste en place.** Ses pièces sont reprises telles quelles (section 6.5). La porte 3 est répétée sur marché fabriqué dans ce cas aussi, avec un chronomètre, avant le premier vrai tour.
15. Construction : le socle et le marché fabriqué d'abord, puis deux équipes à la fois, puis deux autres ; une relecture par quelqu'un d'autre finit le travail.
## 0. Ce que les juges imposent (lu dans le code, on n'y touche pas)
| Contrainte | Où | Effet sur le laboratoire |
|---|---|---|
| Le générateur reçoit le marché d'**un seul indice**, colonnes `sec, mo, mh, ml, mc, n, spread_source, agitation, demi, gliss` | `outils/causalite.py` | 91 variables sur 103 jouables ; `deseq1/5/15`, `cout_sigma`, `spread_hab3`, `autre1/5/15/60`, `avance1/5/15` hors de portée |
| Sans `config`, le générateur lit la sienne dans un fichier déclaré ; rien sous `donnees/` | idem | config du champion à un chemin fixe ; le cache n'est jamais lu par le bot |
| Chaque appel part d'un processus neuf | idem, `outils/rejouer_ticks.py`, relance des réglages | fonctions compilées gardées (`cache=True`) |
| Champion et chaque voisin relancés mois par mois, d'un seul tenant | `outils/porte.py` | le nombre de réglages fait la durée de la porte |
| Rejeu au tick : ordres retrouvés, ticks complets, score exact connu, **jamais excusé**. Score exact **positif** et ≥ 0,50 du score rapide : excusable par la limite atteinte seulement (D124, écrit par l'équipe « limite » avant le gel) | `outils/rejouer_ticks.py`, `porte.py` | un champion perdant ne passe que par `limite_atteinte.json`, ligne nommée, preuves citées |
| `essais`, `n_reglages_essayes`, `n_essais` additionnés ou surveillés dans tous les JSON de l'étape | `porte.py` | ces clés seulement dans le rapport d'un tour |
| Pendant un tour, rien ne change hors de `rapports/` et `docs/IDEES.md` | `outils/boucle.py` | règles écrites et committées **avant** l'ouverture ; choix du tour sous `rapports/etape3/` |
| Un essai d'étape 3 ne s'inscrit que si un tour d'étape 3 est ouvert ou est le dernier | `outils/essais.py` | aucune mesure sur le vrai marché hors d'un tour ouvert |
| Une ligne « Pièce : … » propre à l'étape est **négociable** ; une réserve à zéro occasion la rend fausse, et la limite atteinte peut l'excuser | `porte.py`, `_pieces_etape`, `_juger` (négociable par défaut), `limite_atteinte` | une réserve vide a une sortie honnête : inutile de la gonfler |
| Dans une config, le chemin d'un fichier du projet n'est pas un réglage ; son empreinte va au rapport | `outils/stabilite.py`, `_texte_permis`, `_textes` ; `porte.py`, `_appeler_regle` | des seuils figés peuvent vivre dans une table déclarée |
| Une stratégie qui ne regarde jamais les prix est refusée | `causalite.py` (`PART_CHANGE_MIN`) | une règle d'heure seule n'est pas jouable |
| Le candidat est jugé sur exactement les journées du champion | `boucle.py` | un indice à historique court ne peut pas affronter un champion « long » |
## 1. Qu'est-ce qu'une occasion ?
**Définition.** Une occasion est le quadruplet (indice, signal, sens, t_dec). Elle naît à la bougie finie `j` si la condition du signal est vraie en `j` et fausse en `j−1` (**front montant**). Elle dure un instant : il n'y a ni attente, ni ordre en suspens.

**Cas particuliers.**
- Une variable manquante (`NaN`) rend sa condition fausse. Elle ne devient jamais 0 ou −1.
- `j−1` est la bougie finie précédente de la série, même après une pause. Si l'état du signal y est inconnu (première bougie des données, variable manquante alors qu'on était dans la tranche), il n'y a pas de front. On ne devine pas.
- **La tranche d'heures fait partie de la condition**, avant le calcul du front. Hors tranche, la condition est fausse, et c'est un état connu. Une condition déjà vraie à l'ouverture de la tranche donne donc **une** occasion, à la première minute de la tranche. La même idée écrite avec `phase` donne le même résultat.
- Pas de réarmement (« attendre N minutes après la dernière occasion ») : ce serait une mémoire sans borne, donc un état caché. Un robot redémarré ne donnerait plus les mêmes signaux. La seule mémoire est l'état de la bougie d'avant, recalculé à partir des bougies.

**Instant de décision.** Le premier tick de la minute qui suit la bougie `j` (`t_dec` = le début de cette minute, colonne `t` de `barres.bougies_m1`). La seconde d'entrée est la première seconde cotée à partir de `t_dec`, dans les 60 s. Attention : `premier` dans ces bougies est un **rang** dans S1, pas une heure. Si le tick est suspect (règle de `docs/REGLES_PORTAGE.md`), la décision passe au tick suivant ; ces décisions retardées sont comptées.

**Information permise.** Les bougies finies jusqu'à `j`, l'heure du serveur, le calendrier connu d'avance. Interdits : la bougie en cours, le prix d'entrée dans la condition, toute quantité calculée sur la journée ou le mois entier, tout réglage choisi avec des dates postérieures à l'amorce.

**Admission.** L'occasion est gardée avec un motif si elle ne peut pas être jouée : `spread` (`calculs.spread_permis`) ou `fermeture` (`calculs.eligibles`). Le motif `fermeture` dépend de la durée maximale : il y a donc **un motif par sortie** (300, 900, 3 600 s), calculé à la lecture par `occ_formats.motif(sec_avant_fin, spread_ok, duree)`. L'occasion est comptée, jamais effacée. Une minute sans aucune cotation n'a pas de bougie, donc pas de décision : il n'y a rien à écarter.
**Rien n'est écarté à cause d'un silence de la source.** `t_trou` et `marche.fin_cotation` lisent l'avenir (écrit dans `labo/banc/calculs.py` et `labo/marche.py`). On garde seulement une marque « a traversé un silence », calculée après coup, qui n'enlève jamais une occasion. Une issue dont l'échéance dépasse les données est valorisée à la dernière cotation et **gardée** (D086) : l'écarter supprimerait des pertes.

**Chevauchements.**

| Où | Règle |
|---|---|
| Réserve | toutes les occasions sont gardées, même si elles se recouvrent |
| Même minute, même sens, plusieurs signaux | **une situation** (t_dec, sens), avec la liste de ses signaux ; elle compte pour une |
| Situations de même sens espacées de moins de 900 s (durée maximale **prévue** de la sortie « moyenne », jamais la durée réelle) | même **épisode**, de proche en proche ; le nombre d'épisodes par jour est toujours affiché à côté des occasions. L'épisode sert à compter et à pondérer, jamais à décider |
| Liste jugée | une seule position à la fois ; les deux sens à la même minute = aucun ordre ; entre signaux de même sens, l'ordre de la config |
| Tests | la journée est l'unité de preuve : on additionne par journée, puis on teste. Des trades qui se recouvrent ne comptent jamais comme indépendants |
## 2. Le langage des signaux
**Principe.** Une règle est une donnée lue par trois programmes : la mesure (masque sur le cache), le bot (générateur), l'écrivain MQL5. Aucun signal n'a de code à lui. Tout vit dans `labo/experiences/occasions/` (déjà un dossier de recherche pour `outils/empreintes.py`). Chaque fichier y porte le préfixe `occ_`, pour ne jamais prendre le nom d'un module réservé.

**Format d'une ligne** (`occ_regles.py`, à la manière de `variables.TABLE`) :
```python
Signal(
  alias="repli_a",                 # lettres et « _ » seulement, unique, jamais réutilisé
  hypothese="RET-9",               # identifiant du catalogue (ici inventé pour l'exemple)
  famille="retour",                # famille du catalogue
  sens=+1,                         # +1 achat, -1 vente ; l'autre sens est une autre ligne
  tranche="toutes",                # une des 9 tranches fermées du catalogue ; ses bornes sont dans TRANCHES, avec le fuseau
  conditions=(                     # 1 à 4, toutes reliées par ET
    C("score_z60", "<=", R("exces")),        # R(nom) : seuil réglable, lu PAR SON NOM dans la config
    C("pente240",  ">=", R("tendance")),
    C("phase",     ">=", F(1, "structure")), # F(valeur, origine) : constante ; origine = "structure" ou une fiche "N012"
  ),
  raison="une phrase : pourquoi un avantage pourrait exister",
  fiches=("N045",),
)
TRANCHES = {"toutes": None, "ouverture_us": ("America/New_York", "<HH:MM>", "<HH:MM>", "<source>")}   # bornes prises au catalogue
```
**Règles du langage.**
- Opérateurs `>=` et `<=` seulement. Pas de OU : deux branches font deux signaux.
- Une condition ne lit que des noms de `variables.TABLE`. Pas de calcul caché dans la règle, pas de fenêtre réglable.
- **Tout seuil choisi par la mesure est visible** : dans la config (mode court) ou dans la table figée qu'elle nomme (mode réserve). Une constante est permise seulement si elle est structurelle (0, 1, phase) ou donnée par une source. `occ_regles.constantes()` les liste toutes, et cette liste va dans le rapport de la porte. Les bornes de tranche y sont aussi.
- **Au moins une condition sur une variable de prix**, et cette condition doit être fausse sur 20 % au moins des minutes jouables de la tranche. Les variables d'horloge (`min_jour`, `min_heure`, `jour_sem`, `phase`, `min_seance`, `min_depuis_ouv`, `min_avant_ferm`, `trou_min`, `perdu60`, `perdu240`) ne comptent pas. Une règle d'heure seule est écrite avec `generable=False` : elle est mesurée comme information. Sa variante avec une condition de prix est une autre hypothèse.
- Un seuil réglable n'est jamais 0 : ±15 % de zéro ne bouge rien, et la stabilité ne jugerait rien.
- Le vérificateur `occ_regles.verifier()` refuse : variable inconnue, variable hors de portée sans `generable=False`, alias avec un chiffre, sens absent, aucune condition de prix sans `generable=False`, hypothèse absente du catalogue, deux lignes de même contenu, constante sans origine.

**Format de la configuration d'un bot, mode court** : un ou deux signaux, tous leurs seuils dans la config (aucun chiffre dans une clé ni dans un texte, sauf nom d'indice) :
```json
{"symbole": "US500",
 "signaux": ["repli_a"],
 "reglages": {"repli_a": {"exces": -1.7, "tendance": 0.4}},
 "sortie": {"amplitude": 4.0, "duree": 900},
 "risque": 0.005}
```
Les nombres de l'exemple ne sont pas des propositions. `amplitude` sert d'objectif **et** de stop, en u. Achat et vente d'une même idée : deux alias.

**Cinq réglages au plus** : `amplitude`, `duree`, `risque`, et deux seuils. Cela fait dix voisins. Le plafond monte, jusqu'à douze réglages au plus, seulement si la porte répétée (section 9) tient dans la durée permise. Une condition de trop se remplace par une constante sourcée, sinon la règle est coupée en deux.

**Mode réserve : un bot qui joue beaucoup de signaux** (tour « ensemble » de l'étape 3, puis étapes 4 à 8). Les seuils sont **figés à l'étape 3** dans `rapports/etape3/signaux_admis.json`. La config ne porte que des réglages communs :
```json
{"symbole": "US500", "signaux_admis": "rapports/etape3/signaux_admis.json",
 "reglages": {"severite": 1.0}, "sortie": {"amplitude": 4.0, "duree": 900}, "risque": 0.005}
```
```json
{"empreinte_reserve": "sha256", "fenetre": ["2019-08-20", "2021-01-01"],
 "signaux": [{"alias": "repli_a", "rang": 1, "niveau": "A porteur", "sortie_retenue": "moyenne",
   "seuils": {"exces": {"valeur": -1.7, "rarete": 0.10, "echelle": [[0.07, -1.9], [0.10, -1.7], [0.14, -1.5]]}}}]}
```
- `rarete` = part des minutes jouables de l'amorce où cette condition, prise seule, est vraie. `echelle` = le seuil pour d'autres raretés, lu sur l'amorce, sans regarder un gain ; interpolation droite entre deux points ; elle couvre les sévérités 0,75 à 1,25.
- Seuil joué = échelle lue à `rarete / severite`. À 1, c'est le seuil figé. Une sévérité de 1,15 rend **toutes** les conditions réglables plus rares ensemble ; 0,85, plus fréquentes. Les constantes ne bougent pas. Un seuil donné par une source reçoit sa rareté mesurée sur l'amorce.
- Quatre réglages, donc **huit voisins, que le bot joue 10 ou 100 signaux**. Le seuil de l'IA de l'étape 4 en ajoute un.
- Ce que la stabilité ne voit plus : la fragilité d'**un** seuil. Elle est jugée avant, une fois par signal, à l'admission (seuils ±15 %, section 6.4), et la table entière est affichée dans le rapport de la porte avec son empreinte. C'est une limite écrite, pas une protection égale.
- Aucune étape suivante ne retouche un seuil de cette table. Le changer = une nouvelle table, un tour, des essais comptés.

| Porte, selon les signaux joués | Deux seuils par signal dans la config | Mode réserve (8 voisins) |
|---|---|---|
| 10 signaux | 46 voisins : 4,8 à 6,9 h | 1,5 à 2,5 h |
| 50 signaux | 206 voisins : 18 à 28 h | 2,0 à 2,9 h |
| 100 signaux | 406 voisins : 36 à 53 h | 2,0 à 2,9 h |

(*Compté* sur le budget ci-dessous : 0,8 à 1,0 h fixe, 5 à 8 min par voisin, et 1,5 à 3 min de plus par relance quand presque toutes les variables sont lues. Au-delà de 50 signaux, la durée ne monte plus : ce sont les variables qui coûtent, pas les conditions.)

**Le bot** (`occ_generateur.py`, mode court ; `occ_generateur_reserve.py`, mode réserve, même cœur, un fichier déclaré de plus), sur le modèle de `labo/banc/generateur.py` :
```
decider(m, config=None)            exactement deux paramètres ; config absente -> rapports/etape3/config_champion.json
  1. bougies_m1(m) -> variables lues par les règles et leurs lignes internes, rien d'autre
  2. conditions ET tranche -> front montant -> spread, fermeture (pour la durée de la sortie du bot)
  3. deux sens à la même minute -> aucun ordre ; sinon premier signal de la config (ou plus petit « rang » de la table)
  4. etiquettes.echelle pour les durées -> une position à la fois -> moteur.simuler -> vers_table -> calculs.retenir
  rend t_dec, sens, tp, sl, duree_max, fraction
decider.fichiers = ("rapports/etape3/config_champion.json",) (+ signaux_admis.json en mode réserve) ; decider.portefeuille = {"max_positions": 1}
decider.elan_jours = l'historique exigé par le socle (14 journées et 2 400 bougies), en journées ouvrables, prouvé par la causalité (≤ 120)
```
Les réglages sont lus par leur nom exact. La table des règles est du code : elle n'a pas besoin d'être déclarée. La config d'un candidat vit dans `rapports/etape3/tours/t<tour>_config.json` ; elle n'est copiée dans `config_champion.json` qu'après son couronnement, donc un candidat perdant ne l'écrase jamais. Les réglages sont **fixes** pour toute la période : la zone de contrôle utilise donc les mêmes, sans rien rechoisir.

**Socle compilé et gardé (préalable à tout).** Aujourd'hui `variables._boucle` se recompile à chaque processus neuf : 1,6 s pour une variable, 25,6 s pour toutes, puis 3 s de calcul (*mesuré* par un critique). `labo/portable/generer.py` écrira une boucle par primitive, au niveau du module, en `cache=True`. Elle doit être égale **au bit près** à l'écriture d'aujourd'hui, et la batterie du socle (34 min) est refaite. Il n'y a pas de deuxième socle écrit à la main. Le juge de causalité laisse passer les fichiers compilés de `__pycache__` (lu dans son code) ; un essai doit le confirmer.

**Ajouter une variable.** Une ligne dans `variables.TABLE`. **Ajouter une primitive** : Python + MQL5 + essai d'égalité + batterie, par lots, entre deux tours. Toute hypothèse du catalogue avec `primitives_a_ecrire` attend son lot ; les lots suivent l'ordre du plan des tours.

**MQL5.** `occ_mql5.py` écrit depuis la même table un fichier `.mqh` : conditions, front, tranches, réglages en `input`. Preuve : mêmes signaux que Python sur un marché fabriqué, 0 différence. Aucune ligne MQL5 n'est écrite à la main.
## 3. Le cache des variables
**Zone.** Tout avant 2025-12-01. Chaque lecture passe par `zones.exiger_mois` et `zones.charger_marche` (3 mois au plus d'un bloc). La zone de contrôle et le scellé sont refusés par le programme avant toute ouverture de fichier, et un essai le prouve.

**Indices.** L'indice du robot et **un** challenger à historique long. Deux autres au plus si le plan le demande, pas treize.

**Le code est celui du bot.** Le cache est rempli depuis la couche S1 par la même fonction que `decider`, pour les 91 variables jouables. Sur des mois tirés au hasard (graine écrite), il est comparé au bit près au socle calculé depuis les ticks. Ainsi le tri et le bot ne peuvent pas diverger.
```
donnees/occasions/v1/<SYM>/<AAAA>_<MM>/
    t_dec.npy        int64      début de la minute de décision
    jour.npy         int32      journée de séance
    prix.npy  demi.npy  u.npy   float64    prix de référence, demi-spread, unité en points
    sec_avant_fin.npy int32     secondes avant la fin utilisable (marche.limites, connue à la décision), -1 si fermé
    spread_ok.npy    bool       calculs.spread_permis ; le motif (0 jouable, 1 spread, 2 fermeture) se calcule à la lecture, par sortie
    v_<nom>.npy      float64    une par variable jouable (91), NaN gardés
    fiche.json
donnees/occasions/v1/<SYM>/information/<AAAA>_<MM>/v_<nom>.npy    les 12 variables hors de portée, à part, jamais lues par une règle jouable
donnees/occasions/v1/<SYM>/issues/<AAAA>_<MM>/                    section 4 ; amorce seulement pendant l'étape 3
```
```json
{"version": "v1", "symbole": "US500", "mois": "2020-03", "lignes": 0, "colonnes": ["t_dec"], "fini": true,
 "empreintes": {"socle": "sha256", "construction": "sha256", "moteur_et_couts": "sha256", "donnees_du_mois_et_de_l_elan": "sha256"},
 "sha256_colonnes": {"t_dec": "sha256"}, "duree_s": 0.0, "ecrit_le": "AAAA-MM-JJTHH:MM:SSZ"}
```
**Écriture.** Dossier provisoire à côté, relecture, puis renommage : un mois est entier ou absent. Une relance ne refait que les mois absents. **Lecture** : une empreinte différente = refus, avec la commande qui refait. Le programme ne répare jamais en silence. On lit les colonnes utiles seulement (`mmap`), jamais les 91 d'un coup.
**Second indice** : relu dans les ticks, seulement par `bougies.du_laboratoire`, et seulement dans `information/`.
**Taille** (*compté*) : environ 22 Mo par mois, 1,7 Go par indice long, 0,2 Go d'issues d'amorce. Le dossier `donnees/` n'est pas dans git ; la commande qui le refait y est.
## 4. Les issues d'une occasion
**Trois sorties, fixées avant toute mesure**, objectif = stop :

| Nom | Objectif et stop | Durée maximale |
|---|---|---|
| courte | 2 u | 300 s |
| moyenne | 4 u | 900 s |
| longue | 8 u | 3 600 s |

Pourquoi : la distance suit à peu près la racine de la durée, donc les trois sorties ont une difficulté comparable ; ces points existent dans l'échelle du banc (`MULT`, `HORIZONS`). Avec objectif = stop, le win rate ne se fabrique pas : une petite cible et un grand stop donnent un beau taux et une perte (`docs/recherche/SYNTHESE.md`, 1.2). Ce sont des **mesures**, pas les sorties finales : l'étape 5 les cherchera.

**Calcul.** `etiquettes.echelle` une fois par bloc, pour toutes les minutes et les deux sens ; un signal n'est ensuite qu'un masque. Entrée à l'ask et sortie au bid (ou l'inverse), glissement du stop et code « fermé aussitôt » compris, avec le modèle de coûts gelé (`labo/marche.py`). Chaque mois est lu avec cinq jours de suite, pour que la fin d'un mois ne passe pas pour une fin des données. Fichiers par sortie et par sens :
```
issues/<AAAA>_<MM>/<courte|moyenne|longue>_<achat|vente>_pnl.npy     float64  points nets de tout
                                                        _code.npy    int8     codes de l'échelle : 0 invalide, 1 objectif, 2 stop, 4 temps, 7 fermé aussitôt
                                                        _duree.npy   int32    secondes jusqu'à la sortie
                                                        _alourdi.npy float64  pnl si le coût d'un aller est multiplié par 1,5
                                                        _fin_donnees.npy bool échéance non atteinte : valorisé à la dernière cotation
                                                        _silence.npy bool     marque après coup (`calculs.traverse_silence`), jamais un filtre
issues/<AAAA>_<MM>/fiche.json                           comme section 3, plus "sorties": [["courte", 2, 300], ...], "scenario": "base"
```
**Unités.** Points gardés en brut. On en déduit : pb du prix = 10 000 × pnl / prix ; `R` = pnl / distance du stop ; pb du capital avec la taille de `calculs.fraction` (risque 0,005 et levier de l'indice, D065). Les tableaux montrent les trois.

**Accord avec les moteurs.** L'échelle ne connaît ni le stop sur saut, ni l'heure limite, ni « ouvert » (`labo/etiquettes.py`, `issue`). `occ_formats.py` porte donc la table de `outils/verif_moteur.py` :

| Code du moteur | 0 | 1 | 2 et 3 (stop sur saut) | 4, 5 (fin de séance) et 6 (ouvert) | 7 |
|---|---|---|---|---|---|
| Code de l'échelle | 0 | 1 | 2 | 4 | 7 |

La comparaison se fait sur les décisions **admises pour la durée de la sortie**, contre `moteur.simuler(..., sans_limite=True)`, après cette table : écart de 1e-4 point au plus (cumuls en `float32`), mêmes codes réduits, mêmes durées. Un second essai vérifie que, sur ces décisions, le moteur avec et sans heure limite rend la même chose. Une issue finie par la fin des données est reconnue par `t_ech` resté à sa valeur de départ. Sa durée brute est fausse (32 767 s) : `occ_issues.py` la remplace par le temps jusqu'à la dernière cotation, et la marque. La liste jugée ne vient **que** du générateur et du moteur. L'accord avec le tick est mesuré deux fois : à la répétition de la section 9, puis par `outils/rejouer_ticks.py` sur chaque champion, **le jour de son couronnement**, pas à la porte.

**Le verrou le plus sûr.** Pendant l'étape 3, `occ_issues.py` refuse toute date de la fenêtre jugée : le fichier n'existe pas, donc personne ne peut le regarder. Il est fabriqué après la porte 3, à la livraison du jeu, par une commande qui n'affiche que des comptes de lignes et des empreintes. Aucun programme `occ_` n'importe `labo/banc/jeu.py`, dont le jeu contient ces années.

**Gardé pour la suite.** Étape 4 : pnl, code, durée, `fin_connue`. Étape 5 : `t_dec`, prix, u, sens ; ils suffisent pour relancer n'importe quelle sortie. Étape 6 : `sec_avant_fin`, `spread_ok`, épisodes et entonnoir.
## 5. Les mesures par signal et par tranche
### 5.1 Fenêtres
| Historique | Amorce (tri et réserve) | Fenêtre jugée (liste du bot par les juges, rien d'autre) |
|---|---|---|
| long | 2019-08 → 2020-12 (17 mois, moins l'élan du socle) | 2021-01-01 → 2025-12-01 |
| court | 2024-03 → 2024-12 (10 mois, moins l'élan) | 2025-01-01 → 2025-12-01 |

Dans la fenêtre jugée, pendant l'étape 3 : **aucun gain par signal, par heure ou par année**. On n'y voit que le verdict et les mesures globales que les juges rendent sur la liste du candidat. Quand cette liste ne joue qu'un signal, c'est bien le gain de ce signal qui est vu, par blocs s'il est couronné (`outils/stabilite.py`) : le signal est alors marqué « vu au jugement du tour N » (section 7). Compter les occasions (sans leur issue) y est permis : c'est ce que demande `occasions_par_jour`. L'amorce est coupée en **six blocs** de durée égale. Elle ne sert ni à choisir les sorties, ni à changer le critère d'entrée.
### 5.2 Ce qui est mesuré, pour chaque (signal, sens, variante, sortie)
| Mesure | Calcul |
|---|---|
| occasions, situations et épisodes par jour | toutes les journées de séance au dénominateur, zéro compris |
| gain net moyen | pb du prix, R, pb du capital |
| **écart** | gain net moyen moins celui du **témoin horaire** : toutes les minutes jouables **pour cette sortie**, du même mois, de la même demi-heure, du même sens, **sans la journée du signal** |
| valeur p | test par blocs sur les **sommes par journée** (`stats.p_student_par_blocs`, bootstrap), une fois pour le net et une fois pour l'écart ; corrigée par `stats.p_sidak` du nombre de variantes de ce signal |
| win rate, et win rate d'équilibre | équilibre réel = perte moyenne / (gain moyen + perte moyenne), sur les trades gagnants et perdants observés ; le théorique à côté |
| part de journées gagnantes ; gain sans les 5 % de meilleures journées | mêmes définitions que le juge du score |
| stabilité | nombre de blocs sur 6 où l'écart est positif ; signe aux seuils ±15 % |
| coût alourdi | gain net si le coût est multiplié par 1,5 |
| **plus petit effet visible** | (z du seuil corrigé + z de 80 % de puissance) × écart-type par journée / √journées, ramené au trade. Écrit même quand rien n'est trouvé |
| recouvrement | part des situations déjà prises par un signal de la réserve, à 5 minutes près, même sens |
| par tranche, jour de semaine, mois | **nombre d'occasions seulement. Aucun gain n'est calculé ni affiché par case avant la porte 3** : une case qui paraît bonne, retestée sur les mêmes mois, aurait une valeur p flattée. Les heures d'une hypothèse viennent du catalogue |

Le témoin est net, comme le signal : le spread change beaucoup avec l'heure, et un tri sur le brut choisirait des heures chères. La journée du signal en est retirée, sinon le témoin contient le signal et l'écart est faussé.
### 5.3 L'entonnoir (amorce)
`{"vues": n, "filtres": [{"nom": "spread", "supprimees": n}, …], "prises": n}`, pour la variante retenue, dans l'ordre : situations vues (tranche comprise), spread, fermeture, sens opposés, position déjà ouverte. Vues moins supprimées = prises. À l'étape 3, il ne contient que des **comptes** : le gain supprimé par « fermeture » dirait ce que valent certaines heures. L'étape 6 ajoutera `gain_supprime_pb`, que sa porte exige (`porte.py`, `_entonnoir`).
### 5.4 Grilles, inscription et compte des essais
- Seuils candidats : la valeur d'une source s'il y en a une ; sinon trois niveaux de rareté sur l'amorce (la condition est vraie sur 20 %, 10 % ou 5 % des minutes jouables). Ce sont des conventions de fréquence, choisies sans voir un gain. Les seuils d'un même signal changent ensemble.
- Grille par défaut : deux raretés × trois sorties = 6 variantes. **Maximum 12** par signal et par sens.
- L'ordre est obligatoire : tour ouvert → grille écrite → `essais.noter(3, origine, n, empreinte=…)` → mesure. `occ_mesures.py` cherche la ligne dans le journal et **refuse de mesurer** si elle manque. Une panne reste comptée ; une reprise ne recompte pas (même empreinte).
- Après la mesure, une **seconde ligne** porte les Sharpe journaliers, dans la forme du banc de l'étape 2 (`etape2._inscrire_les_sharpes`) : `essais.noter(3, "<origine> : Sharpe des N variantes", 1, sharpes=triés, jours=journées de l'amorce, empreinte=sha256(empreinte de grille | empreinte du fichier de mesures))`. `n` vaut **1**, donc rien n'est compté deux fois. L'empreinte est **différente** de celle de la grille, sinon le compteur rendrait la première ligne et perdrait les Sharpe ; elle évite un doublon après une reprise. Les Sharpe viennent de `score.calculer` (D096), donc d'une liste d'ordres par variante. Ce calcul n'est pas chronométré : M1 le mesure sur 120 variantes.
- Limite : ces Sharpe portent sur l'amorce. La machine ne reconnaîtra donc pas une variante rejouée plus tard sur la fenêtre jugée. C'est pourquoi `variantes_triees` suit le jeu jusqu'à l'étape 4 (section 7).
- Plafonds : **120 variantes par tour**, signaux de bruit compris (12), soit 18 signaux-sens, ou 9 hypothèses à deux sens. Pour l'étape : **120 × le nombre de tours de mesure du plan**, soit 2 520 pour 21 tours, 3 000 au plus. Pourquoi c'est supportable : la correction suit le logarithme du nombre. Le seuil à 5 % passe de 4,03 écarts-types pour 1 800 variantes à 4,11 pour 2 520 et 4,15 pour 3 000 (*compté*).
- **Le nombre de tours est recalculé quand le catalogue arrive**, par `occ_couverture.py --plan`, avant le tour 1. Toutes les hypothèses à gain « élevé » ou « moyen » doivent y tenir. S'il en déborde, des tours de complément s'ajoutent (section 6.2). Si 3 000 ne suffit pas, les hypothèses « moyen » passent à une seule rareté (10 %), donc 3 variantes. Si cela ne suffit toujours pas, le plafond monte à ce que demandent « élevé » et « moyen », et le plan écrit la nouvelle barre. Seules des hypothèses « faible » peuvent rester « non essayées, faute de budget ».
- Les voisins servant à la stabilité ne sont pas inscrits (D087) : ils ne peuvent jamais devenir candidats.
- **Variante retenue d'un signal : une règle unique, écrite avant le tour 1.** Parmi les variantes d'au moins 100 occasions, la plus petite valeur p de l'écart (non corrigée) ; à égalité, le plus d'occasions par jour ; puis le plus petit rang dans la grille. Aucune variante à 100 occasions : `retenue` = null, état « trop rare ». Le critère d'entrée, la liste du tour et les seuils figés n'utilisent que cette variante. Un essai la recalcule depuis le fichier de mesures.
### 5.5 Format d'une mesure, `rapports/etape3/mesures/t<tour>_<alias>.json`
```json
{"tour": 0, "alias": "repli_a", "hypothese": "RET-9", "famille": "retour", "indice": "US500", "sens": 1, "tranche": "toutes",
 "fenetre": ["2019-08-20", "2021-01-01"], "journees": 0, "empreinte_grille": "sha256", "empreinte_cache": "sha256", "variantes_triees": 6,
 "variantes": [{"seuils": {"exces": 0.0}, "sortie": "moyenne", "occasions_par_jour": 0.0, "situations_par_jour": 0.0, "episodes_par_jour": 0.0,
   "net_pb": 0.0, "net_R": 0.0, "net_capital_pb": 0.0, "temoin_pb": 0.0, "ecart_pb": 0.0, "p_net": 1.0, "p_ecart": 1.0, "p_net_corrigee": 1.0, "p_ecart_corrigee": 1.0,
   "borne_basse_net_pb": 0.0, "win_rate": 0.0, "win_rate_equilibre": 0.0, "win_rate_equilibre_theorique": 0.0, "part_journees_gagnantes": 0.0,
   "jour_sans_5pct_meilleurs_pb": 0.0, "blocs_positifs": 0, "voisins_meme_signe": true, "net_couts_alourdis_pb": 0.0, "plus_petit_effet_visible_pb": 0.0}],
 "retenue": 0, "recouvrement": {"situations_neuves": 0.0, "plus_proche": "alias ou null", "part_commune": 0.0},
 "entonnoir": {"vues": 0, "filtres": [], "prises": 0}, "occasions_par_case": {"tranche": {}, "jour": {}, "mois": {}}, "etat": "voir 6.4"}
```
`essais`, `n_essais` et `n_reglages_essayes` y sont interdits : un essai du laboratoire balaie tous les JSON de l'étape et échoue s'il les trouve hors d'un rapport de tour.
## 6. Les tours
### 6.1 Ce qu'est un tour
**Un tour = une famille du catalogue sur un indice.** Son nom d'approche est « <famille ou situation> sur <indice> », sans numéro ni empreinte : c'est ce nom qui permet à la machine de reconnaître deux échecs identiques. Un tour teste plusieurs signaux de sa famille, mais présente **une** liste.

**Déroulement.** (1) Règles committées, cache prêt. (2) `boucle.py ouvrir` avec le pari. (3) Grilles inscrites. (4) Mesures sur l'amorce. (5) Une règle fixe désigne la liste. (6) Le bot produit la liste sur la fenêtre jugée. (7) Le juge compare. (8) `boucle.py fermer`. (9) Mise à jour de la réserve, de la couverture et de `docs/IDEES.md`.

**Le pari, écrit avant**, `rapports/etape3/tours/t<tour>_pari.json` :
```json
{"famille": "retour", "indice": "US500", "approche": "retour sur US500", "idee": "RET-9", "hypotheses": ["RET-9"], "alias": ["repli_a"],
 "temoins_de_bruit": ["bruit_retour_a", "bruit_suite_a"], "variantes_prevues": 0,
 "pari": "phrase : ce qui doit être vrai, avec la mesure et son seuil", "abandon": "phrase : ce qui fera abandonner la famille",
 "changement": null, "mesures_en_recul": [], "reculs_acceptes": null}
```
**Reculs : une règle, appliquée avant l'ouverture, écrite dans le plan.** Une liste gagnante qui recule sur une mesure non annoncée est annulée (`boucle.py`, `_juger_candidat`), et l'annonce est ensuite refusée pour cette approche (D119). Avant le premier tour de chaque famille, `occ_tour.py --frequence` compte donc, **sans aucun gain**, les trades par jour de chaque variante jouable de sa grille sur l'amorce (une position à la fois, durée maximale prévue : c'est un minimum). Il compare avec le champion, dont les mesures sont au journal :
1. si **une** variante jouable au moins a moins de trades par jour que le champion : `trades_par_jour` et `gagnants_par_jour` sont annoncés ;
2. si le champion joue des objectifs plus petits que ses stops, son win rate d'équilibre dépasse celui de nos sorties (objectif = stop) : `win_rate` est annoncé aussi. C'est de la géométrie, connue sans mesure ;
3. si **une** variante jouable au moins joue moins de journées que le champion (compte des journées avec au moins un trade, sans aucun gain) : `part_journees_gagnantes` est annoncée aussi (changement du chef de projet, D131 : le §2 dit que le gain du jour tranche ; sans cela un bot gagnant mais plus sélectif ne remplacerait jamais un champion perdant qui joue tous les jours) ;
4. `perte_max` et le gain sans les 5 % de meilleures journées ne sont **jamais** annoncés : ce sont les gardes de qualité. Une liste annulée à cause d'elles est un vrai non, cité dans le rapport.
Les nombres comparés et la raison vont dans le pari. L'annonce est la même pour tous les tours de la famille sur cet indice.

**Liste désignée**, par une règle écrite d'avance : parmi les signaux jouables admis (niveau A), chacun avec sa variante retenue, la borne basse du gain net journalier en pb du capital la plus haute sur l'amorce ; à égalité, le plus d'épisodes par jour. Si aucun n'est admis, la **« liste du pari »** : même classement parmi les variantes retenues de tous les signaux jouables du tour, hors bruit, avec cette mention. Un second signal du même tour s'ajoute seulement s'il améliore cette borne sur l'amorce, garde la même sortie et tient dans les cinq réglages. **Une liste n'est présentée que si elle est jugeable** (changement du chef de projet, D131) : un compte sans gain, sur l'amorce, vérifie avant l'ouverture qu'elle donne assez de décisions pour que la causalité et les témoins concluent (minimums lus dans ces juges) ; sinon le signal reste dans la réserve, mais ne fait pas une liste à lui seul.
**Champion** : la machine à boucles seule le décide. Si le gagnant a un score nul ou négatif, le rapport écrit « gagne en s'abstenant » : ce n'est pas un avantage.

**Bruit.** Chaque tour de mesure porte deux signaux sans avantage par construction, un de type retour, un de type suite. Le langage de la section 2 ne sait pas les écrire : ce sont des **masques** fabriqués par `occ_bruit.py`. Il prend les minutes d'occasion d'un vrai signal du tour et déplace chaque journée entière vers une autre journée du même mois, tirée avec une graine écrite. La fréquence et l'horloge sont donc gardées, le lien avec le prix est rompu. `bruit_…` est un préfixe réservé : `occ_reserve.py`, `signaux_admis.json` et la désignation de la liste refusent ces noms. Ils sont inscrits, comptés, passés au même critère « comme si », puis affichés ; leurs valeurs p n'entrent pas dans le calcul du taux de fausses découvertes.
**Seuil de pause, chiffré avant le tour 1.** L'étalonnage sur marché fabriqué donne `q`, la part des signaux de bruit que le critère A laisse passer. Après `n` signaux de bruit, le tour est mis en pause dès que le nombre d'admis `k` a moins de 1 % de chance d'être atteint avec ce `q` (loi binomiale). Exemple si `q` = 1 % : pause à 2 admis jusqu'à 12 signaux de bruit, à 3 de 20 à 40 (*compté*). La table complète est dans `plan_des_tours.json`. Si `q` dépasse 5 %, le critère est durci (taux de 5 %) et étalonné de nouveau, avant le tour 1.
**Chaîne trouvée fautive** : tous les signaux admis depuis le tour 1 deviennent « suspendus », la cause est corrigée avec son essai, et les mêmes grilles sont mesurées de nouveau : même empreinte de grille, donc rien n'est recompté (sauf la ligne des Sharpe, un essai), puisqu'aucun choix ne s'ajoute. Un champion couronné reste celui des juges : ils ne dépendent pas de cette chaîne. **Chaîne trouvée saine** : la recherche de la cause est écrite, et les tours reprennent.
### 6.2 Le plan, écrit avant tout résultat (`rapports/etape3/plan_des_tours.json`)
| Tours | Contenu |
|---|---|
| 1 | reprise du champion de l'étape 2 comme point de départ (`--premier`), aucun tri |
| 2 à 14 | **les treize familles de la fiche**, une par tour, sur l'indice du robot |
| 15 | « ensemble » : tous les signaux A joués par un seul bot en mode réserve, sévérité 1, sortie « moyenne ». Un essai, aucune grille. Il demande deux signaux A au moins ; sinon il n'est pas ouvert |
| 16 à 19 | quatre familles sur un challenger à historique long : les quatre premières du classement ci-dessous, fixées avant le tour 2 |
| 20 et 21 | défi : ce que des relecteurs neufs proposent |
| 22 et 23 | complément : hypothèses « élevé » ou « moyen » qui débordaient d'un tour, sous un nom d'approche qui dit la situation ; ou panne |

Soit 21 tours de mesure au plus (2 à 14, 16 à 23), hors « ensemble ». Le nombre de tours de complément est recalculé sur le catalogue réel (section 5.4). Ils se glissent entre deux familles différentes : la machine impose une autre famille après trois tours sans progrès dans la même.
**Familles difficiles, traitées d'avance.**
- « Avance ou retard face aux autres indices » : ses variables sont hors de portée du juge de causalité. Le tour a lieu, mesure pour **information**, et se ferme sans candidat, avec sa raison écrite. Il n'est pas un tour « jugé ». Une hypothèse de cette famille qui n'utilise que l'indice du robot est jouable et passe normalement.
- « Saisonnalité par heure et par jour » : les règles d'heure seules sont de l'information ; la liste vient des variantes avec une condition de prix.
- Une famille sans aucune hypothèse testable au catalogue n'a pas de tour. Sa raison vient de `raison_non_testable`, fiche par fiche.

Le challenger n'est utile que s'il peut être jugé sur les mêmes journées : si l'indice du robot est « long », il doit l'être aussi. Si l'indice du robot est « court », les tours du challenger se jugent aussi sur 2025, et le rapport le dit.

**Ordre des hypothèses.** Score = gain attendu (élevé 3, moyen 2, faible 1) ÷ coût (faible 1, moyen 2, élevé 3), d'après le catalogue. À égalité : la fréquence, puis l'identifiant. Les familles passent dans l'ordre de la somme de leurs cinq meilleures, sans deux tours de suite sur la même. Les occasions doivent couvrir le matin **et** l'après-midi des États-Unis, ainsi qu'au moins une tranche européenne : le plan le montre dans un tableau famille × tranche. Aucun rang ne vient d'un souvenir de marché. Les témoins négatifs du catalogue (bloc E) servent d'essais et sont placés dans les tours de leur famille.

**Deux échecs identiques** (même famille, même indice, sans changement important écrit) : on change de famille. Trois tours de la même famille sans progrès : même règle.
**Changement d'indice** : après la treizième famille, jamais avant, même si rien n'est admis. Un indice change la donnée, pas le critère.
**Un tour du défi couronne un nouveau champion** : le défi est à refaire, la porte l'exige. Des tours de défi s'ajoutent alors au plan, dans le même format.
### 6.3 Rapport d'un tour, `rapports/etape3/tours/t<tour>.json`
```json
{"tour": 0, "etape": 3, "famille": "retour", "indice": "US500", "approche": "retour sur US500", "pari": "tours/t<tour>_pari.json",
 "essais": 0, "bruit": {"signaux": 2, "admis": 0}, "mesures": ["mesures/t<tour>_repli_a.json"],
 "liste": {"origine": "signal admis | liste du pari | ensemble | champion repris | aucune", "config": "tours/t<tour>_config.json", "table": "tours/t<tour>_ordres.parquet", "score_pb": 0.0},
 "gagne_en_s_abstenant": false, "verdict_demande": "", "verdict": "", "lecon": "phrase", "reserve": {"entrees": [], "non_tranches": []},
 "durees_s": {"mesure": 0.0, "liste": 0.0, "comparaison": 0.0}}
```
`essais` = les variantes inscrites pendant ce tour, bruit compris. C'est le **seul** endroit où ce mot apparaît.
### 6.4 Le critère d'entrée dans la réserve
Il est figé avant le tour 1, mesuré une seule fois par signal, sur sa variante retenue et sur l'amorce seulement. Il est distinct du titre de champion.

| État | Conditions |
|---|---|
| **A gagnant** | conditions de « porteur » **et** gain net > 0 avec p nette corrigée < 5 % |
| **A porteur** | ≥ 100 occasions ; écart > 0 ; p de l'écart tenue au taux de fausses découvertes de 10 % sur **toute** la réserve et tous les signaux déjà mesurés ; ≥ 4 blocs sur 6 ; voisins ±15 % de même signe ; pas un doublon ; mais le net n'est pas prouvé positif |
| **B non tranché** | pas A ; ≥ 100 occasions ; **écart moyen > 0 et ≥ 4 blocs sur 6 positifs** ; pas un doublon ; mais la preuve manque |
| refusé | tout le reste : écart nul ou négatif, ou moins de 4 blocs positifs. Le rapport écrit à côté le plus petit effet visible : « refusé » ne veut pas dire « rien n'existe » |
| doublon | plus de 80 % de situations communes avec un signal déjà admis ; le plus ancien reste, sauf si le nouveau le contient |
| trop rare | moins de 100 occasions sur l'amorce |
| non générable | utilise une des 12 variables hors de portée, ou aucune condition de prix : mesuré à part comme information, jamais dans une liste ni dans `occasions_par_jour` |
| non essayée | donnée absente, primitive impossible à écrire, ou budget atteint (hypothèse à gain « faible » seulement), avec la raison |
| suspendu | admis par une chaîne trouvée fautive, en attente d'une nouvelle mesure |

Le taux de 10 % est recalculé à chaque tour sur toutes les valeurs p déjà obtenues : un signal A peut donc redescendre en B. Il est **étalonné avant le tour 1** sur des tables de bruit dont les signaux sont liés entre eux, puis ne bouge plus. Le mot **« prouvé »** est réservé à ce qui passe un juge du projet : un signal de la réserve est « admis », jamais « prouvé ».

**Ce que vaut le niveau B.** Un signal sans aucun avantage y entre environ **31 fois sur 100** (*compté* : six blocs tirés au hasard, moyenne positive et quatre blocs positifs). Le niveau B n'est donc une preuve de rien. Il ne compte **nulle part** : ni dans `occasions_par_jour`, ni dans une liste jugée, ni dans la preuve de fin. La réserve affiche toujours, à côté du nombre de B, la part des signaux de bruit que B aurait laissés passer. Il est livré à l'étape 4 dans un groupe à part, et elle est jugée avec et sans lui.
Pourquoi si peu de certitudes : avec les ordres de grandeur de la fiche 00 (amplitude / spread de 70 et de 33), voir un avantage d'un spread demande environ 16 000 trades sur l'amorce en sortie courte sur NAS100, et 3 600 sur US500 (calcul de la relecture, refait).

`rapports/etape3/reserve.json`, relançable et déclaré dans `relances` :
```json
{"empreinte_juges": "sha256", "sha256_champion": "sha256", "periode": ["2021-01-01", "2025-12-01"], "indice": "US500",
 "familles": ["retour"], "occasions_par_jour": 0.0, "episodes_par_jour": 0.0,
 "niveau_b": {"occasions_par_jour": 0.0, "signaux": 0, "part_du_bruit_qui_y_entrerait": 0.0}, "bruit": {"mesures": 0, "admis_comme_si": 0},
 "variantes_triees": 0, "faux_attendus": 0.0, "critere": {"occasions_min": 100, "taux": 0.10, "blocs": 4, "doublon": 0.80},
 "signaux": [{"alias": "repli_a", "hypothese": "RET-9", "famille": "retour", "sens": 1, "etat": "A porteur", "seuils": {}, "sortie": "moyenne", "tour": 0, "mesure": "mesures/…json"}]}
```
`occasions_par_jour` et `familles` ne comptent que le **niveau A** : les situations jouables pour la sortie retenue d'au moins un de leurs signaux, dans la période du champion.
**Si le niveau A est vide**, `familles` = [] et `occasions_par_jour` = 0. La ligne « Pièce : réserve d'occasions mesurée » est alors fausse. Elle est négociable (`outils/porte.py`, `_pieces_etape` et `_juger`) : `limite_atteinte.json` la nomme, avec les preuves des tours jugés. Ce n'est donc pas une impasse, et personne n'a de raison de gonfler la réserve. L'étape 4 travaille alors avec les décisions du champion, le groupe B et les entrées que l'IA trouve elle-même (sa fiche le demande).
### 6.5 Rendre la porte 3 passable honnêtement
**Branche « champion hérité » : aucun candidat ne bat le champion repris de l'étape 2.** C'est le cas le plus probable, et il a son chemin complet.

| Pièce de `rapports/etape3/` | D'où elle vient |
|---|---|
| `champion.json` | `occ_pieces.py --herite` recopie la fiche de l'étape 2, met `etape` à 3, et pointe la liste nommée par `etat.json`. Refus si une empreinte diffère |
| générateur, configuration, modèles, décisions | ceux de l'étape 2 (`labo/banc/champions/etape2_<SYM>.py`, contrat du point 3 de la mission B2b), sans un octet changé |
| voisins, avec leurs `config` et leurs modèles | les listes de l'étape 2, par leur chemin. **Rien n'est réappris pour écrire la fiche** : la période est la même (D108) |
| liste et décisions de la zone de contrôle | celles de l'étape 2 : même champion, même liste, donc même rang de regard pour la stabilité |
| `relances` | celles de l'étape 2, plus `reserve.json` |
| `reserve.json`, `couverture.json`, `defi.json`, limite atteinte | propres à l'étape 3, faits par les programmes `occ_` |
- Si l'empreinte globale des juges a changé depuis la porte 2, on refait d'abord la porte 2.
- **Durée** : celle de la porte 2 du même champion, plus la relance de la réserve. Un champion sans apprentissage : 1,5 à 3 h. Avec apprentissage, la porte refait elle-même les voisins : comptez 2 à 4 h de plus (*mesuré* pour les voisins, *estimé* pour l'ensemble). La répétition de la porte 2 (mission B2b, point 8) donnera la vraie durée.
- Le témoin, la causalité et le rejeu de ce champion existent depuis l'étape 2. Le tour 1 les relit et ne les refait pas ; la porte, elle, les relance.
- Le bot de règles le mieux classé reste décrit dans la couverture, mais il n'est pas champion.
- Équipe : M3b. Répétition : section 9.
- **Si aucun bot ne bat le hasard, ou si le score exact du champion reste nul ou négatif** : après 12 tours jugés, 4 familles et 2 indices, `limite_atteinte.json` nomme les lignes négociables (témoin, alternatives, plateau, correction des essais, stabilité, réserve vide, **score exact positif**, D124), l'explique en 80 caractères au moins et donne les rapports des tours **jugés**, sur deux indices. Un tour sans liste n'est pas « jugé » : d'où la liste du pari.
- **Ce qui ne s'excuse jamais** (D124) : un rejeu au tick qui ne retrouve pas les ordres du champion, des ticks manquants, un score exact rejeté. Le laboratoire ne contourne rien et n'invente pas de champion. Un champion perdant passe en le disant : la porte l'affiche, `VERDICT.md` le reprend en tête, et l'étape 10 exige toujours un résultat positif pour « VALIDÉ ».
- Chaque candidat gagnant subit le jour même témoin, causalité et rejeu au tick. Un défaut découvert à la porte coûterait plusieurs tours.
- **Zone de contrôle.** Si le champion est neuf, `occ_pieces.py` l'y fait tourner, avec les mêmes réglages, une seule fois, quand le défi est fini, avec le regard déclaré que le juge demande. Personne ne regarde ce résultat avant, et il ne sert à rien choisir.
### 6.6 « Aussi optimisée que possible » : la preuve
`rapports/etape3/couverture.json` :
```json
{"hypotheses": {"RET-9": {"famille": "retour", "tranches": ["toutes"], "indices": ["US500"], "etat": "un état de 6.4", "raison": "phrase", "tour": 0}},
 "comptes_par_etat": {}, "familles": {"<une des treize>": {"etat": "mesurée | information | sans hypothèse testable", "tour": 0, "raison": ""}}, "tranches_sans_occasion": [], "saturation": [{"tour": 0, "situations_neuves": 0.0}],
 "plus_petit_effet_visible_pb": {"retour": 0.0}, "faux_attendus": 0.0, "admis": 0}
```
L'étape s'arrête quand **toutes** ces lignes sont vraies : (1) chaque hypothèse d'étape 3 du catalogue a un état et une raison, **chacune des treize familles a été mesurée**, ou mesurée pour information seulement (rien de jouable), ou n'a aucune hypothèse testable, avec sa raison écrite, et aucune hypothèse « élevé » ou « moyen » n'est « non essayée, faute de budget » ; (2) les minimums de la porte sont atteints ; (3) les deux dernières familles apportent moins de 5 % de situations neuves, ou n'admettent rien ; (4) la puissance est écrite : « aucun avantage de plus de x pb par trade dans cette famille », jamais « rien n'existe » ; (5) un signal planté de taille connue est retrouvé ; (6) le niveau A dépasse les faux attendus (10 % des admis), ou le rapport dit que non ; (7) le défi est fait après le dernier couronnement. Douze tours passés ne prouvent rien seuls. `occ_couverture.py --fin` vérifie ces lignes et refuse de déclarer la fin si l'une manque ; aucune phrase ne la remplace.
## 7. Ce qui passe à l'étape 4
**Le jeu**, écrit après la porte 3 par `occ_livrer.py` : une ligne par **situation**. `donnees/occasions/v1/jeu/<SYM>/<AAAA>_<MM>.parquet` :

| Colonnes | Type | Sens |
|---|---|---|
| `situation` | texte | `SYM_t_dec_sens`, unique |
| `t_dec`, `jour`, `tranche`, `sens` | int64, int32, texte, int8 | |
| `s_<alias>` | bool | une par signal A ou B |
| `n_signaux`, `n_familles`, `niveau` | int8, int8, texte | meilleur niveau des signaux présents |
| `episode`, `poids` | int64, float64 | poids = 1 / nombre de situations de l'épisode (900 s, section 1). **Interdits comme variables du modèle** : la taille d'un épisode se connaît après coup. Ils servent à pondérer et à compter |
| `prix`, `demi`, `u` | float64 | pour refaire toute sortie à l'étape 5 |
| `sec_avant_fin`, `spread_ok` | int32, bool | bruts, connus à la décision |
| `<sortie>_motif` | int8 | 0 jouable, 1 spread, 2 fermeture ; un par sortie. Les situations non jouables restent dans le jeu, sans être jouées |
| `rang_cache` | int32 | rang de la minute dans le cache du mois : les 91 variables y sont lues, jamais recopiées |
| `<sortie>_pnl`, `_code`, `_duree`, `_alourdi`, `_fin_donnees`, `_silence` | comme section 4 | trois sorties, dans le sens de la situation ; aucune n'est une variable du modèle |
| `<sortie>_fin_connue` | int64 | seconde où l'issue est connue |
| `pli`, `zone` | texte | `zone` : « amorce » (a servi à admettre les signaux) ou « fenetre_jugee ». Aucune ligne n'est appelée « neuve » |

Les signaux sont fixés **avant** que les issues de la fenêtre jugée existent. `jeu/fiche.json` donne empreintes, comptes et liste des signaux. Rien d'autre n'est affiché à la livraison.

**La fraîcheur se tient par signal**, dans `jeu/fiche.json` : `"fraicheur": {"repli_a": {"vu_au_jugement": [4], "regle_proche_etape_2": "nom de la règle, ou null"}}`.
- `vu_au_jugement` : les tours où une liste jouant ce signal a été jugée. Son gain de 2021-2025 a donc été vu, seul ou mêlé.
- `regle_proche_etape_2` : une règle de `labo/banc/signaux.py` qui a la même situation et le même sens, ou plus de 50 % de minutes communes sur l'amorce (compte sans gain). L'étape 2 a classé ces règles sur ces années (`rapports/etape2/signaux/USTEC_long.json`).
- L'étape 4 affiche ses résultats **avec et sans** les signaux qui portent une de ces marques. Et même sans marque, ces années ont servi à choisir l'indice : elles sont « moins usées », jamais « neuves ».

**Plis pour la suite.** Long : test 2021, 2022, 2023, 2024, 2025, chacun appris sur tout ce qui précède. Court : test par trimestre de 2025. Une ligne sert à apprendre seulement si sa `fin_connue` précède le début du test, avec en plus une séance entière d'écart. Les plis et les validations sont ceux du banc de l'étape 2 (`labo/banc/etape2.py`, `plis`) :

| Protocole | Test | Validation (seuil, arrêt) | Touche l'amorce ? |
|---|---|---|---|
| long | 2021 | juillet à décembre 2020 | **oui : règle neutre** |
| long | 2022 à 2025 | les six mois avant le test | non |
| court | janvier à mars 2025 | novembre et décembre 2024 (deux mois) | **oui : règle neutre** |
| court | avril à juin 2025 | février et mars 2025 | non |
| court | juillet à septembre, puis octobre et novembre 2025 | mai et juin, puis août et septembre 2025 | non |

**Règle neutre** : là où la validation tombe dans les mois qui ont admis les signaux, elle serait flattée. Aucun seuil d'IA n'y est réglé ; on joue si le gain net prévu est > 0, écrit d'avance. Un seul pli est touché par protocole. En court, le premier pli apprend sur environ sept mois, moins l'élan du socle : c'est peu, et le rapport le dit.

**Report des essais.** Le compteur repart à l'étape 4 pour une idée neuve, mais l'IA profite du tri de l'étape 3. Le jeu porte donc `variantes_triees`, et l'étape 4 affiche toujours, à côté du chiffre du juge, la probabilité déflatée recalculée avec les variantes des étapes 3 **et** 4. Le juge n'est pas modifié.

**Interdits de l'étape 3.**
1. Aucun modèle appris, aucune note de confiance, aucune pondération ajustée sur les issues. 2. Aucune autre sortie que les trois, aucun stop suiveur, aucune sortie partielle.
3. Aucun filtre ajouté après avoir vu un résultat, sans nouvelle hypothèse comptée. 4. Aucune heure, aucun jour retiré ni ajouté d'après la mesure ; aucun gain par case avant la porte 3. 5. Aucune taille variable, aucune martingale, aucune moyenne à la baisse.
6. Zone de contrôle fermée jusqu'aux pièces de la porte ; scellé fermé toujours. 7. Aucun gain par signal des années jugées, hors le verdict des juges sur la liste d'un tour. 8. Aucune ligne d'un juge ou d'un moteur gelé modifiée.
## 8. Marche et coupures
Une seule commande : `python3 -m labo.experiences.occasions.occ_marche --suite`. Elle fait **une** action, l'écrit, puis s'arrête. Un petit script la rappelle sous l'un des deux verrous. L'état se **déduit des fichiers** et du journal, jamais d'une mémoire à part : mois de cache absents → mesures absentes → liste → comparaison → fermeture → réserve et couverture. Chaque action **du laboratoire** dure moins de 20 minutes, s'écrit dans un fichier provisoire puis se renomme, et peut être tuée à tout moment. `--etat` dit où on en est sans rien lancer.
**Exceptions, faites d'un seul tenant.**

| Action | Durée | Si elle est coupée |
|---|---|---|
| causalité d'un champion | 24 min (admis par D120 e) | on la refait en entier ; aucun essai de plus |
| témoin d'un champion | 15 min | idem |
| porte 3 | 1,5 à 3 h, plus si apprentissage | on la refait en entier ; aucun essai de plus. Les lectures de la zone de contrôle d'une même journée comptent pour un seul regard ; **reprise un autre jour, c'est un regard de plus au registre** (D120 f), même si la stabilité garde son rang. La porte se lance donc le matin, pour finir le même jour |

**Lancer une porte de plus de deux heures** : exactement comme la porte 2, qui rencontre la même limite avant nous. L'étape 3 ne s'ouvre pas tant que ce lancement n'a pas été réussi une fois.
**À deux.** Verrou 1 : le tour. Verrou 2 : le cache du mois ou de l'indice suivant, ou les juges du champion. Jamais deux tours ouverts, ni deux programmes qui écrivent le même dossier. Pas plus de deux fils par programme.
**Résultats tôt.** Seule l'amorce est nécessaire pour trier : les 17 mois de l'indice du robot sont faits en premier. Puis le cache des années jugées se remplit pendant que les premiers tours trient.
**Tri rapide.** Avant une grille entière, un compte sans aucune issue, sur trois mois d'amorce tirés au hasard : trop rare, jamais vrai, toujours vrai, doublon. Il ne regarde pas de gain, donc rien n'est à compter. Il n'y a **pas** de tri du gain sur échantillon : la mesure complète est presque gratuite et un échantillon n'ajouterait que du bruit.
## 9. Les essais du laboratoire
Tout tient dans `occ_essais.py`, qui finit par « TOUT TIENT » ou nomme l'échec. Aucun ne lit le vrai marché.

| Essai | Attendu |
|---|---|
| Signal planté (gagnant net connu) | admis « A gagnant », gain retrouvé dans son intervalle |
| Porteur planté (avantage réel, moins que les frais) | « A porteur », jamais « gagnant » |
| Signal qui s'éteint après deux blocs | refusé par les blocs |
| Bruit pur léger | **une** table fabriquée, puis 200 tirages d'issues sans avantage, avec des signaux de retour et de suite liés entre eux : au moins un admis dans 10 % des tirages au plus |
| Bruit pur complet | trois marchés entiers, chaîne complète jusqu'au verdict : aucun gagnant |
| Seule l'heure compte | gain qui dépend de l'heure seulement : écart nul, refusé |
| Journée du signal dans le témoin | la version fautive donne un écart faux, la bonne non |
| Lecteur d'avenir | une règle qui lit la bougie `j+1` est refusée par `causalite`, et le cache tronqué donne d'autres valeurs |
| Occasion double | même minute, deux signaux : une situation, un ordre ; signal copié : « doublon » |
| Front | condition vraie 30 minutes : une occasion ; `NaN` au milieu : pas de faux front ; condition déjà vraie à l'ouverture de la tranche : une occasion, la même qu'avec `phase` |
| Silence de la source | un trou ajouté **après** la décision ne change ni les occasions, ni leur motif, ni les comptes ; seule la marque change |
| Motif par sortie | à 30 min de la fermeture : jouable en 300 et 900 s, pas en 3 600 s |
| Variante retenue | recalculée depuis le fichier de mesures : la même |
| Refus | grille non inscrite ; `essais` hors d'un rapport de tour ; un nom `bruit_…` dans une réserve, une table ou une liste |
| Sharpe au journal | relus après coup : autant que de variantes ; reprise sans doublon ; compte = grille + 1 |
| Règle sans prix | refusée comme jouable ; forcée, `causalite` la refuse aussi |
| Mode réserve | sévérité 1 = seuils figés au bit ; 0,85 et 1,15 changent la liste ; 2, 10, 50 et 100 signaux chronométrés |
| Fin de couverture | une des treize familles « faute de budget » : fin refusée |
| Coût oublié | prix immobile : chaque aller-retour perd exactement spread et frais, à 1e-4 point près |
| Échelle contre moteur | 10 000 ordres admis au hasard, moteur sans heure limite : écart ≤ 1e-4 point, mêmes codes après la table de la section 4 ; fin des données marquée, durée corrigée |
| Bot contre cache | mêmes `t_dec` et sens que les masques, 0 différence |
| MQL5 contre Python | 0 différence sur le marché fabriqué |
| Socle compilé gardé | égal au bit ; deuxième appel neuf sans compilation, lectures fermées du juge actives |
| Cache périmé, mois coupé, deux programmes | refus ; reprise exacte ; un seul écrit |
| Zones | 2025-12 et après refusés partout ; issues d'une année jugée refusées avant la livraison |
| Mutations | **une par protection** : on la casse exprès dans une copie, et l'essai correspondant doit échouer |

**La répétition de la porte.** Avant le premier vrai tour, la porte 3 **entière** passe en bac à sable (fiche, contrôle, voisins, relances, réserve, défi, couverture) avec quatre faux champions :
1. bot en mode court, cinq réglages, dix voisins, gagnant : la porte s'ouvre ;
2. le même, négatif au tick : refusé sans limite atteinte ; ouvert par la limite atteinte quand la ligne du score positif y est nommée avec ses preuves ; jamais ouvert si le rejeu lui-même est faux (ordres non retrouvés, ticks manquants) ;
3. bot en mode réserve, vingt signaux, huit voisins ;
4. **champion hérité avec modèles appris**, repris du bac à sable de la répétition de la porte 2 (mission B2b, point 8), réserve A vide : la porte s'ouvre par la limite atteinte, avec la ligne de la réserve citée.

Chaque ligne est chronométrée. Cette durée fixe le nombre de réglages permis : au-delà de 3 h, un champion **neuf** en mode court passe à quatre réglages (un seul seuil).

**Aucun vrai tour avant** : porte 2 passée, juges gelés, catalogue réuni, plan calculé sur ce catalogue et committé, batterie `occ_essais` et répétition de la porte réussies.
## Décisions à noter
Le chef de projet donne les numéros : D121 paraît déjà réservé par une autre équipe. Forme : choix | écarté | raison.
1. Occasion = front montant, tranche comprise dans la condition, sans réarmement | condition vraie à chaque minute ; attente de N minutes | la première répète la même situation ; la seconde crée un état caché, sans borne.
2. Achat et vente = deux signaux | miroir automatique | les sources montrent que le miroir n'est pas acquis ; chaque sens se mesure.
3. Règle = donnée, 1 à 4 conditions en ET, dans `labo/experiences/occasions/` | une fonction par signal ; nouveau dossier `labo/occasions/` | une seule écriture pour Python et MQL5 ; un nouveau dossier demanderait de toucher à un juge.
4. Un ou deux signaux : tous les seuils dans la config, cinq réglages au plus. Beaucoup de signaux : seuils figés dans une table déclarée et un seul réglage de sévérité | tous les seuils dans la config (18 à 28 h de porte pour 50 signaux) ; facteur commun partout | la porte reste faisable ; la fragilité de chaque seuil est jugée à l'admission.
5. Socle : boucles écrites par `generer.py`, compilées et gardées | module rapide à part ; laisser tel quel | une deuxième écriture peut diverger ; la recompilation ajoute des heures à la porte.
6. Cache : une colonne `float64` par fichier et par mois, calculée par le code du bot depuis S1 | `.npz` par mois ; calcul depuis les ticks | lire peu de colonnes sans tout charger ; le tri voit ce que le bot verra.
7. 12 variables hors de portée rangées à part, jamais dans une liste jugée | les utiliser quand même ; les oublier | le juge les refuserait ; le même juge sert jusqu'à l'étape 8 : elles restent de l'information, ce qui précise D117.
8. Trois sorties symétriques (2 u/300 s, 4 u/900 s, 8 u/3 600 s) | une seule ; une grille | une seule cache une idée trop lente ; une grille fait le travail de l'étape 5 et multiplie les essais.
9. Tri et réserve sur l'amorce seulement ; issues des années jugées non calculées à l'étape 3 | admission année par année ; années 2021-2023 montrées | l'IA de l'étape 4 garde des années moins usées ; un fichier absent ne se regarde pas.
10. Témoin horaire net, même mois, même demi-heure, sans la journée du signal | même journée ; gain brut | la journée contient le signal ; le spread change avec l'heure.
11. Grille ≤ 12, 120 variantes par tour, 120 × tours de mesure pour l'étape (2 520 prévues), inscrites avant la mesure | 1 800 ; 4 000 ; inscription après | 1 800 laissait des familles de côté ; la barre ne monte que de 4,03 à 4,11.
12. Réserve : 100 occasions, 10 % de fausses découvertes sur l'ensemble, 4 blocs sur 6, voisins, doublon à 80 % | seuil par famille ; gain net seul | par famille, les faux s'additionnent ; un porteur sert à l'IA.
13. Niveau B livré à part, avec signe positif et 4 blocs sur 6 ; il ne compte pas pour la porte | le jeter ; le compter avec A | 17 mois ne voient pas un petit avantage, mais B laisse passer un bruit sur trois.
14. Plan : 13 familles + ensemble + 4 sur un challenger long + défi + complément | 8 familles ; indice choisi au fil des résultats | la fiche impose les treize ; rien n'est choisi après avoir vu.
15. « Liste du pari » présentée même si rien n'est admis | fermer sans candidat | un tour sans liste n'est pas « jugé » et ne prouve rien pour la limite ; le rang de comparaison perdu est accepté.
16. Reculs de fréquence annoncés par une règle de comptage sans gain, win rate par géométrie, la part de journées gagnantes par le compte des journées jouées (D131), les deux gardes de qualité jamais | aucun recul par défaut ; trois partout ; au cas par cas | un vrai progrès ne se perd pas, et les gardes de qualité restent.
17. Premier pli de l'étape 4 sans seuil réglé | régler dans l'amorce | ces mois ont servi à admettre les signaux.
18. Report affiché des variantes de l'étape 3 à l'étape 4 | ne rien dire ; changer le juge | l'IA hérite du tri ; les juges ne bougent pas.
19. Socle et marché fabriqué, puis deux équipes, puis M3a et M3b après la réunion du banc B2b, qui n'est pas modifié | une seule équipe M3 ; étendre `labo/banc` | une seule mission serait trop grosse ; le banc est attaché à l'étape 2.
20. Champion hérité : pièces de l'étape 2 reprises par leur chemin, rien de réappris pour la fiche | refaire toutes les pièces ; forcer un bot de règles | même champion, même période, mêmes juges : la porte relance déjà tout.
21. Réserve A vide : zéro écrit, ligne excusée par la limite atteinte | compter B ; bloquer le projet | le juge le permet, et le chiffre reste vrai.
22. Aucun filtre ni motif tiré d'un silence de la source | motif « trou » | il lirait l'avenir.
23. Aucun gain par tranche, jour ou mois avant la porte 3 | l'afficher ; compter chaque case regardée | ne pas voir est plus sûr que corriger.
24. Variante retenue = plus petite valeur p de l'écart, puis la plus fréquente, puis le rang | choisir après avoir vu ; plus grand gain net | une règle unique, refaite par un essai.
25. Une règle jouable a au moins une condition de prix | accepter l'heure seule | le juge de causalité refuserait le champion.
26. Fraîcheur tenue par signal, le mot « neuve » disparaît | une étiquette par ligne | une liste à un signal montre son gain des années jugées.
27. Seuil de pause du bruit : loi binomiale à 1 %, taux tiré de l'étalonnage | « plus souvent que prévu » | décidé avant de voir.
28. Tour « ensemble » de tous les signaux A | ne le mesurer qu'à l'étape 6 | sinon, l'effet d'ensemble ne serait vu nulle part, et l'étape 4 n'aurait pas de base.

**Questions A à D : tranchées ici.** Le chef de projet peut revenir dessus avant le gel des juges, pas après.
- **A.** *Revue par le chef de projet (D124).* Aucun champion positif au tick : après des tentatives nombreuses et variées, les portes 2 et 3 s'ouvrent par la limite atteinte, ligne nommée et preuves citées ; la vérité du rejeu ne s'excuse jamais. Raison : le §2 demande de continuer avec la meilleure version, et la fiche de l'étape 3 prévoit elle-même qu'un signal simple ne couvre pas les frais (« c'est le rôle de l'étape 4 »). La première réponse (portes fermées tant qu'aucun bot n'est positif) bloquait le projet à l'étape 2.
- **B.** Les 12 variables hors du marché donné à la causalité ne sont pas jouées par le bot, de l'étape 3 à l'étape 8. Elles sont mesurées pour information. Une note doit le préciser dans D117. *Confirmé par le chef de projet (D127)* : ce sont aussi les variables qui dépendent le plus du flux de la source (nombre et sens des ticks, spread simulé, retard entre deux flux) ; un bot qui ne lit que les bougies d'une minute de son indice et l'horloge se transporte mieux du laboratoire au compte.
- **C.** Le « bot sans IA » que la porte 4 fait battre est le dernier champion couronné avant l'étape 4 (`porte.py`, `_ia_contre_sans_ia`), **même s'il contient déjà un modèle**. La nouvelle IA devra donc battre ce champion-là. Le rapport montre en plus l'écart avec les mêmes signaux joués sans filtre : c'est ce chiffre qui répond à la fiche.
- **D.** Porte de plus de deux heures : même lancement que la porte 2, éprouvé avant l'ouverture de l'étape 3 (section 8).
## Missions de construction
Toutes : travail dans une copie à part ; français simple ; aucun fichier d'un juge, d'un moteur, de `labo/banc/` ni d'une autre équipe modifié ; aucune vraie donnée de la fenêtre jugée mesurée ; commandes de moins de 10 minutes ou reprenables ; rapport court avec les commandes et leurs sorties.

**Ordre** : M0 → (M1 **et** M2 en même temps) → (M3a **et** M3b en même temps), après la réunion de B2b → M4. M2b, la traduction du catalogue, commence dès que le catalogue est livré et que M2 a fixé le langage. M3a et M3b n'échangent que par les formats de `occ_formats.py` ; la répétition de la porte vient en dernier, quand les deux sont réunies.
### M0. Socle gardé, contrat et marché fabriqué (une personne ; bloque tout)
- But : supprimer la recompilation ; écrire les formats des sections 2 à 7 dans un module que tous importent (table des codes, motif par sortie, variables d'horloge, `signaux_admis.json` et pièces de la porte compris) ; donner aux autres un marché fabriqué commun ; mesurer un appel neuf.
- À elle : `labo/portable/generer.py`, `labo/portable/variables.py` et les fichiers qu'il produit ; `occ_formats.py` (noms, types, chemins, vérificateurs) ; `occ_fabrique.py` : marché fabriqué sur l'amorce et la fenêtre jugée, avec des effets plantés **réglables** (gagnant, porteur, éteint après deux blocs, heure seule, bruit, silence de la source, deux indices), et bac à sable complet. Il s'inspire de `labo/banc/essais_banc.py` (`_fabriquer`, `monde_fabrique`) sans le modifier. **À lire** : `docs/REGLES_PORTAGE.md`, `rapports/etape3/preparation/socle_portable.md`, `outils/causalite.py` (lectures fermées, processus neuf), `labo/banc/generateur.py`.
- À prouver : égalité au bit pour les 103 variables ; batterie du socle « TOUT TIENT » ; deuxième processus neuf sans compilation, avec les lectures fermées du juge ; durée d'un mois et de 59 mois, mesurées ; chaque effet planté retrouvé à sa taille par un calcul direct, et le bruit sans avantage. **Interdits** : changer une valeur ou un nom du socle, ou ce que calcule son MQL5 ; écrire une seconde version à la main.
### M1. Cache, issues, mesures (équipe A)
- But : sections 3, 4 et 5, témoin horaire, puissance, variante retenue, Sharpe au journal et signaux de bruit compris.
- À elle : `occ_cache.py`, `occ_issues.py`, `occ_mesures.py`, `occ_bruit.py`, `occ_essais_mesures.py`. **À lire** : `labo/banc/zones.py`, `labo/banc/calculs.py`, `labo/barres.py`, `labo/etiquettes.py`, `labo/moteur.py`, `outils/verif_moteur.py`, `outils/stats.py`, `outils/essais.py`, `labo/banc/etape2.py` (`_inscrire_les_sharpes`), D086, D087, D096.
- À prouver : échelle contre moteur ; silence sans effet ; motif par sortie ; variante retenue ; Sharpe relus et **120 variantes notées par le juge, chronométrées** ; étalonnage du critère et taux `q` du bruit ; signal planté, porteur, éteint ; bruit léger ; heure seule ; témoin sans la journée ; coût oublié ; cache périmé et coupé ; grille non inscrite ; zones. Cache réel seulement une fois tout cela passé. **Interdits** : calculer une issue de la fenêtre jugée ; écrire un gain par tranche, jour ou mois ; importer `labo/banc/jeu.py` ; charger plus de trois mois.
### M2. Règles, bot, MQL5 (équipe B) ; M2b. Traduction du catalogue (une personne écrit, **une autre** relit chaque règle contre sa fiche)
- But : section 2, modes court et réserve ; puis chaque hypothèse d'étape 3 traduite en signaux, ou marquée non testable avec sa raison ; lots de primitives, avec leur jumelle MQL5.
- À elle : `occ_regles.py`, `occ_generateur.py`, `occ_generateur_reserve.py`, `occ_mql5.py`, `occ_essais_regles.py`. **À lire** : `labo/banc/generateur.py`, `outils/stabilite.py`, `outils/causalite.py`, `docs/REGLES_PORTAGE.md`, `docs/recherche/catalogue_etape3.json`, `docs/recherche/SYNTHESE.md`.
- À prouver : bot = masque du cache ; MQL5 = Python ; lecteur d'avenir refusé ; front et `NaN` ; dix voisins (mode court) et huit voisins (mode réserve) acceptés par la stabilité et par la porte ; durée pour 2, 10, 50 et 100 signaux ; règle sans prix refusée ; règles interdites refusées ; règles proches de l'étape 2 déclarées ; relecture signée, 100 % des lignes. **Interdits** : un seuil venu de la mémoire ; une constante sans origine ; regarder un gain. Elle ne modifie le socle que par lots, après M0.
### M3a. Tours, réserve, couverture, marche, plan (équipe C ; après M1, M2 et B2b)
- But : sections 6.1 à 6.4, 6.6 et 8.
- À elle : `occ_tour.py`, `occ_reserve.py`, `occ_couverture.py`, `occ_marche.py`, `occ_essais_tours.py`.
- Livrables : `rapports/etape3/plan_des_tours.json` calculé sur le vrai catalogue (ordre, plafond, règle des reculs, table de pause du bruit, critère étalonné) ; `reserve.json`, `signaux_admis.json` et `couverture.json` produits en bac à sable. **À lire** : `outils/boucle.py`, `outils/comparer.py`, `outils/essais.py`, `labo/banc/tour_etape2.py`, D109, D110, D114, D119, D120.
- À prouver : un tour fabriqué ouvert, coupé, repris, fermé ; deux échecs identiques reconnus ; recul annoncé par la règle, et liste gagnante moins fréquente couronnée ; bruit tenu dehors, pause au seuil écrit ; réserve A vide écrite à zéro ; fin refusée si une famille manque ; tour sans candidat de la famille « avance ou retard » ; clés interdites ; mutations de ses protections. **Interdits** : ouvrir un vrai tour ; modifier `labo/banc/` ; écrire hors de `rapports/` pendant un tour ; annoncer un verdict que la machine n'a pas inscrit.
### M3b. Pièces, défi, limite, livraison, répétition de la porte (équipe D ; en même temps que M3a)
- But : sections 6.5, 7 et 9.
- À elle : `occ_pieces.py` (champion neuf et `--herite`, contrôle compris), `occ_defi.py` (dossier des relecteurs, puis `defi.json` avec les familles regroupées), `occ_limite.py` (`limite_atteinte.json`, tiré de ce que la porte affiche, refusé si une ligne fausse n'est pas négociable), `occ_livrer.py`, `occ_essais.py` (qui appelle les batteries des autres), `occ_essais_porte.py`. **À lire** : `outils/porte.py`, `outils/stabilite.py`, `outils/reproduire.py`, `outils/rejouer_ticks.py`, `labo/banc/pieces.py`, les programmes et le rapport de B2b, D099, D106, D108, D118, D120.
- À prouver : **les quatre répétitions chronométrées de la porte 3**, champion hérité avec modèles compris ; fiche héritée refusée si un octet a changé ; aucun regard inscrit deux fois le même jour ; bruit complet ; livraison du jeu sans aucun gain affiché, fraîcheur par signal ; plis et validations de la section 7. **Interdits** : lire la vraie zone de contrôle ; modifier `labo/banc/` ou un juge ; écrire un chiffre à la main dans une pièce.
### M4. Relecture : par quelqu'un qui n'a rien écrit : casser chaque protection, refaire trois mesures à la main, relire le plan des tours et le critère d'entrée. Elle rend « bon pour le premier tour » ou la liste des défauts. Elle ne corrige pas elle-même.
## Budget
| Travail | Durée | Origine |
|---|---|---|
| Variables de l'amorce, un indice long (17 mois) | 1 à 3 min | compté sur 2,2 s par mois *mesuré*, plus la lecture de S1 |
| Variables, 76 mois d'un indice | 5 à 10 min | idem (180 s pour six ans *mesuré*, plus les écritures) |
| Issues de l'amorce, un indice | 3 à 6 min | estimé |
| Mesure d'une grille de 120 variantes, bootstrap compris | 2 à 5 min | estimé |
| Sharpe de 120 variantes par le juge du score (une liste d'ordres chacune) | 4 à 20 min | estimé, 2 à 10 s par liste ; M1 le mesure. Il tourne sous le second verrou, pendant la liste du bot |
| Liste du bot sur 59 mois | 3 à 6 min | compté, socle gardé |
| **Un tour complet** | **15 à 25 min**, 40 si les Sharpe sont lents | compté |
| Juges d'un nouveau champion | témoin 15, causalité 24, rejeu 4 min | mesuré à l'étape 2 |
| 23 tours et 3 à 5 couronnements | 8 à 13 h de machine ; 19 h au pire | compté (23 × 15 à 25 min, ou 40 ; 43 min par couronnement) |
| Batterie `occ_essais` | moins de 30 min, coupable en morceaux, hors répétitions de la porte | objectif |
| **Porte 3, champion hérité sans apprentissage** | **1,5 à 3 h** | estimé ; B2b le mesurera à la porte 2 |
| **Porte 3, champion hérité avec apprentissage** | **2 à 4 h de plus** | voisins mesurés, total estimé |
| Porte 3, mode court, 5 réglages (10 voisins) | 1,7 à 2,3 h | compté par un critique ; à mesurer |
| Porte 3, mode réserve, 4 réglages (8 voisins) | 1,5 à 2,9 h selon les signaux | compté |
| Même porte sans le socle gardé | + 3,3 h (10 voisins) | compté |
| Disque, deux indices | environ 4 Go, puis 1 Go à la livraison | compté |
| Mémoire | moins de 2 Go par programme | objectif |

Premier résultat utile : environ une demi-heure de machine après l'ouverture du tour 2. Les durées des équipes ne sont pas estimées : rien ne permet de les mesurer.
## Risques et ce qui n'est pas prouvé
1. **Il se peut qu'aucun signal ne gagne après frais.** Aucune source lue ne montre un scalping fréquent gagnant sur ces produits, hors échantillon. L'issue probable est alors un champion hérité, une réserve A petite ou vide, un groupe B plein de bruit, et une porte 3 franchie par la limite atteinte.
2. **L'amorce est courte et vient d'une seule époque.** Un signal peut y marcher puis s'éteindre, ou l'inverse. Prix accepté pour garder des années moins usées ; pour un indice court, dix mois voient encore moins.
3. **La barre monte avec les tours.** La vingtième comparaison, avec plus de 2 000 variantes, demande un avantage très net. Un petit avantage réel peut ne jamais devenir champion ; il peut quand même entrer dans la réserve.
4. **Dépendance entre tours.** Le candidat est jugé chaque fois sur les mêmes années : malgré la correction, elles s'usent un peu. Seuls la zone de contrôle puis le scellé répondent à cela.
5. **Le taux de fausses découvertes suppose une dépendance modérée entre signaux.** L'étalonnage le vérifie sur du bruit fabriqué, pas sur le vrai marché.
6. **La durée de la porte est comptée, pas mesurée.** Un champion hérité avec apprentissage ne peut pas être allégé : sa porte dépend du lancement éprouvé à la porte 2.
7. **Juges, banc B2b et catalogue bougent encore.** M3a et M3b attendent. Les formats sont dans un seul module, pour changer à un seul endroit.
8. **La traduction d'une fiche en règle peut trahir l'idée.** Une seconde personne relit ; ce n'est pas une preuve.
9. **Le socle passe par S1 pour le bot et par les ticks dans le robot.** L'égalité a été mesurée par le socle ; elle doit rester vraie sur les mois tirés de nos indices.
10. **Les 12 variables hors de portée peuvent contenir l'avantage.** On ne le saura pas par le bot de l'étape 3.
11. **Non prouvable ici** : que d'autres idées n'existent pas, que l'avenir ressemble aux années jugées ; que le compte réel donnera les mêmes frais.
12. **Non vérifié par l'auteur** : aucun juge n'a été lancé ; `outils/temoin.py` et les 219 fiches n'ont pas été lus en entier ; le chargement du code compilé sous les lectures fermées est lu dans le code, pas essayé.
13. **En mode réserve, un seuil fragile parmi cinquante ne se voit plus à la porte.** Seule l'admission, sur l'amorce, l'a jugé.
14. **L'annonce des reculs de fréquence sera sans doute fréquente.** Deux gardes de qualité tiennent la porte (perte maximale, gain sans les meilleures journées) ; un progrès qui recule sur l'une d'elles sera perdu.
## Désaccords tranchés
Entre les trois propositions et leurs critiques ; les autres choix sont dans « Décisions à noter ».

| Sujet | Positions | Décision et raison |
|---|---|---|
| Nombre de réglages | 12 ; 5 | 5, puis plus si la porte mesurée tient. Une porte impossible à lancer ne juge rien. |
| Seuils | facteur commun ; chacun dans la config | dans la config jusqu'à deux signaux ; au-delà, table figée et sévérité commune. |
| Admission des signaux | année par année ; une fois sur l'amorce | une fois : la répéter sans la compter ajoute des faux. On accepte moins de puissance. |
| Tours sans signal admis | ne rien présenter ; liste du pari | liste du pari : la porte demande des tours jugés. Elle est étiquetée, et son rang compte. |
| Bruit sur le vrai marché | 40 signaux avant les tours ; dans les tours | deux par tour, comptés. L'étalonnage se fait sur du fabriqué. |
| Accord échelle et moteur | au bit ; à 1e-9 ; à 1e-4 point | 1e-4 point, la tolérance du dépôt : les cumuls sont en `float32`. |
| Sortie du bot | une par signal ; une pour le bot | une pour le bot, à cause des cinq réglages ; les trois sorties restent mesurées par signal. |
| Score au tick négatif | « passe par la limite atteinte » ; ne passe pas | revu par le chef de projet (D124) : passe par la limite atteinte seulement, la vérité du rejeu jamais. Sinon le projet resterait bloqué à l'étape 2, contre le §2. |
## Après la relecture
Chaque défaut a été vérifié dans la copie figée du dépôt.

| Défaut | Suite | Où, et ce qui a été vérifié |
|---|---|---|
| R1 champion hérité | repris | 6.5, 9, budget, M3b. `porte.py`, `_fiche` : les voisins et le contrôle se donnent par leur chemin, ceux de l'étape 2 conviennent |
| R2 niveau B trop large | repris, sauf un point | 6.4. Calcul de puissance refait. **Écarté** : « réserve vide sans sortie prévue ». La ligne est négociable (`outils/porte.py`, `_pieces_etape`, `_juger`, `limite_atteinte`) |
| R3 treize familles | repris | 6.2, 5.4, 6.6. Plafond recalculé sur le catalogue |
| R4 réserve large injouable | repris | section 2, mode réserve. `stabilite.py`, `_texte_permis` : le chemin d'un fichier n'est pas un réglage |
| R5 motif « trou » | repris | 1, 3, 5.3, 9. « Sans tick » retiré aussi : sans cotation, il n'y a pas de bougie |
| R6 un motif par minute | repris | 1, 3, 7. `sec_avant_fin` gardé, motif par sortie |
| R7 codes du moteur | repris | 4, 9. Trouvé en plus : la durée brute d'une issue coupée par la fin des données est fausse, elle est corrigée |
| R8 « neuve » | repris | 5.1, 7. Fraîcheur par signal |
| R9 plis courts | repris | 7. Plis et validations de `etape2.plis` ; un seul pli touché par protocole |
| R10 reculs | repris | 6.1. Règle de comptage avant l'ouverture, win rate par géométrie |
| R11 gain par tranche | repris | 5.2, 5.3, 7. Aucun gain par case ; l'entonnoir ne donne que des comptes |
| R12 variante retenue | repris | 5.4 |
| R13 marché fabriqué, bruit | repris | M0 (`occ_fabrique.py`), M1 (`occ_bruit.py`), 6.1 |
| R14 M3 trop grosse | repris | M3a et M3b, fichiers séparés, plan, défi et limite attribués |
| R15 saisonnalité pure | repris | 2, 6.2, 6.4. Une condition de prix presque toujours vraie est refusée aussi |
| R16 vingt minutes | repris, sauf un point | 8. **Écarté** : « aucun nouveau regard compté ». Une porte reprise un autre jour compte un regard de plus (`docs/DECISIONS.md`, D120 f) |
| R17 ligne des Sharpe | repris, sauf un point | 5.4, budget. **Écarté** : « sans empreinte ». `etape2._inscrire_les_sharpes` en met une, différente de celle de la grille ; c'est elle qui évite le doublon |
| R18 front puis tranche | repris | 1, 2, 9. La tranche entre dans la condition |
| R19 épisode | repris | 1, 7. Durée prévue de 900 s ; jamais une variable du modèle |
| R20 seuil du bruit | repris | 6.1. Loi binomiale à 1 %, table écrite avant le tour 1 |
