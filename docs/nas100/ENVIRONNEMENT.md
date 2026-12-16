# Environnement et cadrage — IABot NAS100

Document de la phase 0. Il fixe ce qui a été demandé, les choix pris par défaut, les outils réellement disponibles
et ce qui n'a pas pu être fait ici.

## 1. Demande et choix par défaut

Demande de l'utilisateur : « créer un bot IA algorithmique en mode scalping sur le Nasdaq, avec sa propre stratégie,
la plus rentable possible », avec carte blanche. Aucune question n'a été posée : les points ouverts ont été tranchés
ainsi.

| Point | Choix | Pourquoi |
|---|---|---|
| Plateforme | MetaTrader 5, Expert Advisor MQL5 en un seul fichier | Convention du dépôt (robot EURUSD existant) |
| Instrument | CFD Nasdaq 100 (USTEC, NAS100, US100, USTECH…) | C'est le « Nasdaq » des courtiers MT5 |
| Style | Intrajournalier, aucune position gardée la nuit | Voir §5 : pas d'avantage mesurable en scalping de quelques secondes |
| Capital et risque | Dépôt de test 10 000, risque 0,5 % par trade (réglable) | Défaut prudent ; trois profils prévus, non livrés après l'échec du test final ([`RAPPORT_FINAL.md`](RAPPORT_FINAL.md)) |
| Courtier | Inconnu : rien n'est codé en dur | Horloge serveur, lot, niveaux de stop et mode de remplissage lus chez le courtier |
| Objectif | Espérance positive après coûts, prouvée hors échantillon | « Le plus rentable » ne se promet pas : il se mesure |

## 2. Outils disponibles ici

| Élément | État |
|---|---|
| Machine | Conteneur Linux, 4 cœurs, 15 Go de mémoire |
| Python | 3.13 avec numpy 2.5, pandas 3.0, numba 0.68, pyarrow 26, scipy 1.18 |
| Compilateur | g++ 13.3 (C++17), AddressSanitizer et UBSan |
| MetaTrader 5 / MetaEditor | **Absents** (pas de Windows ni de Wine dans ce conteneur) |
| Émulateur MQL5 du dépôt | `tools/mql5emu/` : traduit le `.mq5` en C++, le compile en mode strict et l'exécute sur les bougies M1 |
| Compte de courtier | **Aucun** : aucun ordre réel ou démo n'a été passé |

Conséquences à connaître :

- Le robot n'a **pas été compilé dans MetaEditor**. Il compile sans erreur ni avertissement dans l'émulateur
  (`-Wall -Wextra -Werror`), et une relecture dédiée a cherché les écarts avec le vrai langage MQL5
  (`docs/nas100/REVUE.md`). La première compilation dans MetaEditor reste à faire par l'utilisateur
  (`docs/nas100/GUIDE_INSTALLATION.md`).
- L'émulateur découpe chaque bougie M1 en 4 ticks (ouverture, extrêmes, clôture). La sensibilité à l'exécution réelle
  est mesurée à part, sur les ticks achat/vente (`tools/nas100/tick_replay.py`).
- Aucun test n'a été fait dans le testeur de stratégie de MT5. Le guide d'installation explique comment le refaire.

Modifications apportées à l'émulateur pour ce projet :

- symboles `USTEC`, `NAS100`, `US100` (2 décimales, contrat de 1, pas de commission) ;
- fichiers : `FileOpen` (un fichier ouvert en lecture + écriture garde son contenu, comme dans MetaTrader),
  `FileWrite`, `FileSeek`, `FileSize`, `FileTell`, `FileFlush`, `FileIsExist`, `FileDelete`, `FileClose` ;
  option `--files-dir DOSSIER` : dossier qui tient lieu de `MQL5\Files` ;
- option `--balance-op "AAAA-MM-JJ HH:MM=montant"` : dépôt ou retrait simulé en cours de test ;
- options `--slip-market P` et `--slip-stop P` : chaque ordre au marché, ou chaque stop, est exécuté P points
  (centièmes de point d'indice) moins bien que demandé, pour vérifier que le robot mesure bien le glissement ;
- option `--live-us-dst` : mode réel avec une horloge GMT exacte (heure d'été américaine). L'option `--live`
  d'origine garde son approximation par mois, pour ne pas changer la vérification du robot EURUSD ;
- option `--live-eu-dst` : mode réel avec un serveur à GMT+2, GMT+3 pendant l'heure d'été européenne (dates
  exactes), pour vérifier l'apprentissage du régime d'horloge du serveur ;
- `SeriesInfoInteger` (`SERIES_SYNCHRONIZED` vaut toujours 1 : l'historique émulé est complet, `SERIES_BARS_COUNT`) ;
- `GlobalVariablesFlush` (sans effet : les variables globales de l'émulateur sont tenues en mémoire et sauvées avec
  l'état `--save-state`) ;
- `HistoryDealSelect`, `DEAL_TYPE_BALANCE` et les autres types de mouvements de fonds, `TERMINAL_MAXBARS`,
  `ArrayInitialize` sur un tableau de taille fixe.

Les trois autres robots du dépôt se compilent toujours avec l'émulateur modifié (contrôlé le 15/12/2026, puis le
16/12/2026 après l'ajout de `SeriesInfoInteger`, de `--live-eu-dst` et de `GlobalVariablesFlush`). Leurs
scénarios n'ont pas été rejoués ici, faute de données EURUSD dans ce conteneur ; les ajouts sont inactifs par
défaut.

## 3. Données

Tout vient de dépôts publics. Le script `tools/data/fetch_nas100.sh` refait le téléchargement et l'assemblage.
Le dossier `data/` n'est pas versionné (5 Go).

| Jeu | Source publique | Période | Usage |
|---|---|---|---|
| CFD NAS100 M1 (cours acheteur, « bid ») | Barres HistData NSXUSD, dépôt `riknv/fx-m1-data` | 2011 → 2015 | Série principale |
| CFD NAS100 M1 (cours acheteur, « bid ») | `Darthh/Nasdaq-QQQ-Options-Data`, dossier `nas100-m1` | 2016 → 29/11/2026 | Série principale |
| Ticks achat/vente USTECH | `CarlosSilva1/ustech-ticks` (Hugging Face, CC BY 4.0) | 24/05/2021 → 24/05/2026 | Écart réel par minute, rejeu sur ticks |
| Contrat à terme NQ M1 | `TamaraKGreen/nq-futures-stats-research` | 06/2010 → 11/2026 | Contre-épreuve |
| Contrat à terme ES M1 | même dépôt | 12/2011 → 07/2026 | Contre-épreuve sur un autre indice |

Fichiers produits par `tools/nas100/build_data.py` et `build_ticks_m1.py` :

| Fichier | Contenu |
|---|---|
| `data/nas100/cfd_m1.parquet` | 5 347 105 bougies M1, heure de New York, 02/01/2011 → 29/11/2026, avec l'écart de chaque minute |
| `data/nas100/ticks_m1.parquet` | 1 709 180 minutes de cours acheteur (bid) et vendeur (ask), tirées de 376 millions de ticks |
| `data/nas100/nq_m1.parquet`, `es_m1.parquet` | 5,6 et 5,1 millions de bougies M1, heure de New York |
| `data/m1/USTEC_MT5.csv` | La série CFD pour l'émulateur, **coupée au 30/06/2025** (avant la réserve) : heure serveur = New York + 7 h, écart en points MT5 |
| `data/m1/USTEC_MT5_complet.csv` | La même série avec la réserve ; lue seulement par `holdout_ea.py`, après l'ouverture de la réserve |

Limites des données, à garder en tête :

- **L'écart n'est réel que sur 32 % des bougies** (1,70 million, la période des ticks). Ailleurs il est reconstruit :
  médiane de la même minute de la journée sur les 12 mois de ticks les plus proches. Le flux garde un écart presque
  constant en points (1,4 en séance), ce qui pèse lourd avant 2019, quand l'indice valait 2 200 à 7 000 points.
- **Ce flux n'est pas celui du courtier de l'utilisateur.** Écart, glissement et horaires diffèrent d'un courtier à
  l'autre. Les tests de coûts majorés (`reports/nas100/robustesse.json`) encadrent ce risque sans le supprimer.
- Les bougies sont au cours acheteur (« bid », le prix auquel on peut vendre). Le cours vendeur (« ask ») est
  reconstitué par l'écart.
- 2011 → 2015 et 2016 → 2026 viennent de deux dépôts : le raccord a été contrôlé, mais c'est une couture.
- Les pointes isolées du flux (mèches sans suite) sont reconstruites par `build_data.py`, qui en affiche le nombre.

## 4. Découpage des données (fixé avant tout test)

| Période | Rôle |
|---|---|
| 2011-01 → 2018-12 | Exploration : choix de la structure de la stratégie |
| 2019-01 → 2025-06 | Hors échantillon, en marche avant |
| 2025-07 → 2026-11 | Réserve finale (holdout) : le chargeur de données (`tools/nas100/nasdata.py`) refuse de la lire tant que `tools/nas100/holdout.py --unlock-holdout` n'a pas été lancé ; ce script ne tourne qu'une fois |

Les connaissances du modèle qui a écrit ce projet s'arrêtent en juin 2026. La partie 2026-07 → 2026-11 de la réserve
est postérieure à cette date, mais son régime de marché est connu de l'auteur par la recherche documentaire : la
réserve est « partiellement dévoilée » (`JOURNAL_ESSAIS.md` § 3.8). Ce segment est rapporté à part, à titre descriptif.

## 5. Ce que « scalping » veut dire ici

L'exploration (2011-2018, `docs/nas100/JOURNAL_ESSAIS.md` §1) n'a trouvé aucun avantage qui survive aux coûts sur des
durées de quelques secondes à quelques minutes : l'écart achat/vente y mange le mouvement attendu. Le seul candidat
retenu par l'exploration est intrajournalier (en échec au test final : `docs/nas100/RAPPORT_FINAL.md`) : environ un
trade tous les deux jours, gardé une heure et demie en moyenne, jamais la nuit. Le robot est donc un robot
**intrajournalier rapide**, pas un robot à haute fréquence.

« IA » désigne ici un modèle statistique qui s'adapte : la bande de bruit est recalculée chaque jour sur les
dernières séances, et les réglages étaient re-sélectionnés tous les six mois en marche avant, hors du robot (sans
objet depuis l'échec du test final). Un filtre appris
(apprentissage automatique) a été testé et écarté : il n'améliorait pas le hors-échantillon.

## 6. Refaire les calculs

```bash
tools/data/fetch_nas100.sh                                   # données (5 Go)
bash tools/mql5emu/build.sh MQL5/Experts/IABot/IABot_NAS100.mq5   # compilation stricte, dans tools/mql5emu/build
cd tools/nas100
python3 wf.py --no-journal                                   # marche avant 2019 → 2025-06
python3 robust.py                                            # coûts majorés, retards, voisinage, permutations
python3 tick_replay.py                                       # rejeu sur ticks réels
python3 emu_scenarios.py --emu-dir ../mql5emu/build          # 37 scénarios de panne dans l'émulateur
python3 compare_emu.py <trades.csv> --k 1.2 --sl 0.5 --nlook 60 --tp 1.0 --max-tr 2   # robot contre moteur
# 2019-2025 : robot contre moteur (signal par défaut, conventions de holdout_ea.py), puis robot seul avec tous
# ses réglages par défaut ; --out ../../reports/nas100/equivalence_emu_2019_2025.json réécrit le fichier publié
python3 equivalence_emu.py --emu-dir ../mql5emu/build
python3 verif/compare_grid.py                                # moteur contre une réécriture indépendante (verif/README.md)
```

Sans `--no-journal`, chaque configuration évaluée est ajoutée à `research/nas100/essais.csv` : ce compteur sert au
calcul du Sharpe dégonflé. La réserve finale ne s'ouvre que par `python3 holdout.py --unlock-holdout`, une seule fois,
selon le protocole écrit d'avance (`JOURNAL_ESSAIS.md` § 4).
