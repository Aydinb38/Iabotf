# Corrections « portes » (vague 2) : les portes, le verdict final, la vérification de livraison

Branche `corr/portes`, base `56e1454`. Fichiers : `outils/porte.py` (réécrit), `outils/verdict_final.py`, `outils/verifier_livraison.py`,
`outils/tests_pieges.py` (famille G et ses fabriques), et les retouches demandées dans `outils/empreintes.py` (liste `JUGES`),
`outils/verif_mt5.py` (un champ) et `outils/mt5/tester.sh`.

Principe : la porte ne croit plus les pièces, elle relance les juges. Les rapports posés sur le disque servent au lecteur ; s'ils contredisent
la relance, la ligne est fausse et le dit.

## 0. Dépendance à l'équipe « bis »

Sur la base `56e1454`, `outils/temoin.py` (ligne 114) lit `x["iso_b"]`, que `rejouer_ticks._blocs` ne rend plus depuis la réunion de
« silence » : `temoin.lier`, `temoin.juger_fichiers` et la preuve de contrôle de `outils/stabilite.py` s'arrêtent sur une `KeyError`.
Ces fichiers sont à « bis », qui les a corrigés dans son espace. **Sur ma branche seule, aucune étape 2 à 8 honnête ne peut donc passer la
porte**, et les pièges dont le bon cas a besoin du témoin ratent. La famille G a été validée dans une copie jetable : ma branche + les juges
de « bis » tels qu'ils étaient dans son espace (`labo/marche.py`, `labo/moteur.py`, `outils/{causalite,rejouer_ticks,reproduire,scelle,
stabilite,temoin}.py`). **À relancer après la réunion des branches.**

## 1. Points « à faire ailleurs » qui me revenaient

| Venu de | Point | Sort |
|---|---|---|
| scellé 1 | verdict inscrit par `scelle.inscrire_verdict` avant toute écriture | fait (`juger_dossier(..., inscrire=True)`) |
| scellé 2, 12 | porte 10 et livraison : verdict inscrit = liste + verdict + `.ex5` ; registre égal à celui de git ; refus comptés affichés | fait (`verdict_inscrit`, `scelle_une_fois`) |
| scellé 3 | ligne « registres et journaux prolongent leurs versions de git », `connu` exigé dès l'étape 2 | fait, avec `docs/EMPREINTES.json`, `docs/EMPREINTES_DONNEES.json` et l'état des boucles |
| scellé 4 | données gelées : complet aux portes 1, 10, 11 ; tailles seules ailleurs | fait |
| scellé 8, compteur | `niveau_prudent.json` : séries courtes, pire scénario, empreinte de `outils/stats.py` | fait |
| scellé 9, moteur | pièces faites avec d'anciens juges | refusées ; liste à refaire au § 6 |
| scellé 13 | caches vidés avant de juger | fait par la porte, une fois par programme |
| scellé 14 | empreintes des programmes de `outils/mt5/` | fait : `programmes_mt5` écrit par `verif_mt5.py`, contrôlé par la porte 1 |
| scellé 15 | pièges qui lisent le scellé ouvert : `enregistrer=True` | fait (G6 à G9, G25 à G28) |
| boucles | plateau, champion lié à son tour, comparaison refaite avec les copies, défi daté, familles par `meme_nom`, étape précédente, `ValueError` attrapées | fait |
| compteur | score recalculé comparé à `score_mesure`, `score` officiel affiché seulement | fait |
| compteur, pièces | `n_variantes` lu dans le compteur, même `sha256_decisions` partout, `n_coupes` ≥ 50, période du champion | fait : la porte passe elle-même ces valeurs aux juges |
| pièces | listes de contrôle et de voisins parmi les fichiers relancés | fait (fiche refusée sinon) |
| pièces | causalité aussi sur la zone de contrôle | fait (ligne propre) |
| pièces | regard inscrit une seule fois | fait : la première fois la porte l'inscrit, ensuite `noter_regard=False` |
| pièces | T205, bornes `{cote, raison}`, `--sans-marche` borné | fait |
| silence 2 | ordres marqués `silence` comparés au rejeu au tick, dès l'étape 2 | fait |
| silence 3, interdits | liste du testeur : colonne `silence` | exigée par la ligne 10 ; voir § 5 pour l'export |
| moteur | `calibrage_moteur_trous.json` retiré ; rapport en version 5 | fait |
| moteur | indice, période, scénario, délai, positions, empreintes du rejeu | fait |
| ailleurs | bancs de l'étape 2, `score.py`, `rejouer_ticks.py`, robot MQL5, SPN35 | pas à moi : renvoyé au § 5 |

## 2. Ce que chaque remarque devient

| Remarque | Statut | Correction | Piège |
|---|---|---|---|
| A03, T105, N202, N208 | corrigée | juges relancés sur le champion de la fiche ; rapport contraire = ligne fausse | G3, G4 |
| A18 | corrigée | qualité des données recalculée (13 indices, trous, mois manquants), pièces des étapes 2 à 8 contrôlées par leur contenu, l'empreinte des juges et celle du champion ; refaites par `reproduire.py`, ou raison écrite | G4, G20 |
| T110 | corrigée | liste exacte des noms déclarés par `tests_pieges.py`, tous attrapés, juges actuels | G20 |
| N203 | corrigée | « IDENTIQUE » exige source, rapport, liste comparée, nombre de trades et juges ; `NON_VERIFIE_DANS_MT5` exige les journaux de refus et les empreintes du rejeu | G20 |
| A04 | corrigée | lignes négociables marquées une à une ; tours jugés seulement ; preuves = rapports de tours de l'étape | G5 |
| A06, T205 | corrigée | verdict inscrit avant d'être montré ; relu = jamais accepté | G10, G25 |
| A12 | corrigée | livraison qui réévalue ; porte refermée réécrite ; zip comparé fichier par fichier | G23, G27 |
| A13 | corrigée | champion = dernier tour couronné du journal ; comparaison refaite | G4, G18 |
| A14 | corrigée | source, journal et relecture liés au fichier livré ; liste fermée d'épreuves du propriétaire | G24 |
| A19, T204, T107 | corrigée | voir § 3 | G7 |
| A20 | corrigée pour G | G3, G6, G10, G12, G13 : le bon cas passe par les vrais juges | G |
| A22 = T112 | corrigée | code 0 seulement pour « VALIDÉ » | G26 |
| A23 | corrigée | porte 1 franchissable après l'ouverture si une porte 1 d'avant est dans git | G28 |
| N02 | corrigée | progrès refusé, départ, tour sans candidat, comparaison hors de portée | G19 |
| N04 | corrigée | porte précédente relue par ses liens | G22 |
| T206 | corrigée | essais annoncés comparés au compteur ; tour fermé sans essai refusé | G4 |
| S15 | corrigée | ligne propre : Deflated Sharpe ≥ 0,95 avec `essais.nombre_variantes` ; témoin corrigé du même nombre | G4 |
| S23 | corrigée | chaque ligne est jugée à l'abri d'une erreur | G9, G21 |
| S14 | corrigée | `tester.sh` refuse toute date scellée tant que `scelle.scelle_lisible()` ne le permet pas ; seul le symbole artificiel `ESSAI_SC` en est dispensé | essai à la main (§ 4) |
| D065 (levier) | corrigée | `score.levier_du_compte(indice)` dans la porte, le verdict et la livraison | G7 |

## 3. Le verdict final

- **Témoins** : les décisions passent d'abord par `temoin.lier` (prix, stops, objectifs). Un refus, ou une panne, arrête tout avant l'inscription.
- **Frais durs** : la seconde liste doit avoir payé la surcharge dans ses prix d'entrée. Mesure avec le moteur (mêmes décisions, spread × 1,5) :
  part de la surcharge payée à l'entrée **0,500 du 1er au 99e centile**, sur USTEC, DE30 (deux mois réels, quatre profils) et sur un marché
  fabriqué. Seuil : 0,45. La baisse totale du rendement n'est qu'affichée : elle vaut 0,90 à 1,06 sur trois indices réels, mais 0,29 sur le
  marché fabriqué où la tendance est forte ; un seuil dessus refuserait un bon robot. Limite : un tricheur qui paierait à l'entrée et pas à
  la sortie des ordres fermés au temps n'est pas vu par cette ligne.
- **Voisins** : un voisin qui est la liste du champion est refusé ; les réglages viennent de la configuration, une liste donnée à part est ignorée.
- **Défaut trouvé en route** : à l'ouverture, `marche.charger` lit les jours d'avant le 1er juin, donc la zone de contrôle, et le gardien refusait :
  le verdict n'aurait **jamais** pu se calculer. Le juge déclare maintenant ce regard (`verdict_final.REGARD`), compté comme un essai.
- **Limite atteinte** : le verdict reste celui des dix lignes ; `VERDICT.md` cite en tête chaque étape concernée, la livraison le vérifie.
- **Dossier incomplet** : refusé avant tout calcul, rien n'est montré, rien n'est consommé.

## 4. Changements d'interface

- **Fiche du champion** `rapports/etape<N>/champion.json` : exigée aux portes 2 à 8 ; schéma en tête de `outils/porte.py`. Toutes les autres
  pièces (témoin, causalité, rejeu, stabilité, relance) sont refaites avec elle.
- `porte.evaluer(n, enregistrer=…)` réévalue tout ; `python3 outils/porte.py N --sans-enregistrer` n'écrit rien. Une porte qui se referme
  réécrit `porte_N.json` avec `franchie: false`.
- Lignes nouvelles : fiche du champion, champion lié à son tour, comparaison refaite, causalité sur la zone de contrôle, rejeu au tick
  dès l'étape 2, « 7. Correction du nombre d'essais », porte précédente, registres prolongés, données gelées.
- Classement des indices attendu dans `rapports/etape2/classement.json` ; `challenger.json` et `ia_contre_sans_ia.json` citent un `tour`.
- Pièces d'étape : elles portent l'empreinte des juges et celle du champion, et sont soit relancées par `reproduire.py`, soit
  `non_relancee` avec une raison d'au moins 40 caractères.
- `verdict_final` : clés `part_payee_a_l_entree`, `surcharge_payee_dans_les_prix`, `baisse_sur_surcharge` (information). Codes : 0 « VALIDÉ »,
  1 le reste.
- `verifier_livraison` : clés `juge`, `lignes`, `tout_vrai`, `partielle`, `a_faire_par_le_proprietaire`, `limites_atteintes`, `verdict`. Le
  nom de chaque fichier du zip est lié à son original (`ORIGINAUX` ; sinon `livraison/<même nom>`).
- `verif_mt5.piece_de_la_porte` écrit `programmes_mt5`. `empreintes.JUGES` : + `labo/mesures/stop_cache.py`, `labo/mesures/horaire_habituel.py`.
- `tester.sh` : code 2 et « refusee : scelle depuis le 2026.06.01 » pour une date scellée. Essayé à la main (dates scellées, d'avant,
  inversées, symbole artificiel), sans lancer MT5.

## 5. À faire ailleurs

- **bis** : garder le correctif de `iso_b` / `sec` dans `temoin.py` (§ 0) ; graine du témoin liée au champion, si le chef y tient (§ 7) ; levier par indice dans le témoin.
- **ter, important** : `boucle.compte_essais` compte les regards **bruts**. Mesuré sur le marché fabriqué avec les juges de « bis » : une seule
  évaluation de la porte 2 fait passer ce compte de 1 à 31 regards, puis 60, puis 90 aux suivantes, pour les 3 mêmes motifs (chaque
  lecture note une plage différente). `essais.nombre_variantes(2)` reste à 8, donc aucune ligne de la porte n'en est faussée, mais le nombre
  d'essais affiché gonfle. Regrouper par empreinte (« bis » le demande aussi).
- **ter** : F12, champ « bon » écrit à la main.
- **Étape 2** : écrire la fiche, les pièces et leur relance ; inscrire au compteur les essais provisoires (D073).
- **Export du robot** : colonnes `silence` (même règle que `labo.marche.traverse_silence`), `tp`, `sl_final`, `motif`, `cout_spread_frac`,
  `frais_frac` ; morceaux envoyés en moins de 10 s.
- **Qualité des données** : le script doit garder l'empreinte des juges ; `acces.meta_mois`.
- **Docs** : nombre de juges dans `docs/ETAT.md`.

## 6. Porte 1 sur le vrai dépôt

`python3 outils/porte.py 1 --sans-enregistrer` (5 s, rien d'écrit) : **fermée**. Vrai : caches, registres, fiche des 14 indices, historique,
niveau de prudence, découpage scellé. Faux, et ce qu'il faut refaire :

| Ligne fausse | À refaire, après la réunion des branches |
|---|---|
| Moteur contre le moteur au tick | `calibrer_moteur.py` : rapport au format 3, il faut le 5 |
| Moteur contre MT5 | `verif_mt5.py` : rejeu fait avec un autre moteur au tick, `programmes_mt5` absent |
| Pièges | toute la batterie : 121 pièges sur 261 déclarés sont dans le rapport, fait avec d'anciens juges |
| Juges relus | `relecture_juges.json` et les rapports qu'il cite |
| Données gelées, empreintes | les deux gels, **en dernier** |

`horaire_habituel.json` est aussi périmé (`reglage_en_vigueur`).

## 7. Décisions

- Témoin, futur, rejeu au tick et reproductibilité ne passent jamais par « limite atteinte », de l'étape 2 à l'étape 8. **À signaler :** si
  aucun bot de l'étape 2 ne bat le hasard, le projet s'arrête là.
- « Deflated Sharpe ≥ 0,95 » (S15) est une ligne négociable.
- Une preuve de contrôle ne dispense de rien : la liste de la zone de contrôle doit aussi être redonnée par le générateur.
- Le verdict est lié à la première liste inscrite ; un passage MT5 plus tard relève de `outils/analyser_demo.py`.
- Les lectures de l'élan de mai 2026 par l’épreuve finale comptent comme regards de l'étape 10.
- **Écart avec la mission :** la graine du témoin est figée (`stats.GRAINE`, dans `temoin.py` comme dans le verdict final), pas liée à l'empreinte
  du champion. Personne ne peut la choisir, et les tirages se refont à l'identique ; la lier au champion se déciderait avec « bis », partout à la fois.
- Aucun seuil d'un juge n'a été baissé pour faire passer un piège.

## 8. Pièges

**Famille G entière, dans la copie avec les juges de « bis » : 28/28 attrapés en 519 s** (machine chargée, un cœur), par la vraie commande
`python3 outils/tests_pieges.py G`. Pour tenir ce temps, un juge déjà lancé sur exactement les mêmes fichiers, réglages et regards
n'est pas relancé (`_juges_en_memoire`) ; le premier passage, lui, est toujours réel.

**Ma branche seule (sans « bis ») : 12/16**, en 108 s. Ratent G3, G25, G13, G14 : dans G3 et G25 à cause de la `KeyError` `iso_b` ; dans G13,
les 16 cas truqués sont refusés mais les 4 honnêtes aussi ; dans G14, l'ancien comptage donne 0, 1, 2 regards au lieu de 0, 2, 3 (corrigé
par « bis »). G3 raté arrête la suite de la porte (G4, G5, G18 à G23, G28) : sans étape honnête, aucun refus ne prouverait rien.

**Sur l'ancien code** (`porte.py`, `verdict_final.py`, `verifier_livraison.py` de la base, avec les juges de « bis » et des raccords : l'écriture
de la porte, la ligne abandonnée du calibrage des trous, le format des indices sans données, le regard de l'épreuve finale) :

| Piège | Ancien code | Nouveau |
|---|---|---|
| G4 tricheries à la porte 2 | 21/53 refusées ; dont passées : N202, N208, S15, T206, juges et rapports contraires | 53/53 |
| G5 limite atteinte (A04) | non concluant par le piège (l'étape honnête ne s'ouvre pas) ; essai direct : défi absent, témoin et futur **excusés** tous les trois | 12/12 |
| G7 verdict | 29/38 | 38/38 |
| G10 verdict unique à la porte 10 | aucun verdict au registre : s'arrête sur une erreur | 12/12 |
| G18, G19 champion posé à la main, faux plateau | acceptés | refusés |
| G20 porte 1 | 1/17 | 17/17 |
| G21 pièces tordues (120) | 46 plantages, des portes ouvertes | 0 et 0 |
| G22, G23 chaîne, porte refermée | pas de lien entre portes : le piège s'arrête sur une erreur | attrapés |
| G24 porte 9 | 4/9 | 9/9 |
| G25 un seul verdict | seconde liste jugée, rien d'inscrit | attrapé |
| G26 code de retour | 0 pour « NON VALIDÉ » | 1 |
| G27 livraison | 5/8 ; passée : la porte refermée (A12) | 8/8 |
| G28 après l'ouverture | porte 1 honnête refusée | attrapé |

G3 rate aussi sur l'ancien code, mais en partie parce que ma fabrique ne pose plus les rapports qu'il voulait lire : ce n'est pas une
preuve. G6, G8, G9 et G17 sont attrapés par les deux (cas honnêtes, ou défaut déjà fermé) ; G1, G2, G11 à G16 ne dépendent pas de ces trois
fichiers et n'ont pas été relancés dessus.

**Pièges réécrits** : G3, G4, G5, G6, G10, G12, G13, G14, G17 (le cas honnête passe par les vrais juges sur un marché fabriqué). Deux cas
ont changé de sens. Dans G12, la liste du champion changée se teste avec sa copie changée aussi : avec « bis », la relance compare à la
copie couronnée, et c'est la ligne « Champion lié » de la porte qui voit une liste changée seule. Dans G25, le témoin de la seconde liste
est remplacé par des tirages pris ailleurs, car ce refus ne dépend pas d'eux (gain : 30 s). Les listes de G13 et G14 portent les colonnes
devenues obligatoires et un stop à 9 % au lieu de 10 %, valeur qui tombait juste sur la limite du juge.

**Autres familles** : E et K relancées sur ma branche, 17/18. E2 rate parce qu'il ne trouve aucun fichier scellé depuis cet espace de travail ;
à relancer dans le vrai dépôt. `_refaire`, qui sert aussi à la famille I, a changé de forme : je n'ai pas relancé I (consigne), seulement
vérifié la syntaxe. **I est à relancer après la réunion.**

## 9. Ce qui n'est pas prouvé

- La porte 2 n'a jamais tourné sur un vrai champion : seulement sur le marché fabriqué. Sa durée sur de vraies données n'est pas mesurée.
- La copie de validation contient les juges de « bis » non réunis ; seule la relance après réunion fait foi.

## 10. Après la contre-vérification

Une contre-vérification indépendante du commit `009ac6b` a classé une partie des points ci-dessus « partielle ». Cette section remplace ce
que les § 2, 3, 4 et 8 disent de ces points. Tout a été essayé dans une copie jetable qui réunit ma branche, « bis » et « ter » (branche
principale) : c'est l'état après réunion.

### Ce que devient chaque reproche

| Reproche | Correction | Piège |
|---|---|---|
| Une configuration vide, ou qui oublie un réglage, passe | Ligne neuve, jamais négociable : « la configuration pilote le bot, et chaque voisin sort du même bot ». La porte relance le générateur avec la configuration du champion et doit retrouver ses décisions et ses ordres. Un réglage lu mais absent, une configuration déroulée ou copiée, un réglage caché en valeur par défaut : refus | G29, G7 |
| Voisins : la liste du champion à la taille retouchée ; commande `cp` d'un fichier du dehors | Chaque voisin est refait par le même générateur, un seul réglage changé. Une copie ne sert donc plus à rien pour le champion ni pour ses voisins | G29 |
| La fiche annonce 5 positions ensemble | Doit être égale à ce que le générateur déclare au juge du futur | G4 |
| Verdict : pièces refaites après l'avoir vu (A06) | L'empreinte de toutes les pièces et les lignes fausses sont écrites au registre (`jugement`) avant le verdict. Un autre calcul est refusé sans rien montrer, et compté | G31, G10 |
| `--sans-marche` montre un score pendant l'ouverture | Refusé tant qu'aucun verdict n'est inscrit, ou pour d'autres pièces | G32, G31 |
| Verdict : le bot n'est pas lié à l'étape 8 | Même indice, configuration, voisins et limites que `rapports/etape8/champion.json` ; générateur relancé sur la zone scellée avant tout calcul | G7, G25 |
| Lignes gardées dans `porte_N.json` jamais relues (N04) | Relues une à une par la porte suivante et par la livraison : absente, fausse sans excuse, ou contradictoire = refus | G22, G27 |
| Classement : 11 indices réduits à leur nom, un meilleur indice laissé derrière | Chaque score est refait, l'ordre aussi (règle D052) | G30 |
| MT5 « IDENTIQUE » avec la liste du moteur recopiée et un rapport « oui » (N203) | Fichier recopié à l'octet refusé ; le rapport doit contenir ses trades | G20 |
| Rapport MT5 d'une ligne écrit à la main | Le tableau « Deals » est comparé à la liste : sens, prix, minute et seconde de chaque entrée | G7 |
| Frais durs payés un ordre sur deux, ou rendus à la sortie (A19) | Vérifiés ordre par ordre, entrée et sortie (mesures ci-dessous) | G7 |
| Reculs annoncés à la fermeture (G3 rate avec « ter ») | La fabrique les annonce à l'ouverture | G3 |
| Journal de compilation, épreuves en double, preuves sans rapport (A14) | Nom exact `ScalpIA.mq5`, une seule compilation ; chaque épreuve une fois, avec sa propre preuve qui cite l'épreuve et le `.ex5` | G24 |
| Zip : rapports MT5, trades, classement, épreuves sans original ; « INVALIDÉ » (A12) | Originaux dans `rapports/etape10/epreuve/`, noms exacts, verdict lu en mots entiers | G27 |
| Essais annoncés en texte, imbriqués ou sous `n_essais` (T206) | Tous lus ; une valeur illisible est un refus | G4 |
| Raisons creuses (« --- »), preuve « x », calibration absurde | Au moins trois mots différents ; preuve = fichier existant ou phrase ; la calibration doit faire mieux que la moyenne constante | G4, G20, G24, G34 |
| `tester.sh` : 2026.05.99, date sur deux lignes (S14) | Dates lues par le calendrier ; aucune option sur deux lignes | G33 |
| Tour « candidat » fermé « RIEN DE MIEUX » (N02) | Sans trace d'un recul non annoncé : progrès caché, jamais négociable. Avec la trace écrite par la machine à boucles : le tour ne compte ni comme progrès, ni dans le plateau | G19 |

**Trouvé en route.** Un indice à historique court passait derrière tout le monde si l'on retirait le score « court » des autres ; ces scores
sont maintenant exigés (G30).

### Mesures derrière les seuils neufs

Moteur du laboratoire, mêmes décisions, spread × 1,5, mars 2025, USTEC, DE30 et JP225, trois profils (214 à 3 720 ordres communs) :

| Ordres fermés à la même seconde | Surcharge payée, entrée et sortie | Règle |
|---|---|---|
| tous, à l'entrée seule | 0,500 | ≥ 0,45 pour 98 % des ordres |
| à l'objectif | 0,000 du 1er au 90e centile | ≥ −0,05 |
| au temps | 0,73 au pire 1er centile, 1,00 au milieu | ≥ 0,70 |
| au stop | de −2,6 à 1,0 par ordre ; moyenne 0,04 à 0,58 | moyenne pas négative, à trois erreurs types près |

Ma première version de cette règle refusait **tous** ces bots honnêtes (3 à 8 % d'ordres au stop hors limite) alors que les pièges
passaient ; seule la mesure l'a montré. Avec la règle retenue, les neuf cas ont 100 % d'ordres conformes. La liste en frais durs se fait avec les
**mêmes décisions** que la liste normale, pas en relançant le générateur sur un marché plus cher.

### Changements d'interface

- **Générateur** : `f(marche, config=None)`, sans autre paramètre ; chaque réglage lu par son nom, `config["nom"]`.
- **Fiche** : un voisin peut avoir un fichier `config` à lui (modèle réentraîné).
- **Classement** : `table_long` / `table_court`, leurs `sha256_…`, `score_…` et `verdict_…` pour chaque indice.
- **Étape 9** : une preuve par épreuve, texte de `rapports/etape9/` qui cite le nom de l'épreuve et les 12 premiers caractères du `.ex5`.
- **Registre du scellé** : clé `jugement`. **`temoins.json`** : clé `reglages`.
- `verdict_final.juger_dossier` n'a plus d'argument `inscrire` : avec le marché, le verdict est toujours inscrit.
- **Zip** : `preuves/rapports_mt5/` et `preuves/trades/` portent les noms des pièces de l'épreuve.
- `tester.sh` : code 2 aussi pour une date inexistante, une fin avant le début, une option sur deux lignes.

### À faire ailleurs

- **scellé** : `inscrire_verdict` devrait recevoir lui-même les pièces et les lignes fausses. Aujourd'hui `verdict_final.py` les écrit au registre
  juste avant ; un appel direct à `inscrire_verdict` ne les écrit pas, et la porte 10 le refuse.
- **reproduire** : une commande qui lit un fichier hors du projet est encore acceptée pour les pièces autres que le champion et ses voisins.
- **Étape 2** : bancs à mettre au contrat du générateur ; classement à écrire dans `rapports/etape2/classement.json` avec ses listes.
- **Banc de tours de l'étape 2** : annoncer les reculs à l'ouverture.
- **Étape 9** : format des preuves ci-dessus.
- **Après réunion** : relancer G, puis C, D et I, que je n'ai pas lancées.

### Pièges

**Famille G entière : 34/34 attrapés en 500 s**, par `python3 outils/tests_pieges.py G`, dans la copie qui réunit ma branche et la branche
principale (`f43915b`, avec « bis », « ter » et « ter2 »). Sur ma branche seule, G ne peut pas passer (§ 0) et n'a pas été relancée.
Pour tenir sous dix minutes, un score, un contrat de générateur ou un lien déjà calculé sur les mêmes fichiers n'est pas recalculé
pendant les pièges ; le premier passage est toujours réel.

**Les mêmes pièges sur les juges de `009ac6b`** (code contre-vérifié, même copie réunie) :

| Piège | Code contre-vérifié | Code corrigé |
|---|---|---|
| G4 porte 2 | 53/58 | 58/58 |
| G7 verdict | 38/45 | 45/45 |
| G19 plateau | tour « candidat » caché accepté | refusé |
| G20 porte 1 | 17/21 | 21/21 |
| G22 chaîne | 8/13 | 13/13 |
| G24 porte 9 | 9/15 | 15/15 |
| G29 configuration et voisins | 1/7 | 7/7 |
| G30 classement | 0/7 | 7/7 |
| G31, G32 un seul calcul, rien de montré avant | seconds chiffres montrés, code 0 | refusés |
| G33 `tester.sh` | 2/7 | 7/7 |
| G34 calibration | 0/4 | 4/4 |
| G27 livraison | non concluant : l'ancien juge refuse aussi le zip honnête du nouveau format ; l'essai du contre-vérificateur (`adv5.py`) montre l'ancien trou | 17/17 |

G1 est attrapé dans les deux copies ; son échec chez le contre-vérificateur venait donc de son montage, sans que j'aie cherché où. G5 reste
non concluant sur le code d'origine (`56e1454`) : l'étape honnête ne s'y ouvre pas ; seul l'essai direct du § 8 le montre.

**Pièges réécrits** : G26 et G25 (le verdict doit être inscrit avant d'être relu), G24 et G27 (preuves et originaux au nouveau format), fabriques du
générateur, du rapport MT5 et du point de départ de l'étape 2. Aucun cas retiré.

**Réunion des branches** : un conflit, dans `outils/tests_pieges.py`. Garder l'union des deux lignes d'import ; dans `_liste_de_gains`, le stop à
`0.901` de la branche principale et le coût `4e-5` de la mienne ; puis remplacer les six `_refaire(t, 600, …)` par `_refaire(600, …)`.

### Ce qui n'est pas prouvé

- Aucun vrai champion n'est passé par ces portes. La ligne neuve relance le bot et chaque voisin mois par mois : sa durée sur cinq ans de
  vraies données n'est pas mesurée.
- Le rapport du testeur est relu dans un format fabriqué d'après celui de MT5 ; aucun vrai rapport avec des trades n'existe encore ici.
- Un chercheur qui écrirait lui-même un faux rapport complet, prix et heures compris, ne serait pas vu : la porte vérifie l'accord des
  pièces, pas la signature de MT5.
- Les nombres écrits dans le code du générateur sont affichés pour être relus ; un réglage laissé là n'est pas refusé d'office.
