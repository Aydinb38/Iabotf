# Fiche étape 8 — L'optimisation globale

> Copie fidèle du §7, étape 8.

Des étapes parfaites une par une ne donnent pas toujours le meilleur ensemble. Réoptimise donc tout ensemble, avec les méthodes les plus efficaces, en réglant sur le passé et en jugeant sur la suite, en boucle.

C'est la boucle globale du §5. À chaque tour, repère ce qui coûte le plus au bot entier et attaque-le, avec régulièrement une idée qui bouscule la conception. Ici seulement, une expérience peut changer plusieurs réglages liés en même temps. Note dans `docs/TOURS.md` : trades par jour, trades gagnants par jour, win rate, gain par jour, part de journées gagnantes, perte maximale. Refais passer le challenger de l'étape 2. Cherche les zones où les réglages voisins gagnent aussi, jamais un pic isolé. Trouve la fréquence de réentraînement de l'IA qui rapporte le plus.

Continue jusqu'au plateau. Si une limite d'usage coupe le travail, enregistre l'état et reprends au même endroit.
