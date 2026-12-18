# Ce que vous seul pouvez faire (rien de tout cela ne bloque mon travail)

*Liste tenue à jour ; la version finale sera reprise dans le message de livraison.*

## 1. Connecter le MT5 Fusion Markets au compte démo
1. Installer MetaTrader 5 de Fusion Markets dans un dossier séparé de celui d'IC Markets (ne pas toucher au terminal d'`IABot_EURUSD`).
2. Ouvrir un compte démo « Zero » chez Fusion Markets et s'y connecter dans ce MT5.
3. Dans Observation du marché : afficher l'indice choisi (son nom exact sera donné à la livraison).

## 2. Mesurer les vraies conditions du compte (10 minutes)
- Lancer le script de mesure fourni (`MesureCompte.mq5`, livré avec le bot) : il écrit les spécifications réelles de l'indice (point, valeur du tick, lot minimum, marge, distance minimale des stops, sessions, swaps), le spread heure par heure et le ping. Me redonner le fichier produit : il remplacera les valeurs annoncées utilisées dans les tests.

## 3. Refaire le test final dans le testeur MT5 avec les ticks réels de Fusion
- Procédure pas à pas fournie à la livraison (`LISEZ-MOI.md`) : mode « Chaque tick basé sur des ticks réels », délai d'exécution égal au ping mesuré.

## 4. Laisser tourner le bot en démo au moins une semaine complète
- Puis lancer `outils/analyser_demo.py` sur les journaux (procédure dans `SURVEILLANCE.md`).

## 5. Obtenir l'accord écrit de Fusion Markets sur le scalping automatisé
- Avant tout argent réel : écrire au support (modèle de message fourni à la livraison), en décrivant honnêtement le style du bot (nombre de trades par jour, durée moyenne des positions). Sans réponse écrite favorable, le compte réel reste verrouillé (`InpAutoriserReel=false`).

## 6. Activer le réel
- Seulement après les points 1 à 5 et un verdict `VALIDÉ`. C'est vous qui changez `InpAutoriserReel`.
