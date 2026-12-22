# Mission M2c — un lot de primitives pour le socle

À relire par le chef de projet au moment du lancement (rapports de M0, M2 et M2b).
Cette mission se répète : **un lot à la fois**, l'un après l'autre (tous touchent les mêmes fichiers du socle). Le lot, son
nom, ses primitives et les hypothèses qui l'attendent sont dans le texte qui t'a lancé ; ils viennent du rapport de M2b
(`rapports/etape3/preparation/construction/m2b.md`, liste des lots ; `m2b_traduction.json` ne porte que le nom du lot).
Équipe : un auteur, un vérificateur au contexte neuf, un réparateur.
Espace : `/tmp/claude-0/s/414212951476/scratchpad/wt/occ_m2c_<lot>`, branche `etape3/m2c_<lot>`. Verrou : celui du texte qui
t'a lancé. MetaTrader 5 : toujours par le lanceur du projet.

Pourquoi : 193 des 233 hypothèses d'étape 3 du catalogue demandent une mesure que le socle n'a pas encore (39 des 43 à gain
attendu « élevé » ou « moyen »). Sans ces primitives, la réserve d'occasions resterait petite.

## À lire d'abord

`rapports/etape3/preparation/missions/CONSIGNES.md` ; `docs/REGLES_PORTAGE.md` en entier (ses règles 1 à 9 du socle sont ta
loi) ; `rapports/etape3/preparation/socle_portable.md` ; tout `labo/portable/` (`primitives.py` et `Primitives.mqh`,
`variables.py`, `generer.py`, `essai_variables.py` et ses `MUTATIONS`, `essais.py`, `mutation.py`) ; le rapport de M0
(`rapports/etape3/preparation/construction/m0.md` : boucles du socle compilées et gardées, `occ_formats.py`) ; les fiches
des hypothèses de ton lot (section 3 de `docs/recherche/sources/complement_etape3.md`) ; les décisions D116, D117, D127, D137,
D139, D141 et D142.

## Règles (elles priment)

1. **Ce que le bot verra.** Une primitive ne lit que les colonnes que le juge donne à un bot : celles que
   `occ_formats.brutes_du_juge` remplit de vraies valeurs (heure, ouverture, plus haut, plus bas, clôture, nombre de ticks de
   chaque bougie d'une minute). Si une primitive du lot a besoin d'autre chose (sens des ticks, spread, second indice, volume,
   liste de dates d'annonces), ne l'écris pas : dis-le en tête de ton rapport. L'hypothèse deviendra « information
   seulement » si une forme de sa règle s'écrit avec les variables de la `TABLE`, les 12 hors de portée comprises ; sinon
   « non testable ». Ce qui se calcule depuis la date et les jours fériés déjà embarqués (fin de mois, rang du jour,
   troisième vendredi) est permis ; aucune date d'annonce n'est écrite de mémoire.
2. **Rien que la fiche et la phrase du lot.** La définition vient de la fiche citée. Là où la fiche laisse un choix (longueur,
   lissage, bord compris ou non), prends le plus simple, écris-le dans le rapport, et fais-en un **argument** de la primitive
   plutôt qu'une valeur cachée. Aucune valeur ne vient d'un souvenir de marché.
3. **Une primitive générale plutôt que dix particulières.** « Plus haut des K dernières bougies finies » sert à vingt
   hypothèses ; écris-la une fois, avec ses arguments permis dans `ARGUMENTS`. Avant d'écrire, cherche si une primitive
   existante, ou une combinaison de variables de la table, donne déjà la mesure : alors n'écris rien, et dis-le.
4. **Les règles du socle** : fenêtres en bougies finies ; de la bougie qui s'ouvre, seulement l'heure et l'ouverture ; une
   valeur qui manque reste manquante ; `float64` ; aucun état caché entre deux appels ; historique déclaré dans `PRIMITIVES`.
   Le socle garde aujourd'hui 14 journées et 2 400 bougies (`variables.historique()`). Une primitive peut demander **jusqu'à
   30 journées** si sa fiche le demande (15 ou 20 séances, par exemple) : tu le dis en tête du rapport, avec
   `variables.historique()` et `elan_jours` avant et après, et les durées de la preuve 7. Au-delà de 30 journées ou de
   2 400 bougies de fenêtre, ne l'écris pas : dis-le en tête du rapport, avec la plus longue fenêtre possible.
5. **Deux écritures, mêmes opérations, même ordre** : `primitives.py` et `Primitives.mqh`. Puis
   `python3 -m labo.portable.generer`. Jamais de retouche à la main dans `labo/portable/genere/`.
6. **Une ligne de `TABLE` par variable utile aux hypothèses du lot**, avec un nom court, en minuscules, qui dit la mesure ;
   les arguments chiffrés viennent de la fiche (cités dans le rapport), ou sont les plus petits choix qui couvrent les
   hypothèses du lot. Pas de variable « au cas où ».
7. Tu ne touches ni au langage des règles, ni à la table des signaux (c'est M2b qui traduira), ni aux juges, ni à
   `labo/banc/`. **Seule exception dans `occ_regles.py`** : si ta primitive manque par construction à des minutes connues
   d'avance (première ligne de son bloc, hors de sa séance), ajoute sa ligne à la table des absences normales (fiche de
   M2, définition 2) ; l'essai de M2 la contrôle. `occ_formats.py` : seulement si une liste de variables y est écrite en
   dur, et tu le dis. `occ_essais_socle.py` (batterie de M0) : seulement ce qui t'empêche de passer, sans rien prouver de
   moins, et tu le dis — les comptes de variables encore écrits en dur ; le contrôle « MQL5 et primitives : pas un octet
   changé », qui devient « aucune ligne d'avant n'a été changée ni retirée » (depuis `c61c796`, `git diff --numstat` ne montre
   aucune ligne retirée dans `primitives.py` et `Primitives.mqh`, et `ancienne_ecriture()` charge aussi le `primitives.py`
   de `c61c796` : une ligne ajoutée à l'intérieur d'une primitive d'avant est alors vue par l'égalité au bit ; les fichiers
   de `genere/` sont jugés par leur régénération) ; la longueur
   du petit marché de cette batterie, si elle est encore sous 60 jours civils (une primitive de 30 journées n'y aurait
   jamais de valeur). Si le réparateur de M0 l'a déjà fait (quatrième ajout à sa fiche), tu n'y touches pas.

## Ce que tu livres

Les primitives du lot dans `labo/portable/primitives.py` et `Primitives.mqh` ; leurs lignes dans `variables.py` ; une
contre-épreuve par primitive dans `essai_variables.MUTATIONS` ; si une primitive demande plus de 14 journées, une série
d'essai d'au moins 60 journées ajoutée à `labo/portable/series.py` (et son nom dans `NOMS_SERIES`, que la batterie compare) ;
s'il y a lieu, la ligne de `occ_regles.py` (règle 7) ; les fichiers produits par `generer.py` ;
`rapports/etape3/preparation/socle_portable.json`, que la batterie du socle récrit (tu l'enregistres avec ton lot) ; ton
rapport `rapports/etape3/preparation/construction/m2c_<lot>.md`.

## À prouver

1. **Égalité Python = MQL5** dans le vrai MT5 du laboratoire, au bit près, pour chaque variable nouvelle, sur les séries
   d'essai du socle (pauses, trous, valeurs manquantes, changement d'heure, début d'historique compris). Ces séries ont
   21 à 37 journées : si une primitive demande plus de 14 journées, ajoute une série d'au moins 60 journées. Le rapport
   donne, pour chaque variable nouvelle, **le nombre de valeurs présentes comparées** ; zéro sur une variable est un échec
   (deux valeurs manquantes égales ne prouvent rien). Même règle pour les 100 séries de la preuve 4.
2. **Contre-épreuve** : chaque primitive abîmée exprès fait échouer son essai.
3. **Elle ne lit pas l'avenir** : la série coupée, ou changée au hasard, après la bougie `j` donne les mêmes valeurs jusqu'à
   `j`. Et elle n'a pas d'état caché : calculée d'un bloc ou par morceaux avec son historique, mêmes valeurs. Pour une primitive
   de plus de 14 journées, les preuves 2 et 3 se font aussi sur la série de 60 journées, avec le nombre de valeurs
   présentes (l'essai « avenir » du socle tourne sur cinq séries nommées en dur : la nouvelle n'y est pas d'office).
4. **Écriture naïve** : chaque variable nouvelle comparée, sur 100 séries tirées avec une graine, à une écriture lente et
   évidente que tu gardes dans l'essai (boucles simples, aucune astuce).
5. **Le socle entier tient toujours** : `python3 -m labo.portable.essais --verrou <verrou>` finit par « TOUT TIENT » ; le
   nombre d'égalités jugées est écrit, avant et après ; les variables d'avant n'ont pas changé d'un bit (empreinte de leurs
   colonnes sur une série fixe, avant et après).
6. **Les bots et le cache suivent** : la batterie de M0 (`occ_essais_socle.py`) et celle de M2 (`occ_essais_regles.py`)
   repassent ; `elan_jours` n'a pas grandi, ou la raison est écrite ; l'empreinte du socle a changé et un cache fait avec
   l'ancienne est refusé (essai de M1, s'il est réuni).
7. **Durée** d'un appel neuf du bot avant et après (les boucles du socle se recompilent une fois) : mesurée.
8. Le tableau du rapport : primitive | phrase de la fiche | arguments | variables de la table | hypothèses débloquées.

## Ce que le vérificateur attaque

Une définition qui s'écarte de la fiche ; un choix caché (longueur, bord, arrondi) ; une primitive qui lit la bougie en
cours au-delà de son ouverture ; une valeur manquante remplacée ; une fenêtre comptée en minutes ; un écart MQL5 sur des
séries faites pour le provoquer (égalités de prix, série très courte, trou juste avant la décision, minuit, changement
d'heure) ; une variable d'avant qui a bougé ; un historique sous-déclaré ; une variable inutile aux hypothèses du lot ; une
primitive qui existait déjà sous un autre nom.

## Interdits (en plus des consignes)

Écrire une primitive que le bot ne pourra pas calculer ; un seuil ou une longueur venus de la mémoire ; retoucher
`labo/portable/genere/` à la main ; changer la valeur d'une variable existante ; traduire une hypothèse ; ouvrir une donnée
de marché de la fenêtre jugée (les séries d'essai du socle suffisent).
