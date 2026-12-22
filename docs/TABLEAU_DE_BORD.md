# Tableau de bord ScalpIA (pour le propriétaire)

*Mis à jour : 2026-12-22, vers 10:45 UTC.*

| Question | Réponse aujourd'hui |
|---|---|
| Où en est-on ? | **Fin de l'étape 1 sur 11** (le laboratoire de test). Une dernière relecture indépendante a fait 119 remarques sur les outils de mesure : 71 sont corrigées, les autres sont en cours de correction par quatre équipes. L'étape 2 (choix de l'indice) est préparée et répétée. |
| Indice choisi | Pas encore officiel. Répétition avec les outils corrigés : le **NAS100** a de loin le coût le plus faible par rapport à son mouvement (0,28), devant GER40 (0,39), US30 (0,45) et US500 (0,53). L'E35 est le plus cher (2,33). |
| Meilleur score (gain prudent par jour) | Pas encore de score officiel : les outils de mesure doivent d'abord être figés. |
| Trades par jour / win rate | Pas encore mesurés officiellement. |
| Verdict | Aucun. Le bot n'existe pas encore. |
| Prochaine étape | Fin des corrections, tous les pièges relancés, outils de mesure figés ; ensuite, classement officiel des 13 indices. |

## Ce qui est acquis
- **13 indices sur 14** ont de vrais ticks (10 sur plus de 6 ans, 3 depuis mars 2024). Le CA60 n'a aucune source publique de ticks : il ne peut pas être testé honnêtement.
- Deux sources de ticks indépendantes donnent les mêmes mouvements (contrôle réussi 20 fois sur 20).
- MetaTrader 5 est installé dans le laboratoire : le code se compile avec le vrai compilateur.
- Les outils de mesure sont relus par des relecteurs indépendants, puis chaque correction est attaquée par un autre relecteur qui ne l'a pas écrite. Exemples de ce qui a été fermé : gonfler le score en grossissant les ordres ; fabriquer un faux progrès en essayant vingt fois ; cacher un stop ; lire le futur ; garder une perte ouverte.
- Ces outils sont eux-mêmes testés par environ **250 pièges** (tricheries volontaires). Après la réunion des corrections, trois familles de pièges sur onze doivent être remises d'accord avec les outils corrigés : c'est en cours.
- Le levier est compté par indice : 20 sur les grands indices, 10 sur les autres (à confirmer sur votre compte).
- Les données depuis le 1ᵉʳ juin 2026 sont **scellées** : elles ne serviront qu'une fois, pour l'épreuve finale. Elles n'ont jamais été ouvertes.

## Ce qui n'est pas encore vérifié
- Le testeur de MT5 **avec de vrais ordres** refuse de démarrer sans compte, et je n'ai pas le droit de créer un compte. Cette vérification vous revient : `docs/A_FAIRE_PAR_MOI.md`, point 3.
- Les coûts simulés sont les spreads **annoncés** par Fusion Markets, pas encore mesurés sur votre compte (point 2 du même fichier).

## Ce qu'il faut savoir
- Je travaille dans le cloud, pas sur votre PC : votre MT5 IC Markets et `IABot_EURUSD` ne sont pas touchés.
- Chaque choix est noté dans `docs/DECISIONS.md` (76 décisions à ce jour).
- Le travail s'est arrêté du 19 au 22 décembre : la limite d'usage hebdomadaire du compte était atteinte. Il a repris tout seul à votre message « continue ».
- Ce que vous seul pouvez faire est listé dans `docs/A_FAIRE_PAR_MOI.md`.
