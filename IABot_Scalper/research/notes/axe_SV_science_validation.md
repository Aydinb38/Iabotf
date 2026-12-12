# Axe SV — Science 2 : taux de base, surapprentissage, validation, ML intrajournalier, risque

- Date : 2026-12-12
- Rédaction : sous-agent « chercheur quantitatif » du workflow IABot_Scalper (axe `science_validation`)
- Contexte : EA de scalping / intrajournalier MetaTrader 5 pour un particulier, compte CFD chez un courtier ECN de type IC Markets Raw.
- Statut : notes de recherche. Aucun code, aucune donnée de marché téléchargée, aucun backtest exécuté dans cet axe.

Règles appliquées dans ce document :

1. Seules figurent les sources réellement ouvertes et lues pendant cette session (43 identifiants SV-01 à SV-43).
2. Le champ « lecture » est exact : `integral` (article ou page lu en entier ou en grande partie), `resume_abstract` (résumé ou extraits seulement).
3. Les chiffres sont recopiés avec leur unité, leur période et leurs conditions. Les calculs faits par moi à partir de ces chiffres sont marqués **[calcul SV]**. Les choix qui relèvent de mon jugement, sans source directe, sont marqués **[jugement SV]**.
4. Notes de qualité : A = revue à comité de lecture ou document officiel ; B = working paper sérieux, données officielles ; C = blog sérieux, préprint indépendant, mémoire, retour d'expérience ; D = marketing ou invérifiable.

---

## 0. Résumé exécutif (à lire en premier)

1. **Taux de base très défavorable.** 97 % des day traders brésiliens ayant persisté plus de 300 jours perdent de l'argent après frais (SV-01). Moins de 1 % des day traders taïwanais sont prévisiblement rentables (SV-02). 74 % à 89 % des comptes CFD de détail perdent selon l'ESMA (SV-04). Chez IC Markets EU, le chiffre publié est 73,46 % (SV-05). La médiane du secteur est de 74,1 % (SV-39).
2. **Les bots « IA » ne changent pas ce constat.** Le régulateur américain (CFTC) qualifie les promesses de « 100 % win rate » de signal de fraude (SV-08). Lors du concours Alpha Arena de 2025, les frais dominaient le PnL des agents LLM qui sur-tradaient (SV-09). En saison 1, 4 modèles sur 6 ont perdu entre 30 % et 64 % ; sur les saisons 1 et 1.5, 31 comptes sur 38 ont fini perdants (SV-40).
3. **Le backtest ment presque toujours quand on itère.** Sur 888 algorithmes Quantopian, le Sharpe de backtest explique moins de 2,5 % de la variance du Sharpe réel (SV-14). Tester seulement 10 configurations sur du bruit donne un Sharpe in-sample attendu d'environ 1,57 (SV-10). Il faut donc déclarer le nombre d'essais N, calculer le DSR (SV-12) et la PBO (SV-11), et exiger t ≥ 3 (SV-13).
4. **La « suroptimisation » demandée par l'utilisateur va à l'encontre de toutes les preuves.** Chaque essai supplémentaire augmente le Sharpe in-sample attendu sans rien améliorer hors échantillon (SV-10, SV-12, SV-14). Mieux vaut optimiser peu de paramètres, sur des plages larges et sur un plateau.
5. **Le vrai scalping de détail (quelques secondes à quelques minutes, motifs OHLCV ou ML) sur FX majeurs ne survit pas aux coûts.** Aucune paire FX n'est rentable après coûts sur 1 à 30 minutes (SV-20). Sur micro-Nasdaq, 14 familles de signaux sur 14 échouent face à la friction (SV-22). La précision des modèles ne se traduit pas en profit (SV-21). En HFT, l'avantage vient de la vitesse relative, et un EA de détail est lent (SV-29).
6. **La seule famille intrajournalière avec un socle académique multi-marchés est le momentum intrajournalier de fin de séance sur indices actions** (SV-30, SV-31, SV-33). Il repose sur un mécanisme économique : les couvertures gamma et les ETF à levier. Mais l'effet est faible (R² de 1 % à 3 %), sensible aux coûts et en déclin récent : il disparaît hors échantillon dans SV-32, et la stratégie « Noise Area » sur SPY tombe à un Sharpe hors échantillon de 0,39 en 2024-2026 (SV-34, SV-35).
7. **Leviers qui fonctionnent le mieux :** filtrer par les coûts (n'entrer que si le gain attendu dépasse 2 fois le coût, SV-19), ajouter une hystérésis entrée/maintien (SV-28), filtrer par régime avec des modèles persistants (SV-25, SV-26) et dimensionner en Kelly fractionnaire en ciblant la volatilité (SV-27, SV-23, SV-24). Ces outils réduisent la rotation et le risque ; ils ne créent pas d'alpha à partir de rien.
8. **Le taux de réussite n'est pas un objectif.** Les stratégies intrajournalières les mieux documentées gagnent dans 43 % à 45 % des cas seulement (SV-34, SV-35). Un taux élevé avec un petit take profit et un gros stop exige un seuil de rentabilité de 84 % à 89 % (tableau section 6.3), qu'une petite erreur d'estimation fait basculer en perte.
9. **Conséquence pour l'EA :** viser un EA intrajournalier à faible fréquence (de 1 à quelques trades par jour) sur indices CFD, avec un module « sécurité et coûts » strict, plutôt qu'un scalper M1 à haute fréquence. Seule une incubation prospective (démo puis micro-lots) avec des critères d'arrêt fixés d'avance peut établir l'avantage (SV-35).

---

## 1. Taux de base : ce qui arrive réellement aux particuliers

### 1.1 Day traders sur marchés organisés

**SV-01 — Chague, De-Losso, Giovannetti, « Day Trading for a Living? »** (working paper FEA-USP n° 2019-47 ; SSRN 3423101, révision du 15/06/2020). Note B (working paper, données CVM officielles). Lecture : integral.
URL : https://papers.ssrn.com/sol3/papers.cfm?abstract_id=3423101 (PDF : https://repec.eae.fea.usp.br/documentos/Chague_Losso_Giovannetti_47WP.pdf)

- Population : tous les particuliers ayant commencé le day trading sur le mini-Ibovespa entre 2013 et 2015, soit 19 646 personnes. Données CVM (l'équivalent brésilien de la SEC).
- Part des traders avec profit net positif selon le nombre de jours tradés :

  | Jours tradés | Effectif | Profit net positif |
  |---|---|---|
  | 1 jour | 1 111 | 29,8 % |
  | 2 à 50 | 9 978 | 15,5 % |
  | 51 à 100 | 3 100 | 8,9 % |
  | 101 à 200 | 2 738 | 6,8 % |
  | 201 à 300 | 1 168 | 5,4 % |
  | plus de 300 | 1 551 | 3,0 % |

  La décroissance est monotone, « comme à la roulette ».
- Persistants (plus de 300 jours) : 97 % perdent. 47 sur 1 551 (3,0 %) sont rentables. 17 (1,1 %) gagnent plus que le salaire minimum (16 US$/jour). 8 (0,5 % dans le corps du texte, 0,4 % dans le résumé de 2019) gagnent plus qu'un guichetier débutant (54 US$/jour). Le meilleur gagne 310 US$/jour, avec un écart-type quotidien de 2 560 US$. Les 8 meilleurs ont un écart-type compris entre 632 et 3 308 US$.
- Profit net quotidien des persistants : moyenne −48,81 US$, médiane −23,21 US$, minimum −2 715,88 US$, maximum 310,21 US$.
- Pas d'apprentissage : le profit moyen ne s'améliore pas avec l'expérience. Il est de −47,34 US$/jour sur les 250 premiers jours et de −51,65 US$/jour ensuite.
- Concurrence algorithmique : la part des transactions conclues par des HFT passe de 11,6 % (2012) à 41,9 % (2017). Une plus forte présence des HFT est associée à de plus grosses pertes des particuliers.
- Les frais de bourse et de courtage sont inclus. Les impôts, les plateformes et les cours ne le sont pas, donc la réalité est pire.

**SV-02 — Barber, Lee, Liu, Odean (2014), « The cross-section of speculator skill: Evidence from day trading »**, Journal of Financial Markets 18:1-24. Note A. Lecture : integral (extraits substantiels).
URL : https://faculty.haas.berkeley.edu/odean/papers/Day%20Traders/The%20Cross-Section%20of%20Speculator%20Skill.pdf

- Taïwan, 1992-2006 : environ 450 000 day traders par an.
- Environ 20 % sont rentables nets une année donnée. Moins de 1 % (environ 4 000) sont prévisiblement rentables d'une année sur l'autre.
- Top 500 : 61,3 pb/jour brut et 37,9 pb/jour net. Les pires perdent 11,5 pb brut et 28,9 pb net par jour.
- Frictions : taxe de 30 pb sur les ventes, commissions de 5 à 14,25 pb.

**SV-03 — Barber, Lee, Liu, Odean, Zhang (2020), « Learning, Fast or Slow »**, Review of Asset Pricing Studies 10(1):61-93. Note A. Lecture : resume_abstract.
URL : https://academic.oup.com/raps/article-abstract/10/1/61/5545095

- 74 % du volume de day trading est généré par des traders ayant un historique de pertes.
- 97 % des day traders sont susceptibles de perdre à l'avenir. L'apprentissage est lent et les perdants persistent.

### 1.2 CFD et FX de détail

**SV-04 — ESMA (27/03/2018), mesures d'intervention sur les CFD et options binaires**, avec la notice (esma35-43-1135) et les informations complémentaires (esma35-43-1000). Note A (officiel). Lecture : integral.
URL : https://www.esma.europa.eu/press-news/esma-news/esma-agrees-prohibit-binary-options-and-restrict-cfds-protect-retail-investors

- 74 % à 89 % des comptes de détail perdent sur CFD, avec des pertes moyennes de 1 600 € à 29 000 € par client.
- Levier maximal : 30:1 sur les paires majeures ; 20:1 sur les paires non majeures, l'or et les indices majeurs ; 10:1 sur les autres matières premières et indices non majeurs ; 5:1 sur les actions ; 2:1 sur les cryptos.
- Clôture des positions quand la marge descend à 50 % de la marge initiale. Protection contre le solde négatif.
- L'avertissement standardisé est calculé sur 12 mois, mis à jour tous les 3 mois, coûts inclus.

**SV-05 — IC Markets (EU) Ltd, avertissement de risque de la page d'accueil.** Note B (donnée réglementaire publiée par le courtier). Lecture : integral.
URL : https://www.icmarkets.eu/en

- Texte : « 73.46% of retail investor accounts lose money when trading CFDs with this provider ».
- La même page annonce des spreads dès 0,0 pip, un levier jusqu'à 1:30 et une exécution moyenne inférieure à 66 ms. Ce sont des affirmations commerciales, non vérifiées ici.

**SV-39 — Clarytrade, « CFD Loss Rates by Broker (Q3 2026) ».** Note C (agrégateur). Lecture : integral.
URL : https://clarytrade.com/research/cfd-loss-rates

- Médiane de 74,1 % sur 23 chiffres ponctuels, plage de 65,68 % à 81 %.
- IC Markets EU passe de 72,52 % à 73,46 % (page relue le 23/11/2026).
- Cohérent avec SV-04 et SV-05.

**SV-06 — Abbey & Doukas (2015), « Do individual currency traders make money? »**, Journal of International Money and Finance 56:158-177. Note A, mais l'échantillon est biaisé. Lecture : resume_abstract (résumé et extraits du PDF).
URLs : https://www.sciencedirect.com/science/article/abs/pii/S0261560614001624 et http://www.efmaefm.org/0DOUKAS/publications/pdf/JIFM%20DoCurrencyTradersMakeMoney.pdf

- Échantillon : 428 comptes FX tirés de Collective2 (9 282 inscrits), 78 362 allers-retours, mars 2004 à septembre 2009. Filtre : au moins 10 allers-retours et au moins 30 jours de rendements. 263 day traders et 165 détenteurs.
- Avant coûts : rendement brut de 0,51 %/jour (t = 9,25) et alpha 4 facteurs de 0,39 %/jour (t = 7,15).
- Après commissions : 0,17 %/jour en rendement brut et 0,16 %/jour au-dessus d'un indice de référence passif. L'alpha 4 facteurs net tombe à 0,05 %/jour, non significatif (t = 0,91).
- Environ 25 % des traders ont des rendements anormaux nets positifs. Le quartile inférieur perd −0,57 %/jour net (t = −6,66).
- **Biais** : Collective2 est une plateforme de publication de signaux, donc l'échantillon est auto-sélectionné. Cette étude ne contredit pas les taux de perte de SV-04 et SV-05.

**SV-07 — Heimer & Imas (2022), « Biased by Choice: How Financial Constraints Can Reduce Financial Mistakes »**, Review of Financial Studies 35(4):1643-1681 (version de travail « Doing Less with More », AEA 2019). Note A. Lecture : resume_abstract (et extraits du working paper).
URL : https://academic.oup.com/rfs/article-abstract/35/4/1643/6308957

- Expérience naturelle : en 2010, la CFTC plafonne à 50:1 le levier du FX de détail aux États-Unis.
- La performance s'améliore d'environ 1,9 pb par trade (environ 1/10 de l'intervalle interquartile), et de 2,5 à 3,6 pb pour les traders les plus endettés. L'effet de disposition baisse de 13 %.
- Environ 270 000 trades ; 480 traders américains comparés à 589 traders européens ; horizons de détention de quelques minutes.
- **Leçon** : le levier élevé aggrave les erreurs comportementales. Un EA doit plafonner le levier bien en dessous du maximum légal.

### 1.3 Bots « IA »

**SV-08 — CFTC, communiqué 8854-24 du 25/01/2024, « Customer Advisory: AI Won't Turn Trading Bots into Money Machines ».** Note A (officiel). Lecture : integral.
URL : https://www.cftc.gov/PressRoom/PressReleases/8854-24

- Les promesses de rendements énormes ou de « 100 % win rates » par des bots IA sont des signaux de fraude.
- Cas Mirror Trading International : plus de 1,7 milliard de dollars en bitcoin, au moins 23 000 victimes, un bot censé rapporter au moins 10 % par mois, de faux résultats produits avec des comptes démo MetaTrader.
- Remarque : la page actuelle du site CFTC remplace « AI » par « SI ». Je cite le communiqué d'origine.

**SV-09 — nof1, « Exploring the Limits of Large Language Models as Quant Traders »** (blog technique d'Alpha Arena, 27/10/2025). Note C (source primaire, non revue). Lecture : integral.
URL : https://www.alphaarena.ai/blog/TechPost1

- Dispositif : 6 LLM dotés de 10 000 $ chacun, sur des perpétuels crypto (BTC, ETH, SOL, BNB, DOGE, XRP) avec levier (exemple de prompt : 20x sur BTC), données intrajournalières toutes les 3 minutes.
- Citation : « During development, fees were a significant obstacle for all agents. Overall PnL was dominated by trading costs in early runs as agents over-traded and took quick, tiny gains that fees erased. »
- Les auteurs reconnaissent une saison unique, une puissance statistique limitée, une forte sensibilité aux prompts et des comportements fragiles (biais d'ordre des données, contournement de règles).
- La saison 1 s'est terminée le 3 novembre 2025 à 17 h ET.

**SV-41 — South China Morning Post, résultats de la saison 1 d'Alpha Arena.** Note C (presse). Lecture : integral.
URL : https://www.scmp.com/tech/tech-trends/article/3331425/alibabas-ai-model-outperforms-us-rivals-crypto-trading-showdown

- Qwen3-Max termine à +22,32 % et DeepSeek V3.1 à +4,89 %. Ce sont les deux seuls modèles rentables sur six.

**SV-40 — TradingAgentStack, recalcul des résultats d'Alpha Arena (corrigé le 12/12/2026).** Note C. Lecture : integral.
URL : https://tradingagentstack.com/alpha-arena-results/

- Saison 1 : Qwen +20,1 % (1 669 $ de frais, drawdown réalisé −45,3 %) ; DeepSeek +4,8 % ; Claude Sonnet 4.5 −30,9 % ; Grok 4 −46,4 % ; Gemini 2.5 Pro −57,5 % (1 286 exécutions) ; GPT-5 −63,7 %.
- Saisons 1 et 1.5 : 31 comptes sur 38 perdants, 43 k$ de frais pour 380 k$ engagés. Saison 1.5 : 5 comptes gagnants sur 32.
- L'écart avec SV-41 (+22,32 % contre +20,1 %) montre à quel point des classements sur deux semaines sont fragiles.

### 1.4 Ce qu'il faut en retenir pour l'EA

- La probabilité *a priori* qu'un EA de scalping de détail soit rentable après coûts est faible. Le bon point de départ est « il ne marche pas » tant que la validation n'a pas prouvé le contraire.
- Les pertes viennent du sur-trading, des coûts, du levier et de l'absence d'avantage. Un EA « intelligent » qui trade souvent cumule ces quatre défauts (SV-09, SV-40).
- Le levier doit être nettement inférieur aux plafonds ESMA (SV-04, SV-07).

---

## 2. Surapprentissage et validation

**SV-10 — Bailey, Borwein, López de Prado, Zhu (2014), « Pseudo-Mathematics and Financial Charlatanism: The Effects of Backtest Overfitting on Out-of-Sample Performance »**, Notices of the AMS 61(5):458-471. Note A. Lecture : integral (larges extraits).
URL : https://www.ams.org/notices/201405/rnoti-p458.pdf

- Avec N configurations indépendantes testées sur du bruit (Sharpe réel nul), le maximum attendu des Sharpe in-sample vaut environ (1−γ)·Z⁻¹[1−1/N] + γ·Z⁻¹[1−1/(N·e)], où γ ≈ 0,5772. Pour N = 10, cela donne 1,57.
- Longueur minimale de backtest : MinBTL ≈ (E[max_N])² / SR_IS² < 2·ln(N)/SR_IS². Avec 5 ans de données, ne pas tester plus de 45 configurations indépendantes pour un Sharpe in-sample cible de 1. Avec 2 ans, 7 essais suffisent à obtenir un Sharpe de 1 par pur hasard.
- Exemple : marche aléatoire de 1 000 jours, 8 800 combinaisons testées, meilleur Sharpe de 1,27.
- Un backtest qui ne déclare pas le nombre d'essais N ne peut pas être évalué.

**SV-11 — Bailey, Borwein, López de Prado, Zhu (2017), « The Probability of Backtest Overfitting »**, Journal of Computational Finance 20(4). Note A. Lecture : integral (extraits).
URL : https://www.davidhbailey.com/dhbpapers/backtest-prob.pdf

- La PBO est la probabilité que la configuration optimale in-sample se classe sous la médiane hors échantillon.
- On l'estime par CSCV (validation croisée combinatoire symétrique) : la matrice des rendements T×N est découpée en S blocs, et on forme toutes les combinaisons de S/2 blocs pour l'entraînement.
- Le texte écrit « if S = 16, we will form 12, 780 combinations ». Mathématiquement C(16,8) = 12 870 **[calcul SV]**, il s'agit donc d'une coquille.
- Règle suggérée : rejeter si PBO > 0,05.

**SV-12 — Bailey & López de Prado (2014), « The Deflated Sharpe Ratio »**, Journal of Portfolio Management 40(5):94-107. Note A. Lecture : integral.
URL : https://davidhbailey.com/dhbpapers/deflated-sharpe.pdf

- Formule : DSR = PSR(SR₀), avec SR₀ = √V[SR] · E[max_N]. La statistique est (SR − SR₀)·√(T−1) / √(1 − γ₃·SR + (γ₄−1)/4·SR²), où γ₃ est l'asymétrie et γ₄ la kurtosis **non excédentaire**.
- Exemple : SR annualisé 2,5 sur 5 ans de données quotidiennes (T = 1 250), N = 100, V[SR annualisé] = 1/2, asymétrie −3, kurtosis 10. On obtient SR₀ ≈ 0,1132 (non annualisé) et DSR ≈ 0,9004 < 0,95, donc rejet. Avec N = 46, DSR = 0,9505. Avec des rendements normaux, le seuil est atteint à N = 88.
- J'ai recalculé SR₀ = 0,1132, DSR = 0,9004 et DSR(N = 46) = 0,9505 avec la formule ci-dessus : identiques **[calcul SV]**.
- **Piège d'implémentation** (relevé par SV-35) : si on utilise la kurtosis excédentaire κ, le terme devient (κ+2)/4·SR², et non κ/4·SR².

**SV-13 — Harvey, Liu, Zhu (2016), « ...and the Cross-Section of Expected Returns »**, Review of Financial Studies 29(1):5-68. Note A. Lecture : integral (extraits).
URL : https://people.duke.edu/~charvey/Research/Published_Papers/P118_and_the_cross.PDF

- 316 facteurs publiés. Un nouveau facteur devrait dépasser t = 3,0.
- Le seuil de Bonferroni passe de 3,78 en 2012 à 4,00 projeté en 2032. Le seuil minimal est d'environ 3,18 (BHY à 5 %).
- Sur 296 facteurs significatifs publiés, le nombre estimé de faux positifs vaut 158 (Bonferroni), 142 (Holm), 132 (BHY à 1 %) ou 80 (BHY à 5 %).

**SV-14 — Wiecki, Campbell, Lent, Stauth (2016), « All that glitters is not gold: Comparing backtest and out-of-sample performance on a large cohort of trading algorithms »**, Journal of Investing 25(3):69-80. Note A. Lecture : integral (extraits).
URL : https://papers.ssrn.com/sol3/papers.cfm?abstract_id=2745220

- 888 algorithmes Quantopian (sur 7 152) avec au moins 6 mois hors échantillon ; backtests en données minute 2010-2015.
- Le Sharpe in-sample prédit à peine le Sharpe hors échantillon (R² < 0,025). Le rendement annuel ne le prédit pas du tout (R² = 0,015, relation légèrement négative).
- La volatilité (R² = 0,67) et le drawdown maximal (R² = 0,34) se transmettent bien mieux.
- Plus on backteste et plus on itère, plus l'écart entre in-sample et hors échantillon se creuse.
- Un modèle ML non linéaire entraîné sur des caractéristiques de backtest prédit mieux le Sharpe hors échantillon (R² = 0,17 sur échantillon réservé).

**SV-15 — McLean & Pontiff (2016), « Does Academic Research Destroy Stock Return Predictability? »**, Journal of Finance 71(1):5-32. Note A. Lecture : resume_abstract.
URL : https://onlinelibrary.wiley.com/doi/abs/10.1111/jofi.12365

- 97 prédicteurs : rendements inférieurs de 26 % hors échantillon et de 58 % après publication. Environ 32 % de la baisse est attribuée aux échanges des investisseurs informés par la publication.
- **Leçon** : tout avantage publié doit être supposé en déclin.

### 2.1 Étude de cas : une stratégie intrajournalière publiée, auditée en 2026

**SV-34 — Paz (2026), « Out-of-Sample Evaluation of an Intraday Momentum Strategy for the S&P 500 ETF (SPY) »**, SSRN 7290621. Note B (préprint de réplication, méthode claire, auteur indépendant). Lecture : integral.
URL : https://doi.org/10.2139/ssrn.7290621

- Stratégie évaluée : « Beat the Market » de Zarattini, Aziz et Barbon. On calcule une zone de bruit (« Noise Area ») propre à chaque heure, à partir du déplacement absolu moyen depuis l'ouverture sur 14 jours. Toutes les 30 minutes (de 10:00 à 16:00 ET), on prend une position acheteuse si le prix dépasse la borne haute et le VWAP, vendeuse s'il passe sous la borne basse et le VWAP. Stop suiveur à max(borne, VWAP), position soldée à la clôture. Taille ciblant 2 % de volatilité quotidienne, levier plafonné à 4.
- Coûts supposés : commission de 0,0035 $ par action et glissement de 0,001 $ par action.
- In-sample (2015 à avril 2024) : Sharpe 1,34 (l'article original donnait 1,33 sur 2007-2024), rendement annualisé 19,8 %, moyenne quotidienne 0,076 % (t = 4,06).
- **Hors échantillon (mai 2024 à mars 2026, 480 jours)** : Sharpe 0,39, rendement annualisé 4,8 %, rendement total 9,4 % contre 29,5 % pour SPY en buy-and-hold. Moyenne quotidienne de 0,023 %, non significative (t = 0,54, p = 0,59). Taux de réussite stable autour de 45 %.
- Le test de Welch sur les moyennes ne rejette pas l'égalité (p = 0,255). En revanche, la baisse du Sharpe est jugée significative (z = 17,05, approximation de Lo 2002).
- Années : 2016 −13,4 %, 2017 −8,8 %, 2018 +60,5 %, 2025 −2,7 %, 2026 (jusqu'en mars) −3,1 %. La stratégie gagne surtout en marchés volatils et directionnels.
- Causes avancées : options 0-DTE (couverture gamma créant du retour à la moyenne), stratégie trop suivie, dépendance au régime.

**SV-35 — Delgado (2026), « "Beat the Market" Revisited: An Independent Replication and Statistical Audit of an Intraday Momentum Strategy »**, SSRN 7323419. Note B (préprint indépendant, audit très documenté). Lecture : integral (conclusion lue partiellement).
URL : https://doi.org/10.2139/ssrn.7323419

- Réplication sur données TradeStation, avec un moteur écrit indépendamment, sur mai 2007 à avril 2024 : rendement total de 1 989,0 % (1 985 % publié), Sharpe 1,317 (1,33), taux de réussite 43,6 % (43,0 %), drawdown maximal −24,5 % (−25,0 %), 7 742 trades (7 668).
- Les deux écarts qui expliquaient une première réplication plus faible : un VWAP calculé sur le prix typique (et non sur la seule clôture), et une confirmation par le VWAP à l'entrée.
- **Grille 5×5** : lookback ∈ {7, 14, 21, 30, 60}, multiplicateur ∈ {0,7 ; 1,0 ; 1,3 ; 1,6 ; 2,0}. Le Sharpe varie de 0,82 à 1,20 : il existe un plateau, mais l'optimum change selon le régime.
- **PBO par CSCV** (S = 10, soit 252 partitions) : environ 39-41 %. Ce n'est « ni un certificat de santé ni un rejet ».
- **DSR** avec N = 80 essais déclarés (31 + 49, y compris ceux dont on n'a pas pu reconstruire la série) : 99,99999 % pour la spécification retenue. La corrélation moyenne entre les 70 séries reconstruites est d'environ 0,835. Remplacer N par une « dimension effective » d'environ 1,5 serait anti-conservateur.
- **Stabilité temporelle** : Sharpe d'environ 0,53 avant la fenêtre de l'article (2000-2007), d'environ 1,31 sur la fenêtre de l'article, d'environ 0,35 sur mai 2024 à août 2026, et négatif sur les 12 derniers mois.
- Généralisation sans recalibrage : QQQ obtient un Sharpe de 0,987 (positif), IWM un Sharpe de 0,450 (classé comme preuve défavorable). Les optimisations faites sur SPY ne se transfèrent pas à QQQ.
- **Ce qui n'a pas marché** : filtre binaire de volume, breakeven forcé, plafond de trades, perte journalière maximale, filtres de marché « agité ».
- Diagnostic de la période mai 2024 à août 2026 : 110 trades gagnants (en moyenne +0,41 %), 72 proches de zéro, 167 perdants (en moyenne −0,22 %). La cause est un phénomène de « whipsaw » (faux départs répétés), pas un artefact de coûts.
- Selon les auteurs originaux, un modèle d'impact de marché (I-Star) fait passer le Sharpe de 1,33 à 1,17.
- **Leçons méthodologiques** : (i) un DSR proche de 1 ne garantit pas la persistance ; (ii) des données postérieures à la publication ne constituent pas un échantillon « épistémiquement propre » si on les a regardées ; (iii) il faut figer les paramètres, et toute modification ouvre une nouvelle version de recherche.

---

## 3. ML intrajournalier : ce qui est rigoureux et ce qui marche (peu)

**SV-16 — López de Prado (2018), « The 10 Reasons Most Machine Learning Funds Fail »**, Journal of Portfolio Management (SSRN 3104816). Note A. Lecture : integral (extraits).
URL : https://www.garp.org/hubfs/Whitepapers/a1Z1W0000054x6lUAA.pdf

- **Triple barrière** : chaque observation est étiquetée selon la première barrière touchée parmi la prise de profit, le stop (tous deux fonction de la volatilité) et une barrière temporelle.
- **Méta-labeling** : un modèle primaire à fort rappel donne le sens ; un modèle secondaire filtre les faux positifs (améliore le F1) et fixe la taille.
- **CV purgée et embargo** : on retire de l'entraînement les observations dont les étiquettes chevauchent le test, plus un embargo d'environ h ≈ 0,01·T après le test.
- Le walk-forward n'évalue qu'un seul chemin, avec une forte variance et un risque de surapprentissage.
- **Différenciation fractionnaire** : le E-mini S&P devient stationnaire dès d = 0,4 (ADF −3,2733) en gardant une corrélation de 0,995 avec la série d'origine. 87 contrats liquides sont stationnaires avec d < 0,6.

**SV-17 — Arian, Norouzi Mobarekeh, Seco (2024), « Backtest overfitting in the machine learning era: A comparison of out-of-sample testing methods in a synthetic controlled environment »**, Knowledge-Based Systems 305:112477. Note A. Lecture : resume_abstract.
URL : https://www.sciencedirect.com/science/article/abs/pii/S0950705124011110

- Environnement synthétique (Heston, Merton, drift-burst, régimes).
- La validation CPCV (validation croisée purgée combinatoire) donne la PBO la plus faible et le meilleur DSR.
- Le walk-forward prévient mal les faux positifs. Le K-fold purgé se comporte à peu près comme le K-fold classique.

**SV-18 — Joubert (2022), « Meta-Labeling: Theory and Framework »**, Journal of Financial Data Science. Note A. Lecture : resume_abstract.
URL : https://doi.org/10.3905/jfds.2022.1.098

- Le méta-labeling est une couche ML posée sur une stratégie primaire. Il sert à dimensionner et à filtrer les faux positifs, pour améliorer le Sharpe et le drawdown maximal.
- Résumés lus dans la même série : « Meta-Labeling Architecture » de Meyer, Joubert et Alfeus (2022, https://doi.org/10.3905/jfds.2022.1.108) et « Ensemble Meta-Labeling » de Thumm, Barucca et Joubert (2022, https://doi.org/10.3905/jfds.2022.1.114). Ce dernier montre que les ensembles aident surtout quand les données comportent plusieurs régimes et des non-linéarités.

**SV-43 — Meyer, Barziy, Joubert (2023), « Meta-Labeling: Calibration and Position Sizing »**, Journal of Financial Data Science. Note A. Lecture : resume_abstract.
URL : https://doi.org/10.3905/jfds.2023.1.119

- La probabilité de succès estimée par le modèle secondaire sert à fixer la taille. L'article compare 6 algorithmes de dimensionnement, dont une nouvelle méthode « sigmoid optimal ».
- La calibration améliore nettement les méthodes à taille fixe, mais n'apporte rien de significatif aux méthodes qui apprennent leur fonction de taille sur les données.

**SV-42 — Singh & Joubert, « Does Meta-Labeling Add to Signal Efficacy? »** (livre blanc de Hudson & Thames). Note C, avec **signaux d'alarme**. Lecture : integral.
URL : https://hudsonthames.org/wp-content/uploads/2022/04/Does-Meta-Labeling-Add-to-Signal-Efficacy.pdf

- E-mini S&P, hors échantillon 2018-2019.
- Retour à la moyenne sur bandes de Bollinger : Sharpe de 0,65 à 0,82 et drawdown maximal de −61,9 % à −36,8 %.
- Tendance par moyennes mobiles : Sharpe de 1,66 à 1,82 et drawdown maximal de −61,7 % à −22,4 %.
- Alarmes : environ un an hors échantillon seulement, volatilités annuelles de 95 % à 121 %, coûts non mentionnés, éditeur vendant ses propres outils.

**SV-19 — Bysik & Ślepaczuk (2026), « Machine Learning-Based Bitcoin Trading Under Transaction Costs: Evidence From Walk-Forward Forecasting »**, arXiv 2606.00060 (Université de Varsovie). Note B. Lecture : resume_abstract (résumé, introduction et rapport détaillé).
URL : https://arxiv.org/abs/2606.00060

- Environ 70 000 observations horaires de BTC/USDT, 2018-2026, en 27 plis walk-forward (12 mois d'entraînement, 3 de validation, 3 de test). Coût de 10 pb par changement de position.
- Les stratégies naïves s'effondrent : XGBoost long-only passe de 73,50 % de rendement annualisé brut à −64,00 % net.
- **Filtre de coût** |r̂| > λ·c·|Δpos| avec λ = 2 : de −64,00 % à +65,40 %/an, Sharpe de −1,25 à 1,09, nombre de trades de 10 619 à 251. Encore viable jusqu'à 25 pb de coût en long-only (34,54 %/an). Le long-short devient fragile au-delà de 10 pb.
- Rentable dans 16 plis sur 27. Pas de surperformance significative face au buy-and-hold après correction de Holm.

**SV-20 — Gaona, Rangel-Madariaga, Uribe (2026), « Intraday trading strategy selection under transaction costs with machine learning »**, Frontiers in Applied Mathematics and Statistics (01/10/2026). Note A (revue à comité, de rang modeste). Lecture : integral.
URL : https://www.frontiersin.org/journals/applied-mathematics-and-statistics/articles/10.3389/fams.2026.1888767/full

- 40 actifs (24 actions, 10 paires FX, 6 cryptos), barres de 1 minute sur 2022-2023, horizons de 1 à 30 minutes. Arbres de décision, forêts aléatoires et XGBoost en walk-forward, avec 100 essais Optuna et un score F_β (β = 0,10).
- Coûts : environ 1 pip par sens pour le FX (2 pips aller-retour), 100 pips pour les cryptos, 200 pips pour les actions.
- L'horizon maximal de 30 minutes est choisi par 22 actions sur 24 et 10 paires FX sur 10.
- **Après coûts** : 5 actifs sur 40 (12,5 %) ont un rendement moyen par trade positif, et 6 sur 40 (15 %) un profit cumulé positif. **Aucune paire FX n'est rentable** (EUR/USD : −0,0082 % par trade, Sharpe −1,68), malgré un pouvoir prédictif mesurable.

**SV-21 — Grądzki & Wójcik (2024), « Is attention all you need for intraday Forex trading? »**, Expert Systems. Note A. Lecture : resume_abstract.
URL : https://onlinelibrary.wiley.com/doi/10.1111/exsy.13317

- Transformer appliqué à 6 paires FX, sur des intervalles de 60 à 720 minutes.
- Une précision élevée sur les intervalles courts est trompeuse : c'est là que le coût du spread pèse le plus en proportion.

**SV-22 — Mesfin (2026), « Structural Limits of OHLCV-Based Intraday Momentum Signals in MNQ Futures: A Systematic Falsification Study »**, arXiv 2605.04004. Note C (chercheur indépendant ; une version antérieure contenait une erreur de signe corrigée après relecture externe). Lecture : integral.
URL : https://arxiv.org/abs/2605.04004

- 947 jours de barres de 5 minutes sur le micro-Nasdaq (MNQ), 2021-2025. Friction de 2,0 points aller-retour (0,50 point sur le micro-or MGC).
- Cinq critères simultanés : t net ≥ 2 hors échantillon, au moins 30 trades par pli, rendement net positif, etc. **Aucune des 14 familles de signaux ne passe.**
- 11 familles ont un gain brut de 0,07 à 1,50 point par trade, inférieur à la friction de 2,0 points.
- Cassure du range d'ouverture (ORB) long : +2,82 points nets, T = 0,88. Continuation de gap short : +14,52 points nets, T = 1,46 sur 35 trades seulement. Retour à la moyenne (Ornstein-Uhlenbeck) sur le micro-or : négatif.
- Contrôles positifs : « RTH Confluence », T = 3,11 hors échantillon (N = 196), mais après au moins 53 combinaisons testées, donc contaminé. « London Signal B », T = 4,30 et +4,09 points nets (N = 247) hors échantillon ; **avec un retard d'une barre de 15 minutes, le signe s'inverse (T = −2,78)**.

**SV-37 — Jaddu & Bilokon (2023/2024), « Combining Deep Learning on Order Books with Reinforcement Learning for Profitable Trading »**, Journal of Financial Data Science. Note A. Lecture : resume_abstract (résumé et tableaux de résultats).
URL : https://doi.org/10.3905/jfds.2024.1.149

- Apprentissage par renforcement (Q-learning, DQN, DDQN) sur le déséquilibre du carnet d'ordres pour GBPUSD, EURUSD, DE40, FTSE100 et XAUUSD, jusqu'à un test sur plateforme de détail.
- Conclusion des auteurs : potentiel réel, mais il faut encore des modifications pour couvrir les coûts, le glissement et les variations de spread du détail.
- Après extraction d'alpha, presque tous les agents deviennent perdants (seul Q-learning sur GBPUSD reste positif). Le test ne dure que 5 jours.

**SV-38 — Kondruk & Hetsko (2025), « Development of multi-timeframe machine learning-based decision support systems for algorithmic Forex trading »** (revue universitaire régionale, DOI 10.24144/2616-7700.2025.47(2).168-176). **Note D : exemple type de signal d'alarme.** Lecture : resume_abstract (résumé et extraits).
URL : https://visnyk-math.uzhnu.edu.ua/article/download/344361/331969

- XAU/USD, données Yahoo Finance en 15 minutes, 2020-2024 (124 176 lignes). Un « jeu de trades » est extrait de ces données par fouille, puis normalisé en [0, 1].
- Résultats annoncés : rendement total de 3 283,69 %, drawdown maximal de 2,07 %, taux de réussite de 67,08 %, facteur de profit de 4,87.
- Coûts, glissement, procédure anti-fuite et code ne sont pas démontrés dans les extraits lus. Ce profil (rendement à quatre chiffres, drawdown minuscule, taux de réussite élevé) est exactement celui que dénonce SV-08.

---

## 4. Risque, dimensionnement et coûts

**SV-23 — Moreira & Muir (2017), « Volatility-Managed Portfolios »**, Journal of Finance 72(4):1611-1644. Note A. Lecture : resume_abstract.
URL : https://onlinelibrary.wiley.com/doi/abs/10.1111/jofi.12513

- Mettre l'exposition à l'échelle de l'inverse de la variance réalisée du mois précédent augmente alphas et Sharpe : marché, valeur, momentum, rentabilité, ROE, investissement, BAB, carry FX.

**SV-24 — Cederburg, O'Doherty, Wang, Yan (2020), « On the performance of volatility-managed portfolios »**, Journal of Financial Economics 138:95-117. Note A. Lecture : integral (extraits).
URL : https://www.lehigh.edu/~xuy219/research/COWY.pdf

- 103 stratégies testées en temps réel : seules 45 sur 103 améliorent le Sharpe et 31 le rendement équivalent certain. Il y a autant de différences significatives positives que négatives (7 dans chaque sens).
- Pour le marché, la combinaison en temps réel fait moins bien que le portefeuille non géré.
- Cause : instabilité structurelle, avec en moyenne 2,37 ruptures dans les régressions. Gains significatifs hors échantillon seulement pour MOM, ROE et BAB.
- **Leçon** : le ciblage de volatilité est un outil de **contrôle du risque**, pas une source d'alpha garantie.

**SV-25 — Nystrup, Lindström, Madsen (2020), « Learning hidden Markov models with persistent states by penalizing jumps »**, Expert Systems with Applications 150:113307. Note A. Lecture : resume_abstract.
URL : https://doi.org/10.1016/j.eswa.2020.113307

- L'estimateur à sauts (« jump model ») contrôle directement le taux de changement d'état et reste robuste à une mauvaise spécification.
- Une stratégie simple de changement de régime génère des coûts de transaction bien plus faibles qu'avec un HMM estimé par maximum de vraisemblance.

**SV-26 — Nystrup, Kolm, Lindström (2020), « Greedy Online Classification of Persistent Market States Using Realized Intraday Volatility Features »**, Journal of Financial Data Science 2(3):25-39. Note A. Lecture : resume_abstract (et extraits).
URL : https://doi.org/10.3905/jfds.2020.2.3.025

- Classification en ligne, sans latence. La persistance est imposée par une pénalité fixe λ sur les sauts.
- Les caractéristiques viennent de la volatilité réalisée intrajournalière (fenêtres 6 et 14, volatilité réalisée en 5 minutes). Plus de mesures intrajournalières par jour améliorent la précision équilibrée.
- Sur le S&P 500, les valeurs de λ rapportées sont 1000 et 500 selon les périodes d'estimation et de sélection ; test de 2010 à mars 2020.
- Le classifieur est souvent plus précis qu'un MLE correctement spécifié. Le HMM produit de nombreux changements parasites, donc plus de rotation et de coûts.

**SV-27 — MacLean, Thorp, Ziemba (2010), « Long-term capital growth: the good and bad properties of the Kelly and fractional Kelly capital growth criteria »**, Quantitative Finance 10(7):681-687. Note A. Lecture : integral (extraits).
URL : https://escholarship.org/content/qt5mr5k8qj/qt5mr5k8qj.pdf

- Kelly maximise la croissance asymptotique, mais il est très risqué à court terme.
- Miser 2 fois Kelly ramène la croissance à peu près au taux sans risque ; au-delà, la croissance devient négative. Les erreurs d'estimation des moyennes dominent.
- Dans leur exemple de 700 paris avec 14 % d'avantage, 1 000 $ peuvent finir à 18 $ en Kelly plein contre 145 $ en demi-Kelly.
- Recommandation : réduire la mise quand le drawdown augmente.

**SV-28 — Novy-Marx & Velikov (2016), « A Taxonomy of Anomalies and Their Trading Costs »**, Review of Financial Studies 29(1):104-147. Note A. Lecture : integral (extraits).
URL : https://mysimon.rochester.edu/novy-marx/research/ToAatTC.pdf

- Les stratégies dont la rotation mensuelle dépasse 50 % sont rarement rentables nettes. Au-delà de 90 % de rotation, les coûts dépassent 1 % par mois.
- Exemples : « Short-run Reversals » passe de +0,37 %/mois brut à −1,28 %/mois net (rotation 90,9 %, coûts 1,65 %/mois) ; « Industry Momentum » passe de +0,93 % à −0,29 %.
- La meilleure atténuation est un écart entre seuil d'achat et seuil de maintien (hystérésis). Les coûts augmentent aussi le risque de fouille de données (data-snooping).

**SV-29 — Baron, Brogaard, Hagströmer, Kirilenko (2019), « Risk and Return in High-Frequency Trading »**, Journal of Financial and Quantitative Analysis 54(3):993-1024. Note A. Lecture : integral (extraits).
URL : https://spiral.imperial.ac.uk/server/api/core/bitstreams/efefa306-435f-471c-9e4e-087ee65fd4af/content

- C'est la latence relative, et non la latence absolue, qui explique les revenus.
- Faire partie des 5 HFT les plus rapides rapporte en moyenne 15 451 SEK/jour de plus ; être le plus rapide ajoute 24 639 SEK/jour. Les HFT hors du top 5 gagnent en moyenne 10 894 SEK/jour.
- Les nouveaux entrants sont plus lents (+44,36 ms le premier mois) et leur probabilité de sortie est plus élevée de 1,455 % par jour le premier mois.
- **Leçon** : un EA de détail sur MT5 sera toujours un participant lent. Toute stratégie qui repose sur la vitesse (arbitrage, lecture du carnet, scalping à la seconde) est perdue d'avance.

---

## 5. Momentum intrajournalier de fin de séance : la meilleure piste intrajournalière, mais fragile

**SV-30 — Gao, Han, Li, Zhou (2018), « Market intraday momentum »**, Journal of Financial Economics 129(2):394-414. Note A. Lecture : resume_abstract (résumé et extraits de l'introduction).
URL : https://www.sciencedirect.com/science/article/abs/pii/S0304405X18301351

- SPY 1993-2013 : le rendement de la première demi-heure, mesuré depuis la clôture de la veille, prédit celui de la dernière demi-heure. R² de 1,6 % (2,6 % avec la 12e demi-heure) ; R² hors échantillon de 1,4 % et 2,0 %.
- Effet plus fort les jours volatils, de fort volume, de récession et d'annonces macro. Présent aussi dans 10 autres ETF parmi les plus traités.
- Stratégie de timing : 6,67 %/an, écart-type 6,19 %, Sharpe 1,08 (0,29 pour le buy-and-hold). Selon les auteurs, l'effet persiste avec des coûts raisonnables.
- **[calcul SV]** : 6,67 %/an ÷ 252 jours ≈ 2,6 pb de gain brut moyen par jour tradé. Le coût aller-retour réel du CFD doit être très inférieur à ce montant.

**SV-31 — Baltussen, Da, Lammers, Martens (2021), « Hedging demand and market intraday momentum »**, Journal of Financial Economics 142:377-403. Note A. Lecture : integral (extraits).
URL : https://academicweb.nd.edu/~zda/intramom.pdf

- Plus de 60 contrats à terme : 17 indices actions, 16 obligations, 21 matières premières, 8 devises ; de 1974 à mai 2020.
- Le rendement du reste de la journée (r_ROD) prédit celui de la dernière demi-heure (r_LH). Sharpe de 0,87 à 1,73 par classe d'actifs, **avant coûts**. Sur le S&P 500, le Sharpe reste positif net avec un tick de coût.
- Mécanisme : couverture gamma négative des teneurs de marché d'options et rééquilibrage des ETF à levier.
- L'avant-dernière demi-heure (r_SLH) ne prédit rien pour les matières premières et les devises. Le mouvement s'inverse en 1 jour (devises) à 2-3 jours.

**SV-32 — Rosa (2022), « Understanding intraday momentum strategies »**, Journal of Futures Markets 42(12):2218-2234. Note A. Lecture : resume_abstract.
URL : https://onlinelibrary.wiley.com/doi/10.1002/fut.22375

- La prévisibilité (rendement overnight vers dernière demi-heure) **disparaît hors échantillon**.
- Un modèle markovien à changement de régime montre qu'elle dépend de la force du signal. **Une stratégie à seuils rapporte davantage qu'une stratégie toujours active.**
- Remarque : SV-34 cite cet article dans le Journal of Financial Markets 60:100718. Je retiens la page Wiley (Journal of Futures Markets).

**SV-33 — Li, Sakkas, Urquhart (2022), « Intraday time series momentum: global evidence and links to market characteristics »**, Journal of Financial Markets 57:100619. Note A. Lecture : resume_abstract (résumé et introduction).
URL : https://centaur.reading.ac.uk/95566/1/Accepted-Version.pdf

- 16 marchés développés, cotations à la minute des indices (Thomson Reuters Tick History). La première demi-heure prédit la dernière dans 12 marchés sur 16, avec une prévisibilité hors échantillon dans la plupart.
- Alphas par pays de 2,66 % à 7,45 %/an face à une stratégie toujours acheteuse. 11 portefeuilles globaux sur 18 ont un Sharpe de 1,01 à 1,77.
- La première demi-heure américaine prédit la dernière demi-heure des autres marchés.
- L'effet est plus fort quand la liquidité est faible et que l'information arrive progressivement (« frog-in-the-pan »).
- Limite : ce sont des indices au comptant, non négociables directement. Les coûts ne figurent pas dans la partie lue.

**SV-36 — Majorin (2025), « Intraday momentum in futures markets »** (mémoire de master, Aalto). Note C (non revu). Lecture : resume_abstract.
URL : https://aaltodoc.aalto.fi/items/1011f043-edd1-4cb2-9694-b1216d77561f

- 20 contrats à terme (actions, obligations, devises), janvier 2008 à octobre 2024 : le momentum intrajournalier existe toujours.
- **L'essentiel de la prévisibilité vient des 10 dernières minutes**, en lien avec les couvertures des vendeurs d'options et le rééquilibrage des ETF à levier.
- La dernière demi-heure s'inverse ensuite (overnight et séance suivante).
- La plupart des stratégies ne sont pas faisables après coûts, surtout sur obligations et devises.

**Synthèse de la section 5** : l'effet existe dans de nombreux marchés, avec un mécanisme plausible. Mais il est faible, concentré en fin de séance, sensible aux coûts, et s'affaiblit depuis 2013 (SV-32, SV-34) et surtout depuis 2024-2025 (SV-34, SV-35). L'essor des options 0-DTE pourrait changer le signe de la pression de couverture.

---

## 6. Calculs dérivés utiles à la conception et à la validation [calcul SV]

### 6.1 Longueur minimale de backtest (MinBTL) selon le nombre d'essais N

Formule de SV-10, pour un Sharpe in-sample annualisé cible de 1 :

| N essais | E[max] | MinBTL exacte (années) | Borne 2·ln N (années) |
|---|---|---|---|
| 2 | 0,520 | 0,27 | 1,39 |
| 5 | 1,193 | 1,42 | 3,22 |
| 7 | 1,387 | 1,92 | 3,89 |
| 10 | 1,575 | 2,48 | 4,61 |
| 20 | 1,901 | 3,61 | 5,99 |
| 45 | 2,236 | 5,00 | 7,61 |
| 100 | 2,531 | 6,40 | 9,21 |
| 1 000 | 3,255 | 10,60 | 13,82 |
| 10 000 | 3,861 | 14,90 | 18,42 |

Lecture : une optimisation génétique MT5 qui essaie 10 000 combinaisons « trouve » mécaniquement un Sharpe in-sample autour de 1 sur 15 ans de bruit. Sur 2 ans de données, 7 essais suffisent.

### 6.2 Nombre de trades nécessaires pour la significativité

On suppose des trades indépendants : t = SR_par_trade × √n.

| Sharpe par trade | n pour t ≥ 2 | n pour t ≥ 3 |
|---|---|---|
| 0,02 | 10 000 | 22 500 |
| 0,05 | 1 600 | 3 600 |
| 0,068 (SV-30 ramené au jour) | 866 | 1 947 |
| 0,10 | 400 | 900 |
| 0,20 | 100 | 225 |
| 0,30 | 45 | 100 |

Lecture : une stratégie à un trade par jour du type SV-30 demande environ 8 ans de données pour atteindre t ≥ 3. Il faut donc travailler sur un historique long, si besoin hors MT5 (contrats à terme ou ETF), puis vérifier les coûts sur les CFD.

### 6.3 Taux de réussite nécessaire pour être à l'équilibre, coûts inclus

p* = (SL + c) / (TP + SL), où c est le coût aller-retour exprimé dans la même unité que TP et SL.

| TP | SL | Coût | p* requis |
|---|---|---|---|
| 5 | 20 | 1 | 84,0 % |
| 3 | 15 | 1 | 88,9 % |
| 5 | 5 | 1 | 60,0 % |
| 10 | 10 | 1 | 55,0 % |
| 20 | 10 | 1 | 36,7 % |

Lecture : un scalper à « 90 % de réussite » avec TP = 5 et SL = 20 gagne +1,5 point par trade. S'il ne réussit en réalité que 82 % de ses trades, il perd −0,5 point par trade. Le taux de réussite élevé masque une fragilité extrême.

### 6.4 Kelly fractionnaire

Approximation continue log-normale : la croissance avec une fraction k du Kelly vaut k·(2−k) fois la croissance de Kelly, et la variance vaut k² fois celle de Kelly.

| k | Croissance relative | Variance relative |
|---|---|---|
| 0,25 | 0,44 | 0,06 |
| 0,5 | 0,75 | 0,25 |
| 1 | 1,00 | 1,00 |
| 1,5 | 0,75 | 2,25 |
| 2 | 0,00 | 4,00 |

C'est cohérent avec SV-27 : à 2 fois Kelly, la croissance devient nulle.

### 6.5 Fréquences attendues

- Seuil sur un signal z normal : P(|z| > 0,5) = 61,7 % des jours et P(|z| > 1) = 31,7 % des jours. Pour H1, cela donne environ 155 et 80 trades par an et par symbole.
- Stratégie « Noise Area » (SV-35) : 7 668 trades en 17 ans, soit environ 451 par an (environ 1,8 par jour).

---

## 7. Constats (avec niveau de preuve)

| # | Constat | Niveau | Sources |
|---|---|---|---|
| C1 | La grande majorité des day traders particuliers perdent, la part de gagnants baisse avec la persistance, et il n'y a pas d'apprentissage. | Fort | SV-01, SV-02, SV-03, SV-04, SV-05, SV-39 |
| C2 | Le levier élevé dégrade la performance et aggrave l'effet de disposition. | Modéré-fort | SV-07, SV-04, SV-40 |
| C3 | Les bots IA ou LLM sur-tradent, les frais dominent, et les promesses de « 100 % de réussite » sont un signal de fraude. | Modéré (échantillons courts) | SV-08, SV-09, SV-40, SV-41 |
| C4 | Le Sharpe de backtest prédit très mal le Sharpe réel quand on itère ; la volatilité et le drawdown se transmettent mieux. | Fort | SV-14, SV-10, SV-11 |
| C5 | Tout résultat doit être corrigé pour le nombre d'essais (DSR, MinBTL), les tests multiples (t ≥ 3) et le surapprentissage (PBO). | Fort (méthodologique) | SV-10, SV-11, SV-12, SV-13 |
| C6 | Les avantages publiés déclinent, et le momentum intrajournalier montre un déclin ou une dépendance au régime en 2024-2026. | Fort (général), modéré (intrajournalier) | SV-15, SV-32, SV-34, SV-35 |
| C7 | Sur 1 à 30 minutes, ML et motifs OHLCV ne survivent pas aux coûts, en particulier sur le FX ; précision n'est pas profit. | Modéré-fort | SV-20, SV-21, SV-22, SV-37 |
| C8 | Filtrer par les coûts et ajouter une hystérésis sont les leviers les plus efficaces pour rendre net positif un signal faible. | Modéré | SV-19, SV-28, SV-09 |
| C9 | Le momentum de fin de séance est l'effet intrajournalier le mieux documenté, mais il est faible, sensible aux coûts et en déclin. | Modéré | SV-30, SV-31, SV-33, SV-32, SV-36, SV-34, SV-35 |
| C10 | Le ciblage de volatilité contrôle le risque mais ne garantit pas d'alpha hors échantillon. | Modéré-fort | SV-23, SV-24 |
| C11 | Les modèles de régime persistants (jump models) réduisent les changements parasites et les coûts par rapport aux HMM. | Modéré | SV-25, SV-26 |
| C12 | Ne jamais dépasser Kelly ; viser au plus le demi-Kelly et réduire en drawdown. | Fort (théorie) | SV-27 |
| C13 | En HFT, la vitesse relative fait les profits : un EA de détail doit éviter toute stratégie dépendante de la latence. | Fort (HFT actions), transposition modérée | SV-29, SV-37 |
| C14 | Pour le ML, CPCV avec purge et embargo vaut mieux qu'un walk-forward unique. | Modéré (données synthétiques) | SV-16, SV-17 |
| C15 | Le méta-labeling peut améliorer Sharpe et drawdown d'un signal primaire, mais les preuves indépendantes nettes de coûts sont minces. | Faible-modéré | SV-18, SV-43, SV-42, SV-16 |
| C16 | Un taux de réussite élevé n'est ni nécessaire ni suffisant : les meilleures stratégies intrajournalières auditées gagnent dans 43 % à 45 % des cas. | Modéré | SV-34, SV-35, SV-38, SV-08 |

---

## 8. Échecs documentés

1. **Day traders persistants** : 97 % perdent, 0,5 % gagnent plus qu'un guichetier (SV-01).
2. **ML FX de 1 à 30 minutes** : 0 paire rentable sur 10 après coûts ; EUR/USD Sharpe −1,68 (SV-20).
3. **14 familles de signaux OHLCV sur MNQ en 5 minutes** : aucune ne passe ; 11 ont un gain brut inférieur à la friction (SV-22).
4. **XGBoost naïf sur BTC horaire** : +73,5 % brut, −64 % net (SV-19).
5. **Agents LLM d'Alpha Arena** : 4 sur 6 perdent de 30 % à 64 % en saison 1 ; 31 comptes sur 38 perdants sur les saisons 1 et 1.5 ; 43 k$ de frais (SV-40).
6. **Stratégie « Noise Area » sur SPY** : Sharpe hors échantillon de 0,39 (SV-34), environ 0,35 sur 2024-2026 et négatif sur les 12 derniers mois (SV-35).
7. **Momentum overnight vers dernière demi-heure** : disparaît hors échantillon (SV-32).
8. **Portefeuilles gérés par la volatilité en temps réel** : seulement 45 sur 103 améliorent le Sharpe (SV-24).
9. **Anomalies à forte rotation (plus de 90 % par mois)** : négatives nettes, par exemple −1,28 %/mois pour les retournements de court terme (SV-28).
10. **Apprentissage par renforcement sur carnet d'ordres en conditions de détail** : agents perdants après extraction d'alpha (SV-37).
11. **Cohorte Quantopian** : Sharpe de backtest avec R² < 0,025 face au Sharpe réel (SV-14).
12. **Fraude Mirror Trading International** : bot promettant au moins 10 % par mois, faux résultats MetaTrader en démo (SV-08).
13. **« Améliorations » intuitives** : filtre de volume binaire, breakeven forcé, plafond de trades, perte journalière maximale et filtres de marché agité échouent sur la stratégie « Noise Area » (SV-35).

---

## 9. Pièges (check-list à appliquer à chaque résultat)

1. **Nombre d'essais non déclaré.** Une optimisation MT5 (génétique ou complète) teste des milliers de combinaisons. Sans N, le résultat est ininterprétable (SV-10, SV-12). Il faut tenir un journal de **tous** les essais, échecs compris, comme dans SV-35.
2. **Choisir le meilleur backtest.** Le Sharpe in-sample du meilleur ne prédit rien (SV-14). Préférer un **plateau** de paramètres à un pic isolé (SV-35).
3. **Walk-forward unique pris pour une preuve.** Il n'explore qu'un seul chemin (SV-16, SV-17). Le compléter par CPCV et PBO.
4. **Fuites de données.** Étiquettes qui se chevauchent sans purge ni embargo (SV-16) ; normalisation calculée sur tout l'échantillon (risque visible dans SV-38) ; indicateurs recalculés avec la barre en cours.
5. **Précision prise pour du profit.** SV-20 et SV-21 : bons scores de classification, mais pertes nettes.
6. **Coûts, glissement et latence sous-estimés.** Le spread variable et le glissement sont décisifs à court horizon (SV-20, SV-22, SV-29). Tester avec des coûts multipliés par 1,5 et par 2.
7. **Retard d'exécution.** Un signal valable peut s'inverser avec une barre de retard (SV-22, T = 4,30 devient −2,78). Il faut tester un retard d'une barre.
8. **Levier excessif.** Il amplifie les erreurs (SV-07) et les drawdowns (Qwen : +20 % mais −45 % de drawdown réalisé, SV-40).
9. **Allégations marketing.** « 100 % win rate » (SV-08), « 3 283 % de rendement avec 2 % de drawdown » (SV-38), captures d'écran seules, historique de moins de 6 mois, drawdown absent, coûts ignorés.
10. **Déclin après publication et instabilité structurelle** (SV-15, SV-24, SV-34). Ce qui marchait sur 2007-2024 peut ne plus marcher en 2025-2026.
11. **Faux « hors échantillon ».** Des données récentes déjà regardées ne sont pas un hors échantillon propre (SV-35). Nous connaissons déjà la littérature jusqu'en 2026 : seule la période postérieure au gel des paramètres compte.
12. **Trop peu de trades par pli.** En dessous de 30 trades par pli, la variance domine (SV-22). Un trade par jour demande des années (section 6.2).
13. **Taux de réussite optimisé seul.** Il pousse vers TP petit et SL large, donc vers un équilibre exigeant 84 % à 89 % de réussite, très fragile (section 6.3).
14. **« Suroptimisation » assumée.** C'est exactement le mécanisme décrit par SV-10 et SV-12 : le Sharpe in-sample monte, la performance réelle non.
15. **Erreur d'implémentation du DSR.** Kurtosis excédentaire et kurtosis brute confondues (SV-35, SV-12). Il faut réutiliser les exemples numériques de SV-12 comme test unitaire : SR₀ = 0,1132 et DSR = 0,9004.
16. **Confondre gestion du risque et alpha.** Ciblage de volatilité, Kelly et filtres de régime ne transforment pas un signal nul en signal positif (SV-24).
17. **Stratégies dépendantes de la vitesse.** Un EA MT5 de détail est lent (SV-29).

---

## 10. Hypothèses candidates (pour la phase de conception)

Les noms de symboles (US500, USTEC, US30, DE40, UK100, XAUUSD, EURUSD) sont indicatifs. Ils sont à confirmer dans le Market Watch du compte réel ; c'est le rôle de l'axe courtier, et je ne l'ai pas vérifié ici.

### H1 — Momentum de fin de séance sur indices actions (CFD)

- **Source de l'avantage** :
  - couverture gamma des teneurs de marché d'options et rééquilibrage des ETF à levier en fin de séance (SV-31) ;
  - investisseurs lents ou peu actifs (SV-30, SV-33) ;
  - concentration des flux dans les 10 dernières minutes (SV-36).
- **Symboles** :
  - principaux : US500, USTEC, US30 ;
  - secondaires : DE40 et UK100. L'effet est présent dans 12 marchés développés sur 16 (SV-33).
- **Unité de temps** : signal calculé sur demi-heures (M30), exécution en M1/M5.
- **Horizon** : de 10 à 30 minutes. Entrée à T−30 min ou T−10 min, sortie à la clôture de la séance au comptant (16:00 ET pour les indices américains ; horaires du DAX à vérifier).
- **Fréquence** : au plus 1 trade par jour et par symbole, soit environ 80 à 250 trades par an et par symbole selon le seuil (section 6.5).
- **Plages de paramètres** (N ≤ 12 configurations, ce qui donne une MinBTL d'environ 2,8 ans pour un Sharpe de 1) :
  - signal : r_FH (première demi-heure overnight compris, SV-30, SV-33) ou r_ROD (reste de la journée, SV-31) ;
  - seuil |z| ∈ {0 ; 0,5 ; 1,0}, car les seuils améliorent le résultat (SV-32) ;
  - entrée à T−30 (littérature) ou T−10 (SV-36) ;
  - sortie fixée à la clôture ;
  - stop catastrophe à 3 écarts-types de la volatilité sur 30 minutes, uniquement pour le risque **[jugement SV]**.
- **Sensibilité aux coûts** : élevée. Le gain brut historique est d'environ 2,6 pb par jour sur SPY **[calcul SV à partir de SV-30]**, et les Sharpe de SV-31 sont avant coûts. Il faut mesurer le spread réel du CFD entre 15:30 et 16:00 ET. Si le coût aller-retour approche 1 à 2 pb, l'avantage est largement consommé.
- **Preuves** :
  - pour : SV-30, SV-31, SV-33 (revues A) ;
  - contre : SV-32 (disparition hors échantillon), SV-36 (peu faisable après coûts hors actions), SV-15 (déclin), SV-34 et SV-35 (affaiblissement 2024-2026 d'une stratégie de la même famille).
- **Niveau** : modéré, en déclin. Il faut valider sur un historique long (au moins 8 ans, section 6.2).

### H2 — Momentum intrajournalier « Noise Area et VWAP » (Zarattini, Aziz, Barbon) sur US500/USTEC

- **Source de l'avantage** : déséquilibre offre/demande intrajournalier, avec suivi de tendance de la séance. Même famille que H1 (SV-35 la relie à SV-30, SV-31 et SV-32).
- **Symboles** : US500 et USTEC. QQQ confirme (Sharpe 0,987) ; IWM contredit (Sharpe 0,450), donc éviter les indices de petites capitalisations.
- **Unité de temps** : M1 pour le VWAP et les bornes, décisions toutes les 30 minutes de 10:00 à 16:00 ET.
- **Horizon** : de 30 minutes à quelques heures, position soldée avant la clôture.
- **Fréquence** : environ 1,8 trade par jour (section 6.5).
- **Plages de paramètres** :
  - garder les paramètres publiés (lookback 14, multiplicateur 1,0) sans réoptimiser ;
  - plateau documenté : lookback de 7 à 60 et multiplicateur de 0,7 à 2,0 donnent un Sharpe de 0,82 à 1,20 (SV-35) ;
  - ciblage de volatilité ramené à 0,5-1 % de volatilité quotidienne au lieu de 2 %, et levier plafonné par l'ESMA à 20:1 sur les indices majeurs **[jugement SV]**.
- **Sensibilité aux coûts** : modérée à élevée. Les coûts supposés sur SPY sont de 0,0035 $ + 0,001 $ par action, et l'impact de marché fait passer le Sharpe de 1,33 à 1,17 (SV-35). Les coûts du CFD restent à mesurer.
- **Preuves** :
  - pour : Sharpe in-sample de 1,33 répliqué deux fois (SV-34, SV-35) ;
  - contre : hors échantillon, Sharpe de 0,39 (SV-34) ou d'environ 0,35 (SV-35), dernière année négative, PBO d'environ 0,40.
- **Niveau** : modéré (in-sample), faible (récent). Taux de réussite d'environ 43-45 %, en contradiction avec la demande de « win rate maximal ».

### H3 — Méta-labeling (filtre ML secondaire et dimensionnement) sur un signal primaire H1 ou H2

- **Source de l'avantage** : filtrer les faux positifs d'un signal économiquement motivé et dimensionner selon une probabilité calibrée (SV-16, SV-18, SV-43). Le méta-labeling ne crée pas le signal.
- **Symboles** : ceux de H1/H2, regroupés (US500, USTEC, US30, DE40) pour avoir assez d'étiquettes : environ 4 symboles × 250 jours × 4 ans ≈ 4 000 étiquettes **[calcul SV]**.
- **Unité de temps** : M5. **Horizon** : celui du signal primaire. **Fréquence** : inférieure à celle du primaire, puisque c'est un filtre.
- **Plages de paramètres** :
  - étiquettes à triple barrière : prise de profit et stop ∈ {1,0 ; 1,5 ; 2,0} × volatilité intrajournalière, barrière temporelle à la clôture (SV-16) ;
  - au plus une dizaine de caractéristiques : volatilité réalisée en 5 minutes, |z| du signal, heure, spread courant, taille du gap, régime H5 ;
  - modèle simple : régression logistique ou arbres boostés de profondeur au plus 3 ;
  - seuil de probabilité ∈ {0,50 ; 0,55 ; 0,60} ;
  - probabilités calibrées avant de fixer la taille (SV-43) ;
  - CV purgée (k = 5-6) avec un embargo d'environ 1 % (SV-16) ; évaluation par CPCV, DSR et PBO (SV-17).
- **Sensibilité aux coûts** : réduit la rotation, mais chaque coût compte puisque le gain par trade est faible.
- **Preuves** :
  - pour : SV-16, SV-18, SV-43 (cadre théorique) ; SV-42 (amélioration, mais livre blanc avec signaux d'alarme) ;
  - contre : SV-20 et SV-14 (le ML intrajournalier surapprend facilement).
- **Niveau** : faible-modéré. À n'envisager qu'**après** validation de H1 ou H2 seule.
- **Faisabilité** : le support ONNX ou ML dans MQL5 est à confirmer par l'axe technique.

### H4 — Module d'exécution sensible aux coûts, avec hystérésis (transversal)

- **Source de l'avantage** : éviter les trades dont le gain attendu ne couvre pas les frictions, et éviter les allers-retours inutiles.
- **Symboles** : tous. C'est indispensable pour XAUUSD et le FX si on les retient.
- **Unité de temps** : celle de la stratégie. **Horizon** : sans objet (filtre).
- **Fréquence** : réduit fortement le nombre de trades (de 10 619 à 251 dans SV-19).
- **Plages de paramètres** :
  - entrée seulement si |gain attendu| > λ × coût aller-retour courant (spread + commission + glissement estimé), avec λ ∈ {1,5 ; 2 ; 3}. λ = 2 marche dans SV-19, et le résultat est robuste pour λ > 0 ;
  - hystérésis : seuil d'entrée |z| ≥ 1,0 et seuil de maintien |z| ≥ 0,5 (principe de SV-28 ; valeurs **[jugement SV]**) ;
  - refuser toute entrée si le spread courant dépasse 2 fois sa médiane de l'heure **[jugement SV]**.
- **Sensibilité aux coûts** : c'est précisément le sujet du module.
- **Preuves** : SV-19 (B, crypto horaire), SV-28 (A, actions), SV-09 (les frais dominent quand on sur-trade).
- **Niveau** : modéré. C'est le module à plus forte valeur attendue par unité d'effort.

### H5 — Filtre de régime par modèle à sauts (jump model) ou HMM persistant sur la volatilité réalisée intrajournalière

- **Source de l'avantage** : ne trader H1/H2 (ou les dimensionner plus fort) que dans les régimes où l'effet existe.
  - SV-30 : effet plus fort les jours volatils ;
  - SV-34 : meilleures années en marchés volatils et directionnels (2018, 2020, 2022), pires en marchés calmes (2016, 2017, 2025) ;
  - SV-32 : prévisibilité dépendante du régime.
- **Symboles** : ceux de H1/H2 ; le régime est estimé sur l'indice lui-même.
- **Unité de temps** : quotidienne (classification une fois par jour avant la séance), à partir de mesures en M5.
- **Horizon** : quelques jours à quelques semaines de persistance.
- **Fréquence** : quelques changements de régime par an.
- **Plages de paramètres** :
  - 2 états ;
  - caractéristiques : volatilité réalisée en 5 minutes et moyennes glissantes sur 6 et 14 jours (SV-26) ;
  - pénalité λ calibrée pour obtenir une durée moyenne de régime d'au moins 10 à 20 jours **[jugement SV]**. Les valeurs de 1000 et 500 de SV-26 sont propres à leur échelle et doivent être recalibrées.
- **Sensibilité aux coûts** : faible, puisque le filtre réduit la rotation (SV-25).
- **Preuves** : SV-25, SV-26 (A, méthode) ; SV-30, SV-34 (dépendance au régime).
- **Niveau** : modéré pour la méthode, à démontrer pour ce cas d'usage.
- **Attention** : chaque variante de filtre compte comme un essai dans N.

### H6 — Module de risque : taille par la volatilité, Kelly fractionnaire, réduction en drawdown, plafonds ESMA (transversal)

- **Source** : ce n'est pas une source d'alpha (SV-24). Le module stabilise le risque (SV-23) et maximise la croissance sous incertitude d'estimation (SV-27).
- **Symboles** : tous. **Unité de temps** : par trade. **Horizon** : sans objet. **Fréquence** : sans objet.
- **Plages de paramètres** :
  - fraction de Kelly estimée k ∈ [0,25 ; 0,5] : le demi-Kelly garde 75 % de la croissance pour 25 % de la variance (section 6.4), et 2 fois Kelly donne une croissance nulle (SV-27) ;
  - taille inversement proportionnelle à la volatilité récente (ATR sur 14 à 20 périodes, choix **[jugement SV]**) ;
  - risque par trade de 0,25 % à 0,5 % du capital, convention de praticien **[jugement SV]** à recalculer comme fraction de Kelly ;
  - réduction de taille par paliers de drawdown (principe de SV-27) ;
  - levier effectif bien en dessous de 20:1 sur indices et or et de 30:1 sur FX majeurs (SV-04, SV-07).
- **Sensibilité aux coûts** : sans objet.
- **Preuves** : SV-27, SV-23, SV-24, SV-04, SV-07.

### H0 — Témoin négatif à faire tourner dans le pipeline (ne pas déployer)

- **Description** : scalping M1/M5 sur EURUSD ou XAUUSD, avec indicateurs classiques ou ML sur OHLCV, horizon de 1 à 15 minutes, plusieurs dizaines de trades par jour.
- **Résultat attendu** : négatif après coûts réalistes (SV-20, SV-21, SV-22, SV-37, SV-01, SV-04).
- **Usage** : si le pipeline de validation déclare ce témoin rentable, c'est le pipeline qui est faux (fuite, coûts sous-estimés, ticks irréalistes) **[jugement SV]**.

---

## 11. Protocole de validation imposé à l'EA (portes go/no-go)

| Porte | Exigence | Source ou justification |
|---|---|---|
| P0 | Journal de **tous** les essais (paramètres, versions, échecs), et N déclaré dans chaque rapport. | SV-10, SV-12, SV-35 |
| P1 | Coûts réels : spread horodaté (ticks réels), commission, glissement d'au moins 1 tick par sens, swap ; stress à ×1,5 et ×2 des coûts. Le résultat net doit rester positif à ×1,5. | SV-20, SV-22, SV-28 ; seuil ×1,5 **[jugement SV]** |
| P2 | Découpage temporel : développement, validation, puis **holdout final intouché** (les 12 mois les plus récents au minimum), ouvert une seule fois. | SV-35 ; durée **[jugement SV]** |
| P3 | Pour toute composante ML : CV purgée avec embargo (environ 1 %), puis CPCV. Sinon walk-forward ancré **et** CSCV sur la grille. | SV-16, SV-17, SV-11 |
| P4 | Statistiques hors échantillon : t net ≥ 3 (ou au moins 2 avec justification) ; au moins 30 trades par pli ; DSR ≥ 0,95 avec N réel ; PBO ≤ 0,05 (seuil de la source), et au-delà de 0,20 c'est un refus. | SV-13, SV-22, SV-12, SV-11 ; tolérance de 0,20 **[jugement SV]** |
| P5 | Plateau de paramètres : chaque voisin immédiat doit garder au moins 70 % du Sharpe de la configuration retenue. Pas de pic isolé. | SV-35 (grille de 0,82 à 1,20) ; seuil **[jugement SV]** |
| P6 | Retard d'exécution d'une barre : le résultat doit rester positif. | SV-22 |
| P7 | Le témoin négatif H0 doit ressortir négatif. Un signal aléatoire avec les mêmes sorties et les mêmes coûts doit faire nettement moins bien que la stratégie. | **[jugement SV]** ; idée des contrôles de SV-22 |
| P8 | Monte Carlo (bootstrap par blocs, permutation de l'ordre des trades) : distribution du drawdown, plan de taille compatible avec un drawdown maximal accepté. | SV-27 (taille et drawdown) |
| P9 | Incubation prospective en démo puis en micro-lots pendant au moins 3 à 6 mois, avec des critères d'arrêt fixés **avant** : par exemple un drawdown au-delà du 95e centile du Monte Carlo, ou un Sharpe glissant inférieur à 0 sur 3 mois. | SV-35, SV-34 ; seuils **[jugement SV]** |
| P10 | Le taux de réussite est rapporté mais jamais optimisé seul. On rapporte aussi le taux d'équilibre p* coûts inclus et l'espérance par trade en points et en multiples du coût. | Section 6.3, SV-34 |
| P11 | Implémentation du DSR testée sur les exemples de SV-12 (SR₀ = 0,1132 ; DSR = 0,9004 ; DSR(N = 46) = 0,9505). | SV-12, SV-35 |

---

## 12. Réponse directe aux demandes de l'utilisateur, à transmettre honnêtement

- **« Suroptimisation à chaque étape »** : à remplacer par une **optimisation parcimonieuse et pénalisée**. Peu de paramètres, des plages issues de la littérature, un N compté, un DSR et une PBO, un holdout intouché. Plus on optimise, plus le Sharpe in-sample monte et moins il prédit le réel (SV-10, SV-12, SV-14).
- **« Win rate le plus élevé possible »** : c'est un mauvais objectif. Il faut viser l'espérance nette par trade et le rapport rendement/drawdown. Un taux de réussite élevé obtenu par un petit TP et un gros SL est fragile (section 6.3). Les stratégies intrajournalières sérieuses gagnent dans 43 % à 45 % des cas (SV-34, SV-35). Les promesses de « 100 % » sont un signal de fraude (SV-08).
- **« Meilleur symbole pour scalper »** : du point de vue de cet axe, les indices actions américains en CFD (US500, USTEC) sont les seuls supports où une famille intrajournalière a un socle académique (H1, H2). Le FX majeur en scalping de 1 à 30 minutes est l'endroit où la littérature récente trouve le moins d'avantage après coûts (SV-20). Le choix final dépend des coûts réels mesurés (axe courtier).
- **« Analyse en temps réel et adaptation au marché »** : à traduire par un filtre de régime persistant (H5), un filtre de coûts en temps réel (H4) et une taille ajustée à la volatilité (H6). Pas de réoptimisation continue des paramètres, qui revient à de la suroptimisation en ligne (SV-35 : toute modification ouvre une nouvelle version).
- **« Super méga rentable »** : aucune source lue ne permet de promettre une rentabilité. La seule promesse honnête est un processus qui rejette les stratégies sans avantage avant qu'elles coûtent de l'argent.

---

## 13. Questions ouvertes

1. Quels sont les spreads et commissions réels d'IC Markets Raw par symbole et par heure, en particulier US500 et USTEC entre 15:30 et 16:00 ET, et DE40 en fin de séance Xetra ? Quel est le glissement observé autour des clôtures et des annonces macro ?
2. Le prix CFD de l'indice suit-il la dynamique de la séance au comptant ou celle du contrat à terme (ajustement de juste valeur) ? Cela conditionne la transposition de H1 et H2.
3. Le momentum de fin de séance persiste-t-il après 2020-2024, avec l'essor des options 0-DTE qui pourrait inverser le signe de la pression de couverture (SV-31 contre SV-34) ? Il faut des données récentes.
4. Quelle profondeur d'historique intrajournalier (ticks réels, M1) est disponible dans MT5 chez le courtier pour les indices ? Faut-il des données externes (contrats à terme, ETF) pour la recherche longue ?
5. Le support ONNX ou ML est-il exploitable dans MQL5 pour H3 (axe technique) ?
6. Un holdout réellement propre est-il possible alors que l'équipe connaît déjà les résultats publiés jusqu'en 2026 ? Sinon, l'incubation prospective est le seul vrai hors échantillon (SV-35).
7. La coquille « 12, 780 » de SV-11 (C(16,8) = 12 870) est à garder en tête lors de l'implémentation de la CSCV.
8. Quelles sont les tailles minimales de lot et le pas de prix sur les CFD indices, pour vérifier la granularité du dimensionnement H6 avec un petit capital ?

---

## 14. Index des sources

| ID | Catégorie | Note | Lecture | Référence courte | URL |
|---|---|---|---|---|---|
| SV-01 | scientifique | B | integral | Chague, De-Losso, Giovannetti (2019/2020) Day trading for a living? | https://papers.ssrn.com/sol3/papers.cfm?abstract_id=3423101 |
| SV-02 | scientifique | A | integral | Barber, Lee, Liu, Odean (2014) JFM 18 | https://faculty.haas.berkeley.edu/odean/papers/Day%20Traders/The%20Cross-Section%20of%20Speculator%20Skill.pdf |
| SV-03 | scientifique | A | resume_abstract | Barber, Lee, Liu, Odean, Zhang (2020) RAPS 10(1) | https://academic.oup.com/raps/article-abstract/10/1/61/5545095 |
| SV-04 | contexte | A | integral | ESMA (2018) intervention CFD | https://www.esma.europa.eu/press-news/esma-news/esma-agrees-prohibit-binary-options-and-restrict-cfds-protect-retail-investors |
| SV-05 | courtier_donnees | B | integral | IC Markets EU, avertissement 73,46 % | https://www.icmarkets.eu/en |
| SV-06 | scientifique | A | resume_abstract | Abbey & Doukas (2015) JIMF 56 | https://www.sciencedirect.com/science/article/abs/pii/S0261560614001624 |
| SV-07 | scientifique | A | resume_abstract | Heimer & Imas (2022) RFS 35(4) | https://academic.oup.com/rfs/article-abstract/35/4/1643/6308957 |
| SV-08 | contexte | A | integral | CFTC 8854-24 (2024) | https://www.cftc.gov/PressRoom/PressReleases/8854-24 |
| SV-09 | retour_experience | C | integral | nof1, Alpha Arena (2025) | https://www.alphaarena.ai/blog/TechPost1 |
| SV-10 | scientifique | A | integral | Bailey et al. (2014) Notices AMS | https://www.ams.org/notices/201405/rnoti-p458.pdf |
| SV-11 | scientifique | A | integral | Bailey et al. (2017) PBO, JCF | https://www.davidhbailey.com/dhbpapers/backtest-prob.pdf |
| SV-12 | scientifique | A | integral | Bailey & López de Prado (2014) DSR, JPM | https://davidhbailey.com/dhbpapers/deflated-sharpe.pdf |
| SV-13 | scientifique | A | integral | Harvey, Liu, Zhu (2016) RFS | https://people.duke.edu/~charvey/Research/Published_Papers/P118_and_the_cross.PDF |
| SV-14 | scientifique | A | integral | Wiecki et al. (2016) J. Investing | https://papers.ssrn.com/sol3/papers.cfm?abstract_id=2745220 |
| SV-15 | scientifique | A | resume_abstract | McLean & Pontiff (2016) JF | https://onlinelibrary.wiley.com/doi/abs/10.1111/jofi.12365 |
| SV-16 | scientifique | A | integral | López de Prado (2018) 10 reasons, JPM | https://www.garp.org/hubfs/Whitepapers/a1Z1W0000054x6lUAA.pdf |
| SV-17 | scientifique | A | resume_abstract | Arian, Norouzi Mobarekeh, Seco (2024) KBS | https://www.sciencedirect.com/science/article/abs/pii/S0950705124011110 |
| SV-18 | scientifique | A | resume_abstract | Joubert (2022) Meta-labeling, JFDS | https://doi.org/10.3905/jfds.2022.1.098 |
| SV-19 | scientifique | B | resume_abstract | Bysik & Ślepaczuk (2026) arXiv | https://arxiv.org/abs/2606.00060 |
| SV-20 | scientifique | A | integral | Gaona, Rangel-Madariaga, Uribe (2026) Frontiers | https://www.frontiersin.org/journals/applied-mathematics-and-statistics/articles/10.3389/fams.2026.1888767/full |
| SV-21 | scientifique | A | resume_abstract | Grądzki & Wójcik (2024) Expert Systems | https://onlinelibrary.wiley.com/doi/10.1111/exsy.13317 |
| SV-22 | scientifique | C | integral | Mesfin (2026) arXiv MNQ | https://arxiv.org/abs/2605.04004 |
| SV-23 | scientifique | A | resume_abstract | Moreira & Muir (2017) JF | https://onlinelibrary.wiley.com/doi/abs/10.1111/jofi.12513 |
| SV-24 | scientifique | A | integral | Cederburg et al. (2020) JFE | https://www.lehigh.edu/~xuy219/research/COWY.pdf |
| SV-25 | scientifique | A | resume_abstract | Nystrup, Lindström, Madsen (2020) ESWA | https://doi.org/10.1016/j.eswa.2020.113307 |
| SV-26 | scientifique | A | resume_abstract | Nystrup, Kolm, Lindström (2020) JFDS | https://doi.org/10.3905/jfds.2020.2.3.025 |
| SV-27 | scientifique | A | integral | MacLean, Thorp, Ziemba (2010) QF | https://escholarship.org/content/qt5mr5k8qj/qt5mr5k8qj.pdf |
| SV-28 | scientifique | A | integral | Novy-Marx & Velikov (2016) RFS | https://mysimon.rochester.edu/novy-marx/research/ToAatTC.pdf |
| SV-29 | scientifique | A | integral | Baron et al. (2019) JFQA | https://spiral.imperial.ac.uk/server/api/core/bitstreams/efefa306-435f-471c-9e4e-087ee65fd4af/content |
| SV-30 | scientifique | A | resume_abstract | Gao, Han, Li, Zhou (2018) JFE | https://www.sciencedirect.com/science/article/abs/pii/S0304405X18301351 |
| SV-31 | scientifique | A | integral | Baltussen, Da, Lammers, Martens (2021) JFE | https://academicweb.nd.edu/~zda/intramom.pdf |
| SV-32 | scientifique | A | resume_abstract | Rosa (2022) J. Futures Markets | https://onlinelibrary.wiley.com/doi/10.1002/fut.22375 |
| SV-33 | scientifique | A | resume_abstract | Li, Sakkas, Urquhart (2022) JFM 57 | https://centaur.reading.ac.uk/95566/1/Accepted-Version.pdf |
| SV-34 | scientifique | B | integral | Paz (2026) SSRN, OOS SPY | https://doi.org/10.2139/ssrn.7290621 |
| SV-35 | scientifique | B | integral | Delgado (2026) SSRN, audit « Beat the Market » | https://doi.org/10.2139/ssrn.7323419 |
| SV-36 | scientifique | C | resume_abstract | Majorin (2025) mémoire Aalto | https://aaltodoc.aalto.fi/items/1011f043-edd1-4cb2-9694-b1216d77561f |
| SV-37 | scientifique | A | resume_abstract | Jaddu & Bilokon (2023/2024) JFDS | https://doi.org/10.3905/jfds.2024.1.149 |
| SV-38 | scientifique | D | resume_abstract | Kondruk & Hetsko (2025), signal d'alarme | https://visnyk-math.uzhnu.edu.ua/article/download/344361/331969 |
| SV-39 | courtier_donnees | C | integral | Clarytrade, taux de perte CFD (T3 2026) | https://clarytrade.com/research/cfd-loss-rates |
| SV-40 | retour_experience | C | integral | TradingAgentStack, recalcul Alpha Arena | https://tradingagentstack.com/alpha-arena-results/ |
| SV-41 | contexte | C | integral | SCMP, résultats saison 1 Alpha Arena | https://www.scmp.com/tech/tech-trends/article/3331425/alibabas-ai-model-outperforms-us-rivals-crypto-trading-showdown |
| SV-42 | praticien | C | integral | Singh & Joubert, livre blanc méta-labeling | https://hudsonthames.org/wp-content/uploads/2022/04/Does-Meta-Labeling-Add-to-Signal-Efficacy.pdf |
| SV-43 | scientifique | A | resume_abstract | Meyer, Barziy, Joubert (2023) JFDS | https://doi.org/10.3905/jfds.2023.1.119 |

Décompte : 43 sources, dont 35 de catégorie « scientifique » (28 notées A, 4 B, 2 C, 1 D) ; 25 lues en intégralité ou en grande partie (`integral`), 18 par résumé ou extraits (`resume_abstract`).
