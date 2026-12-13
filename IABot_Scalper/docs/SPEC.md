# SPEC — IABot_Scalper (phase 2 : conception)

Rédigée le 2026-12-13, après les trois cycles pré-enregistrés (`docs/PREREG.md`). Elle décrit ce qui a été conçu,
ce qui a été testé et ce qui est livré.

## 0. Statut (à lire d'abord)

- **Verdict : NON VALIDÉ.** Aucune des 10 stratégies candidates n'a franchi les portes fixées d'avance
  (`docs/REGLES.md` §8.4).
- **Stratégie livrée par défaut : C6**, la variante éligible au DSR le plus élevé sur 2020-2025, selon la règle de
  livraison pré-enregistrée (`docs/PREREG.md` §6.5). Elle a ensuite **échoué au holdout**, utilisé une seule fois de
  décembre 2025 à décembre 2026 : PF 0,84, t −1,06.
- **L'argent réel est déconseillé.** L'EA est livré pour une incubation en démo, pour l'étude et comme base de
  travail.
- **Tous les résultats viennent de notre simulateur Python et de l'émulateur MQL5 du projet.** Ils n'ont **pas été
  exécutés par Claude dans MetaTrader 5** (Wine/MT5 indisponibles dans le conteneur, `docs/ENVIRONNEMENT.md`).
  L'EA et le simulateur produisent les mêmes trades sur 2008-2025 (`reports/parite/LISEZMOI.md`).

---

## 1. Cadre et contraintes

| Élément | Valeur | Source ou décision |
|---|---|---|
| Courtier | Fusion Markets, entité UE (CySEC 444/24), compte Zero, MT5, mode hedging | Cadrage ; `research/notes/fusion_markets.md` |
| Capital | 2 000 à 10 000 USD (tests : 5 000 USD) | Cadrage |
| Levier maximal (ESMA) | 1:30 FX majeurs, 1:20 or et indices majeurs, 1:2 crypto | FM-E7, CO §6 |
| Coûts EURUSD (Zero) | Commission 4,50 USD par 100 000 de notionnel aller-retour ; spread publié moyen 0,03 pip (12-16/10/2026), modélisé × profil horaire ; glissement 0,05 pip par côté | `docs/PREREG.md` §5.5 |
| Heure serveur | New York + 7 h (UTC+2, UTC+3 pendant l'heure d'été US) ; pause FX de 23:59 à 00:02 | FM-S1, FM-S6, FM-S7 |
| **Contrat UE : durée minimale** | Une position fermée en moins de 5 minutes est du « Scalping » classé « Abusive Trading » ; les profits peuvent être annulés. L'EA ne ferme jamais volontairement avant 330 s. Seul le stop de catastrophe, placé chez le courtier, peut fermer plus tôt, toujours en perte : 10 trades sur 5 037 de 2005 à 2025, dont 2 sur 2020-2025 (`reports/c2/C6_trades.csv`). Exception, en cas d'incident seulement : si le courtier n'a pas posé ce stop et que le prix le franchit, l'EA ferme lui-même la position, au besoin avant 5 minutes, et le notifie. Point à signaler à Fusion dans la demande d'accord | FM-E5, FM-E8 |
| **Contrat UE : robots** | Interdits sans **accord écrit préalable** de Fusion (clause 15.14) | FM-E5, FM-E8 |
| Drawdown toléré | Meilleur compromis demandé, traduit en trois profils : Prudent 0,25 % / 10 %, Standard 0,5 % / 15 %, Dynamique 1 % / 20 % (risque par trade / arrêt sur drawdown) | Cadrage, `docs/REGLES.md` |

### 1.1 Objectifs de l'utilisateur et traduction retenue
| Demande | Traduction appliquée | Pourquoi |
|---|---|---|
| « Suroptimisation à chaque étape » | Amélioration méthodique, chaque changement devant passer le hors-échantillon. Les essais sont comptés (N = 187) et le Sharpe est corrigé par le DSR | Plus on optimise, plus le backtest monte et moins il prédit le réel (SV-10, SV-12, SV-14) |
| « Le meilleur symbole » | Scan de 18 symboles (coût / amplitude, levier, marge), puis choix par mécanisme documenté | `research/RAPPORT_RECHERCHE.md` §2 |
| « Scalping, rentabilité maximale » | Intrajournalier court : positions de 15 minutes, au moins 5 minutes de détention imposées par le contrat UE | Le scalping de quelques secondes ne survit pas aux coûts (PR-22, SV-20, SV-22) et serait abusif chez Fusion UE |
| « Win rate le plus élevé possible » | Objectif remplacé par l'espérance nette. Le win rate est toujours affiché avec gain et perte moyens, PF, drawdown et nombre de trades | Un win rate élevé avec un petit TP et un gros SL exige 84 à 89 % de réussite pour être à l'équilibre (SV §6.3) |
| « Analyse en temps réel, adaptation au marché » | Cinq couches (§5) : volatilité, calendrier BCE en direct, règles horaires datées, garde-fous, surveillance. Pas de réoptimisation continue | Une réoptimisation en ligne serait du surapprentissage en ligne (SV §12) |
| « Tous les indicateurs » | Aucun indicateur classique : la recherche n'en soutient aucun après coûts (SI-25, SI-26) | Règle d'or n° 4 : une raison d'exister avant tout test |

---

## 2. Les candidats étudiés (3 cycles, tous pré-enregistrés)

Chaque candidat a été écrit **avant** tout test (`docs/PREREG.md`). Il est évalué sur une période hors échantillon
décisive, net de coûts. Les essais sont journalisés dans `docs/JOURNAL_ESSAIS.md` (N total = 187).

| Cycle | Id | Famille | Symbole | Hypothèse (source) | Paramètres optimisés | Trades OOS | PF OOS | t | Verdict |
|---|---|---|---|---|---|---:|---:|---:|---|
| 1 | C1 | Zone de bruit + VWAP | NAS100 | Momentum intrajournalier, couverture gamma (PR-01) | 3 (vm, lookback, pas), grille de 60 | 2 138 | 1,076 | 1,11 | échec |
| 1 | C2 | Momentum de fin de séance | NAS100 | Couverture gamma (SI-02) | 2, grille de 12 | 1 309 | 1,045 | 0,56 | échec |
| 1 | C3 | Retour au VWAP | NAS100 | Gamma positif, liquidité | 3, grille de 24 | 620 | 0,778 | −2,78 | échec net |
| 1 | C4 | Cassure du range d'ouverture | NAS100 | Ouverture du cash (PR-02) | 3, grille de 18 | 1 641 | 0,972 | −0,47 | échec |
| 1 | C5 | Zone de bruit (contrôle) | XAUUSD | Analogie avec C1 | 3, grille de 60 | 1 865 | 1,130 | 1,52 | échec |
| 2 | C6 | W du dollar, jambe avant le benchmark | EURUSD | Achats de dollars avant le benchmark de 14:00 CET (FX-01) | **0** (règles fixées par les institutions) | 1 444 | 1,194 | 2,53 | échec : PF, DSR, fenêtres, coûts ×1,5 |
| 2 | C7 | W du dollar, jambe après | EURUSD | Retournement après le benchmark | 0 | 1 444 | 1,069 | 0,97 | échec |
| 2 | C8 | W complet (deux jambes) | EURUSD | Les deux | 0 | 2 888 | 1,129 | 2,47 | échec : PF, DSR, coûts ×1,5, voisinage |
| 3 | C9 | W asymétrique, jambe avant de 30 min | EURUSD | Achats répartis sur 30 minutes (FX-01, Table VI) | 0 | 1 443 | 1,171 | 2,21 | échec : PF, DSR, coûts ×1,5 |
| 3 | C10 | Jambe avant de 30 min + jambe après de 15 min | EURUSD | Idem | 0 | 2 887 | 1,118 | 2,25 | échec : PF, DSR, coûts ×1,5 |

Périodes hors échantillon :
- cycle 1 : 35 fenêtres walk-forward de 6 mois, de juillet 2008 à novembre 2025 ;
- cycles 2-3 : 2020-01 → 2025-11, postérieure à l'échantillon de la littérature.

Détails : `docs/CYCLE1_RESULTATS.md`, `docs/CYCLE2_RESULTATS.md`, `docs/CYCLE3_RESULTATS.md`.

Les couches transverses (filtre de régime, méta-labeling) étaient réservées à un candidat survivant. Aucun n'ayant
survécu, elles n'ont **pas** été ajoutées après coup : ajouter un filtre à un candidat en échec, une fois ses
résultats vus, serait du sur-ajustement.

---

## 3. Stratégie livrée par défaut : C6 (NON VALIDÉE)

### 3.1 Hypothèse (écrite avant tout test, `docs/PREREG.md` §5.2)
Les entreprises règlent et couvrent leurs flux en devises au taux du benchmark européen. Les banques qui leur
garantissent ce taux achètent d'avance les dollars à livrer. Le dollar monte donc dans les minutes qui précèdent le
benchmark, puis le mouvement se retourne (Krohn, Mueller & Whelan, *Journal of Finance* 2024, FX-01).

L'heure d'ancrage est fixée par les institutions, pas par nos données :
- jusqu'au 30/06/2016 : instantané BCE de 14:15 CET ;
- depuis le 01/07/2016 : benchmark WM/Reuters de 14:00 CET (FX-01 Table VI, FX-21).

KMW mesurent, sur l'EUR en 2016-2019, −1,33 pb entre 13:45 et 14:00 CET (t −6,08).

### 3.2 Règles
| Élément | Règle |
|---|---|
| Symbole | EURUSD (n'importe quel suffixe : l'EA s'attache au graphique) |
| Sens | **Vente** d'EURUSD, c'est-à-dire achat de dollars |
| Entrée | 13:45:00 heure de Francfort (14:00 avant le 01/07/2016), à l'ouverture de la barre M1 qui s'ouvre exactement à cette minute, ordre au marché |
| Sortie | Ordre au marché à 14:00:00 Francfort (14:15 avant le 01/07/2016), à l'ouverture de la première barre M1 à cette heure ou après. La position dure 15 minutes, au-delà des 5 minutes imposées (`InpMinHoldSec` = 330). Seule une sortie au stop peut durer moins de 5 minutes (environ une tous les deux ans, §1). Si le courtier a refusé le stop, l'EA le repose chaque minute et ferme lui-même la position quand le prix franchit le stop voulu, même avant 5 minutes, avec une notification |
| Stop (garde-fou) | Placé avec l'ordre : 3 × σ × prix. σ est la moyenne quadratique des rendements log de la même fenêtre sur les 20 derniers jours ouvrés (au moins 10). Aucun take profit. Touché dans ≈ 1 à 2 % des trades |
| Jours | Du lundi au vendredi |
| Exclusions | Jours de décision de la BCE (217 dates de 2005 à 2026 intégrées, calendrier 2027, ajout possible par input, calendrier MT5 en direct) ; jours fériés TARGET (Vendredi saint, lundi de Pâques, 1er mai, 25-26/12, 1/1) ; du 24/12 au 02/01 ; à moins de 60 min de minuit serveur ; si la sortie tombe après la clôture du vendredi |
| Règle 08:30 New York | Aucun ordre à 08:30 NY : entrée +1 min, sortie −1 min. Jambe L (C8, C10) : avant le 01/07/2016, hors semaines de décalage, la sortie de 14:30 Francfort tombe à 08:30 NY ; elle est avancée à 14:29. Jambe S30 (C10) : après le 01/07/2016, pendant les semaines de décalage, l'entrée de 13:30 tombe à 08:30 NY ; elle est décalée à 13:31. Jamais pour C6 |
| Spread maximal | 20 points (2 pips). C'est une sécurité qui ne joue pas en temps normal |
| Taille | Risque par trade (0,25 / 0,5 / 1 % selon le profil) sur le minimum entre equity et balance, divisé par la perte au stop **plus la commission**. Volume arrondi au pas inférieur. Pas de trade si le lot minimal dépasse le risque autorisé de plus de `InpMinLotMaxRiskPct` |
| Garde-fous | Drawdown maximal depuis le pic : 10 / 15 / 20 % selon le profil. À ce seuil, arrêt définitif : plus d'entrée, positions fermées dès 5 min 30 de détention avec un nouvel essai chaque minute (la sortie d'urgence d'une position sans stop au-delà de son stop voulu reste active), notification, réarmement manuel. L'arrêt est anticipé si une seule perte au stop suffirait à franchir le seuil. En réel, il est confirmé 30 s plus tard. Le pic est corrigé des dépôts et retraits. L'état est gardé en variables globales et dans un fichier. Perte du jour ≤ 2 % pour les trois profils : elle n'agit qu'entre deux entrées du même jour serveur, donc jamais pour C6, qui n'entre qu'une fois par jour. 4 entrées par jour au maximum. Une seule instance active par compte, symbole et magic (verrou) |

### 3.3 Paramètres
- **Optimisés : aucun** (0 sur 5 autorisés). Toutes les valeurs sont fixées par les institutions ou par la logique
  de la stratégie.
- **Fixés par la logique** :
  - ancres (14:15 puis 14:00 CET) et durée de 15 minutes (granularité de la Table VI de KMW) ;
  - k = 3 et 20 jours pour σ (stop de catastrophe) ;
  - liste des exclusions.
- **Voisinage testé** : fenêtre L ∈ {10, 15, 20} min × k ∈ {2,4 ; 3 ; 3,6}. Les 8 voisins ont une espérance nette
  positive sur 2020-2025.
  - La fenêtre de 10 minutes est presque nulle (PF ≈ 1,01).
  - L'effet se concentre donc dans le quart d'heure qui précède le benchmark, conformément à KMW.

### 3.4 Chiffres de conception
| Grandeur | Valeur | Commentaire |
|---|---|---|
| Fréquence | ≈ 245 trades par an | Une entrée par jour ouvré éligible |
| Effet brut moyen (fenêtre, milieu de fourchette) | 2008-2016 : 1,46 pb ; 2016-2019 : 1,18 pb ; 2020-2025 : 0,88 pb ; holdout : 0,31 pb | En baisse régulière |
| Coût total modélisé | ≈ 0,57 pb par aller-retour | Commission 0,45 pb, plus spread et glissement |
| Effet brut / coût | 2,6 en 2008-2016 ; 1,5 en 2020-2025 ; 0,5 sur le holdout | **Le critère de conception « gain moyen ≥ 3 × coût » n'est jamais atteint** |
| Win rate d'équilibre | 47,5 % sur 2020-2025 (gain moyen 0,277 R, perte moyenne 0,251 R) | Réalisé : 51,9 % sur 2020-2025, 45,6 % sur le holdout |

### 3.5 Critères d'abandon (fixés maintenant, avant toute démo)
1. **Pas d'accord écrit de Fusion (clause 15.14)** : l'EA ne tourne pas sur un compte réel de l'entité UE.
2. **Démo** (au moins 3 mois et au moins 50 trades) : on arrête si l'un des cas suivants se produit.
   - **Coût réel trop élevé.** Le coût moyen mesuré par aller-retour dépasse 0,85 pb, soit environ les coûts ×1,5.
     À ×1,5, le PF de 2020-2025 tombe à 1,03.
   - **Drawdown hors bande.** Le drawdown dépasse le p99 du Monte Carlo pour le profil choisi
     (`docs/SURVEILLANCE.md`).
   - **Performance dégradée.** L'espérance cumulée sort par le bas de la bande Monte Carlo à 95 %, ou le PF glissant
     sur 40 trades est inférieur à 0,8 deux fois de suite (`docs/SURVEILLANCE.md`).
3. **Changement institutionnel** : modification de l'heure du benchmark WM/Reuters ou de l'heure des décisions BCE.
   Il faut alors revalider avant de reprendre.
4. **Toute modification du code ou des réglages** ouvre une nouvelle version. Elle doit repasser la validation
   complète, avec un N augmenté.

---

## 4. Options présentes dans l'EA (désactivées par défaut)

| Option | Réglage | Contenu | Pourquoi désactivée |
|---|---|---|---|
| C8 | `InpM2Enabled=true` | Ajoute la jambe d'achat d'EURUSD de 14:00 à 14:15 Francfort (14:15 à 14:29/14:30 avant 2016-07) | DSR plus faible (0,39) ; échec à coûts ×1,5 (PF 0,98) et au voisinage |
| C10 | `InpM1EntryHHMM=1330` + `InpM2Enabled=true` | Jambe avant de 30 min et jambe après de 15 min | DSR 0,31 ; PF 0,99 à coûts ×1,5 |
| Filtre de news | `InpNewsFilter=true` | Pas d'entrée à ±30 min des annonces USD/EUR à fort impact (calendrier MT5 ; CSV dans le testeur) | Hors stratégie testée : le calendrier historique disponible n'avait pas d'heures fiables |

Les modules sont génériques : deux jambes, chacune avec son sens, ses heures d'entrée et de sortie, son fuseau
(Francfort, Londres, New York, Tokyo ou heure du serveur), son stop en σ et ses jours. Toute autre combinaison est un **nouvel
essai non validé**.

---

## 5. Adaptation au marché (5 couches) : ce qui est fait, et pourquoi pas plus

| Couche | Dans l'EA | Commentaire |
|---|---|---|
| 1. Normalisation par la volatilité | Oui | Stop en σ de la fenêtre sur 20 jours, taille au risque (commission comprise) |
| 2. Filtre de régime | **Non** | Aucun filtre n'a été validé. En ajouter un après avoir vu les résultats serait du sur-ajustement. Les rapports par tercile de σ ne désignent pas de régime systématiquement perdant (`reports/c2/resume.json`) |
| 3. Réoptimisation walk-forward planifiée | Sans objet | Il n'y a aucun paramètre à réoptimiser. On **revalide l'effet** chaque trimestre sur toutes les données de la démo, avec les mêmes portes et le même code (`docs/SURVEILLANCE.md` §2.4). Avec environ 60 trades par trimestre, ces portes n'ont aucune puissance : on cumule les trimestres |
| 4. Garde-fous | Oui (durs) | Drawdown maximal avec arrêt définitif (anticipé d'un trade, état durable), perte du jour, plafond d'entrées, filtre de spread. Surveillance du PF glissant et des bandes Monte Carlo par `outils/surveillance.py` : alerte seulement, pas d'action automatique non validée |
| 5. Pas d'apprentissage en ligne | Oui | Aucun paramètre ne change tout seul en réel |
| Calendrier et horloge | Oui | Ancre datée (2016), dates BCE et jours fériés TARGET, heures d'été US et UE codées par règle, calendrier MT5 en direct hors testeur, contrôle de l'heure serveur avant chaque entrée en réel |

---

## 6. Résultats (résumé ; le détail fait foi dans `docs/VALIDATION.md`)

| Période | Trades | Win rate | Gain / perte moyens (R) | PF | Espérance (R) | t | Drawdown (0,5 % de risque) |
|---|---:|---:|---|---:|---:|---:|---|
| 2008-2016 (ancien régime, IS de la littérature) | 1 918 | 57,7 % | 0,257 / −0,265 | 1,322 | +0,036 | 4,46 | — |
| 2016-2019 (échantillon KMW) | 848 | 55,9 % | 0,233 / −0,249 | 1,183 | +0,020 | 1,82 | — |
| **2020-2025 (hors échantillon décisif)** | 1 444 | 51,9 % | 0,277 / −0,251 | **1,194** | +0,023 | 2,53 (1,79 corrigé¹) | 6,5 % (MC p95 : 6,6 % en tirage indépendant, 10,6 % par blocs²) |
| **Holdout 2025-12 → 2026-12 (une fois)** | 250 | 45,6 % | 0,275 / −0,274 | **0,841** | −0,024 | −1,06 | 3,4 % (bande p95 : 4,1 % en tirage indépendant, 5,8 % par blocs²) |

¹ t de Newey-West à 60 retards, qui tient compte de la dépendance entre trades (`outils/validation.py`).
² Bootstrap circulaire par blocs de 60 trades : les bonnes et les mauvaises périodes de C6 durent
(`docs/VALIDATION.md` §6).

Portes 2020-2025 en échec :
- PF 1,19 pour une exigence de 1,25 ;
- t corrigé de la dépendance entre trades : 1,79 pour 2 (le t classique, 2,53, suppose des trades indépendants) ;
- DSR 0,41 pour 0,95 ;
- 58 % de fenêtres positives pour 60 % ;
- PF 1,03 à coûts ×1,5 pour 1,10.

Holdout en échec : PF 0,84 pour une exigence de 1,10.
