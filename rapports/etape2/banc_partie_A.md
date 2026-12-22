# Étape 2, banc : partie A

Mis à jour après la relecture indépendante : voir « Après la relecture ». Les chiffres de la rubrique « Essais » datent d'avant.

Aucun chiffre de ce rapport ne sert à choisir un indice : la passe réelle est le protocole « essai » (USTEC, premier semestre
2020), qui ne sert qu'à vérifier le code. Les bancs complets n'ont pas été lancés (interdit par la mission).

## Ce qui a changé

| Point | État | Où |
|---|---|---|
| 1. Liste d'ordres officielle | fait | `labo/banc/etape2.py` : `simuler_par_mois`, `table_officielle`, `officiel` |
| 2. Niveau prudent | fait | `labo/banc/calculs.py` : `score_rapide`, `resume` ; variantes |
| 3. Garde des zones | fait | `labo/banc/zones.py` (nouveau), `labo/banc/jeu.py` |
| 4. Tour en une commande | fait | `labo/banc/tour_etape2.py` (nouveau) |
| 5. Compatibilité avec 2 000 USD | fait | `labo/mesures/capital.py` (nouveau), commande `mesures`, classement |
| 6. Classement | fait | `labo/banc/etape2.py` : `ranger`, `refus_de_place`, `classement` |
| 7. Essais | faits | `labo/banc/essais_banc.py` (nouveau) |

**1. Liste officielle.** Les tailles viennent de `score.plafonner_tailles` et sont écrites dans la liste ET dans
`<SYM>_<protocole>_decisions.npz`, ligne pour ligne. Les décisions brutes du banc restent dans `_proposees.npz` : la commande
peut être relancée sans rien abîmer. Sont retirées et comptées dans `_score.json` : décisions non admises, non exécutées, prises
alors qu'une position est encore ouverte, ordres sans place. Les fins de mois suivent la règle du rejeu au tick (4 jours, puis
8, 16..., jamais au-delà de la période jugée). La colonne `silence` n'est donnée que si `moteur.vers_table` accepte les
secondes cotées : pas dans cette base, automatiquement après la fusion de la correction du moteur.
`score.calculer` répond « OK » sans refus sur des listes honnêtes, fabriquées et réelles : **aucune règle du juge ne bloque**.

**2. Niveau prudent.** Plus aucun niveau écrit dans le banc ni dans les variantes (une variante qui en fixe un est refusée).
Moins de 100 journées : pas de score. La *note de sélection* des réglages, elle, se calcule même sous 100 journées (au niveau
de 1 %) : elle n'est jamais publiée comme un score.

**3. Zones.** Toute demande qui dépasse le 2025-12-01 (exclu) est refusée avant d'arriver au gardien : rien n'est lu, aucune
ligne n'est ajoutée au registre. Un mois manquant arrête le banc (avant, il était ignoré en silence).

**4. Tour.** Exemple :

    python3 -m labo.banc.tour_etape2 --pari pari.json --variante signaux_simples --indices tous --protocoles long court

Le pari (fichier JSON ou options) est inscrit avant la mesure. La grille entière de chaque indice et de chaque protocole est
comptée avant la mesure (396 essais pour `signaux_simples`, 24 pour `ia_direction`), pannes et coupures comprises, plus un essai
par banc pour la ligne des Sharpe. Le verdict vient du juge. Un tour coupé se continue avec `--reprendre ID --variante NOM`, sans
refaire ni recompter, avec le pari, les indices et les protocoles de l'ouverture. Le protocole « essai » est refusé avec les
vrais journaux.

**5. Capital.** Voir la notice de `labo/mesures/capital.py` : verdict pour 0,01 et 0,1 lot, avec levier, perte au stop et finesse
du réglage. Limite « compatible / avec réserve » : pas de lot égal à 10 % de la taille visée (convention, elle ne change
jamais le classement).

**6. Classement.** Un indice à historique court se place juste derrière le dernier indice long qu'il n'a pas battu sur la période
commune (protocole « court »). Chaque comparaison est écrite avec son protocole, sa période et les deux scores. Un indice sans
score, sans aucun trade, sans mesure de capital, ou incompatible dans les deux hypothèses ne peut être ni premier ni challenger.

**Mémoire.** Les données sont lues par morceaux de trois mois au plus et réduites aux trades de la variante avant de lire la suite.

## Essais

- `python3 -m labo.banc.essais_banc` : **72 contrôles, tous verts** (2 min 20 s).
  Marché fabriqué, sans données réelles. Le vrai code tourne partout ailleurs (coûts, jeu, moteur, juge, machine à boucles).
- `python3 -m labo.banc.essais_banc --reel`, derrière le verrou : **10 contrôles, tous verts** (74 s).

Passe réelle, USTEC, protocole « essai » (2020-01-01 à 2020-07-01), journaux dans un bac à sable :

| Banc | Réglages comptés | Trades/jour | Win rate | Score officiel (pb/j) | Verdict de la liste |
|---|---|---|---|---|---|
| `essai_signaux` | 396 | 2,50 | 44,4 % | -29,86 | OK, aucun refus |
| `essai_ia` | 24 | 16,37 | 48,4 % | -62,16 | OK, aucun refus |

- Ces deux bancs **perdent de l'argent** sur ce semestre. Ce sont des réglages de mise au point, choisis à la moyenne.
- Le moteur redonne les mêmes trades que l'échelle du banc : aucun écart sur 322 et 2 112 ordres.
- Rejeu au tick de `essai_signaux` : liste reconnue, score au tick -29,35 contre -29,86. Le juge répond « NE TIENT PAS » pour une
  seule raison : le score est négatif.
- Capital, USTEC, prix de mai 2024, stop le plus exigeant : compatible à 0,01 lot (pas de lot = 2,24 % de la taille visée),
  compatible avec réserve à 0,1 lot (22,4 %).
- Mémoire au plus haut : 1,1 Go. Lecture du protocole « long » sur USTEC (76 mois, 2 146 211 décisions, trois
  trades) : 12 s, 1,4 Go au plus haut. L'entraînement du modèle sur le protocole « long » n'a **pas** été mesuré.

Une première passe réelle a fini en rouge sur le seul contrôle « le dépôt n'a pas bougé » : j'avais enregistré un commit pendant
qu'elle tournait. Le contrôle porte maintenant sur `rapports/` et les journaux seulement, et la passe a été refaite.

## Après la relecture

Les huit défauts sont fondés. Tous sont corrigés, chacun avec un essai dans `labo/banc/essais_banc.py`.

| Défaut | Correction |
|---|---|
| D1. Protocole manquant, faux premier | Il faut à chaque indice tous ses protocoles et ses mesures. Sinon : `complet: false`, `pieces_manquantes` dit quoi, ni premier ni challenger. Sans score des deux côtés sur la période commune, personne n'est battu (`comparable: false`). |
| D2. Reprise avec d'autres indices ou un autre pari | Variante, indices, protocoles et reculs acceptés d'avance sont inscrits au journal des boucles à l'ouverture. La reprise refuse toute différence, même si le rapport du tour a été réécrit à la main. Le rapport garde ce qu'il disait avant chaque reprise. |
| D2 bis. Reculs acceptés après le verdict | Encore possible, mais inscrit à part et au journal : « acceptés après le jugement, et non d'avance ». Le pari d'origine ne change pas. |
| D3. Commande `banc` non comptée | `etape2.banc` inscrit lui-même sa grille, dans un tour ou non. Relancer la même mesure ne compte pas deux fois. Le protocole « essai » est refusé avec le vrai compteur. |
| D4. Coupure pendant un banc | La grille est inscrite avant la mesure, et les Sharpe avant l'écriture du résultat. |
| D5. Journées comptées deux fois (IA) | Une seule valeur par journée. Une journée déjà jouée en test garde sa valeur de test, car le modèle ne l'avait pas vue ; la validation, elle, sert à arrêter l'entraînement et à fixer le seuil. |
| D6. Score « TROP_COURT » classé | Seul un verdict « OK » avec un nombre fini classe un indice ; les autres finissent la liste et sont refusés aux deux premières places. |
| D7. Variante non enregistrée dans git | Le tour refuse de s'ouvrir ou de reprendre si la variante ou le code du banc diffère du dernier commit. |
| D8. Journées sans décision oubliées par le tri | Le tri compte les journées du juge, à zéro s'il n'y a pas de décision. Un pli écarté faute de données compte aussi pour zéro. |

Conséquences à connaître :
- **Un banc compte un essai de plus que sa grille** (397 et 25). Le compteur ne sait pas compléter une ligne : les Sharpe vont sur une
  seconde ligne, qui vaut au moins un essai. L'erreur est du côté prudent.
- **Les données entrent dans l'empreinte d'un banc** : reconstruire le jeu de données puis relancer un banc compte de nouveaux essais.
- **D5 rend la sélection de l'IA plus sévère** : à partir du deuxième pli, la validation ne pèse presque plus dans la note. En « long »
  2022, la note portait sur 131 journées répétées ; il n'y en a plus aucune.
- **Pour classer**, il faut lancer `banc` et `officiel` sur les deux protocoles pour les dix indices longs, et sur « court » pour les
  trois autres, puis `mesures` pour les treize.

Essais : `essais_banc` donne 102 contrôles, tous verts (170 s). Les attaques du relecteur, relancées sur le code corrigé, échouent
toutes, et ses contrôles de fuite du futur restent bons. Passe réelle USTEC, protocole « essai », derrière le verrou : 10 contrôles verts
(67 s, 1,05 Go). Scores inchangés (-29,86 et -62,16 pb/j) : il n'y a qu'un pli et aucune journée sans décision, donc ni D5 ni D8 n'y jouent.
Même passe sur US500, qui a deux journées sans décision : verte (56 s). Le tri compte maintenant 129 journées comme le juge (127
avant), et son score de signaux vaut -18,930 pour -18,925 chez le juge (-19,31 avant). D5 n'a été vu que sur marché fabriqué
et sur le calendrier des plis : le protocole « essai » n'a qu'un pli.

## Ce qui reste pour la partie B

1. Lancer `mesures` sur les 13 indices : les fichiers présents dans `rapports/etape2/mesures/`, `ia/` et `signaux/` viennent de
   l'ancien code. Les mesures n'ont pas la compatibilité avec le capital ; sans elle, aucun indice ne peut être premier.
2. Lancer les tours (`signaux_simples`, `ia_direction`) sur les vrais journaux, après la correction des portes ; surveiller la
   mémoire de `ia_direction` sur le premier indice en protocole « long » (l'entraînement s'ajoute à la lecture).
3. Lancer `officiel` sur les 13 indices et les deux protocoles, puis `classement` : un tour ne fait la liste officielle que du
   meilleur indice, le classement a besoin de toutes.
4. Écrire `rapports/etape2/champion.json` (relances pour `outils/reproduire.py`). La commande `officiel` n'a pas encore d'option
   pour écrire sa liste à un endroit choisi (`{sortie}`) : à ajouter à ce moment-là.
5. Pièces de la porte 2 : témoin au hasard, causalité, rejeu au tick, stabilité, reproductibilité, défi.
6. Relancer `essais_banc` après la fusion de la correction du moteur (colonne `silence`).

## À voir par le chef de projet

1. **Une liste vide a un score de 0**, donc bat toute liste perdante. Le banc n'en présente jamais et l'écarte de la première
   place, mais la règle du juge reste celle-là.
2. **Un premier champion peut avoir un score négatif** : la machine à boucles a accepté -29,86 comme « POINT DE DÉPART » dans le bac
   à sable. Le tour suit cette règle ; à confirmer que c'est voulu.
3. **Un indice à historique court ne peut pas battre un champion « long »** dans la machine à boucles : le juge exige les mêmes
   journées. Le tour refuse d'avance si aucun protocole demandé ne couvre celles du champion. Conséquence : si le classement
   met un indice court premier, il faudra d'abord un champion « court ».
   Tant que ce n'est pas tranché, le premier du classement et le champion de la machine à boucles peuvent différer.
4. **Le tour choisit le meilleur indice sur les journées de test** (score du tri). C'est ce que demande la mission ; ce choix parmi
   13 indices est compté dans les essais, mais le score du gagnant reste flatté. La zone de contrôle devra le confirmer.
5. **Règle de classement un peu plus stricte que D052** : l'indice court doit battre l'indice long devant lequel il se place *et tous
   ceux qui suivent*. À valider ou à écrire dans les décisions.
6. **Levier de 1:10** annoncé pour l'entité australienne sur HK50, NETH25, E35, CHINAH et CA60 : à vérifier sur le compte. Le lot
   minimal vrai reste à lire avec `outils/mt5/MesureCompte.mq5`.
7. `outils/interdits.py` refuse toute position gardée d'une séance à l'autre, silences compris, tant que la correction du moteur n'est
   pas fusionnée. Aucun cas rencontré dans la passe réelle.
8. Règle des trois mois : un banc garde en mémoire tout l'historique *réduit*. Seule la lecture brute se fait par trois mois.
9. Aucun juge n'a été modifié.
10. **`outils/essais.py` ne permet pas de compléter une ligne** (ajouter les Sharpe à une grille déjà inscrite) : d'où l'essai de plus
    par banc. Une fonction « compléter » dans ce juge le supprimerait. Rien n'est à faire si un essai de trop par banc vous convient.
11. **Le classement refuse des scores faits avec des juges différents, mais pas avec un code du banc différent.** Ne pas changer
    `labo/banc/` entre le premier et le dernier indice, sinon tout relancer.
