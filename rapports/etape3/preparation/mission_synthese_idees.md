# Mission « synthèse des idées » : la réserve de l'étape 3 rangée, reliée à la table des variables

Préparation de l'étape 3 (fiche : `docs/fiches/etape_03.md`). Aucune recherche nouvelle, aucune donnée de marché, aucune mesure :
on range ce que la recherche a **lu**, pour que les boucles de l'étape 3 sachent quoi essayer d'abord.

## Pourquoi

La recherche a gardé 256 idées d'occasions à ce jour (fiches `N001` à `N256`, section 3 de
`docs/recherche/sources/complement_etape3.md` ; liste courte : `docs/recherche/idees_etape3_complement.md`). Elles ne sont pas encore
dans la mémoire des boucles, `docs/IDEES.md` (§5 des règles : « idée, origine, gain attendu, résultat, leçon » ; à chaque tour, on y
choisit « l'idée au meilleur gain attendu pour son coût de calcul »). Et la synthèse `docs/recherche/SYNTHESE.md`, pièce de la
porte 3, date d'avant ce complément.

La recherche a repris pour quelques tours (son tour 18 s'était fait sans moteur de recherche). Si des fiches `N257` et suivantes
arrivent après le départ de cette mission, une passe de complément les rangera : `verifier.py` doit les signaler (fiche du
complément absente du catalogue). La section 7 du complément (« Comment la recherche s'est arrêtée ») sera réécrite à la fin de
cette reprise : recopie ce qu'elle dit aujourd'hui, en notant que la reprise est en cours. Trois titres « #### Nouvelles
imprévues » des sections 4 à 6 ne sont pas des fiches : une fiche commence par `#### N` suivi de trois chiffres.

Depuis, le socle portable existe (`labo/portable/`, rapport `rapports/etape3/preparation/socle_portable.md`) : 103 variables et
43 primitives calculées à l'identique au laboratoire et dans MetaTrader 5. Une idée dont les variables sont déjà dans la table
coûte peu ; une idée qui demande une primitive nouvelle, un second indice ou un calendrier coûte plus. Ce lien n'est écrit nulle part.

## Ce qu'il faut lire d'abord

- `docs/REGLES.md` (§3 le score, §5 les boucles, §6 les règles de vérité) et `docs/fiches/etape_03.md` ;
- `docs/recherche/idees_etape3_complement.md` en entier (blocs A à F, tableau des heures) ;
- `docs/recherche/sources/complement_etape3.md` : « Comment lire ce fichier », « L'essentiel en dix points », puis la section 3
  (les fiches) pour ta part, et les sections 2, 4, 5, 6 et 7 pour le rédacteur ;
- `docs/recherche/SYNTHESE.md` et `docs/IDEES.md` (62 lignes viennent de la première bibliographie) ;
- `docs/REGLES_PORTAGE.md` (section du socle) et, dans `labo/portable/variables.py`, la `TABLE` (nom de chaque variable, sa
  primitive, ses arguments) ; `rapports/etape3/preparation/socle_portable.md`, section 4.

## Règles de vérité (elles priment sur tout le reste)

1. **Rien que les fiches.** Un fait, un chiffre, un sens (achat, vente), une heure ou une fréquence n'entre dans le catalogue que s'il
   est écrit dans une fiche ou dans une source marquée « Lu ». Aucun souvenir des marchés, aucun chiffre de mémoire.
2. **Aucun seuil inventé.** Si la source ne donne pas de seuil, écrire « à mesurer ». Les réglages se trouveront par la mesure, à l'étape 3.
3. **Pas de miroir supposé.** Si la fiche ne décrit qu'un sens, l'autre sens est une autre hypothèse, marquée « non étayée, à mesurer ».
4. **Chaque fiche finit quelque part** : rattachée à au moins une hypothèse testable, ou rangée « non testable chez nous » avec sa
   raison (donnée absente : volume, carnet d'ordres, options, nouvelles ; indice hors de la liste ; règle trop vague).
5. **Les échecs comptent.** Une fiche dont la source annonce un échec reste dans le catalogue (témoin négatif ou hypothèse à gain
   attendu faible), avec ce que la source dit.
6. Aucun nom de modèle d'IA ni d'outil d'écriture dans les fichiers. Français simple.

## Ce que le laboratoire a comme données (pour juger « testable »)

Ticks achat/vente à la milliseconde de 13 indices (10 depuis août 2019, 3 depuis mars 2024 : NETH25, E35, CHINAH), heures de séance
et jours fériés des États-Unis. **Pas** de volume, **pas** de carnet d'ordres, **pas** d'options, **pas** de fil de nouvelles, pas de
contrats à terme, pas de devises ni de taux. Un calendrier d'annonces daté d'avance (banques centrales, inflation, emploi, révisions
d'indices, échéances) n'existe pas encore : une idée qui en dépend est testable « si le calendrier est construit » (coût élevé).

## Ce qui est à produire

### 1. Le catalogue `docs/recherche/catalogue_etape3.json`

```
{"format": 1,
 "fiches": {"N001": {"titre": "...", "bloc": "A|B|C|D|E|F", "famille": "<liste fermée ci-dessous>",
                     "sens": "achat|vente|les deux|aucun", "tranches": ["<liste fermée des tranches>"],
                     "indices": ["UK100"] ou ["tous"], "occasions_par_jour": "<texte de la fiche>",
                     "frequence": "plusieurs par jour|une par jour|rare",
                     "preuve": "net de frais hors échantillon|net de frais|brut|sans chiffre|échec annoncé",
                     "donnees": ["ticks de l'indice", "second indice", "calendrier daté", "absente : <laquelle>"],
                     "testable": true, "raison_non_testable": "", "hypotheses": ["OUV-2"]}, ...},
 "hypotheses": [{"id": "OUV-2", "ligne_existante": false, "etape": "3", "famille": "...", "titre": "...",
                 "regle": "<situation d'entrée précise, sens, heures ; seuils de la source ou « à mesurer »>",
                 "sens": "...", "tranches": [...], "indices": [...], "fiches": ["N012", "N045"],
                 "variables_socle": ["z_bruit", "phase"], "primitives_a_ecrire": ["<description courte>"],
                 "donnees": [...], "frequence": "...",
                 "gain_attendu": "élevé|moyen|faible", "raison_gain": "<chiffre de la fiche et sa fiche>",
                 "cout": "faible|moyen|élevé", "raison_cout": "..."}, ...],
 "variables": [{"nom": "<nom court proposé>", "definition": "...", "dans_la_table": "<nom dans TABLE ou null>",
                "primitive_existante": true, "fiches": ["N093"]}, ...]}
```

- **Familles (liste fermée)** : les treize de la fiche — « ouvertures et fermetures de séance », « zone de bruit », « retour au VWAP »,
  « repli dans la tendance », « cassure après compression », « faux départ et prise de liquidité », « niveaux de la veille, de la
  nuit et de la séance précédente », « gaps », « excès puis retour », « avance ou retard face aux autres indices », « vitesse et
  déséquilibre des ticks », « saisonnalité par heure et par jour », « régimes de marché » — plus : « calendrier et annonces »,
  « flux, enchères et options », « nouvelles et chocs », « modèle appris et étiquettes », « sorties et gestion », « garde-fou »,
  « témoin négatif ». Une fiche va dans la famille de la fiche 3 qui lui convient le mieux ; les familles ajoutées ne servent que si
  aucune des treize ne convient.
- **Tranches (liste fermée)** : celles du tableau de `idees_etape3_complement.md` (nuit américaine, Asie, ouverture et matin de
  l'Europe, midi européen, ouverture et matin des États-Unis, après-midi des États-Unis, clôture, après clôture, toutes les heures).
- **Une hypothèse** = une situation d'entrée qu'un tour de boucle peut mesurer seule (une famille de règles voisines, un sens ou les
  deux, des heures). Plusieurs fiches qui décrivent la même situation donnent une seule hypothèse ; une fiche qui en décrit deux en
  donne deux. Identifiants : préfixe court en majuscules et numéro (`OUV-2`), en continuant ceux de `docs/IDEES.md` ; si l'hypothèse
  est déjà une ligne de `docs/IDEES.md`, garder son identifiant et mettre `"ligne_existante": true`.
- **Étape** : 3 pour une occasion, 4 pour une variable ou une façon de trier par l'IA, 5 pour une sortie, 6 pour la fréquence, 7 pour le risque.
- **Gain attendu** (le score est un nombre de trades multiplié par un gain par trade : la fréquence compte autant que la preuve) :
  « élevé » = plusieurs occasions par jour **et** au moins une source chiffre un gain net de frais ; « moyen » = plusieurs par jour
  sans chiffre net, ou une par jour avec un gain net de frais ; « faible » = rare, ou sans chiffre, ou échec annoncé.
  `raison_gain` cite le chiffre et sa fiche.
- **Coût** : « faible » = toutes les variables sont dans la table et il suffit des ticks de l'indice ; « moyen » = une primitive à
  écrire (avec sa jumelle MQL5 et son essai d'égalité) ou un second indice (relu dans les ticks) ; « élevé » = calendrier à
  construire, ou variable de ticks lourde sur six ans.
- **Variables** : la section 5 du complément et la ligne « Variables pour l'IA » de chaque fiche, rapprochées de la `TABLE` du socle.
  Une variable déjà dans la table porte son nom exact ; sinon `null`, et `primitive_existante` dit si une des 43 primitives suffit.

### 2. Deux petits scripts, dans `labo/experiences/catalogue/` (dossier de recherche)

- `verifier.py` : relit le catalogue et rend 0 seulement si : chaque fiche `#### N…` de la section 3 du complément est dans
  `fiches` ; chaque hypothèse cite des fiches qui existent ; chaque fiche testable cite au moins une hypothèse qui la cite en
  retour ; chaque nom de `variables_socle` et de `dans_la_table` existe dans `labo.portable.variables.TABLE` ; les listes fermées
  sont respectées ; les identifiants sont uniques ; chaque hypothèse a sa ligne dans `docs/IDEES.md` et chaque ligne nouvelle a son
  hypothèse. Il affiche aussi les comptes : hypothèses par famille, par tranche, par gain attendu et par coût, fiches non testables
  par raison, et les familles de la fiche 3 sans hypothèse testable.
- `ecrire_idees.py` : écrit dans `docs/IDEES.md` les lignes des hypothèses (mêmes colonnes ; « Origine » = fiches ; « Résultat » =
  « à tester »). Pour une ligne existante : seule la cellule « Origine » est complétée par les fiches. Lancé deux fois, il donne le
  même fichier. Il ne perd jamais une cellule « Résultat » ou « Leçon » déjà remplie.

### 3. `docs/IDEES.md`

Les lignes existantes restent (aucune supprimée, aucune cellule « Résultat » ou « Leçon » touchée). Les nouvelles lignes suivent, triées
par étape, puis gain attendu décroissant, puis coût croissant. La section « Notes » dit d'où viennent les lignes et renvoie au catalogue.

### 4. `docs/recherche/SYNTHESE.md` (pièce de la porte 3)

La mettre à jour avec le complément, sans effacer ce qui reste vrai : « L'essentiel en dix lignes » ; section 1, les faits solides
nouveaux (avec leur fiche ou leur source) ; section 2, un renvoi au catalogue et, par famille de la fiche 3, le nombre d'hypothèses,
les mieux placées (gain attendu pour leur coût) et les tranches d'heures couvertes ; section 3, les variables et leur place dans la
table du socle ; section 4, les échecs et pièges du complément (par catégorie, avec leur nombre) ; section 5, les contradictions ;
une section nouvelle « Comment la recherche s'est arrêtée » (les deux passes, les comptes par tour, le critère d'arrêt réellement
atteint, tel que la section 7 du complément l'écrit) ; et « Ce qui reste vide » : les tranches d'heures et les familles sans occasion
fréquente, sans les embellir. Un chiffre sans fiche ni source « Lu » n'y entre pas.

### 5. Le rapport `rapports/etape3/preparation/synthese_idees.md`

Ce qui a été fait, les comptes (sortie de `verifier.py`), les fiches non testables et pourquoi, les familles et les tranches qui
restent maigres, les dix hypothèses au meilleur gain attendu pour leur coût, ce que la vérification a trouvé et ce qui a été repris.

## Limites

- Travail dans l'espace git donné, sur sa branche ; rien d'écrit dans `/home/user/Iabotf`, rien de poussé.
- Fichiers permis : `docs/IDEES.md`, `docs/recherche/SYNTHESE.md`, `docs/recherche/catalogue_etape3.json`,
  `labo/experiences/catalogue/`, `rapports/etape3/preparation/synthese_idees.md`. Rien d'autre : ni les fichiers du complément, ni
  `labo/portable/`, ni un juge (`outils/`, `labo/*.py`, `labo/config/`, `labo/banc/`).
- Aucune donnée de marché lue, aucun gain, aucune étiquette, aucun score calculé. Pas de réseau, pas d'installation.
- Rien dans `MQL5/`, `tools/`, `results/`, `README.md` ni le `.gitignore` de la racine (autre robot).
