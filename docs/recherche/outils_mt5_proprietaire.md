# Les deux scripts MT5 du propriétaire : mesurer le compte, exporter les ticks

Écrit le 22 décembre 2026, corrigé le même jour après une relecture indépendante (§9). Fichiers concernés :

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

1. Télécharger les deux programmes. Sur la page GitHub du projet (`Aydinb38/Iabotf`), ouvrir le dossier `outils`, puis `mt5`.
   Cliquer sur `MesureCompte.ex5`, puis sur le bouton **Download raw file** (flèche vers le bas, à droite). Faire de même avec
   `ExporterTicks.ex5`. Les deux fichiers arrivent dans le dossier **Téléchargements** de Windows. Si le dossier `mt5` ne les
   contient pas, demander dans la conversation du projet qu'on vous les envoie.
2. Ouvrir le MetaTrader 5 de Fusion Markets, connecté au compte **démo**.
3. Menu **Fichier > Ouvrir le dossier des données**. Un dossier Windows s'ouvre.
4. Y ouvrir `MQL5`, puis `Scripts`. Copier dedans les deux fichiers téléchargés.
5. Dans MT5, fenêtre **Navigateur** (Ctrl+N) : clic droit sur **Scripts**, puis **Actualiser**. Les deux noms apparaissent.

**Si les noms n'apparaissent pas**, ou si un script refuse de se lancer : MT5 n'est sans doute pas à jour. Ouvrir le menu
**Aide**, choisir la ligne qui parle de **mises à jour**, laisser MT5 redémarrer, puis recommencer au point 5. Si cela ne suffit pas, copier dans la conversation du
projet les dernières lignes de l'onglet **Experts** et de l'onglet **Journal** (en bas de MT5), après avoir effacé celles qui
montrent votre numéro de compte (l'onglet Journal l'affiche).

Il n'est pas nécessaire d'activer « Algo Trading » : ces scripts ne tradent pas.

### 1.2 Mesurer le compte (moins de 10 minutes)

1. Le faire un jour de semaine, marchés ouverts : sinon certaines valeurs (marge, prix) peuvent manquer.
2. Vérifier en bas à droite de MT5 que la connexion fonctionne.
3. Faire glisser **MesureCompte** du Navigateur sur n'importe quel graphique. Une fenêtre de réglages s'ouvre : cliquer **OK**
   sans rien changer.
4. Attendre. Le texte en haut à gauche du graphique dit quel indice est en cours. Ne pas fermer le graphique.
5. Une fenêtre annonce la fin. Le fichier est dans **Fichier > Ouvrir le dossier des données**, puis `MQL5`, puis `Files` :
   `ScalpIA_mesure_compte.json`.
6. Donner ce fichier au projet : le joindre à un message dans la conversation où vous suivez ce projet (bouton trombone, ou
   faire glisser le fichier dans la fenêtre). Il ne contient ni numéro de compte, ni nom.

La première fois, MT5 doit télécharger les ticks. Si le temps ne suffit pas, le fichier est quand même écrit et le signale.
**Relancer alors le script** : ce qui est déjà téléchargé reste dans MT5, la deuxième mesure va plus loin.

Réglages utiles, si on veut les changer : nombre de jours mesurés (14), durée maximale en minutes (8), liste des indices.

### 1.3 Exporter les ticks d'un indice (pour le CA60, par exemple)

1. Ouvrir un graphique de l'indice, ou écrire son nom dans le réglage « Symbole ».
2. Faire glisser **ExporterTicks** sur le graphique, puis **OK**. Sans réglage, il exporte tout ce que le courtier garde.
3. Le graphique montre le mois en cours d'export. L'opération peut durer longtemps la première fois.
4. Résultat : dossier `MQL5\Files\ScalpIA_ticks\<SYMBOLE>`.
5. Donner **tout le dossier** au projet, pas seulement un fichier : clic droit sur le dossier, **Compresser** (ou **Envoyer vers >
   Dossier compressé**), puis joindre le fichier `.zip` à la conversation. S'il est refusé parce qu'il est trop gros, le dire dans la
   conversation avec sa taille : on conviendra d'un envoi en plusieurs morceaux.

**Quand relancer.** On peut arrêter et relancer : un mois terminé n'est pas refait. Relancer si le message final le demande :
- « mois incomplets » : MT5 n'a pas tout reçu ;
- « jours de semaine sans aucun tick » : c'est normal pour un jour férié ; sinon des ticks manquent. Ces mois sont redemandés
  aux lancements suivants, trois fois au plus. Attendre quelques minutes entre deux lancements.

Pour redemander absolument tout, même les mois terminés : dans la fenêtre de réglages, mettre **« Refaire aussi les mois deja
termines »** sur `true`. Un fichier n'est jamais remplacé par un autre qui contient moins de ticks sur la même période.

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

**`<SYMBOLE>_<AAAA>_<MM>_etat.txt`** : lignes `cle=valeur` (état, règle d'heure du CSV, essais, comptes, jours vides), écrit pour
chaque CSV. Le mois est sauté à la prochaine exécution si l'état est `complet` (ou `complet_avec_trous` après 3 essais), si la
règle d'heure est la même et si le CSV a la taille notée.

**`<SYMBOLE>_info.json`** : symbole, décimales, serveur, règle d'heure et décalage mesuré (partie `heure`), total des ticks, premier et
dernier tick, et pour chaque mois : `etat`, `regle` (celle du CSV présent), `essais`, `ticks`, `octets`, `sans_prix`, `reculs`, `jours_vides`, `jours_en_erreur`.

| `etat` | Sens |
|---|---|
| `complet` | mois fini, lu sans erreur, des ticks chaque jour de semaine |
| `complet_avec_trous` | mois fini, lu sans erreur, mais avec des jours de semaine sans tick : refait, 3 fois au plus (`essais`, comptés seulement si MT5 est connecté) |
| `en_cours` | mois actuel : sera refait |
| `incomplet` | MT5 a signalé une erreur ou le script a été arrêté : sera refait |
| `borne` | mois coupé par les dates demandées |
| `vide` | aucun tick |
| `ancien_garde` | MT5 donne maintenant moins de ticks que le fichier déjà présent, sur la même période : l'ancien est gardé, avec sa propre `regle` et ses propres comptes |

La dernière règle protège l'historique : si le courtier efface ses vieux ticks, relancer l'export ne détruit rien.

`jours_vides` : jours de semaine (heure du serveur) sans aucun tick. Les jours d'avant le plus ancien tick n'y sont pas, quand MT5 a
donné ce tick sans erreur. Avant de déclarer vide un jour de semaine, le script connecté le redemande pendant 15 secondes ; après 5 jours
vides de suite il n'insiste plus, jusqu'au prochain tick.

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
- Refus (code 3) dès qu'un champ, à n'importe quel niveau, n'est pas un de ceux que MesureCompte écrit ; si un texte contient 6
  chiffres de suite ou plus ; si le levier, le nombre d'ordres, les niveaux de marge, le build ou le ping sont trop grands pour être
  vrais ; ou si un chemin `C:\Users\...` apparaît. Le message ne répète pas la valeur. Sur un fichier tronqué, seuls les noms de champs
  parlants (« login », « numero_compte »...) sont cherchés, et le fichier n'est de toute façon pas utilisé.
- **Limite** : un nom de personne écrit à la place d'un texte attendu (la société, par exemple) ne peut pas être reconnu. Le lecteur
  avertit si la société n'est pas Fusion.
- `valeur_tick` n'est donnée comme mesurée que si le calcul de MT5 (`OrderCalcProfit`) est là. Devise de l'indice = devise du compte :
  c'est ce calcul qui compte. Devises différentes : point × contrat est retenu si le mode de calcul est de type CFD ou FOREX et si le
  taux de change déduit est à moins de 10 % de celui de `labo/config` (connu seulement pour un compte en USD ; sinon il est affiché
  « à vérifier »).
- Spread jugé « confirmé » à 10 % près de la moyenne annoncée ; swap jugé « confirmé » à 25 % près, car il change chaque jour. Ces
  deux seuils sont des choix, pas des mesures.
- Seule la saison (été ou hiver américain) du jour de la mesure est comparée et proposée ; l'autre garde les horaires publiés.
- `stops_level` est proposé en **points MT5**, pas en prix de l'indice : multiplier par `point` avant de l'utiliser dans le moteur.

**`importer_ticks_mt5.py`** — codes : 0 importé, 1 données refusées, 2 mauvais usage.
- S'arrête si la règle demandée contredit celle du script ou le décalage mesuré (`--forcer` pour passer outre), si un fichier n'a
  pas la taille annoncée, si l'heure UTC recalculée avec la règle du mois diffère de celle du fichier, ou si un champ de `_info.json`
  manque ou a un mauvais type.
- Avertit pour chaque mois qui a des jours de semaine sans tick, et pour un fichier sans aucun tick.
- Si les mois n'ont pas tous la même règle d'heure (règle changée et ancien fichier gardé) : les ticks présents dans deux fichiers
  sont écartés une fois et comptés ; dans l'autre sens, une heure peut manquer à la jonction.
- `--s1` : un mois dont aucun tick ne passe le filtre du laboratoire est signalé et n'a pas de couche à une seconde.
- Écrit `<sortie>/brut/<NOM>/Fusion_<NOM>_<AAAA>_<MM>.zip`, au format des archives Exness, puis relit chaque archive avec
  `labo.donnees.exness.lire_zip` et exige des ticks identiques.
- Doublons, spreads nuls ou négatifs : comptés et gardés (`convertir.py` les retire ensuite). Ticks sans prix ou sans changement de
  bid ni d'ask : écartés et comptés.
- **Zone scellée** : un mois qui commence après le début de cette zone va dans `<sortie>/scelle/brut/`, sans couche à une seconde. Le
  résumé ne contient aucun prix. **Mai 2026 est à cheval** : la zone scellée commence le 31 mai 2026 à 21:00 UTC. Ce mois reste entier
  dans `brut/`, comme pour les autres sources, avec un avertissement et le nombre de ticks concernés : `labo/donnees/acces.py`
  s'arrête à la frontière tant que la zone est verrouillée. Ne pas lire ce mois autrement.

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
| `StringFormat`, `IntegerToString`, `DoubleToString`, `StringToInteger`, `StringToDouble`, `NormalizeDouble`, `EnumToString` | `convert/…` | `DoubleToString` : 0 à 16 décimales |
| `StringFind`, `StringReplace`, `StringSplit`, `StringSubstr`, `StringLen`, `StringGetCharacter`, `StringToUpper`, `StringTrimLeft`, `StringTrimRight` | `strings/…` | `StringFind` : -1 si non trouvé ; `StringReplace` rend le nombre de remplacements, -1 si échec |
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
| Reprise ; CSV raccourci ; dates plus étroites | mois gardé ; mois refait à l'identique (version 1.00) ; ancien fichier gardé |
| Version 1.01 : mois avec deux jours retirés, puis rendus | `complet_avec_trous`, puis refait seul : `complet`, fichier identique à l'export complet |
| Version 1.01 : règle d'heure changée, avec puis sans perte de ticks | sans perte : 580 ticks au lieu de 582, fichier remplacé ; avec perte : ancien fichier gardé, sa règle est notée |
| Version 1.01, copie d'essai qui se croit connectée | jours vides redemandés 15 s (80 s en tout), essais 1, 2, 3, puis mois gardé |
| Version 1.01 : `AUS200`, mars 2025, exporté deux fois (la seconde avec « tout refaire ») | premier CSV identique octet par octet à celui de la version 1.00 ; import identique tick par tick à l'original ; au second, 409 510 ticks aussi |
| Version 1.01 de `MesureCompte` sur les mêmes symboles d'essai | mêmes mesures que la version 1.00 |
| Règles d'heure du script (New York, Europe, fixe) sur les deux passages à l'heure d'hiver 2025 | même heure UTC que Python sur les 1 008 ticks ; New York vérifié aussi avec la base des fuseaux |
| `essais_lecteurs.py --mois-reel` : 25 essais | tous réussis ; ils comprennent la troncature du fichier en de nombreux points et le remplacement de chaque valeur par des valeurs absurdes, sans plantage |

### NON EXÉCUTÉ DANS MT5 sur un vrai compte

Aucun compte n'est connecté dans ce conteneur. Ne sont donc vérifiés que par la compilation et la documentation :

- tout ce qui demande un serveur : partie `compte`, ping, décalage serveur-UTC mesuré et choix automatique de la règle ;
- `OrderCalcMargin` et `OrderCalcProfit` avec de vrais prix (hors ligne, le script a écrit `null`, sans s'arrêter) ;
- les vraies fiches de Fusion : lots, swaps, séances, niveaux de stops ; les symboles d'essai n'ont que des valeurs par défaut ;
- le **téléchargement** des ticks depuis le serveur : durée, reprises après l'erreur 4403, jours incomplets, jours vides
  pendant un téléchargement ;
- le retrait d'un symbole ajouté à l'Observation du marché ;
- le glisser-déposer et la fenêtre de réglages (les scripts d'essai étaient lancés par fichier de configuration).

L'affichage d'un compte connecté par `lire_mesure_compte.py` a été essayé avec des valeurs **fabriquées**.

## 7. Limites connues

1. La durée de la première mesure est inconnue. Le script s'arrête de lire après 8 minutes, mais un dernier appel à MT5 peut ajouter
   45 secondes. Les 14 indices sont mesurés d'abord ; la recherche du plus ancien tick vient après, avec le temps qui reste, car
   demander une vieille date fait télécharger à MT5 tous les ticks depuis cette date. À la première exécution, elle peut donc être
   incomplète (`limite_trouvee` faux), et MT5 peut continuer à télécharger ensuite. La sauter : « Mois sondes » à 0.
2. 14 jours de ticks décrivent la période récente, pas l'année. Les spreads d'un compte démo peuvent différer de ceux d'un compte réel.
3. MT5 peut rendre une journée partielle sans le signaler ; rien ne permet au script de le savoir. `jours_vides` et le nombre de
   ticks par mois aident à le repérer. `MesureCompte`, pressé par le temps, croit une journée vide après trois réponses vides : une
   journée manquante peut alors compter comme un long silence ; comparer `jours_cotes` au nombre de jours ouvrés.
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

## 9. Après la relecture

Une relecture indépendante a trouvé 12 défauts : aucun bloquant, 4 importants, 8 mineurs. Tous étaient fondés. R11 est corrigé
autrement que proposé en premier. Les deux scripts passent en version 1.01 ; compilation : 0 erreur, 0 avertissement. Les nouveaux
essais Python échouent sur les anciens lecteurs et réussissent sur les nouveaux.

**R1, mois troué marqué « complet » : corrigé.** Un jour de semaine vide est redemandé pendant 15 secondes. S'il reste vide, le mois
devient `complet_avec_trous` et il est refait aux exécutions suivantes, 3 fois au plus. Les jours vides sont dans le message final et
dans une alerte de l'importeur ; le réglage « tout refaire » est dans le mode d'emploi. La correction couvre aussi le premier jour de
semaine du mois, que le changement d'heure UTC coupe et que l'ancien code ne contrôlait jamais. Preuve : essais dans le MT5 hors
ligne (§6). La réponse vide pendant un vrai téléchargement reste **NON EXÉCUTÉE DANS MT5**.

**R2, numéro de compte sous une clé inattendue : corrigé.** Liste blanche de toutes les clés à tous les niveaux, bornes sur les
nombres du compte, refus de 6 chiffres de suite dans un texte et des champs écrits deux fois. `MesureCompte` n'écrit plus le nombre de
ticks dans ses textes d'erreur, car une journée de 100 000 ticks aurait fait refuser un bon fichier. Preuve :
`test_champs_inconnus_et_nombres_suspects` (19 cas). Un nom de personne mis dans « société » reste indétectable (§4).

**R3, valeur du tick « confirmée » sans mesure : corrigé.** Voir la règle au §4. L'exemple du relecteur (mode FUTURES, facteur 20) donne
maintenant CONTREDIT, et le swap utilise la même valeur. Preuve : `test_valeur_du_tick`.

**R4, plantage avec `--s1` : corrigé dans l'importeur.** Le mois est signalé et sauté, le résumé est écrit. La cause reste dans
`labo/donnees/convertir.py` (ligne 180) : `convertir_mois` ne prévoit pas que son filtre retire tous les ticks. Preuve :
`test_mois_dont_aucun_tick_ne_passe_le_filtre`.

**R5, règle d'heure changée et ancien fichier gardé : corrigé.** La règle est écrite pour chaque mois. L'ancien fichier n'est gardé que
s'il contient plus de ticks sur la période commune, et non plus parce qu'il est plus long. L'importeur contrôle chaque mois avec sa
propre règle. Preuve : dossier `essai/exemple_deux_regles` écrit par MT5, `test_deux_regles_dans_un_dossier`.

**R6, sondage de 36 mois : corrigé.** Les 14 indices sont mesurés d'abord, le sondage vient ensuite. Limite écrite au §7. Preuve : même
résultat hors ligne ; l'effet sur un vrai téléchargement est **NON EXÉCUTÉ DANS MT5**.

**R7, décalage écrit en texte : corrigé.** Types et présence des champs de `_info.json` contrôlés. Preuve : `test_info_mal_typee`.

**R8, nom « .. » : corrigé**, pour `--nom`, `--prefixe` et le nom lu dans `_info.json`. Preuve : `test_noms_refuses`.

**R9, mois vide : corrigé.** Message en français, plus d'avertissement technique. Preuve : `test_mois_vide`.

**R10, faux silence après une journée incomplète : corrigé.** Le premier tick d'une journée incomplète ne sert plus de borne. Preuve :
relecture du code et compilation ; aucune journée incomplète n'a pu être provoquée hors ligne, donc **NON EXÉCUTÉ DANS MT5**.

**R11, 31 mai 2026 au soir : signalé, mois non coupé.** Le relecteur proposait de couper le mois en deux, ou au minimum d'avertir.
Couper créerait un fichier `scelle/brut/..._2026_05` que `labo/donnees/acces.py` ne lit pas : il cherche le mois à cheval entier dans
`brut/` et coupe lui-même à la frontière. L'importeur garde donc cette convention, avertit et compte les ticks concernés. Preuve :
`test_mois_a_cheval_sur_la_zone_scellee`.

**R12, mode d'emploi : complété** (§1.1 à §1.3) : où prendre les deux fichiers, comment transmettre les résultats, que faire si un
script ne se lance pas.
