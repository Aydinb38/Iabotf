# Mission — dernière passe de retrait dans la recherche de l'étape 3 (D136)

Petite passe, une seule fois : un rédacteur, un vérificateur au contexte neuf, un réparateur s'il le faut.
Espace : `/tmp/claude-0/s/414212951476/scratchpad/wt/synthese3c`, branche `prep/synthese3c`. Aucune page web n'est ouverte.

## Pourquoi

D134 a retiré ce qui venait d'un site qui refuse les robots, et ce qu'un chercheur avait trouvé en continuant après un
message de limite. La passe de complément a montré deux autres cas de même origine (D136, point b) : deux chercheurs ont
ouvert des pages avec un lecteur tiers après ce message — « heures creuses », tour 5 : 24 pages, échecs 823 à 826 et 829 ;
« réfutations », tour 6 : 2 pages, échec 795. Aucune fiche ni hypothèse n'en dépend, mais la règle vaut pour tous :
ce qui a été lu après un message de limite ne nourrit pas le projet.

## À lire d'abord

`docs/DECISIONS.md` (D134, D136) ; `rapports/etape3/preparation/mission_synthese_complement.md` (la méthode de retrait,
point 1 : elle vaut ici) ; dans `rapports/etape3/preparation/synthese_idees.md`, les sections « Passe de complément » et
« Après la vérification (passe de complément) » ; les scripts de la passe précédente dans
`/tmp/claude-0/s/414212951476/scratchpad/corrections/essais/synthese3b/` (à reprendre plutôt qu'à récrire) ;
`labo/experiences/catalogue/verifier.py`.

## Ce que tu fais

1. **Balayage complet, une fois pour toutes.** Dans les journaux des chercheurs de l'étape 3 (dossiers
   `/root/.claude/projects/-home-user-Iabotf/3c8b6b04-e779-57c8-8b2f-f501e5caff5d/subagents/workflows/` : tous les flux de
   recherche, tours 1 à 23 ; et les notes de `/tmp/claude-0/s/414212951476/scratchpad/recherche3/notes/`), cherche par un
   script chaque message de limite reçu par un chercheur (retrouve d'abord son texte exact dans le journal du tour 6), puis
   chaque page ouverte ou chaque recherche lancée **après** ce message par le même chercheur, quel que soit l'outil. Écris la
   liste complète : chercheur, tour, heure du message, adresses ouvertes après, avec quel outil. Les 26 pages connues doivent
   s'y trouver ; dis ce que le balayage trouve de plus, et ce qu'il ne peut pas voir (journal absent).
2. **Retrait.** Pour chaque page de cette liste : retrouve ses identifiants de source dans la table des sources de
   `docs/recherche/sources/complement_etape3.md` ; marque la ligne « retirée (D136) » en gardant identifiant, titre,
   auteur, année, adresse et type ; retire ou réduis, comme à la passe précédente, tout ce qui vient d'elle seule (échecs,
   notes de lecture, phrases des sections 2 et 5 à 7, « L'essentiel »), dans le complément, `idees_etape3_complement.md`,
   `SYNTHESE.md`, le catalogue et le rapport. Une page lue **aussi** par un autre chercheur avant tout message de limite
   garde ce que cette lecture-là a donné : dis-le pour chacune.
3. **Si une fiche ou une hypothèse dépend seulement de ces pages** (le balayage peut en trouver) : même traitement que
   D134 (fiche marquée, hypothèse retirée du catalogue et de `docs/IDEES.md`, ligne « Lignes retirées » complétée), et tu
   l'écris en tête de ton rapport, pour que le chef de projet l'inscrive.
4. **Contrôles.** `verifier.py` : listes fixes des échecs et des sources retirés complétées, nombre de variables refait ;
   chaque contrôle nouveau vu en échec sur une copie abîmée ; `python3 labo/experiences/catalogue/verifier.py` rend 0 ;
   `ecrire_idees.py` relancé ne change rien ; comptes de `SYNTHESE.md` (647 lignes au plus) et du rapport refaits ; preuve
   par les anciens textes tirés de git, comme à la passe précédente. L'historique git n'est pas réécrit.
5. **Rapport** : une section « Dernière passe de retrait (D136) » à la fin de
   `rapports/etape3/preparation/synthese_idees.md` : la liste du balayage, ce qui est retiré, ce qui reste et pourquoi,
   les comptes avant et après, ce qui n'a pas pu être vérifié.

## Interdits

Ouvrir une page web ; modifier un autre fichier que ceux nommés ici ; toucher à une fiche ou à une hypothèse qui ne dépend
pas de ces pages ; un nom de modèle d'IA ou de son éditeur dans un fichier ; pousser (`git push`).
