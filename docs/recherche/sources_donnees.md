# Sources de ticks du projet ScalpIA (étape 1)

*Tout ce qui est écrit ici a été essayé réellement le 2026-12-18. Chaque requête réseau des sources secondaires est
tracée dans `donnees/secondaire/_journal/requetes.jsonl` ; les journaux de téléchargement sont dans `rapports/journaux/`.*

## Pourquoi des sources publiques

Le MT5 Fusion Markets ne peut pas être connecté ici (aucun compte, aucun mot de passe : §6). Le §2 dit alors :
« continue avec une source de ticks publique reconnue et les coûts annoncés ». Les prix viennent donc d'archives
publiques de courtiers régulés ; les **coûts** simulés sont ceux de Fusion (spread annoncé appliqué autour du prix
milieu, `labo/couts.py`), jamais le spread de la source.

## Tableau des sources

| Source | Adresse | Contenu | Indices de Fusion couverts | Période | Rôle |
|---|---|---|---|---|---|
| **Exness** (archive publique) | `ticks.ex2archive.com/ticks/<SYM>/<AAAA>/<MM>/Exness_<SYM>_<AAAA>_<MM>.zip` | ticks bid/ask, heure UTC à la milliseconde | NAS100, US500, US30, GER40, UK100, FRA40, EUSTX50, AUS200, JP225, HK50 (10) | 2019-08 → 2026-12 (89 mois par indice, 890 fichiers) | **source principale** de ces 10 indices |
| **Alpari** (archive publique) | `ticks.alpari.org/mt5/<SYM>/<AAAA>/<AAAAMM>_mt5_<SYM>.zip` | ticks bid/ask, un fichier texte par jour, heure du serveur | NETH25, E35 (nom Alpari `SPN35`, ancien nom `IBEX35`), CHINAH + les 10 ci-dessus | NETH25, SPN35, CHINAH : 2024-03 → aujourd'hui ; `IBEX35` : 2016-01 → 2023-11 | **source principale** de NETH25, E35, CHINAH ; **deuxième source indépendante** pour la concordance des 10 autres |
| HistData.com | pages `download-free-forex-historical-data` | barres 1 minute (bid) et ticks, 9 indices (pas de Dow Jones) | — | — | essayée (un fichier NSXUSD M1 2024) ; non retenue : Alpari donne mieux (bid **et** ask, ticks) |
| Dukascopy | — | — | — | — | **exclue** : le serveur répond 429 puis renvoie vers un espace de stockage payant avec identifiants (achat et compte interdits, §2) |

## Indice sans aucune source : CA60

Aucune archive publique de ticks n'a été trouvée pour l'indice canadien (S&P/TSX 60) :
- Exness : pas d'indice canadien dans l'archive ;
- Alpari : liste complète du dossier `mt5/` lue le 2026-12-18 (2 137 entrées, copie dans
  `donnees/secondaire/alpari/_listes/racine_mt5.html`) : aucun indice canadien (seulement une action, `R_BANK_CANADA_CFD`) ;
- HistData : pas d'indice canadien.

Conséquence : CA60 est déclaré « sans données » dans `rapports/etape1/qualite_donnees.json` et dans le classement
de l'étape 2 (avec cette raison). 13 indices sur 14 sont testés. À faire par le propriétaire s'il veut lever ce
point : exporter les ticks de CA60 depuis son MT5 Fusion (procédure dans `docs/A_FAIRE_PAR_MOI.md`).

## Heure des fichiers

- **Exness** : UTC, vérifié par le test d'heure de `outils/qualite_donnees.py` (0 mois suspect sur 82 mesurés par indice).
- **Alpari** : heure du serveur = **UTC+2 en hiver, UTC+3 en été, dates EUROPÉENNES de changement d'heure**.
  Mesure : corrélation des variations d'une minute avec Exness — US30 2024-06 : 0,988 avec un recul de 3 h ;
  EU50 2024-03 : 0,874 avec 2 h ; 2024-11 : 0,959 avec 2 h ; 2024-10 (mois du changement d'heure) : mélange 2 h / 3 h.
  La conversion (`labo/donnees/alpari.py::vers_utc_ms`) applique cette règle, puis `outils/concordance.py` la contrôle.

## Concordance des deux sources (rapport `rapports/etape1/concordance.md`)

10 indices × 2 mois (2024-06 et 2025-01), une fois les horloges alignées :
- corrélation des variations d'une minute : **0,92 à 0,99** (20 comparaisons sur 20 au-dessus de 0,90) ;
- la même corrélation retombe **sous 0,05** dès qu'on décale d'une minute ou plus (donc ni décalage d'heure, ni retard) ;
- écart de niveau médian entre les deux prix milieu : ≤ 0,17 point de base.

Les deux courtiers cotent donc le même marché à la minute près. C'est ce qui autorise à utiliser Alpari seul pour
NETH25, E35 et CHINAH.

## Qualité (rapport `rapports/etape1/qualite_donnees.md`)

Verdict **OK** sur les 13 indices : aucun mois manquant, ticks dans l'ordre (3 exceptions sur 195 millions pour US30),
doublons exacts et prix aberrants retirés à la conversion, aucun mois à l'heure suspecte, 0,5 % à 1,7 % de trous
inattendus (moins de 2 %). Les changements d'horaires de cotation du courtier source (par exemple indices européens
cotés seulement en journée en 2019-2020) sont listés dans le rapport : ce ne sont pas des erreurs, et la simulation ne
traite que lorsque Fusion est ouvert **et** que la source cote.

## Limites connues (dites clairement)

1. Les prix ne sont pas ceux de Fusion : même marché, autre courtier. Les écarts de niveau entre deux courtiers sont
   de l'ordre de 0,5 point de base (5ᵉ–95ᵉ centiles), ce qui est petit devant les objectifs d'un trade mais pas nul.
   La vérification sur les vrais ticks de Fusion est dans `docs/A_FAIRE_PAR_MOI.md`.
2. Le nombre de ticks par seconde dépend du courtier et de l'année (Exness : environ 1 tick/s jusqu'en 2024, jusqu'à
   12 par seconde en 2026). Le moteur travaille sur des barres d'une seconde qui gardent l'ouverture, le plus haut, le
   plus bas et la clôture de chaque seconde ; il est vérifié contre le moteur exact au tick
   (`rapports/etape1/calibrage_moteur.json`, 13 indices dans la tolérance de 5 % du spread).
3. NETH25, E35 et CHINAH n'ont que 21 mois de zone de recherche (2024-03 → 2025-11) contre 76 pour les autres ; pour E35,
   l'ancien symbole `IBEX35` d'Alpari permet de remonter plus loin (téléchargé à part, voir le journal des décisions).
4. Les mois scellés (à partir de 2026-06) des indices Alpari ne sont **pas téléchargés** : le téléchargeur les refuse.
   Ils ne le seront que si l'un de ces indices gagne et que le scellé est ouvert à l'étape 10.

## Règles de politesse appliquées (dans le code, à ne pas retirer)

Une seule requête à la fois, pause d'au moins 5 secondes entre deux requêtes vers le même site, identité honnête du
programme (pas de faux navigateur), aucun compte ni clé, arrêt immédiat sur un refus (HTTP 401, 403, 407, 429, 503),
reprise sans retélécharger ce qui est déjà là. Aucun refus n'a été rencontré sur Exness, Alpari et HistData.
