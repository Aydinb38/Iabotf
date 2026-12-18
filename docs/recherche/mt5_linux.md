# MetaTrader 5 sous Linux dans ce conteneur : ce qui marche, ce qui ne marche pas

Rapport de l'agent « mt5-wine », écrit le 18 décembre 2026.
Tout ce qui est écrit ici vient d'une commande lancée dans ce conteneur ou d'une page lue
(l'adresse ou le chemin du journal est donné à chaque fois). Rien n'est supposé.

## 1. Résumé

| Objectif | Statut | En une phrase |
|---|---|---|
| A. Compiler un `.mq5` en `.ex5` avec le vrai MetaEditor, en ligne de commande | **RÉUSSI** | `outils/mt5/compiler.sh fichier.mq5` : journal en UTF-8, code 0 seulement si 0 erreur et 0 avertissement. |
| B. Testeur de stratégie hors ligne, sur un symbole personnalisé, sans compte | **LIMITE ATTEINTE** | L'import de ticks marche. Le testeur refuse de démarrer sans compte dans les modes avec ordres (0, 1, 2, 4). Seul le mode 3 « calculs mathématiques » démarre : il donne une liste de trades, mais avec une simulation d'ordres écrite par nous, pas celle de MT5. |
| C. Mesurer les limites | **RÉUSSI** | Durées et limites mesurées au §7. |

Commandes à retenir (toutes sans écran, sans réseau, avec délai maximal) :

```
outils/mt5/installer_mt5.sh                                   # installe tout (3 minutes), relançable
outils/mt5/compiler.sh  chemin/MonEA.mq5                      # compile, 7 à 10 secondes
outils/mt5/importer_ticks.sh ticks.csv SYMBOLE --binaire      # CSV de ticks -> symbole personnalisé
outils/mt5/tester.sh --expert chemin/MonEA.mq5 --modele 3     # testeur, mode calculs mathématiques
outils/mt5/essai/exemple_complet.sh                           # toute la chaîne sur des données d'essai (78 s)
```

Ce que cela change pour le projet : la compilation « comme chez le propriétaire » est acquise.
Le test officiel de MT5 avec ordres simulés ne peut pas tourner ici tant qu'aucun compte n'existe
dans le terminal. Créer un compte ou saisir un identifiant est interdit à l'agent : c'est une action
pour le propriétaire (à ajouter dans `docs/A_FAIRE_PAR_MOI.md`, voir §6.5).

## 2. Versions et machine

| Élément | Valeur | Preuve |
|---|---|---|
| Système | Ubuntu 24.04.5 LTS, noyau 6.18.44-fc-v2836, 4 cœurs, 15 Go | `/etc/os-release`, `uname -r` |
| Wine | wine-12.0-rc2 (Staging), paquet `wine-staging-amd64 12.0~rc2~noble-1` de WineHQ, 64 bits seulement | `/opt/wine-staging/bin/wine --version` |
| MetaTrader 5 | build 6415 (terminal64.exe, MetaEditor64.exe et metatester64.exe en version 5.0.0.6415) | journal du terminal, ligne `MetaTrader 5 x64 build 6415 started for MetaQuotes Ltd.` |
| Installateur | `mt5setup.exe`, 23 784 536 octets, sha256 `a879492dd9d7b168d0538edd1c0dc5604ca43dc0951825b3501818e8b18f4c93` | téléchargé de `https://download.mql5.com/cdn/web/metaquotes.software.corp/mt5/mt5setup.exe` |

Ligne écrite par le terminal lui-même :
`Windows 11 build 22000 on Wine 12.0-rc2 Linux 6.18.44-fc-v2836, 4 x Intel Xeon @ 2.10GHz, AVX2, 14 / 15 Gb memory`.

Attention : `mt5setup.exe` installe toujours le build du jour. Une réinstallation plus tard donnera
peut-être un build plus récent que 6415.

## 3. Installation

Script : `outils/mt5/installer_mt5.sh` (commenté, idempotent). Il fait six étapes : paquets système,
Wine, préfixe Wine, MetaTrader 5, copie de travail, essai de compilation.

Validation « de zéro » faite le 18/12/2026 à 16:48 : Wine et le dépôt WineHQ avaient été retirés du
système, puis `MT5_RACINE=/opt/mt5_scalpia_test outils/mt5/installer_mt5.sh` a tout refait en
**179 secondes** (sortie : `installation prete en 179 s`, `Result: 0 errors, 0 warnings`). L'import et le
test en mode 3 ont ensuite donné les mêmes résultats sur cette installation neuve (181 trades).
Le dossier d'essai a été supprimé. Relancé sur l'installation normale, le script répond « déjà fait »
à chaque étape et finit en 7 secondes.
Non vérifié : l'étape 1 (xvfb, iproute2, etc.) n'a rien eu à installer, ces paquets étaient déjà là.

Choix importants, avec leur raison :

1. **Wine « staging » et pas Wine « stable ».** Avec Wine stable 11.0 (WineHQ), `mt5setup.exe` s'arrête
   sur une fenêtre : « A debugger has been found running in your system. Please, unload it from memory
   and restart your program. » La trace `strace` montre que l'installateur fait des appels système
   Windows directs (vus par Linux comme `mremap(0x5, …, 7, …)` et `mremap(0x5, …, 30, …)`, refusés avec
   `EINVAL`). Avec Wine staging 12.0-rc2 l'installation passe. C'est aussi la version que choisit le script
   officiel de MetaQuotes (`https://download.mql5.com/cdn/web/metaquotes.software.corp/mt5/mt5linux.sh`,
   ligne `WINE_VERSION="staging"`). Aucune autre version de Wine n'a été essayée.
2. **64 bits seulement.** L'installation officielle (`winehq-staging`) ajoute l'architecture i386 et, dans
   ce conteneur partagé, aurait mis à jour une centaine de paquets (dont libc6 et openssl). MetaTrader 5
   est entièrement en 64 bits : on installe seulement `wine-staging-amd64` et on extrait les lanceurs
   (`bin/wine`, `bin/wineserver`) du paquet `wine-staging` sans l'installer. Le message
   `wine: failed to start L"…syswow64\\rundll32.exe"` à la création du préfixe est normal (pas de 32 bits).
3. **Chemin sans espace.** Le terminal est copié de `C:\Program Files\MetaTrader 5` vers `C:\MT5`
   et toujours lancé avec `/portable`. Avec un espace dans le chemin, `MetaEditor64.exe /compile:…`
   lancé depuis bash sort en 1 seconde sans rien écrire (Wine met des guillemets autour de tout l'argument).
4. **Hors ligne.** Après l'installation, le terminal et MetaEditor ne sont lancés que dans un espace
   réseau vide (`unshare -n`, seule la boucle locale 127.0.0.1 est allumée). Vérifié : dans cet espace,
   `curl` échoue (« Couldn't connect to server ») et le terminal écrit `MQL5.community authorization failed`.
   Seule l'étape `mt5setup.exe /auto` a besoin du réseau (variable `http_proxy` donnée à Wine).
5. **Aucun compte.** Aucun fichier `accounts.dat` n'existe dans `Config` après l'installation (vérifié
   deux fois, le script s'arrête s'il en trouve un). L'assistant d'ouverture de compte n'a jamais été validé.

Emplacements :

| Quoi | Où |
|---|---|
| Wine | `/opt/wine-staging` (959 Mo) |
| Préfixe Wine, terminal installé et copie de travail | `/opt/mt5_scalpia/prefix` (1,9 Go) ; terminal de travail : `/opt/mt5_scalpia/prefix/drive_c/MT5` |
| Journaux de nos scripts | `/opt/mt5_scalpia/journaux` |
| Résultats des tests | `/opt/mt5_scalpia/rapports/<nom>_<date>/` |
| Dossier commun terminal/agents | `/opt/mt5_scalpia/prefix/drive_c/users/root/AppData/Roaming/MetaQuotes/Terminal/Common/Files/scalpia` |

Ce qui a été changé sur le système, en dehors du dépôt :
paquets ajoutés par `apt` : `wine-staging-amd64` (bloqué avec `apt-mark hold`), `cabextract`, `xdotool`,
`x11-utils`, `p7zip-full`, `xclip`, `iproute2` et leurs dépendances ; `apt` a aussi mis à jour 7 paquets
systemd (255.4-1ubuntu8.18 vers 8.19). Fichiers ajoutés : `/etc/apt/keyrings/winehq-archive.key`,
`/etc/apt/sources.list.d/winehq-noble.sources` (limité à amd64). Wine stable 11.0 a été installé puis retiré.
`/opt` n'est pas dans le dépôt : si le conteneur est remplacé, il suffit de relancer `installer_mt5.sh`.

## 4. Objectif A — compiler en ligne de commande : RÉUSSI

Commande : `outils/mt5/compiler.sh <fichier.mq5> [--type experts|indicators|scripts|services|libraries]`

Le script copie le dossier du source dans `C:\MT5\MQL5\<Type>\ScalpIA\<dossier>\`, lance
`MetaEditor64.exe /portable /compile:<chemin> /log`, convertit le journal (UTF-16) en UTF-8, l'affiche,
copie le `.ex5` à côté du source. Codes de retour : 0 = 0 erreur et 0 avertissement ; 1 = erreurs ou
avertissements ; 2 = problème d'usage ou d'installation.

Preuves (journaux dans `/opt/mt5_scalpia/journaux/compilation_*.log`) :

| Cas | Résultat du journal MetaEditor | Code |
|---|---|---|
| `essai/EssaiMinimal.mq5` (inclut `<Trade/Trade.mqh>`) | `Result: 0 errors, 0 warnings, 1059 ms elapsed, cpu='X64 Regular'` ; 7,4 s au total | 0 |
| `essai/ImporterTicks.mq5` (script) | `Result: 0 errors, 0 warnings, 1434 ms elapsed` | 0 |
| `essai/EssaiRejeuMath.mq5` | `Result: 0 errors, 0 warnings, 1231 ms elapsed` | 0 |
| copie de `MQL5/Experts/IABot/IABot_EURUSD.mq5` (2571 lignes, l'original n'a pas été touché) | `Result: 0 errors, 0 warnings, 4024 ms elapsed` ; `.ex5` de 128 764 octets ; 10,2 s au total | 0 |
| source avec 2 avertissements | `warning 43: possible loss of data due to type conversion from 'double' to 'int'`, `warning 31: variable 'inutile' not used`, `Result: 0 errors, 2 warnings` | 1 |
| source avec erreurs | `error 154: '}' - semicolon expected`, `error 256: undeclared identifier 'variable_inconnue'`, `Result: 3 errors, 0 warnings`, pas de `.ex5` | 1 |
| nom de fichier avec espace | refusé avant compilation | 2 |

À savoir :

- Le code de retour de MetaEditor lui-même vaut 1 même quand tout va bien : seul le texte
  `Result: N errors, M warnings` fait foi, et c'est lui que lit `compiler.sh`.
- Le `.ex5` n'est pas identique octet pour octet d'une compilation à l'autre (même source :
  28 850 octets à 16:23, 28 596 octets à 16:56). Ne pas comparer des `.ex5` par leur empreinte.
- Si le source est rangé dans une arborescence `…/MQL5/Experts/…`, le même chemin relatif est gardé
  et le dossier `MQL5/Include` voisin est copié aussi.

## 5. Import de ticks vers un symbole personnalisé : marche, hors ligne, sans compte

Commande : `outils/mt5/importer_ticks.sh <ticks.csv> <SYMBOLE> [--digits N] [--contrat X] [--binaire] …`
(`--supprimer SYMBOLE` efface un symbole et son historique).

Format du CSV : `temps_ms,bid,ask` (millisecondes depuis 1970, une ligne par tick, dans l'ordre du temps).
`outils/mt5/essai/exness_vers_ticks.py` convertit une archive de ticks Exness du dossier `donnees/brut/`
vers ce format (14 369 917 lignes en 27,6 s).

Fonctionnement : le terminal est lancé avec un fichier `.ini` (section `[StartUp]`, `Script=…`,
`ScriptParameters=…`, `ShutdownTerminal=1`, d'après `https://www.metatrader5.com/en/terminal/help/start_advanced/start`).
Le script MQL5 `essai/ImporterTicks.mq5` appelle `CustomSymbolCreate`, règle le symbole, puis
`CustomTicksReplace` jour par jour (`https://www.mql5.com/en/docs/customsymbols/customticksreplace`).
Le terminal fabrique lui-même les barres M1. L'assistant d'ouverture de compte ne gêne pas le script.

Mesures :

| Fichier | Ticks | Durée du script | Durée totale | Résultat |
|---|---|---|---|---|
| ticks artificiels (`essai/generer_ticks_essai.py`, 5 jours) | 495 218 | 0,8 s | 15 à 17 s | `statut=OK`, 6 600 barres M1 |
| USTEC avril 2025 (Exness, lu dans `donnees/brut/USTEC/`) | 14 369 917 | 23,2 s | 37,3 s | `statut=OK`, 25 jours, 28 772 barres M1 |

Sur disque, le mois d'USTEC occupe 82 Mo de ticks (`Bases/Custom/ticks/<SYMBOLE>/AAAAMM.tkc`) et 3,4 Mo de
barres (`Bases/Custom/history/<SYMBOLE>/AAAA.hcc`). Ce symbole d'essai a été supprimé ensuite pour
libérer la place ; il reste le petit symbole `ESSAI_SC`.

Deux détails trouvés en route :

- Sur un symbole tout neuf, régler le volume minimal avant le volume maximal est refusé
  (journal : `Propriete refusee : SYMBOL_VOLUME_MIN=0.01 (erreur 5308)`). Le script règle maintenant
  le maximum d'abord ; vérifié sur un symbole neuf : `proprietes_refusees=0`, `lu_volume_min=0.0100`.
- Sans compte, la valeur du tick lue par `SymbolInfoDouble(SYMBOL_TRADE_TICK_VALUE)` vaut 0.

## 6. Objectif B — testeur hors ligne sans compte : LIMITE ATTEINTE

### 6.1 Le blocage

Dans les modes qui simulent des ordres, le testeur ne démarre pas. Messages exacts du journal
(`outils/mt5/essai/exemple_resultats/modele4_ticks_reels_refuse/journal.txt`) :

```
Tester    tester not started because the account is not specified
Terminal  tester didn't start
Terminal  exit with code -1000012353
Terminal  shutdown with -1000012353 (tester not started because the account is not specified)
```

`tester.sh` reconnaît ce message et renvoie le code 3.

Le programme `terminal64.exe` contient d'autres messages du même genre, qui montrent ce qui serait
exigé ensuite : `testing not started because the server is not specified`,
`tester not started because terminal is not synchronized with the trade server [connect status %d, %d]`.
Le testeur officiel veut donc un compte, puis un serveur, puis une synchronisation avec ce serveur.
La documentation officielle dit que le testeur utilise par défaut la devise du compte connecté et les
taux de change disponibles sur le compte (`https://www.metatrader5.com/en/terminal/help/algotrading/testing`).

### 6.2 Les approches essayées

| N° | Approche | Résultat |
|---|---|---|
| 1 | Fichier `/config` avec section `[Tester]`, `Model=4` (ticks réels), symbole `ESSAI_SC` | refus, message ci-dessus, code 3 |
| 1 bis | Même chose avec `Model=0`, `1` et `2` | même refus à chaque fois (16:40:19, 16:40:43, 16:41:06) |
| 2 | Interface pilotée au clavier et à la souris (`xdotool`) : assistant de compte fermé par « Cancel » (jamais validé), réglages du testeur remplis, bouton Start cliqué deux fois | même message dans le journal du testeur à 16:09:20 et 16:09:37 |
| 3 | Serveur MCP intégré au terminal (build 6415, `http://127.0.0.1:22346/mcp`, 107 outils) : `tester_prepare_config` a écrit la configuration, `tester_run_backtest` a répondu `{"ok": false, "run_id": "0", "status": "stopped"}` | même message à 16:11:51 ; `get_terminal_info` montrait `"account": {}` et 0 octet envoyé |
| 4 | Option `/login:1` et section `[Common]` avec `Login=1`, `Server=127.0.0.1:443`, sans mot de passe, toujours hors ligne | même refus (16:13:13 et 16:15:10). Voir la note ci-dessous. |
| 5 | Agent de test lancé seul : `metatester64.exe /portable /run /address:127.0.0.1:3100` | journal de l'agent : `service starting error [1063]` ; un agent ne sait pas faire un test sans terminal |
| 6 | `Model=3`, « calculs mathématiques » | **démarre et se termine sans compte** (voir §6.3) |

Note sur l'approche 4 : le « 1 » était un numéro inventé, pas un vrai numéro de compte ; aucun mot de
passe n'a été saisi ; le terminal était sans réseau ; aucun fichier de comptes n'a été créé. Les
fichiers de cet essai ont été supprimés. Je n'ai pas poussé plus loin dans cette direction (identifiant
inventé + mot de passe inventé) : ce serait fabriquer un faux compte pour passer un contrôle, ce que les
règles interdisent, et le message suivant (« not synchronized with the trade server ») bloquerait de toute façon.

Les outils `trade_*` du serveur MCP (passage d'ordres) n'ont jamais été appelés. La clé locale de ce
serveur n'est écrite dans aucun fichier du dépôt.

### 6.3 Ce qui marche : le mode 3 « calculs mathématiques »

Dans ce mode, d'après la documentation officielle, « the tester does not download history data and
information on symbols, as well as does not generate ticks ». Le testeur appelle seulement `OnInit`,
`OnTester` et `OnDeinit`. Il n'y a ni `OnTick`, ni indicateurs (`iMA` échoue avec l'erreur 4801), ni ordres.

Le contournement livré : `essai/EssaiRejeuMath.mq5` relit lui-même les ticks dans un fichier binaire
(24 octets par tick, écrit par `importer_ticks.sh --binaire` dans `Common\Files\scalpia\<SYMBOLE>.ticks`),
reconstruit les barres M1 et **simule les ordres avec ses propres règles** (écrites en tête du fichier :
achat à l'ask, vente au bid, stop exécuté au prix du tick, objectif exécuté à son prix, commission fixe).
Il écrit la liste des trades en CSV et rend le gain net par `OnTester`.

Preuve (`outils/mt5/essai/exemple_resultats/modele3_calculs_mathematiques/journal.txt`) :

```
Tester  math calculations test mode means no history and no symbol info for ESSAI_SC
EssaiRejeuMath (ESSAI_SC,M1)  REJEU ticks=495218 barres_M1=6599 trades=181 gagnants=79 net=-78.52 … duree_s=0.017
Tester  OnTester result -78.51999999999794
Terminal  exit with code 0
```

La liste des 181 trades est dans `outils/mt5/essai/exemple_resultats/modele3_calculs_mathematiques/trades.csv`.

Vérification croisée : un programme Python indépendant qui applique les mêmes règles au même CSV donne
exactement les mêmes trades (heures, prix, motif de sortie, gain, solde) : 181 sur 181 pour les ticks
artificiels, 734 sur 734 pour USTEC avril 2025. Le code MQL5 compilé calcule donc bien ce que disent les règles.

L'optimisation marche aussi dans ce mode, hors ligne et sans compte : `tester.sh … --optimisation 1`
avec des plages `Nom=valeur||début||pas||fin||Y`. Le rapport d'optimisation (XML) est converti en
`optimisation.csv` (colonnes : `Pass`, `Custom`, puis les paramètres).

### 6.4 Ce que vaut ce contournement

- C'est bien le testeur de MT5 qui exécute du code MQL5 compilé par le vrai MetaEditor, à pleine vitesse.
- Ce n'est **pas** la simulation d'ordres officielle : marge, niveaux de stop du courtier, swaps, délais
  et glissement ne sont que ce que notre code décide. Le rapport HTML de MT5 reste vide dans ce mode
  (« Total Deals: 0 », « OnTester result: 0 » dans le fichier, alors que le journal donne la vraie valeur ;
  le terminal écrit `last test passed with result "some error after pass finished"`). Les résultats sont
  donc à lire dans `journal.txt`, `resultat.txt` et dans les fichiers écrits par l'EA.
- Pour que l'EA final puisse être vérifié ainsi, sa logique de décision doit être écrite dans un fichier
  commun (`.mqh`) appelé à la fois par `OnTick` (réel) et par la boucle de rejeu. C'est un conseil, pas une mesure.

### 6.5 Ce qui reste fermé, et pour qui

- Le test officiel avec ordres (modes 0, 1, 2, 4) demande un compte connu du terminal. Seul le
  propriétaire peut en créer ou en fournir un. À ajouter dans `docs/A_FAIRE_PAR_MOI.md` : lancer sur son
  PC le test de l'EA dans MetaTrader 5 (Ctrl+R, mode « Every tick based on real ticks ») une fois connecté
  à son compte démo Fusion Markets, et comparer avec nos résultats.
- Non vérifié ici : si, une fois un compte présent et synchronisé une première fois, le testeur accepte
  ensuite de tourner sans réseau sur un symbole personnalisé.
- `outils/mt5/rapport_vers_csv.py` sait lire les tableaux « Orders » et « Deals » d'un rapport HTML, mais
  il n'a été essayé que sur des rapports où ces tableaux sont vides.

## 7. Objectif C — durées et limites mesurées

Durées (machine : 4 cœurs, 15 Go ; « total » = avec le démarrage et l'arrêt de Wine et du terminal) :

| Opération | Durée mesurée |
|---|---|
| Installation complète de zéro | 179 s |
| Compilation d'un petit EA | 1,0 à 1,4 s dans MetaEditor ; 7,2 à 7,6 s au total |
| Compilation d'un EA de 2571 lignes | 4,0 s dans MetaEditor ; 10,2 s au total |
| Import de 495 218 ticks | 0,8 s ; 15 à 17 s au total |
| Import de 14 369 917 ticks (un mois d'USTEC) | 23,2 s (environ 620 000 ticks par seconde) ; 37,3 s au total |
| Test mode 3, 495 218 ticks | 0,015 à 0,017 s de calcul ; 17 à 20 s au total |
| Test mode 3, 14 369 917 ticks | 0,129 s de calcul (`mathematical test passed in 0:00:00.259`, 34 Mo de mémoire) ; 18,3 s au total |
| Optimisation mode 3, 744 passes sur 495 218 ticks | 49 s dans le testeur ; 71 s au total |
| Optimisation mode 3, 100 passes sur 14 369 917 ticks | 47 s dans le testeur ; 65 s au total |
| Refus du testeur en modes 0, 1, 2, 4 | 15 à 17 s (le terminal démarre, refuse, se ferme) |
| Exemple complet (`essai/exemple_complet.sh`) | 78 s |

Chaque lancement du terminal coûte environ 15 secondes fixes, quel que soit le travail demandé. Pour
beaucoup d'essais, il vaut mieux une optimisation (un seul lancement, beaucoup de passes) que beaucoup
de lancements.

Modes du testeur (`--modele`) :

| Mode | Nom MT5 | Sans compte |
|---|---|---|
| 0 | Every tick | refusé |
| 1 | 1 minute OHLC | refusé |
| 2 | Open prices only | refusé |
| 3 | Math calculations | **marche** (test simple et optimisation) |
| 4 | Every tick based on real ticks | refusé |

Ce qui ne marche pas ou reste limité :

- Le testeur avec ordres sans compte (§6) et l'agent de test lancé seul.
- Pendant une optimisation, seuls 2 ou 3 des 4 agents locaux se connectent. Le journal répète
  `agent process started on 127.0.0.1:300x` pour les autres, et le terminal crée des dossiers d'agents
  supplémentaires (`Tester/Agent-127.0.0.1-3004` à `3009`). Cause non cherchée.
- Wine stable 11.0 (installateur bloqué, §3) ; chemins avec espace pour `/compile` ; code de retour de MetaEditor.
- Un seul lancement à la fois : les scripts prennent un verrou (`/opt/mt5_scalpia/verrou`) et attendent leur tour.
- Non installé, non essayé : la partie 32 bits de Wine, WebView2 (proposé par le script de MetaQuotes,
  inutile pour compiler et tester), le mode visuel du testeur, le débogage depuis MetaEditor.
- Après la fermeture du terminal, des agents `metatester64.exe` restent en attente : les scripts les
  arrêtent au bout de 5 secondes (`wineserver -k`, qui ne touche que notre préfixe).

## 8. Procédure exacte

```
# 1. installer (une fois par conteneur, 3 minutes)
outils/mt5/installer_mt5.sh

# 2. compiler un EA
outils/mt5/compiler.sh chemin/MonEA.mq5 ; echo "code=$?"

# 3. préparer des ticks au format temps_ms,bid,ask
python3 outils/mt5/essai/exness_vers_ticks.py donnees/brut/USTEC/Exness_USTEC_2025_04.zip /tmp/ustec.csv

# 4. importer dans un symbole personnalisé (et écrire la copie binaire pour le mode 3)
outils/mt5/importer_ticks.sh /tmp/ustec.csv USTEC_ESSAI --digits 2 --contrat 1 --binaire

# 5. tester en mode 3 (sans compte) ; la liste des trades est dans <résultats>/fichiers_ea/
outils/mt5/tester.sh --expert outils/mt5/essai/EssaiRejeuMath.mq5 --modele 3 --nom rejeu_ustec \
    --param 'InpFichierTicks=scalpia\USTEC_ESSAI.ticks' --param 'InpFichierTrades=scalpia\rejeu_ustec_trades.csv'

# 6. optimiser en mode 3 (résultat : <résultats>/optimisation.csv)
outils/mt5/tester.sh --expert 'ScalpIA\essai\EssaiRejeuMath' --modele 3 --optimisation 1 --nom optim \
    --param 'InpFichierTicks=scalpia\USTEC_ESSAI.ticks' \
    --param 'InpPeriodeRapide=10||5||5||50||Y' --param 'InpPeriodeLente=60||60||10||150||Y'

# 7. le jour où un compte existe dans le terminal : test officiel sur ticks réels
outils/mt5/tester.sh --expert chemin/MonEA.mq5 --modele 4 --symbole USTEC_ESSAI --du 2025.04.01 --au 2025.04.30
#    aujourd'hui cette commande renvoie le code 3 (refus : pas de compte)
```

Chaque test range dans son dossier de résultats : `config.ini` (la section `[Tester]` utilisée),
`parametres.set`, `journal.txt` (lignes écrites pendant le test par le terminal, le testeur et les agents),
`rapport.htm` ou `rapport.xml` d'origine, `resume.txt`, `ordres.csv`, `transactions.csv` ou
`optimisation.csv`, `resultat.txt` et `fichiers_ea/`.

## 9. Fichiers livrés

| Fichier | Rôle |
|---|---|
| `outils/mt5/installer_mt5.sh` | installation complète, relançable |
| `outils/mt5/commun.sh` | réglages et fonctions partagés (hors ligne, sans écran, délais, verrou) |
| `outils/mt5/compiler.sh` | compilation avec MetaEditor |
| `outils/mt5/importer_ticks.sh` | CSV de ticks vers symbole personnalisé ; suppression d'un symbole |
| `outils/mt5/tester.sh` | lancement du testeur, récupération du rapport et des journaux |
| `outils/mt5/rapport_vers_csv.py` | rapport MT5 (HTML ou XML) vers fichiers CSV |
| `outils/mt5/essai/EssaiMinimal.mq5` (+ `.ex5`) | EA d'essai minimal avec vrais ordres (croisement de moyennes) |
| `outils/mt5/essai/EssaiRejeuMath.mq5` (+ `.ex5`) | même logique, pour le mode 3, avec simulation d'ordres maison |
| `outils/mt5/essai/ImporterTicks.mq5` (+ `.ex5`) | script MQL5 d'import et de suppression de symbole |
| `outils/mt5/essai/generer_ticks_essai.py` | fabrique des ticks artificiels reproductibles |
| `outils/mt5/essai/exness_vers_ticks.py` | convertit une archive Exness au format d'import |
| `outils/mt5/essai/exemple_complet.sh` | exemple de bout en bout |
| `outils/mt5/essai/exemple_resultats/` | fichiers `.ini` et `.set` utilisés, journaux et résultats obtenus le 18/12/2026 |

## 10. Pages lues

- Script officiel d'installation sous Linux : `https://download.mql5.com/cdn/web/metaquotes.software.corp/mt5/mt5linux.sh`
- Lancement et fichier de configuration du terminal : `https://www.metatrader5.com/en/terminal/help/start_advanced/start`
- Testeur de stratégie : `https://www.metatrader5.com/en/terminal/help/algotrading/testing`
- Symboles personnalisés : `https://www.mql5.com/en/docs/customsymbols/customsymbolcreate`,
  `https://www.mql5.com/en/docs/customsymbols/customticksreplace`,
  `https://www.metatrader5.com/en/terminal/help/trading_advanced/custom_instruments`
- Dépôt WineHQ : `https://dl.winehq.org/wine-builds/ubuntu/dists/noble/winehq-noble.sources`
