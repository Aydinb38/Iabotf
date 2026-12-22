# Corrections du groupe « moteur »

Fichiers changés : `outils/rejouer_ticks.py`, `outils/verif_moteur.py`, `outils/calibrer_moteur.py`, `outils/verif_mt5.py`,
`labo/moteur_ticks.py`, `labo/calendrier.py`, `labo/couts.py`, `outils/tests_pieges.py` (familles C et D).
`labo/marche.py`, `labo/moteur.py` et `labo/etiquettes.py` n'ont pas été touchés.

**État des pièges : famille C 21/21, famille D 38/38** (chacune lancée en entier sur le code final).

**Preuve que les pièges ratent sur l'ancien code** : les nouveaux pièges ont été lancés dans une copie jetable du code de départ
(6c38257). D29 à D34, D36, D37, D38, C12 et C20 y ratent. D35 y est attrapé : il fige un comportement déjà juste (voulu), il ne
révèle pas un défaut. C1 à C11 et C13 à C19 y sont aussi attrapés : le code était juste, c'est le piège qui était aveugle. Leur
preuve est le tableau de fautes remises, plus bas. Pour lancer C14 sur l'ancien code, il a fallu retirer l'option `sans_limite`,
qui n'y existe pas.

## Remarque par remarque

### N201 — décisions que le laboratoire n'admet pas : corrigée
Le rejeu recalcule `marche.limites` pour chaque décision. Une décision non admise (courtier fermé, source muette d'habitude, durée qui
ne tient pas) ou une heure limite plus tardive que celle du laboratoire est un refus, avec le nombre. L'heure limite utilisée est
toujours celle recalculée. Piège D29 : 50 décisions prises courtier fermé, +5,6 points de gain moyen. L'ancien code ne donnait pas
cette raison ; il laissait passer sans un mot les heures limites repoussées d'une heure.

### N202 — nombre de positions : corrigée
Le rapport écrit le réglage et le nombre de positions observées ; plus de positions que le réglage est un refus. Les morceaux d'un
même ordre (même groupe, même instant, même sens) comptent pour une position et sont tous rejoués (avant, un sur deux était jeté).
Le rejeu au tick ne permet jamais plus de positions que le champion n'en a eu. Piège D30 (2 972 ordres, 5 944 morceaux).

### N204 — ticks manquants : corrigée
Les ticks relus sont comparés, seconde par seconde, à la colonne `n`. Mesure de l'égalité :

| indice, mois | ticks relus | somme de `n` | secondes et `n` égaux |
|---|---|---|---|
| USTEC 2024-02 | 1 173 957 | 1 173 957 | oui |
| USTEC 2022-03 | 1 537 756 | 1 537 756 | oui |
| DE30 2024-02 | 518 121 | 518 121 | oui |
| DE30 2022-03 | 876 371 | 876 371 | oui |
| NETH25 2024-04 | 593 995 | 593 995 | oui |
| CHINAH 2024-08 | 432 671 | 432 671 | oui |

L'égalité est exacte : la tolérance est donc zéro. Piège D31 : mois coupé au 24 (69 765 ticks en moins) et un seul tick retiré, refusés.

### N107 — colonnes non comparées : corrigée
`meme_liste` compare aussi `motif` et `cout_spread_frac`, et, si elles sont présentes, `sl_final`, `tp`, `frais_frac`, `ouvert_fin`.
Piège D32 : 6 falsifications sur 6 refusées (0 sur 6 avant).

### N206, N208 — contenu du rapport et silences : corrigées
Le rapport porte l'indice, la période, le scénario, le délai, le nombre de positions, les empreintes des deux fichiers, et le nombre
d'ordres qui ont traversé un silence imprévu avec leur résultat moyen en spreads, dans les deux moteurs. Piège D36. Une entrée mal
formée est un refus écrit, plus un plantage : piège D33.

### Blocs mensuels : corrigé
Un bloc où un ordre reste ouvert est relu avec une suite deux fois plus longue, jusqu'à la fin de la période. Piège D34 : 60 ordres,
dont 59 soldés après le changement de mois ; avec une suite de zéro jour, résultat identique à celui d'un seul tenant (l'ancien code
donnait un autre résultat).

### N108 — calibrage : corrigée en partie
Ajout d'un critère par indice : moyenne des mois, pondérée par les ordres, au plus +0,02 spread. S'y ajoutent le profil « objectif
serré, stop large » et la comparaison des ordres qui traversent un silence (option `--silences-seuls` pour les isoler).

Justification du seuil. Dans les anciens rapports, la moyenne par indice la plus haute est +0,0034 (JP225) et les erreurs types sont
au plus de 0,0051 : +0,02 est à plus de trois erreurs types, donc peu de fausses alarmes. Moteurs truqués :

| essai | moteur | mois | moyenne de l'indice | mois refusés | indice refusé |
|---|---|---|---|---|---|
| US500, 3 mois | vrai | +0,0103 ; −0,0027 ; −0,0075 | +0,0001 ± 0,0027 | 0 | non |
| US500, 3 mois | spread −4 % | +0,0742 ; +0,0307 ; +0,0385 | +0,0479 ± 0,0048 | 1 sur 3 | oui |
| US500, 3 mois | 1 % des stops effacés | +0,0303 ; +0,0294 ; +0,0132 | +0,0244 ± 0,0041 | 0 | oui |
| FR40 2024-02 | vrai | −0,0004 | −0,0004 | 0 | non |
| FR40 2024-02 | spread −4 % | +0,0386 | +0,0386 | 0 | oui |

« Refusés » s'entend sans compter l'accord avec l'échelle, qui se trompe forcément quand on ne truque que le moteur.
**Limite** : le cas « 1 % des stops effacés » n'est vu que de justesse (+0,0244 pour +0,02), et sur un seul indice. Le relecteur
mesurait +0,008 à +0,026 : sur un indice où le moteur est prudent au départ (USTEC, −0,02), cette faute peut passer. Le critère
réduit le trou, il ne le ferme pas.

Essai de bout en bout sur un indice et un mois (NETH25, 2024-04) : −0,0029 ± 0,0020, accepté. Le calibrage complet n'a pas été
relancé, et le rapport produit par cet essai n'a pas été gardé.

### N207 — recoupement avec les essais MT5 : corrigée
`verif_mt5` appelle la vraie fonction de tirage de `verif_moteur`, et dit pourquoi un recoupement est impossible (rapport absent, autre
tirage, rapport ancien). Piège D38 : 11 600 ordres exécutés des deux côtés. MT5 n'a pas été lancé.

### M13 (reste) — heure limite au tick : corrigée
`simuler_ticks` refuse des ordres sans `t_limite`, sauf `sans_limite=True`. Piège C12.

### N205, P10, P12, P14 — pièges aveugles à la vente : corrigées
Les pièges d'exécution (C1 à C11, C13 à C16) sont joués à l'achat et en miroir à la vente. C14 couvre aussi l'échelle. C15 couvre
l'arrêt dès la seconde suivante et une seconde de reprise à 50 ticks. Une faute remise à la fois, dans une copie jetable :

| faute remise | pièges qui la voient |
|---|---|
| aucune (témoin) | aucun |
| vente : objectif gagné dès la touche | C1, C14 |
| vente : stop seulement s'il est dépassé | C14 |
| vente : stop sans glissement | C9, C10 |
| vente : saut payé au niveau du stop | C3, C15 |
| vente : sortie au temps non plafonnée | C11 |
| marge d'arrondi retirée de l'échelle | C14 |
| marge d'arrondi retirée du moteur | C14 |
| échelle : saut non testé à la première seconde (défaut d'origine) | C15 |
| le même, vente seule | C15 |
| vente : gain d'un ajout jugé au prix d'exécution | C16 |
| moteur au tick sans contrôle de l'heure limite | C12 |
| position fermée dans la seconde comptée comme libre | C13 |
| Sydney sans heure d'été | C17 |
| spread fixe quand le marché s'agite | C17 |
| mois absent ignoré | C18 |
| bougies : entrée vide non traitée | C19 |
| bougies : durées interdites permises | C19 |

### M17, P9 — jours spéciaux : corrigée en partie
Piège D35 sur le vendredi saint 2021 : 32 ordres admis, 21 traversent l'arrêt, soldés 57,3 h plus tard, de −45,8 à +43,1 points ;
mêmes ordres et mêmes prix au tick.

Bord de spread : avant un arrêt imprévu, le spread n'était pas élargi, ce qui favorise le robot. Mesure sur 2021 (un ordre par minute
admise, durées de 5 et 30 minutes) :

| indice | ordres | ordres touchés | avantage des touchés | avantage sur l'année |
|---|---|---|---|---|
| USTEC, avant | 644 479 | 192 | 1,85 spread | 0,00055 spread par ordre |
| USTEC, après | 644 479 | 178 | 1,98 spread | 0,00055 spread par ordre |
| DE30 (inchangé) | 587 330 | 188 | 1,08 spread | 0,00034 spread par ordre |

L'effet est favorable au robot : la mission demandait alors de corriger. Seul ce qui est connu d'avance l'a été, pour les indices
américains : 9:15 le vendredi saint et 13:00 les demi-séances (piège C20). **Cette correction ne change presque rien** (14 ordres sur
192). Le reste vient de pannes de la source, impossibles à prévoir ; c'est une limite acceptée, cent fois sous la tolérance de 0,05.

### M18, M19, M22 — sans piège : corrigées
C17 (heure de Sydney contre `zoneinfo`, 2019 à 2026, 140 256 instants, 0 écart ; spread en marché agité), C18 (mois absent nommé), C19
(bougies : entrée vide, durées refusées).

## Changements d'interface
- `moteur_ticks.simuler_ticks` : `t_limite` obligatoire, sauf `sans_limite=True`.
- `rejouer_ticks.une_position_a_la_fois` et `table_au_tick` : options `groupe` (et `sens`) en plus. Dans la table au tick, `groupe` est le rang
  de la première décision du groupe (inchangé pour un ordre simple).
- Rapport du rejeu, champs en plus : `reglages_de_reference`, `positions_simultanees_observees`, `positions_permises_au_tick`,
  `decisions_non_admises`, `limites_trop_tardives`, `ordres_du_champion`, `silences_imprevus_traverses`, `mois_ticks_manquants`,
  `sha256_decisions`, `sha256_champion`.
- `verif_moteur` : `--avec-trous` devient `--silences-seuls` (suffixe `_silences`) ; `admission_differente` devient `silences_differents` ;
  champs `empreinte_ordres`, `silences_seuls`, `silences_traverses` en plus ; fonction `tirer_ordres`.
- `calibrer_moteur` : version 4 ; `--avec-trous` et `calibrage_moteur_trous.json` supprimés ; clés `indice` et `tolerance_indice_en_spreads`.
- `verif_mt5.recoupement_verif_moteur` rend toujours un dictionnaire, avec `impossible` si la comparaison ne se fait pas.
- `calendrier.dernieres_minutes_us` : nouvelle fonction. Le spread de `couts.facteur_horaire` change ces jours-là (indices américains).

## À faire ailleurs
- `outils/porte.py` lit encore `calibrage_moteur_trous.json`, qui n'existe plus : retirer cette pièce, sinon la porte refusera.
- `outils/porte.py` doit comparer au champion l'indice, la période, le scénario, le délai, le nombre de positions et les empreintes.
- `outils/interdits.py` refuse toute position gardée d'une séance à l'autre, même une seule : un ordre honnête piégé par un arrêt imprévu
  ferait rejeter tout le champion.
- Relancer le calibrage complet et la pièce MT5 (version et empreintes changées). Supprimer `verif_moteur_*_trous.json` et
  `calibrage_moteur_trous.json`, périmés.
- Les mesures faites sur les indices américains avant ce changement de spread diffèrent très légèrement (vendredi saint, demi-séances).

## Décisions à noter dans docs/DECISIONS.md
- Un rejeu dont il manque un seul tick est refusé : l'égalité avec la couche d'une seconde est exacte sur six mois mesurés.
- Les morceaux simultanés d'un même ordre comptent pour une seule position.
- Le calibrage juge aussi la moyenne de chaque indice, au plus +0,02 spread.
- Le spread est élargi avant 9:15 le vendredi saint et avant 13:00 les demi-séances américaines ; les pannes imprévues restent sans
  élargissement (0,0006 spread par ordre au plus, sur 2021).

Note : les lignes de fin des commits suivent la consigne d'attribution de la session, différente de celle de `CONSIGNES.md`.
