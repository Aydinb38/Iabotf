# IABot : journal de la boucle d'amélioration n°2

Ce journal suit la deuxième boucle d'amélioration du robot, lancée après les deux tests MetaTrader de l'utilisateur
(rapports « OPR1 » et « OPR2 ») et la lecture du groupe de trading qu'il suit. La première boucle
([`boucle_amelioration.md`](boucle_amelioration.md)) avait épuisé les réglages de l'OPR dynamique : 618 essais, une
seule idée candidate, refusée au regard final. Celle-ci cherche des sources de gain **nouvelles**.

Les sections 1 à 3 ont été écrites et enregistrées **avant le premier essai**.

## 1. Point de départ

### Les deux tests réels de l'utilisateur

MetaTrader 5 (serveur de démonstration MetaQuotes, symbole USTEC, dépôt 2 000 €, levier 1:30), du 27 juillet 2022
(premier trade : le serveur n'a pas de données plus anciennes) au 29 août 2024 :

| | OPR1 | OPR2 |
|---|---:|---:|
| Version du robot | ancienne (1.0) | corrigée (1.1) |
| Profil de risque | Maximum | Équilibré |
| Résultat | +3 050 € (+152,5 %) | +1 218 € (+60,9 %) |
| Par an | +55,7 % | +25,5 % |
| Trades, part de gagnants | 446, 42,4 % | 457, 42,2 % |
| Creux maximal du capital | 13,8 % | 8,3 % |
| Mois perdants | 6 sur 26 | 8 sur 26 |
| Positions gardées le week-end | 36 | 0 |

- **L'écart entre les deux vient du profil de risque, pas de la version.** Le profil Maximum engage environ deux fois
  et demie l'exposition du profil Équilibré.
- **Le vrai MetaTrader confirme l'émulateur.** Au 28 juin 2024, date de fin de mes rejeux : profil Équilibré,
  +54,6 % dans MetaTrader (413 trades) contre +52,6 % dans l'émulateur (419 trades, données Dukascopy) ; profil
  Maximum de l'ancienne version, +131,7 % contre +135,0 %.
- **La correction du vendredi est effective** : 36 positions gardées le week-end dans l'ancienne version, aucune
  dans la nouvelle.

### Ce que montre le groupe de trading

Pièces lues : 1 691 lignes de discussion (26 novembre au 30 décembre 2026), 2 images, 5 vidéos (images extraites
toutes les 3 secondes, audio transcrit sur place).

- **Méthode** : scalping manuel de « zones » sur le DAX (ouverture de 9h00), le Dow Jones et le Nasdaq (ouverture de
  15h30), parfois l'or. Vocabulaire : zone OTE (retracement de 62 à 79 %), BPR, SIBI/BISI (déséquilibres), order block,
  prise de liquidité (plus haut ou plus bas de la veille, de la semaine, de la session asiatique, de l'OPR),
  « zone + confirmation ». Les trades durent de 30 secondes à quelques minutes.
- **Taille des positions, lue sur ses captures.** Compte « de 1 000 $ » : gains de 41 à 132 $ pour des mouvements de
  0,04 à 0,11 %, soit des positions de 50 000 à 100 000 $ (levier ×50 à ×100). Compte principal : 25 à 50 lots sur le
  DAX, soit 0,6 à 1,3 million d'euros par position.
- **Résultats annoncés** : 16 jours gagnants sur 17 en décembre, +83 630 $ ; 90 à 98 % de trades gagnants. Ce sont des
  captures de son propre terminal : aucun relevé vérifié par un tiers, nature du compte (réel, démonstration, société
  de financement) non montrée.
- **Contexte** : environ un message sur deux vend un coaching payant.

Ces résultats ne peuvent être ni confirmés ni démentis. Ce qui peut l'être, ce sont les idées : les familles A du
tour 1 les codifient et les mesurent.

## 2. Règles de la boucle

1. **But** : trouver une source de gain qui s'ajoute au robot actuel, ou le réglage de risque qui fait croître le
   compte le plus vite. Mesure : ratio de Sharpe net des rendements journaliers, et ce que le candidat ajoute au
   robot à risque égal.
2. **Données** : le banc ([`tools/research/lab2.py`](../../tools/research/lab2.py)) ne lit que les fichiers coupés
   fin 2023. Mise au point (D) : de la première année complète du flux à fin 2019, soit 2014 pour les indices
   américains et 2016 pour le DAX. Validation (V) : 2020-2023.
3. **2024-2026 reste fermé.** Aucun essai de ces familles ne l'a lu. Il servira une seule fois, pour trois candidats
   au plus, avec une règle écrite ici et enregistrée avant le lancement. Une réserve : la boucle n°1 a regardé les
   positions que l'ancien robot gardait le week-end jusqu'en 2026 ; pour une idée de ce type, le regard final ne
   serait pas vierge.
4. **Coûts** : spread d'aujourd'hui, avec sa forme dans la journée (plus large à l'ouverture). Stress : spread
   doublé et 0,2 pb de glissement par ordre au marché ou stop. Une nuit gardée paie le taux au jour le jour plus
   2,5 % par an de marge du courtier (3,5 % en stress), week-end compris ; un short paie aussi les dividendes.
5. **Simulation pessimiste** : si le stop et l'objectif sont touchés dans la même minute, c'est le stop. Sur la
   minute d'entrée d'un ordre limite, l'objectif ne compte que si la minute clôture au-delà. Les données sont à la
   minute : un trade de quelques secondes ne peut pas être simulé, et aucun résultat n'en dépend.
6. **Portes**, toutes obligatoires pour un candidat :
   - P1 : Sharpe net d'au moins 0,5 sur D et sur V ;
   - P2 : Sharpe d'au moins 0,25 sur D et sur V aux coûts de stress ;
   - P3 : Sharpe positif dans 97,5 % de 2 000 tirages au sort des journées (blocs de 10 jours) ;
   - P4 : au moins 250 trades et 60 % d'années gagnantes ;
   - P5 : ajouté au robot, le Sharpe de l'ensemble monte sur D et sur V (mesure précisée en section 4).
7. **Registre** : chaque essai y laisse une ligne, échecs compris
   ([`boucle2_registre.csv`](boucle2_registre.csv)).
8. **Relecture** : tout candidat défendu est refait par un sceptique avec un code indépendant. Il vérifie le plateau
   (chaque réglage déplacé d'un cran), un placebo quand l'idée repose sur un niveau ou une zone, et la faisabilité
   dans MetaTrader.
9. **Règle d'arrêt** : deux tours de suite sans candidat accepté.

## 3. Familles du tour 1

| Code | Famille | Question posée |
|---|---|---|
| A1 | Niveaux de liquidité | Le prix réagit-il sur le plus haut ou le plus bas de la veille, de la semaine, de la session asiatique, de l'OPR, plus que sur un niveau tiré au hasard ? |
| A2 | Déséquilibres et order blocks | Entrer sur le retour dans un déséquilibre (FVG, BPR) ou un order block rapporte-t-il, frais payés ? |
| A3 | Retracements et scalps d'ouverture | Acheter le retracement de 62 à 79 % d'une impulsion, ou le premier repli après l'ouverture, rapporte-t-il ? |
| B1 | Nuit | Garder une position de la clôture à l'ouverture suivante paie-t-il, financement compris, et dans quelles conditions ? |
| B2 | Plusieurs jours | Acheter les clôtures faibles ou suivre la tendance sur quelques jours, financement compris. |
| B3 | Apprentissage automatique | Un modèle appris prévoit-il la nuit, la première demi-heure ou la séance mieux qu'une règle simple ? |
| C1 | Séance européenne du DAX | Effets réguliers de 8h00 à 17h30 : ouverture, matinée, ouverture américaine. |
| C2 | Première demi-heure américaine | De 9h30 à 10h00 à New York, avant la première décision du robot. |
| D1 | Risque | Quel réglage de risque fait croître le compte le plus vite, et à quel prix ? Probabilité de réussir un défi de société de financement. |
| E1 | Enquête publique | Ce que disent les sources vérifiables : résultats du formateur, sociétés de financement, coûts de la nuit, règles de levier. |


## 4. Précision sur P5 et règle du regard final

Écrit le 30 décembre 2026 à 19h30 UTC, les explorateurs lancés depuis quelques minutes, le registre encore vide :
aucun résultat n'avait été vu.

### La porte P5

Le banc calcule P5 « à risque égal » : le candidat pèse autant que le robot. C'est trop sévère. Sur 2020-2023 le
robot a un Sharpe de 1,86 ; un module sans lien avec lui, de Sharpe 0,6, ferait baisser l'ensemble à poids égal
alors qu'il l'améliore à petite dose. La colonne `portes` du registre garde ce calcul à risque égal, à titre
d'information. La décision utilise la mesure suivante :

- le candidat est ajouté pour **un quart du risque du robot** (écarts-types mesurés sur D et V réunis) ;
- P5 est passée si le Sharpe de l'ensemble dépasse celui du robot seul d'au moins 0,05 sur D **et** sur V.

Pour un module sans lien avec le robot, cela revient à un Sharpe d'environ 0,5 : c'est le seuil de P1. Un module
qui gagne les mêmes jours que le robot échoue, ce qui est le but.

### Le regard final sur 2024-2026

Un candidat confirmé par son sceptique est rejoué **une seule fois** du 1er janvier 2024 à la dernière séance
disponible. Il entre dans le robot si les trois conditions sont réunies :

1. seul, aux coûts de référence : Sharpe net d'au moins 0,5 ;
2. seul, aux coûts de stress : résultat net positif ;
3. ajouté pour un quart du risque du robot (mêmes écarts-types que ci-dessus, donc sans rien lire de 2024-2026) :
   le Sharpe de l'ensemble sur 2024-2026 dépasse celui du robot seul.

Autres règles :

- trois candidats au plus ; si plusieurs variantes d'une même idée sont confirmées, une seule est rejouée, désignée
  avant le regard ;
- un candidat qui échoue n'est ni retouché ni rejoué ;
- trois ans sont une période courte : un module réellement bon (Sharpe 0,8) échoue à la condition 1 environ une fois
  sur trois, et un module sans valeur la passe environ une fois sur cinq. Le regard final est le dernier de trois
  filtres, pas une preuve ;
- le réglage du risque (famille D1) n'a pas de regard final : il se choisit sur 2013-2023, et le tableau 2024-2026
  est donné pour information.
