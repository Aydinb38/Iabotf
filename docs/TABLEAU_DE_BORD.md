# Tableau de bord ScalpIA (pour le propriétaire)

*Mis à jour : 2026-12-22, vers 15:16 UTC.*

| Question | Réponse aujourd'hui |
|---|---|
| Où en est-on ? | **Fin de l'étape 1 sur 11** (le laboratoire de test). Une dernière relecture indépendante a fait 119 remarques sur les outils de mesure. Quatre équipes de correction ont fini et leur travail est réuni, dont celle des « portes » (les contrôles de fin d'étape) ; chacune a été attaquée par un relecteur qui n'avait pas écrit le code, et les défauts qu'il a trouvés sont corrigés (13 pour les portes, dont deux graves). Une équipe travaille encore sur les restes des outils de mesure ; une dernière passe et un contrôle final des 119 remarques suivront, puis les outils seront figés. En parallèle, quatre préparations avancent : le banc de l'étape 2, la recherche d'idées de l'étape 3, le socle de calcul commun au laboratoire et au robot, et l'étude des réseaux de neurones que le robot peut embarquer. |
| Indice choisi | Pas encore officiel. Répétition avec les outils corrigés : le **NAS100** a de loin le coût le plus faible par rapport à son mouvement (0,28), devant GER40 (0,39), US30 (0,45) et US500 (0,53). L'E35 est le plus cher (2,33). |
| Meilleur score (gain prudent par jour) | Pas encore de score officiel : les outils de mesure doivent d'abord être figés. |
| Trades par jour / win rate | Pas encore mesurés officiellement. |
| Verdict | Aucun. Le bot n'existe pas encore. |
| Prochaine étape | Fin des corrections, tous les pièges relancés, contrôle final des 119 remarques, outils de mesure figés ; ensuite, classement officiel des 13 indices. |

## Ce qui est acquis
- **13 indices sur 14** ont de vrais ticks (10 sur plus de 6 ans, 3 depuis mars 2024). Le CA60 n'a aucune source publique de ticks : il ne peut pas être testé honnêtement.
- Deux sources de ticks indépendantes donnent les mêmes mouvements (contrôle réussi 20 fois sur 20).
- MetaTrader 5 est installé dans le laboratoire : le code se compile avec le vrai compilateur.
- Les outils de mesure sont relus par des relecteurs indépendants, puis chaque correction est attaquée par un autre relecteur qui ne l'a pas écrite. Exemples de ce qui a été fermé : gonfler le score en grossissant les ordres ; fabriquer un faux progrès en essayant vingt fois ; cacher un stop ; lire le futur ; garder une perte ouverte.
- Ces outils sont eux-mêmes testés par environ **300 pièges** (tricheries volontaires). Toute la batterie sera relancée d'un seul tenant sur le code final, juste avant de figer les outils.
- Un progrès n'est gardé que s'il dépasse ce que le hasard peut fabriquer : plus j'essaie de variantes dans une étape, plus la barre monte. Une idée déjà essayée à une étape précédente ne peut pas revenir comme une idée neuve.
- La recherche d'idées de l'étape 3 a fini une première passe : **219 idées** d'occasions gardées, tirées de 1 786 pages et études réellement lues, chaque citation rouverte par un vérificateur. Ce qu'elle dit sans fard : aucune source ne montre un scalping fréquent sur CFD d'indice qui gagne après frais sur des données jamais vues ; la taille d'un mouvement se prévoit, son sens très peu ; les occasions se serrent sur le matin et l'après-midi des États-Unis. La recherche continue jusqu'à ce que de nouvelles sources n'apportent plus rien.
- **Le modèle d'IA pourra être mis dans le fichier du robot sans rien perdre** : essai fait dans le vrai MetaTrader 5, 8 modèles, 240 000 calculs chacun, résultats identiques au dernier chiffre près entre le laboratoire et MT5. Limite : essayé sur une seule machine, et les prix de votre courtier ne sont pas encore comparés à ceux du laboratoire.
- Les essais faits pendant les répétitions (40 384) sont comptés comme les autres : la barre à passer en tient compte.
- Le levier est compté par indice : 20 sur les grands indices, 10 sur les autres (à confirmer sur votre compte).
- Les données depuis le 1ᵉʳ juin 2026 sont **scellées** : elles ne serviront qu'une fois, pour l'épreuve finale. Elles n'ont jamais été ouvertes.

## Ce qui n'est pas encore vérifié
- Le testeur de MT5 **avec de vrais ordres** refuse de démarrer sans compte, et je n'ai pas le droit de créer un compte. Cette vérification vous revient : `docs/A_FAIRE_PAR_MOI.md`, point 3.
- Les coûts simulés sont les spreads **annoncés** par Fusion Markets, pas encore mesurés sur votre compte (point 2 du même fichier).

## Ce qu'il faut savoir
- Je travaille dans le cloud, pas sur votre PC : votre MT5 IC Markets et `IABot_EURUSD` ne sont pas touchés.
- Chaque choix est noté dans `docs/DECISIONS.md` (107 décisions à ce jour).
- Le travail s'est arrêté du 19 au 22 décembre : la limite d'usage hebdomadaire du compte était atteinte. Il a repris tout seul à votre message « continue ».
- Règle appliquée à chaque fin d'étape : si, après des essais nombreux et variés, aucun bot ne bat le hasard, je l'écris (« limite atteinte », avec les preuves), je garde la meilleure version et je continue, comme vous l'avez demandé. Le verdict final le dira en tête. En revanche, un chiffre faux (lecture du futur, résultat qui ne se refait pas) bloque toujours.
- Ce que vous seul pouvez faire est listé dans `docs/A_FAIRE_PAR_MOI.md`.
