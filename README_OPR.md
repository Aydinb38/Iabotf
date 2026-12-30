# IABot OPR v1.1 : robot de trading autonome sur le Nasdaq 100 (MetaTrader 5)

Expert Advisor **entièrement automatique** qui trade l'**OPR** (« Opening Range » : le range d'ouverture de Wall Street,
15h30 à Paris) sur le **Nasdaq 100** (US100, USTEC ou NAS100 selon le courtier). Un seul graphique, rien d'autre à
configurer. Une fois lancé, il fait tout seul :

- il **calcule chaque jour sa zone d'ouverture** : elle part du cours d'ouverture de Wall Street et s'élargit au fil de
  la séance de la distance que le prix a parcourue, à la même heure, pendant les 14 séances précédentes ;
- il **décide toutes les 30 minutes**, de 16h00 à 21h30 (heure de Paris), sur bougie clôturée :
  - cassure par le haut : achat ;
  - cassure par le bas : vente ;
  - prix dans la zone : rien ;
- il **laisse courir les gains** et sort quand le prix revient dans la zone ou repasse son prix moyen de séance ;
- il **ajuste la taille à la volatilité du moment** : position plus petite quand le marché est nerveux ;
- il pose **un stop de protection chez le courtier** sur chaque position ;
- il **ferme tout avant la clôture** : aucune position gardée la nuit ni le week-end, donc aucun frais de financement,
  même chez un courtier qui arrête l'indice plus tôt le vendredi ;
- il connaît le **calendrier de Wall Street** (jours fériés, demi-séances, heure d'été) et retrouve seul l'heure de
  votre courtier, règle d'heure d'été comprise ;
- il affiche le **gain du mois en cours et du mois précédent**, et le **coût réel de ses exécutions** ;
- il protège le capital : perte journalière max, coupe-circuit, filtre de spread.

> Fichier à installer : [`MQL5/Experts/IABot/IABot_OPR.mq5`](MQL5/Experts/IABot/IABot_OPR.mq5)
> Graphique : **Nasdaq 100 (US100 / USTEC / NAS100), M5**. Compte hedging ou netting.

---

## ⚠️ À lire avant tout

- **Aucun robot ne garantit des gains.** « Un maximum tous les mois » n'existe pas : sur 14 ans de test, ce robot gagne
  **environ 2 mois sur 3**. En profil Équilibré, le pire mois est de -9 %, trois années sur quatorze finissent
  légèrement dans le rouge (2013, 2016 et 2019), et le capital est déjà resté 17 mois sans nouveau sommet.
- Tous les chiffres viennent de simulations minute par minute sur **14 ans de cotations réelles** de l'indice
  (2013-2026) : un moteur de recherche en Python, et le **vrai code du robot** exécuté dans un émulateur. Les deux
  prennent les mêmes trades à plus de 99 %. Ce sont des **backtests**, pas des gains réels : ce robot n'a encore aucun
  historique en compte réel.
- Les réglages ont été choisis **sans jamais regarder les années 2024-2026**, puis figés, puis testés **une seule
  fois** sur ces trois années. C'est le chiffre le plus honnête : **+17 % par an** en profil Équilibré, avec un creux
  maximal de 16 %.
- Commencez **sur un compte démo**, pendant plusieurs mois, et comparez la ligne « Coût constaté » du panneau aux
  hypothèses des tests (§7).

## Version 1.1 : ce que votre backtest MetaTrader a changé

Votre test dans le vrai MetaTrader (USTEC, MetaQuotes-Demo, du 27/07/2022 au 28/06/2024, 2 000 €, profil Maximum :
+131,7 %, 402 trades, creux 13,8 %) a révélé trois défauts que mes simulations ne pouvaient pas voir, parce qu'ils
dépendent du courtier. Ils sont corrigés.

| Défaut | Ce qui se passait | Correction |
|---|---|---|
| Le vendredi, ce courtier arrête l'indice avant l'heure où le robot ferme tout | 34 positions sont restées ouvertes tout le week-end, avec leur seul stop. | Le robot lit les horaires du courtier et ses cotations des dernières semaines, et ferme 5 minutes avant lui. |
| Heure d'été du serveur | Ce serveur suit la règle européenne, le réglage par défaut était la règle américaine. Environ 4 semaines par an, tout était décalé d'une heure. | Le robot contrôle la règle dans les cotations et la corrige seul (§11). |
| Taille arrondie à la baisse | Sur un petit compte, le robot prenait moins de risque que le profil choisi. | Arrondi au lot le plus proche, sans jamais dépasser le plafond du profil. |

Ces trois corrections ont ensuite été relues par des relecteurs indépendants chargés de les prendre en défaut (§13).
Ils y ont trouvé neuf défauts, tous dans mes corrections et aucun dans la stratégie. Le plus sérieux : sur des
cotations incomplètes, le contrôle de l'heure d'été pouvait remplacer une règle juste par une fausse. Huit sont
corrigés et ont leur test automatique ; le neuvième ne concerne qu'un indice non américain (§14). Une dernière passe,
sur ces corrections-là, a trouvé deux défauts mineurs de plus : corrigés et testés eux aussi (§13), à un cas étroit
près (§14).

**Avant et après, sur la période de votre test et dans les conditions de votre courtier** (émulateur, 2 000 €, lot
minimum 0,1) :

| Profil | Ancien robot | Ancien robot, mis à la bonne heure | Robot corrigé | Creux max avant → après | Positions gardées la nuit ou le week-end |
|---|---:|---:|---:|---:|---:|
| Prudent | +19,0 % | +16,4 % | **+24,4 %** | 2,8 % → 3,8 % | 39 → 0 |
| Équilibré | +50,0 % | +46,8 % | **+52,6 %** | 6,8 % → 7,3 % | 40 → 0 |
| Dynamique | +87,4 % | +78,7 % | **+89,0 %** | 11,2 % → 10,8 % | 40 → 0 |
| Maximum | +135,0 % | +114,9 % | **+130,2 %** | 14,2 % → 14,2 % | 40 → 0 |

L'émulateur retrouve votre test avec l'ancien robot : +135,0 % et 409 trades, contre +131,7 % et 402 trades dans
MetaTrader, avec 34 positions du vendredi gardées le week-end dans les deux cas.

**Ces corrections ne font pas bondir ce backtest-là.** Je préfère le dire plutôt que de l'embellir :

- **L'horloge fausse a eu de la chance sur ces deux ans** (deuxième colonne) : à la bonne heure, l'ancien robot y
  aurait fait moins. Sur 14 ans c'est l'inverse : 10 000 $ deviennent 89 088 $ avec l'heure fausse et 111 481 $
  avec la bonne.
- **La taille juste rapporte 6 à 15 points selon le profil** (de la deuxième à la troisième colonne). Le gain et le
  creux montent ensemble : c'est le risque que vous aviez choisi, enfin pris en entier.
- **Les positions du week-end étaient un pari que personne n'avait choisi.** Sur votre test, elles ont coûté 88 €. Sur
  14 ans de simulation, 55 % sont gagnantes, mais un seul week-end (le krach du 4 au 7 avril 2025) fait 42 % de leur
  gain, et la pire coûte 2,5 % de la valeur de la position sans que le stop puisse rien y faire.

**La stratégie ne change pas.** J'ai cherché à l'améliorer avec une boucle de 618 essais, chacun jugé par les mêmes
contrôles automatiques puis attaqué par un relecteur indépendant
([journal](results/opr/boucle_amelioration.md)). Une seule idée a tout passé sur 2013-2023. Testée une seule fois sur
2024-2026, comme annoncé d'avance, elle y fait moins bien que la version actuelle (+12,9 % par an contre +17,0 %) :
elle est refusée. Je n'ai pas trouvé de moyen honnête de gagner plus sans risquer plus.

**Ce qui fait vraiment gagner plus**, par ordre d'effet :

1. le **profil de risque** (§6) : le gain et la perte montent dans la même proportion ;
2. les **frais du courtier** (§7) : un spread de 1 pb au lieu de 0,5 coûte 2 à 3 points de rendement par an ;
3. la **vitesse d'exécution** (§7) : une minute de retard coûte un tiers du résultat du test final.

## 1. La réponse en bref

| Question | Réponse | Pourquoi |
|---|---|---|
| Quel indice ? | **Nasdaq 100** | Sur 8 indices testés avec exactement les mêmes règles, c'est le seul gagnant sur les trois périodes de test (§4). Les tests indépendants le classent aussi premier. |
| Quelle méthode ? | **OPR dynamique** | L'OPR classique (bougie 15h30-15h45, objectif 2R) ne gagne rien de fiable une fois les frais payés. La version dynamique fait mieux sur chaque période, avec les frais normaux comme avec des frais durcis (§2). |
| Combien ? | **+17 % par an** sur le test final, en profil Équilibré | De +8 % (Prudent) à +34 % (Maximum) par an sur 2024-2026, avec un creux maximal de 8,5 % à 30,5 % (§6). |
| Tous les mois ? | **Non : 64 % de mois gagnants** | Mois médian +1,7 % en profil Équilibré ; environ 1 mois sur 3 est perdant. |

![Courbe de capital et rendement de chaque mois](results/opr/US100_capital.png)

## 2. Ce que disent les experts de l'OPR, et ce que montrent les tests

### Ce qui est enseigné en France

Les formateurs les plus suivis, les courtiers (Admirals, WH SelfInvest) et les sociétés de financement (FTMO) décrivent
à peu près la même méthode :

- **Le range** : plus haut et plus bas de la première bougie M15 après l'ouverture de Wall Street, soit 15h30-15h45 à
  Paris. Variante du matin sur le DAX : 9h00-9h15.
- **L'entrée** : en M5, après une clôture hors du range. Trois écoles : entrer sur la cassure, attendre un retour sur la
  borne (« retest »), ou jouer la fausse cassure (« réintégration »).
- **Le stop** : derrière la borne ou la bougie de cassure, souvent 10 à 30 points sur le Nasdaq.
- **L'objectif** : 2R ou plus, avec passage à break-even à +1R.
- **Les indices** : Nasdaq 100 et Dow Jones surtout, puis DAX et S&P 500.

Les taux de réussite annoncés dans les titres de vidéos (72 %, 84 %, 91 %) ne s'appuient sur **aucun test
reproductible** : la recherche n'en a trouvé aucun. Dans mes tests, la version la plus enseignée gagne 40 à 44 % du
temps sur le Nasdaq.

### Ce que montrent les tests indépendants

- Les réplications sérieuses donnent à l'OPR classique un avantage **brut de 0 à +0,14 R par trade**, et **à peu près
  zéro une fois les frais payés** sur les CFD d'indices. Il est négatif de 2010 à 2017 et plutôt positif de 2018 à 2025.
- Le **Nasdaq 100 arrive premier** dans les comparaisons entre indices, sans avance statistiquement nette sur le DAX.
- Les tests ne confirment **ni le retest, ni les stops très serrés, ni le break-even, ni l'objectif fixe à 2R**. Dans le
  test du courtier WH SelfInvest (futures Nasdaq, 2023-2025), l'entrée directe sur la cassure rapporte environ 3 fois
  plus que le retest.
- La variante la mieux documentée est l'**OPR dynamique** (« noise area ») de Zarattini, Aziz et Barbon (2024), dans
  l'esprit de l'« opening range breakout » d'origine de Toby Crabel. Depuis sa publication, elle ne gagne plus rien sur
  le S&P 500, mais elle a continué de fonctionner sur le Nasdaq : une réplication indépendante sur CFD US100 donne
  +12,8 % par an de mai 2024 à novembre 2026.
- La recherche n'a trouvé **aucun compte réel vérifié, gagnant sur plus de 6 mois, avec un robot OPR**. Aucune source
  ne soutient l'idée d'un gain tous les mois.

### Ce que donnent mes propres tests

Mêmes données M1, mêmes frais, mêmes périodes pour tout le monde (détail :
[`results/opr/opr_classique.md`](results/opr/opr_classique.md)). Le ratio de Sharpe mesure la régularité du gain : plus
il est haut, mieux c'est ; en dessous de 0,5, on ne distingue plus la stratégie du hasard.

| US100, ratio de Sharpe | 2013-2019 | 2020-2023 | 2024-2026 |
|---|---:|---:|---:|
| **OPR dynamique (retenu)** | **1,06** | **1,86** | **1,17** |
| Classique : range 15 min, ordre stop sur la borne, objectif 2R (la plus enseignée) | 0,09 | 0,78 | 0,84 |
| Classique : range 15 min, clôture M5 hors du range, objectif 2R | -0,19 | 0,88 | 0,74 |
| Classique : range 30 min, ordre stop, objectif 2R | -0,20 | 1,00 | 0,93 |
| Classique : range 60 min, ordre stop, objectif 2R | -0,17 | 0,91 | 0,50 |
| Classique : range 5 min, sens de la première bougie, sortie en fin de séance | 0,66 | 0,74 | 0,79 |
| Classique : range 5 min, ordre stop, stop au milieu du range | 1,04 | 0,79 | 0,65 |

Avec des frais durcis (spread de 1 pb et 0,5 pb de glissement sur chaque ordre) :

| US100, ratio de Sharpe, frais durcis | 2013-2019 | 2020-2023 | 2024-2026 |
|---|---:|---:|---:|
| **OPR dynamique (retenu)** | **0,51** | **1,46** | **0,73** |
| Meilleure variante classique de chaque période | 0,41 | 0,76 | 0,60 |
| Classique : range 15 min, ordre stop, objectif 2R | -0,39 | 0,56 | 0,47 |
| Classique : range 5 min, sens de la première bougie | 0,10 | 0,35 | 0,43 |

Ce qu'il faut en retenir :

- L'OPR classique de 15 minutes **ne gagnait rien avant 2020**. Depuis, il est positif sur le Nasdaq, mais jamais de
  façon statistiquement nette (t entre 1,2 et 2,0).
- Les variantes à range de 5 minutes ont un stop très serré (10 à 16 pb du prix). Leur avantage **fond dès que les
  frais montent**, parce que les frais se comptent en fraction du risque.
- Sur une carte de 144 variantes classiques par indice (2013-2019, spread actuel), le gain médian est **négatif sur
  tous les indices**, et 2 variantes sur 144 seulement sont significatives sur le Nasdaq : pas plus que ce que le hasard
  produit ([`results/opr/a_map.csv`](results/opr/a_map.csv)).
- L'**OPR dynamique fait mieux que toutes les variantes classiques, sur chaque période**, avec les frais normaux comme
  avec les frais durcis.

Le mode « OPR classique » reste disponible dans le robot (paramètre « Méthode ») pour comparer dans le testeur MT5.

## 3. La méthode retenue : l'OPR dynamique

L'idée : en début de séance, le prix s'agite autour de son cours d'ouverture sans direction. C'est du bruit. Quand il
s'éloigne de l'ouverture **plus que d'habitude à cette heure-là**, c'est qu'une tendance s'installe pour la journée, et
le robot la suit.

1. **Ouverture.** À 9h30 New York (15h30 à Paris), le robot note le cours d'ouverture et la clôture de la veille.
2. **Zone de bruit.** Pour chaque demi-heure de la séance, il calcule de combien le prix s'était écarté de son
   ouverture, en moyenne, à la même heure pendant les **14 séances précédentes**. La zone va :
   - du plus bas (ouverture, clôture de la veille) diminué de cet écart ;
   - au plus haut (ouverture, clôture de la veille) augmenté de cet écart.

   Elle s'élargit donc au fil de la journée, et elle est plus large quand le marché est agité.
3. **Décision toutes les 30 minutes**, de 10h00 à 15h30 New York (16h00 à 21h30 à Paris), sur la clôture de la bougie
   M1 précédente :
   - clôture **au-dessus** de la zone et au-dessus du prix moyen de la séance : **achat** ;
   - clôture **en dessous** de la zone et en dessous du prix moyen : **vente** ;
   - sinon : rien.
4. **Sortie suiveuse**, vérifiée aux mêmes moments : la position est fermée quand le prix revient dans la zone ou
   repasse du mauvais côté de son prix moyen de séance. Le robot peut reprendre position plus tard dans la journée, dans
   un sens ou dans l'autre.
5. **Fin de séance.** Tout est fermé à 15h55 New York (21h55 à Paris ; 12h55 New York les jours de demi-séance), ou
   5 minutes avant l'arrêt du courtier les jours où il s'arrête plus tôt (§10).
6. **Taille de la position.** Valeur de la position = capital × (volatilité visée ÷ volatilité journalière de l'indice),
   plafonnée par le profil. En profil Équilibré : 2 % visés, plafond à 4 fois le capital, soit 2,1 fois en moyenne.
7. **Stop de protection** chez le courtier, à une distance égale à la volatilité journalière de l'indice (environ 1 %
   du prix). Il sert de filet de sécurité : il n'est touché que sur 1 % des trades. Un trade stoppé coûte environ la
   volatilité visée (2 % du capital en profil Équilibré), et jusqu'à un tiers de plus sur un petit compte, où la
   taille est arrondie au lot le plus proche (§11).

Ce que cela donne en pratique (2013-2026, profil Équilibré) :

| | |
|---|---|
| Trades | environ 210 par an ; 4 jours de bourse sur 10 restent sans trade |
| Trades gagnants | 40 % (les gains sont plus gros que les pertes : profit factor 1,30) |
| Gain moyen par trade | +4,5 pb du prix, frais payés (environ 12 points d'indice) |
| Durée d'un trade | 1 heure en médiane, 1 h 50 en moyenne |
| Sorties | 65 % sortie suiveuse, 34 % fin de séance, 1 % stop de protection |

Les réglages (14 séances, zone ×1, décisions toutes les 30 minutes, volatilité visée de 2 % avec plafond ×4) sont
**ceux de l'étude publiée**, pas des valeurs optimisées par moi. Trois adaptations seulement, toutes liées à
l'exécution sur CFD : la fermeture à 15h55 au lieu de 16h00, le stop de protection, et un prix moyen de séance calculé
sans les volumes (ceux des CFD ne sont pas fiables).

## 4. Pourquoi le Nasdaq 100

Les mêmes règles, sans aucun réglage propre à chaque indice, avec le spread actuel de chacun
([`results/opr/US100_rapport.md`](results/opr/US100_rapport.md), section 9) :

| Indice, ratio de Sharpe | 2013-2019 | 2020-2023 | 2024-2026 | Verdict |
|---|---:|---:|---:|---|
| **US100 (Nasdaq 100)** | **1,06** | **1,86** | **1,17** | **gagnant sur les trois périodes** |
| US500 (S&P 500) | 0,30 | 1,65 | 0,31 | irrégulier |
| US30 (Dow Jones) | 0,10 | 0,27 | 0,23 | presque rien |
| US2000 (Russell 2000) | -0,87 | -1,01 | -0,81 | perdant |
| GER40 (DAX) | -0,03 | 0,19 | 0,97 | irrégulier |
| FRA40 (CAC 40) | -0,58 | -0,76 | -0,67 | perdant |
| UK100 (FTSE 100) | 0,03 | -1,10 | -0,07 | perdant |
| JP225 (Nikkei 225) | 0,23 | 1,11 | -0,09 | irrégulier |

Les indices européens ont aussi été testés sur la séance de Wall Street : aucun ne tient sur les trois périodes.
Le Nasdaq est aussi l'indice le moins mauvais avec l'OPR classique, et le plus souvent cité par les formateurs : les
trois sources vont dans le même sens.

Le robot fonctionne techniquement sur US500 et US30 (vérifié), mais **les tests ne le recommandent que sur le Nasdaq**.

## 5. Résultats (profil Équilibré, réglages par défaut)

Hypothèses : spread de 0,5 pb du prix (environ 1,4 point d'indice, le niveau actuel des bons courtiers), sans
glissement, gains réinvestis. Rapport complet : [`results/opr/US100_rapport.md`](results/opr/US100_rapport.md).

**Par période**

| Période | Rôle | Trades | Gagnants | Profit factor | Rendement annuel | Sharpe | Creux max | Mois gagnants | Pire mois |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 2013-2019 | mise au point | 1 414 | 37,5 % | 1,27 | +14,8 % | 1,06 | 17,5 % | 59 % | -9,3 % |
| 2020-2023 | validation | 898 | 43,8 % | 1,34 | +27,2 % | 1,86 | 7,9 % | 73 % | -3,8 % |
| **2024-2026** | **test final, jamais vu** | **634** | **39,9 %** | **1,30** | **+17,0 %** | **1,17** | **16,4 %** | **64 %** | **-8,0 %** |

Le chiffre de 2020-2023 est flatté par un hasard favorable sur la minute de fermeture : comptez plutôt un Sharpe de
1,65 sur cette période (§7).

**Par année**

| Année | Rendement | Creux max | Mois gagnants | | Année | Rendement | Creux max | Mois gagnants |
|---|---:|---:|---:|---|---|---:|---:|---:|
| 2013 | -3,0 % | 14,6 % | 4/9 | | 2020 | +23,4 % | 7,9 % | 8/12 |
| 2014 | +26,2 % | 8,4 % | 9/12 | | 2021 | +33,6 % | 6,5 % | 9/12 |
| 2015 | +15,9 % | 10,1 % | 7/12 | | 2022 | +20,6 % | 4,9 % | 8/12 |
| 2016 | -0,8 % | 17,5 % | 6/12 | | 2023 | +31,4 % | 5,3 % | 10/12 |
| 2017 | +22,2 % | 7,0 % | 7/12 | | **2024** | **+32,1 %** | 5,7 % | 10/12 |
| 2018 | +52,7 % | 9,8 % | 9/12 | | **2025** | **+6,3 %** | 16,4 % | 5/12 |
| 2019 | -0,0 % | 7,9 % | 6/12 | | **2026** | **+13,4 %** | 7,2 % | 8/12 |

**Mois par mois (%)**

| Année | janv | févr | mars | avr | mai | juin | juil | août | sept | oct | nov | déc |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 2013 | -6,8 | 4,4 | | | | -2,1 | -4,2 | -4,7 | -1,9 | 4,4 | 6,4 | 2,4 |
| 2014 | 3,1 | 3,9 | 2,2 | 6,5 | 0,4 | 1,1 | 7,6 | -2,9 | 5,4 | 4,9 | -5,9 | -2,0 |
| 2015 | -2,3 | -0,1 | 8,0 | -1,0 | 2,9 | 4,7 | 0,7 | 3,4 | -3,1 | -4,1 | 4,7 | 1,7 |
| 2016 | -2,5 | 1,5 | 3,9 | -0,6 | 4,7 | -9,3 | -1,2 | -5,6 | 7,7 | -4,4 | 3,3 | 2,8 |
| 2017 | -2,9 | 0,2 | 6,0 | -4,5 | 4,2 | 14,4 | -0,9 | 5,8 | -2,6 | 2,4 | 2,6 | -3,0 |
| 2018 | 6,1 | 3,4 | 6,9 | 4,5 | -5,7 | -1,9 | 8,9 | 3,0 | -3,3 | 11,1 | 5,2 | 6,2 |
| 2019 | 0,2 | -0,7 | 3,6 | -3,6 | -0,4 | 6,1 | -4,4 | 1,6 | 1,3 | -1,3 | -3,1 | 1,1 |
| 2020 | 3,4 | 3,0 | -3,0 | 0,9 | -3,3 | 5,8 | 3,6 | 1,5 | 7,3 | 5,1 | -0,7 | -1,6 |
| 2021 | 6,7 | -1,2 | 4,8 | 3,6 | 3,8 | 3,2 | 7,9 | -0,8 | -3,2 | 0,1 | 0,6 | 4,3 |
| 2022 | 0,1 | 2,3 | 0,5 | 4,3 | 4,9 | -0,9 | 2,4 | 3,2 | -0,7 | 4,7 | -0,4 | -1,4 |
| 2023 | 2,9 | 0,3 | 2,7 | 2,4 | 5,9 | 5,1 | 4,4 | 7,1 | -0,9 | 0,6 | 1,6 | -3,8 |
| 2024 | 3,4 | 0,1 | -0,9 | 6,5 | 0,7 | 0,3 | 8,2 | -3,0 | 3,2 | 3,4 | 0,8 | 6,2 |
| 2025 | -0,6 | 2,0 | 2,4 | 8,8 | -1,8 | -1,5 | -2,9 | -1,8 | -8,0 | 9,3 | 2,6 | -1,2 |
| 2026 | -7,1 | 2,4 | 6,0 | -0,6 | -2,8 | 3,5 | -3,1 | 2,2 | 3,0 | 5,1 | 3,5 | 1,3 |

Sur 165 mois : **106 gagnants (64 %)**, médiane +1,7 %, meilleur +14,4 %, pire -9,3 %. La plus longue série de mois
perdants est de 5 mois (mai à septembre 2025). Le capital est resté jusqu'à **17 mois sans nouveau sommet** (de mai
2025 à octobre 2026), et deux fois 13 mois (2013 et 2016-2017). Les mois de mars à mai 2013 manquent : le fournisseur
de données n'a aucune cotation de fin février à fin mai 2013.

**Le robot lui-même dans l'émulateur** (le fichier `.mq5`, 10 000 $ au départ, levier 1:20, spread de 0,5 pb) :

| Test (profil Équilibré) | Trades | Profit factor | Résultat | Creux max |
|---|---:|---:|---:|---:|
| **2024-2026, frais d'aujourd'hui** | **634** | **1,26** | **+58,8 %** | **17,2 %** |
| 2024-2026, spreads réellement enregistrés | 634 | 1,26 | +57,1 % | 17,5 % |
| 2013-2026, frais d'aujourd'hui | 2 948 | 1,31 | 10 000 $ → 111 481 $ | 18,8 % |
| 2013-2026, spreads réellement enregistrés | 2 746 | 1,27 | 10 000 $ → 69 205 $ | 21,6 % |

La dernière ligne est la plus sévère : elle applique à chaque année les frais de l'époque, bien plus lourds
qu'aujourd'hui avant 2020 (§7), et le filtre de spread du robot y écarte une partie des trades de 2013-2014.

## 6. Combien peut-il rapporter ? Les 4 profils de risque

Le rendement et le risque se règlent ensemble, avec un seul paramètre : le **profil**. Le robot prend exactement les
mêmes trades dans les 4 profils, seule la taille change.

| Profil | Volatilité visée | Exposition max | Rendement annuel 2013-2026 | **Rendement annuel 2024-2026** | Mois médian | Pire mois | Pire jour | Creux max |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Prudent | 1 % par jour | ×2 | +9,2 % | **+8,4 %** | +0,9 % | -4,7 % | -2,1 % | 9,1 % |
| **Équilibré (défaut)** | 2 % par jour | ×4 | +18,7 % | **+17,0 %** | +1,7 % | -9,3 % | -4,1 % | 17,5 % |
| Dynamique | 3 % par jour | ×6 | +28,4 % | **+25,6 %** | +2,5 % | -13,6 % | -6,2 % | 25,2 % |
| Maximum | 4 % par jour | ×8 | +38,2 % | **+34,2 %** | +3,3 % | -17,8 % | -8,2 % | 32,3 % |

Pour 10 000 $ et sans réinvestir, le mois médian vaut donc environ +90 $ (Prudent), +170 $ (Équilibré), +250 $
(Dynamique) ou +330 $ (Maximum), et le pire mois -470 $, -930 $, -1 360 $ ou -1 780 $.

**À quoi s'attendre sur 3 ans.** Les journées du backtest ont été tirées au sort 5 000 fois pour fabriquer autant de
parcours de 3 ans. La seconde moitié du tableau refait le calcul en supposant que le réel fera **deux fois moins bien**
que le backtest : c'est l'hypothèse prudente pour décider.

| Hypothèse | Profil | Rendement annuel médian | 1 fois sur 20, moins de | Années perdantes | Mois perdants | Creux médian | Creux dépassé 1 fois sur 20 |
|---|---|---:|---:|---:|---:|---:|---:|
| Comme le backtest | Prudent | +9,5 % | +3,2 % | 7 % | 34 % | 5,8 % | 10,4 % |
| Comme le backtest | Équilibré | +19,4 % | +6,0 % | 8 % | 35 % | 11,5 % | 20,0 % |
| Comme le backtest | Dynamique | +29,5 % | +8,4 % | 8 % | 35 % | 16,8 % | 28,8 % |
| Comme le backtest | Maximum | +39,8 % | +10,4 % | 9 % | 35 % | 21,9 % | 36,8 % |
| Avantage divisé par deux | Prudent | +4,5 % | -1,5 % | 24 % | 43 % | 7,8 % | 14,5 % |
| Avantage divisé par deux | Équilibré | +8,7 % | -3,4 % | 25 % | 44 % | 15,2 % | 27,3 % |
| Avantage divisé par deux | Dynamique | +12,6 % | -5,8 % | 26 % | 44 % | 22,1 % | 38,7 % |
| Avantage divisé par deux | Maximum | +16,1 % | -8,4 % | 28 % | 44 % | 28,7 % | 48,4 % |

**Mon conseil.** Votre objectif est de gagner le plus possible : c'est le profil **Maximum** qui rapporte le plus, mais
il faut pouvoir supporter un creux de 30 à 50 % et des mois à -15 %. Démarrez en **Équilibré sur un compte démo**,
vérifiez pendant quelques mois que les coûts réels ressemblent à ceux des tests, puis montez d'un profil à la fois.
Augmenter le risque augmente le gain et la perte dans la même proportion : cela n'améliore pas la stratégie.

## 7. Ce qui peut faire baisser ces chiffres

**Les frais du courtier.** Les tests supposent un spread de 0,5 pb du prix (environ 1,4 point) et aucun glissement.

| Hypothèse de frais | Rendement annuel 2013-2019 | 2020-2023 | 2024-2026 |
|---|---:|---:|---:|
| Spread 0,5 pb (référence) | +14,8 % | +27,2 % | +17,0 % |
| Spread 1 pb (environ 2,8 points) | +11,9 % | +25,0 % | +14,6 % |
| Spread 1,5 pb (environ 4,1 points) | +9,2 % | +22,9 % | +12,2 % |
| Spread 0,5 pb + glissement de 0,5 pb par ordre | +9,0 % | +22,6 % | +12,2 % |
| Spread 1 pb + glissement de 0,5 pb par ordre | +6,3 % | +20,5 % | +9,9 % |
| Spreads réellement enregistrés à l'époque | +2,7 % | +24,9 % | +16,6 % |

- Choisissez un courtier dont le spread sur le Nasdaq est de **1,5 point ou moins pendant la séance américaine**.
- Le spread enregistré est resté voisin de 1 à 1,5 point depuis 2015, mais l'indice a été multiplié par 6. En
  proportion du prix, les frais sont donc passés de 2,4 pb en 2015 à 0,4 pb en 2026. Avec les frais de l'époque
  (dernière ligne), la stratégie n'aurait presque rien rapporté avant 2020 : son intérêt actuel tient aussi à cette
  baisse. Les chiffres 2013-2019 du §5 disent ce que la stratégie donnerait avec les frais d'aujourd'hui.
- **Seuil de rentabilité** : l'avantage disparaît entièrement quand chaque ordre est exécuté 1,5 pb (2013-2019) à
  2 pb (2024-2026) plus mal que prévu, soit 4 à 5,5 points d'indice. La marge existe, mais elle n'est pas large.
- Le panneau du robot affiche le **coût constaté** de vos exécutions réelles : comparez-le à 0,5 pb.

**La vitesse d'exécution.** Le robot agit au premier tick de la minute de décision. Rejouée une minute plus tard
(10h01, 10h31...), la stratégie passe d'un Sharpe de 1,06 / 1,86 / 1,17 à 0,77 / 1,78 / 0,81 sur les trois périodes.
Un **VPS proche du courtier** est fortement conseillé.

**La part de chance dans les minutes rondes.** Rejouée avec des décisions décalées de 1 à 29 minutes (10h01, 10h02...),
la même stratégie donne un Sharpe moyen de 0,89 / 1,64 / 0,84 sur les trois périodes, contre 1,06 / 1,86 / 1,17 aux
minutes rondes. Attendez-vous donc plutôt à un **Sharpe entre 0,8 et 1,2** qu'au chiffre du haut de la fourchette.

**La part de chance dans la minute de fermeture.** Rejouée avec une fermeture à chaque minute de 15h30 à 15h59, la
stratégie donne un Sharpe moyen de 1,05 / 1,65 / 1,29 sur les trois périodes, contre 1,06 / 1,86 / 1,17 à 15h55.

- Sur 2020-2023, 15h55 est la meilleure des 30 minutes : c'est de la chance, le vrai niveau est autour de 1,65.
- Sur 2024-2026, c'est l'inverse : 15h55 est 25e sur 30.
- La minute de fermeture ne change donc rien en moyenne. Le réglage reste à 15h55 pour garder une marge avant la
  clôture ; n'en attendez pas un gain.

**Quelques grosses journées font tout le gain.** 66 journées sur 3 414 (2 %) produisent la totalité du bénéfice. Sans
le meilleur 1 % des journées, le Sharpe tombe à 0,56. Il faut donc rester branché tous les jours : manquer une grande
journée de tendance coûte cher, et de longues périodes plates sont normales.

- **L'année 2018** apporte à elle seule 42 % du gain de 2013-2019. Sans elle, le Sharpe de cette période passe de
  1,06 à 0,74.
- **La première décision du jour (16h00 à Paris)** donne 28 % des trades, mais 32 à 45 % du gain selon la période.
  C'est l'heure de certaines annonces économiques américaines : le robot doit être connecté et autorisé à trader à ce
  moment-là.

**La mode peut passer.** La méthode est publique depuis 2024. Elle a cessé de fonctionner sur le S&P 500, et 2025 a été
faible sur le Nasdaq (+6 %, 5 mois perdants de suite, puis 17 mois sans nouveau sommet). Rien ne garantit que
l'avantage dure.

## 8. Où est l'« IA » ?

Soyons précis : ce robot ne contient **ni réseau de neurones ni boîte noire**. Son intelligence est statistique :

- il **réapprend chaque jour** la zone de bruit (sur les 14 dernières séances) et la volatilité (14 derniers jours),
  ce qui l'adapte tout seul aux périodes calmes comme aux périodes agitées ;
- il **dose sa mise** en fonction de la volatilité mesurée.

Ce que les contrôles ont montré, honnêtement :

- l'avantage vient bien de **l'ouverture de Wall Street** : la même stratégie ancrée sur 54 autres horaires de la
  journée (de 9h35 à 14h00) fait moins bien à chaque fois ;
- il vient du **sens de la cassure** : avec un sens tiré au hasard (5 000 tirages), le résultat est nul ou négatif ;
- en revanche, la **forme exacte** de la zone apprise compte peu : une zone de largeur comparable donne à peu près le
  même résultat. L'apprentissage sert surtout à garder la bonne échelle quand la volatilité change.

Ce que je n'ai volontairement pas ajouté, parce que les études lues ne montrent aucun gain hors échantillon : filtres
par apprentissage automatique (ils ne prédisent pas mieux que le hasard le sens de la journée), filtres VIX, filtres
de tendance, jours de la semaine, pauses après une série de pertes. Chaque ajout de ce type embellit un backtest et
dégrade le réel.

## 9. Ce que le robot affiche en temps réel

Un panneau en haut à gauche du graphique :

- l'heure de New York, les horaires de la séance, l'heure de l'ouverture **à l'heure du serveur et à l'heure de
  l'ordinateur**, la **prochaine décision** ;
- l'ouverture, la clôture de la veille, la volatilité du jour, le spread ;
- la **dernière décision** : clôture, zone, prix moyen, et la position du prix (au-dessus, en dessous, dans la zone) ;
- le profil, l'exposition du jour, le stop, le nombre de trades du jour ;
- le **gain du mois en cours et du mois précédent**, le résultat du jour, le drawdown ;
- le **coût constaté** : écart achat-vente moyen et glissement moyen de vos exécutions, à comparer aux tests ;
- la position ouverte et le **statut** (« dans la zone, pas de trade », « position conservée », « Pause : ... ») ;
- en majuscules, ce qui demande votre attention : `ARRÊT` (coupe-circuit), `PAUSE` (perte du jour, stop refusé),
  `CONNEXION AU COURTIER PERDUE`, `HEURE DU SERVEUR NON CONFIRMÉE`.

Chaque décision importante est aussi écrite dans l'onglet **Experts** du terminal, avec le préfixe `IABot:`.
Les situations graves ouvrent en plus une **fenêtre d'alerte** de MetaTrader : coupe-circuit déclenché, position
impossible à fermer, position encore ouverte après la clôture, heure du serveur non confirmée, décalage du serveur
différent de la dernière mesure (heure de l'ordinateur modifiée, ou règle d'heure d'été du serveur à corriger : §11),
robot arrêté alors qu'une position est ouverte, symbole du graphique ou numéro magique changé en cours de position,
terminal connecté à un autre compte alors qu'une position était ouverte. Quand le décalage du serveur est réglé à la
main (§11), une alerte redemande aussi le contrôle de l'heure à chaque changement d'heure.

## 10. Protections du capital

| Protection | Prudent | Équilibré | Dynamique | Maximum |
|---|---:|---:|---:|---:|
| Stop de protection sur chaque position | oui | oui | oui | oui |
| Perte journalière max (ferme et arrête jusqu'au lendemain) | 3 % | 6 % | 9 % | 12 % |
| Coupe-circuit drawdown (arrête le robot) | 15 % | 30 % | 45 % | 60 % |

- **Aucune position la nuit ni le week-end** : tout est fermé 5 minutes avant la clôture de Wall Street. Si le
  courtier arrête l'indice plus tôt certains jours (souvent le vendredi), le robot le lit dans les horaires du symbole
  et dans ses cotations des dernières semaines, ferme 5 minutes avant lui et l'écrit dans le journal ce jour-là. Ce
  jour-là, il n'ouvre plus de position à moins d'un quart d'heure de cette fermeture (la moitié de l'intervalle
  entre deux décisions), et le réglage « Pas d'entrée dans les X dernières minutes » se compte depuis l'arrêt du
  courtier. Cette fermeture a besoin du terminal allumé et connecté. Si l'ordre ne peut
  pas partir, le robot réessaie, ouvre une alerte après une minute, et ferme la position dès que c'est possible (au
  plus tard à l'ouverture de la séance suivante). Entre-temps, la position garde son stop chez le courtier.
- **Stop refusé par le courtier** : la position est fermée immédiatement et le robot n'entre plus de la journée.
- **Spread anormal** (plus de 0,05 % du prix) : l'entrée attend, puis est abandonnée.
- **Réponse du serveur perdue** (coupure au moment de l'ordre) : le robot ne renvoie jamais un ordre d'entrée à
  l'aveugle. Il n'y a donc pas de position en double. Sur un compte netting, un ordre de clôture dont l'exécution
  n'est pas prouvée (réponse perdue, ou ordre seulement « accepté » par le serveur) n'est renvoyé qu'après quelques
  secondes, et seulement si l'historique du compte ne montre pas qu'il a été exécuté et s'il n'est plus en attente
  chez le courtier : un ordre de trop y ouvrirait une position inverse.
- **Coupure du terminal** : le stop reste chez le courtier. Au redémarrage, le robot retrouve sa position, recalcule
  ses niveaux et reprend ; les pauses et l'arrêt en cours sont conservés. Attention : terminal éteint, la sortie
  suiveuse et la fermeture de fin de séance ne sont plus exécutées. C'est une raison de plus d'utiliser un VPS.
- **Dépôts et retraits** : le robot les reconnaît dans l'historique du compte, y compris ceux faits pendant qu'il
  était arrêté. Un retrait n'est pas compté comme une perte, un dépôt ne masque pas une perte. Si le robot s'arrêtait
  quand même juste après un dépôt ou un retrait (historique du compte reçu avec plus de 30 secondes de retard), il
  suffit de le réarmer.
- **Heure du serveur** : tant qu'elle n'est pas confirmée par les cotations, le robot n'ouvre aucune position (§11).
  Une position déjà ouverte reste surveillée et fermée à l'heure : le robot garde en mémoire, d'un lancement à l'autre,
  le dernier décalage du serveur qu'il a confirmé. S'il n'en a jamais confirmé aucun, il ouvre une alerte « position
  PAS surveillée ».
- **Symbole du graphique et numéro magique** : ne les changez pas pendant qu'une position est ouverte, le robot ne la
  reconnaîtrait plus. S'il le constate, il ouvre une alerte : remettez le réglage précédent (il retrouve alors sa
  position) ou fermez-la à la main.
- **Changement de compte** : ne connectez pas le terminal à un autre compte (démo puis réel, par exemple) pendant
  qu'une position est ouverte. Le robot repart aussitôt sur le nouveau compte et la position de l'ancien n'est plus
  surveillée. Il ouvre alors une alerte : reconnectez le terminal au premier compte (il retrouve sa position) ou
  fermez-la à la main. Pour suivre deux comptes en même temps, utilisez deux installations de MetaTrader.
- **Coupe-circuit** : après un arrêt, mettez « Réarmer après un arrêt drawdown » sur `true` : le robot repart. Remettez
  ensuite le paramètre sur `false`. Laissé sur `true`, il ne réarme pas le robot une seconde fois : c'est voulu, sinon
  le coupe-circuit ne servirait à rien.
- Les limites sont volontairement larges. Les études lues montrent que les pauses automatiques après une série de
  pertes font perdre plus qu'elles ne protègent.

## 11. Installation (5 minutes)

1. Dans MetaTrader 5 : **Fichier → Ouvrir le dossier des données**, puis copiez `IABot_OPR.mq5` dans
   `MQL5/Experts/IABot/`.
2. Ouvrez **MetaEditor** (touche F4), ouvrez le fichier et cliquez sur **Compiler** (F7). Le résultat doit être
   « 0 errors, 0 warnings » : c'est ce que donne le MetaEditor de MetaTrader 5 (build 6416) sur ce fichier.
3. Ouvrez un graphique **M5 du Nasdaq 100** (US100, USTEC, NAS100, US Tech 100... selon le courtier) et glissez
   **IABot_OPR** dessus.
4. Cochez **« Autoriser le trading algorithmique »**, puis activez le bouton **Algo Trading**.
5. Laissez le terminal allumé du lundi au vendredi : un **VPS** est fortement conseillé.

> **Heure du serveur.** Le robot travaille à l'heure de New York et convertit tout seul.
> - En compte réel ou démo, il mesure le décalage du serveur automatiquement.
> - La règle d'**heure d'été du serveur** (paramètre du même nom) n'a plus besoin d'être juste : le robot la contrôle
>   dans les cotations et la corrige seul, sur un compte comme dans le testeur (paramètre « Corriger cette règle
>   d'après les cotations », actif par défaut).
>   - **Américaine** (réglage de départ) : Wall Street ouvre à 16h30, heure du serveur, toute l'année (IC Markets,
>     Pepperstone, FTMO...).
>   - **Européenne** : Wall Street ouvre à 16h30, sauf 2 à 3 semaines en mars et une semaine fin octobre où elle
>     ouvre à 15h30 (MetaQuotes-Demo, Admirals...).
>   - **Aucune** : serveur à décalage fixe toute l'année.
>   - Comment il fait : l'ouverture de Wall Street est l'heure où l'activité bondit. Le robot remonte les dernières
>     séances où deux règles placent cette ouverture à une heure d'écart. Il change de règle quand 3 de ces séances,
>     parmi les 6 dernières lisibles, montrent l'ouverture à l'heure de l'autre règle. Une seule séance qui la montre
>     à l'heure de la règle en vigueur suffit à ne rien changer, et une séance aux cotations incomplètes ne compte
>     pas.
>   - Il ne change pas de règle quand c'est le décalage lui-même qui est faux. Si les séances que les deux règles
>     placent à la même heure montrent elles aussi l'ouverture une heure plus tôt ou plus tard, aucune règle d'heure
>     d'été ne l'explique : c'est le décalage GMT qui est mal réglé (testeur, réglage manuel) ou le fuseau horaire
>     de l'ordinateur qui est faux (compte). Le robot garde sa règle et vous prévient (« ATTENTION - d'après les
>     cotations [...] », voir plus bas).
>   - Limite : il lui faut des séances où les règles diffèrent (2 à 3 semaines en mars, une fin octobre ou début
>     novembre). Si l'historique M5 du terminal ne remonte pas jusqu'à la dernière de ces périodes, la correction
>     attend la troisième séance de la période suivante. Sur un compte, la règle adoptée est ensuite mémorisée par
>     le terminal et reprise à chaque lancement. En réglage manuel, le journal le rappelle : « règle [...] reprise ».
>   - Quand il change de règle, il l'écrit dans le journal : « heure d'été du serveur - [...] les cotations montrent
>     l'ouverture à l'heure de la règle européenne [...] : elle est adoptée ». Reportez alors cette règle dans le
>     paramètre, la ligne ne reviendra plus.
>   - Si vous désactivez cette correction, une règle mal choisie ne se voit plus qu'à l'alerte « le décalage GMT
>     d'hiver du serveur a changé », au changement d'heure suivant (mars, fin octobre ou début novembre), même si le
>     terminal était éteint ce week-end-là : corrigez alors ce réglage.
>   - La même alerte s'ouvre une fois quand l'heure ou le fuseau horaire de l'ordinateur a été modifié depuis la
>     dernière mesure. Dans ce cas, ne touchez pas à la règle d'heure d'été : refaites la vérification ci-dessous avec
>     la ligne que le robot réécrit alors dans le journal, même si vous venez de corriger l'heure (une heure réglée à
>     la main sans le bon fuseau horaire fausse la mesure).
> - **Vérification, à faire une fois.** À la première cotation d'un jour de séance de Wall Street (en semaine :
>   quelques secondes après le lancement), le robot écrit dans l'onglet Experts : « Wall Street ouvre aujourd'hui à
>   16h30 heure serveur (09h30 à New York, 15h30 à Paris). Contrôle à faire une fois : quand il est 15h30 à Paris,
>   l'horloge de cet ordinateur doit afficher 15h30 ».
>   - Robot installé un week-end ou un jour férié américain : cette ligne n'est écrite que le jour de séance suivant,
>     vers 6 h du matin à Paris. D'ici là, le panneau indique « En attente de la première cotation du courtier » tant
>     que le courtier ne cote pas (tout le week-end), puis « Wall Street fermé aujourd'hui ». Revenez la lire ce
>     jour-là.
>   - Sur un ordinateur réglé à l'heure française, les deux dernières heures de la phrase doivent donc être **les
>     mêmes** : 15h30 et 15h30 (14h30 et 14h30 pendant 2 à 3 semaines en mars et une semaine fin octobre, quand les
>     changements d'heure diffèrent).
>   - Sur un VPS réglé sur un autre fuseau, la dernière heure est celle que l'horloge de ce VPS doit afficher à ce
>     moment-là : par exemple 14h30 en hiver pour un VPS à l'heure universelle. C'est normal.
>   - Si ce n'est pas le cas (les deux heures diffèrent sur un ordinateur à l'heure française, ou l'horloge de
>     Windows n'affiche pas l'heure annoncée), le fuseau horaire de l'ordinateur est faux : corrigez le **fuseau
>     horaire** dans Windows (pas seulement l'heure), puis relancez le robot. C'est le seul point que le robot ne
>     peut pas corriger seul. Au lancement suivant, il ouvre une fois l'alerte « le décalage GMT d'hiver du serveur
>     a changé » : c'est la trace de votre correction. Refaites alors une dernière fois la vérification avec la
>     nouvelle ligne.
>   - Si vous oubliez ce contrôle, le robot finit par voir l'erreur dans les cotations : au bout de trois séances,
>     puis une fois par mois, il ouvre l'alerte « ATTENTION - d'après les cotations des 3 dernières séances, Wall
>     Street ouvre une heure plus tôt [ou plus tard] que l'heure calculée par le robot [...] Vérifiez l'heure et le
>     fuseau horaire de l'ordinateur ». Tant que le fuseau n'est pas corrigé, il continue de trader à l'heure qu'il
>     calcule, fausse d'une heure : ne laissez pas cette alerte sans suite.
>   - Réglage manuel (paramètre « Détecter le décalage GMT du serveur » sur `false`, que le robot conseille quand il
>     ne parvient pas à confirmer l'heure du serveur) : saisissez dans « Décalage GMT du serveur en hiver » le
>     décalage du serveur **en hiver**, même si vous faites le réglage en été (2 pour un serveur à GMT+2 l'hiver et
>     GMT+3 l'été). Le robot ne se sert alors plus de l'horloge de l'ordinateur pour situer les séances, et le
>     contrôle change : « quand il est 15h30 à Paris, l'heure du serveur (celle de la fenêtre Observation du marché
>     de MetaTrader) doit être 16h30 ». Si cette fenêtre indique une autre heure à ce moment-là, corrigez ce
>     décalage, pas Windows. En réglage manuel, le robot ne mesure plus l'heure du serveur : aucune des alertes
>     ci-dessus ne peut signaler un décalage mal choisi. Il lui reste les cotations : la règle d'heure d'été est
>     corrigée comme ci-dessus, et si les 3 dernières séances lisibles montrent l'ouverture une heure avant ou après
>     celle qu'il calcule, il ouvre une alerte (« ATTENTION - d'après les cotations [...] »), une fois par mois. Il
>     réécrit aussi la ligne de contrôle, avec une alerte, à chaque changement d'heure (mars, fin octobre, début
>     novembre), même si le terminal a été relancé entre-temps : **refaites le contrôle à chaque fois**, c'est le
>     moyen le plus sûr de voir un réglage faux.
> - L'ordinateur doit être à l'heure (synchronisation automatique de Windows). Quelques minutes d'écart sont sans
>   effet. Au-delà de 20 minutes, le robot n'ouvre plus de position et ouvre une alerte « heure du serveur non
>   confirmée ».
> - Ce réglage est le plus important de tous : dans l'audit, une horloge fausse d'une heure fait tomber le Sharpe de
>   1,3 à 0,3.

- **Profils prêts à l'emploi** : copiez les fichiers de [`MQL5/Presets/`](MQL5/Presets) dans le dossier `MQL5/Presets`
  de MetaTrader. Dans la fenêtre des paramètres du robot (ou du testeur), cliquez sur **Charger** et choisissez
  `IABot_OPR_Prudent`, `_Equilibre`, `_Dynamique` ou `_Maximum`. Ces fichiers ne changent que la stratégie et le
  risque : vos réglages d'horloge sont conservés.
- **Premier lancement** : le robot a besoin d'environ un mois d'historique M5. Le terminal le télécharge tout seul ;
  en attendant, le panneau affiche « Niveaux du jour : en préparation ».
- **Testeur MT5** : symbole du Nasdaq, M5, « Chaque tick basé sur des ticks réels » (ou « OHLC sur M1 »). Le mode
  « Prix d'ouverture uniquement » ne convient pas : le robot lit les bougies d'une minute, il l'écrit dans le journal
  et ne prend aucun trade. Dans le testeur, le décalage du serveur ne peut pas être mesuré : réglez « Décalage GMT
  du serveur en hiver » (2 chez la plupart des courtiers, dont MetaQuotes-Demo). La règle d'heure d'été, elle, est
  corrigée d'après les cotations dès le premier jour du test. Le journal rappelle au début du test l'horloge
  utilisée, et signale (« ATTENTION - d'après les cotations [...] ») un décalage qui placerait Wall Street une heure
  trop tôt ou trop tard : corrigez alors ce décalage, le robot ne touche pas à la règle d'heure d'été dans ce cas.
- **Capital conseillé** : il dépend du lot minimum du courtier et du profil. Le robot arrondit sa taille au lot le
  plus proche, sans jamais dépasser le plafond du profil. Sur un petit compte, un trade peut donc se trouver au-dessus
  de l'exposition visée ce jour-là comme en dessous, d'un tiers au plus avec les capitaux conseillés : un stop touché
  coûte alors jusqu'à 2,7 % du capital en profil Équilibré, au lieu de 2 %. En moyenne, l'exposition est celle du
  profil. Le journal donne l'exposition réelle et le risque au stop de chaque trade.

  | Lot minimum du courtier | Capital conseillé | En profil Prudent | Test 2024-2026 (profil Équilibré) |
  |---|---:|---:|---|
  | 0,01 | 200 $ ou plus | 500 $ ou plus | +57 % avec 200 $, +55 % avec 500 $, +59 % avec 2 000 $ et 10 000 $ |
  | 0,1 (le plus courant) | 2 000 $ ou plus | 5 000 $ ou plus | +57 % avec 2 000 $, +60 % avec 3 000 $, +55 % avec 5 000 $ |
  | 1 | 20 000 $ ou plus | 50 000 $ ou plus | +57 % avec 20 000 $, +68 % avec 25 000 $, +55 % avec 50 000 $ |

  - Ces montants valent pour un contrat de 1 $ par point d'indice, le plus courant.
  - Les écarts d'un capital à l'autre viennent de l'arrondi, pas d'un avantage : ils peuvent tomber dans l'autre
    sens.
  - Avec la version 1.0, qui arrondissait à la baisse, 2 000 $ et un lot minimum de 0,1 donnaient +40 % sur ce test.
  - Avec moins que ces montants, le robot refuse des signaux. Il ne prend le lot minimum que s'il ne dépasse ni le
    plafond du profil, ni 1,5 fois l'exposition visée ce jour-là. Sinon il ne trade pas et écrit dans le journal le
    capital qu'il faudrait. Avec un lot minimum de 0,1 : 65 signaux refusés en 3 ans avec 1 500 $ en profil
    Équilibré, 425 avec 2 000 $ en profil Prudent.
- **Levier** : 1:20 (le maximum européen sur les grands indices) suffit pour les 4 profils.
- **Compte** : CFD sur indice sans commission, spread de 1,5 point ou moins en séance américaine.

**Comment savoir si le robot est actif :**
1. Le bouton **« Trading Algo »** de la barre d'outils doit être **vert**.
2. Le nom **IABot_OPR** apparaît en haut à droite du graphique avec un **chapeau bleu** (gris = trading interdit :
   F7 → onglet « Commun » → cochez « Autoriser le trading algorithmique »).
3. Dans le panneau, la ligne **« Statut »** change à chaque décision. Avant 15h30 (Paris) elle indique « En attente de
   l'ouverture de Wall Street », après 21h55 « Séance terminée ».
4. Les trades apparaissent dans **Boîte à outils → Trade**. Le robot ne trade que du **lundi au vendredi, de 16h00 à
   21h55 (Paris)**, et environ 6 jours sur 10 : les autres jours, le prix reste dans la zone.

**Si quelque chose ne fonctionne pas**, envoyez-moi :
- le message de l'onglet **Erreurs** de MetaEditor (compilation) ;
- ou les dernières lignes de l'onglet **Experts** ou **Journal** du terminal ou du testeur.

## 12. Paramètres principaux

| Paramètre | Défaut | Rôle |
|---|---|---|
| Méthode | OPR dynamique | « OPR classique » = range figé des premières minutes, pour comparer. |
| Profil de risque | Équilibré | Prudent 1 % / Équilibré 2 % / Dynamique 3 % / Maximum 4 % de volatilité visée par jour (§6). |
| Volatilité journalière visée / exposition max | 0 / 0 | Si > 0, remplacent le profil. |
| Nombre de séances apprises | 14 | Mémoire de la zone de bruit. |
| Largeur de la zone | 1,0 | Multiple du mouvement moyen. |
| Première décision / minutes entre deux décisions | 30 / 30 | 30 minutes après l'ouverture, puis toutes les 30 minutes. |
| Tout fermer X minutes avant la clôture | 5 | Fermeture à 15h55 New York, ou 5 minutes avant l'arrêt du courtier s'il s'arrête plus tôt ce jour-là (§10). |
| Sortie suiveuse | la plus serrée des deux | Retour dans la zone ou derrière le prix moyen. |
| Sens des trades | achats et ventes | Les deux sens gagnent sur les trois périodes. |
| Trades max par jour | 0 (illimité) | |
| Stop de protection | 1,0 × volatilité journalière | 0 = aucun (déconseillé). |
| Capital de référence | solde | Solde, fonds propres ou lot fixe. |
| Perte journalière / drawdown max | selon le profil | Voir §10 ; 0 = désactivé. |
| Réarmer après un arrêt drawdown | non | À mettre sur `true` une fois après un arrêt, puis à remettre sur `false` (§10). |
| Spread max à l'entrée | 0,05 % du prix | Garde-fou contre un spread anormal. |
| Détection du décalage GMT | oui | Compte réel et démo. Réglage manuel dans le testeur, ou sur un compte quand le robot ne parvient pas à confirmer l'heure (§11). |
| Heure d'été du serveur | américaine | Réglage de départ : le robot le corrige d'après les cotations (§11). |
| Corriger cette règle d'après les cotations | oui | À laisser sur `true` sur un indice américain (le contrôle cherche l'ouverture de Wall Street dans les cotations). Sur `false`, le robot applique la règle ci-dessus sans la contrôler. |
| Jours fermés supplémentaires | vide | Fermeture exceptionnelle de Wall Street (deuil national par exemple). Dates `AAAA.MM.JJ` séparées par `;`, une vingtaine au plus. Le robot écrit dans le journal celles qu'il a comprises. |
| Numéro magique | 26111604 | Identifie les positions du robot. Un numéro différent pour chaque exemplaire du robot sur le même compte. À ne pas modifier pendant qu'une position est ouverte. |

Ne modifiez pas les réglages de la stratégie pour « améliorer » un backtest : la section 6 du rapport montre qu'aucune
variante (10 ou 20 séances, zone ×0,8 ou ×1,2, décisions toutes les 15 ou 60 minutes, stop plus serré ou absent) ne
fait mieux de façon régulière.

## 13. Vérification

**Protocole anti-surapprentissage.**
- Mise au point sur 2013-2019, validation sur 2020-2023.
- Configuration **gelée et archivée** (commit `fc11b8c`) avant toute lecture des années suivantes.
- **Un seul test** sur 2024-2026. Aucune variante n'a été choisie d'après ce test.
- Nuance : l'étude d'origine couvre des données jusqu'au début de 2024, et des réplications publiques de la méthode sur
  2024-2026 existaient déjà (§2). Le choix de l'indice et des réglages n'a utilisé que 2013-2023.

**Le robot lui-même.** Un émulateur MQL5 (`tools/mql5emu/`) compile et exécute le fichier `.mq5`, tick par tick, avec
contrôles stricts. Les **38 scénarios automatiques** sont décrits dans
[`tools/verify/last_report_opr.md`](tools/verify/last_report_opr.md) :
- horaires exacts, une position à la fois, stop sur chaque position, rien la nuit ;
- calendrier de Wall Street 2013-2031 identique à celui du NYSE (jours fériés, demi-séances, heure d'été) ;
- serveur GMT+2 à heure d'été européenne, serveurs GMT+0 et GMT+9 sans heure d'été : mêmes trades, à la fermeture
  avancée par prudence près sur les serveurs sans heure d'été (deux semaines en novembre, §14) ;
- requotes, stop ignoré ou refusé par le courtier, stops level élevé, modes FOK / IOC / RETURN ;
- compte netting, petits capitaux et lot minimum, 4 profils de risque ;
- perte journalière, coupe-circuit, réarmement à usage unique, redémarrage en pleine position, spread anormal ;
- pannes d'exécution : réponse du serveur perdue, position visible en retard, clôture perdue ;
- compte netting en panne : position clôturée encore listée, réponse de clôture perdue, ordre de clôture accepté
  puis jamais exécuté ou exécuté en retard, sans jamais de position inverse ni de position gardée ;
- dépôts et retraits : en pleine position, terminal éteint, pendant le week-end, visibles dans le solde avant
  l'historique ;
- fermeture de fin de séance empêchée (Algo Trading coupé, cotations interrompues) ;
- courtier qui arrête l'indice avant la clôture de Wall Street, que ce soit écrit dans ses horaires ou seulement
  visible dans ses cotations : aucune position gardée la nuit ou le week-end, et aucune fermeture avancée à tort
  après un changement d'heure ;
- règle d'heure d'été du serveur fausse au départ : corrigée d'après les cotations, exactement les trades du bon
  réglage, dans le testeur comme sur un compte, et reprise après un redémarrage en réglage manuel ;
- règle d'heure d'été juste au départ : jamais remplacée, même sur des cotations incomplètes, un flux arrêté avant la
  clôture ou un courtier qui cote après la clôture ;
- décalage GMT faux d'une heure (réglage du testeur, fuseau horaire de l'ordinateur sur un compte) : aucune règle
  d'heure d'été adoptée à sa place, alerte chaque mois ;
- entrées trop proches d'une fermeture avancée, taille arrondie au lot le plus proche sur un petit compte ;
- pannes d'horloge : heure du terminal fausse à la connexion, ordinateur en avance ou en retard, redémarrage en
  pleine position avec une horloge fausse, règle d'heure d'été mal réglée, VPS sur un autre fuseau, décalage GMT
  réglé à la main (contrôle de l'heure redemandé à chaque changement d'heure, même si le terminal était éteint) ;
- symbole du graphique ou numéro magique changé en cours de position, compte identifié après le démarrage du robot,
  terminal connecté à un autre compte en cours de position ;
- AddressSanitizer et UBSan.

**Revue contradictoire du code.** Après le gel de la stratégie, le code du robot a été relu cinq fois par des
relecteurs automatiques indépendants : 13 pour la première passe (exécution des ordres, état et redémarrage,
protections, horloge, testeur), puis quatre passes sur les corrections elles-mêmes (4 relecteurs et 4
contre-vérificateurs, puis 3 et 3, puis 2 et 2, puis 2 et 1). Les deux dernières passes n'ont plus trouvé que des
défauts de journal, d'alerte et de guide, sans effet sur les ordres, et un dernier contrôle des toutes dernières
lignes modifiées n'a trouvé aucun défaut. Chaque défaut du robot retenu a d'abord été reproduit dans l'émulateur, puis
corrigé, puis revérifié, et il a désormais son scénario automatique. Ces corrections portent sur les pannes et les
cas limites, pas sur la stratégie : sur les 8 séries de référence (dont 2013-2026 et 2024-2026 dans les 4 profils),
le robot prend **exactement les mêmes trades** avant et après.

**Relecture des corrections de la version 1.1.** Les trois corrections issues de votre backtest ont été relues à leur
tour par quatre relecteurs (taille des positions, arrêt du courtier, horloge, régressions) et quatre
contre-vérificateurs, qui ont rejoué chaque constat pour tenter de le réfuter. Aucun défaut dans la stratégie ni dans
le calcul de la taille ; neuf dans mes corrections, dont un sérieux : sur des cotations incomplètes, le contrôle de
l'heure d'été pouvait remplacer une règle juste par une fausse. Huit sont corrigés et couverts par les scénarios 36 à
38, qui échouent sur l'ancien code et passent sur le nouveau ; le neuvième ne concerne qu'un indice non américain
(§14). Deux des vérificateurs ont ensuite rejoué leurs propres cas sur le code corrigé : ils n'y retrouvent plus
aucun des défauts qu'ils avaient confirmés.

Une dernière passe (deux relecteurs, deux contre-vérificateurs) a relu ces corrections-là. Sur onze ans de cotations,
quand le serveur suit la règle américaine et cote jusqu'à la clôture, le robot prend exactement les mêmes trades
qu'avant elles. Sur un serveur à heure d'été européenne, les entrées sont les mêmes et trois trades se ferment
45 minutes plus tard : ceux que l'ancien code fermait trop tôt. Restaient deux défauts mineurs, dans des cas étroits :
une séance passée sans cotations dans sa première heure pouvait empêcher la correction de la règle d'heure d'été, et
sur un serveur à heure d'été européenne, un arrêt du courtier apparu au moment d'un changement d'heure pouvait être
ignoré jusqu'à trois vendredis de plus. Les deux sont corrigés, le second pour un arrêt réglé sur l'heure de New York
(pour un arrêt réglé sur l'heure du serveur, voir §14), avec leur contrôle dans les scénarios 36 et 38 (ils échouent
sur l'ancien code et passent sur le nouveau). Chacune de ces deux corrections a été écrite et rejouée séparément par
le relecteur et par son contre-vérificateur avant que je l'intègre.

Un dernier contrôle, limité à cette intégration (les lignes de code, leurs tests, les phrases de ce guide et du
journal), n'a rien trouvé à reprendre dans le code ni dans les tests. Il a relevé sept défauts de rédaction, tous
corrigés : le plus important est la taille du cas qui reste (§14), que j'avais sous-estimée. Le détail, défaut par
défaut, est dans le [journal de la boucle](results/opr/boucle_amelioration.md) (§2).

**Compilation réelle.** Le fichier `.mq5` est compilé par le **vrai MetaEditor** de MetaTrader 5 (build 6416, lancé
sous Wine) : **0 erreur, 0 avertissement**
([journal](tools/verify/last_metaeditor_compile.txt), script `tools/verify/metaeditor_compile.sh`). Un contrôle
négatif (une erreur glissée exprès dans le fichier) est bien refusé par le même script.

**Fidélité.** Le robot et le moteur de recherche Python prennent les **mêmes trades, à la minute et au prix près** :
99,2 % sur 2024-2026 (629 trades sur 634), plus de 99 % sur chaque période.

**Audits indépendants du moteur de recherche** (`tools/research/audit/`) :
- réécriture complète par un autre auteur, à partir de la seule description des règles : 99,8 % des trades
  identiques. Les 9 journées d'écart sont toutes expliquées. Le seul vrai défaut trouvé (la clôture de la veille prise
  sur la mauvaise séance, 7 journées) a été corrigé avant le gel, et la version corrigée a été revérifiée : 2 309
  trades sur 2 309 identiques ;
- chasse aux biais d'anticipation : 710 points de coupure de l'historique, aucune décision ne change ; 5 fuites
  volontairement introduites sont toutes détectées ;
- tests placebo : sens aléatoire, fausses heures d'ouverture, historiques au signe mélangé (§8) ;
- intervalle de confiance du Sharpe sur 2013-2023 : de 0,8 à 1,7.

```bash
tools/data/fetch_indices.sh US100 US500 US30   # télécharge et prépare les données M1 (Dukascopy, 2012 -> aujourd'hui)
tools/verify/verify_opr.sh                     # compile le robot + tests + 38 scénarios + fidélité
tools/verify/metaeditor_compile.sh             # compile le robot avec le vrai MetaEditor (Wine + MetaTrader 5 installés)
python3 tools/research/opr_dyn_report.py --holdout --indices --out results/opr/US100_rapport.md --csv results/opr
python3 tools/research/opr_classic_report.py --out results/opr/opr_classique.md
python3 tools/research/oprloop.py              # banc d'essai de la boucle d'amélioration (2013-2023 seulement)
build/opr/emu --data data/m1/US100_NOW.csv --symbol US100 --from 2024-01-01 --to 2026-12-31 --deposit 10000 --leverage 20
```

## 14. Limites connues

- **Pas tous les mois.** Environ 1 mois sur 3 est perdant, et une année blanche ou légèrement négative arrive (3 sur
  14). Cinq mois perdants de suite se sont déjà produits.
- **Avantage réel mais modeste** : environ +4,5 pb par trade. Il dépend des frais du courtier et de la vitesse
  d'exécution (§7).
- **60 % de trades perdants.** Le gain vient de quelques grandes journées de tendance : il faut accepter beaucoup de
  petites pertes.
- **Aucun historique en compte réel.** Le backtest est soigné, mais ce n'est qu'un backtest. La recherche n'a trouvé
  aucun robot OPR du commerce gagnant en réel sur la durée : prudence, donc, et compte démo d'abord.
- **Données.** Les cotations viennent d'un fournisseur (Dukascopy), pas de votre courtier : les prix diffèrent
  légèrement d'un courtier à l'autre. Dans l'audit, des prix décalés au hasard de 1 à 2 pb changent 8 à 18 % des
  trades sans changer le résultat moyen. Vos trades ne seront donc pas tous ceux du backtest : jugez sur plusieurs
  mois, pas trade par trade. Les années 2013-2014 sont moins complètes que les suivantes.
- **Écart connu avec la recherche.** Le robot lit l'historique des séances précédentes en bougies M5, le moteur de
  recherche en M1. Quand les premières minutes d'une séance manquent dans les données, l'un garde la séance et l'autre
  l'écarte : moins de 1 % des trades diffèrent.
- **Heure de l'ordinateur.** Le robot mesure l'heure du serveur en la comparant à l'heure GMT de l'ordinateur. Un
  fuseau horaire Windows mal réglé (heure affichée juste, mais fuseau faux) le trompe d'une heure entière. Il le voit
  dans les cotations au bout de trois séances et ouvre une alerte, mais il ne se corrige pas seul et trade entre-temps
  à la mauvaise heure : faites la vérification du §11 à l'installation et après tout changement de VPS.
- **Heure d'été du serveur.** La correction automatique a besoin de séances où les règles diffèrent : sans historique
  de ces semaines-là, elle attend la troisième séance de la période d'écart suivante (§11). Elle cherche l'ouverture
  de Wall Street dans les cotations : sur un indice non américain, que le robot n'est pas fait pour trader,
  désactivez-la.
- **Un seul test dans un vrai MetaTrader, sur la version 1.0.** Votre backtest a montré que l'émulateur prend les
  mêmes décisions que le vrai testeur, aux prix du courtier près, et il a révélé les trois défauts corrigés depuis.
  La version 1.1 est compilée par le vrai MetaEditor (0 erreur, 0 avertissement) mais n'a tourné que dans
  l'émulateur : relancez le même test. Le journal doit annoncer dès le premier jour la règle d'heure d'été adoptée,
  et plus aucune position ne doit rester ouverte le week-end. Sur un compte, le comportement d'un vrai serveur
  netting et l'ordre d'arrivée des informations à la connexion restent à constater : commencez par un compte démo,
  de préférence en mode hedging (le plus courant chez les courtiers de CFD).
- **Arrêt du courtier avant la clôture : deux angles morts.** Le robot apprend l'heure d'arrêt dans les horaires du
  symbole et dans les cotations des 8 dernières semaines. Un arrêt nouveau, qui n'est écrit nulle part, n'est donc
  reconnu qu'après s'être produit trois semaines, le même jour de la semaine ; d'ici là, une position encore ouverte
  à l'heure de l'arrêt reste la nuit ou le week-end avec son seul stop. Il en faut jusqu'à trois de plus (six au lieu
  de trois) dans un cas étroit, sur un serveur à heure d'été européenne : un arrêt réglé sur l'heure du serveur, plus
  d'une heure avant la clôture, apparu pendant les semaines où un seul des deux, l'Amérique ou l'Europe, a changé
  d'heure (2 à 3 en mars, une à l'automne), ou dans les deux semaines qui les précèdent. Et sur un serveur sans heure
  d'été dont les cotations s'arrêtent moins d'une heure après la clôture, le robot ferme jusqu'à une heure trop tôt
  (45 minutes quand le courtier cote encore un quart d'heure après la clôture) pendant les deux semaines qui suivent
  le retour à l'heure d'hiver américaine (novembre) : c'est le choix prudent, et le journal l'annonce ces jours-là
  par une ligne « précaution ».
- **Compte netting, cas rare.** Si le courtier accepte un ordre de clôture mais ne l'exécute que quelques secondes
  plus tard, et que le stop est touché dans l'intervalle, l'ordre tardif peut ouvrir une position inverse. Le robot
  lui pose aussitôt un stop et la gère comme une position normale (stop, sortie suiveuse, fermeture en fin de
  séance). Sur un compte hedging, un ordre de clôture vise une position précise : ce cas ne s'y produit pas.
- **Fin de séance sans terminal.** Terminal éteint ou déconnecté à 21h55 (Paris), la position reste ouverte la nuit
  avec son seul stop (§10).
- **Terminal éteint plus de 4 semaines.** MetaTrader efface alors les réglages mémorisés du robot (arrêt du
  coupe-circuit, sommet du capital) : il repartirait comme à un premier lancement.
- **Un compte, un coupe-circuit.** Les protections regardent le capital de tout le compte. D'autres robots ou des
  trades manuels sur le même compte les déclenchent aussi.
- **Annonces économiques.** Le robot ne les filtre pas : les grosses annonces de 14h30 (Paris) tombent avant
  l'ouverture, et celles de 16h00 font partie des mouvements qu'il exploite. Les jours de décision de la Fed sont plus
  agités que les autres.

## 15. Contenu du dépôt (partie OPR)

```
MQL5/Experts/IABot/IABot_OPR.mq5        ← LE robot OPR (Nasdaq 100)
MQL5/Presets/IABot_OPR_*.set            ← réglages des 4 profils de risque (à charger dans MT5)
results/opr/US100_rapport.md            ← tous les résultats de l'OPR dynamique (11 sections)
results/opr/US100_capital.png           ← courbe de capital et rendements mensuels
results/opr/US100_trades.csv, _jours.csv← liste des trades et rendement de chaque jour
results/opr/opr_classique.md, a_map.csv ← résultats de l'OPR classique
results/opr/boucle_amelioration.md      ← journal de la boucle d'amélioration (618 essais, décision)
results/opr/boucle_registre.csv         ← registre de tous les essais
results/opr/second_regard.md            ← le test unique du candidat sur 2024-2026
tools/research/oprlib.py                ← moteur de recherche, OPR classique
tools/research/oprdyn.py                ← moteur de recherche, OPR dynamique
tools/research/opr_*.py, test_opr*.py   ← rapports, graphique et tests des moteurs
tools/research/oprloop.py               ← banc d'essai de la boucle (portes automatiques)
tools/research/audit/                   ← audits indépendants des moteurs
tools/verify/run_opr_scenarios.py       ← les 38 scénarios du robot
tools/verify/opr_parity.py              ← fidélité robot / moteur de recherche
tools/verify/metaeditor_compile.sh      ← compilation par le vrai MetaEditor (sous Wine)
tools/data/fetch_indices.sh             ← téléchargement et préparation des données des indices
tools/mql5emu/                          ← émulateur MQL5
```

*Ce logiciel est fourni à titre éducatif, sans garantie. Le trading sur marge comporte un risque élevé de perte en
capital.*
