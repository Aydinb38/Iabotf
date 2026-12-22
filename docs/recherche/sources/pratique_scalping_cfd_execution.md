# Réalité pratique du scalping de CFD sur indices chez un broker MT5 — recherche documentaire

Date de la recherche : 22 décembre 2026. Projet : ScalpIA (un EA MetaTrader 5, un seul indice, capital de 2000 USD, broker Fusion Markets, coût = spread).

## Comment lire ce fichier

- Je ne cite que des pages ouvertes pendant cette recherche. Le tableau dit si la page a été lue **en entier**, en **extrait** ou en **résumé seul**.
- `[S12]` renvoie à la ligne S12 du tableau de la section 1.
- **SOURCE** = ce que dit la page. **DÉDUCTION** = mon raisonnement, à vérifier sur données. Une phrase chiffrée sans étiquette et suivie d'un `[S..]` est un fait de source.
- Beaucoup de pages sont des blogs ou des vendeurs d'EA. Leur note de fiabilité est basse ou moyenne : leurs chiffres servent à choisir quoi tester, pas à conclure.
- Aucun test n'a été lancé ici. Aucun chiffre ne porte sur Fusion Markets, sauf renvoi explicite à `docs/recherche/fusion_indices.md`.
- Abréviations : bp = 0,01 % du prix ; R = distance du stop ; PF = gains / pertes ; SL = stop ; TP = objectif ; A/R = aller-retour ; NY = heure de New York.

## L'essentiel en douze points

1. **Le win rate seul ne dit rien.** Il faut le comparer au seuil `(SL + coût) / (SL + TP)`. Un bot US100 réel gagnait 66,7 % de ses trades alors qu'il lui en fallait 84,3 % [S25].
2. **Les particuliers gagnent souvent plus d'un trade sur deux et perdent quand même.** 62,8 % de trades gagnants, 16,2 % de traders gagnants [S41] ; 61 % et 25 % sur FTSE et DAX en spread-betting [S42].
3. **Trader plus coûte plus.** En France, la perte moyenne passe de 10 887 € pour l'ensemble des clients à 75 394 € au-delà de 5000 ordres [S36]. Le nombre de trades n'est utile que si chaque trade garde une espérance nette positive.
4. **Le mouvement attendu doit être bien plus grand que le spread.** Plusieurs auteurs mettent la barre entre 10 % et 25 % du mouvement type [S26, S20].
5. **L'heure change le coût d'un facteur 2 à 17** [S16, S17, S18]. C'est un des rares gains presque certains.
6. **Les signaux publics simples ne passent pas les frais.** 21 variantes sur le DAX, 0 retenue [S21] ; 14 familles sur le MNQ, 0 retenue, dont 11 avec un gain brut de 0,07 à 1,50 point [S24].
7. **Le testeur MT5 en « ticks réels » remplit les stops au tick déclencheur**, et le réglage de délai ne change rien aux stops [S1, S3]. Il faut ajouter soi-même un glissement.
8. **Un moteur de test peut inventer du profit.** Une chaîne à barres « gagnait » jusqu'à +0,5 R par trade sur un marché fabriqué sans direction [S28].
9. **Les entrées pressées glissent plus.** US100 à 10:00 NY : +0,445 bp en moyenne contre +0,092 bp à la clôture [S4].
10. **Un ordre limite de CFD paie quand même le spread** [S54], et il est surtout rempli quand le marché part contre nous [S52, S53].
11. **Déplacer le stop à zéro ou suivre le prix** change le win rate mais rarement l'espérance [S46, S47, S48].
12. **Un « timeout » d'ordre n'est pas un refus.** Renvoyer l'ordre sans vérifier peut doubler la position [S60, S61].

---

## 1) Sources lues

### 1.1 Testeur, moteur de test et écart avec le réel

| N° | Titre et adresse | Auteurs | Année | Lecture | Fiabilité |
|---|---|---|---|---|---|
| S1 | Strategy Testing (aide MT5) — https://www.metatrader5.com/en/terminal/help/algotrading/testing | MetaQuotes | sans date | extrait (délais, modes de ticks) | haute (éditeur) |
| S2 | Testing Trading Strategies — https://www.mql5.com/en/docs/runtime/testing | MetaQuotes | sans date | extrait | haute (éditeur) |
| S3 | Measuring Stop Order Slippage in MQL5 Against the Tick History — https://www.mql5.com/en/articles/25314 | Ali Akbar | 2026 | presque entier | bonne : méthode décrite, mais or et EURUSD, compte démo |
| S4 | MT5 Slippage Measured with a Probe EA: 1,070 Demo Fills — https://www.mql5.com/en/blogs/post/784019 | Yuki Nakayama | 2026 | entier | bonne : indices, limites dites ; démo, un mois, un broker |
| S5 | How much does the tick path change your EA test? — https://www.mql5.com/en/forum/519515 | Shakir Mehmed, Timon-pascal Krueger et autres | 2026 | entier | moyenne (forum, mais chiffres précis) |
| S6 | Every tick based on real ticks vs 1-minute OHLC — https://www.mql5.com/en/forum/521232 | forum MQL5 | 2026 | entier | moyenne |
| S7 | Discrepancy Between Backtesting and Live Trading Results — https://www.mql5.com/en/forum/462640 | hugues103 et autres | 2024 | extrait | basse : 18 trades |
| S8 | MT5 EA Backtests vs Live Results. What Am I Missing? — https://www.mql5.com/en/forum/508077 | forum MQL5 | 2026 | extrait | basse à moyenne |
| S9 | The backtest won. The account lost. — https://www.mql5.com/en/blogs/post/776855 | Shaikh Sadi | 2026 | presque entier | moyenne : vendeur d'EA, mais montre ses échecs |
| S10 | Where Backtests and Live Trading Part Ways: Six Defects from One Intraday System — https://arxiv.org/abs/2610.21846 | Alex Vidovich, Zivana Zerjal | 2026 | entier | bonne ; prépublication, actions US |
| S11 | Measuring broker execution quality in MQL5 — https://www.mql5.com/en/articles/22998 | Walter Marcelo Rando | 2026 | longs extraits | bonne pour la méthode |
| S12 | Execution Quality Recorder — https://www.mql5.com/en/code/80605 | auteur non relevé | 2026 | description | outil, pas une preuve |
| S13 | All That Glitters Is Not Gold — https://doi.org/10.3905/joi.2016.25.3.069 | Wiecki, Campbell, Lent, Stauth | 2016 | résumé seul | bonne |
| S14 | Compared with MT5 — https://algotradinghub.io/docs/how-it-works/mt5-comparison | AlgoTradingHub | sans date | extrait | basse (vendeur) |

### 1.2 Spread selon l'heure

| N° | Titre et adresse | Auteurs | Année | Lecture | Fiabilité |
|---|---|---|---|---|---|
| S15 | ATFX Review 2026 — https://brokersprofile.com/forex-brokers/atfx-review | Mahmoud Abdallah | 2026 | extrait | basse (site d'avis) |
| S16 | Spread by hour — https://botytradingowe.pl/en/articles/spread/02-spread-by-hour-night-london-and-new-york/ | Ryszard | 2026 | entier | moyenne : un broker, un mois, démo |
| S17 | Données DAX — https://evtradelabs.com/stats/DAX/spreads.csv | EV Trading Labs | non daté | fichier entier | moyenne : flux Dukascopy, pas Fusion |
| S18 | Best Time to Trade Nasdaq — https://fxbacktest.app/best-time-to-trade-nasdaq/ | Vasil K. | 2026 | entier | moyenne : Dukascopy 2015–2026 |
| S19 | US30 Spread by Session: 90-Day Cost Study — https://fxnx.com/en/blog/us30-spread-session-90-day-measured-cost-study | Elena Vasquez (FXNX) | 2026 | entier | basse à moyenne : mesure non vérifiable |
| S20 | Scalp DAX 08:00, règle d'arrêt par le spread — https://moltbook.com/post/9d99ff72-d756-44f9-bdb6-31a3a6d57eb8 | jasperkimi | 2026 | entier | moyenne : petit échantillon, honnête |

### 1.3 Résultats de scalping et d'intrajournalier sur indices

| N° | Titre et adresse | Auteurs | Année | Lecture | Fiabilité |
|---|---|---|---|---|---|
| S21 | Scalping the DAX: 21 tries, no edge after costs — https://imyousafzai.com/research/scalping-strategies-tested | Immy Yousafzai | 2026 | entier | bonne pour un indépendant |
| S22 | Lab log — https://imyousafzai.com/research/log | Immy Yousafzai | 2026 | long extrait | bonne pour un indépendant |
| S23 | Das Labor — https://wickviper.com/de/lab/ | WickViper | 2026 | entier (liste d'études) | moyenne : textes écrits par des agents d'IA, chiffres non vérifiables |
| S24 | Structural Limits of OHLCV-Based Intraday Momentum Signals in MNQ Futures — https://arxiv.org/abs/2605.04004 | Mathias Mesfin | 2026 | entier | moyenne à bonne : prépublication d'un indépendant, critères fixés |
| S25 | High win rate, still losing — https://wickviper.com/en/lab/high-win-rate-still-losing-money/ | WickViper | 2026 | presque entier | moyenne |
| S26 | Quels instruments sont assez peu chers en intrajournalier (fiche de la liste) — https://wickviper.com/en/lab/ | WickViper | 2026 | fiche résumée | moyenne |
| S27 | Backtest vs live / Were our backtests too strict? — https://wickviper.com/en/lab/how-much-of-a-backtest-survives-live-trading/ et https://wickviper.com/en/lab/were-our-backtests-too-strict/ | WickViper | 2026 | extraits | moyenne |
| S28 | The Random Market as a Ruler — https://kruegeralgorithms.com/en/research/surrogate-market-backtest-ruler | Timon Krüger | 2026 | presque entier | bonne : l'auteur retire ses propres résultats |
| S29 | Retail Trader's Ruin — https://arxiv.org/abs/2607.20093 | Adam Darmanin | 2026 | entier | bonne ; données journalières, pas du scalping |
| S30 | Test d'un bot de BM Trading (vidéo) — https://www.youtube.com/watch?v=4M7mh8Nm4qs | BM Trading | 2024 | extrait | basse |
| S31 | 100 EA Strategies… Rejected — https://note.com/shin5nack/n/ne2065db94883 | 雲風 | 2026 | extrait | basse à moyenne |
| S32 | Scalping M1 « rentable » par erreur d'unité — https://www.mql5.com/en/forum/63062 | forum MQL5 | 2015 | extrait | anecdote utile |

### 1.4 Survie des particuliers

| N° | Titre et adresse | Auteurs | Année | Lecture | Fiabilité |
|---|---|---|---|---|---|
| S36 | Study of investment performance of individuals trading in CFDs and forex in France — https://dl.icdst.org/pdfs/files3/104b0c6fcdb15611be4aac95872a7bbf.pdf | AMF | 2014 | long extrait | haute (régulateur, données de brokers) |
| S37 | Analysing CFD Retail Investors' Performance in a Post MiFID II Environment — https://www.iki.bas.bg/Journals/EconomicStudies/2021/2021-4/3_Peshev.pdf | Petar Peshev | 2021 | extraits | bonne ; un seul broker |
| S38 | CP18/38 — https://www.fca.org.uk/publication/consultation/cp18-38.pdf ; OP66 — https://www.fca.org.uk/publication/occasional-papers/op66-digital-engagement-practices-investment-outcomes.pdf | FCA | 2018 et après | extraits | haute |
| S39 | Day trading for a living? — https://r.jordan.im/download/investing/chague2019.pdf | Chague, De-Losso, Giovannetti | 2019 | long extrait | haute ; futures d'indice, Brésil |
| S40 | Learning, Fast or Slow — https://doi.org/10.1093/rapstu/raz006 | Barber, Lee, Liu, Odean, Zhang | 2019 | résumé seul | haute |
| S41 | Uninformative Feedback and Risk Taking: Evidence from Retail Forex Trading — https://doi.org/10.1093/rof/rfy022 | Ben-David, Birru, Prokopenya | 2018 | extraits | haute |
| S42 | Are the least successful traders those most likely to exit the market? — https://eprints.soton.ac.uk/451321/1/Survival_Paper_Tiejun_2021_Accepted.pdf | Tiejun Ma et al. | 2021 | extraits | haute ; FTSE 100 et DAX 30 |
| S43 | Duration Disparity in Losing versus Winning Forex Trades — https://doi.org/10.33119/jmfs.2025.55.4 | Boyan Christov Ivantchev | 2025 | extrait | moyenne |
| S44 | The Retail FX Trader: Random Trading and the Negative Sum Game — https://irep.ntu.ac.uk/id/eprint/26837/1/PubSub4119_Davidson.pdf | Chris Davison | non relevée | extrait | bonne |

### 1.5 Sorties, ordres limites, faux win rate

| N° | Titre et adresse | Auteurs | Année | Lecture | Fiabilité |
|---|---|---|---|---|---|
| S46 | Does moving the stop to breakeven help? — https://rezsync.com/algo/research/does-moving-the-stop-to-breakeven-help | RezSync | 2026 | entier | moyenne (vendeur) |
| S47 | Breakeven and trailing stop backtest — https://cbailey.uk/trading/breakeven-trailing-stop-backtest/ | C. Bailey | 2026 | entier | moyenne ; MNQ |
| S48 | IFVG breakeven stop NQ — https://cemarketsolutions.com/research/ifvg-breakeven-stop-nq | CE Market Solutions | 2026 | entier | basse à moyenne ; résultats bruts |
| S49 | Exit logic study — https://kruegeralgorithms.com/en/research/exit-logic-study | Timon Krüger | 2026 | entier | conclusions retirées par l'auteur |
| S51 | Limit or market entry — https://statisticaltradingsystems.com/research/limit-or-market-entry/ | STS Trading | 2026 | entier | moyenne ; devises |
| S52 | Limit order vs market order — https://iqtrend.com/blog/limit-order-vs-market-order/ | Walter Klinger | 2026 | entier | moyenne ; crypto |
| S53 | Limit order fill assumptions — https://tick-stream.xyz/blog/limit-order-fill-assumptions-backtesting | tickstream | 2026 | entier | moyenne ; futures ES/NQ |
| S54 | The Limits of Limit Orders in Retail FX/CFD Trading — https://www.cmegroup.com/articles/2026/the-limits-of-limit-orders-in-retail-fx-cfd-trading.html | CME Group | 2026 | entier | bonne sur la mécanique ; CME vend des futures concurrents |
| S55 | The Negative Drift of a Limit Order Fill — https://arxiv.org/abs/2407.16527 | Timothy DeLise | 2024 | extrait | bonne |
| S56 | Building a Hidden Risk of Ruin Auditor in MQL5 — https://www.mql5.com/en/articles/23673 | Cristian David Castillo Arrieta | 2026 | longs extraits | bonne pour la méthode |
| S57 | 99.9% Win Rate… — https://www.mql5.com/en/blogs/post/778258 | Diego Arribas Lopez | 2026 | entier | basse (blog), calcul simple |
| S58 | Gold grid martingale EA — https://www.ses-trading.com/gold-grid-martingale-ea | Saad Nizar El Soussi | 2026 | long extrait | moyenne ; or |
| S59 | Checklist: spotting martingale, grid and hidden drawdown — https://www.forexfactory.com/thread/1438953-checklist-spotting-martingale-grid-and-hidden-drawdown-in | forum Forex Factory | 2026 | entier | moyenne |

### 1.6 Construire un EA robuste, et conduite des brokers

| N° | Titre et adresse | Auteurs | Année | Lecture | Fiabilité |
|---|---|---|---|---|---|
| S60 | MQL5 Order Retries — https://huttertrade.com/articles/mql5-order-retries-what-drives/ | Evan Hayes | 2026 | entier | bonne |
| S61 | OrderSend retries and circuit breaker — https://www.mql5.com/en/articles/23315 | Ushana Kevin Iorkumbul | 2026 | première partie | bonne |
| S62 | Unified Order Execution Gateway — https://www.mql5.com/en/articles/23532 | Iorkumbul | 2026 | longs extraits | bonne |
| S63 | Broker Reality Check (Part 1) — https://www.mql5.com/en/articles/23327 | Walter Marcelo Rando | 2026 | première moitié | bonne |
| S64 | Codes retour du serveur — https://www.mql5.com/en/docs/constants/errorswarnings/enum_trade_return_codes | MetaQuotes | sans date | liste entière | haute |
| S65 | OrderSend — https://www.mql5.com/en/docs/trading/ordersend ; livre MQL5 https://www.mql5.com/en/book/automation/experts/experts_ordersend_ordersendasync | MetaQuotes ; Korotky | sans date | extraits | haute |
| S66 | OnTradeTransaction — https://www.mql5.com/en/docs/event_handlers/ontradetransaction | MetaQuotes | sans date | extrait | haute |
| S67 | Final Notice FXCM — https://www.fca.org.uk/publication/final-notices/forex-capital-markets-limited.pdf | FCA | 2014 | extrait | haute |
| S68 | FXDD — https://www.cftc.gov/PressRoom/PressReleases/6697-13 (et plainte NFA) | CFTC, NFA | 2013 | extraits | haute |
| S69 | Circulaire C343 — https://www.cysec.gov.cy/CMSPages/GetFile.aspx?guid=8e1e0215-0516-4280-a501-836e492e9ce8 | CySEC | 2019 | extraits | haute |

Les numéros S33 à S35, S45 et S50 ne sont pas utilisés. S14, S30, S49 et S55 ont été lus mais n'apportent rien de décisif : S14 dit que MT5 n'a pas de réglage de glissement ; S30 montre 1 004 trades en 8 mois avec 56 % de gagnants et un PF de 1,27, sur une période trop courte ; S49 a été retiré par son auteur ; S55 mesure une dérive défavorable d'environ un demi-tick après un ordre limite rempli. Règles de Fusion Markets : voir `docs/recherche/fusion_indices.md` (sections 4.7, 4.8 et 5), déjà faites par le projet à partir des documents officiels.

---

## 2) Ce qu'on y apprend

### 2.1 Combien de particuliers survivent

- **France, 14 799 clients actifs, 4 ans** : 89,4 % perdants ; perte moyenne 10 887 €, médiane 1 843 € [S36].
- **Plus on passe d'ordres, plus on perd** [S36] :

| Nombre d'ordres | Résultat moyen |
|---|---|
| 100 et plus | −15 043 € |
| 1000 et plus | −31 349 € |
| 2000 et plus | −43 784 € |
| 5000 et plus | −75 394 € |

- La même étude ne voit pas d'apprentissage avec le temps [S36].
- **3 038 clients CFD, 2015–2019** : environ 84 % perdants ; plus de 47 % perdent 90 à 100 % de leur dépôt. Petit capital et forte marge utilisée sont les deux facteurs principaux [S37].
- **Futures d'indice, Brésil** : parmi 1 551 day traders restés plus de 300 jours, 97 % perdent. La perte **brute** est déjà de −27,83 $ par jour, et −48,81 $ après frais [S39]. Les frais n'expliquent donc pas tout.
- **Taïwan** : 97 % des day traders sont susceptibles de perdre [S40, résumé].
- Ces études portent surtout sur des humains. Je n'ai trouvé aucune statistique fiable limitée aux robots de scalping sur indices.

### 2.2 Le piège du win rate

| Population | Trades gagnants | Traders gagnants | Gain moyen / perte moyenne |
|---|---|---|---|
| 3 103 day traders, durée médiane 16 min [S41] | 62,8 % | 16,2 % | pertes bien plus grandes |
| 5 164 clients FTSE et DAX [S42] | 61 % | 25 % | 69,90 £ / 143,30 £ |
| Étude Ivantchev [S43] | 63,86 % | — | 15,82 / 38,23 pips |
| MyFXBook [S44] | 63,4 % | 21 % | — |

**Le seuil de rentabilité** [S25] : `p* = (SL + coût) / (SL + TP)`.

Trois cas sur indices [S25] :

| Cas | Win rate | Seuil | Résultat |
|---|---|---|---|
| US100, retour à la moyenne, réel | 66,7 % | 84,3 % | PF 0,37 ; 4 trades font plus que toute la perte |
| US30, modèle d'IA H1, TP 150 / SL 200, test glissant de 641 trades | 57,1 % | 57,6 % | environ −1,8 point par trade |
| UK100, heures fixes, test 5 187 trades | 71,2 % | environ 68 % | PF 1,13 |
| UK100, le même en réel, 126 positions | 64,5–66,3 % | environ 68 % | PF 0,68–0,70 |

- L'auteur parle d'une baisse « normale » de 5 à 7 points de win rate entre test et réel [S25]. Pour l'UK100, il précise que l'écart au seuil n'est **pas** significatif (z ≈ −0,93) et que la taille avait été multipliée par dix en route.
- Le modèle US30 : passer à une géométrie 150/150 abaisse le seuil mais le win rate tombe à 48,1 % [S25]. **Changer SL et TP bouge les deux nombres.**
- Une sortie qui verrouille de petits gains a monté le win rate dans 68 réglages sur 68, et a perdu dans 68 sur 68 [S9].

**DÉDUCTION, convention à fixer.** La formule compte SL et TP depuis un prix sans spread. Si le moteur mesure SL et TP depuis le prix d'exécution (ask pour un achat) et sort au bid, alors un stop perd exactement SL et un objectif gagne exactement TP. Le spread est déjà dans la probabilité d'atteindre chaque barrière. Le seuil devient `SL / (SL + TP)`, plus le glissement. Compter le spread une fois de plus serait un double comptage, erreur que S25 a justement trouvée dans son rapport.

### 2.3 Le coût rapporté au mouvement

- Coût A/R au plus égal à 10 % du mouvement type d'une heure : 20 instruments sur 81 avec le spread seul ; 3 seulement avec la commission de l'auteur : DE30, US30, US100 [S26].
- Spread en part d'un mouvement type [S22] :

| Indice | Sur 30 min | Sur 2 h |
|---|---|---|
| GER40 | 5,3 % | 2,4 % |
| NAS100 | 6 % | 2,6 % |
| US500 | 10,9 % | 4,9 % |

- Règle d'arrêt d'un scalpeur DAX : abandonner si spread médian / mouvement médian dépasse 25 %. En été, il trouvait 0,43 ou plus, avec un spread de 3,4–3,7 points [S20].
- **Lien avec le projet** : les mesures provisoires de ScalpIA (coût / agitation d'une minute) donnent NAS100 0,28, GER40 0,39, US30 0,44, US500 0,53. Le classement va dans le même sens que ces sources.

### 2.4 Le spread selon l'heure

**Nasdaq, démo Darwinex, mai 2026** [S16] : 13,7 points pendant la première heure après la pause ; 10,8 à 12,2 la nuit ; 10,5 à 11,3 à Londres ; 8,7 à 9,2 en séance de New York.

**Nasdaq, Dukascopy 2015–2026** [S18] : spread médian 0,0062 % en séance, 0,0151 % hors séance. À 09:30 NY, le spread fait 1,1 % de l'amplitude de la demi-heure ; à 23:30, 18,6 %. L'auteur ne trouve aucune heure avec une direction fiable.

**DAX, Dukascopy, spread médian par heure UTC** [S17] :

| Heure UTC | Spread médian (points) |
|---|---|
| 8 h – 14 h | 1,302 |
| 7 h | 1,442 |
| 15 h | 1,352 |
| 16 h – 19 h | 2,04 à 2,37 |
| 20 h | 2,62 |
| 21 h | 8,0 |
| 22 h – 23 h | environ 7,43 |
| 0 h – 5 h | environ 3,84 (90e centile : 8) |

**US30, 90 jours** [S19, fiabilité basse à moyenne] : médiane 1,3 point en séance NY, 5,4 en Asie, 14,2 entre 21:55 et 22:15 GMT.

**Annonces** [S19] : inflation US 1,2 → 16,5 ; emploi US 1,3 → 18 ; Fed 1,2 → 22. Retour : 9,5 à +30 s, 4,2 à +60 s, 2,1 à +90 s, normal à +120 s.

**Attention aux barres M1** : chez un broker, le spread stocké dans les barres est presque constant depuis 2022, donc un test sur OHLC ne voit rien de tout cela [S16].

### 2.5 Ce que le testeur MT5 fait vraiment

- Le délai simulé s'applique aux demandes de l'EA. Il ne s'applique pas au déclenchement des stops et ordres en attente [S1].
- Délai aléatoire : 0 à 8 s dans 90 % des cas, 9 à 18 s dans 10 % [S1].
- En ticks réels, si les ticks d'une minute ne collent pas à la barre M1, tous les ticks de la minute sont jetés et remplacés par des ticks fabriqués. Idem si la minute n'a pas de ticks [S2].
- 100 % des stops, SL et TP valides sont remplis au tick déclencheur. Le TP reçoit même le bonus d'un saut favorable [S3].
- En mode OHLC 1 minute, tout est rempli au niveau exact [S3].
- 55 à 59 % de tout l'écart mesuré vient d'**une seule heure** : le changement de jour et la reprise après la pause [S3].
- Un test de 1 minute « tick généré » a ajouté 23,7 à 29,0 % de profit et 10 à 13,7 points de win rate par rapport aux ticks réels [S9].
- Délai de 500 ms : −11,8 % sur un an. Délai de 2 s : −53,5 % et baisse maximale triplée [S9].

### 2.6 Le glissement mesuré sur indices

**Démo XM, lot mini, novembre–décembre 2026, 1 070 exécutions** [S4]. Allers-retours au marché avant la clôture :

| Indice | Glissement moyen (bp) | Spread moyen (bp) |
|---|---|---|
| US100 | +0,092 | 0,817 |
| US500 | +0,025 | 0,920 |
| US30 | +0,021 | 0,820 |
| JP225 | +0,004 | 1,013 |
| GER40 | +0,025 | 1,430 |

- Les médianes sont à 0 dans ce moment calme.
- US100 à 10:00 NY : moyenne +0,445 bp, 90e centile +1,812, maximum 5,399 ; 58 % des entrées pires que la cote.
- **Stops GER40, 261 cas** : moyenne +0,237 bp (0,61 point), médiane +0,151, 90e centile +0,435, maximum 8,866. 258 sur 261 sont pires, aucun n'est meilleur.
- Latence : médiane 289 ms, 90e centile 644 ms. Soir de la Fed : 4,6 à 9,6 s.
- Un stop GER40 pendant la Fed a glissé de 23,04 points, 37 fois la moyenne.
- L'auteur dit que c'est « un plancher, pas une estimation » : une vraie cassure se déclenche quand le prix court.

**Démo contre réel** : sur la démo MetaQuotes, 20 exécutions sur 20 étaient au niveau exact [S3]. Une démo peut donc cacher le glissement.

**Autres témoignages** : 340 ordres réels chez un autre broker, 6,2 % de glissements favorables et 5,3 % défavorables, 3 rejets, tous à l'annonce de l'emploi US [S15, fiabilité basse].

### 2.7 Parité entre test et réel

- Bots avec PF de test de 1,55 à 13,65 : en réel, 0,20 à 1,04, ou aucun trade. Causes données : fuite du futur, brut pris pour du net, régime pris pour un avantage, trop d'essais [S23, S27].
- La même équipe, après correction : 86 à 100 % des entrées réelles ont un jumeau simulé ; écart moyen d'au plus 0,84 bp ou 0,06 R par trade [S27]. **L'exécution se modélise ; le faux signal ne se répare pas.**
- 888 stratégies : le Sharpe du test n'explique presque rien du Sharpe réel (R² < 0,025) [S13, résumé].
- Six défauts dans un système réel [S10] : flux partiel ; prix ajustés ; taille dépassant la limite ; UTC pris pour New York ; donnée manquante mise à zéro en silence pendant 4 mois ; réglage activé mais jamais branché. Leur parade : rejouer les jours réels et exiger des décisions identiques.
- Même EA, deux brokers : +2 210 contre +550 [S9].

### 2.8 Ce que donnent les règles simples

**DAX, barres de 5 min, 2016–2026, coût 1,2 point A/R, 21 variantes, 0 retenue** [S21] :

- jouer contre un grand mouvement des 15 premières minutes : de −3,55 à −13,7 bp selon la variante. Le mouvement continue, mais l'auteur écrit que ce n'est **pas** une raison de jouer la suite : une variante sur seize aussi forte peut venir de la chance ;
- barre de 5 min extrême (3 à 4 fois la normale), contrée 15 ou 30 min : +0,68 point brut au mieux, pour 1,2 de coût ;
- contre le mouvement de l'enchère de clôture : +1,15 point brut au mieux ;
- achat 08:00–09:00 (Francfort) si **le DAX** a baissé pendant la dernière heure US de la veille : +1,45 bp net, t = 1,75 contre des entrées au hasard, n = 822, 2016–2022, 5 années sur 7 positives ; presque rien à coût doublé (t = 0,58) ; après une hausse : −1,22 bp ; tous les jours : +0,06 bp ;
- modèle d'IA à 14 variables, 30 min : +0,26 point brut, t = 1,14 ; −0,71 bp après coût ;
- modèle commun à 4 marchés, tenue 2 h, 2023–2024 : +0,54 bp net, mais les achats font +1,13 et les ventes −1,28 : c'est la hausse du marché, pas une prévision.

**MNQ, 14 familles, 947 jours, hors échantillon 2023–2025, coût 2 points** [S24] :

- 11 familles : gain brut de 0,07 à 1,50 point, sous le coût ;
- cassure d'ouverture à l'achat, tenue 75 min : +2,82 points net, t = 0,88 ; à la vente : −2,16 ;
- grandes barres de nuit : t = −11,52 dans le sens de la barre au premier pas. Le mouvement est fini quand la barre se ferme. En brut, l'effet inverse ne fait que 0,27 point ;
- fausses cassures des extrêmes de nuit, 6 442 cas : les deux sens perdent ;
- après les annonces : pas de dérive (t de 0,14 à 0,69).
- Deux signaux « témoins » passent, avec des modèles de régime et une tenue d'environ une heure. Mais ils ont été choisis après 53 essais ou plus, et un retard de 15 min inverse le résultat de l'un d'eux (t de +4,30 à −2,78). À ne pas prendre pour un avantage prouvé.

**Autres** :

- Stochastique US500 H1, 5 194 trades : +0,5 bp brut contre 1,8 bp de spread [S23].
- LightGBM à 37 variables sur US100 : direction +0,26 bp (t = 0,16), mais **volatilité prévisible, R² 0,63** [S23].
- Cassure de la première heure sur DAX, 3 639 trades : +2,03 bp net, t ≈ 1,8, surtout après 2021 [S23].
- 25 combinaisons « cassure × marché », 55 337 trades : aucune ne bat le marché aléatoire après correction du moteur [S28, page d'index].
- RSI et chandeliers en journalier : 4 familles sur 5 réfutées, la tendance reste non concluante [S29].

### 2.9 Sorties et ordres limites

- Environ 23 000 trades : gérer le stop change le résultat d'au plus 0,02 R ; toutes les versions perdent [S46].
- MNQ, 1 063 trades : le stop suiveur monte le win rate à 53 % mais baisse l'espérance. Fermer après 30 min si le trade n'est pas gagnant coûte 17,7 points de réussite ; après 120 min, neutre [S47].
- NQ, 3 491 trades bruts : stop à zéro → 36,6 % de gagnants et +0,2005 R ; sans → 46,8 % et +0,2342 R [S48].
- Sur un CFD, un achat limite se déclenche quand l'**ask** touche le niveau : le spread est toujours payé [S54].
- 2,1 millions de signaux en devises, cible 0,5 R, M1 : limite remplie à 85,3 %, win rate 60,3 % contre 66,1 % au marché ; même perte finale, −33 R pour 100 trades [S51].
- Crypto, limite à 0,25 % : remplie 62,8 % du temps. Les signaux remplis font −0,25 %, les signaux manqués +0,43 % [S52]. **Le tri se fait contre nous.**

### 2.10 Ce que des brokers ont déjà fait

- FXCM (2006–2010) gardait les glissements favorables : 9 828 677 $ ; amende de 4 M£ [S67].
- FXDD : seuils asymétriques, 265 696 trades touchés selon la NFA [S68].
- Contrôle de 11 firmes à Chypre : retard ajouté jusqu'à 4 s, clients gagnants envoyés vers une moins bonne exécution, limites asymétriques, durée minimale de 2 minutes pour fermer un gain [S69].
- **Conséquence** : mesurer le glissement favorable et défavorable **séparément**.
- **Fusion Markets** (faits déjà établis dans `fusion_indices.md`, section 5) : la FAQ internationale autorise le scalping ; le contrat VFSC range pourtant « scalping » parmi les fautes possibles ; le contrat européen interdit le scalping et les robots sans accord écrit. À régler par écrit avant tout compte réel. Rien ici n'accuse Fusion des pratiques ci-dessus.

### 2.11 Construire un EA robuste

**Au démarrage** [S62, S63] : lire mode de remplissage, niveau de stops, niveau de gel, mode de trading, pas de prix, pas et minimum de lot, type de compte (hedging ou netting), heures de séance. Refuser de trader si une valeur manque ou vaut 0 là où c'est impossible. Un niveau de stops à 0 peut vouloir dire « variable » (2 à 3 fois le spread) et non « aucun » [S63].

**Remplissage** : FOK écrit en dur chez un broker qui ne l'accepte pas donne 10030 et zéro trade [S63]. Lire `SYMBOL_FILLING_MODE`, puis essayer FOK → IOC → RETURN [S62].

**Envoi** : `OrderSend` à `true` veut dire « demande acceptée », pas « exécutée » : il faut lire le code retour [S65].

**Table de décision** (codes : [S64] ; tri : [S60, S61, S62] ; les cas non traités par ces sources sont une DÉDUCTION) :

| Code | Sens | Action proposée |
|---|---|---|
| 10008, 10009 | placé, fait | attendre et vérifier la position réelle |
| 10010 | partiel | accepter le volume réel ; ne pas compléter |
| 10004, 10020, 10021 | requote, prix changé, pas de cotation | un nouvel essai, seulement si le signal et le spread sont encore bons |
| 10012, 10031 | délai dépassé, connexion | **état INCONNU** : vérifier ordres, positions, historique avant tout renvoi |
| 10024 | trop de demandes | attendre plus longtemps |
| 10014, 10015, 10016, 10030 | volume, prix, stops, remplissage invalides | ne pas renvoyer tel quel ; corriger ou abandonner |
| 10017, 10026, 10027, 10042 à 10046 | trading interdit ou limité | arrêter les entrées, prévenir |
| 10018 | marché fermé | ne pas insister ; revoir l'horaire |
| 10019 | marge insuffisante | arrêter les entrées |
| 10029 | gelé, trop près du prix | laisser le SL déjà en place |
| 10036 | position déjà fermée | considérer comme fermé après vérification |

S61 range le délai dépassé et la perte de connexion parmi les cas à renvoyer. S60 explique que c'est dangereux, car MT5 n'a pas de clé qui empêche un doublon. **Je retiens S60.**

**Anti-doublon** [S60, S61, S66] : un verrou par signal ; un journal écrit avant l'envoi ; une relecture au redémarrage ; refus par défaut si l'état est inconnu. Les événements `OnTradeTransaction` peuvent arriver dans le désordre, et la file est limitée à 1024.

**Disjoncteur** [S61] : après N échecs de suite, bloquer les entrées, attendre, puis réessayer une fois. Le blocage ne doit **jamais** empêcher une fermeture (DÉDUCTION).

**`Sleep()`** bloque le traitement des ticks [S61]. Pour un scalpeur, mieux vaut une machine à états qu'une pause (DÉDUCTION).

**Clôture anticipée** : un jour court, la fermeture a été refusée (10018) et une position de 60 secondes a duré 5 heures [S4]. Il faut un calendrier des jours courts et une marge avant la fermeture.

**Hedging et netting** : la famille de codes 10044–10046 montre que certaines opérations peuvent être refusées selon le compte [S64]. DÉDUCTION : suivre la position par ticket en hedging, par symbole en netting ; ne tenir qu'une position à la fois donne le même comportement dans les deux cas.

---

## 3) Hypothèses testables

### Conventions communes

- `m` = prix milieu ; `s` = ask − bid ; `ATRk` = amplitude moyenne vraie sur k barres M1, au milieu.
- Entrée : achat à l'ask, vente au bid, au premier tick **après** la fin de la barre du signal et après la latence simulée.
- Sortie : stop au prix suivant disponible ; objectif limite rempli au niveau, sans bonus, et seulement si le prix l'a dépassé.
- Témoins obligatoires pour chaque règle : entrées au hasard à la même heure, même sens moyen, mêmes SL et TP ; marché fabriqué sans direction (H1).
- Mesures : trades par jour, win rate, seuil, écart au seuil, espérance nette en bp et en R, t par jour, résultat par année, part du gain due aux 5 meilleurs jours.
- Chaque réglage essayé compte comme un essai.
- « Gain attendu » = gain pour le résultat final du projet, pas promesse de profit.

### H1 — Le moteur ne doit rien gagner sur un marché sans direction

- **Définition** : pour chaque minute, tirer à pile ou face ; si face, refléter tous les prix de la minute autour de son ouverture. Signe au hasard aussi pour le saut d'ouverture de séance. Garder heure, spread et taille des barres. Lancer toute la chaîne sans la changer. Attendu : espérance = −coûts, à ±0,03 R.
- **À balayer** : 20 tirages au moins ; barres et ticks ; chaque type d'entrée et de sortie.
- **Sens, horizon, heures** : sans objet (contrôle).
- **Annoncé** : une vieille chaîne affichait +0,28 R au lieu de −0,16 R (règle A) ; jusqu'à +0,51 R au lieu de −0,14 R sur le DAX avec stop suiveur [S28].
- **Coût de test** : moyen. **Gain attendu : élevé**, car cela évite de choisir un faux signal.
- **Pièges** : nécessaire mais pas suffisant ; ce qui se passe à l'intérieur de la minute n'est pas neutralisé [S28]. Refléter des ticks demande d'échanger bid et ask pour garder un spread positif (DÉDUCTION).

### H2 — Filtre « coût / mouvement attendu »

- **Définition** : `q = (s + glissement prévu) / médiane(|m(t+h) − m(t)|)`, la médiane étant prise sur les jours **passés**, à la même heure locale. Trader seulement si `q ≤ θ`.
- **À balayer** : h = 1, 3, 5, 10, 15, 30, 60 min ; θ = 5, 10, 15, 20, 25 % ; historique 20 ou 60 jours.
- **Sens** : celui du signal. **Heures** : toutes ; le filtre choisit.
- **Annoncé** : barre à 10 % sur 1 h [S26] ; arrêt au-delà de 25 % [S20].
- **Coût** : faible. **Gain attendu : élevé** : agit sur un coût mesurable avant l'entrée.
- **Pièges** : un filtre ne crée pas d'avantage. Il coupe aussi des trades ; mesurer l'espérance **totale** par jour.

### H3 — Décider sur l'écart au seuil, pas sur le win rate

- **Définition** : prendre le trade si `p̂ ≥ p* + marge`, avec `p*` calculé pour ce trade, dans la convention de la section 2.2.
- **À balayer** : marge = 0, 1, 2, 3, 5, 7 points ; TP/SL = 0,3 ; 0,5 ; 0,75 ; 1 ; 1,5 ; 2.
- **Annoncé** : cas US100, US30, UK100 [S25] ; perte de 5 à 7 points au passage en réel.
- **Coût** : faible une fois le modèle prêt. **Gain attendu : élevé.**
- **Pièges** : `p̂` doit être calibrée. Un TP très petit donne un beau win rate et un seuil presque impossible à dépasser.

### H4 — Spread relatif au moment de l'entrée

- **Définition** : `r = s / médiane(s sur w minutes passées)` ; entrer si `r ≤ ρ`.
- **À balayer** : w = 5, 15, 30, 60 min ; ρ = 1,0 ; 1,1 ; 1,25 ; 1,5 ; 2.
- **Annoncé** : pas de gain chiffré. Fondé sur les écarts horaires de S16 à S19.
- **Coût** : faible. **Gain attendu : moyen**, surtout contre les pires trades.
- **Pièges** : la médiane locale devient « normale » si le spread reste large une heure ; ajouter un plafond absolu en bp. Le spread des barres M1 peut être faux [S16].

### H5 — Exclure la pause, le changement de jour et les heures chères

- **Définition** : pas d'entrée pendant les X dernières minutes avant la pause ni les Y premières après ; fermer toute position X minutes avant.
- **À balayer** : X et Y = 5, 15, 30, 60 min ; fenêtres : 24 h ; 09:30–16:00 NY ; 09:00–17:30 Francfort.
- **Sens** : celui du signal.
- **Annoncé** : 55 à 59 % de tout l'écart des stops dans une seule heure [S3] ; DAX 1,302 en journée contre 8,0 à 21 h UTC [S17].
- **Coût** : faible. **Gain attendu : élevé** pour les stratégies qui tradent la nuit, faible pour les autres.
- **Pièges** : passage à l'heure d'été ; S20 a trouvé 25 événements décalés. Vérifier l'horaire de Fusion et non celui d'un autre broker.

### H6 — Après une annonce, attendre que le spread soit redevenu normal

- **Définition** : après l'heure prévue T, bloquer jusqu'à ce que `r ≤ ρ` pendant N secondes de suite, et au moins D secondes.
- **À balayer** : D = 60, 90, 120, 300 s ; N = 5, 15, 30 s ; ρ = 1,1 ; 1,25 ; 1,5. Comparer avec un blocage fixe de T−2 à T+15 min.
- **Annoncé** : retour vers +120 s [S19] ; stop de 23,04 points de glissement un soir de Fed [S4] ; pas de dérive après annonce [S24].
- **Coût** : moyen (calendrier daté sans fuite). **Gain attendu : moyen**, surtout sur les pertes extrêmes.
- **Pièges** : la mesure de S19 est peu vérifiable. Un modèle ne doit pas recevoir le résultat de l'annonce avant sa publication.

### H7 — Le signal doit survivre au retard

- **Définition** : refaire le même test avec une latence L entre signal et exécution, au tick valable à T+L.
- **À balayer** : L = 0, 100, 300, 650, 1000, 2000 ms, puis une barre entière.
- **Règle proposée** : garder un signal si l'espérance nette reste positive à 650 ms et perd moins de la moitié entre 0 et 650 ms.
- **Annoncé** : médiane 289 ms, 90e centile 644 ms [S4] ; −11,8 % à 500 ms, −53,5 % à 2 s [S9] ; changement de signe après une barre de 15 min [S24].
- **Coût** : faible. **Gain attendu : élevé** comme tri.
- **Pièges** : la latence augmente quand le marché bouge ; l'essayer aussi liée à la cadence des ticks.

### H8 — Glissement par type d'ordre et par heure

- **Définition** : entrée = cote + e ; stop = prix du tick suivant + g ; objectif = niveau exact, sans bonus.
- **À balayer** : e = 0 ; 0,1 ; 0,45 ; 1,8 bp ; g = 0 ; 0,25 ; 0,45 ; 1 bp ; valeurs doublées dans la demi-heure d'ouverture.
- **Annoncé** : US100 à 10:00 +0,445 bp en moyenne et +1,812 au 90e centile ; stops GER40 +0,237 bp en moyenne [S4].
- **Coût** : faible. **Gain attendu : élevé** : donne une fourchette honnête avant le réel.
- **Pièges** : mesures d'un autre broker, en démo, en lot mini. À remplacer par le journal de l'EA dès la première phase démo. Un stop déjà rempli au tick suivant contient une partie du glissement : `g` est un supplément prudent.

### H9 — Entrée limite en retrait contre entrée au marché

- **Définition** : après un signal d'achat, limite à `ask − k × ATR14`, valable n barres, remplie seulement si l'ask passe **sous** le niveau. Symétrique à la vente.
- **À balayer** : k = 0 ; 0,1 ; 0,25 ; 0,5 ; n = 1, 3, 5, 10.
- **Mesure clé** : résultat des signaux remplis, **et** des signaux manqués suivis au marché.
- **Annoncé** : win rate plus bas et même perte finale [S51] ; remplis −0,25 %, manqués +0,43 % [S52].
- **Coût** : moyen. **Gain attendu : faible.**
- **Pièges** : le tri défavorable ; oublier les signaux manqués ; distance minimale imposée aux ordres limites par Fusion (`fusion_indices.md` 4.7).

### H10 — Géométrie de sortie : win rate contre espérance

- **Définition** : sur les mêmes entrées, comparer une grille SL = a × ATR14, TP = b × ATR14, avec sortie au temps H.
- **À balayer** : a = 0,75 ; 1 ; 1,5 ; 2,5 ; b = 0,3 ; 0,5 ; 0,75 ; 1 ; 1,5 ; 2 ; H = 5, 15, 30, 60, 120 min.
- **Annoncé** : 68 réglages sur 68 avec un win rate plus haut et une perte [S9] ; US30 150/150 : seuil plus bas, win rate plus bas [S25].
- **Coût** : faible. **Gain attendu : moyen** : le choix compte pour le nombre de trades et la régularité, peu pour l'avantage lui-même.
- **Règle proposée** : maximiser le win rate **sous contrainte** d'espérance nette positive et de surplus contre les entrées au hasard.
- **Pièges** : stop très large = pertes rares et énormes ; imposer un risque par trade et une perte maximale par jour.

### H11 — Gestion du stop : ne rien faire comme référence

- **Définition** : comparer aucun réglage ; stop à zéro après +x R ; stop suiveur ; sortie partielle ; sortie au temps si le trade n'est pas gagnant.
- **À balayer** : x = 0,5 ; 0,75 ; 1 ; temps = 30, 60, 120 min.
- **Annoncé** : effet d'au plus 0,02 R [S46] ; stop à zéro +0,2005 R contre +0,2342 R [S48] ; 30 min nuisible, 120 min neutre [S47].
- **Coût** : faible à moyen. **Gain attendu : faible.**
- **Pièges** : un moteur à barres invente du gain avec le stop suiveur (+0,108 R brut sur marché aléatoire avec des bougies de 15 min) [S28]. À tester au tick seulement. Un stop resserré reste permis par les règles du projet ; un stop éloigné ne l'est pas.

### H12 — Achat GER40 de 08:00 à 09:00 après une baisse de la dernière heure US

- **Définition** : `x = m(16:00 NY) / m(15:00 NY) − 1`, mesuré **sur GER40** la veille (séance précédente). Si `x < −κ`, achat GER40 à 08:00 Francfort, sortie à 09:00.
- **À balayer** : κ = 0 ; 0,25 ; 0,5 ; 1 écart-type sur 60 jours ; entrée 08:00, 08:05 ; sortie 08:30, 09:00, 09:30. Rejeter si un seul réglage marche.
- **Sens** : achat seulement ; mesurer aussi l'inverse après une hausse.
- **Annoncé** : +1,45 bp net, t = 1,75, n = 822 [S21].
- **Coût** : faible. **Gain attendu : faible à moyen** : moins d'un trade par jour, preuve faible.
- **Pièges** : une des 21 variantes essayées ; tendance haussière du DAX ; à 08:00 le spread peut être celui d'avant-séance. À coût doublé, il ne reste presque rien (t = 0,58). Variante à garder en contrôle : même règle avec la baisse mesurée sur US500.

### H13 — Suivre, et non contrer, les grands départs du DAX

- **Définition** : `z = (m(09:15) − m(09:00)) / écart-type du même mouvement sur 60 jours`. Si `|z| ≥ Z`, entrer dans le sens de z à 09:15 Francfort.
- **À balayer** : Z = 1 ; 1,5 ; 2 ; 2,5 ; sortie à 15, 30, 60, 120 min ; SL = 1 ou 1,5 ATR du départ.
- **Annoncé** : contrer donne −3,55 à −13,7 bp selon la variante [S21]. **Attention** : la source teste le contraire, n'annonce aucun gain pour la suite, et l'attribue à la chance.
- **Coût** : faible. **Gain attendu : faible**, car l'auteur lui-même déconseille d'en tirer une règle.
- **Pièges** : la perte du contraire peut venir de quelques jours ; peu de trades. Entrée au tick réel après 09:15, avec glissement d'ouverture.

### H14 — Barre extrême de 5 minutes : petit retour

- **Définition** : `z = (clôture − ouverture) / médiane(|corps|, 50 barres)` ; si `z ≥ Z`, vente ; si `z ≤ −Z`, achat, au tick suivant.
- **À balayer** : Z = 3 ; 3,5 ; 4 ; 5 ; sortie 1, 2, 3, 6 barres ; heures : séance, nuit.
- **Annoncé** : DAX +0,68 point au mieux avant frais, coût 1,2 [S21] ; MNQ de nuit : 0,27 point brut contre 2 points de coût [S24].
- **Coût** : faible. **Gain attendu : faible.** Utile surtout comme variable pour l'IA.
- **Pièges** : signal statistiquement fort et pourtant inexploitable après coût.

### H15 — Cassure de la première heure (GER40) ou des 30 premières minutes (NAS100)

- **Définition** : H et B = plus haut et plus bas des M premières minutes. Achat au premier passage de l'ask au-dessus de H, vente au premier passage du bid sous B. Une entrée par sens et par jour.
- **À balayer** : M = 5, 15, 30, 60 ; tampon 0 ; 0,1 ; 0,2 ATR ; sortie 75 min, fin de séance ; SL = autre borne ou 1 ATR.
- **Annoncé** : DAX 60 min : +2,03 bp net, t ≈ 1,8, n = 3 639 [S23]. MNQ : achat +2,82 points net, t = 0,88 ; vente négative [S24]. 25 règles de cassure : aucune ne bat le hasard [S28].
- **Coût** : faible. **Gain attendu : faible à moyen.**
- **Pièges** : remplir au niveau alors que le prix est déjà plus loin ; 92 % de certaines cassures arrivent dans la première minute [S28] ; un cas de t = 6,44 est retombé à 1,55 après correction d'un faux remplissage [S22].

### H16 — Prévoir l'amplitude et s'en servir pour filtrer

- **Définition** : prévoir `A(h) = max(m) − min(m)` sur les h prochaines minutes, avec l'heure, la volatilité récente, la cadence des ticks et le spread. Trader si `s / A_prévue ≤ θ` ; régler SL et TP en part de `A_prévue`.
- **À balayer** : h = 5, 15, 30, 60 ; θ = 5 à 25 % ; modèle : médiane horaire, régression, arbres.
- **Sens** : fourni par le signal, jamais par ce modèle.
- **Annoncé** : R² de 0,63 pour la volatilité US100, contre rien pour la direction [S23].
- **Coût** : moyen. **Gain attendu : élevé** pour le nombre de bons trades et le coût relatif.
- **Pièges** : plus de volatilité = aussi plus de glissement ; aucun gain si le signal de sens est nul.

### H17 — Choisir l'indice sur le coût en séance, puis seulement chercher le signal

- **Définition** : pour chaque indice et chaque demi-heure, calculer q (H2) avec les spreads de Fusion. Classer par nombre de demi-heures où q est sous 10 %, à h = 30 et 60 min.
- **À balayer** : seuils 5, 10, 15, 20 % ; h = 5, 15, 30, 60.
- **Annoncé** : DE30, US30, US100 seuls sous 10 % à 1 h, commission de l'auteur comprise [S26] ; GER40 5,3 %, NAS100 6 %, US500 10,9 % à 30 min [S22].
- **Coût** : faible. **Gain attendu : élevé.**
- **Pièges** : « bon marché » ne veut pas dire « prévisible » [S26].

### H18 — Le win rate annoncé doit garder une marge de passage au réel

- **Définition** : avant l'épreuve finale, retirer Δ points au win rate hors échantillon et refaire l'espérance.
- **À balayer** : Δ = 0, 2, 5, 7 points.
- **Annoncé** : UK100 de 71,2 % à 64,5–66,3 % [S25] ; l'auteur parle de 5 à 7 points.
- **Coût** : faible. **Gain attendu : moyen** : évite de déployer un avantage trop mince.
- **Pièges** : un seul cas concret, mal isolé. Avec un très bon moteur, l'écart réel peut être bien plus petit [S27]. C'est un test de résistance, pas une prévision.

### H19 — Détecteur interne de « faux bon win rate »

- **Définition** : calculer en continu, sur 30 positions fermées ou plus : lot après perte / lot normal ; nombre de positions ouvertes dans le même sens à des prix de pire en pire ; plus grosse perte / gain moyen ; écart entre baisse maximale du solde et de l'equity ; durée moyenne des pertes / durée des gains.
- **Seuils de départ** : lot après perte ≥ 1,30 fois [S56] ; plus grosse perte > 20 gains moyens [S59]. À balayer : 10, 15, 20.
- **Annoncé** : méthode, pas un gain [S56, S59].
- **Coût** : faible. **Gain attendu : moyen** (sécurité et respect des règles du projet).
- **Pièges** : moins de 200 trades ou moins d'un an, la chance suffit [S59].

### H20 — Parité : rejouer chaque journée de démo dans le moteur

- **Définition** : apparier chaque trade de démo avec un trade simulé (même sens, même minute à 1 près). Mesurer part appariée, écart de prix à l'entrée et à la sortie, même type de sortie.
- **Seuils proposés** : au moins 90 % d'appariés ; écart moyen inférieur à 10 % du gain net attendu par trade ; aucune décision différente non expliquée.
- **Annoncé** : 86 à 100 % d'entrées appariées, écart d'au plus 0,84 bp [S27] ; l'égalité des décisions est nécessaire mais pas suffisante [S10].
- **Coût** : moyen. **Gain attendu : élevé** contre les bugs silencieux.
- **Pièges** : la démo peut remplir mieux que le réel [S3]. Vingt trades prouvent le code, pas l'avantage [S6].

### Ordre de test conseillé

1. H1, puis H7 et H8 : rendre le moteur honnête.
2. H17, H2, H5, H4 : choisir où et quand le coût est supportable.
3. H16, H3, H10 : amplitude, seuil et géométrie.
4. H12, H15, H13, H14 : signaux, tous contre entrées au hasard.
5. H11, H9 : réglages à faible gain attendu.
6. H6, H18, H19, H20 : sécurité et passage en démo.

---

## 4) Échecs et pièges documentés

### 4.1 Échecs de stratégies

1. 21 variantes de scalping DAX : aucune retenue après 1,2 point de coût [S21].
2. 65 idées au journal du même auteur : 2 passées, 53 échouées ; 480 sorties essayées, aucune ne sauve un mauvais signal [S22].
3. 14 familles sur le MNQ : aucune retenue [S24].
4. 761 263 variantes : le meilleur résultat dû au seul hasard vaut déjà 4,8 erreurs-types ; leur meilleur résultat sur données neuves : 1,85 [S23].
5. Bots avec PF de test jusqu'à 13,65 : en réel 0,20 à 1,04, ou aucun trade en 60 jours [S27].
6. EA SAR sur Nasdaq : −10 $ en 18 trades réels contre +50 $ en 15 trades simulés, le même jour [S7].
7. EA à +6,4 % en apprentissage et +0,84 % ensuite, soit 0,20 $ par trade, moins que le coût [S8].
8. Élan après l'ouverture US500 en réel : 30 trades, PF 0,54, arrêté par une règle fixée d'avance [S31]. Bon exemple de règle d'arrêt.
9. Une variante « 95 % de gagnants » gagne 10 $ et perd 250 $ : −300 $ pour 100 trades [S9].

### 4.2 Pièges de test

| Piège | Effet mesuré | Parade |
|---|---|---|
| Entrée au niveau après confirmation tardive | trades concernés : +0,95 à +1,05 R fictifs [S28] | entrer au prix du moment de la décision |
| Stop suiveur sur bougies de 15 min | +0,108 R brut fictif [S28] | ticks réels |
| Variable décalée de 3 heures | AUC 0,75 au lieu de 0,482 [S23] | test d'horodatage à chaque variable |
| Une barre du futur | 76 % → 40–56 % de réussite une fois corrigé [S9] | décaler chaque variable d'un tick |
| Spread en mauvaise unité (facteur 10) | faux scalpeur rentable [S32] | contrôler coût réel / coût prévu |
| Coût constant au lieu du spread réel | 53 candidats → 3 [S23] | spread de la seconde d'entrée |
| Coût compté deux fois | seuil faux de 0,5 point [S25] | une seule convention écrite |
| Coûts exagérés de 2 à 3,3 fois | risque de rejeter un petit vrai avantage [S23] | coût mesuré, puis coût stressé |
| Donnée manquante remplacée par zéro | 4 mois de décisions faussées [S10] | bloquer si donnée absente |
| « Ticks réels » avec qualité 0 % | ticks en fait fabriqués [S9] | lire la qualité mois par mois |
| T calculé sur le brut, gain affiché en net | conclusion fausse, corrigée par l'auteur [S24] | tout calculer en net |

### 4.3 Martingale, grille, stop très large : comment les voir

- Grille sur or : 1 007 trades, **100 % gagnants**, +30 990 $ fermés ; bilan réel **−20 426 $**, creux −71 301 $ [S58]. Les pertes étaient ouvertes.
- Martingale à 13 niveaux : jusqu'à 81,91 lots [S58].
- 1 589 paniers gagnants, puis le compte passe de 1 000 $ à 57 $ en une nuit [S57].
- 90 % de gains de 10 et 10 % de pertes de 120 : −3 par trade [S57].

**Signes d'alerte** [S56, S59] : lot qui monte après une perte ; plusieurs positions du même sens à prix de pire en pire ; baisse de l'equity bien plus grande que celle du solde ; plus grosse perte énorme par rapport au gain moyen ; aucune perte dans l'historique.

Tout cela est interdit par `docs/REGLES.md`. Ces signes servent à contrôler notre propre robot et à lire les vitrines des vendeurs.

### 4.4 Pièges d'exécution

- Stop plus proche que le spread à la reprise : 33 cas où le trade était déjà perdant au premier tick [S3].
- Jour court : position prévue pour 60 secondes, gardée 5 heures [S4].
- FOK en dur : zéro trade [S63].
- Deuxième ordre envoyé avant que la première position n'apparaisse [S61].
- Renvoi après délai dépassé : position double [S60].
- 63 % des stops sans prix de référence dans un premier journal, car l'ordre n'était pas encore dans l'historique [S4].
- Confusion entre point du broker et point d'indice [S4].

---

## 5) Variables utiles pour le modèle d'IA

Toutes sont calculées avec ce qui est connu **avant** l'envoi de l'ordre.

| Variable | Calcul | Pourquoi |
|---|---|---|
| spread_bp | s / m × 10 000 | coût immédiat |
| spread_rel_w | s / médiane(s, w min) | anomalie du moment [S16–S19] |
| spread_rel_heure | s / médiane(s, même demi-heure, 20 jours) | sépare heure chère et anomalie |
| cout_mouvement_h | H2, q | meilleur filtre selon S20 et S26 |
| amplitude_prevue_h | H16 | prévisible [S23] |
| seuil_p | p* du trade | la cible à dépasser [S25] |
| sl_en_spreads, tp_en_spreads | SL / s, TP / s | stop trop près du bruit [S3] |
| minute_depuis_ouverture, minute_avant_cloture | heure locale NY ou Francfort | coût et volatilité |
| minutes_depuis_pause, minutes_avant_pause | horaire de Fusion | zone de pires écarts [S3] |
| minutes_avant_annonce, minutes_depuis_annonce | calendrier connu d'avance | spread et latence [S4, S19] |
| jour_court | 0 ou 1 | sortie refusée [S4] |
| cadence_ticks | ticks en 10 s et 60 s / médiane horaire | activité ; seul substitut du volume |
| age_dernier_tick, plus_grand_trou_60s | secondes | flux figé |
| saut_moyen_tick | médiane des écarts absolus entre ticks | risque de stop dépassé |
| volatilite_1_5_30 | écart-type des rendements M1 | amplitude à venir |
| ratio_volatilite | volatilité 5 min / 60 min | début d'accélération |
| z_barre_5m | H14 | faible seul, peut-être utile combiné [S21, S24] |
| z_15_premieres_min | H13 | suite des grands départs [S21] |
| rendement_derniere_heure_US | H12 | conditionne le matin du DAX [S21] |
| position_dans_range_ouverture | (m − B) / (H − B) | contexte de cassure [S23, S24] |
| latence_recente, glissement_recent | médiane des 20 derniers ordres | **pour bloquer, pas pour apprendre** : absent de l'historique |

**À éviter** : volume du CFD comme s'il était réel ; résultat d'une annonce avant publication ; heure du serveur sans correction d'heure d'été ; niveau brut du prix ; statistiques calculées sur toute la période.

**Cible conseillée** : espérance nette du trade ou « gagne après coût », avec la vraie valeur des sorties au temps. Voir `ia_selection_de_trades.md` pour la validation et la calibration.

**À enregistrer par l'EA dès la démo** [S4, S6, S11] : heure du signal, bid et ask du signal, prix demandé, prix obtenu, heure d'envoi et de retour, code retour, type d'ordre, spread, raison de sortie, prix de référence du stop, version du modèle.

---

## 6) Pistes non trouvées ou non vérifiées

1. **Aucune mesure indépendante de Fusion Markets** sur indices (glissement, latence, rejets). La vitesse de 4 à 34 ms notée dans `fusion_indices.md` vient du broker lui-même. À mesurer en démo, puis à considérer comme un plancher.
2. **Écart démo contre réel** : aucune étude chiffrée trouvée sur les indices.
3. **Taux de survie des robots de scalping sur indices** : aucune statistique publique fiable. Les études parlent de particuliers en général.
4. **Niveau de stops de Fusion sur les indices** : non publié ; à lire dans MT5.
5. **Glissement favorable et défavorable chez Fusion** : inconnu.
6. Papiers vus en titre ou résumé seulement, **non lus** : arXiv 2605.17724, 2609.34510, 2612.31948, 2610.05077, 2604.27150. Rien n'est repris d'eux.
7. Le papier S24 cite un article compagnon sur la nuit de Nasdaq avec un numéro arXiv non attribué ; non retrouvé.
8. S13 et S40 : résumé seul. S41 à S44 : extraits seulement.
9. Mesures horaires de S16 à S19 : autres brokers ou Dukascopy. Seule la **forme** par heure est transposable, et encore, à vérifier sur les ticks du projet et sur Fusion.
10. S23, S25, S26 et S27 viennent du même site, dont les textes sont écrits par des agents d'IA sans relecture humaine de chaque page. Ce n'est qu'**une** source indépendante. Idem pour S21 et S22.
11. S28 explique en partie S5 : même auteur. Ce n'est pas une confirmation indépendante.
12. Aucun auteur lu ne montre un scalping d'indices à la fois très fréquent, à win rate très élevé, sans martingale et gagnant net en réel sur longue durée. Ce n'est pas une preuve d'impossibilité, mais c'est le constat le plus important de cette recherche.
