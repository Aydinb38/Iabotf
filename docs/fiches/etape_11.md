# Fiche étape 11 — La livraison

> Copie fidèle du §7, étape 11.

```
livraison/ScalpIA_v1.0.zip
├── ScalpIA.mq5            le fichier à compiler, tout est dedans
├── ScalpIA.ex5            le même, déjà compilé
├── LISEZ-MOI.md           installation pas à pas pour débutant : compiler, installer, vérifier, VPS
├── VERDICT.md             verdict, chiffres, risques, quand arrêter le bot
├── SURVEILLANCE.md        suivi en démo et réentraînement de l'IA
├── reentrainer/           l'outil qui réentraîne l'IA et produit un nouveau .mq5
└── preuves/               classement des indices, étapes, tours, épreuves anti-bug, rapports MT5, trades
```

Le panneau sur le graphique affiche : état du bot, trades du jour, trades gagnants, win rate, gain du jour, confiance de l'IA sur le dernier signal, raison si le bot attend.

`outils/verifier_livraison.py` renvoie 0 seulement si toutes les portes sont passées, toutes les épreuves anti-bug sont réussies avec leur preuve, les données scellées ont servi une seule fois, le verdict vient du calcul et le zip est complet. Si les seuls points manquants sont des actions que moi seul peux faire, il affiche « LIVRAISON PARTIELLE », les liste et renvoie aussi 0 ; le verdict est alors `NON VALIDÉ`.

**La dernière épreuve se joue en direct.** Après la livraison, je laisse le bot tourner en démo pendant au moins une semaine complète de cotation, ouvertures et fermetures comprises. Écris `outils/analyser_demo.py` : quand je reviens, il lit les journaux, cherche la moindre erreur et compare l'exécution réelle aux tests. Corrige alors les bugs trouvés sans toucher à la stratégie, relance toutes les épreuves et livre la version 1.1. D'ici là, présente le bot comme « testé, démo en direct à faire ».

**La boucle de vie.** Un marché change, donc le bot doit rester à jour. À la fréquence trouvée à l'étape 8, `reentrainer/` récupère les nouvelles données, entraîne un challenger, le compare au bot en place sur des données que ni l'un ni l'autre n'a apprises, et ne propose de le remplacer que s'il fait mieux. Une seule commande suffit. Le bot ne se modifie jamais tout seul pendant qu'il trade : chaque nouvelle version repasse les épreuves anti-bug.

**Message final, en français simple :** le verdict ; l'indice choisi et le classement de tous les autres ; trades par jour, trades gagnants par jour, win rate, win rate d'équilibre, part de journées gagnantes ; gain par jour attendu et prudent en dollars avec mon capital ; perte maximale à prévoir et probabilité de ruine ; ce que l'IA apporte par rapport au bot sans IA ; les idées qui ont le plus amélioré le bot, tour après tour ; le résultat de chaque épreuve anti-bug ; tes décisions les plus importantes ; les pistes encore ouvertes ; ce qu'il me reste à faire ; le chemin du zip ; la durée de démo que tu recommandes avant tout argent réel. Rappelle que les résultats passés ne garantissent rien.
