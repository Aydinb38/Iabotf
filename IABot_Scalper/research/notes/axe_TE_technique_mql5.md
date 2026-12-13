# Axe TE — Technique MQL5 / MetaTrader 5 : testeur, exécution, temps et calendrier, ONNX, industrialisation

- Date : 2026-12-12
- Rédaction : sous-agent « chercheur quantitatif » du workflow IABot_Scalper (axe `technique_mql5`)
- Contexte : EA de scalping / intrajournalier MetaTrader 5 pour un particulier, compte CFD ECN de type IC Markets Raw. Contexte projet tiré de `docs/ENVIRONNEMENT.md` et de `research/notes/fusion_markets.md` (non comptés comme sources de cet axe) : courtier réel Fusion Markets (entité UE), compte hedging, heure serveur UTC+2 / UTC+3, symboles NAS100, US500, US30, GER40, XAUUSD, EA livré en un seul fichier .mq5 sans #include ni CTrade (API OrderSend brute), ONNX autorisé, MetaTrader 5 non exécutable dans le conteneur de développement (Wine).
- Statut : notes de recherche. Aucun code MQL5 exécuté, aucun backtest, aucune donnée de marché téléchargée dans cet axe.

Règles appliquées dans ce document :

1. Seules figurent les pages réellement ouvertes et lues pendant cette session (43 identifiants, TE-01 à TE-43). Les pages ont été téléchargées directement depuis mql5.com et metatrader5.com, puis converties en texte. Les chiffres clés ont été revérifiés sur le texte téléchargé avant rédaction.
2. Le champ « lecture » est exact : `integral` (page lue en entier ou en grande partie) ; `resume_abstract` (extraits ciblés seulement : très longue page de référence, ou article dont seuls l'introduction, la conclusion et certaines sections ont été lus).
3. Les chiffres sont recopiés avec leur unité et leurs conditions. Les calculs faits par moi sont marqués **[calcul TE]**. Les choix de jugement sans source directe sont marqués **[jugement TE]**.
4. Notes de qualité. A = documentation officielle de l'éditeur : aide MetaTrader 5, référence MQL5, MQL5 Book, articles techniques signés MetaQuotes et vérifiables. Attention : « officiel » veut dire « décrit le comportement voulu par l'éditeur », pas « audité de façon indépendante » ; la section 9 relève plusieurs incohérences entre pages officielles. B = article de l'éditeur à ton promotionnel ou contenant des erreurs, ou contenu méthodologique non validé. C = article communautaire détaillé, forum sérieux. D = marketing ou invérifiable (aucune source D retenue).
5. Les renvois aux autres axes (SV, SI, PR, RE) pointent vers les fichiers de notes voisins. Ils ne sont pas des sources de cet axe.

---

## 0. Résumé exécutif (à lire en premier)

1. **Pour un scalper, seul le mode « Every tick based on real ticks » est recevable.** En « 1 minute OHLC » et en « Open prices only », les ordres en attente, les SL et les TP sont exécutés au prix demandé, sans glissement (TE-03), et le mode OHLC ne joue que 4 prix par minute (TE-02). Exemple officiel avec le même EA de cassure, sur EURUSD H1 au premier semestre 2016 : +169,46 en OHLC M1, −466,81 en « Every tick » et −97,24 en ticks réels, pour 96, 158 et 156 trades (TE-41). Le mode choisi peut donc inverser le signe du résultat.
2. **Les ticks réels ne sont pas une vérité absolue.** Ce sont les ticks archivés par le courtier, filtrés par les barres M1. Une minute sans ticks reçoit des ticks générés ; des ticks sans barre M1 sont ignorés (TE-02, TE-11). Le rapport donne une « History Quality » par intervalle, en rouge sous 50 % (TE-04). La profondeur de l'historique de ticks chez Fusion Markets est inconnue (question ouverte).
3. **Le « Random delay » est un stress extrême, pas un modèle de latence.** Le délai est tiré en secondes : de 0 à 8 s avec 90 % de probabilité, de 9 à 18 s avec 10 % (TE-01). La moyenne est d'environ 4,95 s **[calcul TE]**. Le « Fixed delay » peut reprendre le ping mesuré vers le serveur (TE-01). En ligne de commande, `ExecutionMode` vaut −1 (délai aléatoire) ou un délai en millisecondes, plafonné à 600 000 (TE-06). Les délais ne s'appliquent qu'aux requêtes de l'EA, pas au déclenchement des ordres en attente côté serveur (TE-01).
4. **Les coûts doivent être saisis explicitement.** Le spread n'est pas modélisé : il vient de l'historique et le testeur le traite toujours comme flottant (TE-03, TE-11). Les commissions se règlent dans « Advanced testing settings » ou via l'option « Use predefined commissions » (TE-01). Le réglage couvre le moment du prélèvement (instantané, journalier, mensuel), l'assiette (par lot ou par deal), l'unité (argent, %, points) et le sens (entrée, sortie). Le calcul du profit en pips supprime les swaps, les commissions et le contrôle de marge (TE-01) : il est à proscrire pour la validation. La liste documentée des clés de la section [Tester] du fichier .ini ne contient aucune clé de commission (TE-06) ; c'est à vérifier avant d'automatiser.
5. **L'heure GMT est inutilisable dans le testeur.** Pendant un test, TimeLocal(), TimeTradeServer() et TimeGMT() renvoient la même valeur (TE-11, TE-26, TE-03). En réel, TimeGMT() et TimeTradeServer() dépendent des réglages horaires du PC ; seul TimeCurrent() (heure du dernier tick) vient du serveur (TE-26). Toute règle horaire (ouverture de New York, fin de séance, news) doit donc être codée en heure serveur à partir de TimeCurrent(), avec une table explicite des changements d'heure **[jugement TE]**.
6. **Le calendrier économique est inaccessible dans le testeur.** L'appel renvoie l'erreur 4014 FUNCTION_NOT_ALLOWED (TE-23). Il faut exporter le calendrier depuis un graphique réel, puis le relire dans le testeur par un fichier (`#property tester_file`) ou une ressource compilée (`#resource ... as MqlCalendarValue[]`) (TE-24, TE-25). Les heures sont en heure serveur (TE-22). Selon le MQL5 Book, les changements d'heure passés ne sont pas répercutés sur les événements : il faut corriger soi-même d'une heure les événements du semestre opposé (TE-24). L'article 22196 affirme le contraire (TE-25). Il faut trancher par une vérification empirique.
7. **OrderSend peut renvoyer true sans que l'ordre soit exécuté.** True signifie seulement que la vérification de base de la structure a réussi. Pour TRADE_ACTION_DEAL, l'ordre est placé, pas exécuté. Il faut lire `retcode` et `retcode_external` (TE-14). En exécution « Market », le remplissage RETURN est interdit quel que soit le réglage du symbole, et FOK ou IOC dépendent du symbole (SYMBOL_FILLING_MODE). Les ordres en attente utilisent RETURN (TE-16, TE-17). Un mauvais choix renvoie 10030 « Invalid order filling type » (TE-13).
8. **ONNX fonctionne mais n'apporte aucun avantage en soi.** Seuls les tenseurs sont acceptés (ni BFLOAT16 ni STRING). L'autoconversion ne contrôle pas les dépassements. Les opérateurs suivent ONNX Runtime rel-1.14.0 (TE-28). Un classifieur scikit-learn exporté par défaut se termine par un nœud ZipMap, dont la sortie est une séquence. Cela provoque l'erreur 5802 (TE-33), et l'erreur 5804 si un buffer de sortie manque (TE-34). Les exemples officiels plafonnent à 51,34 % de directions correctes (TE-28). Le modèle de TE-34 obtient 34,7 %, soit moins que la part de la classe majoritaire (37,2 %).
9. **Les symboles personnalisés servent au stress-test et à l'import de ticks externes, avec des limites.** Leurs propriétés sont figées pendant un test, l'optimisation via MQL5 Cloud est interdite et les ordres réels sont impossibles (TE-42). CustomTicksAdd exige que le symbole soit dans le Market Watch, et CustomRatesUpdate n'accepte que des barres M1 (TE-12).
10. **L'industrialisation est possible, mais hors du conteneur.** `terminal64.exe /config:fichier.ini`, avec une section [Tester] (Model=4, ExecutionMode, ForwardMode, Report, ShutdownTerminal=1), lance un test sans interface (TE-06). `metaeditor64.exe /compile:"..." /log` compile en ligne de commande, et `/s /log` vérifie la syntaxe (TE-07). Sous Linux, MetaQuotes fournit un script d'installation via Wine (TE-08, TE-09). Des utilisateurs signalent pourtant des blocages « debugger » selon la version de Wine (TE-10), comme dans le conteneur du projet (`docs/ENVIRONNEMENT.md`). La validation finale doit donc se faire sous Windows ou sur un VPS **[jugement TE]**.
11. **Le carnet d'ordres (DOM) n'existe pas dans le testeur** (TE-38). Sur un CFD, il n'est diffusé que si le courtier l'agrège. Aucune stratégie fondée sur le DOM n'est donc testable. Par ailleurs, OnTimer est appelé dans tous les modes, ce qui alourdit les tests : un timer d'une seconde génère 14 400 appels par barre H4 (TE-11).
12. **Les métriques du rapport sont à recalculer.** Le Sharpe du testeur suppose un taux sans risque nul, et sa grille d'interprétation (« ≥ 3,0 très bon ») ne dit rien de l'annualisation ni du nombre d'essais (TE-04). Mieux vaut utiliser OnTester (critère personnalisé, OptimizationCriterion=6) et les frames pour exporter les deals, puis recalculer hors de MT5 le Sharpe, le DSR et la PBO (TE-35, TE-36, axe SV) **[jugement TE]**.

---

## 1. Testeur de stratégies

### 1.1 Modes de modélisation

Sources : TE-01, TE-02, TE-03, TE-11.

| Mode (clé `Model` du .ini, TE-06) | Ce qui est simulé | Conséquence pour un scalper |
|---|---|---|
| 0 — Every tick | Tous les ticks sont générés à partir des barres M1 : au plus 11 points de référence par barre (répartition idéale 3-5-3), puis des ticks intermédiaires en « scie » ou linéaires (TE-02). Ask = Bid + spread fixe de la barre minute (TE-02). | Le spread ne varie pas dans la minute ; la microstructure est inventée. |
| 1 — 1 minute OHLC | Seulement Open, High, Low et Close de chaque barre M1 ; OnTick est appelé 4 fois par minute (TE-02). Ordres en attente, SL et TP exécutés au prix demandé (TE-03). | Optimiste pour tout stop serré ; un faux « graal » est possible (exemple « Grr-al » cité par TE-11). |
| 2 — Open prices only | OnTick seulement à l'ouverture de la barre du TF testé ; pas d'accès aux TF inférieurs ni aux TF non multiples (TE-02). Ordres en attente, SL et TP au prix demandé (TE-03). | Inutilisable pour un scalper, sauf pour un pré-tri grossier. |
| 3 — Math calculations | Ni historique ni ticks ; seuls OnInit, OnTester et OnDeinit sont appelés (TE-01). | Sans objet. |
| 4 — Every tick based on real ticks | Ticks réels archivés par le courtier, « No simulation is performed » (TE-01) ; le spread peut varier dans la minute (TE-02). | Seul mode recevable pour la validation **[jugement TE]**. |

Points de détail utiles :

- Une barre de 1 tick ne génère qu'un tick au Close. Une barre de 2 ticks génère Open puis Close (TE-02).
- En « Every tick », si une barre M1 existe sans ticks réels, le testeur génère des ticks. Si des ticks existent sans barre M1, ils sont ignorés : « The minute data is considered more reliable » (TE-02).
- Les ticks téléchargés sont stockés par mois dans des fichiers TKC sous `\bases\[serveur]\ticks\[symbole]\` (TE-02).
- Pour les instruments hors bourse (CFD, FX), les ordres en attente et les SL/TP sont déclenchés sur Bid/Ask, puis exécutés au Bid/Ask courant au moment du déclenchement (TE-03). Les transactions se font toujours au Bid/Ask, même si le graphique est tracé sur le prix Last (TE-02).
- En « Open prices only », les périodes W1 et MN1 génèrent leurs barres une fois par jour (TE-02).

### 1.2 Ticks réels : provenance, cache et qualité

Sources : TE-02, TE-03, TE-04, TE-11.

- Les ticks réels proviennent « des bourses et des fournisseurs de liquidité » et sont accumulés par le courtier (TE-02). Le premier téléchargement peut être long (TE-01, TE-02).
- Le cache de ticks du testeur ne dépasse pas 128 000 ticks. CopyTicks peut lire au-delà, en mode ticks réels seulement, dans une base qui n'est pas corrigée par les barres minute. Ces ticks peuvent donc différer de ceux du cache (TE-11).
- Les agents reçoivent l'historique compressé depuis le terminal. Les ticks ne transitent pas sur le réseau : ils sont générés sur les agents (TE-03). Pour les TF ≤ D1, l'agent télécharge au moins un an d'historique. Si des barres manquent, la date de début du test est décalée automatiquement (TE-03, TE-11).
- Dans le rapport, la « History Quality » est le pourcentage de données M1 correctes. Une barre de volume 1 avec des OHLC différents, ou un trou d'historique, compte comme incorrect. La période est découpée en 1 à 199 intervalles ; le rouge signale une qualité inférieure à 50 % (TE-04).
- Si le spread historique est ≤ 0, le testeur utilise le dernier spread connu (TE-03).

**[jugement TE]** Vérifier systématiquement la History Quality et la date réelle de début des ticks dans le journal. Refuser toute période dont un intervalle est rouge. Comparer le spread des ticks réels de Fusion avec le spread observé en direct (journal de spread du module d'exécution).

### 1.3 Délais d'exécution

Sources : TE-01, TE-06.

- Trois modes : No delay, Random delay, Fixed delay (TE-01).
- Random delay : « a number from 0 to 9 is selected randomly - this is the number of seconds for a delay; if a selected number is equal to 9, another number from the same range is selected randomly and added to the first one ». D'où 90 % de délais entre 0 et 8 s, et 10 % entre 9 et 18 s (TE-01).
- **[calcul TE]** Espérance : 0,9 × 4 + 0,1 × (9 + 4,5) = 4,95 s ; maximum : 18 s. Pour un scalper qui vise quelques points, ce mode revient à trader avec plusieurs secondes de retard. C'est un stress test, pas une estimation centrale.
- Fixed delay : « The platform measures the ping to the trade server and allows you to set that value as a delay in the tester » (TE-01).
- Les délais ne concernent que les opérations de l'EA (placement d'ordre, modification des stops). Pour un ordre en attente, le délai s'applique au placement, pas à l'exécution, qui a lieu sur le serveur (TE-01).
- En ligne de commande, `ExecutionMode` vaut 0 (normal), −1 (délai aléatoire) ou un délai > 0 en ms, au plus 600 000 (TE-06). Attention : l'exemple officiel de la même page écrit `ExecutionMode=1` avec le commentaire « random delay », ce qui contredit la définition (1 = 1 ms) (TE-06 ; voir section 9).

**[jugement TE]** Batterie minimale : (a) délai fixe égal au ping médian mesuré depuis le VPS ; (b) délai fixe égal à 5 fois ce ping ; (c) Random delay comme stress extrême. Une stratégie dont l'espérance disparaît entre (a) et (b) dépend trop de la vitesse pour un particulier.

### 1.4 Spread, commissions, swaps, marge

Sources : TE-01, TE-03, TE-11, TE-17, TE-40.

- Spread : « During testing, the spread is not modeled but is taken from historical data », et « In the Strategy Tester, the spread is always considered floating » (TE-03). SymbolInfoInteger(symbol, SYMBOL_SPREAD_FLOAT) renvoie toujours true dans le testeur (TE-11).
- Commissions (Advanced testing settings, TE-01) :
  - un seul niveau, ou plusieurs niveaux selon le volume ou le chiffre d'affaires ;
  - prélèvement instantané, journalier ou mensuel ; en journalier et en mensuel, le montant s'accumule dans le champ « Blocked », puis il est débité par une opération de solde séparée ;
  - par lot ou par deal ; en devise du dépôt, devise de base, devise de profit, devise de marge, en points ou en pourcentage ;
  - à l'entrée, à la sortie ou les deux ; en mode instantané, seule la commission « en volume » est possible ;
  - Close By : avec « All » ou « In », aucune commission sur le Close By ; avec « Out », la commission des deux deals est portée sur le premier deal « out by » ;
  - l'option « Use predefined commissions » reprend les réglages du compte courant.
- Paramètres du compte (TE-01) : nombre maximal d'ordres et de positions, sessions interdites, modèle de risque (OTC ou Exchange, netting ou hedging), niveaux de margin call et de stop out (en argent ou en %), prise en compte des P&L latents et réalisés dans la marge libre.
- « Custom symbol settings for testing » : presque tous les paramètres de la spécification (volumes, modes de trading, marges, mode d'exécution) peuvent être surchargés sans créer de symbole personnalisé (TE-01).
- Profit en pips : « Swap and commission calculations are eliminated in this mode », et « margin control is not performed » (TE-01).
- Devise du dépôt : les taux croisés de conversion doivent exister sur le compte, et seuls les symboles de type « Forex » ou « Forex No Leverage » servent de taux croisés (TE-01). Pour un test sur EURCHF avec un dépôt en USD, l'agent télécharge EURUSD et USDCHF (TE-03).
- Swaps : les pages lues ne décrivent pas l'algorithme de swap du testeur. Elles mentionnent seulement sa suppression en mode pips (TE-01) et la propriété SYMBOL_SWAP_ROLLOVER3DAYS (TE-17). Pour un EA intrajournalier qui ferme avant le rollover, l'enjeu est faible **[jugement TE]**.
- SymbolInfoCommissions renvoie les règles de commission d'un symbole, sous forme de structures MqlCommission et MqlCommissionTier (modes, niveaux, sens, période). Elle renvoie 0 si aucune règle n'existe et −1 si le symbole n'existe pas (TE-40). La page ne dit pas si la fonction est alimentée dans le testeur (question ouverte).

**[jugement TE]** Pour le compte Fusion Zero (`docs/ENVIRONNEMENT.md` : 4,50 USD aller-retour par lot sur FX et métaux, pas de commission sur indices, pétrole et crypto), saisir explicitement : mode instantané, par volume, en devise du dépôt, 2,25 USD à l'entrée et 2,25 USD à la sortie. Vérifier ensuite dans l'onglet des deals que la colonne Commission n'est pas nulle. Ne pas se fier à « Use predefined commissions » sans cette vérification.

### 1.5 Temps simulé, Sleep, timer

Sources : TE-01, TE-03, TE-11, TE-26.

- « During testing, the local time is always equal to the server time. The server time always corresponds to the GMT time. » C'est voulu, pour que les résultats ne dépendent pas de la connexion au serveur (TE-03).
- En test, TimeGMT() « is always equal to TimeTradeServer() simulated server time » (TE-26). En réel, TimeGMT() est calculé à partir de l'heure locale du PC, en tenant compte de son changement d'heure (TE-26).
- Sleep() ne ralentit pas le test : le temps simulé avance de la durée demandée et les ticks de l'intervalle sont joués, si bien que des ordres et des stops peuvent se déclencher. Si l'on dépasse la fin de période, le testeur affiche « Infinite Sleep loop detected while testing ». Sleep ne fonctionne pas dans OnDeinit (TE-11).
- OnTimer est appelé quel que soit le mode. En « Open prices only » sur H4, un timer d'une seconde donne 1 appel d'OnTick et 14 400 appels d'OnTimer par barre (TE-11).
- **[calcul TE]** Un timer d'une seconde actif 24 h sur 24 pendant 260 jours représente environ 22,5 millions d'appels d'OnTimer par année de test (86 400 × 260 = 22 464 000).
- Le test commence à 00:00 de la date de début et s'arrête au dernier tick de la veille de la date de fin : la date de fin est exclue (TE-01).

### 1.6 Ce qui ne fonctionne pas, ou autrement, dans le testeur

Sources : TE-03, TE-11, TE-23, TE-38.

- Comment(), Print() et PrintFormat() ne sont pas exécutés pendant l'optimisation, sauf dans OnInit (TE-11).
- Alert(), MessageBox(), PlaySound(), SendFTP(), SendMail(), SendNotification() et WebRequest() ne sont pas exécutés dans le testeur (TE-11).
- Hors mode visuel, les objets graphiques ne sont pas tracés et leurs propriétés renvoient zéro (TE-03).
- Les variables globales du terminal sont émulées sur l'agent, sans lien avec les vraies (TE-03).
- Les fonctions du calendrier renvoient l'erreur 4014 (TE-23).
- Le DOM n'est pas disponible dans le testeur (TE-38).
- Les DLL sont interdites sur les agents distants. Sur un agent local, elles ne sont permises qu'avec l'option « Allow import DLL » (TE-03, TE-11). Les agents distants n'écrivent pas les Print dans leurs journaux (TE-03).
- MQL5 Cloud : au plus 4 Go écrits sur disque et 4 Go de RAM. Au-delà, le calcul échoue mais reste facturé (TE-11).
- Les agents sont isolés : chacun écrit dans `agent_name/MQL5/Files`. Le dossier commun (FILE_COMMON) permet d'échanger avec le terminal (TE-03, TE-11). Les fichiers nécessaires au test se déclarent avec `#property tester_file`, `tester_indicator` et `tester_library` (TE-11).
- Après un test, un agent local reste en attente pendant 5 minutes (TE-03, TE-11).

### 1.7 Preuve officielle de l'écart entre modes

Source : TE-41 (MetaQuotes, 04/08/2016).

L'EA « SimpleBreakOut » trade la cassure du range des RangeLength = 20 dernières barres et entre après TicksForEnter = 30 ticks. Test sur EURUSD H1, du 01.01.2016 au 30.06.2016, avec les paramètres par défaut :

| Paramètre | 1 minute OHLC | Every tick | Every tick based on real ticks |
|---|---|---|---|
| Ticks | 731 466 | 18 983 485 | 34 099 141 |
| Bénéfice net | 169,46 | −466,81 | −97,24 |
| Trades | 96 | 158 | 156 |
| Drawdown de l'equity | 311,35 (3,38 %) | 940,18 (9,29 %) | 625,79 (6,07 %) |
| Trades gagnants | 50 (52,08 %) | 82 (51,90 %) | 73 (46,79 %) |
| Durée du test | 1,6 s | 36,7 s | 74 s |

- Conclusion de l'article : « The strategy is certainly not suitable for real trading since results are similar to a coin toss » (TE-41).
- **[calcul TE]** Les ticks réels sont 1,8 fois plus nombreux que les ticks générés (34 099 141 / 18 983 485 ≈ 1,80), et le test dure 2,0 fois plus longtemps. Entre le mode OHLC et les ticks réels, le bénéfice net varie de 266,70 sur 6 mois, avec changement de signe.
- Un commentaire de lecteur (2021) affirme que les 4 prix du mode OHLC sont joués à des instants fixes de la minute (0, 20, 40 et 59 s). C'est un commentaire, pas de la documentation (niveau C pour ce point).

### 1.8 Rapport et métriques

Sources : TE-04, TE-06, TE-35.

- Sharpe = (rendement − taux sans risque) / écart-type, avec un taux sans risque supposé nul. Grille officielle : < 0 mauvais ; entre 0 et 1 « indéfini » ; ≥ 1 « bon » ; ≥ 3 « très bon » (TE-04). La page lue ne précise ni la période de calcul ni l'annualisation (question ouverte).
- Le rapport donne aussi le Z-score (test des séries), l'AHPR, le GHPR et la corrélation LR (TE-04).
- TesterStatistics() n'est valable que dans OnTester() ou OnDeinit() pendant un test ; ailleurs, le résultat est indéfini (TE-35). ENUM_STATISTICS fournit notamment STAT_PROFIT, STAT_PROFIT_FACTOR, STAT_RECOVERY_FACTOR, STAT_SHARPE_RATIO, STAT_EQUITY_DDREL_PERCENT, STAT_TRADES et STAT_COMPLEX_CRITERION (TE-35).
- OnTester() sert surtout à calculer le critère « Custom max » de l'optimisation (TE-35). Dans le .ini, il correspond à OptimizationCriterion=6 (TE-06).
- L'exemple de la page TesterStatistics affiche « Profit = 209.84, trades total: 13 ... profit factor: 3.02 ». C'est un exemple pédagogique sur 13 trades, sans valeur statistique (TE-35).

### 1.9 Optimisation

Sources : TE-05, TE-36, TE-43.

- Algorithme génétique : population de 64 à 256 individus. Les 15 premières générations sont toujours calculées, et la recherche peut aller jusqu'à 31 selon l'amélioration du critère. Le testeur bascule automatiquement en mode génétique au-delà de 100 000 000 combinaisons en 64 bits (1 000 000 en 32 bits). Les résultats intermédiaires sont mis en cache dans `tester/cache/*.gen` (TE-05).
- « Complex Criterion max » agrège le nombre de deals, le drawdown, le recovery factor, l'espérance et le Sharpe (TE-05).
- L'optimisation « All symbols selected in Market Watch » n'est pas supportée par MQL5 Cloud (TE-05).
- Frames : FrameAdd() s'appelle dans les agents et le terminal reçoit les frames (événement TesterPass) dans un fichier `*.MQD` sous `MQL5\Files\Tester`. Lecture avec FrameFirst, FrameFilter, FrameNext et FrameInputs ; ParameterGetRange et ParameterSetRange gèrent les plages (TE-36).
- TE-43 (MetaQuotes, 22/05/2026) exporte des métriques par passe via les frames, puis les traite en Python : lissage gaussien de la surface, stabilité locale égale au rapport moyenne du voisinage / écart-type, carte de gradient. Données : EURUSD H1 du 01.01.2020 au 01.01.2026, croisement de moyennes mobiles filtré par le RSI. Après lissage, deux crêtes subsistent autour de SlowEMA 120–150 et 220–240, selon l'article. L'auteur prévient qu'une zone lisse peut être une zone de profit quasi nul : « The smoothness of the surface does not make the strategy valuable » (TE-43).

**[jugement TE]** En cohérence avec l'axe SV (DSR, PBO, nombre d'essais déclaré), n'utiliser l'optimisation de MT5 que pour cartographier la surface via les frames, jamais pour sélectionner le meilleur passage.

---

## 2. Industrialisation : ligne de commande, compilation, Linux

### 2.1 Lancer un test sans interface : terminal64.exe /config

Source : TE-06 (complété par TE-01).

- Clés de démarrage : `/login:numéro`, `/config:chemin.ini` (fichier par défaut : common.ini), `/profile:nom` et `/portable` (données dans le dossier d'installation ; droits adéquats requis).
- Section [Tester] (définitions officielles) :
  - `Expert` (sans cette clé, aucun test ne démarre) ; `ExpertParameters` (fichier .set placé dans `MQL5\Profiles\Tester` ; pour [StartUp], le dossier est `MQL5\presets`) ; `Symbol` ; `Period` (H1 par défaut) ; `Login` (compte simulé) ;
  - `Model` : 0 Every tick, 1 1-minute OHLC, 2 Open price, 3 Math, 4 Every tick based on real ticks (0 par défaut) ;
  - `ExecutionMode` : 0, −1, ou un délai en ms ≤ 600 000 ;
  - `Optimization` : 0 désactivée, 1 complète, 2 génétique, 3 tous les symboles du Market Watch ;
  - `OptimizationCriterion` : 0 balance maximale, 1 balance × rentabilité, 2 balance × espérance, 3 (100 % − drawdown) × balance, 4 balance × recovery factor, 5 balance × Sharpe, 6 critère OnTester, 7 critère complexe ;
  - `FromDate` et `ToDate` (AAAA.MM.JJ) ; `ForwardMode` de 0 à 4, et `ForwardDate` si ForwardMode=4 ;
  - `Report` (.htm pour un test, .xml pour une optimisation, suffixe .forward pour le forward), `ReplaceReport`, `ShutdownTerminal` (remis à 0 si l'utilisateur arrête le test), `Deposit`, `Currency`, `Leverage`, `UseLocal`, `UseRemote`, `UseCloud`, `Visual`, et `Port` (pour lancer des tests en parallèle sur des agents différents).
- Si `ExpertParameters` est absent, le testeur prend `Expert_name.set` dans `MQL5\Profiles\Tester`, sinon les valeurs par défaut du code. Dans ce dernier cas, l'optimisation est impossible (TE-06).
- **Cette liste ne contient aucune clé documentée pour les commissions ni pour les réglages avancés** (TE-06). La page « Strategy Testing » indique que les réglages du testeur peuvent être sauvegardés dans des fichiers ini depuis son menu, ou copiés par Ctrl+C (TE-01). Il faut vérifier sur une installation réelle si les réglages avancés passent dans le .ini (question ouverte).

Exemple de bloc proposé pour le projet **[jugement TE]** (valeurs à adapter ; levier indices 1:20 d'après `docs/ENVIRONNEMENT.md`) :

```
[Tester]
Expert=IABot_Scalper
ExpertParameters=IABot_Scalper_baseline.set
Symbol=US500
Period=M1
Model=4
ExecutionMode=<ping médian mesuré, en ms>
Optimization=0
FromDate=2024.01.01
ToDate=2026.01.01
ForwardMode=0
Deposit=5000
Currency=USD
Leverage=1:20
Report=reports\baseline_US500
ReplaceReport=1
ShutdownTerminal=1
UseCloud=0
```

### 2.2 Compiler en ligne de commande : metaeditor64.exe

Source : TE-07.

- Syntaxe : `metaeditor64.exe /compile:"<chemin complet du fichier>"`.
- Si le chemin désigne un dossier, MetaEditor compile en masse tous les sources du dossier, sans les sous-dossiers. Il ne recompile pas un source qui a déjà une version compilée (TE-07).
- `/include:"<dossier MQL5>"` : les fichiers d'inclusion sont cherchés dans `[dossier]\include\...` et les ressources dans `[dossier]\...` (TE-07). Des messages de forum et de StackOverflow, vus seulement dans des résultats de recherche, mentionnent une clé `/inc` ; ils n'ont pas été lus et ne sont pas retenus.
- `/log` crée `<nom du source>.log` à côté du source ; `/s /log` vérifie la syntaxe sans compiler (TE-07).

**[jugement TE]** Pour le projet (un seul .mq5, aucun #include) : `/compile` sur le fichier explicite, plus `/log`, puis analyse du .log. Compiler le fichier plutôt que le dossier évite la règle « pas de recompilation si à jour » décrite pour le mode dossier. L'encodage du .log du compilateur reste à vérifier avant toute analyse automatique.

### 2.3 Linux et Wine

Sources : TE-08, TE-09, TE-10 ; contexte projet `docs/ENVIRONNEMENT.md`.

- MetaQuotes fournit le script `mt5linux.sh` (Ubuntu, Debian, Linux Mint, Fedora), à lancer sans sudo. Il installe Wine, puis Mono et Gecko si on accepte, et lance l'installeur. Les données vont dans `Home directory\.mt5\drive_c\Program Files\MetaTrader 5`. MetaQuotes recommande de toujours utiliser les dernières versions du système et de Wine (TE-08). L'article TE-09 (publié le 18/01/2013, mis à jour depuis) reprend le même contenu.
- Forum (TE-10, niveau C) : le 26/03/2025, un utilisateur rapporte qu'après le passage de Wine 10.3 à 10.4, le terminal et l'installeur « think a debugger is running on the system ». Le 06/04/2025, un autre utilisateur indique que MT5 fonctionne avec les binaires officiels WineHQ (versions testées : 10, 10.1, 10.2, 10.3, 10.4, 10.5), mais pas avec des paquets recompilés avec d'autres options. Les deux messages se contredisent sur la version 10.4.
- Projet : Wine 9.0 plante (« free(): invalid pointer »), et l'installeur sous WineHQ 11.0 affiche « A debugger has been found running in your system ». Le projet a décidé de ne pas contourner cette protection (`docs/ENVIRONNEMENT.md`).

**[jugement TE]** Aucun backtest MT5 n'est donc possible dans le conteneur. La chaîne de validation doit (1) compiler et tester l'émulateur C++ du projet dans le conteneur, puis (2) exécuter la compilation, les tests et les optimisations réelles sur un poste Windows ou un VPS Windows de l'utilisateur, avec les fichiers .ini ci-dessus et des rapports versionnés.

---

## 3. Symboles personnalisés

Sources : TE-12, TE-30, TE-42.

- CustomSymbolCreate(nom, chemin, symbole_origine) : le nom ne doit pas dépasser 31 caractères (sinon erreur 5302), et le chemin 127 caractères en comptant `Custom\`. Si le symbole existe déjà, l'erreur est 5300 ou 5304. Si le symbole d'origine n'existe pas, le symbole est créé vide et l'erreur 4301 est levée (TE-12). Le tableau des erreurs précise, pour 5301, les caractères autorisés : lettres latines, « . », « _ », « & », « # » (TE-30).
- CustomRatesUpdate : barres MqlRates « for M1 ». La fonction ajoute les barres manquantes et remplace les barres existantes ; les heures d'ouverture doivent correspondre au TF M1 (TE-12).
- CustomTicksAdd :
  - le symbole doit être sélectionné dans le Market Watch ; sinon, utiliser CustomTicksReplace ;
  - les ticks passent par le Market Watch « as if they are delivered from the broker's server » ;
  - au-delà de 256 ticks par appel, la plus grande partie est écrite directement dans la base, et les 128 derniers passent par le Market Watch ;
  - les ticks doivent être triés par time_msc croissant, et des règles précises relient les champs time et time_msc (TE-12) ;
  - exemple de la documentation : 351 183 943 ticks EURUSD reçus en 56 454 ms, du 2011.12.19 au 2024.06.20 (serveur de démonstration MetaQuotes).
- CustomTicksReplace remplace l'historique jour par jour. Au premier tick mal ordonné, le jour courant et les suivants restent inchangés. Une journée absente du tableau crée un « trou », comme un appel à CustomTicksDelete (TE-12).
- Limites relevées par TE-42 (MetaQuotes, 21/05/2026) :
  - l'optimisation sur symboles personnalisés via MQL5 Cloud est interdite, car des machines différentes peuvent porter le même nom de symbole avec des historiques différents ;
  - les propriétés (par exemple SYMBOL_TRADE_STOPS_LEVEL) sont fixées avant le test et ne peuvent pas changer pendant ;
  - un ordre envoyé directement sur un symbole personnalisé échoue (erreur 4756) : il faut le router vers le vrai symbole ;
  - stress-tests proposés : spread fixe (exemple StressSpreadPoints = 50), SYMBOL_TRADE_STOPS_LEVEL multiplié par 5 à 10, marges modifiées. Une dégradation progressive est bon signe ; une rupture brutale entre deux valeurs voisines signale un sur-ajustement ;
  - en Renko, le testeur reconstruit les ticks à partir des OHLC, ce qui biaise les entrées.

**[jugement TE]** Pour le projet : (1) préférer la surcharge de spécification du testeur (TE-01) pour les stress simples (stops level, volumes, marge) ; (2) réserver les symboles personnalisés à l'import de ticks externes, si l'historique Fusion est trop court, et aux tests de spread élargi. Le spread des ticks importés reste celui de la source, pas celui de Fusion.

---

## 4. Exécution des ordres avec l'API brute

### 4.1 OrderSend et OrderCheck

Sources : TE-14, TE-15.

- OrderSend renvoie true « In case of a successful basic check of structures (index checking) », ce qui « is not a sign of successful execution of a trade operation » (TE-14).
- Pour TRADE_ACTION_DEAL, true signifie seulement que l'ordre est placé dans le système de trading ; les deals peuvent arriver après la réponse. Il faut contrôler `retcode` et, si nécessaire, `retcode_external` (TE-14).
- OnTradeTransaction est appelé plusieurs fois pour une seule requête (TE-14).
- OrderCheck vérifie les fonds et les paramètres, et remplit MqlTradeCheckResult (balance, equity, profit, margin, margin_free, margin_level, comment). Un succès ne garantit pas l'exécution (TE-15).

### 4.2 MqlTradeRequest et politique de remplissage

Sources : TE-16, TE-17, TE-18.

- En exécution « Market », un ordre au marché exige 5 champs : action, symbol, volume, type et type_filling. Le prix n'est pas requis (TE-18).
- Politiques de remplissage (TE-16) :
  - FOK : tout le volume, ou rien ;
  - IOC : le volume disponible est exécuté, le reste annulé ;
  - BOC (passif) : réservé aux ordres limit et stop-limit, annulé s'il pouvait être exécuté immédiatement ;
  - RETURN : le reste d'un remplissage partiel continue d'être traité.
- Tableau exécution × remplissage (TE-16) :

| Mode d'exécution du symbole | FOK | IOC | RETURN |
|---|---|---|---|
| Instant | oui, quel que soit le réglage du symbole | oui, quel que soit le réglage du symbole | oui (toujours) |
| Request | oui, quel que soit le réglage du symbole | oui, quel que soit le réglage du symbole | oui (toujours) |
| Market | selon le réglage du symbole | selon le réglage du symbole | **non, quel que soit le réglage** |
| Exchange | selon le réglage du symbole | selon le réglage du symbole | oui (toujours) |

- Pour les ordres en attente, utiliser ORDER_FILLING_RETURN quel que soit le mode d'exécution (TE-16).
- SYMBOL_FILLING_MODE est une combinaison de drapeaux : SYMBOL_FILLING_FOK = 1, SYMBOL_FILLING_IOC = 2, SYMBOL_FILLING_BOC = 4. On teste un mode par un ET logique (TE-17). Ces drapeaux ne sont pas les valeurs de l'énumération ENUM_ORDER_TYPE_FILLING à placer dans `type_filling` : il faut traduire le drapeau en constante ORDER_FILLING_*. Les pages lues ne donnent pas les valeurs numériques de cette énumération.
- Validité des ordres : ORDER_TIME_GTC, DAY, SPECIFIED et SPECIFIED_DAY. Côté symbole : SYMBOL_ORDERS_GTC ; SYMBOL_ORDERS_DAILY (SL/TP et ordres en attente supprimés en fin de journée) ; SYMBOL_ORDERS_DAILY_EXCLUDING_STOPS (seuls les ordres en attente sont supprimés) (TE-16, TE-17).

**[jugement TE]** Règle de choix pour un ordre au marché : lire SYMBOL_TRADE_EXEMODE. En Market ou en Exchange, prendre FOK si le drapeau 1 est présent, sinon IOC si le drapeau 2 est présent. N'utiliser RETURN qu'en Instant, Request ou Exchange. Pour un ordre en attente, prendre RETURN. Journaliser le mode retenu au démarrage.

### 4.3 Codes retour du serveur et conduite à tenir

Source : TE-13 pour les libellés officiels. La colonne « conduite » relève du **[jugement TE]**.

| Code | Constante | Libellé officiel (TE-13) | Conduite proposée |
|---|---|---|---|
| 10004 | TRADE_RETCODE_REQUOTE | Requote | Relire le prix ; 1 à 2 nouvelles tentatives au plus, puis abandonner le signal |
| 10006 | TRADE_RETCODE_REJECT | Request rejected | Pas de nouvelle tentative immédiate ; journaliser |
| 10008 | TRADE_RETCODE_PLACED | Order placed | Succès pour un ordre en attente |
| 10009 | TRADE_RETCODE_DONE | Request completed | Succès |
| 10010 | TRADE_RETCODE_DONE_PARTIAL | Only part of the request was completed | Recalculer le risque sur le volume réellement exécuté |
| 10012 | TRADE_RETCODE_TIMEOUT | Request canceled by timeout | Vérifier positions et ordres avant tout renvoi (risque de doublon) |
| 10014 | TRADE_RETCODE_INVALID_VOLUME | Invalid volume in the request | Bug : normaliser le volume (min, max, pas) |
| 10015 | TRADE_RETCODE_INVALID_PRICE | Invalid price in the request | Bug ou prix périmé : normaliser au tick size |
| 10016 | TRADE_RETCODE_INVALID_STOPS | Invalid stops in the request | Bug : contrôler STOPS_LEVEL avant l'envoi |
| 10017 | TRADE_RETCODE_TRADE_DISABLED | Trade is disabled | Arrêt pour ce symbole |
| 10018 | TRADE_RETCODE_MARKET_CLOSED | Market is closed | Contrôler les sessions avant l'envoi |
| 10019 | TRADE_RETCODE_NO_MONEY | There is not enough money to complete the request | Arrêt ; contrôler la marge (OrderCalcMargin, OrderCheck) avant l'envoi |
| 10020 | TRADE_RETCODE_PRICE_CHANGED | Prices changed | Comme 10004 |
| 10021 | TRADE_RETCODE_PRICE_OFF | There are no quotes to process the request | Attendre un nouveau tick, sans boucle |
| 10024 | TRADE_RETCODE_TOO_MANY_REQUESTS | Too frequent requests | Temporiser ; limiter la fréquence d'envoi |
| 10025 | TRADE_RETCODE_NO_CHANGES | No changes in request | Bug : ne pas envoyer une modification identique |
| 10026 / 10027 | TRADE_RETCODE_SERVER_DISABLES_AT / CLIENT_DISABLES_AT | Autotrading disabled by server / by client terminal | Arrêt et alerte |
| 10029 | TRADE_RETCODE_FROZEN | Order or position frozen | Contrôler FREEZE_LEVEL avant toute modification |
| 10030 | TRADE_RETCODE_INVALID_FILL | Invalid order filling type | Bug : voir 4.2 |
| 10031 | TRADE_RETCODE_CONNECTION | No connection with the trade server | Pause, puis reprise prudente |
| 10033 / 10034 | TRADE_RETCODE_LIMIT_ORDERS / LIMIT_VOLUME | Nombre d'ordres en attente / volume du symbole à la limite | Contrôler ACCOUNT_LIMIT_ORDERS et SYMBOL_VOLUME_LIMIT |
| 10040 | TRADE_RETCODE_LIMIT_POSITIONS | Nombre de positions à la limite ; en hedging, les ordres en attente comptent avec les positions | Compter avant l'envoi |
| 10044 | TRADE_RETCODE_CLOSE_ONLY | Only position closing is allowed | Arrêter les entrées |
| 10045 | TRADE_RETCODE_FIFO_CLOSE | Position closing is allowed only by FIFO rule | Fermer dans l'ordre FIFO |
| 10046 | TRADE_RETCODE_HEDGE_PROHIBITED | Opposite positions on a single symbol are disabled (comptes hedging) | Ne pas ouvrir de position opposée |

Autres codes (TE-13) : 10007 annulé par le trader ; 10011 erreur de traitement ; 10013 requête invalide ; 10022 date d'expiration invalide ; 10023 état de l'ordre modifié ; 10028 requête verrouillée ; 10032 opération réservée aux comptes réels ; 10035 type d'ordre incorrect ou interdit ; 10036 position déjà fermée ; 10038 volume de clôture supérieur à la position ; 10039 ordre de clôture déjà existant ; 10041 activation d'ordre en attente rejetée ; 10042 et 10043 achats seuls ou ventes seules autorisés.

### 4.4 Stops level, freeze level, volumes et limites

Sources : TE-17, TE-20.

- Définitions (TE-17) : SYMBOL_TRADE_STOPS_LEVEL = « Minimal indention in points from the current close price to place Stop orders » ; SYMBOL_TRADE_FREEZE_LEVEL = « Distance to freeze trade operations in points ».
- Contrôle des stops (TE-20) :
  - achat (fermeture au Bid) : TP − Bid ≥ STOPS_LEVEL et Bid − SL ≥ STOPS_LEVEL ;
  - vente (fermeture à l'Ask) : Ask − TP ≥ STOPS_LEVEL et SL − Ask ≥ STOPS_LEVEL ;
  - exemple : avec un niveau de 30 points sur EURUSD et un Bid de 1,11423, un SL d'achat à 1,11425 est refusé ; il doit être inférieur à 1,11393.
- Contrôle du freeze level avant toute modification (TE-20) :
  - Buy Limit : Ask − OpenPrice ≥ FL ; Buy Stop : OpenPrice − Ask ≥ FL ;
  - Sell Limit : OpenPrice − Bid ≥ FL ; Sell Stop : Bid − OpenPrice ≥ FL ;
  - position acheteuse : TP − Bid ≥ FL et Bid − SL ≥ FL ;
  - position vendeuse : Ask − TP ≥ FL et SL − Ask ≥ FL ;
  - le tableau de l'article écrit « ≥ », mais son code d'exemple teste une inégalité stricte : prendre la version stricte par prudence **[jugement TE]**.
- SYMBOL_VOLUME_LIMIT : volume agrégé maximal (position ouverte + ordres en attente) dans une même direction. Avec une limite de 5 lots, on peut avoir une position acheteuse de 5 lots et un Sell Limit de 5 lots, mais pas un Buy Limit supplémentaire (TE-17).
- Vérifications exigées pour le Market (TE-20) :
  - fonds suffisants (OrderCalcMargin comparé à ACCOUNT_MARGIN_FREE), à tester avec un dépôt volontairement faible, par exemple 1 USD ;
  - volumes (min, max, pas), nombre d'ordres en attente (ACCOUNT_LIMIT_ORDERS) et volume par symbole ;
  - stops level et freeze level ;
  - historique insuffisant, dépassement de tableau (CopyTicks et assimilés peuvent renvoyer moins que demandé), division par zéro ;
  - modification sans changement (10025) ;
  - aucun import de DLL ni d'EX5 externe : utiliser des ressources, y compris pour iCustom ;
  - « 99% of the errors can be identified » en testant plusieurs instruments, TF, paramètres et dépôts.
- Performance (TE-20) : tous les graphiques et indicateurs d'un même symbole partagent un seul thread. Mesurer avec GetMicrosecondCount(). Si le premier calcul sur un long historique M1 dépasse environ 100 ms, optimiser. Mesurer la mémoire avec MQLInfoInteger(MQL_MEMORY_USED).
- Commentaires de l'article (2025-2026, niveau C) : selon plusieurs vendeurs, la validation automatique du Market démarre à 0,2 lot sur EURUSD et XAUUSD (TE-20).

### 4.5 Hedging et netting

Source : TE-21.

- En netting, une seule position par symbole. En hedging, plusieurs positions par symbole, y compris opposées (TE-21).
- En hedging, pour fermer ou modifier une position précise, il faut renseigner `MqlTradeRequest.position` (son ticket). Fonctions utiles : PositionGetTicket et PositionSelectByTicket. PositionSelect(symbole) sélectionne la position de plus petit ticket (TE-21).
- Close By (TRADE_ACTION_CLOSE_BY, DEAL_ENTRY_OUT_BY) : fermer deux positions opposées l'une par l'autre économise un spread (TE-21).
- ACCOUNT_MARGIN_MODE indique le mode du compte : RETAIL_NETTING, EXCHANGE ou RETAIL_HEDGING (TE-21).

**[jugement TE]** Le compte Fusion est en hedging : identifier les positions de l'EA par numéro magique et par ticket, jamais par PositionSelect(symbole). Interdire l'ouverture d'une position opposée : l'exposition nette serait nulle, mais l'EA paierait deux spreads et deux commissions.

### 4.6 CTrade (référence, non utilisée par le projet)

Source : TE-19.

CTrade encapsule SetTypeFilling, SetTypeFillingBySymbol, SetDeviationInPoints, SetAsyncMode, SetMarginMode, PositionOpen / Modify / Close / ClosePartial / CloseBy, Buy / Sell / BuyLimit, etc., ainsi que les familles CheckResult* et Result* (ResultRetcode...). Le projet interdit CTrade (`docs/ENVIRONNEMENT.md`). L'existence de SetTypeFillingBySymbol rappelle qu'il faut réimplémenter soi-même le choix automatique du remplissage (section 4.2).

---

## 5. Temps, sessions et calendrier économique

### 5.1 Heure serveur, GMT et changement d'heure

Sources : TE-03, TE-11, TE-26.

- En test : TimeLocal() = TimeTradeServer() = TimeGMT() (TE-11). TimeTradeServer() y est simulé d'après l'historique et vaut toujours TimeCurrent() (TE-26).
- En réel : TimeGMT() dépend de l'horloge locale du PC et de son changement d'heure (TE-26). TimeTradeServer() est lui aussi calculé dans le terminal et « depends on the time settings on your computer », contrairement à TimeCurrent(), qui renvoie l'heure du dernier tick reçu du serveur (TE-26).
- Pour le projet, l'heure serveur est UTC+2 en hiver et UTC+3 en été (`docs/ENVIRONNEMENT.md`).

**[jugement TE]** Écrire une seule fonction de conversion « heure serveur → heure de New York, de Londres et de Francfort », fondée sur une table des dates de changement d'heure (US et UE), et l'utiliser à l'identique en test et en réel. Prendre comme horloge de référence TimeCurrent() (heure du dernier tick, fournie par le serveur), et non TimeTradeServer() ni TimeGMT(), qui dépendent du PC en réel. En réel, comparer à chaque démarrage le décalage TimeCurrent() − TimeGMT() à la table, quand les ticks sont frais. Limite : TimeCurrent() n'avance pas sans nouveau tick (il ne change pas non plus après Sleep(), TE-11) ; dans OnTimer ou par marché calme, contrôler l'âge du dernier tick avant de s'y fier. Refuser de trader si l'écart dépasse quelques minutes : cela signale une horloge de VPS déréglée ou une règle du courtier différente.

### 5.2 Sessions de trading

Source : TE-27.

- SymbolInfoSessionTrade(symbole, jour, index, from, to) : from et to sont exprimés en secondes depuis 00:00 (la date est ignorée), et l'index de session commence à 0. Exemple de la page : GBPUSD 00:15–23:55 (TE-27).
- Les sessions renvoyées sont celles que déclare le courtier, en heure serveur **[jugement TE]**. Elles ne disent rien des périodes de liquidité réelle (ouverture cash, fin de séance). Chez Fusion, les pauses quotidiennes en heure serveur sont listées dans `research/notes/fusion_markets.md`.

### 5.3 Calendrier économique

Sources : TE-22, TE-23, TE-24, TE-25, TE-30.

- Toutes les fonctions du calendrier utilisent l'heure du serveur de trading (TimeTradeServer) (TE-22).
- Les valeurs sont des entiers à diviser par 1 000 000 ; un champ absent vaut LONG_MIN (−9223372036854775808) (TE-22).
- CalendarValueHistory(valeurs, date_début, date_fin = 0, ...) : avec date_fin = 0, la fonction renvoie toutes les valeurs depuis date_début, y compris les événements futurs. Erreurs possibles : 4001, 4004, 5401 (délai dépassé) et 5400 (tableau trop petit) (TE-22).
- « Calendar functions cannot be used in the tester: when trying to call any of them, we get the FUNCTION_NOT_ALLOWED (4014) error. » Il faut donc enregistrer le calendrier en ligne, puis le relire dans le testeur (TE-23).
- Cache fichier (TE-24) : environ deux dizaines de Mo jusqu'à mi-2022 (historique depuis 2007, événements planifiés jusqu'en 2024). Le cache correspond à un instant X : avant X, les valeurs réelles sont renseignées ; après X, elles ne le sont pas. Il faut éviter de lire une valeur avant l'heure de publication de l'événement.
- Changement d'heure : « past clock changes ... are displayed only in quotes, but not in calendar events ». Une archive n'a des heures exactes que pour les événements du même régime d'heure qu'au moment de l'enregistrement. Pour le semestre opposé, il faut corriger soi-même d'une heure (TE-24).
- TE-25 (MetaQuotes, 08/05/2026) :
  - dans le testeur, CalendarValueHistory renvoie une erreur et un tableau vide. Solution proposée : exporter en binaire, puis `#resource "\\Files\\USD_calendar_test_res.bin" as MqlCalendarValue USD_res_calendar_data[]` (chemin relatif à MQL5/Files, préfixe \\Files\\ obligatoire) ;
  - journal de l'article : USD, toutes périodes, 53 346 valeurs dont 9 009 retenues (1 153 152 octets) ; EUR, 45 139 → 1 102 (141 056 octets) ; JPY, 18 907 → 937 (119 936 octets) ; filtre NFP seul : 473 événements ; exemple de test : 455 événements USD et 60 EUR, chargés depuis la ressource en environ 10 ms ;
  - « The economic calendar publishes 60-90 events daily ». Fenêtre usuelle : de 15 à 30 minutes avant la publication pour fermer les positions, et 60 minutes après pour analyser. En direct, mise à jour par CalendarValueLast avec change_id, toutes les 5 à 10 minutes au plus ;
  - l'article affirme que le calendrier s'ajuste automatiquement si le courtier change d'heure, ce qui contredit TE-24. Il donne aussi des codes d'erreur du calendrier (5200 à 5204) différents de ceux de la référence officielle (5400 à 5402, TE-30) (voir section 9).
- **[calcul TE]** 1 153 152 / 9 009 = 128 octets par MqlCalendarValue (même rapport pour 58 240 / 455). 10 000 événements tiennent donc dans environ 1,3 Mo de ressource.

**[jugement TE]** Contrainte « un seul .mq5 » : plutôt que de dépendre d'un fichier .bin au moment de la compilation, générer à partir de l'export un tableau littéral (heure serveur, devise, importance) inclus dans le .mq5. Appliquer la correction d'heure et noter en commentaire la date d'export X. En réel, le même filtre lit le calendrier en direct. Vérifier sur quelques NFP passés, en été et en hiver, que l'heure serveur stockée coïncide avec le saut de prix visible sur le graphique M1.

---

## 6. ONNX

### 6.1 Fonctions, types, erreurs

Sources : TE-28, TE-29, TE-30.

- Fonctions : OnnxCreate, OnnxCreateFromBuffer, OnnxRelease, OnnxRun, OnnxGetInputCount / OutputCount, OnnxGetInputName / OutputName, OnnxGetInputTypeInfo / OutputTypeInfo, OnnxSetInputShape, OnnxSetOutputShape (TE-28, TE-29).
- OnnxCreateFromBuffer(buffer, flags) accepte les drapeaux ONNX_COMMON_FOLDER et ONNX_DEBUG_LOGS, et renvoie INVALID_HANDLE en cas d'erreur (TE-29).
- ENUM_ONNX_FLAGS (page OnnxRun) : ONNX_DEBUG_LOGS, ONNX_NO_CONVERSION, ONNX_COMMON_FOLDER, ONNX_USE_CPU_ONLY, ONNX_LOGLEVEL_VERBOSE / INFO / WARNING / ERROR, ONNX_GPU_DEVICE_0 à 7, ONNX_ENABLE_PROFILING (TE-29).
- Types (TE-28) :
  - seuls les tenseurs sont acceptés en entrée et en sortie ; BFLOAT16 et STRING ne sont pas supportés ;
  - on passe des tableaux, des vecteurs ou des matrices ;
  - « Autoconversion does not control overflow (truncate) » ;
  - un type non supporté renvoie 5802 ERR_ONNX_NOT_SUPPORTED.
- Opérateurs : se référer aux limites d'ONNX Runtime rel-1.14.0 (OperatorKernels.md) (TE-28).
- Erreurs (TE-30) : 5800 erreur interne ; 5801 erreur d'initialisation de l'API ; 5802 propriété ou valeur non supportée ; 5803 échec d'exécution ; 5804 nombre de paramètres invalide pour OnnxRun ; 5805 valeur de paramètre invalide ; 5806 type de paramètre invalide ; 5807 taille de paramètre invalide ; 5808 dimension de tenseur absente ou invalide.
- Conversion (TE-28) : ONNXMLTools couvre Keras, TensorFlow, scikit-learn, CoreML, Spark ML, LightGBM, libsvm, XGBoost, H2O et CatBoost.

### 6.2 Conversion scikit-learn et LightGBM

Sources : TE-31, TE-32, TE-33.

- TE-31 (MetaQuotes, 13/10/2023) : sur 33 classifieurs de scikit-learn 1.2.2, 6 ne sont pas convertibles (DummyClassifier, GaussianProcessClassifier, LabelPropagation, LabelSpreading, NearestCentroid, QuadraticDiscriminantAnalysis) ; les 27 autres sont convertis avec une précision conservée. Pour RandomForest, GradientBoosting, HistGradientBoosting et d'autres, la sortie de probabilités est une séquence de maps (ZipMap) à post-traiter ; target_opset = 12.
- TE-32 (MetaQuotes, 08/11/2023) : sur 45 régressions de scikit-learn 1.3.2, 5 échouent (DummyRegressor, KernelRidge, IsotonicRegression, PLSCanonical, CCA) et 40 fonctionnent en float. Les opérateurs ai.onnx.ml LinearRegressor, SVMRegressor et TreeEnsembleRegressor sortent toujours un tensor(float). Les arbres, le boosting et SVR ne fonctionnent qu'en float (NOT_IMPLEMENTED en double) ; une trentaine de modèles linéaires passent en double.
- TE-33 (O. J. Msigwa, 30/05/2024, niveau C) : le convertisseur LightGBM s'enregistre via update_registered_converter (option zipmap : True, False ou « columns »), avec target_opset {"": 12, "ai.onnx.ml": 2}. Dans MT5, la sortie ZipMap (ONNX_TYPE_SEQUENCE) provoque « Failed to set the Output[1] shape Err=5802 ». Les précisions annoncées vont de 0,69 à 0,70 sur 200 échantillons de test, sans coûts. Signal d'alarme : petit échantillon, et précision n'est pas rentabilité.

### 6.3 Contrat et « golden file »

Source : TE-34 (Ali Akbar, 22/11/2026, niveau C).

- Cas d'échec réel : un pipeline à deux sorties (label et probabilités), appelé avec un seul buffer, échoue à chaque appel avec l'erreur 5804 (« expected 3 instead of 2 »). Avec zipmap=False, la sortie de probabilités devient un tenseur float [N, C].
- Contrat et contrôles :
  - un fichier de contrat liste les entrées, les sorties, l'ordre des variables, les labels et le SHA-256 du modèle ;
  - golden file de 2 033 lignes (du 2026.01.02 00:00 au 2026.04.30 23:00, EURUSD H1), terminal build 6230 ;
  - écart entre le terminal et onnxruntime ≤ 1,49e-7 ; tolérance retenue 1e-6 ;
  - un modèle ré-entraîné avec une autre graine garde la même signature, mais son hash diffère et il change 241 labels sur les lignes golden ;
  - 36 contrôles automatisés ; OnnxRun lit les buffers par position, pas par nom.
- Le modèle (StandardScaler + RandomForestClassifier) n'a pas d'avantage : 34,7 % de précision, contre 37,2 % pour la classe majoritaire. L'auteur le dit explicitement.
- **[calcul TE]** La tolérance de 1e-6 laisse une marge d'environ 6,7 fois l'écart maximal mesuré (1e-6 / 1,49e-7).

### 6.4 Ce qu'il faut en retenir

- Exemples officiels (TE-28) : un script de 10 000 tests sur EURUSD H1 affiche « right direction predictions = 51.34 % » ; l'EA de test officiel donne « a little more than 50% » de prédictions correctes sur 2022. Ce sont des démonstrations d'intégration, pas des stratégies.
- **[jugement TE]** Si ONNX est utilisé (méta-labeling, filtre de régime) :
  - modèle en float32, zipmap=False, un buffer par sortie ;
  - ONNX_NO_CONVERSION pour détecter les écarts de type ;
  - opset compatible avec ONNX Runtime 1.14 ;
  - contrôle du SHA-256 et du golden file dans OnInit, modèle embarqué en ressource ;
  - le gain doit être démontré hors échantillon, après coûts, contre une règle simple de référence.

---

## 7. Ticks, carnet d'ordres et timer en direct

### 7.1 CopyTicks et CopyTicksRange

Sources : TE-30, TE-37.

- Sans from ni count, CopyTicks renvoie au plus 2 000 ticks récents (TE-37).
- Drapeaux : COPY_TICKS_INFO (Bid/Ask), COPY_TICKS_TRADE (Last/Volume), COPY_TICKS_ALL. COPY_TICKS_ALL renvoie immédiatement ; les autres modes demandent un tri (TE-37).
- Un EA ou un script peut attendre jusqu'à 45 s la synchronisation, puis reçoit les ticks disponibles (TE-37).
- Cache rapide : les 4 096 derniers ticks de chaque instrument, 65 536 si le DOM est actif (TE-37).
- « OnTick() in Expert Advisor is not a handler of every tick » : plusieurs ticks peuvent être regroupés en un seul appel (TE-37).
- Erreurs possibles : ERR_HISTORY_TIMEOUT, ERR_HISTORY_SMALL_BUFFER (4407), ERR_NOT_ENOUGH_MEMORY (TE-37, TE-30).

**[jugement TE]** Un scalper qui compte les ticks dans OnTick sous-estime l'activité. Il faut récupérer les ticks manquants avec CopyTicksRange depuis le dernier time_msc traité.

### 7.2 Carnet d'ordres (DOM)

Sources : TE-30, TE-38.

- Accès via MarketBookAdd, OnBookEvent et MarketBookGet (TE-38).
- « the Depth of Market is only broadcast online and is not available in the tester » (TE-38) :
  - le courtier n'archive pas le DOM ;
  - sur l'OTC, le DOM n'existe que si le courtier l'agrège ;
  - SYMBOL_TICKS_BOOKDEPTH vaut 0 en l'absence de carnet ;
  - le code 4901 signifie « Depth Of Market can not be added » (TE-30).

**[jugement TE]** Aucune règle de l'EA ne doit dépendre du DOM : il n'est pas testable, et il est probablement absent ou synthétique sur les CFD Fusion (à vérifier par SYMBOL_TICKS_BOOKDEPTH).

### 7.3 OnTimer

Source : TE-39.

- En temps réel, les événements Timer sont générés au plus une fois toutes les 10 à 16 ms (limite matérielle). Un seul timer par programme. Les événements ne s'empilent pas : si un Timer est déjà en file ou en cours de traitement, le nouveau n'est pas ajouté (TE-39).

---

## 8. Proposition de « module technique » pour l'EA (synthèse **[jugement TE]**)

1. Au démarrage : journaliser SYMBOL_TRADE_EXEMODE, SYMBOL_FILLING_MODE, STOPS_LEVEL, FREEZE_LEVEL, VOLUME_MIN/MAX/STEP, VOLUME_LIMIT, ACCOUNT_LIMIT_ORDERS, ACCOUNT_MARGIN_MODE, les sessions et le décalage TimeCurrent() − TimeGMT() (avec des ticks frais). Refuser de démarrer si une valeur est incohérente.
2. Avant chaque ordre, vérifier :
   - spread courant ≤ seuil ;
   - gain attendu ≥ k × coût total (spread + commission) ;
   - marge suffisante (OrderCalcMargin, OrderCheck) ;
   - stops level et freeze level ;
   - volume normalisé ;
   - session ouverte et hors fenêtre de news.
3. À l'envoi : choisir le remplissage selon 4.2, interpréter retcode selon 4.3, et faire au plus 2 tentatives sur 10004, 10020 ou 10021, jamais en boucle.
4. Après l'envoi : réconcilier par ticket et numéro magique (hedging). Tenir un journal CSV des prix demandés et obtenus (glissement réel), qui servira à calibrer le délai fixe et le spread du testeur.
5. Dans le testeur : Model=4, délai fixe égal au ping, commissions explicites, History Quality vérifiée, calendrier embarqué, et OnTester exportant les deals (frames) pour un recalcul hors de MT5.

---

## 9. Incohérences relevées dans les sources

1. **Codes d'erreur du calendrier.** TE-25 donne ERR_CALENDAR_TIMEOUT = 5200, NO_DATA = 5201, INVALID_DATE = 5202, INVALID_COUNTRY = 5203 et TOO_MANY_REQUESTS = 5204. La référence officielle donne ERR_CALENDAR_MORE_DATA = 5400, ERR_CALENDAR_TIMEOUT = 5401 et ERR_CALENDAR_NO_DATA = 5402, avec le libellé « Country is not found » (TE-30). La page CalendarValueHistory concorde avec la référence (5401, 5400) (TE-22). Conclusion : tester les constantes nommées, jamais des valeurs numériques.
2. **Changement d'heure dans le calendrier.** TE-24 dit que les changements passés ne sont pas répercutés ; TE-25 dit que le calendrier s'ajuste automatiquement. À trancher par une vérification empirique.
3. **Codes d'erreur de TE-42.** L'article indique que le testeur renverrait « OrderSend error 130 » pour des stops trop proches. 130 est un code MQL4 ; en MQL5, le code serveur est 10016 TRADE_RETCODE_INVALID_STOPS (TE-13). TE-42 qualifie aussi 4756 d'« Unknown Symbol », alors que la référence définit 4756 comme ERR_TRADE_SEND_FAILED, « Trade request sending failed » (TE-30).
4. **OnnxSetInputShape.** La fonction est déclarée `bool`, mais la section « Return Value » dit « Returns the name of the input parameter on success; otherwise returns NULL » (TE-29). C'est un copier-coller dans la documentation : se fier au type bool.
5. **Exemple de .ini officiel.** `ExecutionMode=1` y est commenté « random delay », alors que la définition attribue −1 au délai aléatoire (TE-06).
6. **Freeze level.** Le tableau de TE-20 écrit « ≥ », mais son code d'exemple teste « > » strict.
7. **Durée du test dans TE-41.** Le texte indique « 1.57 seconds » et le tableau « 1.6 seconds » (simple arrondi, sans conséquence).
8. **Clé de compilation.** La documentation officielle donne `/include` (TE-07) ; des sources non lues parlent de `/inc`.
9. **Wine 10.4.** Sur le forum (TE-10), un utilisateur dit que la version 10.4 casse MT5, un autre qu'elle fonctionne avec les binaires officiels.

---

## 10. Constats (avec niveau de preuve)

| # | Constat | Niveau de preuve | Sources |
|---|---|---|---|
| C1 | Le mode de modélisation peut inverser le signe d'un backtest : sur la même stratégie et la même période, +169,46 en OHLC M1 contre −97,24 en ticks réels. | Fort pour le mécanisme (documentation officielle) ; l'exemple chiffré est un cas unique | TE-41, TE-02, TE-03 |
| C2 | En OHLC M1 et en Open prices, les ordres en attente, SL et TP sont exécutés au prix demandé, sans glissement : biais optimiste pour les stops serrés. | Fort (documentation officielle) | TE-03, TE-11 |
| C3 | Le spread du testeur vient de l'historique ; il est fixe par minute en « Every tick » généré ; seul le mode ticks réels reproduit sa variation à l'intérieur de la minute. | Fort | TE-02, TE-03, TE-11 |
| C4 | Le Random delay tire des délais de 0 à 8 s (90 %) et de 9 à 18 s (10 %) : c'est un stress extrême. Le délai fixe peut reprendre le ping mesuré. | Fort | TE-01, TE-06 |
| C5 | Les commissions ne sont appliquées que si elles sont configurées ; le profit en pips supprime commissions, swaps et contrôle de marge ; aucune clé de commission n'est documentée dans [Tester]. | Fort | TE-01, TE-06 |
| C6 | TimeGMT() = TimeTradeServer() = TimeLocal() dans le testeur ; en réel, TimeGMT() et TimeTradeServer() dépendent des réglages horaires du PC, alors que TimeCurrent() est l'heure du dernier tick reçu du serveur. | Fort | TE-03, TE-11, TE-26 |
| C7 | Le calendrier est inaccessible dans le testeur (4014) et doit être exporté puis embarqué ; ses heures sont en heure serveur ; la correction des changements d'heure passés est contestée entre deux sources de l'éditeur. | Fort pour l'inaccessibilité ; moyen pour le changement d'heure | TE-22, TE-23, TE-24, TE-25 |
| C8 | OrderSend()==true ne signifie pas une exécution : il faut lire retcode et retcode_external ; OnTradeTransaction est appelé plusieurs fois. | Fort | TE-14, TE-15 |
| C9 | En exécution Market, RETURN est interdit et FOK/IOC dépendent du symbole ; les ordres en attente utilisent RETURN ; un mauvais choix renvoie 10030. | Fort | TE-13, TE-16, TE-17 |
| C10 | Les stops level et freeze level se contrôlent par rapport au prix de fermeture : Bid pour un achat, Ask pour une vente. | Fort | TE-17, TE-20 |
| C11 | En hedging, fermer ou modifier une position exige son ticket ; PositionSelect(symbole) prend le plus petit ticket ; Close By économise un spread. | Fort | TE-21 |
| C12 | ONNX en MQL5 : tenseurs uniquement, arbres et boosting en float seulement, ZipMap incompatible (5802/5804), opérateurs alignés sur ONNX Runtime 1.14. | Fort (documentation) ; moyen (articles) | TE-28, TE-29, TE-31, TE-32, TE-33, TE-34 |
| C13 | Les démonstrations ONNX publiées n'ont pas d'avantage prédictif : 51,34 % de directions correctes dans l'exemple officiel, 34,7 % contre 37,2 % dans TE-34. | Moyen (exemples, pas d'étude systématique) | TE-28, TE-34 |
| C14 | Symboles personnalisés : propriétés figées pendant le test, Cloud interdit, ordres réels impossibles ; CustomTicksAdd exige le Market Watch ; CustomRatesUpdate ne prend que du M1. | Fort | TE-12, TE-42 |
| C15 | Le DOM n'est pas disponible dans le testeur ; sur l'OTC, il n'existe que si le courtier l'agrège. | Fort | TE-38 |
| C16 | Un test peut être lancé sans interface (/config et [Tester]) et un EA compilé en ligne de commande (/compile, /log, /s). | Fort | TE-06, TE-07 |
| C17 | MT5 sous Wine est fragile selon la version (détection de débogueur rapportée) ; MetaQuotes recommande les dernières versions de Wine. | Faible à moyen (forum et documentation) | TE-08, TE-09, TE-10 |
| C18 | Le Sharpe du rapport suppose un taux sans risque nul et repose sur une grille d'interprétation non statistique ; TesterStatistics n'est fiable que dans OnTester et OnDeinit. | Fort (définitions) | TE-04, TE-35 |
| C19 | OnTimer est appelé dans tous les modes (14 400 appels par barre H4 pour un timer d'une seconde) ; en réel, il faut au moins 10 à 16 ms entre deux événements Timer. | Fort | TE-11, TE-39 |
| C20 | OnTick peut regrouper plusieurs ticks ; CopyTicks sans paramètres renvoie au plus 2 000 ticks ; le cache garde 4 096 ticks (65 536 avec le DOM). | Fort | TE-37 |

---

## 11. Échecs documentés

1. TE-41 : les résultats de SimpleBreakOut sont « similar to a coin toss ». Le mode OHLC le montrait gagnant (+169,46), alors qu'il perd en « Every tick » (−466,81) et en ticks réels (−97,24).
2. TE-11 : « Grr-al », un faux graal qui exploite la génération de ticks du mode 1 minute OHLC et n'a aucune valeur réelle.
3. TE-28 : les démonstrations ONNX officielles atteignent 51,34 % et « a little more than 50% » de bonnes prédictions, soit aucun avantage exploitable après coûts **[jugement TE]**.
4. TE-34 : un RandomForest exporté en ONNX obtient 34,7 %, sous les 37,2 % de la classe majoritaire ; l'auteur reconnaît l'absence d'avantage.
5. TE-34 : faute d'un buffer de sortie, chaque appel échouait en 5804. L'EA ne prédisait rien, alors que le script de test semblait correct.
6. TE-33 : la sortie ZipMap provoque « Failed to set the Output[1] shape Err=5802 », et le contournement proposé est fragile.
7. TE-31 et TE-32 : 6 classifieurs sur 33 et 5 régressions sur 45 ne sont pas convertibles ; les arbres et le boosting ne s'exécutent pas en double.
8. TE-23 et TE-25 : dans le testeur, un filtre de news fondé sur l'API calendrier reçoit une erreur et un tableau vide. Si ce cas n'est pas traité, le backtest diffère du comportement réel **[jugement TE]**.
9. TE-10 et `docs/ENVIRONNEMENT.md` : MT5 ne démarre pas sous certaines versions de Wine (détection de débogueur). Le conteneur du projet ne peut pas exécuter MT5 : aucun backtest n'est possible ici.
10. TE-42 : en Renko, le testeur reconstruit les ticks à partir des OHLC, ce qui biaise les entrées.
11. TE-43 : des zones lisses de la surface d'optimisation affichent un profit quasi nul ; la régularité ne prouve pas la valeur.

---

## 12. Pièges (check-list à appliquer à chaque résultat)

1. Tester un scalper en 1 minute OHLC ou en Open prices : ordres en attente, SL et TP exécutés au prix demandé, 4 ticks par minute (TE-02, TE-03).
2. Se fier au mode « Every tick » généré, où Ask = Bid + spread fixe de la minute (TE-02).
3. Oublier les commissions (Advanced settings), ou tester en profit en pips, ce qui supprime commissions, swaps et contrôle de marge (TE-01).
4. Prendre le Random delay pour une latence réaliste (moyenne d'environ 4,95 s **[calcul TE]**), ou croire que les délais s'appliquent à l'exécution des ordres en attente (TE-01).
5. Écrire `ExecutionMode=1` dans le .ini en pensant obtenir un délai aléatoire : c'est 1 ms ; le délai aléatoire est −1, malgré l'exemple officiel (TE-06).
6. Utiliser TimeGMT() dans la logique horaire : en test, il vaut l'heure serveur ; en réel, il dépend du PC. TimeTradeServer() dépend lui aussi des réglages horaires du PC en réel ; TimeCurrent() est l'horloge fournie par le serveur (TE-26).
7. Appeler le calendrier dans le testeur : erreur 4014 et tableau vide (TE-23, TE-25).
8. Oublier de corriger d'une heure les événements du semestre opposé (TE-24), ou lire une valeur réelle avant sa publication, ce qui crée un biais de look-ahead (TE-24).
9. Comparer les codes d'erreur du calendrier à des nombres, alors que deux sources se contredisent (5200 contre 5400) (TE-25, TE-30).
10. Considérer OrderSend()==true comme une exécution (TE-14).
11. Envoyer ORDER_FILLING_RETURN en exécution Market, ce qui renvoie 10030 (TE-13, TE-16).
12. Confondre les drapeaux SYMBOL_FILLING_* (1, 2, 4) avec les valeurs de ENUM_ORDER_TYPE_FILLING (TE-16, TE-17).
13. Contrôler les stops d'un achat par rapport à l'Ask au lieu du Bid (TE-20).
14. Modifier un SL ou un TP dans la zone de gel, ce qui renvoie 10029 (TE-13, TE-20).
15. En hedging, sélectionner la position par son symbole, ce qui renvoie celle de plus petit ticket (TE-21).
16. Dépasser ACCOUNT_LIMIT_ORDERS, SYMBOL_VOLUME_LIMIT ou la limite de positions ; en hedging, les ordres en attente comptent comme des positions (TE-13, TE-17).
17. Supposer que CopyTicks renvoie autant de ticks que demandé, ou compter les ticks via OnTick (TE-20, TE-37).
18. S'appuyer sur le DOM, absent du testeur et souvent absent sur les CFD (TE-38).
19. Laisser un timer d'une seconde actif en test : 14 400 appels par barre H4 (TE-11).
20. Compter sur Print et Comment pendant l'optimisation : ils ne s'exécutent pas, sauf dans OnInit, et les diagnostics manquent (TE-11).
21. ONNX : laisser ZipMap actif, oublier un buffer de sortie (5804), passer une entrée en double à un modèle d'arbres (float seulement), ou se fier à l'autoconversion, qui ne contrôle pas les dépassements (TE-28, TE-32, TE-34).
22. Croire au Sharpe du rapport et à sa grille « ≥ 3 très bon » (TE-04).
23. Optimiser un symbole personnalisé via Cloud (interdit), ou oublier que ses propriétés sont figées pendant le test (TE-42).
24. Oublier qu'au-delà du cache de 128 000 ticks, CopyTicks lit une base de ticks réels non corrigée, différente du cache (TE-11).
25. Ignorer la History Quality (intervalles rouges sous 50 %) ou une date de début décalée faute d'historique (TE-03, TE-04).
26. Croire qu'un .ini documenté reproduit les commissions : aucune clé n'est documentée (TE-06).

---

## 13. Hypothèses candidates (techniquement testables)

Ces hypothèses décrivent des conceptions **techniquement testables** avec MT5. L'avantage économique éventuel ne vient pas de cet axe : il doit être établi par les axes SI et SV, puis par la validation. Les plages de paramètres relèvent du **[jugement TE]**.

### H1 — Momentum de fin de séance US sur indices CFD, avec une horloge de bourse explicite

- Source d'avantage : momentum intrajournalier documenté dans l'axe SV (fichier `axe_SV_science_validation.md`, SV-30, SV-31, SV-33). L'apport de cet axe se limite à l'implémentation correcte de l'horloge (conversion heure serveur → heure de New York, règles de changement d'heure US), indispensable puisque TimeGMT() est inutilisable en test (TE-26, TE-11). Il n'y a pas d'avantage technique propre.
- Symboles : US500, NAS100 (noms Fusion relevés dans `fusion_markets.md`), éventuellement US30.
- Preuves (techniques seulement) : TE-03, TE-11, TE-26, TE-27 pour l'horloge ; TE-41 pour la nécessité des ticks réels ; TE-01 pour les coûts et les délais.
- Unité de temps : M1 pour le signal (rendement depuis l'ouverture cash), exécution au tick.
- Horizon : de 30 à 60 minutes (entrée vers 15:00–15:45, heure de New York ; sortie à la clôture cash de 16:00).
- Sensibilité aux coûts : élevée. Tester avec le spread réel des ticks Fusion, un délai fixe égal au ping puis à 5 fois le ping ; abandonner si l'espérance par trade est inférieure à 2 fois le coût.
- Fréquence : au plus 1 trade par jour et par indice.
- Plages de paramètres : fenêtre de mesure de 30 min à 6 h après l'ouverture ; seuil |r| de 0 à 1 écart-type ; heure d'entrée entre 15:00 et 15:45 (New York) ; stop de 0,5 à 2 ATR.

### H2 — Blackout de news embarqué (calendrier exporté)

- Source d'avantage : réduire les coûts et les queues de distribution (spread et glissement extrêmes autour des publications). Ce n'est pas une source d'alpha. Fenêtre usuelle selon TE-25.
- Symboles : tous les symboles tradés (devises concernées : USD, EUR).
- Preuves : TE-22, TE-23, TE-24, TE-25 pour la faisabilité et les contraintes. Le bénéfice reste à démontrer par une comparaison A/B en ticks réels.
- Unité de temps : la minute.
- Horizon : fenêtre de −30 à +60 minutes autour des événements à fort impact.
- Sensibilité aux coûts : le filtre réduit les coûts, mais supprime aussi des trades.
- Fréquence : dépend du nombre d'événements à fort impact retenus.
- Plages de paramètres : de 15 à 30 min avant, de 30 à 60 min après ; importance HIGH seule ou HIGH + MODERATE ; USD seul ou USD + EUR.

### H3 — Module d'exécution « le coût d'abord » (garde de spread et seuil de rentabilité)

- Source d'avantage : survie aux coûts, sur le modèle du filtre « gain attendu > 2 × coût » de l'axe SV (SV-19). Implémentation via SYMBOL_FILLING_MODE, les retcodes et les contrôles de niveaux (TE-13, TE-16, TE-17, TE-20).
- Symboles : tous.
- Preuves : TE-01, TE-13, TE-14, TE-16, TE-17, TE-20 (aspects techniques). L'effet sur la rentabilité reste à mesurer.
- Unité de temps : le tick.
- Horizon : l'instant d'entrée.
- Sensibilité aux coûts : c'est l'objet même du module.
- Fréquence : réduit le nombre de trades.
- Plages de paramètres : spread maximal de 1,0 à 2,0 fois le spread médian glissant (fenêtre de 1 à 5 jours) ; k de 1,5 à 3 ; de 0 à 2 nouvelles tentatives.

### H4 — Méta-labeling ONNX d'un signal primaire simple

- Source d'avantage : méta-labeling (axe SV, SV-18, SV-42, SV-43). ONNX n'est ici qu'un moyen d'exécution. Les sources techniques ne montrent aucun avantage (51,34 %, 34,7 %).
- Symboles : ceux de H1 ou du signal primaire retenu.
- Preuves : TE-28, TE-29, TE-31, TE-32, TE-33, TE-34 (faisabilité et pièges). L'avantage n'est pas démontré.
- Unité de temps : de M5 à H1 pour les variables.
- Horizon : durée du trade primaire.
- Sensibilité aux coûts : moyenne (le filtre réduit le nombre de trades).
- Fréquence : au plus celle du signal primaire.
- Plages de paramètres : seuil de probabilité de 0,50 à 0,70 ; au plus 10 à 20 variables ; profondeur d'arbre de 2 à 6 ; ré-entraînement trimestriel en walk-forward ; modèle en float32 avec zipmap=False.

### H5 — Protocole de stress « robustesse aux frictions » (test de falsification)

- Source d'avantage : aucune. Ce test sert à éliminer les stratégies dont l'avantage n'est qu'un artefact de simulation (TE-41, TE-42).
- Symboles : tous les candidats.
- Preuves : TE-01 (délais, surcharge de spécification), TE-41 (écart entre modes), TE-42 (spread fixe, stops level multiplié par 5 à 10).
- Unité de temps et horizon : sans objet.
- Sensibilité aux coûts : c'est l'objet même du test.
- Fréquence : à appliquer à chaque candidate.
- Plages de paramètres : spread +50 % puis +100 % ; délai fixe de 1 puis 5 fois le ping, puis Random delay ; STOPS_LEVEL multiplié par 5 ; commission multipliée par 1,5. Critère : profit factor > 1 et espérance > 0 maintenus jusqu'à +50 % de spread et 5 fois le ping.

### H0 — Contrôle négatif : scalping M1 sur les paires FX majeures

- Source d'avantage : aucun avantage attendu. Selon l'axe SV, aucune paire FX n'est rentable après coûts sur 1 à 30 minutes (SV-20). Ce test vérifie que la chaîne de test (ticks réels, commissions, délais) fait bien apparaître la perte.
- Symboles : EURUSD, GBPUSD.
- Preuves : TE-41 (cassure équivalente à un pile ou face), TE-01 et TE-02 (coûts et modes).
- Unité de temps : M1.
- Horizon : de 1 à 15 minutes.
- Sensibilité aux coûts : très élevée.
- Fréquence : plusieurs trades par jour.
- Plages de paramètres : paramètres par défaut d'une règle simple (cassure du range de 20 barres).

---

## 14. Questions ouvertes

1. Quelles sont la profondeur et la qualité de l'historique de ticks réels sur les serveurs Fusion Markets (indices, or, FX) : date de début et History Quality ?
2. L'option « Use predefined commissions » reprend-elle vraiment la commission Fusion (4,50 USD aller-retour par lot FX et métaux) dans le testeur ? SymbolInfoCommissions est-elle alimentée en test ?
3. Les réglages avancés (commissions, limites) peuvent-ils passer par le .ini de ligne de commande, ou faut-il les régler dans l'interface avant un lancement automatisé ?
4. Le calendrier corrige-t-il le changement d'heure des événements passés (TE-24 contre TE-25) ? À vérifier sur des NFP d'été et d'hiver chez Fusion.
5. Le champ MqlCalendarValue.time donne-t-il l'heure planifiée ou l'heure réelle de publication, en cas de retard ? Les pages lues ne tranchent pas.
6. Comment le Sharpe du rapport est-il calculé (période des rendements, annualisation) ? La page lue ne le documente pas.
7. Les CFD Fusion diffusent-ils un DOM (SYMBOL_TICKS_BOOKDEPTH > 0) ?
8. Quelles valeurs prennent chez Fusion SYMBOL_TRADE_EXEMODE, SYMBOL_FILLING_MODE, STOPS_LEVEL, FREEZE_LEVEL, VOLUME_LIMIT et ACCOUNT_LIMIT_ORDERS pour les symboles visés ? `fusion_markets.md` indique « non trouvé » pour le stops level.
9. Quelle version officielle de WineHQ permet de lancer MT5 sans détection de débogueur, et serait-ce compatible avec la décision du projet de ne pas contourner la protection ? L'installation sous Windows ou sur VPS reste la voie sûre.
10. Quel est le ping réel depuis le VPS envisagé vers le serveur de Fusion, pour régler ExecutionMode ?
11. Comment le testeur calcule-t-il les swaps (y compris le triple swap) ? La question n'est pertinente que si des positions passent le rollover.
12. Quel est l'encodage du journal produit par `/log` (en vue d'une analyse automatique) ?

---

## 15. Index des sources

| ID | Catégorie | Note | Lecture | Titre court | URL |
|---|---|---|---|---|---|
| TE-01 | technique | A | integral | MT5 Help, Strategy Testing | https://www.metatrader5.com/en/terminal/help/algotrading/testing |
| TE-02 | technique | A | integral | MT5 Help, Real and Generated Ticks | https://www.metatrader5.com/en/terminal/help/algotrading/tick_generation |
| TE-03 | technique | A | integral | MT5 Help, Testing Features | https://www.metatrader5.com/en/terminal/help/algotrading/testing_features |
| TE-04 | technique | A | integral | MT5 Help, Testing Report | https://www.metatrader5.com/en/terminal/help/algotrading/testing_report |
| TE-05 | technique | A | integral | MT5 Help, Optimization Types | https://www.metatrader5.com/en/terminal/help/algotrading/optimization_types |
| TE-06 | technique | A | integral | MT5 Help, Platform Start (ligne de commande, [Tester]) | https://www.metatrader5.com/en/terminal/help/start_advanced/start |
| TE-07 | technique | A | integral | MetaEditor Help, Integration with other IDEs (compilation en ligne de commande) | https://www.metatrader5.com/en/metaeditor/help/beginning/integration_ide |
| TE-08 | technique | A | integral | MT5 Help, Installation on Linux | https://www.metatrader5.com/en/terminal/help/start_advanced/install_linux |
| TE-09 | technique | A | integral | MetaQuotes, « MetaTrader 5 on Linux » (article 625, 18/01/2013, mis à jour) | https://www.mql5.com/en/articles/625 |
| TE-10 | retour_experience | C | integral | Forum mql5.com, discussion de l'article 625, page 28 (messages de 2025) | https://www.mql5.com/en/forum/10114/page28 |
| TE-11 | technique | A | integral | MQL5 Reference, Testing Trading Strategies | https://www.mql5.com/en/docs/runtime/testing |
| TE-12 | technique | A | integral | MQL5 Reference, Custom Symbols (aperçu, CustomSymbolCreate, CustomTicksAdd, CustomTicksReplace, CustomRatesUpdate) | https://www.mql5.com/en/docs/customsymbols (et /customsymbolcreate, /customticksadd, /customticksreplace, /customratesupdate) |
| TE-13 | technique | A | integral | MQL5 Reference, Trade Server Return Codes | https://www.mql5.com/en/docs/constants/errorswarnings/enum_trade_return_codes |
| TE-14 | technique | A | integral | MQL5 Reference, OrderSend | https://www.mql5.com/en/docs/trading/ordersend |
| TE-15 | technique | A | integral | MQL5 Reference, OrderCheck | https://www.mql5.com/en/docs/trading/ordercheck |
| TE-16 | technique | A | integral | MQL5 Reference, Order Properties (politiques de remplissage) | https://www.mql5.com/en/docs/constants/tradingconstants/orderproperties |
| TE-17 | technique | A | resume_abstract | MQL5 Reference, Symbol Properties (extraits : volumes, stops, freeze, filling, validité) | https://www.mql5.com/en/docs/constants/environment_state/marketinfoconstants |
| TE-18 | technique | A | integral | MQL5 Reference, MqlTradeRequest | https://www.mql5.com/en/docs/constants/structures/mqltraderequest |
| TE-19 | technique | A | integral | MQL5 Reference, CTrade | https://www.mql5.com/en/docs/standardlibrary/tradeclasses/ctrade |
| TE-20 | technique | A | integral | MetaQuotes, « The checks a trading robot must pass before publication in the Market » (article 2555, 01/08/2016) | https://www.mql5.com/en/articles/2555 |
| TE-21 | technique | A | integral | MetaQuotes, « MetaTrader 5 features hedging position accounting system » (article 2299, 21/03/2016) | https://www.mql5.com/en/articles/2299 |
| TE-22 | technique | A | integral | MQL5 Reference, Economic Calendar (aperçu) et CalendarValueHistory | https://www.mql5.com/en/docs/calendar/calendarvaluehistory (et https://www.mql5.com/en/docs/calendar) |
| TE-23 | technique | A | integral | MQL5 Book (S. Korotky), Economic calendar (introduction) | https://www.mql5.com/en/book/advanced/calendar |
| TE-24 | technique | A | resume_abstract | MQL5 Book, Transferring calendar database to tester (extraits de prose ; le reste est du code) | https://www.mql5.com/en/book/advanced/calendar/calendar_cache_tester |
| TE-25 | technique | B | integral | MetaQuotes, « MetaTrader 5 and the MQL5 Economic Calendar: How to Turn News into a Reproducible Trading System » (article 22196, 08/05/2026) | https://www.mql5.com/en/articles/22196 |
| TE-26 | technique | A | integral | MQL5 Reference, TimeGMT et TimeTradeServer | https://www.mql5.com/en/docs/dateandtime/timegmt (et /timetradeserver) |
| TE-27 | technique | A | integral | MQL5 Reference, SymbolInfoSessionTrade | https://www.mql5.com/en/docs/marketinformation/symbolinfosessiontrade |
| TE-28 | technique | A | integral | MQL5 Reference, ONNX models (présentation, conversion, types et autoconversion, préparation, utilisation en MQL5, test) | https://www.mql5.com/en/docs/onnx (et /onnx_intro, /onnx_conversion, /onnx_types_autoconversion, /onnx_prepare, /onnx_mql5, /onnx_test) |
| TE-29 | technique | A | integral | MQL5 Reference, OnnxCreateFromBuffer, OnnxSetInputShape, OnnxRun | https://www.mql5.com/en/docs/onnx/onnxrun (et /onnxcreatefrombuffer, /onnxsetinputshape) |
| TE-30 | technique | A | resume_abstract | MQL5 Reference, Runtime Errors (extraits : 4014, 4407, 4756, 4901, 5300–5310, 5400–5402, 5800–5808) | https://www.mql5.com/en/docs/constants/errorswarnings/errorcodes |
| TE-31 | technique | A | resume_abstract | MetaQuotes, « Classification models in the Scikit-Learn library and their export to ONNX » (article 13451, 13/10/2023) | https://www.mql5.com/en/articles/13451 |
| TE-32 | technique | A | resume_abstract | MetaQuotes, « Regression models of the Scikit-learn Library and their export to ONNX » (article 13538, 08/11/2023) | https://www.mql5.com/en/articles/13538 |
| TE-33 | technique | C | resume_abstract | O. J. Msigwa, « Data Science and Machine Learning (Part 23): Why LightGBM and XGBoost outperform a lot of AI models? » (article 14926, 30/05/2024) | https://www.mql5.com/en/articles/14926 |
| TE-34 | technique | C | integral | Ali Akbar, « Does the Terminal Run the Model You Trained? ONNX Contract and Golden-File Checks in MQL5 » (article 25141, 22/11/2026) | https://www.mql5.com/en/articles/25141 |
| TE-35 | technique | A | integral | MQL5 Reference, OnTester, TesterStatistics, ENUM_STATISTICS | https://www.mql5.com/en/docs/common/testerstatistics (et https://www.mql5.com/en/docs/event_handlers/ontester, https://www.mql5.com/en/docs/constants/environment_state/statistics) |
| TE-36 | technique | A | integral | MQL5 Reference, Working with Optimization Results (frames) | https://www.mql5.com/en/docs/optimization_frames |
| TE-37 | technique | A | integral | MQL5 Reference, CopyTicks et CopyTicksRange | https://www.mql5.com/en/docs/series/copyticks (et /copyticksrange) |
| TE-38 | technique | A | integral | MQL5 Book, Depth of Market, et MQL5 Reference, MarketBookGet | https://www.mql5.com/en/book/automation/marketbook (et https://www.mql5.com/en/docs/marketinformation/marketbookget) |
| TE-39 | technique | A | integral | MQL5 Reference, OnTimer et EventSetMillisecondTimer | https://www.mql5.com/en/docs/event_handlers/ontimer (et https://www.mql5.com/en/docs/eventfunctions/eventsetmillisecondtimer) |
| TE-40 | technique | A | integral | MQL5 Reference, SymbolInfoCommissions | https://www.mql5.com/en/docs/marketinformation/symbolinfocommissions |
| TE-41 | technique | A | integral | MetaQuotes, « Testing trading strategies on real ticks » (article 2612, 04/08/2016) | https://www.mql5.com/en/articles/2612 |
| TE-42 | technique | B | integral | MetaQuotes, « MetaTrader 5: Build a Market to Suit Your Strategy — Renko/Range/Volume, Synthetics, and Stress Tests on Custom Symbols » (article 22391, 21/05/2026) | https://www.mql5.com/en/articles/22391 |
| TE-43 | technique | B | integral | MetaQuotes, « From "Best Pass" to Robust Solutions: Exploring the Optimization Surface in MetaTrader 5 » (article 22578, 22/05/2026) | https://www.mql5.com/en/articles/22578 |

Décompte : 43 sources, dont 42 de catégorie « technique » (37 notées A, 3 B, 2 C) et 1 « retour_experience » (C). 37 sources ont été lues en entier ou en grande partie (`integral`), 6 par extraits (`resume_abstract`).

Pages vues seulement dans des résultats de recherche, non lues et donc **non retenues** : fil de forum 36616 et question StackOverflow 14539064 (clé `/inc`), forum russe 457119 (journaux en UTF-16), pages MarketBookAdd et marketbook_add_release du MQL5 Book, et divers articles (17603, 14993, 15013, 16017, 15578, 13725).
