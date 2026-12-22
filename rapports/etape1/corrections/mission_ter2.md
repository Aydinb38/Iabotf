# Mission « ter2 » — une liste déjà inscrite à une étape antérieure garde le compte de son étape (D078)

Équipe : un correcteur, un contre-vérificateur au contexte neuf (lecture seule), un réparateur.
Espace : `/tmp/claude-0/s/414212951476/scratchpad/wt/ter2`, branche `corr/ter2`. Aucun calcul lourd, aucune donnée de marché, pas de verrou.

## Pourquoi

Le contre-vérificateur de l'équipe « ter » a montré (défaut V8, `rapports/etape1/corrections/ter.md`) que les suivantes d'un banc de
bruit d'une étape, présentées à l'étape suivante contre le même champion, passent pour des idées neuves : 7, 17 et 25 étapes sur 60
couronnent une suivante d'un banc de 50, 200 et 1 000 variantes, parce que le nombre de variantes repart à zéro au changement d'étape.

Décision D078 (`docs/DECISIONS.md`) : le compte reste **par étape** (un compte cumulé rendrait presque tout progrès moyen invisible),
mais **une liste déjà inscrite au compteur à une étape antérieure garde le compte de son étape d'origine** quand elle est représentée.

## Fichiers

- `outils/essais.py` (le cœur du travail : `_inscrire_comparaison`, et une petite fonction de reconnaissance).
- `outils/boucle.py` et `outils/comparer.py` : seulement si c'est nécessaire pour transmettre le Sharpe et le nombre de journées
  du candidat, ou pour partager la reconnaissance qui existe déjà dans `boucle._reculs_annonces` (fonction `la_meme`).
- `outils/tests_pieges.py` : un piège nouveau dans la famille B (numéro suivant libre), et rien d'autre.
- Rapport : `rapports/etape1/corrections/ter2.md`.
- Ne touche à aucun autre juge. `outils/temoin.py`, `outils/porte.py`, `labo/` appartiennent à d'autres équipes : ce qui les
  concerne va dans la section « À faire ailleurs » du rapport.

## Le point unique

1. **Reconnaître** qu'une liste candidate a déjà été inscrite à une étape antérieure (numéro d'étape strictement plus petit que
   celui de la comparaison) :
   - même empreinte, dans une ligne de genre `variantes`, `score` ou `comparaison` ;
   - ou même Sharpe journalier sur le même nombre de journées, dans une ligne `score` ou `comparaison` (la règle qui existe déjà :
     `SHARPE_EGAL`, un seul Sharpe dans la ligne) ;
   - ou, pour une ligne de banc (`variantes` avec une liste de Sharpe), un des Sharpe du banc égal à celui du candidat sur le même
     nombre de journées. Attention au faux voisin : dans un banc de 50 000 Sharpe, une tolérance d'un millionième donne des
     rencontres par hasard. **Mesure** le taux de fausses rencontres pour un candidat neuf face à des bancs de 1 000, 10 000 et
     50 000 variantes, et choisis la tolérance (par exemple une égalité relative très serrée) pour que ce taux soit négligeable,
     tout en reconnaissant à coup sûr un candidat recalculé à l'identique. Écris la table dans le rapport.
2. **Compter** : quand le candidat est reconnu, le nombre de `variantes` de la comparaison ajoute les variantes de chaque étape
   d'origine (toute l'étape d'origine, comme `_variantes`), et son `rang` ajoute le nombre de comparaisons de ces étapes. La ligne
   de comparaison garde la trace : `etapes_d_origine` (liste) et `variantes_d_origine` (nombre). Une liste neuve n'est pas touchée :
   mêmes rang et variantes qu'aujourd'hui (les pièges existants de A, B et F doivent rester attrapés sans retouche).
3. **Piège** (famille B) : un banc de bruit de N variantes inscrit à l'étape 3, le champion gardé, puis les suivantes du banc
   présentées une à une à l'étape 4. Avant la correction, une part visible des étapes couronne une suivante ; après, 5 % au plus
   (avec la marge de mesure, comme B24). Dans le même piège : un vrai progrès neuf présenté à l'étape 4 est toujours couronné
   (la garde ne coûte rien aux idées neuves). Le piège doit rater sur le code d'avant (tête `a00dda7`) : vérifie-le sur une copie.
4. **Limites à écrire** dans le rapport et dans le texte d'en-tête de la fonction : une liste dont on change assez d'ordres pour
   bouger son Sharpe n'est pas reconnue ; un banc inscrit sans Sharpe ni empreinte ne permet aucune reconnaissance.

## Règles de travail

- Français simple. Aucun nom de modèle d'IA ni de son éditeur dans les fichiers ou les messages de commit.
- Un juge ne se modifie jamais pour faire passer un résultat : aucun seuil existant ne bouge.
- Familles à relancer en entier à la fin, hors verrou : A, B, F, J (B dure environ vingt minutes). Les familles C, D, G, I ne
  sont pas à lancer (d'autres équipes les réparent).
- Commits sur la branche `corr/ter2`, sans pousser. Messages en français.
- Si tu reprends un travail coupé : regarde `git log` et `git status` de l'espace, relis le rapport en cours, et continue.

## Rapport attendu (`rapports/etape1/corrections/ter2.md`)

Ce qui a changé, la table des fausses rencontres, les chiffres du piège avant et après, les familles relancées et leurs comptes,
les changements d'interface (champs nouveaux de la ligne de comparaison), les limites, et « À faire ailleurs » (par exemple :
le témoin et la porte doivent-ils aussi ajouter le compte de l'étape d'origine quand le champion vient d'une étape antérieure ?).
