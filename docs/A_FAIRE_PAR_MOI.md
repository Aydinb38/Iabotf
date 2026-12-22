# Ce que vous seul pouvez faire (rien de tout cela ne bloque mon travail)

*Liste tenue à jour ; la version finale sera reprise dans le message de livraison. Mise à jour : 2026-12-22.*

Je n'ai le droit ni de créer un compte, ni d'écrire un mot de passe ou un numéro de compte : tout ce qui demande d'être connecté à Fusion Markets est ici. Les deux scripts des points 2 et 7 sont déjà prêts dans `outils/mt5/` ; les autres fichiers cités « livrés » arrivent avec le bot, leur mode d'emploi pas à pas sera dans `LISEZ-MOI.md`.

## 1. Connecter le MT5 Fusion Markets au compte démo
1. Installer MetaTrader 5 de Fusion Markets dans un dossier séparé de celui d'IC Markets (ne pas toucher au terminal d'`IABot_EURUSD`).
2. Ouvrir un compte démo « Zero » chez Fusion Markets et s'y connecter dans ce MT5.
3. Dans Observation du marché : afficher l'indice choisi (son nom exact sera donné à la livraison).

## 2. Mesurer les vraies conditions du compte (10 minutes)
Le script est prêt : `outils/mt5/MesureCompte.ex5` (source : `MesureCompte.mq5`). Il lit seulement : aucun ordre, aucun numéro de compte, aucun nom dans son fichier. Mode d'emploi pas à pas : `docs/recherche/outils_mt5_proprietaire.md`, section 1.
1. Sur la page GitHub du projet, choisir la branche `claude/festive-feynman-gg4nok` (menu des branches, en haut à gauche), ouvrir `outils`, puis `mt5`, et télécharger `MesureCompte.ex5` (bouton « Download raw file »).
2. Dans le MT5 Fusion connecté au compte démo : menu Fichier > Ouvrir le dossier des données, puis `MQL5`, puis `Scripts` ; y copier le fichier ; dans le Navigateur, clic droit sur Scripts > Actualiser.
3. Un jour de semaine, marchés ouverts : glisser `MesureCompte` sur **n'importe quel graphique**, cliquer OK. Il mesure les 14 indices d'un coup.
4. Il écrit `MQL5/Files/ScalpIA_mesure_compte.json` avec :
   - les caractéristiques réelles de chaque indice : point, valeur du tick, taille de contrat, **lot minimum, pas de lot**, lot maximum, marge, **distance minimale des stops**, séances, pause quotidienne, swaps, limites d'ordres ;
   - le levier réel du compte, l'appel de marge, si les robots sont autorisés ;
   - le spread heure par heure et le ping.
5. Joindre ce fichier à un message dans la conversation du projet. De mon côté : `python3 outils/mt5/lire_mesure_compte.py <fichier>` dit, indice par indice, ce qui est confirmé, contredit ou nouveau par rapport aux valeurs **annoncées** que j'utilise aujourd'hui (spreads du tableau de Fusion, levier 1:20, distance minimale des stops supposée nulle). Tant que ce fichier n'existe pas, tous mes résultats portent la mention « coûts annoncés ».
6. Si possible, refaire cette mesure une fois entre le changement d'heure américain et le changement d'heure européen (mi-mars ou fin octobre) : c'est le seul moment qui prouve la règle d'heure du serveur.

*État du script : compilé sans erreur ni avertissement, essayé hors ligne dans mon MT5 de test, relu par un second sous-agent ; jamais exécuté sur un vrai compte (je n'en ai pas).*

## 3. Comparer mon moteur de test avec le testeur d'ordres officiel de MT5
- Ce que j'ai pu faire sans compte : les règles de mon moteur, réécrites en MQL5, ont été exécutées dans le testeur de MT5 (mode « calculs mathématiques ») : 300 000 ordres identiques au bit près avec mon moteur (`rapports/etape1/verif_mt5_rejeu.json`).
- Ce que je n'ai pas pu faire : le testeur **avec de vrais ordres** refuse de démarrer sans compte (4 modes essayés ; journaux dans `rapports/etape1/mt5_tentatives/`). Cette partie reste marquée « NON VÉRIFIÉ DANS MT5 » (`rapports/etape1/verif_mt5.json`).
- À faire, une fois connecté au compte démo (point 1) :
  1. ouvrir le testeur de stratégie (Ctrl+R), choisir l'expert livré et l'indice ;
  2. mode « Chaque tick basé sur des ticks réels », délai d'exécution égal au ping mesuré au point 2, période indiquée dans `LISEZ-MOI.md` ;
  3. lancer, puis garder le rapport du testeur et le fichier des trades que l'expert écrit dans `MQL5/Files/` ;
  4. lancer l'outil de comparaison livré : il rapproche ces trades, un par un, de ceux de mon moteur et dit s'ils concordent.

## 4. Laisser tourner le bot en démo au moins une semaine complète
- Puis lancer `outils/analyser_demo.py` sur les journaux (procédure dans `SURVEILLANCE.md`).

## 5. Obtenir l'accord écrit de Fusion Markets sur le scalping automatisé
- Avant tout argent réel : écrire au support (modèle de message fourni à la livraison), en décrivant honnêtement le style du bot (nombre de trades par jour, durée moyenne des positions). Sans réponse écrite favorable, le compte réel reste verrouillé (`InpAutoriserReel=false`).

## 6. Activer le réel
- Seulement après les points 1 à 5 et un verdict `VALIDÉ`. C'est vous qui changez `InpAutoriserReel`.

## 7. (Facultatif) Fournir des ticks pour le CA60
- Le CA60 est le seul des 14 indices sans source publique de ticks : il n'a pas pu être testé honnêtement (décision D023).
- Si vous voulez qu'il le soit : installer `outils/mt5/ExporterTicks.ex5` comme au point 2, ouvrir un graphique du CA60 dans le MT5 Fusion connecté, glisser `ExporterTicks` dessus, cliquer OK. L'export peut durer longtemps la première fois ; s'il s'arrête, le relancer : il reprend où il en était.
- Il écrit un dossier `MQL5/Files/ScalpIA_ticks/<SYMBOLE>/` (un fichier par mois). **Copier le dossier entier**, le compresser (clic droit > Envoyer vers > Dossier compressé) et le joindre à un message dans la conversation du projet.
- De mon côté : `python3 outils/mt5/importer_ticks_mt5.py` range ces ticks au format du laboratoire (les mois à partir de juin 2026 vont dans la zone scellée), puis le classement des indices peut être refait en incluant le CA60.
- Le même script sert pour n'importe quel indice : les ticks de Fusion permettraient de vérifier mes sources publiques contre votre courtier.

## 8. (Facultatif) Reprendre 19 idées que j'ai retirées
- Pendant la recherche de l'étape 3, 17 idées venaient d'un blog dont le fichier `robots.txt` refuse la lecture par des robots (`sywbdt.substack.com`) : des chercheurs l'avaient lu avant de voir ce refus. Deux autres idées (N108 et N233) venaient de recherches faites après un message de limite qui demandait d'arrêter. Je les ai toutes retirées du plan de test (décisions D134 et D136) : 22 hypothèses sur 310, toutes classées « gain attendu faible » ; il en reste 288.
- Si vous voulez les reprendre : lisez vous-même les pages (leurs adresses restent dans `docs/recherche/sources/complement_etape3.md`, section « Site qui refuse les robots »), et dites-le dans la conversation du projet. Elles seront alors rangées et testées comme les autres.
- Un choix que vous pouvez revoir (décision D138) : quand la limite de recherches web d'un tour a été atteinte, des chercheurs ont continué dans la base d'articles scientifiques reliée au projet. J'ai jugé que c'était permis (c'est un autre outil, et le message de limite ne parle que du web). Si vous pensez le contraire, dites-le : trois idées seront retirées (N213, N217, N218, soit les hypothèses EXT-3, IA-5 et IA-13).
