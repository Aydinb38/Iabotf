# Les deux scripts MT5 du propriétaire : mesurer le compte, exporter les ticks

Écrit le 22 décembre 2026. Fichiers concernés :

| Fichier | Rôle |
|---|---|
| `outils/mt5/MesureCompte.mq5` / `.ex5` | script MT5 : mesure les vraies conditions du compte |
| `outils/mt5/ExporterTicks.mq5` / `.ex5` | script MT5 : exporte les ticks que le courtier garde |
| `outils/mt5/lire_mesure_compte.py` | compare la mesure aux réglages du projet |
| `outils/mt5/importer_ticks_mt5.py` | range les ticks au format brut du laboratoire |
| `outils/mt5/essai/essais_lecteurs.py` | essais des deux lecteurs |

**État en une phrase :** les deux scripts compilent sans erreur ni avertissement et ont tourné dans le MetaTrader 5
d'essai, hors ligne, sur des symboles fabriqués ; **ils n'ont jamais tourné sur un vrai compte** (§6).

## 1. Mode d'emploi pour le propriétaire

Les deux scripts **lisent seulement**. Ils ne passent aucun ordre. Ils n'écrivent ni votre numéro de compte, ni votre nom.

### 1.1 Installer les scripts (une seule fois)

1. Ouvrir le MetaTrader 5 de Fusion Markets, connecté au compte **démo**.
2. Menu **Fichier > Ouvrir le dossier des données**. Un dossier Windows s'ouvre.
3. Y ouvrir `MQL5`, puis `Scripts`. Copier dedans `MesureCompte.ex5` et `ExporterTicks.ex5`.
4. Dans MT5, fenêtre **Navigateur** (Ctrl+N) : clic droit sur **Scripts**, puis **Actualiser**. Les deux noms apparaissent.

Il n'est pas nécessaire d'activer « Algo Trading » : ces scripts ne tradent pas.

### 1.2 Mesurer le compte (moins de 10 minutes)

1. Le faire un jour de semaine, marchés ouverts : sinon certaines valeurs (marge, prix) peuvent manquer.
2. Vérifier en bas à droite de MT5 que la connexion fonctionne.
3. Faire glisser **MesureCompte** du Navigateur sur n'importe quel graphique. Une fenêtre de réglages s'ouvre : cliquer **OK**
   sans rien changer.
4. Attendre. Le texte en haut à gauche du graphique dit quel indice est en cours. Ne pas fermer le graphique.
5. Une fenêtre annonce la fin. Le fichier est dans **Fichier > Ouvrir le dossier des données**, puis `MQL5`, puis `Files` :
   `ScalpIA_mesure_compte.json`.
6. Donner ce fichier au projet.

La première fois, MT5 doit télécharger les ticks. Si le temps ne suffit pas, le fichier est quand même écrit et le signale.
**Relancer alors le script** : ce qui est déjà téléchargé reste dans MT5, la deuxième mesure va plus loin.

Réglages utiles, si on veut les changer : nombre de jours mesurés (14), durée maximale en minutes (8), liste des indices.

### 1.3 Exporter les ticks d'un indice (pour le CA60, par exemple)

1. Ouvrir un graphique de l'indice, ou écrire son nom dans le réglage « Symbole ».
2. Faire glisser **ExporterTicks** sur le graphique, puis **OK**. Sans réglage, il exporte tout ce que le courtier garde.
3. Le graphique montre le mois en cours d'export. L'opération peut durer longtemps la première fois.
4. Résultat : dossier `MQL5\Files\ScalpIA_ticks\<SYMBOLE>`. Copier **tout le dossier**, pas seulement un fichier.

On peut arrêter et relancer : un mois terminé n'est pas refait. Si le message final parle de « mois incomplets », relancer.

### 1.4 Pour le projet : lire les résultats

```
python3 outils/mt5/lire_mesure_compte.py ScalpIA_mesure_compte.json
python3 outils/mt5/lire_mesure_compte.py ScalpIA_mesure_compte.json --ecrire <dossier>    # fichiers proposés
python3 outils/mt5/importer_ticks_mt5.py <dossier ScalpIA_ticks/CA60> --sortie <dossier> --s1
```

`--ecrire` ne touche jamais à `labo/config`. L'importeur refuse d'écrire dans `donnees/`. Dans les deux cas, c'est le chef de
projet qui adopte le résultat.

## 2. Format de `ScalpIA_mesure_compte.json` (version 1)

JSON en ASCII pur (les accents sont écrits `\uXXXX`), donc UTF-8 valide partout. `null` = MT5 n'a pas donné la valeur. Les jours sont
numérotés `"0"` = dimanche à `"6"` = samedi. Les heures sont celles du serveur, sauf mention UTC. Dates : `AAAA-MM-JJTHH:MM:SS`.

| Partie | Champs |
|---|---|
| racine | `format` (« ScalpIA_mesure_compte »), `version`, `a_savoir`, `parametres`, `compte`, `terminal`, `horloge`, `indices`, `indices_mesures`, `indices_trouves`, `duree_s`, `complet` (faux si le script a été arrêté) |
| `compte` | `societe`, `serveur`, `type` (demo, concours, reel), `devise`, `devise_decimales`, `levier`, `mode_marge`, `appel_de_marge`, `stop_out`, `stop_out_mode` (pourcent, argent), `ordres_en_attente_max`, `trading_autorise`, `experts_autorises`, `couverture_autorisee`, `fermeture_fifo`. Tout est `null` si le terminal n'est pas connecté |
| `terminal` | `build`, `connecte`, `ping_ms`, `algo_trading_autorise`, `serveur_virtuel_metaquotes`, `memoire_libre_mo` |
| `horloge` | `heure_serveur`, `heure_gmt`, `heure_derniere_cotation`, `decalage_brut_s`, `decalage_mesure_s` (arrondi au quart d'heure), `regle`, `regle_motif`, `decalage_applique_s`, `regle_confirmee_maintenant`, `regles_identiques_maintenant` |
| `indices.<BASE>` | `statut` (trouve, absent), `noms_correspondants` (nom et mode de trading de chaque variante), `symbole` (celui qui a été mesuré), puis les parties ci-dessous, puis `erreurs` |
| `fiche` | description, chemin, devises, `decimales`, `point`, `tick_taille`, `tick_valeur` (et `_profit`, `_perte`), `taille_contrat`, `lot_min`, `pas_lot`, `lot_max`, `volume_limite` (0 = aucune), `stops_level_points`, `freeze_level_points`, `mode_calcul`, `mode_execution`, `mode_trading`, `remplissage`, `ordres`, `expiration` (listes, avec le code brut à côté), `duree_des_ordres`, `spread_flottant`, `symbole_personnalise` |
| `marges` | `initiale`, `maintien`, `couverte` ; `taux_achat` et `taux_vente` = [initial, maintien] ; `achat_1_lot`, `vente_1_lot`, `achat_lot_min`, `vente_lot_min` (devise du compte) ; `valeur_point_achat_1_lot`, `valeur_point_vente_1_lot` : valeur d'un point MT5 pour 1 lot, en devise du compte (mesurée sur 10 000 points puis divisée, pour éviter l'arrondi au centime) |
| `swaps` | `mode` (donne l'unité), `long`, `court`, `jour_triple`, `coefficients` par jour |
| `seances_cotation`, `seances_trading` | par jour : liste de `["HH:MM", "HH:MM"]` ; minuit de fin = `24:00` |
| `dernier_tick` | `bid`, `ask`, `heure_serveur`, `spread_points` |
| `ticks` | `jours_demandes`, `jours_lus`, `jours_cotes`, `jours_incomplets`, `interrompu`, premier et dernier tick lus, comptes de ticks, puis les quatre tableaux ci-dessous |
| `ticks.par_heure_serveur`, `ticks.par_heure_utc` | par heure `"0"` à `"23"` : `ticks`, `moyen`, `median`, `minimum`, `maximum`, `p95`, `heures_cotees`, `minutes_cotees`, `ticks_par_minute` ; `null` si aucun tick. **Spreads en prix de l'indice**, comme dans `labo/config` |
| `ticks.fenetres_observees` | par jour de semaine : fenêtres où des ticks sont arrivés, tous les jours mesurés confondus ; un trou de plus de 10 minutes sépare deux fenêtres |
| `ticks.silences` | par jour de semaine où le silence commence : les 8 plus longs (`debut`, `fin`, `minutes`) |
| `premier_tick` | `premiere_barre_sur_le_serveur`, `plus_ancien_tick_vu`, `premier_mois_vide`, `mois_sondes`, `limite_trouvee`, `precision` |

Précision des spreads : l'histogramme a une case par point MT5. Médiane et centile 95 sont donc exacts au point près
jusqu'à 20 000 points (200,00 sur un indice à 2 décimales) ; au-delà, le maximum est rendu à la place. Les spreads négatifs sont
comptés à part et exclus ; les spreads nuls sont gardés et comptés. Les moyennes sont **par tick**, pas par seconde.
`ticks_par_minute` = ticks / (60 × nombre d'heures où au moins un tick est arrivé).

### Choix du nom d'un indice

Le script parcourt toute la liste du courtier. Il accepte le nom exact, un suffixe (`NAS100.r`, `NAS100m`) ou un préfixe non
collé à une majuscule ou à un chiffre (`#NAS100`). `DE35` n'est pas pris pour `E35`, ni `US5000` pour `US500`. Un symbole où le
trading est entièrement permis passe avant les autres, puis le nom exact, puis le nom le plus court. JP225 est aussi cherché
sous le nom JPN225. Pour mesurer une variante précise, l'écrire dans la liste des indices (`NAS100.r`).

## 3. Format de l'export des ticks

Dossier `MQL5/Files/ScalpIA_ticks/<SYMBOLE>/`. Les caractères du nom interdits dans un fichier sont remplacés par `_`.

**`<SYMBOLE>_<AAAA>_<MM>.csv`** : un fichier par mois civil UTC, virgules, fins de ligne CR LF, une ligne d'en-tête :

```
temps_ms_utc,temps_ms_serveur,bid,ask,drapeaux
1740956400673,1740963600673,8215.90,8222.04,6
```

| Colonne | Contenu | Exact ? |
|---|---|---|
| `temps_ms_utc` | temps du serveur moins le décalage | **calculé** : juste si la règle d'heure est juste |
| `temps_ms_serveur` | `MqlTick.time_msc`, sans aucun changement | **exact** : c'est ce que donne MT5 |
| `bid`, `ask` | prix, avec les décimales du symbole | exact |
| `drapeaux` | `MqlTick.flags` : 2 bid, 4 ask, 8 dernier prix, 16 volume, 32 achat, 64 vente | exact |

**`<SYMBOLE>_<AAAA>_<MM>_etat.txt`** : lignes `cle=valeur`, écrit seulement pour un mois terminé. Le mois est sauté à la prochaine
exécution si ce fichier est là, avec la même règle d'heure, et si le CSV a la taille notée.

**`<SYMBOLE>_info.json`** : symbole, décimales, serveur, règle d'heure et décalage mesuré (partie `heure`), total des ticks, premier et
dernier tick, et pour chaque mois : `etat`, `ticks`, `octets`, `sans_prix`, `reculs`, `jours_vides`, `jours_en_erreur`.

| `etat` | Sens |
|---|---|
| `complet` | mois fini, lu sans erreur |
| `en_cours` | mois actuel : sera refait |
| `incomplet` | MT5 a signalé une erreur ou le script a été arrêté : sera refait |
| `borne` | mois coupé par les dates demandées |
| `vide` | aucun tick |
| `ancien_garde` | MT5 donne maintenant moins de ticks que le fichier déjà présent : l'ancien est gardé |

La dernière règle protège l'historique : si le courtier efface ses vieux ticks, relancer l'export ne détruit rien.

### Heure du serveur : ce qui est sûr et ce qui ne l'est pas

- Trois règles : New York + 7 h (UTC+2 / UTC+3, dates américaines), Europe de l'Est (mêmes décalages, dates européennes), décalage fixe.
- En mode automatique, le script compare le décalage du moment à ces règles et choisit New York + 7 h si elle convient.
- **Cette mesure ne prouve la règle que pour le jour de l'export.** Les deux premières règles donnent le même décalage presque toute
  l'année. Elles diffèrent d'une heure en mars (deux ou trois semaines) et une semaine fin octobre. Une mesure faite pendant ces
  semaines tranche ; `regles_identiques_maintenant` dit si c'est le cas.
- Le décalage est calculé avec l'horloge de l'ordinateur : si elle est fausse, il l'est aussi.
- L'heure doublée du retour à l'heure d'hiver (un dimanche matin) est ambiguë : la première des deux est choisie. Les indices sont fermés.
- Le lecteur Python refait toujours la conversion à partir du temps brut.

## 4. Ce que font les lecteurs Python

**`lire_mesure_compte.py`** — codes de retour : 0 lu, 1 fichier mal formé, 2 mauvais usage, 3 refusé.
- Refus (code 3) si un champ ressemble à un numéro de compte, un nom, un mot de passe, ou si un chemin `C:\Users\...` apparaît. Le
  message ne répète pas la valeur. Le contrôle se fait sur le texte brut, donc aussi sur un fichier tronqué.
- Spread jugé « confirmé » à 10 % près de la moyenne annoncée ; swap jugé « confirmé » à 25 % près, car il change chaque jour. Ces
  deux seuils sont des choix, pas des mesures.
- Seule la saison (été ou hiver américain) du jour de la mesure est comparée et proposée ; l'autre garde les horaires publiés.
- `stops_level` est proposé en **points MT5**, pas en prix de l'indice : multiplier par `point` avant de l'utiliser dans le moteur.

**`importer_ticks_mt5.py`** — codes : 0 importé, 1 données refusées, 2 mauvais usage.
- S'arrête si la règle demandée contredit celle du script ou le décalage mesuré (`--forcer` pour passer outre), si un fichier n'a
  pas la taille annoncée, ou si l'heure UTC recalculée diffère de celle du fichier.
- Écrit `<sortie>/brut/<NOM>/Fusion_<NOM>_<AAAA>_<MM>.zip`, au format des archives Exness, puis relit chaque archive avec
  `labo.donnees.exness.lire_zip` et exige des ticks identiques.
- Doublons, spreads nuls ou négatifs : comptés et gardés (`convertir.py` les retire ensuite). Ticks sans prix ou sans changement de
  bid ni d'ask : écartés et comptés.
- **Zone scellée** : un mois qui commence après le début de cette zone va dans `<sortie>/scelle/brut/`, sans couche à une seconde. Le
  résumé ne contient aucun prix.

## 5. Fonctions MQL5 et pages lues

Chaque page a été ouverte le 22 décembre 2026 sous `https://www.mql5.com/en/docs/`. Un contrôle automatique a vérifié que chaque
fonction appelée par les deux scripts a sa page parmi celles téléchargées, et que chaque constante MQL5 utilisée y figure.

| Fonctions | Page | Point vérifié |
|---|---|---|
| `AccountInfoInteger`, `AccountInfoDouble`, `AccountInfoString` | `account/…`, `constants/environment_state/accountinformation` | ne signalent pas d'échec ; niveaux de marge en % ou en argent selon `ACCOUNT_MARGIN_SO_MODE` |
| `TerminalInfoInteger` | `check/terminalinfointeger`, `constants/environment_state/terminalstatus` | `TERMINAL_PING_LAST` est en **microsecondes** ; `TERMINAL_DISK_SPACE` en Mo |
| `SymbolsTotal`, `SymbolName`, `SymbolExist`, `SymbolSelect` | `marketinformation/…` | un symbole dont le graphique est ouvert ne peut pas être retiré |
| `SymbolInfoInteger`, `SymbolInfoDouble`, `SymbolInfoString` | `marketinformation/…`, `constants/environment_state/marketinfoconstants` | forme à trois arguments, qui rend faux en cas d'échec |
| `SymbolInfoTick`, `SymbolInfoMarginRate` | `marketinformation/…`, `constants/structures/mqltick` | rendent faux en cas d'échec |
| `SymbolInfoSessionQuote`, `SymbolInfoSessionTrade` | `marketinformation/…` | secondes depuis minuit, date à ignorer ; faux quand il n'y a plus de séance |
| `OrderCalcMargin`, `OrderCalcProfit` | `trading/…` | calculs seulement, aucun ordre ; résultat en devise du compte |
| `CopyTicksRange`, `CopyTicks` | `series/…` | bornes incluses, en ms ; -1 si échec ; jusqu'à 45 s d'attente ; erreur 4403 = synchronisation non finie, ticks partiels |
| `SeriesInfoInteger` | `series/seriesinfointeger`, `constants/tradingconstants/enum_series_info_integer` | première date connue du serveur |
| `TimeTradeServer`, `TimeGMT`, `TimeCurrent`, `TimeToStruct`, `StructToTime`, `TimeToString` | `dateandtime/…`, `convert/timetostring`, `constants/structures/mqldatetime` | les deux premières dépendent de l'horloge de l'ordinateur |
| `FileOpen`, `FileWriteString`, `FileReadString`, `FileIsEnding`, `FileFlush`, `FileSize`, `FileClose`, `FileMove`, `FileDelete`, `FileIsExist`, `FileGetInteger`, `FolderCreate` | `files/…`, `constants/io_constants/fileflags`, `constants/io_constants/codepageusage`, `constants/io_constants/enum_file_property_integer` | `INVALID_HANDLE` si échec ; `FILE_ANSI` exigé pour choisir l'encodage ; `FILE_REWRITE` exigé pour remplacer |
| `StringFormat`, `IntegerToString`, `DoubleToString`, `StringToInteger`, `NormalizeDouble`, `EnumToString` | `convert/…` | `DoubleToString` : 0 à 16 décimales |
| `StringFind`, `StringSplit`, `StringSubstr`, `StringLen`, `StringGetCharacter`, `StringToUpper`, `StringTrimLeft`, `StringTrimRight` | `strings/…` | -1 si non trouvé |
| `ArrayResize`, `ArraySize`, `ArrayInitialize`, `ZeroMemory` | `array/…`, `common/zeromemory` | `ArrayResize` rend -1 si échec |
| `MathAbs`, `MathMax`, `MathMin`, `MathRound`, `MathIsValidNumber` | `math/…` | |
| `Print`, `PrintFormat`, `Comment`, `Alert`, `Sleep`, `GetTickCount64`, `GetLastError`, `ResetLastError`, `IsStopped` | `common/…`, `check/…` | après une demande d'arrêt, 3 secondes pour finir |

Codes d'erreur : `constants/errorswarnings/errorcodes`.

## 6. Ce qui a été exécuté, et ce qui ne l'a pas été

### Exécuté

| Essai | Résultat |
|---|---|
| Compilation des deux scripts par le vrai MetaEditor (build 6415) | 0 erreur, 0 avertissement |
| `MesureCompte` dans le MT5 d'essai, hors ligne, sur un symbole fabriqué de 220 000 ticks (11 jours) | nombre de ticks, moyenne, médiane, minimum, maximum, centile 95, heures et minutes cotées des 46 lignes horaires non vides : mêmes valeurs qu'un calcul Python séparé, aux décimales écrites près ; pause quotidienne retrouvée |
| Recherche des noms : `NAS100.r`, `E35` à côté de `DE35`, `CHINAH` absent | conforme |
| `ExporterTicks` dans le MT5 d'essai sur un **mois réel** : AUS200, mars 2025, 409 510 ticks Exness placés en heure de serveur | après import : ticks **identiques un par un** à l'original (temps, bid, ask) ; couche à une seconde identique à celle du laboratoire |
| Reprise ; CSV raccourci ; dates plus étroites | mois gardé ; mois refait à l'identique ; ancien fichier gardé |
| Règles d'heure du script (New York, Europe, fixe) sur les deux passages à l'heure d'hiver 2025 | même heure UTC que Python sur les 1 008 ticks ; New York vérifié aussi avec la base des fuseaux |
| `essais_lecteurs.py --mois-reel` : 16 essais | tous réussis ; ils comprennent la troncature du fichier en de nombreux points et le remplacement de chaque valeur par des valeurs absurdes, sans plantage |

### NON EXÉCUTÉ DANS MT5 sur un vrai compte

Aucun compte n'est connecté dans ce conteneur. Ne sont donc vérifiés que par la compilation et la documentation :

- tout ce qui demande un serveur : partie `compte`, ping, décalage serveur-UTC mesuré et choix automatique de la règle ;
- `OrderCalcMargin` et `OrderCalcProfit` avec de vrais prix (hors ligne, le script a écrit `null`, sans s'arrêter) ;
- les vraies fiches de Fusion : lots, swaps, séances, niveaux de stops ; les symboles d'essai n'ont que des valeurs par défaut ;
- le **téléchargement** des ticks depuis le serveur : durée, reprises après l'erreur 4403, jours incomplets ;
- le retrait d'un symbole ajouté à l'Observation du marché ;
- le glisser-déposer et la fenêtre de réglages (les scripts d'essai étaient lancés par fichier de configuration).

L'affichage d'un compte connecté par `lire_mesure_compte.py` a été essayé avec des valeurs **fabriquées**.

## 7. Limites connues

1. La durée de la première mesure est inconnue. Le script s'arrête de lire après 8 minutes, mais un dernier appel à MT5 peut ajouter
   45 secondes.
2. 14 jours de ticks décrivent la période récente, pas l'année. Les spreads d'un compte démo peuvent différer de ceux d'un compte réel.
3. MT5 peut rendre une journée partielle sans le signaler ; rien ne permet au script de le savoir. `jours_vides` et le nombre de
   ticks par mois aident à le repérer.
4. `plus_ancien_tick_vu` est au mois près. `ExporterTicks` donne la date exacte.
5. Une seule liste d'horaires par saison existe dans `labo/config` : si le lundi ou le vendredi diffère, le lecteur le signale mais ne
   peut pas le proposer dans ce format.
6. Les ticks de Fusion à partir du 1er juin 2026 tombent dans la zone scellée du projet, et la mesure des spreads aussi (elle ne donne
   que des spreads et le dernier prix, pas une série de prix).
7. Pour que le laboratoire lise des ticks Fusion, il faut encore une source `fusion` dans `labo/config/couts.json` et dans
   `labo/donnees/acces.py`, qui ne cherche aujourd'hui que des archives nommées `Exness_…`. En attendant, `--prefixe Exness` donne ce nom,
   au risque de confondre les origines.

## 8. Refaire les essais

```
outils/mt5/compiler.sh outils/mt5/MesureCompte.mq5 --type scripts
outils/mt5/compiler.sh outils/mt5/ExporterTicks.mq5 --type scripts
python3 outils/mt5/essai/essais_lecteurs.py --mois-reel
```
