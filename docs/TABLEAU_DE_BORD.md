# Tableau de bord ScalpIA (pour le propriétaire)

*Mis à jour : 2026-12-18, 22:10 UTC.*

| Question | Réponse aujourd'hui |
|---|---|
| Où en est-on ? | **Fin de l'étape 1 sur 11** (laboratoire). L'étape 2 (choix de l'indice) est déjà préparée et tourne en avance. |
| Indice choisi | Pas encore officiel. Premier relevé : le **NAS100** a de loin le coût le plus faible par rapport à son mouvement ; GER40, US30 et US500 suivent. |
| Meilleur score (gain prudent par jour) | Pas encore de score officiel (les juges ne sont pas encore figés). |
| Trades par jour / win rate | Pas encore mesurés officiellement. |
| Verdict | Aucun. Le bot n'existe pas encore. |
| Prochaine étape | Corriger les défauts trouvés par la relecture des juges, figer les juges, passer la porte 1, puis classer les 13 indices. |

## Ce qui est acquis
- **13 indices sur 14** ont de vrais ticks (10 sur plus de 6 ans, 3 sur 21 mois). Le CA60 n'a aucune source publique de ticks : il ne peut pas être testé honnêtement.
- Deux sources de ticks indépendantes donnent les mêmes mouvements (contrôle réussi 20 fois sur 20).
- MetaTrader 5 est installé dans le laboratoire : le code se compile avec le vrai compilateur. Les règles du moteur de test, réécrites en MQL5 et exécutées dans MT5, donnent **exactement** les mêmes 264 000 trades que le moteur du laboratoire.
- Les 6,5 derniers mois de données (à partir du 1ᵉʳ juin 2026) sont **scellés** : ils ne serviront qu'une fois, pour l'épreuve finale.

## Ce qui n'est pas encore vérifié
- Le testeur de MT5 **avec de vrais ordres** refuse de démarrer sans compte, et je n'ai pas le droit de créer un compte. Cette vérification est décrite dans `docs/A_FAIRE_PAR_MOI.md`.
- Les coûts simulés sont les spreads **annoncés** par Fusion Markets, pas encore mesurés sur votre compte.

## Ce qu'il faut savoir
- Je travaille dans le cloud, pas sur votre PC : votre MT5 IC Markets et `IABot_EURUSD` ne sont pas touchés.
- Un relecteur indépendant a trouvé des défauts dans mes outils de mesure (aucun n'embellit fortement les résultats, mais ils doivent être corrigés avant de figer les juges). Détail : `rapports/etape1/relecture/`.
- Ce que vous seul pouvez faire est listé dans `docs/A_FAIRE_PAR_MOI.md`.
