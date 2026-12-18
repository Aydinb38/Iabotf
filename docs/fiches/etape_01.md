# Fiche étape 1 — Préparer un laboratoire fiable

> Copie fidèle du §7, étape 1. Règles : `docs/REGLES.md`. Contexte : `docs/fiches/00_contexte.md`.

Relève pour chaque indice : point, valeur du tick, taille de contrat, lot minimum, marge, distances minimales, sessions, pause quotidienne, swaps, limites d'ordres. Récupère l'historique de ticks le plus long possible ; s'il est trop court, complète avec une source reconnue et les coûts mesurés chez Fusion. Contrôle les trous, les doublons et les erreurs d'heure.

Construis un moteur de recherche rapide sur ticks et vérifie trade par trade qu'il donne les mêmes résultats que le testeur MT5. Construis aussi un témoin au hasard : mêmes heures, mêmes sorties, mêmes frais, entrées tirées au sort. Construis enfin la machine à boucles du §5 et ses juges. Teste tes outils avec des pièges : des trades au hasard doivent être rejetés, une stratégie qui lit le futur doit être détectée.

Si MT5 reste inaccessible malgré tout, applique le §2 et marque clairement ce qui n'a pas été vérifié dans MT5.

## Rappels liés (autres sections)

- §3 : « Construis ce score en premier, teste-le, puis fige-le. »
- §5 : à la fin de l'étape 1, enregistrer l'empreinte SHA-256 des juges (score, portes, vérification finale) ; chaque porte la contrôle. Un juge se teste avant de servir (erreurs volontaires). `outils/boucle.py` compte tours, temps, progrès, échecs.
- §6 : découpage dans l'ordre du temps choisi et justifié **avant tout test** ; partie la plus récente scellée jusqu'à l'étape 10 ; le script de test refuse ses dates tant qu'elle est verrouillée. Tous les essais comptés automatiquement. Méthodes statistiques fixées à l'étape 1, relues par un sous-agent, puis figées.
