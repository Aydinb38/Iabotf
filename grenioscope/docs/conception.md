# Grenioscope : conception

## Le besoin

Sur un vide-grenier, on a quelques secondes pour décider. L'appli répond à une seule question : **« combien je peux
revendre ça, et donc combien je peux le payer ? »**, pour n'importe quel type d'objet, depuis un téléphone.

## Ce que l'appli doit faire

1. **Photographier un objet** : le reconnaître, donner son prix de revente (bas, juste, haut) et un prix d'achat maximum.
2. **Scanner une table entière** : repérer plusieurs objets sur une seule photo et montrer lesquels valent le coup.
3. **Trancher** face au prix demandé : *Fonce*, *Vérifie d'abord*, *Négocie* sans dépasser X €, ou *Laisse*. Un prix écrit sur une étiquette est lu sur la photo.
4. **Montrer ses preuves** : annonces et ventes trouvées, avec liens, et un niveau de confiance honnête.
5. **Marcher sans réseau** pour l'essentiel : une cote de référence consultable, page chargée.
6. **Suivre les achats** : payé, revendu, bénéfice, et seuil de déclaration des plateformes.
7. **Rédiger l'annonce** de revente.
8. **Prévenir** quand un objet est interdit à la vente, souvent copié, réglementé ou dangereux, et quand un site le refuse.

## Ce qu'elle ne doit pas faire

- Inventer un prix : sans preuve trouvée, l'appli dit « première estimation » et baisse sa confiance.
- Affirmer une marque sans preuve : une supposition reste une « piste », jamais écrite dans le nom de l'objet ni dans l'annonce.
- Se faire passer pour une expertise : œuvre d'art, bijou, objet rare → elle renvoie vers un professionnel.
- Relancer Claude sans fin : chaque analyse a un nombre de tours limité.

## Le cœur : une boucle, pas une question unique

Une question unique à une IA donne une réponse plausible, pas une réponse vérifiée. L'analyse suit donc une boucle
(*loop engineering*) : **objectif → action → observation → ajustement**, avec des critères d'arrêt calculés par du code
et non par l'IA.

| Étape | Qui | Résultat |
|---|---|---|
| 1. Reconnaître | Claude, à partir de la photo | objet, état, indices visibles, confiance, première estimation, ligne de la cote qui convient |
| 2. Chercher le marché | Claude + recherche web | ventes conclues et annonces, avec liens |
| 3. Calculer | code (`coeur/prix.js`) | prix bas / juste / haut, sans les valeurs aberrantes ni les prix écartés |
| 4. Contrôler | code (`coeur/controles.js`) | contrôles réussis ou ratés |
| 5. Ajuster | code (`coeur/boucle.js`) | nouvelle recherche ciblée sur le contrôle raté, puis retour en 2 |

Arrêt : tous les contrôles passent, **ou** 3 recherches faites, **ou** un tour n'apporte rien de nouveau, **ou** la recherche web
est en panne, **ou** l'utilisateur arrête. Pour un objet à quelques euros et bien reconnu, aucune recherche n'est lancée d'office. Si l'objet n'est pas reconnu assez sûrement, l'appli demande une photo précise (dessous, étiquette, signature).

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

## Le carnet : le dernier geste gagne

On note un achat sur le téléphone, on le corrige le soir sur l'ordinateur, parfois sans réseau. Une seule règle : **valeur par valeur
(prix payé, prix de vente, note…), le dernier geste de la personne gagne**, quel que soit l'appareil ou l'onglet.

- Chaque valeur porte l'heure du geste qui l'a écrite (`coeur/versions.js`). Corriger une note sur un appareil n'efface donc pas le
  prix noté sur l'autre.
- Un geste est noté dans le navigateur avant de partir vers le compte, et n'en sort qu'une fois reçu (`services/compte.js`). Sans
  réseau, ou si la page se ferme trop tôt, rien n'est perdu : l'appli dit ce qui attend encore et réessaie d'elle-même.
- Un objet retiré laisse une trace, l'heure du retrait. Un geste plus ancien, resté sur un autre appareil, ne le fait pas revenir. Un
  geste plus récent, si.
- Un prix recalculé tout seul n'est pas un geste : il ne ramène jamais un objet retiré.

En version autonome, le carnet reste dans le navigateur (`services/stockage.js`).

## Règles de calcul

**Deux avis indépendants avant toute recherche.** Claude reçoit le nom des fiches de la cote, jamais leurs prix : son estimation est
donc un vrai deuxième avis. L'appli mélange les deux. La cote compte pour 15 % si sa fiche est sûre (A), 10 % si elle l'est moins (B),
5 % si elle n'a pas de source (C) : une fiche est générale, alors que Claude voit la version et l'état. Ces parts ont été réglées sur
des photos (mesures dans [LOOP.md](../LOOP.md)). Si peu, à quoi sert la cote ? À donner un prix sans Claude, à repérer une erreur, et à
dire les pièges. L'appli montre toujours les deux avis. S'ils vont du simple au double, elle le signale et baisse sa confiance.

**Les prix trouvés sur le web**
- Un prix **demandé** n'est pas un prix **obtenu** : une annonce compte moins qu'une vente conclue, et elle est ramenée vers le bas.
- Un prix **neuf** ne sert jamais de référence. Il plafonne seulement les objets courants, encore vendus en magasin.
- Une vente **à l'étranger** compte moins, sauf dans les pays voisins qui utilisent les mêmes sites.
- L'état de l'objet corrige les comparaisons.
- Un prix qui se révèle être celui d'un autre objet est **écarté**, et il reste visible avec les autres.

**Les lots.** Chaque fiche dit combien de pièces couvre son prix. Trois verres d'une fiche « lot de 6 » valent la moitié. Le prix d'un
ensemble qui ne se compte pas (un service complet, un vrac) n'est jamais multiplié.

**L'achat et la revente**
- Le prix d'achat maximum part du prix juste si la confiance est bonne, du prix bas si elle est faible.
- Un site qui refuse l'objet (Vinted et les couteaux, par exemple) n'est jamais conseillé : l'appli le dit.
- Quatre niveaux d'alerte : *interdit*, *copie*, *règle*, *sécurité*. Seul *interdit* fait refuser l'achat : une marque souvent copiée
  ou une vente encadrée demandent un contrôle, pas un refus.
