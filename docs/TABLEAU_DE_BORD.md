# Tableau de bord ScalpIA (pour le propriétaire)

*Mis à jour : 2026-12-19, vers 05:40 UTC.*

| Question | Réponse aujourd'hui |
|---|---|
| Où en est-on ? | **Fin de l'étape 1 sur 11** (le laboratoire de test). L'étape 2 (choix de l'indice) est préparée. |
| Indice choisi | Pas encore officiel. Premier relevé, à refaire avec les outils corrigés : le **NAS100** a de loin le coût le plus faible par rapport à son mouvement ; GER40, US30 et US500 suivent. |
| Meilleur score (gain prudent par jour) | Pas encore de score officiel : les outils de mesure doivent d'abord être figés. |
| Trades par jour / win rate | Pas encore mesurés officiellement. |
| Verdict | Aucun. Le bot n'existe pas encore. |
| Prochaine étape | Dernière relecture indépendante des outils de mesure, puis ils sont figés ; ensuite, classement des 13 indices. |

## Ce qui est acquis
- **13 indices sur 14** ont de vrais ticks (10 sur plus de 6 ans, 3 sur 21 mois). Le CA60 n'a aucune source publique de ticks : il ne peut pas être testé honnêtement.
- Deux sources de ticks indépendantes donnent les mêmes mouvements (contrôle réussi 20 fois sur 20).
- MetaTrader 5 est installé dans le laboratoire : le code se compile avec le vrai compilateur. Les règles de mon moteur de test, réécrites en MQL5 et exécutées dans MT5, donnent **exactement** les mêmes 300 000 trades que le moteur du laboratoire.
- Les outils de mesure ont été relus par des relecteurs indépendants : **45 défauts trouvés, tous corrigés**. Exemples : le score ne peut plus être gonflé en grossissant les ordres ; vingt essais de suite ne peuvent plus fabriquer un faux progrès ; un bot qui achète toujours dans un marché qui monte n'est plus compté comme « meilleur que le hasard ».
- Ces outils sont eux-mêmes testés par **121 pièges** (tricheries volontaires : martingale, stop caché, lecture du futur, trades au hasard…) : tous sont attrapés.
- Les 6,5 derniers mois de données (à partir du 1ᵉʳ juin 2026) sont **scellés** : ils ne serviront qu'une fois, pour l'épreuve finale.

## Ce qui n'est pas encore vérifié
- Le testeur de MT5 **avec de vrais ordres** refuse de démarrer sans compte, et je n'ai pas le droit de créer un compte. Cette vérification vous revient : `docs/A_FAIRE_PAR_MOI.md`, point 3.
- Les coûts simulés sont les spreads **annoncés** par Fusion Markets, pas encore mesurés sur votre compte (point 2 du même fichier).

## Ce qu'il faut savoir
- Je travaille dans le cloud, pas sur votre PC : votre MT5 IC Markets et `IABot_EURUSD` ne sont pas touchés.
- Chaque choix est noté dans `docs/DECISIONS.md` (51 décisions à ce jour).
- Ce que vous seul pouvez faire est listé dans `docs/A_FAIRE_PAR_MOI.md`.
