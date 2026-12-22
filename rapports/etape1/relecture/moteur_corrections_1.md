# Contre-vérification des corrections « moteur » (remarques M01 à M11)

Relecteur : corr_moteur_a, sous-agent au contexte vierge. Rien n'a été modifié dans le dépôt ; ce fichier est le seul écrit.
Essais faits dans une copie de travail, sur la zone de recherche seulement.

**Le code a changé pendant la relecture.** `labo/marche.py`, `outils/rejouer_ticks.py`, `outils/tests_pieges.py` et `labo/config/moteur.json` ont été modifiés par d'autres (ancrage mensuel des coûts, rejeu mois par mois). Les autres juges cités ici n'ont pas bougé.
- Refaits sur une seconde copie, identique au dépôt à la fin de la relecture (marche.py `53bc08c2`, rejouer_ticks.py `c40d88db`) : `e1b.py`, `e5_cli.py`, `e8.py`, `e9.py` et les pièges D. Mêmes résultats.
- Faits seulement sur la version précédente : `e2`, `e2b`, `e3`, `e4`, `e6`, `e7` et les pièges C et E.
- Sorties gardées pour la seconde série dans `$E/../sorties/`. Les numéros de lignes sont ceux de la version finale.

Scripts : `/tmp/claude-0/s/414212951476/scratchpad/relecture2/corr_moteur_a/essais/` (noté `$E`), lancés depuis la copie avec `NUMBA_NUM_THREADS=1 python3 $E/<script>.py`.

## 1. En bref

- Huit remarques corrigées (M01, M02, M04, M05, M06, M07, M10, M11), trois corrigées en partie (M03, M08, M09).
- **Le moteur rapide n'est plus nettement favorable** : sur six couples indice × mois, l'écart avec le moteur au tick va de −0,055 à +0,005 spread par ordre (stops d'au moins 2 spreads).
- **Un défaut bloquant reste autour du moteur** : la porte accepte un rapport de causalité fait sur un AUTRE générateur que celui du champion (N101).
- Quatre défauts importants : le test de causalité est trompé par une mémoire ou une relecture des données (N102) et par des données rangées autrement qu'en colonnes par seconde (N103) ; les règles de fin de cotation connaissent d'avance les silences imprévisibles (N104) ; les lecteurs de ticks ne sont pas protégés par le gel (N105).

## 2. Fichiers lus

En entier : docs/REGLES.md, docs/fiches/etape_01.md, docs/DECISIONS.md ; labo/moteur.py, moteur_ticks.py, etiquettes.py, marche.py, couts.py, horaires.py, calendrier.py, barres.py ; labo/donnees/acces.py, convertir.py ; labo/config/couts.json, moteur.json, decoupage.json, horaires_fusion.json ; outils/temps.py, verif_moteur.py, calibrer_moteur.py, causalite.py, interdits.py, rejouer_ticks.py, scelle.py, essais.py ; labo/mesures/stop_cache.py.
Résumés ou en partie : calibrage_moteur.json, calibrage_moteur_trous.json, stop_cache.json, pieges.json et les 39 rapports verif_moteur (lus par script) ; outils/porte.py, verdict_final.py, score.py, empreintes.py, tests_pieges.py (parties utiles) ; rapport moteur.md (M01 à M22).
Les changements arrivés en cours de route ont été lus dans le `git diff` et contrôlés par les pièges D26 et D27, sans relecture complète.

## 3. Verdicts

| Remarque | Verdict | Preuve | Reste à faire |
|---|---|---|---|
| M01 stop serré rejeté à tort | CORRIGÉE | `e3_divers.py` : ordre fermé aussitôt, stop écrit 94,5 = prix de sortie, aucune infraction. `e6.py` : 30 listes honnêtes (stops 1,5 / 2 / 3 spreads, 5 mois, jusqu'à 6 120 ordres fermés aussitôt) : 30 OK. Piège D3. | Rien |
| M02 sorties non numpy | CORRIGÉE | `e9.py` : oracle en DataFrame, 64 écarts ; `sens` en liste, 64 écarts ; nombre seul, refus ou 126 écarts. Piège D10. | Rien |
| M03 colonnes jamais modifiées | PARTIELLE | `e9.py` : `gliss` lu 5 minutes plus tard, 47 écarts (56 sur marché habillé) ; nombre de secondes cotées à venir, 45 écarts. Mais une donnée qui n'a pas une valeur par seconde n'est ni modifiée ni refusée (`e2b.py` : 0 écart sur 128). | N103 |
| M04 trop peu de coupes | CORRIGÉE | `e2b.py`, 20 variantes par cas : triche sur 10 % des décisions vue 20/20, 5 % 19/20, 2 % 15/20 ; triche qui lit seulement T+1 à T+5 min, 18/20. Oracle sur le premier cinquième : vu. Piège D12. | La porte ne contrôle pas le nombre de coupes (`--coupes 1` passe, N101). Mémoire et relecture : N102 |
| M05 stop dans la seconde | CORRIGÉE | `e6.py` : secondes à 2 ticks, dépassement identique dans les deux moteurs (USTEC 2022-03 : 0,5473 / 0,5473 point). Tous stops : le rapide est plus sévère sur les 5 mois (0,692 contre 0,642 ; 0,180 contre 0,135 en 2025-10). Piège C10. | Rien d'obligatoire. US30 2022-03, 7 ticks et plus : 2,04 contre 2,92, mais 229 stops sur 32 262 |
| M06 fermé aussitôt | CORRIGÉE | `e3_divers.py` : un tick puis un saut donne maintenant un vrai stop sur saut (−6 au lieu de −1). `e6.py` : poids de ces ordres +0,002 à +0,012 spread par ordre envoyé (avant : +0,033), plus que compensé (écart total −0,013 à −0,041). Piège C4. | Profil toujours favorable à lui seul (+0,20 spread, 2 103 ordres) et non jugé : acceptable, une stratégie ne peut pas choisir ces ordres d'avance |
| M07 critère de calibrage | CORRIGÉE | Écart positif dans 15 mois sur 39 (avant : 38), maximum +0,0105. Rejeu au tick : 206 ordres US30 choisis parce que le rapide se trompe, +1,16 pb/j en rapide, −2,20 au tick, refusés (`e9.py`). Pièges D20 à D25. | Un biais limité à un indice peut encore se cacher : N108 |
| M08 fin de séance | PARTIELLE | Le défaut d'origine a disparu (piège D5 rejoué : attrapé). Mais la correction donne au laboratoire la connaissance des silences imprévisibles. | N104 |
| M09 zone de contrôle | PARTIELLE | `e4.py` : lecture sans regard refusée, y compris pour une seule seconde. Mais 500 lectures avec le même motif le même jour = 1 regard compté. | N106 |
| M10 faux « stop caché » | CORRIGÉE | `e6.py` : pire part d'ordres honnêtes au-delà du seuil 0,08 % (limite 1 %), contre 5,5 % avec l'ancienne règle, mars 2020 compris. Pièges D3, D4, A7. | La règle se désarme avec deux colonnes déclarées : N107 |
| M11 sortie au temps | CORRIGÉE | `e3_divers.py` : +5,0 (l'objectif) dans les deux cas essayés, avant +29. Piège C11. | Rien |

## 4. Défauts nouveaux

### N101 — BLOQUANT — le rapport de causalité n'est pas lié au champion

- **Où.** outils/causalite.py l.353-374 (`--champion` ne sert qu'à noter une empreinte) ; outils/porte.py l.161-164.
- **Défaut.** Le juge teste le générateur qu'on lui donne et colle à côté l'empreinte de la liste qu'on lui donne. Il ne vérifie jamais que ce générateur produit cette liste. La porte ne regarde ni le générateur, ni la période, ni le nombre de coupes.
- **Preuve.** `e5_cli.py` fabrique la liste d'un tricheur complet : score OK, +53,9 pb/j. Puis :
  `python3 outils/causalite.py --generateur outils.tests_pieges:gen_momentum --symbole USTEC --periode 2024-03-04 2024-03-05 --coupes 1 --champion $E/oracle.parquet --sortie $E/causalite.json`
  répond `CAUSAL {"n_coupes": 15, "n_lignes": 194}`. La condition de la ligne de porte, recalculée sur ce rapport, vaut `True`. (J'ai évalué la condition, je n'ai pas lancé une porte entière.)
- **Correction.** Comme rejouer_ticks.py : relancer le générateur sur la période du champion, exiger que chaque ordre de sa liste ait sa décision (instant, sens, objectif, stop) dans la sortie. Dans la porte : exiger au moins 50 coupes de décision et la période du champion. Ajouter le piège « bon générateur, liste d'un autre ».

### N102 — IMPORTANT — une mémoire ou une relecture des données rend un tricheur « causal »

- **Où.** outils/causalite.py l.71-133 : les copies modifiées gardent `symbole`, `debut`, `fin`.
- **Preuve.** `e2_causal.py` : oracle du projet, 64 écarts sur 128. Le même avec un résultat gardé en mémoire par (symbole, debut, fin) : `causal=True, 0/128`. Le même qui relit `marche.charger(symbole, debut, fin)` : `causal=True, 0/128`. Une mémoire de ce genre peut être posée de bonne foi pour aller plus vite. La limite est écrite dans l'en-tête, mais la triche est facile à voir.
- **Correction.** Contrôle inverse : après la coupe, la sortie DOIT changer dans la plupart des essais. Si elle ne change jamais, refuser (« le générateur ne lit pas le marché donné »). Retirer aussi `debut` et `fin` des copies modifiées. Ajouter un piège.

### N103 — IMPORTANT — données futures rangées hors des colonnes par seconde

- **Où.** outils/causalite.py l.56-68 : seules les valeurs de même longueur que `sec` sont contrôlées ; les dictionnaires sont exclus.
- **Preuve.** `e2b.py` : `marche["m1"]` = dictionnaire de bougies, oracle déclaré `causal=True, 0/128` ; deux tableaux par minute, même résultat. Le piège D14 ne couvre qu'une colonne par seconde.
- **Correction.** Liste blanche : refuser toute clé qui n'est ni une colonne connue, ni un des renseignements simples connus (symbole, scenario, multiplicateur_gliss, debut, fin, mois_absents). Étendre D14.

### N104 — IMPORTANT — l'admission et l'heure limite connaissent les silences à venir

- **Où.** labo/marche.py, `fin_cotation` (l.132) et `limites` (l.149) ; repris par outils/temoin.py l.127 et outils/rejouer_ticks.py l.221.
- **Défaut.** Un ordre est écarté, ou fermé 60 s avant, parce que la source se taira plus tard. Pour un arrêt habituel c'est une approximation ; pour un arrêt imprévu (interruptions de mars 2020) le bot réel ne peut pas le savoir. L'effet est favorable.
- **Preuves.**
  - Le juge du projet le dit lui-même : la stratégie honnête, filtrée par `limites(...)["admis"](300)`, devient `causal=False` (5 écarts, `e2b.py`).
  - `e9.py`, mars 2020, achat et vente ouverts une dizaine de minutes avant chaque silence en pleine séance, sans durée maximale : USTEC (47 silences) −1,09 spread avec la limite du laboratoire contre −8,39 avec l'heure officielle, pire cas −42 contre −385 ; US500 −0,89 contre −6,78 ; US30 −1,23 contre −8,62.
  - `e8.py`, toutes les minutes, durée maximale 300 s ou 3 600 s : le résultat moyen est embelli dans les 14 cas, de +0,003 à +0,069 spread par ordre (US30 2020-03 à 3 600 s : +0,035 ± 0,013). Plusieurs cas pris seuls ne dépassent pas le bruit ; 5 à 7 % des ordres d'une heure sont écartés.
  - Aucune porte ne lit la part des décisions écartées (D032 la promet pour l'étape 2).
- **Correction.** Séparer deux cas. Arrêt habituel : table par indice et par période, connue d'avance. Arrêt imprévu : garder l'ordre et le fermer au prix de reprise, comme le fait déjà `--avec-trous`. À défaut, faire rendre au juge le score des deux façons et garder le plus bas. Ajouter un piège « silence imprévu : la perte est comptée ».

### N105 — IMPORTANT — les lecteurs de ticks échappent au gel

- **Où.** outils/empreintes.py, listes `JUGES` et `GROUPES`.
- **Preuve.** `labo/donnees/exness.py`, `labo/donnees/alpari.py` et `labo/barres.py` : absents de `JUGES` (vérifié par script). Or labo/donnees/acces.py l.150-155 lit tous les ticks par les deux premiers : le moteur exact, le calibrage et le rejeu des champions en dépendent. On peut changer les ticks lus sans qu'aucune empreinte ne bouge.
- **Correction.** Ajouter les deux lecteurs à `JUGES` et aux groupes « moteur » et « moteur_ticks » ; ajouter aussi labo/barres.py. Le piège G1 devrait vérifier que tout module du projet importé par un juge est lui-même un juge.

### N106 — MINEUR — regards sur la zone de contrôle sous-comptés

- **Où.** outils/scelle.py l.155-170 ; outils/boucle.py l.381. Le piège E4 fige ce choix.
- **Preuve.** `e4.py` : `500 lectures, meme motif, meme jour -> 1 regard`. Le champ `lectures` est écrit, mais aucun juge ne le lit. Une boucle de réglage sur la zone de contrôle ne coûte donc qu'un essai par jour.
- **Correction.** Compter un nouveau regard quand le même mois du même indice est relu pour le même motif, ou faire refuser par la porte un nombre de lectures anormal.

### N107 — MINEUR — la règle « stop caché » croit deux colonnes déclarées

- **Où.** outils/interdits.py l.57-60 et l.84-85 ; outils/rejouer_ticks.py l.54 (ni `motif` ni `cout_spread_frac` ne sont comparés).
- **Preuve.** `e4.py` : stop affiché 2 points, pertes de 60 points : REJET. La même liste avec `cout_spread_frac=0.01` : OK ; avec `motif="stop_gap"` partout : OK. `e9.py` : une liste de champion ainsi falsifiée est reconnue « mêmes ordres ». Les pertes restent comptées dans le score, et le rejeu au tick contrôle les prix à partir de l'étape 4 : d'où MINEUR.
- **Correction.** Comparer aussi `motif` et `cout_spread_frac` dans rejouer_ticks.py ; plafonner la part de sorties « gap » ; refuser un spread déclaré très au-dessus de celui du modèle.

### N108 — MINEUR — un biais favorable limité à un indice peut passer le calibrage

- **Où.** outils/calibrer_moteur.py, `juger_mois` et `ensemble`.
- **Preuve.** `e7.py`, moteurs truqués exprès, trois mois : spread sous-payé de 4 % (+0,026 à +0,034 spread par ordre) : passe le critère de prix les trois fois ; 1 % des stops effacés (+0,008 à +0,026) : passe aussi. Spread −8 %, 5 % des stops effacés, stop payé au niveau : refusés. Entrée sans délai : refusée 2 fois sur 3. Le critère d'ensemble (+0,01) arrêterait un biais général de cette taille, pas un biais sur un seul indice (dilué par 13). La comparaison avec l'échelle a vu tous ces trucages, mais elle ne verrait pas une erreur commune au moteur et à l'échelle.
- **Situation actuelle : saine.** Le pire mois réel est à +0,0105.
- **Correction.** Ajouter un critère par indice, moyenne de ses mois ≤ +0,02 spread ; ajouter le profil « objectif serré et stop large », celui d'un scalpeur à fort win rate.

### N109 — MINEUR — prix des mois scellés lisibles par `meta_mois`

- **Où.** labo/donnees/acces.py l.167-175.
- **Défaut.** Le commentaire dit que ces fiches « ne contiennent aucun prix exploitable ». convertir.py y écrit pourtant `prix_min` et `prix_max` du mois, et la fonction n'appelle pas le gardien.
- **Preuve.** Champs relevés sur un mois de recherche : `prix_min`, `prix_max`, `spread_max`... Je n'ai ouvert aucune fiche scellée : l'effet sur un mois scellé est déduit du code.
- **Correction.** Retirer ces deux champs de la réponse pour un mois scellé verrouillé.

## 5. Réponses aux trois questions

**(i) Le moteur rapide est-il plus favorable que le moteur au tick ?** Non, sauf traces minuscules. `e1b.py`, stops d'au moins 2 spreads, délai 250 ms, spreads par ordre envoyé :

| Mois | Ordres | Tous | Objectif ≤ 2, stop ≥ 12 | Stop ≤ 2, objectif ≥ 12 | 5 % les plus agités |
|---|---|---|---|---|---|
| USTEC 2025-10 | 370 093 | −0,024 | −0,007 | −0,064 | −0,065 |
| US500 2025-10 | 369 337 | **+0,005** | **+0,005** | −0,003 | +0,007 |
| USTEC 2020-03 | 310 234 | −0,017 | +0,003 | −0,064 | −0,034 |
| US30 2022-03 | 349 056 | −0,009 | +0,003 | −0,043 | −0,030 |
| DE30 2025-04 | 273 264 | −0,043 | −0,020 | −0,105 | −0,084 |
| USTEC 2025-04 | 337 412 | −0,055 | −0,023 | −0,157 | −0,118 |

- Pires profils trouvés : US500 2025-10, minutes agitées avec objectif serré et stop large, +0,056 ± 0,024 (1 973 ordres) ; USTEC 2020-03, après un mouvement de plus de 5 spreads en 10 s dans le sens de l'ordre, +0,026 ± 0,009. Avec autant de profils regardés, quelques écarts de cette taille sont attendus par hasard.
- Une partie de la prudence vient des ordres refusés au tick (comptés 0) que le moteur rapide ferme à −1 spread. Parmi les seuls ordres exécutés au tick, l'écart va de −0,015 à +0,008.
- Secondes de décision à un ou deux ticks : pas de biais favorable (US500 2025-10 : +0,004 et +0,003).
- Avec un délai de 1 000 ms, le moteur rapide reste plus prudent en moyenne sur ces six mois (−0,002 à −0,103).

**(ii) Le critère à un seul côté peut-il cacher un biais favorable ?** Oui, jusqu'à environ +0,05 spread sur un seul indice (N108). Rien de tel aujourd'hui.

**(iii) Le test de causalité se laisse-t-il tromper ?** Peu par une triche rare : 2 % des décisions passent une fois sur quatre, pour un gain apparent faible (+4,4 pb/j, 2 % de décisions, `e8.py`). Oui par une donnée que le test ne modifie pas (N103), par une mémoire ou une relecture (N102), et surtout en présentant un autre générateur (N101).

## 6. Vérifié et trouvé correct

- Pièges relancés dans la copie : C 17/17, D 27/27 (version finale, dont D26 et D27), E 5/6. E2 échoue seulement parce que la copie n'a pas la partie scellée.
- Moyennes officielles recalculées depuis les 39 rapports : −0,0030 par ordre envoyé, −0,0006 parmi les ordres exécutés par les deux moteurs.
- L'agitation et le demi-spread d'une seconde n'utilisent que les secondes antérieures (lecture de labo/couts.py l.76-97, et test de causalité).
- Une stratégie honnête n'est pas accusée à tort (0 écart sur 126 essais).
- Frontière de la zone de contrôle : la dernière seconde de la zone de recherche est lisible, la suivante est refusée.

## 7. Limites

- Pas d'essai contre MT5. Le comportement réel du serveur sur un ordre aux niveaux déjà dépassés (refus) est supposé, comme dans le moteur au tick.
- J'ai comparé les deux moteurs sur 4 indices (USTEC, US500, US30, DE30). Pour les autres, je m'appuie sur les rapports de calibrage du projet.
- Batterie complète des pièges non relancée (familles C, D et E seulement).
- D'autres robots écrivent dans le dépôt : si `labo/marche.py` ou les juges changent encore, ces verdicts sont à revoir.
