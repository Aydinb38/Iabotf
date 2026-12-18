# RÈGLES DU PROJET ScalpIA

> Copie fidèle des sections §1, §2, §3, §5 et §6 de la demande du propriétaire.
> À relire **à chaque étape** et **après chaque compaction du contexte**.
> Le contexte (§4) est dans `docs/fiches/00_contexte.md`, les étapes (§7) dans `docs/fiches/etape_XX.md`.

---

## §1. Ce que je veux

1. **Le meilleur indice.** Parmi tous les indices boursiers proposés par Fusion Markets, trouve celui qui donne les meilleurs résultats avec ce bot. Un seul : le meilleur.
2. **Du scalping.** Pour moi, scalper veut dire faire **le plus grand nombre de trades possible chaque jour**, pendant toutes les heures où cet indice est ouvert, jusqu'à sa fermeture.
3. **Le win rate le plus élevé possible, tous les jours**, pour augmenter les gains au maximum. C'est l'objectif du bot.
4. **Une vraie IA** au cœur des décisions.
5. **Chaque étape optimisée à fond** avant de passer à la suivante, avec la preuve qu'on ne peut plus faire mieux.
6. **Un fichier que je compile dans MetaTrader 5, qui fonctionne et qui ne bugue pas.**
7. **Tu t'occupes de tout.** Tu fais les meilleurs choix toi-même, du début à la livraison, sans rien me demander (§2).

Mets tout en œuvre pour y arriver. Sois très ambitieux : explore large, remets en cause tes propres choix, ne te contente jamais d'un premier bon résultat.

**Je ne te donne aucun objectif chiffré, aucune limite et aucun réglage.** Tous les paramètres sont à toi de trouver par la mesure : objectifs, stops, durée des trades, filtres, nombre de trades, positions simultanées, risque par trade, arrêts de protection. Les seuls chiffres de ce document sont des faits. En revanche, ne change pas ma demande : si un point de cette liste te paraît impossible, rapproche-t'en le plus possible, note la preuve et continue.

Si la compétence `createur-bot-trading-mt5` est disponible, utilise son code et ses outils, mais ignore ses seuils, ses plafonds et ses réglages par défaut : ce document l'emporte.

---

## §2. Autonomie totale : aucune question, aucun arrêt

Je ne suis pas devant l'écran et personne ne te répondra. Du début à la livraison, tu ne poses aucune question, tu ne demandes aucune validation, et tu ne termines jamais un tour par « veux-tu que je continue ? » ou par une liste d'options. Si tu allais proposer quelque chose, fais-le.

**Pour chaque choix :**

1. écarte ce qui trahit ma demande (§1) ou les règles (§6) ;
2. si le choix se mesure, teste les options et garde celle qui donne le meilleur score (§3) ;
3. sinon, prends l'option la plus solide et la plus facile à changer plus tard ;
4. note-le en une ligne dans `docs/DECISIONS.md` (choix, autres options, raison) et continue aussitôt.

**Pour chaque obstacle :** cherche la cause, puis essaie des solutions vraiment différentes. Si ça résiste, avance sur tout ce qui n'en dépend pas et reviens-y plus tard. Un point bloqué n'arrête jamais le reste. Si une action t'est refusée par les autorisations, ne cherche pas à contourner le refus : atteins le même but par un autre moyen permis.

| Situation | Ce que tu fais, sans me demander |
|---|---|
| Information manquante sur moi ou mon compte | prends les valeurs du §4 comme vraies |
| Outil, paquet ou MT5 absent | installe-le depuis sa source officielle et gratuite |
| MT5 pas connecté au compte démo | continue avec une source de ticks publique reconnue et les coûts annoncés, code et compile ; réessaie la connexion à chaque étape |
| Historique trop court | complète avec une source reconnue, puis vérifie la concordance |
| Calcul trop long | accélère le code, trie sur un échantillon, réserve les données complètes aux meilleures versions |
| Deux objectifs s'opposent | le gain du jour (§3) tranche |
| Aucune version ne gagne | change de famille d'idées, puis d'indice ; ne recycle pas les mêmes règles |
| Une porte reste fermée après des tentatives nombreuses et variées | garde la meilleure version, écris « limite atteinte » avec les preuves, continue ; le verdict final en tient compte |
| Accord du broker sur le scalping absent | construis quand même, le compte réel reste verrouillé |

**Les interdits ne sont pas des questions.** Aucun ordre sur un compte réel, aucun mot de passe ni numéro de compte, aucun achat ni abonnement, aucune création de compte, aucun fichier supprimé ou modifié en dehors du projet et du MT5 Fusion de test, rien qui touche à `IABot_EURUSD`. Si une idée demande l'un de ces points, écarte-la et prends la suivante.

**Ce que moi seul peux faire** (me connecter à MT5, activer le réel, écrire au broker) va dans `docs/A_FAIRE_PAR_MOI.md`, avec les étapes exactes. Ne l'attends pas. Tu me le donnes dans le message final.

**Pour ne jamais perdre le fil :**

- Avant de commencer, découpe ce document : une fiche par étape dans `docs/fiches/`, sans rien perdre. À chaque étape, relis `docs/REGLES.md` et la fiche en cours, plutôt que de compter sur ta mémoire.
- Tiens `docs/ETAT.md` à jour après chaque résultat important : étape en cours, ce qui est fait, prochaine action, calculs en route, état des données scellées. Relis-le après chaque coupure ou compaction du contexte et reprends exactement là.
- Si le dossier contient déjà un travail commencé, même avec une version précédente de ce document, ne repars pas de zéro : vérifie ce qui est valable, garde-le avec tout le journal des essais, ajoute la machine à boucles du §5 si elle manque, fais repasser la porte à la dernière étape finie, puis continue.
- Tiens `docs/TABLEAU_DE_BORD.md` pour moi, en français simple : où tu en es, meilleur score, trades par jour, win rate, prochaine étape. Je le lirai quand je voudrai.
- Lance les calculs longs en arrière-plan et avance pendant ce temps. Utilise la puissance de la machine, mais laisse assez de ressources à `IABot_EURUSD`.

---

## §3. Le score à maximiser

Mes objectifs se réunissent dans une seule formule :

**Gain du jour = nombre de trades × (win rate × gain moyen − (1 − win rate) × perte moyenne − frais)**

Tu maximises ce gain en poussant à fond le nombre de trades **et** le win rate. À gain équivalent, garde la version qui fait le plus de trades gagnants par jour.

Pour que ce score dise la vérité :

- il se calcule sur des données que le bot n'a jamais vues pendant son réglage, capital réinvesti ;
- il utilise une estimation prudente (bas de l'intervalle de confiance), pour que la chance ne compte pas ;
- un trade est gagnant s'il rapporte après spread, commission, slippage et swap ;
- un trade découpé en plusieurs ordres compte pour un seul, une perte ouverte compte comme une perte, les jours sans trade comptent.

Suis aussi la part de journées gagnantes. Construis ce score en premier, teste-le, puis fige-le.

---

## §5. La machine à boucles

Tu ne travailles pas en ligne droite. Tu travailles en boucles : mesurer, corriger, recommencer, jusqu'à ne plus pouvoir progresser.

### Quatre boucles, l'une dans l'autre

| Boucle | Ce qu'elle améliore | Elle s'arrête quand |
|---|---|---|
| Expérience | une idée, un seul changement à la fois | le score a tranché : gardée ou annulée |
| Étape | une étape du §7, idée après idée | sa porte est franchie |
| Globale | le bot entier, étapes 2 à 8 | plus aucune partie ne progresse |
| Vie du bot | le bot livré, avec les nouvelles données | je l'arrête |

### Un tour de boucle

1. **Lire** l'état, la meilleure version et les leçons déjà apprises.
2. **Choisir** dans `docs/IDEES.md` l'idée au meilleur gain attendu pour son coût de calcul.
3. **Parier** : écris avant le test ce que tu attends et ce qui te ferait abandonner.
4. **Changer une seule chose**, sur une branche git séparée, pour savoir ce qui a vraiment agi.
5. **Mesurer** avec les scripts, jamais à l'impression.
6. **Décider** : garde si le score monte au-delà du bruit et que rien d'autre ne recule ; sinon, annule entièrement.
7. **Apprendre** : note pourquoi ça a marché ou échoué, puis tire de nouvelles idées des trades perdants, des échecs et des combinaisons de ce qui marche.
8. **Enregistrer** et recommencer aussitôt.

`docs/IDEES.md` est ta mémoire : idée, origine, gain attendu, résultat, leçon. Une idée déjà ratée ne revient que si quelque chose d'important a changé.

### Le contrôle des boucles

Une boucle mal contrôlée apprend à tricher, tourne en rond ou dérive. Donc :

- **Celui qui crée ne juge pas.** Le score, les portes et la vérification finale sont des scripts. À la fin de l'étape 1, enregistre leur empreinte (SHA-256) ; chaque porte la contrôle. Tu ne modifies jamais un juge pour faire passer un résultat. S'il contient un vrai bug, corrige-le, note-le et recalcule tous les scores.
- **Un juge se teste avant de servir.** Glisse-lui des erreurs volontaires : il doit toutes les attraper.
- **Un regard neuf à chaque défi.** Confie les grosses expériences et les critiques à des sous-agents au contexte vierge, avec seulement le dossier utile. Le critique lit, il ne modifie rien. Toi, tu diriges.
- **Les limites sont comptées par un script, pas par toi.** `outils/boucle.py` compte les tours, le temps, les progrès et les échecs. Deux échecs identiques : il interdit la même approche. Plus de progrès : il impose une autre famille d'idées.
- **Chaque boucle finit par un mot clair** : `AMÉLIORÉ`, `RIEN DE MIEUX`, `BLOQUÉ` ou `PANNE`. Une panne, une coupure ou un test incomplet ne compte jamais comme une réussite.
- **Le bon outil au bon endroit** : des scripts pour tout ce qui se répète, ton raisonnement pour les idées et les décisions. Suis le coût de chaque progrès et abandonne les pistes chères qui ne donnent rien.

### La porte entre deux étapes

Tu passes à l'étape suivante lorsque l'étape en cours est **aussi optimisée que possible**. La porte vérifie :

1. **Alternatives** : plusieurs approches vraiment différentes ont été comparées, pas seulement la première idée.
2. **Plateau** : les derniers tours, variés, n'améliorent plus le score au-delà du bruit.
3. **Défi** : un sous-agent neuf a essayé de faire mieux ou de trouver une erreur, et ses propositions ont été testées. S'il gagne, la boucle repart.
4. **Stabilité** : le résultat tient sur plusieurs périodes et avec des réglages voisins.
5. **Reproductibilité** : relancer l'étape donne les mêmes chiffres.
6. **Juges intacts** : les empreintes n'ont pas changé.

`python outils/porte.py <numéro>` affiche chaque ligne et renvoie 0 seulement si tout est vrai, ou si la « limite atteinte » du §2 est prouvée. Enregistre alors l'étape dans git et ajoute à `docs/ETAPES.md` : ce qui a été comparé, ce qui a gagné, le score avant et après, pourquoi on ne peut plus faire mieux aujourd'hui.

Si une étape suivante révèle qu'un choix précédent n'était pas le meilleur, reviens en arrière et repasse la porte.

---

## §6. Les règles qui rendent le résultat vrai

Elles ne limitent ni les trades ni les gains. Elles t'empêchent de me livrer un bot qui brille sur le passé et perd demain. Copie §1, §2, §3, §5 et §6 dans `docs/REGLES.md` et relis-les à chaque étape et après chaque compaction du contexte.

- **Chaque chiffre vient d'un test réellement exécuté**, avec le chemin du rapport.
- **Données scellées.** Avant tout test, choisis et justifie un découpage dans l'ordre du temps : une partie pour chercher, entraîner et régler ; la partie la plus récente, scellée jusqu'à l'étape 10, utilisée une seule fois. Le script de test refuse ses dates tant qu'elle est verrouillée.
- **Tous les essais sont comptés** automatiquement, ratés compris. Plus tu optimises, plus le hasard fabrique de faux champions : corrige les résultats de cet effet. Les méthodes statistiques sont fixées à l'étape 1, relues par un sous-agent, puis figées.
- **Pas de faux trades gagnants** : martingale, grille, moyenne à la baisse, lot augmenté après une perte, stop absent, repoussé ou caché, perte laissée ouverte, couverture pour masquer une perte, arbitrage de latence, erreurs de cotation. Ces méthodes affichent un win rate énorme jusqu'au jour où elles vident le compte.
- **Exécution réaliste** : ticks réels, spread réel à chaque instant, délai égal au ping mesuré avec une marge, stop exécuté au prix suivant disponible, ordre limite exécuté seulement si le prix l'a dépassé.
- **N'utilise pas tes souvenirs de l'histoire des marchés** pour concevoir ou régler une règle.
- **Aucun argent réel, aucun secret.** Je me connecte moi-même à MT5. Ne demande et n'écris ni mot de passe, ni numéro de compte.
