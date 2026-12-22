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

- **bis** : garder le correctif de `iso_b` / `sec` dans `temoin.py` (§ 0) ; graine du témoin liée au champion ; levier par indice dans le témoin.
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
- Aucun seuil d'un juge n'a été baissé pour faire passer un piège.

