# Ce que vous seul pouvez faire (rien de tout cela ne bloque mon travail)

*Liste tenue à jour ; la version finale sera reprise dans le message de livraison. Mise à jour : 2026-12-19.*

Je n'ai le droit ni de créer un compte, ni d'écrire un mot de passe ou un numéro de compte : tout ce qui demande d'être connecté à Fusion Markets est ici. Les fichiers cités « livrés » arrivent avec le bot ; leur mode d'emploi pas à pas sera dans `LISEZ-MOI.md`.

## 1. Connecter le MT5 Fusion Markets au compte démo
1. Installer MetaTrader 5 de Fusion Markets dans un dossier séparé de celui d'IC Markets (ne pas toucher au terminal d'`IABot_EURUSD`).
2. Ouvrir un compte démo « Zero » chez Fusion Markets et s'y connecter dans ce MT5.
3. Dans Observation du marché : afficher l'indice choisi (son nom exact sera donné à la livraison).

## 2. Mesurer les vraies conditions du compte (10 minutes)
1. Glisser le script de mesure livré (`MesureCompte.mq5`) sur le graphique de l'indice.
2. Il écrit un fichier dans `MQL5/Files/` avec :
   - les caractéristiques réelles de l'indice : point, valeur du tick, taille de contrat, **lot minimum, pas de lot**, lot maximum, marge, **distance minimale des stops**, séances, pause quotidienne, swaps, limites d'ordres ;
   - le levier réel du compte ;
   - le spread heure par heure et le ping.
3. Ce fichier remplace les valeurs **annoncées** que j'utilise aujourd'hui dans tous mes tests (spreads du tableau de Fusion, levier 1:20, distance minimale des stops supposée nulle). Tant qu'il n'existe pas, tous mes résultats portent la mention « coûts annoncés ».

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
- Si vous voulez qu'il le soit : dans le MT5 Fusion connecté, lancer le script d'export livré (`ExporterTicks.mq5`) sur le CA60 ; il écrit dans `MQL5/Files/` les ticks que le courtier conserve. Avec ce fichier, le classement des indices peut être refait en incluant le CA60.
