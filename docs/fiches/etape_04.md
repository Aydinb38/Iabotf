# Fiche étape 4 — L'IA qui choisit les trades gagnants

> Copie fidèle du §7, étape 4.

L'IA examine chaque occasion et estime sa probabilité de gagner, frais compris. C'est le principal levier pour faire monter le win rate.

- **Compare plusieurs familles de modèles** : arbres boostés, réseaux de neurones de tailles variées, modèles de séquences, ensembles de modèles. Compare aussi deux approches : l'IA filtre des signaux existants, ou l'IA trouve elle-même les entrées.
- **Donne-lui un contexte riche** : mouvement et volatilité récents, position par rapport aux niveaux importants, heure, régime, spread du moment, vitesse des ticks, autres indices, résultats récents du signal. Uniquement des informations connues au moment de la décision.
- **Apprends-lui le bon objectif** : le résultat réel du trade avec son stop, son objectif et ses frais, pas la simple direction de la prochaine bougie.
- **Valide sans fuite** : ordre du temps respecté, périodes d'isolement entre entraînement et test, normalisation apprise sur l'entraînement seul.
- **Vérifie ses probabilités** : quand elle annonce une certaine chance de gagner, la réalité doit suivre.
- **Étudie ses erreurs** : regroupe les trades perdants, comprends ce qu'ils ont en commun, apprends-lui à les éviter. Fais de même avec les **journées perdantes** : signes avant-coureurs, heure où la journée bascule, meilleure réaction du bot.
- **Fais-la travailler par contexte** : compare un modèle unique, un modèle par type de marché (calme, tendance, nerveux) et un vote entre plusieurs modèles.
- **Règle le seuil de décision** pour maximiser le score : trop strict, le bot rate des gains ; trop souple, il prend de mauvais trades.

L'IA doit battre nettement le même bot sans IA. Sinon, change d'approche jusqu'à trouver où elle apporte un vrai gain, et dis-moi honnêtement ce que tu constates. Le bot fonctionne seul dans MT5, sans appel à un service extérieur.
