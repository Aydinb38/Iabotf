# Mission « complément de la synthèse » : 18 fiches retirées, 2 fiches nouvelles, fin de la recherche

Préparation de l'étape 3. Aucune recherche nouvelle, aucune page web ouverte, aucune donnée de marché, aucune mesure.
Espace : `/tmp/claude-0/s/414212951476/scratchpad/wt/synthese3b`, branche `prep/synthese3b`. Rien n'est écrit dans `/home/user/Iabotf`.

## Pourquoi

Trois choses ont changé depuis la synthèse (`rapports/etape3/preparation/synthese_idees.md`) :

1. **Décision D134** (`docs/DECISIONS.md`, à lire) : 18 fiches sont retirées, parce que leur source n'était pas permise.
   - 17 fiches viennent d'un site dont le fichier `robots.txt` refuse les robots de lecture (`sywbdt.substack.com`) :
     N011, N012, N013, N014, N016, N017, N018, N021, N022, N023, N024, N025, N026, N027, N029, N050, N121.
   - N108 vient de cinq sources (`SAISONNALITE_REGIMES-T6-1` à `T6-5`) trouvées par un chercheur qui a continué avec un autre
     moteur alors qu'un message de limite demandait d'arrêter.
   Règle du projet : un refus s'obéit, on ne le contourne pas. Ce que ces pages ont appris au projet ne doit donc plus servir :
   ni fiche, ni hypothèse, ni fait cité. Il reste l'adresse, pour que le propriétaire puisse lire la page lui-même
   (`docs/A_FAIRE_PAR_MOI.md`, point 8).
2. **La recherche est finie.** Sa reprise (tours 19 à 23) a gardé deux fiches, N257 et N258, et s'est arrêtée sur sa règle
   d'épuisement. La section 7 du complément (`docs/recherche/sources/complement_etape3.md`) a été réécrite.
3. **Un fait vérifié par le chef de projet le 2026-12-22** (lecture du fichier `robots.txt` de `note.com`) : il interdit `/api/*`
   à tous les robots, mais pas les pages d'articles (`/<auteur>/n/<article>`). Les sources d'articles `note.com` restent donc ;
   les trois listes `/api/` demandées au tour 19 ne sont citées nulle part (la section 7 du complément le dit déjà).

## À lire d'abord

`docs/DECISIONS.md` (D134), `rapports/etape3/preparation/mission_synthese_idees.md` (les règles de vérité et les formats : ils
valent toujours), `rapports/etape3/preparation/synthese_idees.md`, `docs/recherche/SYNTHESE.md`,
`docs/recherche/idees_etape3_complement.md`, `docs/recherche/sources/complement_etape3.md` (« Comment lire ce fichier », la
table des sources, les 18 fiches et les 2 nouvelles, « Site qui refuse les robots », la section 7),
`docs/recherche/catalogue_etape3.json`, `labo/experiences/catalogue/verifier.py` et `ecrire_idees.py`, `docs/IDEES.md`.

## Point 1 — le retrait (D134)

**D'abord la liste des sources interdites**, écrite dans ton rapport : chaque ligne de la table des sources (section 1 du
complément) dont l'adresse est sur `sywbdt.substack.com`, avec tous ses identifiants (une source peut en porter plusieurs,
séparés par « ; »), plus `SAISONNALITE_REGIMES-T6-1` à `T6-5`. Cherche aussi ces adresses dans les huit fichiers de la première
bibliographie (`docs/recherche/sources/*.md`) et dans tout `docs/` : dis ce que tu trouves.

Ensuite, partout où le projet garde quelque chose tiré de ces sources :

- **`docs/recherche/sources/complement_etape3.md`**
  - Table des sources : la ligne reste (identifiants, titre, auteur, année, adresse, type) ; la cellule qui dit ce qui a été lu
    devient « retirée (D134) ».
  - Section 3 : chacune des 18 fiches garde sa ligne de titre réduite à `#### Nxxx — fiche retirée (D134)`, suivie d'une seule
    ligne : la raison, et les identifiants de ses sources. Tout le reste de la fiche est effacé.
  - « L'essentiel en dix points », sections 2, 4, 5, 6 et 7 : chaque fait, échec, variable, piste ou phrase qui vient de ces
    sources. Si **toutes** ses sources sont interdites : son texte devient « retiré (D134) » et son numéro reste (les renvois
    d'ailleurs ne cassent pas). Si ses sources sont **mêlées** : ne garde que ce que les sources permises disent à elles seules ;
    si tu ne peux pas le séparer avec certitude, retire tout l'élément. Un compte écrit dans le fichier (« 1 470 échecs »…) qui
    change est recalculé, pas estimé.
  - La partie « Site qui refuse les robots » et l'« écart signalé » de la section 7 restent, et disent maintenant ce qui a été
    fait (D134), plus le fait du point 3 ci-dessus sur `note.com`.
- **`docs/recherche/idees_etape3_complement.md`** : les 18 lignes gardent leur numéro, les autres cellules deviennent
  « retirée (D134) » ; l'en-tête et le tableau « heures × familles » sont recomptés.
- **`docs/recherche/catalogue_etape3.json`** (il passe à `"format": 2`)
  - `fiches` : les 18 entrées restent, avec `"titre": "fiche retirée (D134)"`, `"retiree": true`, `"testable": false`,
    `"raison_non_testable": "retirée : source non permise (D134)"`, `"hypotheses": []`, et les autres champs vidés (listes vides,
    textes vides ; `"bloc"` et `"famille"` gardés pour que les comptes restent lisibles).
  - `hypotheses` : les hypothèses qui ne citent **que** des fiches retirées sortent de la liste (le chef de projet en compte 21,
    toutes de l'étape 3 et à gain attendu « faible » : retrouve ce nombre ou explique l'écart). Une hypothèse qui citerait une
    fiche retirée **et** une fiche gardée reste, sans la fiche retirée, et sa règle et ses raisons sont relues pour ne plus rien
    devoir à la fiche retirée.
  - Nouvelle clé `"retirees": {"decision": "D134", "fiches": [...], "hypotheses": [...]}` : un identifiant retiré n'est jamais
    réutilisé.
  - `variables` : les fiches retirées sortent du champ `fiches` de chaque variable ; une variable qui n'a plus aucune fiche
    sort de la liste (donne leurs noms dans le rapport).
- **`labo/experiences/catalogue/verifier.py`** : il lit le format 2 et rend 0 seulement si, en plus de ses contrôles actuels :
  aucun identifiant de `retirees` n'est dans `hypotheses`, dans une ligne de `docs/IDEES.md` ou réutilisé ; aucune hypothèse et
  aucune variable ne cite une fiche retirée ; une fiche retirée n'a aucune hypothèse ; chaque fiche retirée porte la marque
  « fiche retirée (D134) » dans le complément ; les fiches du complément (N257 et N258 comprises) sont toutes dans le catalogue.
  Il affiche le nombre de fiches et d'hypothèses retirées. Chaque contrôle nouveau a été vu rater sur un catalogue abîmé exprès.
- **`labo/experiences/catalogue/ecrire_idees.py`** et **`docs/IDEES.md`** : les lignes des hypothèses retirées sortent du tableau
  (elles n'ont jamais été testées : « Résultat » = « à tester » ; le script **refuse** de retirer une ligne dont le résultat ou
  la leçon est rempli). Sous le tableau, une ligne « Lignes retirées (D134) : … » donne leurs identifiants. Aucune autre cellule
  ne change. Lancé deux fois, le script donne le même fichier.
- **`docs/recherche/SYNTHESE.md`** et **`rapports/etape3/preparation/synthese_idees.md`** : tout fait, chiffre ou exemple tiré
  d'une des 18 fiches ou d'une source interdite est retiré ou remplacé par un fait d'une source permise ; les comptes sont
  refaits à partir de la sortie de `verifier.py`.

**Preuve à donner** (commandes et sorties dans le rapport) : pour chaque fiche retirée, prends son ancien texte dans git
(`git show <base>:docs/recherche/sources/complement_etape3.md`), tires-en ses nombres et ses expressions propres, et montre
qu'on ne les retrouve plus dans `docs/` ni dans `rapports/etape3/preparation/` (hors des fichiers de mission) ; les seules
mentions restantes des 18 numéros sont des marques de retrait. L'historique git garde les anciennes versions : il n'est pas
réécrit, et le rapport le dit.

## Point 2 — ranger N257 et N258

Mêmes règles et mêmes formats que la première mission (règles de vérité ; règles de fréquence, de gain attendu et de coût
écrites dans la section 2 de `SYNTHESE.md`). Lis les deux fiches et leurs sources dans le complément, puis : entrées dans
`fiches`, hypothèses (identifiants à la suite, jamais un identifiant retiré), variables, lignes d'`IDEES.md` par
`ecrire_idees.py`. La recherche dit que les deux sont très faiblement prouvées : le catalogue le dit aussi.

## Point 3 — la fin de la recherche dans la synthèse

- `docs/recherche/SYNTHESE.md`, « L'essentiel », section 7 « Comment la recherche s'est arrêtée » et section 8 « Ce qui reste
  vide » : la recherche s'est arrêtée au tour 23 sur sa règle d'épuisement. Recopie fidèlement ce que la section 7 du complément
  en dit, **avec ses réserves** (ce que valent les derniers tours, les angles non repris, les moteurs coupés) : pas plus rassurant
  que la source. Comptes par tour et totaux tirés du complément. Ajoute le retrait D134 et le fait sur `note.com`.
- Le fichier reste sous **650 lignes** : resserre ce qui est devenu inutile plutôt que d'allonger.
- `rapports/etape3/preparation/synthese_idees.md` : une section « Passe de complément » (ce qui a été retiré, la liste des
  sources interdites, ce qui a été ajouté, les comptes avant et après, les preuves du point 1, ce que le propriétaire peut faire),
  et les comptes du haut du rapport mis à jour. Les dix hypothèses au meilleur gain attendu pour leur coût sont redonnées.

## Règles de travail

- Rien que les fiches et les sources marquées lues : aucun souvenir des marchés, aucun chiffre de mémoire, aucun seuil inventé.
- N'ouvre aucune page web. Ne lis pas les notes des chercheurs pour « récupérer » le contenu d'une source interdite.
- Français simple. Aucun nom de modèle d'IA ni de son éditeur dans un fichier ou un message de commit.
- Enregistre souvent (un commit par point, `git add` de fichiers nommés) ; suis le rappel d'attribution de ta session ; ne pousse rien.
- À la fin : `python3 labo/experiences/catalogue/verifier.py` rend 0 ; `python3 labo/experiences/catalogue/ecrire_idees.py`
  relancé ne change rien ; `git status` est propre.
