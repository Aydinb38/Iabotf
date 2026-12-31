# Grenioscope : conception

## Le besoin

Sur un vide-grenier, on a quelques secondes pour décider. L'appli répond à une seule question : **« combien je peux
revendre ça, et donc combien je peux le payer ? »**, pour n'importe quel type d'objet, depuis un téléphone.

## Ce que l'appli doit faire

1. **Photographier un objet** : le reconnaître, donner son prix de revente (bas, juste, haut) et un prix d'achat maximum.
2. **Scanner une table entière** : repérer plusieurs objets sur une seule photo et montrer lesquels valent le coup.
3. **Trancher** face au prix demandé : *Fonce*, *Négocie à X €* ou *Laisse*.
4. **Montrer ses preuves** : annonces et ventes trouvées, avec liens, et un niveau de confiance honnête.
5. **Marcher sans réseau** pour l'essentiel : une cote de référence consultable, page chargée.
6. **Suivre les achats** : payé, revendu, bénéfice, et seuil de déclaration des plateformes.
7. **Rédiger l'annonce** de revente.
8. **Prévenir** quand un objet est interdit à la vente, réglementé ou dangereux.

## Ce qu'elle ne doit pas faire

- Inventer un prix : sans preuve trouvée, l'appli dit « estimation rapide » et baisse sa confiance.
- Se faire passer pour une expertise : œuvre d'art, bijou, objet rare → elle renvoie vers un professionnel.
- Relancer Claude sans fin : chaque analyse a un nombre de tours limité.

## Le cœur : une boucle, pas une question unique

Une question unique à une IA donne une réponse plausible, pas une réponse vérifiée. L'analyse suit donc une boucle
(*loop engineering*) : **objectif → action → observation → ajustement**, avec des critères d'arrêt calculés par du code
et non par l'IA.

| Étape | Qui | Résultat |
|---|---|---|
| 1. Reconnaître | Claude, à partir de la photo | objet, état, indices visibles, confiance, première estimation |
| 2. Chercher le marché | Claude + recherche web | ventes conclues et annonces, avec liens |
| 3. Calculer | code (`coeur/prix.js`) | prix bas / juste / haut, sans les valeurs aberrantes |
| 4. Contrôler | code (`coeur/controles.js`) | contrôles réussis ou ratés |
| 5. Ajuster | code (`coeur/boucle.js`) | nouvelle recherche ciblée sur le contrôle raté, puis retour en 2 |

Arrêt : tous les contrôles passent, **ou** 3 recherches faites, **ou** un tour n'apporte rien de nouveau, **ou** l'utilisateur
arrête. Si l'objet n'est pas reconnu assez sûrement, l'appli demande une photo précise (dessous, étiquette, signature).

## Approches étudiées

| Approche | Pour | Contre | |
|---|---|---|---|
| Application native (stores) | intégration téléphone | comptes développeur, validation, des semaines | écartée |
| Site avec serveur et clé d'API | indépendant | il faut héberger, payer et protéger une clé | gardée en second |
| **Page web privée dans Claude** | utilisable tout de suite sur le téléphone, aucune clé, photo et recherche web incluses | il faut un compte Claude | **retenue** |

Le même code tourne des deux façons : `services/claude.js` parle soit à la page Claude, soit au petit serveur `serveur.mjs`.

## Données

- `donnees/*.json` : la cote de référence, une famille d'objets par fichier, avec sources. C'est le fichier à modifier.
- `app/data/cote.json` : la version assemblée (`npm run cote`).
- Le carnet de l'utilisateur reste privé : espace personnel de la page Claude, ou stockage du navigateur en version autonome.

## Règles de calcul

- Un prix **demandé** n'est pas un prix **obtenu** : une annonce compte moins qu'une vente conclue, et elle est ramenée vers le bas.
- Un prix **neuf** ne sert jamais de référence.
- L'état de l'objet corrige les comparaisons.
- Le prix d'achat maximum part du prix juste si la confiance est bonne, du prix bas si elle est faible.
