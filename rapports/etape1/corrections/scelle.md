# Corrections « scelle » : gardien du scellé, zone de contrôle, empreintes

Fichiers changés : `outils/scelle.py`, `outils/empreintes.py`, `labo/donnees/acces.py` (`_garde`, ses deux appels, `meta_mois`),
`outils/tests_pieges.py` (familles E et K ; voir « pièges touchés hors E et K »).
Aucune donnée de la zone scellée ni de la zone de contrôle n'a été lue : les essais demandent des plages au gardien, sur un registre
de bac à sable, ou décalent le découpage sur des mois de recherche (dans le programme d'essai seulement).

Comment les pièges ont été vérifiés :
1. **Ancien code** : une copie du dépôt avec les juges du commit `e15591f` (plus des noms vides pour que les nouveaux pièges puissent
   s'exécuter) : E3, E7, E8, K1, K5 RATÉS ; E4, K2, K4, K6 et K7 s'arrêtent sur une erreur de l'ancien juge, avant leur conclusion.
2. **Correction défaite, une à la fois** : chaque correction est retirée du nouveau code, dans une copie. Le tableau est en fin de rapport.

## 1. A06 (partie gardien) et S20 — une ouverture, un bot, un verdict — CORRIGÉE
Avant (essai) : ouverture acceptée avec l'empreinte « n'importe quoi, aucun fichier, vraiment », pour un jour comme jusqu'en 2066 ;
registre inchangé après 50 lectures du scellé.

`ouvrir` exige maintenant, dans l'ordre : registre VERROUILLE et prolongeant ses versions de git ; étape 10 ; période qui part de la première
journée scellée, ne dépasse pas aujourd'hui et compte au moins 120 journées ouvrables ; `mt5/ScalpIA.ex5` présent et empreinte annoncée
égale à son SHA-256 ; porte 9 réévaluée sur-le-champ (`porte.evaluer(9)`, import tardif), une porte qui plante étant une porte fermée.
- Pendant l'état OUVERT, chaque passage au gardien ajoute une ligne à `lectures_scelle` (quand, motif, plage, indice, couche).
- `inscrire_verdict(empreinte_table, verdict)` : la première inscription est définitive. La même demande rend l'inscription en place (la porte
  peut donc relire) ; une autre liste, ou un autre verdict, lève `VerdictRefuse` et la tentative est comptée.
- Le registre s'écrit d'un seul coup et sous verrou : deux programmes à la fois ne perdent plus de regard.

**Mesure de la durée minimale** (2 000 séries sans aucun gain vrai par scénario, 1 000 tirages, niveau 2,5 %, pire scénario de
`labo/mesures/niveau_prudent.py` ; vrais bots : 1 000 séries, journées normales, Sharpe annuel 3 ou 5) :

| Journées | Faux gains, pire scénario | Vrai bot reconnu, Sharpe 3 | Sharpe 5 |
|---:|---:|---:|---:|
| 5 | 37,4 % | 19 % | 27 % |
| 20 | 10,9 % | 19 % | 40 % |
| 40 | 7,0 % | 26 % | 60 % |
| 60 | 7,3 % | 35 % | 74 % |
| 80 | 5,6 % | 43 % | 83 % |
| 100 | 6,2 % | 52 % | 88 % |
| **120** | **5,5 %** | 56 % | 92 % |
| 144 | 5,8 % | 64 % | 96 % |

Les faux gains ne baissent plus de façon nette à partir de 80 journées (erreur de mesure : environ 0,5 point) ; la puissance monte encore.
120 est un choix prudent : 92 % des bots de Sharpe 5 reconnus, et la zone en offrait 144 au 2026-12-18. Un bot de Sharpe 3 n'est reconnu
qu'une fois sur deux environ : c'est la limite de l'épreuve, pas du gardien.
Pièges : E3 (réécrit), E7, E8.

## 2. A09 = N106 = M09 — regards sur la zone de contrôle — CORRIGÉE
Avant (essai) : 200 lectures d'une même journée = 1 regard, 1 essai.

La clé est (étape, motif, empreinte du candidat) ; `regard_controle` accepte 2 ou 3 éléments ; étape hors de 1 à 11, motif vide ou empreinte
qui n'est pas hexadécimale (16 à 64 signes) sont refusés. Le regard garde les plages lues par indice et par couche (secondes, ticks). Lire la
suite prolonge le regard ; relire en ouvre un nouveau. `outils/essais.py` donne le compte du journal et `outils/boucle.py`
(`compte_essais`, ligne 381) y ajoute `len(regards_controle)` : vérifié par le piège E4 (27 regards, 27 essais de plus).

« Relire » = dans un mois civil au moins, plus de la moitié (`PART_RELUE_MAX`) de ce qu'on lit a déjà été lu par ce regard. Ce seuil est
nécessaire : les juges lisent mois par mois avec quelques jours en commun entre deux blocs. L'élan (jours lus avant la période) est compté à part.
**Mesure** (parcours honnête des six mois en 7 blocs, secondes et ticks ; triche : une fenêtre de 30 jours avancée de 1, 5, 10 ou 15 jours) :

| Seuil | Parcours honnête | Relectures comptées comme nouveaux regards (152, 31, 16 et 11 lectures) |
|---:|---:|---|
| 0,10 | 7 regards (accusé à tort) | 152, 31, 16, 11 |
| 0,20 à 0,80 | 1 regard | 152, 31, 16, 11 (toutes) |
| 0,95 | 1 regard | 152, 30, 12, 7 |

0,5 est au milieu du plateau. **Vrai rejeu au tick** (USTEC, découpage décalé sur 2023-12 à 2024-06, mois de recherche) : 14 lectures = 1 regard ;
le même candidat rejoué = 2 ; un autre candidat = 3.
Pièges : E4 (réécrit : il consacrait « trois lectures le même jour = un regard »), E9.

## 3. A10 — un registre effacé ne remet rien à neuf — CORRIGÉE
Avant (essai) : juge changé, registre des empreintes effacé, `geler` : « intacts : True ».

- `empreintes.prolonge_git(fichier, histoire=True)` compare un `.json` ou un `.jsonl` à **toutes** ses versions de la branche courante (ligne
  principale), pas seulement à HEAD : enregistrer dans git un journal raccourci ne suffit donc pas à faire oublier le reste
  (`histoire=False` : HEAD seul). Journal : les lignes d'avant sont le début du fichier ; seule exception, un tour de boucle encore ouvert
  peut avoir été fermé. Registre : rien d'effacé, rien de réécrit, aucun compteur ne baisse, l'état du scellé n'avance que dans un sens,
  l'empreinte d'un juge ne change que si l'historique des regels le dit.
- **Hors d'un dépôt git** : `prolonge = False`, `depot = False`, raison « hors d'un dépôt git : rien ne prouve que ce fichier est complet ». Sans
  historique rien ne se prouve, et dans le doute le juge refuse (sinon supprimer `.git` ouvrirait la porte). Un bac à sable fait `git init`.
  Git en panne : même refus, et le fichier est tenu pour connu.
- `geler` et `ouvrir` refusent un registre absent que git connaît. Un registre du scellé effacé ou abîmé donne l'état EFFACE ou ILLISIBLE :
  scellé et zone de contrôle refusés, regards toujours comptés d'après git, et le message donne la commande qui remet le fichier.

Limite : un regard inscrit puis effacé **avant** tout enregistrement dans git ne laisse aucune trace. Il faut enregistrer les registres souvent.
Pièges : K5, K6, K7.

## 4. A11 = N105 = T207 (partie gel) — tout le code des juges est gelé — CORRIGÉE
Avant (essai) : `exness.py` et `labo/__init__.py` remplacés, `outils/statistics.py` ajouté : « intacts : True ».

- `JUGES` passe de 33 à 44 fichiers : `labo/barres.py`, `labo/config/indices_fusion.json`, `labo/donnees/exness.py`, `alpari.py`,
  `telecharger_secondaire.py` (importé par `alpari.py`), les trois `__init__.py` de `labo/`, et les scripts dont la porte 1 lit le verdict :
  `labo/mesures/niveau_prudent.py`, `outils/qualite_donnees.py`, `outils/verif_mt5.py`. `outils/` n'a pas de `__init__.py` : en ajouter un est un écart.
- `fermeture(fichiers)` lit les imports dans le code source (tardifs, relatifs, `import_module("...")`, dossier du script). `geler` refuse si
  un juge importe un fichier non gelé. Non suivi : un module dont le nom est calculé (le générateur du candidat, dans la causalité).
- `fichiers_inconnus()` : un inconnu est un écart de `verifier`, change l'empreinte globale et empêche de geler. Liste exacte de ce qui est admis hors de `JUGES` :
  - libres : `labo/banc/`, `labo/mesures/`, `labo/experiences/`, sauf un fichier au nom d'un module standard ou importé par un juge ;
  - connus, contenu non gelé (`HORS_JUGES`) : `outils/analyser_demo.py` (à écrire à l'étape 11, exigé par `verifier_livraison`),
    `outils/concordance.py`, `outils/mt5/rapport_vers_csv.py`, `outils/mt5/essai/exness_vers_ticks.py`, `outils/mt5/essai/generer_ticks_essai.py`,
    `labo/donnees/telecharger_exness.py`, `labo/donnees/ranger_scelle.py` ;
  - la racine est regardée aussi (un `numpy.py` y prendrait la place du vrai), sauf `MQL5/`, `tools/`, `results/` ; `.pyc` et `.so` compris.
- Groupes « moteur » et « moteur_ticks » : les lecteurs de ticks et les `__init__.py` y entrent. `labo/barres.py` n'y entre pas : aucun fichier
  du moteur ne l'importe. `outils/scelle.py` et `outils/empreintes.py` non plus : ils refusent ou comptent, ils ne changent aucun prix.
- Données : `geler` écrit `docs/EMPREINTES_DONNEES.json` (les quatre dossiers, plus `donnees/secondaire/alpari` s'il existe) et refuse si un des
  quatre manque. `verifier_donnees(complet=False)` : présence et tailles, 0,2 s pour les 3 152 fichiers (16 Go) ; `complet=True` : tous les
  SHA-256, donc tout relire (17 Mo/s mesurés sur la machine très chargée : jusqu'à un quart d'heure). Un contenu changé à taille égale ne se voit qu'en mode complet.

Pièges : K1, K2, K3, K4. Le vrai gel des données n'a pas été lancé (dossier scellé absent de cet espace).

## 5. N109 — prix des mois scellés — CORRIGÉE
Avant (essai) : `meta_mois` rendait `prix_min` et `prix_max` d'un mois scellé. Maintenant, zone non ouverte : liste fermée de champs sans prix
(comptes, trous, dates) ; ni prix, ni spreads, ni champ inconnu. Un mois à cheval sur la frontière est traité comme scellé. Piège : E10.

## Pièges touchés hors E et K
- `ouvrir_scelle` (nouvelle fabrique) : ouverture de bac à sable avec un `.ex5` fabriqué et la porte 9 remplacée. `_g_verdict` (G6 à G10) s'en
  sert, car `ouvrir` refuse désormais une empreinte sans fichier.
- G14 attendait un seul regard pour deux contrôles de stabilité le même jour : c'est l'ancien compte de A09. Il en attend deux.

## État des pièges
- E et K : 16 sur 17 attrapés. **E2 rate ici seulement parce que le dossier scellé n'est pas dans cet espace** (« 0 fichiers de mois scellés ») ;
  il ratait déjà avant ces corrections et n'a pas été touché. À relancer dans le dépôt principal.
- G : seuls G1 à G10, G13, G14 et G17 ont été relancés (les fonctions qui appellent le gardien ou les empreintes) : tous attrapés.

## Corrections défaites une à une

| Correction retirée du nouveau code | Pièges E et K qui ratent alors (hors E2) |
|---|---|
| aucune | aucun |
| ouvrir sans contrôle du .ex5 | E3 |
| ouvrir sans porte 9 | E3 |
| période trop courte acceptée | E3 |
| fin dans l'avenir acceptée | E3 |
| lectures non consignées | E7 |
| second verdict accepté | E8 |
| relecture non comptée | E4, E9, K7 |
| empreinte ignorée dans la clé | E4 |
| élan non compté | E9 |
| toute lecture compte (pas de regroupement) | E4, E9, K6 |
| sans verrou | E9 (puis arrêt) |
| prix des mois scellés rendus | E10 |
| registre effacé = neuf | K7 |
| registre raccourci accepté à l'ouverture | K7 |
| geler recrée un registre connu | K5 |
| regel sur un registre réécrit | K5 |
| prolonge : HEAD seul | K6 |
| exness hors des juges | K1 (puis arrêt) |
| intrus non vus | K2 |
| lecteurs hors du groupe moteur_ticks | K3 |
| contrôle complet des données = tailles | K4 |
| fichier de données ajouté non vu | K4 |

Le dernier cas était d'abord passé : K4 regardait la liste des fichiers ajoutés, pas la réponse « intacts ». Le piège a été renforcé, puis le cas relancé.

## Changements d'interface
- `scelle.ouvrir` : mêmes arguments, mais exige le vrai `.ex5`, la porte 9 et la période raisonnable. Nouveaux noms : `scelle.EX5`, `scelle._porte_9`.
- `scelle.inscrire_verdict(empreinte_table, verdict)` et `scelle.VerdictRefuse` : nouveaux.
- `scelle.verifier(..., indice=None, couche="", debut_utile_s=None)` : trois arguments facultatifs. Sans `indice`, les lectures comptent comme un même indice inconnu.
- `scelle.noter_regard_controle(etape, motif, empreinte=None, plages=None)` : sans plages, le regard vaut pour toute la zone, donc chaque appel compte.
- `regard_controle` : `(étape, motif)` ou `(étape, motif, empreinte)` ; un regard mal formé est refusé.
- `scelle.lire_registre()["etat"]` peut valoir aussi `EFFACE` ou `ILLISIBLE`. Champs nouveaux : `lectures_scelle`, `nb_lectures_scelle`, `verdict`,
  `nb_refus_verdict`, et dans un regard `empreinte` et `plages`.
- `empreintes.verifier` : champ `inconnus` en plus ; un fichier inconnu figure dans `ecarts`. `empreinte_globale` en dépend aussi.
- `empreintes` : nouvelles fonctions `fermeture`, `fichiers_inconnus`, `versions_git`, `prolonge_git`, `geler_donnees`, `verifier_donnees` ; commandes
  `prolonge`, `regeler-donnees`, `verifier --complet`.
- `acces.meta_mois` : fiche réduite pour un mois scellé verrouillé.

## À faire ailleurs
1. `outils/verdict_final.py`, `juger_dossier` : quand `avec_marche` est vrai et que la ligne 9 passe, appeler
   `scelle.inscrire_verdict(<SHA-256 du fichier désigné par « table » dans epreuve.json>, res["verdict"])` avant d'écrire `verdict.json` et avant `refermer` ;
   laisser remonter `VerdictRefuse`. Le verdict « en attente du propriétaire » est NON VALIDÉ : une épreuve MT5 refaite plus tard donnera une autre
   liste d'ordres, donc un refus. Il faut décider avant l'étape 10 si l'épreuve MT5 du propriétaire se juge à part.
2. `outils/porte.py`, étape 10, et `outils/verifier_livraison.py` : exiger `reg["verdict"]` avec `empreinte_table` = SHA-256 de la liste du dossier, `verdict` =
   verdict recalculé, `empreinte_bot` = SHA-256 du `.ex5` ; et `nb_refus_verdict` absent ou nul, sinon le dire.
3. `outils/porte.py`, toutes les étapes : une ligne non négociable « registres et journaux jamais raccourcis » :
   `empreintes.prolonge_git(f)["prolonge"]` pour `scelle.REGISTRE`, `essais.JOURNAL`, `boucle.JOURNAL`, `docs/EMPREINTES.json` et `docs/EMPREINTES_DONNEES.json` ;
   exiger en plus `["connu"]` quand le fichier existe et que l'étape est au moins 2. Les bacs à sable de G3, G4, G5 et G10 devront faire `git init` (voir `_depot`).
4. `outils/porte.py` : `empreintes.verifier_donnees(racine, complet=...)` : tailles seules aux portes 2 à 9, complet aux portes 1, 10 et 11.
5. `outils/rejouer_ticks.py`, `outils/temoin.py` (ligne de commande) et `outils/stabilite.py` (`juger`) : passer l'empreinte du candidat en troisième
   élément du regard. Sans elle, deux candidats partagent une clé : la relecture reste comptée, mais on ne sait plus qui a regardé.
6. `labo/banc/jeu.py` (appel direct de `scelle.verifier`) : ajouter `indice=sym`, sinon lire un deuxième indice compte comme une relecture (trop sévère, jamais trop doux).
7. `outils/qualite_donnees.py` lit les fiches des mois scellés sans passer par `meta_mois` et publie un spread médian annuel qui les inclut : passer par `acces.meta_mois`.
8. T207, reste : `labo/mesures/niveau_prudent.py` doit écrire l'empreinte de `outils/stats.py` dans son rapport, la porte 1 la contrôler, et la marge d'échantillonnage être corrigée.
9. Les deux groupes ont changé de contenu : `calibrage_moteur*.json` et `verif_mt5.json` portent les anciennes empreintes et sont à refaire avant la porte 1.
10. `docs/ETAT.md` dit « 33 juges » : 44 maintenant.
11. Au moment du gel (dépôt principal, dossier scellé présent) : `geler` relit 16 Go ; enregistrer aussitôt les deux fichiers d'empreintes dans git.

## Décisions à noter dans docs/DECISIONS.md
- L'épreuve finale compte au moins 120 journées ouvrables, ne finit pas dans l'avenir, et ne s'ouvre que porte 9 franchie avec les juges actuels et le vrai `.ex5`.
- Le premier verdict inscrit au registre du scellé est définitif ; une autre liste d'ordres est refusée.
- Un regard sur la zone de contrôle = un parcours de la zone par (étape, motif, empreinte du candidat) ; relire plus de la moitié d'un mois déjà lu est un nouveau regard, donc un essai.
- Registres et journaux sont comparés à toutes leurs versions de git, pas seulement à HEAD ; hors d'un dépôt git, la réponse est non.
- Les juges sont la fermeture de leurs imports ; un fichier de code inconnu dans `outils/`, `labo/` (hors recherche) ou à la racine est un écart.
- Les données converties et les archives sont gelées par taille et SHA-256 dans `docs/EMPREINTES_DONNEES.json`.
- Un mois scellé verrouillé ne montre que des comptes, ni prix ni spreads.

---

# Après la contre-vérification

Repris un par un : les points « partielle » (A06, A10, A11) et les neuf défauts nouveaux V1 à V9. Aucun n'a été jugé infondé.

## V1 (A10, A06) — un registre coupé de git sans rien réécrire — CORRIGÉE
- Le chemin d'un registre est pris tel qu'il est écrit, sans suivre les liens. Pour un fichier du projet, seul le dépôt de la racine du projet compte.
- Refus (git tenu pour en panne, donc fichier « connu ») : un second `.git`, même vide, entre le registre et la racine ; un lien symbolique sur
  le chemin ; une racine que git ne confirme pas ; une version que git ne sait pas lire (`git ls-tree` dit que le fichier y est) ; une branche
  courante sans aucun commit alors que le dépôt en a. Les `git replace` sont ignorés.
- Même brouillé, le compte des regards reste celui de git (avant : 9 → 0). Exception : objets git détruits, plus rien ne peut être compté, mais tout est refusé.
- En plus du reproche : `ouvrir` cherche une ouverture dans **toutes** les branches et dans le journal local de git. Le cas 8 du contre-vérificateur
  (branche repartie d'avant l'ouverture) était accepté ; il est refusé, comme une ouverture dans un commit abandonné.

Pièges : K5 (six façons de couper `docs/` de git), K7 (les mêmes sur `rapports/scelle`, plus les deux cas de branches).

## V2 (A06) — ouverture pas enregistrée dans git — CORRIGÉE
À l'état OUVERT, toute lecture du scellé est refusée (et consignée) tant que le dernier commit ne contient pas cette ouverture : même état, même liste
d'ouvertures. L'ouverture oubliée puis refaite reste possible, mais aucune donnée n'a alors été lue. `scelle.scelle_lisible()` donne la réponse aux lecteurs.
Pièges : K7 (pas enregistrée ; remplacée par celle d'un autre bot), E10.

Limite : ce qui est inscrit **après** l'ouverture (lectures, verdict, fermeture) s'oublie encore si on ne l'enregistre pas. Voir « à faire ailleurs », 12.

## V8 — regel sans motif ni valeurs — CORRIGÉE
Chaque entrée ajoutée à l'historique doit avoir une date, un motif d'au moins 20 caractères et des valeurs avant/après qui mènent de l'ancienne empreinte à
la nouvelle. Piège : K5 (cinq entrées fausses refusées, la bonne acceptée).

## V9 — prix des mois de contrôle — CORRIGÉE
`acces.meta_mois` ne rend que les comptes pour un mois qui touche la zone de contrôle (novembre 2025 compris : ses deux dernières heures y sont). Nouvel argument
`regard_controle` : fiche entière, regard compté. Personne d'autre que les pièges n'appelle cette fonction aujourd'hui. Piège : E10 (« mois libre » = octobre 2025).

## V5 (A09) — parcours honnête compté deux fois — CORRIGÉE
Deux causes : les 7 jours de suite d'un bloc relus par le bloc d'après, et l'élan d'un bloc commencé en cours de mois. Le gardien sépare maintenant ce qui est
lu **à côté** de la période utile (mois d'élan qui la précèdent, 7 premiers jours du mois qui suit) ; le début du mois de la période utile compte avec elle.
Aucun appelant n'a à changer.

| Mesure (programme du contre-vérificateur, relancé) | Avant | Après |
|---|---:|---:|
| fins de période comptées 2 regards (début le 2025-12-01) | 35 sur 162 | 0 |
| débuts comptés 2 regards (fin le 2026-06-01) | 72 sur 170 | 0 |
| périodes quelconques mal comptées | 99 sur 189 | 0 |
| relectures vues (fenêtre de 30 jours avancée de 1, 5, 10, 15 jours) | 152, 31, 16, 11 | 152, 31, 16, 11 |

Le plateau du seuil est inchangé (0,2 à 0,8). Le même mois lu une fois en élan puis une fois en utile fait encore un seul regard, comme avant.
Piège : E9 (133 périodes, chacune parcourue deux fois : 1 regard, puis au moins un de plus).

## V6, première partie — étape mal formée — CORRIGÉE
Seul un entier de 1 à 11 est accepté : l'infini, 3,9, « vrai » et le texte « 3 » donnent un refus consigné. Piège : E4.

## V3 (A11) — un fichier de recherche qui prend la place des juges — CORRIGÉE
Dans `labo/banc/`, `labo/mesures/`, `labo/experiences/`, aucun fichier ni dossier ne peut plus s'appeler `outils`, `labo`, comme un module standard, ou comme un
paquet **installé** (lu dans les dossiers d'installation de Python : `llvmlite` y est, bien qu'aucun juge ne le nomme). Aucun fichier de recherche actuel n'est touché.
Piège : K2 (cinq cas de plus).

## V4 (A11) — programmes MT5 non gelés — CORRIGÉE
`JUGES` passe de 44 à 50 : `compiler.sh`, `tester.sh`, `commun.sh`, `rapport_vers_csv.py` (lancé par `tester.sh`, il était hors des juges), `VerifMoteur.mq5`,
`essai/EssaiMinimal.mq5`. `fermeture` suit maintenant les programmes lancés : un nom exact de `.sh` ou `.mq5` dans un juge Python, ce qu'un `.sh` appelle par
`"${ICI}/..."`, les `#include "..."` d'un `.mq5`. `geler` refuse donc un programme oublié. Un nom cité dans un message ou un commentaire ne compte pas :
`installer_mt5.sh`, `importer_ticks.sh` et les autres essais restent libres. Piège : K1.

## V6, deuxième partie — registres abîmés — CORRIGÉE
Registre illisible ou de mauvaise forme : `verifier` et `verifier_donnees` répondent « pas intacts » avec la raison, `geler` s'arrête avec un message. Un juge remplacé
par un dossier est un écart. Un lien de données cassé compte comme « changé », et empêche de geler. Pièges : K8 (nouveau, 15 cas), K4.

## V7 — caches de Python truqués — CORRIGÉE pour les `.pyc`, limite pour Numba
Pour chaque juge, le cache que Python **utiliserait** est comparé à la compilation du source ; un cache qu'il écarte de lui-même (source changé depuis, autre version)
n'est pas compté, donc un dépôt normal n'est jamais accusé. Vu aussi : un cache truqué portant la bonne date et la bonne taille, que Python croit. Coût : environ 0,2 s.
Limite : les caches de Numba (`.nbi`, `.nbc`) sont du code machine et ne se comparent pas. Nouvelle commande `empreintes.py vider-caches` (fonction `vider_caches`), à lancer
avant chaque porte. Piège : K2 (trois caches truqués, deux caches sains, vidage).

## Vérification des pièges
Anciens juges (commit `8dfb8fa`, avec les noms neufs vides) et pièges actuels : K1, K2, K5, K7 RATÉS ; E s'arrête sur l'OverflowError de V6 et K4/K8 sur
l'erreur du lien cassé. Puis chaque correction défaite, seule, dans une copie :

| Correction retirée | Pièges qui ratent |
|---|---|
| aucune | aucun |
| second `.git` accepté | K5, K7 |
| racine du dépôt non confirmée | K5 |
| lien symbolique accepté | K5 |
| version illisible ignorée | K5, K7 |
| branche sans commit prise pour un dépôt neuf | K5, K7 |
| regards perdus quand le chemin est brouillé | K7 |
| autres branches non regardées | K7 |
| lecture avant l'enregistrement de l'ouverture | E10, K7 |
| ouverture d'un autre bot acceptée | K7 |
| regel sans date ni motif | K5 |
| valeurs du regel non comparées | K5 |
| prix des mois de contrôle rendus | E10 |
| jours de suite non séparés | E9 |
| élan du mois courant compté à part | E9 |
| étape arrondie | E4 |
| `outils` et `labo` permis en recherche | K2 |
| modules installés permis en recherche | K2 |
| `compiler.sh` hors des juges | K1 |
| programmes lancés non suivis | K1 |
| caches truqués non vus | K2 |
| cache écarté par Python compté | K2 |
| lien de données cassé non prévu | K4 et K8 (arrêt sur FileNotFoundError) |

État final : familles E et K, 17 sur 18 attrapés ; E2 rate encore seulement parce que le dossier scellé n'est pas dans cet espace. Familles G : G1 à G10, G13, G14 et G17
relancés (fonctions qui appellent le gardien ou les empreintes) : tous attrapés. Vrai rejeu au tick refait (mois de recherche, découpage décalé) : 14 lectures = 1 regard,
puis 2, puis 3, comme avant.

## Changements d'interface (en plus des précédents)
- Étape 10 : `ouvrir`, puis **enregistrer le registre dans git**, puis seulement lire. Le message d'ouverture donne la commande.
- `scelle.scelle_lisible()` : nouveau (zone ouverte et ouverture enregistrée). `lire_registre()["etat"] == "OUVERT"` ne suffit plus pour savoir si on peut lire.
- `scelle.noter_regard_controle(..., plages=...)` : `{nom: [(début, fin), ...]}`, une liste par nom. Étape : entier vrai seulement. Dans un regard, « (élan) » devient « (élan et suite) ».
- `acces.meta_mois(..., regard_controle=None)` : fiche réduite aussi pour les mois de contrôle.
- `empreintes.versions_git(fichier, partout=False, brouille=False)`, `tete_git`, `caches_truques`, `vider_caches`, `RegistreIllisible` (une `SystemExit`) : nouveaux.
- `empreintes.fermeture` rend aussi des `.sh` et des `.mq5` ; `verifier_donnees` rend aussi `raison` ; un cache truqué figure dans `inconnus`.
- `JUGES` : 50 fichiers. `docs/ETAT.md` est à corriger en conséquence (le point 10 plus haut disait 44).
- Pièges : `ouvrir_scelle(..., enregistrer=True)` pour pouvoir lire ensuite ; `registre_neuf(t)`.

## À faire ailleurs (suite)
12. `outils/porte.py` (étape 10) et `outils/verifier_livraison.py` : exiger que le registre du scellé soit entièrement enregistré,
    `empreintes.tete_git(scelle.REGISTRE) == scelle.REGISTRE.read_bytes()`. Sans cela, un verdict inscrit mais pas enregistré s'oublie en reprenant le registre.
    `outils/verdict_final.py` doit rappeler de l'enregistrer juste après l'inscription.
13. Avant chaque porte : `python outils/empreintes.py vider-caches`, dans un programme à part, quand aucun calcul ne tourne (Numba recompilera).
14. `outils/verif_mt5.py` et `outils/porte.py` : le rapport `verif_mt5.json` devrait porter l'empreinte des programmes de `outils/mt5/` et la porte 1 la contrôler ; aujourd'hui
    elle ne contrôle que le groupe « moteur_ticks ». Le gel protège la suite, pas un rapport fait avant lui.
15. Après la réunion des branches : un piège d'une autre famille qui lit le scellé ouvert doit passer `enregistrer=True` à `ouvrir_scelle`.

## Décisions à noter dans docs/DECISIONS.md (suite)
- Une ouverture du scellé ne permet de lire qu'une fois enregistrée dans git ; une ouverture connue de n'importe quelle branche interdit d'en refaire une.
- Un « .git » de trop, un lien symbolique ou une version illisible sur le chemin d'un registre vaut une panne de git, donc un refus.
- Les programmes MT5 lancés par un juge sont des juges. Aucun fichier de recherche ne porte le nom d'un paquet installé, ni `outils`, ni `labo`.

## Limites connues
- Qui réécrit l'histoire de git **et** son journal local (ou repart d'un clone neuf sans la branche) efface l'ouverture : seul un dépôt distant le montrerait. Pousser après chaque ouverture et chaque verdict.
- Le compte des regards ne se fait plus si les objets git du registre sont détruits ; tout est alors refusé.
