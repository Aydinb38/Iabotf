# L'IA qui choisit les trades : méta-étiquetage, validation sans fuite, calibration, choix du modèle et du seuil — recherche documentaire

Projet ScalpIA. Fichier de sources pour l'étape 3 (réserve d'occasions de scalping) et l'étape 4 (modèle d'IA).
Recherche faite le 18 décembre 2026, contrôlée et complétée le 22 décembre 2026 (voir « Contrôle des citations » à la fin de la partie 1).

Famille étudiée : l'IA pour sélectionner des trades intrajournaliers. Méta-étiquetage et méthode des trois barrières (López de Prado), validation croisée purgée avec embargo, Deflated Sharpe Ratio et probabilité de sur-optimisation (PBO/CSCV), calibration des probabilités, arbres boostés (LightGBM, XGBoost, CatBoost) contre réseaux de neurones et modèles de séquences (LSTM, TCN, Transformers) pour la prévision à court terme sur indices, apprentissage sensible aux coûts, choix du seuil de décision, dérive des modèles et fréquence de ré-entraînement, et comparaisons honnêtes où l'IA n'apporte rien.

## Comment lire ce fichier

- Tous les chiffres viennent de sources lues pendant cette session. Pour chaque source, la colonne « Lu » dit ce qui a vraiment été lu. Rien n'a été complété de mémoire. Quand le nom d'un auteur ou d'une revue n'apparaissait pas dans le texte lu, c'est écrit.
- Ce sont les chiffres des auteurs, pas ceux du projet. Aucun n'est un résultat de test ScalpIA. Chaque hypothèse doit être mesurée sur les ticks du projet (REGLES §6).
- Aucune règle ne vient de souvenirs de l'histoire des marchés. Chaque règle renvoie à une source : S1, S2, … pour les sources lues en entier ou en grande partie ; E1, E2, … pour les résumés et les extraits courts.
- Quand un calcul ou une lecture a été fait ici à partir des chiffres d'une source, c'est écrit : « calcul fait ici » ou « lecture faite ici ».
- Les « faits du projet » viennent de `docs/ETAT.md`, de `docs/fiches/` et du `README.md`. Ils sont signalés comme tels. Ce ne sont pas des sources de recherche.
- Attention à l'instrument : très peu de sources portent sur un CFD d'indice à la minute. La plupart portent sur des futures d'indices (NQ, MNQ, ES, indice brésilien, indice chinois), sur des cryptomonnaies ou sur des données journalières. C'est dit à chaque fois.
- Vocabulaire :
  - « Signal de base » (ou « modèle de base ») : la règle qui propose une entrée et son sens (achat ou vente).
  - « Méta-étiquetage » (en anglais *meta-labeling*) : un second modèle qui ne choisit pas le sens. Il répond seulement « je prends ce trade » ou « je le laisse », parfois avec une taille.
  - « Triple barrière » : on donne à chaque occasion une étiquette selon ce qui est touché en premier : l'objectif, le stop, ou la limite de temps.
  - « R » : le résultat d'un trade compté en multiples du risque (la distance au stop). +1 R = on gagne ce qu'on risquait. « rr » = distance de l'objectif divisée par distance du stop.
  - « AUC » : capacité du modèle à classer les bons trades avant les mauvais. 0,50 = hasard ; 1 = parfait.
  - « Score de Brier » : erreur moyenne des probabilités annoncées. Plus bas = mieux.
  - « Calibration » : quand le modèle annonce 60 % de chances, il doit gagner environ 60 fois sur 100.
  - « Fuite » : le modèle a vu, sans qu'on le veuille, une information du futur. Le test paraît alors bon et ne vaut rien.
  - « Purge » : on retire de l'entraînement les exemples dont l'étiquette déborde sur la période de test. « Embargo » : on laisse en plus un trou de sécurité entre l'entraînement et le test.
  - « Marche en avant » (*walk-forward*) : on entraîne sur le passé, on teste sur la tranche suivante, on avance, on recommence. « Pli » = une de ces tranches.
  - « CPCV » : validation croisée combinatoire purgée ; on teste sur plusieurs combinaisons de blocs de temps.
  - « Sharpe » : gain moyen divisé par son irrégularité. « DSR » (*Deflated Sharpe Ratio*) : Sharpe corrigé du nombre d'essais. « PBO » : probabilité de sur-optimisation, c'est-à-dire la chance que le meilleur réglage à l'entraînement finisse sous la médiane en test. « CSCV » : le calcul qui donne le PBO.
  - « Témoin » ou « placebo » : la même mesure refaite là où il ne peut rien y avoir (filtre tiré au hasard, étiquettes mélangées, marché fabriqué sans avantage).
  - « IC à 95 % » : intervalle de confiance. S'il contient zéro, on ne peut pas dire que l'effet existe.
  - « Graine » (*seed*) : le nombre qui fixe le hasard d'un modèle. Deux graines donnent deux modèles un peu différents.
  - « Hors échantillon » : sur des données que le modèle n'a jamais vues. « pp » = point de pourcentage. « pb » = point de base = 0,01 %.
  - « Brut » = avant frais. « Net » = après frais. « Win rate » = part des trades gagnants.
- Recherche faite : une vingtaine de requêtes variées (alphaXiv, Exa, Tavily, documentation par Context7), puis lecture directe des PDF et des pages ; à la reprise du 22 décembre, plusieurs requêtes de plus. En tout 43 sources lues en entier ou en partie importante (S1 à S43), plus 27 résumés ou extraits (E1 à E27). Ces dernières requêtes ont encore apporté des sources utiles (S39 à S43) : la famille est bien couverte, mais on ne peut pas dire qu'elle est épuisée.

## L'essentiel en douze points

1. **Prévoir le sens sur un indice en intrajournalier ne marche pas dans les tests propres.** 50,0 à 50,9 % de bonnes réponses sur le micro-future Nasdaq, arbres boostés comme LSTM (S1). 0 case gagnante sur 160 pour cinq grands modèles pré-entraînés sur les futures Nasdaq et S&P, de 5 à 120 minutes (S3). Sur 16 ans de future Nasdaq et 5 013 tests, aucun avantage de sens ne survit (S4). **Sur des CFD d'indices à la minute, notre cas exact, deux tests disent la même chose** : LightGBM sur US100 gagne +0,26 pb par trade (t = 0,16), pas mieux qu'un tirage au hasard (S41) ; ridge et XGBoost sur dix marchés, dont sept indices, perdent 1,4 à 1,6 pb par trade après frais, 0 combinaison sur 79 avec un t net au-dessus de 2 (S42).
2. **Un filtre d'IA ne crée pas d'avantage : il multiplie celui du signal de base.** Sans avantage au départ, le meilleur filtre donne zéro avec moins de trades (S31, S7). Les AUC mesurées hors échantillon sur des filtres de trades tournent autour de 0,50 à 0,56 : 0,48 à 0,52 (S5), 0,535 (S6), 0,49 à 0,51 (S31), 0,564 avec un IC de 0,498 à 0,630 sur CFD d'indices (S34), 0,50 à 0,52 (S33).
3. **Le filtre coupe beaucoup de trades pour un petit gain de win rate.** Sur le future de l'indice brésilien : 36 % de trades en moins, win rate de 68,55 % à 70,43 % (+1,88 pp), mais 37 % de gain total en moins (S6). Sur des futures chinois en 15 minutes, le méta-modèle ne garde que 1,4 à 6,8 % des occasions (S5). Un filtre peut même faire baisser le win rate tout en améliorant le résultat (S27). C'est contraire au souhait « beaucoup de trades et un win rate élevé » : il faut le savoir avant de commencer.
4. **Aucune famille de modèles ne gagne nettement.** Arbres boostés, régression logistique, LSTM et Transformers donnent des écarts que les tests ne distinguent pas du hasard (S1, S6, S8, S11, S34). Les références simples (régression ridge, « pas de changement », AR(1), modèle linéaire) sont souvent devant les modèles lourds (S3, S26, S30, E7). Seule exception lue : un réseau ResNet-LSTM sur cryptomonnaies (S10). Dans S39, quatre familles placées derrière la même règle de seuil finissent souvent à quelques points l'une de l'autre : le seuil compte plus que le modèle.
5. **La probabilité naïve `1 / (1 + rr)` est très dure à battre.** Sur le future Nasdaq, LightGBM a exactement le même score de Brier que cette formule (0,1820) et une AUC un peu plus basse (0,7555 contre 0,7569) (S4). Une AUC de 0,75 peut donc ne rien dire du tout.
6. **L'étiquette compte plus que le modèle.** Compter −1 R une sortie à la limite de temps qui valait en moyenne +0,605 R fausse le résultat de 0,13 R par trade (S4). Étiqueter « la prochaine bougie » donne environ 50 % de bonnes réponses, et même 58,8 % de réussite ne paie pas les frais (S10).
7. **La validation classique ment.** Sur du bruit pur, des plis mélangés annoncent une corrélation de +0,318 au lieu de 0 ; il faut un trou au moins égal à l'horizon de l'étiquette plus la mémoire des variables (S15). Et le meilleur de 50 essais sur du bruit paraît « significatif » 92 % du temps (S14).
8. **Les frais décident de tout.** La même prévision passe de +73,5 % par an à −64 % par an une fois les frais comptés ; ne trader que si la prévision dépasse deux fois le coût ramène 10 619 trades à 251 et rend le résultat positif (S11). Moins de trades, donc, mais c'est la condition pour gagner.
9. **Les probabilités doivent être traitées avec soin.** Pas de calibration isotonique avec moins d'environ 1 000 exemples (S19, S36) : sur le future Nasdaq elle a abîmé le score (S4). Ré-équilibrer les classes (poids, SMOTE) abîme les probabilités (S37, E16). Le seuil se règle sur l'espérance en R, frais compris, pas à 50 % (S20, S4, S9).
10. **Pour ScalpIA** : cette famille ne donne aucune règle d'entrée. Elle donne (a) l'ordre du travail : d'abord des signaux de base positifs, ensuite seulement le filtre ; (b) un protocole de preuve : témoins (filtre au hasard gardant la même part de trades, étiquettes mélangées, variable « canari »), puissance calculée avant chaque test, compte de tous les essais ; (c) des règles pratiques sur l'étiquette, la calibration, le seuil et le ré-entraînement ; (d) une liste de variables de contexte ; (e) un avertissement : l'export ONNX vers MT5 ne se construit qu'après la preuve (S31, S38).
11. **Le résultat le plus encourageant de cette recherche porte sur des cryptomonnaies, pas sur des indices (S39).** Un modèle presque nul en moyenne (AUC 0,529 à 0,535) devient utile quand il ne trade que ses scores extrêmes : 0,75 % des minutes, 10 à 11 trades par jour, 57,8 à 63,3 % de réussite à 5 et 10 minutes. La règle de seuil (un quantile des 14 à 28 derniers jours) tient le nombre de trades par jour à peu près constant. C'est la seule source lue qui vise exactement l'objectif du projet (beaucoup de trades **et** un win rate élevé). Elle utilise du volume et du flux d'ordres que nous n'avons pas, et ne paie pas de spread à l'entrée : à tester (H23), pas à croire.
12. **Un backtest d'IA trop beau est presque toujours une fuite (S43, E21).** Une quarantaine de robots Python + MT5 : facteurs de profit de 1,55 à 13,65 en test, 0,20 à 1,04 en réel, ou aucun trade. Cause n° 1 : une donnée d'une unité de temps plus grande ou d'un autre marché, mal alignée dans le temps.

---

## 1) Sources lues

Fiabilité : « élevée » = article publié dans une revue ou une conférence à comité de lecture, ou documentation officielle ; « moyenne » = préimpression ou chercheur indépendant avec une méthode claire ; « moyenne-faible » = retour de praticien avec méthode décrite ; « faible » = extrait court, vendeur, ou méthode incomplète.

| N° | Titre | Auteurs, année | URL | Lu | Fiabilité |
|---|---|---|---|---|---|
| S1 | Sequential Structure in Intraday Futures Data: LSTM vs Gradient Boosting on MNQ | M. Mesfin (chercheur indépendant), mai 2026 | https://arxiv.org/abs/2605.17724 | En entier (18 pages) | Moyenne. Méthode claire, pas de frais |
| S2 | Structural Limits of OHLCV-Based Intraday Momentum Signals in MNQ Futures: A Systematic Falsification Study | M. Mesfin, mai 2026 | https://arxiv.org/abs/2605.04004 | Résumé, hypothèses d'exécution, classifieur de régime, témoins positifs, discussion, limites, conclusion | Moyenne |
| S3 | Do Time-Series Foundation Models Forecast Index-Futures Returns? A Preregistered Evaluation of Models, Metrics, and Input Representations | R. Upadhyay, novembre 2026 | https://arxiv.org/abs/2611.12141 | Texte principal en entier, annexes en partie | Moyenne. Plan déposé avant le test |
| S4 | Sixteen Years of Nasdaq Futures Against Chance: A Labelling Artefact, Two False Positives, and a Pre-Registered Laboratory in Which No Directional Edge Survives (version 4.0) | G. Febo, 7 octobre 2026 | https://doi.org/10.5281/zenodo.23224047 | En entier (40 pages) | Moyenne. Chercheur indépendant, plan déposé avant les tests, code tracé ; relectures faites par des modèles d'IA, pas par des relecteurs humains (dit par l'auteur) |
| S5 | Evaluating Interpretable Meta-Labeling for Intraday Futures Trend Following: Open-Interest Features and Contract-Dependent Outcomes | B. Zhang, Z. Chang, Y. Zhang, J. Wang, août 2026 | https://papers.ssrn.com/sol3/papers.cfm?abstract_id=7356724 | Résumé et larges extraits (pas le PDF complet) | Moyenne |
| S6 | Efeitos de um modelo classificador de machine learning aplicado a um setup de trading intradiário em contratos futuros de índice Ibovespa | Travail universitaire (UFRGS, Brésil). Auteur non relevé. Les fenêtres de test vont jusqu'à septembre 2026 | https://lume.ufrgs.br/bitstream/handle/10183/311691/001309640.pdf | Résumé et extraits des parties 3.2, 4.3 et 4.4 | Moyenne-faible. Pas de frais ni de glissement |
| S7 | Does Meta-Labeling Add to Signal Efficacy? | A. Singh, J. Joubert (Hudson & Thames), 2019 | https://hudsonthames.org/wp-content/uploads/2022/04/Does-Meta-Labeling-Add-to-Signal-Efficacy.pdf | Texte en entier (38 pages). Les tableaux de performance sont des images : leurs chiffres n'ont pas pu être lus | Moyenne-faible. Pas de frais, pas de test de significativité |
| S8 | Regime Shift and the Limits of Supervised Meta-labelling: Ensemble Signal Filtering on Multi-asset Futures | S. Atluri, 2026 | https://doi.org/10.2139/ssrn.7147019 | Presque en entier | Moyenne. Données journalières |
| S9 | Meta-Labeling: Calibration and Position Sizing | M. Meyer, I. Barziy, J. F. Joubert, The Journal of Financial Data Science, printemps 2023 | https://www.pm-research.com/content/iijjfds/early/2023/03/08/jfds.2023.1.119.full.pdf | En entier | Élevée pour la méthode ; mais données entièrement simulées, sans frais |
| S10 | Algorithmic crypto trading using information-driven bars, triple barrier labeling and deep learning | P. Grądzki, P. Wójcik, S. Lessmann, Financial Innovation, 15 décembre 2025 | https://jfin-swufe.springeropen.com/articles/10.1186/s40854-025-00866-w | Résumé, introduction, revue de littérature, protocole, résultats, sensibilité, discussion, conclusion. Une partie du milieu et la toute fin non lues | Élevée (revue). Cryptomonnaies ; la grille de sensibilité est jugée sur la période de test |
| S11 | Machine Learning-Based Bitcoin Trading Under Transaction Costs: Evidence From Walk-Forward Forecasting | A. Bysik, R. Ślepaczuk (Université de Varsovie), mai 2026 | https://arxiv.org/abs/2606.00060 | Résumé, parties 3.4, 4.1-4.2, 5.1-5.2, 5.4, 6.1-6.3 | Moyenne. Bitcoin en barres d'une heure |
| S12 | Volatility Forecasting and Return Prediction under Market Regimes: Evidence from High-Frequency Chinese Equity Data | X. Fang, R. Ślepaczuk, juin 2026 | https://arxiv.org/abs/2606.09478 | Résumé, parties 2.2, 4.1, 5.2, 5.3, 6.3 | Moyenne. Rendement journalier d'un indice chinois |
| S13 | Which Past Matters? Training History and Multi-Forecast Horizon in Equity Transformers | C. Chalvatzis (Université de Macédoine), novembre 2026 | https://arxiv.org/abs/2611.23126 | Résumé, parties de l'introduction et de la conclusion, un tableau | Moyenne. Actions américaines, 5 à 120 minutes |
| S14 | Spurious Predictability in Financial Machine Learning | S. D. Nikolopoulos (Université du Péloponnèse), avril 2026 | https://arxiv.org/abs/2604.15531 | Résumé, introduction, parties 2 à 8 en grande partie (49 pages) | Moyenne |
| S15 | The Impossible Trinity of Time-Series Validation: A Conservation Law among Training Sufficiency, Test Coverage, and Temporal Causality | Jiayu Li, septembre 2026 | https://arxiv.org/abs/2609.29530 | Résumé, introduction, parties 2 et 5 à 8 (21 pages) | Moyenne |
| S16 | Can a search hold its own bar? In-loop deflation and its exploits in autonomous strategy discovery | E. Gençay (chercheur indépendant), 2026 | https://arxiv.org/abs/2611.14539 | Résumé, introduction, parties 3.1 à 3.5 | Moyenne. Actions et ETF |
| S17 | The Deflated Sharpe Ratio: Correcting for Selection Bias, Backtest Overfitting and Non-Normality | D. H. Bailey, M. López de Prado, Journal of Portfolio Management, 2014 (version d'auteur) | https://www.davidhbailey.com/dhbpapers/deflated-sharpe.pdf | Texte principal et annexe A.1 (22 pages). Les formules ont été abîmées par l'extraction du PDF : elles ne sont pas recopiées ici | Élevée |
| S18 | The Probability of Backtest Overfitting | D. H. Bailey, J. Borwein, M. López de Prado, Q. J. Zhu (version d'auteur ; nom de la revue non relevé) | https://www.davidhbailey.com/dhbpapers/backtest-prob.pdf | Résumé, algorithme CSCV, définitions, propriétés, limites (34 pages) | Élevée pour la méthode |
| S19 | Predicting Good Probabilities With Supervised Learning | A. Niculescu-Mizil, R. Caruana, ICML 2005 | https://www.cs.cornell.edu/~alexn/papers/calibration.icml05.crc.rev3.pdf | Résumé, parties 2, 4 (en partie), 5, conclusion (8 pages) | Élevée. Pas des données de marché |
| S20 | The Foundations of Cost-Sensitive Learning | C. Elkan, IJCAI 2001 | https://cseweb.ucsd.edu/~elkan/rescale.pdf | Résumé et conclusions. Formules illisibles après extraction : non recopiées | Élevée. Pas des données de marché |
| S21 | Why do tree-based models still outperform deep learning on tabular data? | L. Grinsztajn, E. Oyallon, G. Varoquaux, 2022 | https://arxiv.org/abs/2207.08815 | Résumé, parties 5.2 à 5.4 | Moyenne à élevée. Banc d'essai public de 45 jeux de données, pas des données de marché |
| S22 | When Do Neural Nets Outperform Boosted Trees on Tabular Data? | D. McElfresh et 8 co-auteurs, 2023 | https://arxiv.org/abs/2305.02997 | Résumé et début de l'introduction | Moyenne. Pas des données de marché |
| S23 | Deep Limit Order Book Forecasting: A microstructural guide | A. Briola, S. Bartolucci, T. Aste (UCL), 2024 | https://arxiv.org/abs/2403.09267 | Résumé, partie 7 en partie, conclusion en partie | Moyenne. Carnet d'ordres d'actions |
| S24 | LOB-Based Deep Learning Models for Stock Price Trend Prediction: A Benchmark Study | M. Prata et 8 co-auteurs (Université La Sapienza), 2023 | https://arxiv.org/abs/2308.01915 | Résumé, parties 4.4 et 5 | Moyenne. Carnet d'ordres d'actions |
| S25 | PEG-Bench: Auditing Predictive Rankings Against Post-Cost Performance | K. Wang, Y. Liang, 2026 | https://arxiv.org/abs/2612.23048 | Résumé, introduction, partie 2.2 | Moyenne. Carnet d'ordres de cryptomonnaies |
| S26 | A Methodologically Rigorous Benchmark of Linear Regression, RNN, and LSTM for S&P 500 Forecasting: Identifying Sources of Performance Inflation in Financial Deep Learning | H. Sitaula, J. Opitz, novembre 2026 | https://arxiv.org/abs/2611.27978 | Résumé, parties 5 et 6.2 | Moyenne. Données journalières |
| S27 | From Prediction to Action: An Execution-Aware End-to-End Machine Learning Framework for Structured Investment Decision Support | A. Bhardwaj, X. Zhang (Université d'Exeter), novembre 2026 | https://arxiv.org/abs/2611.20348 | Résumé, parties 3.4, 4.1 à 4.3, 5 | Faible. Livre sterling contre dollar en journalier ; aucun frais trouvé dans le texte lu |
| S28 | The Nonstationarity-Complexity Tradeoff in Return Prediction | A. Capponi, C. Huang, J. A. Sidaoui, K. Wang, J. Zou, 2025 (version d'août 2026) | https://arxiv.org/abs/2512.23596 | Résumé et introduction (article de 109 pages) | Moyenne. Portefeuilles d'actions en journalier |
| S29 | Multi-Horizon Echo State Network Prediction of Intraday Stock Returns | G. Ballarin, J. Capra, P. Dellaportas, 2025 (version de septembre 2026) | https://arxiv.org/abs/2504.19623 | Résumé, introduction, résultats de portefeuille | Moyenne. 1 290 actions américaines, pas de 10 minutes |
| S30 | How do standard time series forecasting benchmarks translate to finance? A broad study of risk adjusted performance | A. Saly-Kaufmann, K. Wood, J.-P. Calliess, S. Zohren (Oxford), 2026 | https://arxiv.org/abs/2603.01820 | Résumé et parties des résultats | Moyenne. Futures en journalier |
| S31 | Machine learning as a filter, and what an AUC of 0.50 actually told me (note de recherche) | Compte GitHub « tony140222 », date non relevée | https://github.com/tony140222/trading-research-notes/blob/main/notes/03-ml-as-a-filter.md | Note en entier | Moyenne-faible. Praticien ; instrument non nommé |
| S32 | Why Meta-Labeling Is Not a Silver Bullet (fil de discussion) | F. Baldisserri et réponses, dont M. Meyer ; forum QuantConnect, janvier 2023 | https://www.quantconnect.com/forum/discussion/14706/why-meta-labeling-is-not-a-silver-bullet/ | Début du fil (environ 19 700 caractères) | Moyenne-faible |
| S33 | Trade Filter ML (page de projet) | T. Agrawal, novembre 2026 | https://tathagatagrawal.github.io/projects/trade-filter-ml/ | Page en entier | Moyenne-faible. Protocole soigné ; instruments et unité de temps non donnés sur la page |
| S34 | Warrior_EA — `research/NN_RESULTS.md` (journal de résultats) | Compte « mast5181 », forge MQL5, 2026 | https://forge.mql5.io/mast5181/Warrior_EA/raw/branch/main/research/NN_RESULTS.md | En entier | Moyenne-faible. Seule source lue sur des **CFD d'indices** (SP500, NAS100, US30, DAX40) ; positions évaluées aux clôtures de 4 heures |
| S35 | XGBoost feature-mined entry filter | Hedonist Research, avril 2025 | https://intel.hedonist.trading/research/xgboost-feature-mined-entry-filter/ | Page courte en entier | Faible. Pas de tailles d'échantillon ; cryptomonnaies |
| S36 | Documentation scikit-learn (version stable) : calibration des probabilités, `CalibratedClassifierCV`, `TunedThresholdClassifierCV`, `FixedThresholdClassifier` | Équipe scikit-learn | https://scikit-learn.org/stable/modules/calibration.html et https://scikit-learn.org/stable/modules/generated/sklearn.model_selection.TunedThresholdClassifierCV.html | Passages utiles, lus par Context7 | Élevée (documentation officielle) |
| S37 | Documentation LightGBM (version stable) : paramètres `is_unbalance`, `scale_pos_weight`, `class_weight`, `init_score`, `weight` | Équipe LightGBM | https://lightgbm.readthedocs.io/en/stable/Parameters.html | Passages utiles, lus par Context7. Le texte sur les contraintes monotones n'a pas été renvoyé | Élevée (documentation officielle) |
| S38 | Référence MQL5 : « ONNX models », « Creating a Model », « Validation in the Strategy Tester » | MetaQuotes | https://www.mql5.com/en/docs/onnx , https://www.mql5.com/en/docs/onnx/onnx_prepare , https://www.mql5.com/en/docs/onnx/onnx_test | Les trois pages en entier | Élevée pour la technique |

| S39 | Coverage-Constrained Selective Prediction for Short-Horizon Cryptocurrency Event Contracts via Adaptive Quantile Thresholds | Z. Hao, H. Chen, R. Qi, Algorithms 19(8), 21 août 2026 | https://www.mdpi.com/1999-4893/19/8/704 | Article presque en entier (jusqu'au début de la conclusion) ; les tableaux n'ont pas été rendus par l'extraction, les chiffres viennent du texte | Moyenne à élevée (revue, protocole soigné, résultats négatifs publiés). Bitcoin et Ether, contrats à gain fixe simulés |
| S40 | Trading via Selective Classification | N. Chalkidis, R. Savani (Université de Liverpool), ICAIF 2021 | https://dl.acm.org/doi/abs/10.1145/3490354.3494379 (aussi arXiv 2110.14914) | Résumé, parties 1 à 4.1, extraits de 5.1 et 5.2, tableau 4 | Moyenne à élevée. Cinq futures de métaux, barres de 30 minutes, 2011-2019 |
| S41 | Machine learning on indices and gold: volatility yes, direction no | WICKVIPER (laboratoire de trading sur CFD), 23 octobre 2026 | https://wickviper.com/en/lab/machine-learning-volatility-not-direction/ | Page en entier | Moyenne-faible : pas de relecture humaine (texte écrit et relu par des IA, dit par la page), mais plan déposé avant calcul, frais mesurés sur compte réel, témoins. **CFD d'indices à la minute** |
| S42 | Machine learning for intraday trading: out-of-sample test | T. Krüger (KruegerAlgorithms), 27 septembre 2026 | https://kruegeralgorithms.com/en/research/machine-learning-intraday-out-of-sample | Page en entier (pas le PDF en allemand) | Moyenne-faible à moyenne. **CFD d'indices à la minute** (DAX, FTSE, NQ, SPX, Dow, HK50, JPN225), or et devises |
| S43 | Backtest vs live: why our best backtests failed when the bots went live | WICKVIPER, 20 octobre 2026 | https://wickviper.com/en/lab/how-much-of-a-backtest-survives-live-trading/ | Page en entier | Moyenne-faible. Échecs racontés par leurs auteurs ; petits échantillons en réel |

### Extraits courts et résumés (non lus en entier)

| N° | Titre | Auteurs, année | URL | Lu | Fiabilité |
|---|---|---|---|---|---|
| E1 | Forecast Accuracy Is Not Trading Profit: Evolving Small Recurrent Networks for Stock Return Prediction | J. Chang, Z. Lyu, 2026 | https://arxiv.org/abs/2610.07825 | Résumé et introduction | Moyenne. Actions en journalier |
| E2 | The Label Horizon Paradox: Rethinking Supervision Targets in Financial Forecasting | C.-H. Song, S. Liu, L. Chen, 2026 (conférence ICML, d'après l'en-tête lu) | https://arxiv.org/abs/2602.03395 | Résumé et introduction | Moyenne |
| E3 | Stock Price Prediction Using Triple Barrier Labeling and Raw OHLCV Data: Evidence from Korean Markets | S. Kang, J.-K. Kim, 2025 | https://arxiv.org/abs/2504.02249 | Résumé et introduction | Moyenne. Actions coréennes en journalier |
| E4 | Testing Common Forex Trading Strategies: A Null Result. An empirical note | B. C. Lim, juin 2026 (4 pages) | https://papers.ssrn.com/sol3/papers.cfm?abstract_id=6871118 | Résumé seul | Moyenne. Devises |
| E5 | When to Retrain: An Empirical Study of Retraining Policies for Streaming ML Under Concept Drift, Budget, and Latency Constraints | S. Dasari, 2026 | https://arxiv.org/abs/2608.19488 | Résumé seul | Moyenne. Pas des données de marché |
| E6 | When to retrain a machine learning model | F. Regol, L. Schwinn, K. Sprague, M. Coates, T. Markovich, 2025 | https://arxiv.org/abs/2505.14903 | Résumé seul | Moyenne. Pas des données de marché |
| E7 | Are Transformers Effective for Time Series Forecasting? | A. Zeng, M. Chen, L. Zhang, Q. Xu, 2022 | https://arxiv.org/abs/2205.13504 | Résumé seul | Moyenne. Pas des données de marché à haute fréquence |
| E8 | Interpretable Hypothesis-Driven Trading: A Rigorous Walk-Forward Validation Framework for Market Microstructure Signals | G. Deep, A. Deep, W. Lamptey (Texas Tech), décembre 2025 | https://arxiv.org/abs/2512.12924 | Résumé seul | Moyenne. Actions en journalier |
| E9 | Can We Stop the Backtest Yet? Anytime-Valid Promotion Tests for Adaptive Financial Research Agents | E. Benhamou, J.-J. Ohana, B. Guez, 2026 (accepté à ICAIF 2026 d'après le texte) | https://arxiv.org/abs/2611.03384 | Résumé seul | Moyenne |
| E10 | Equity Strategy Backtesting: Luck or Edge? The MinervaScore as a Statistical Robustness Grade | M. L. Santoni, V. Jouanne, M. L. Scullin, août 2026 | https://arxiv.org/abs/2608.23808 | Résumé seul | Moyenne-faible (société qui vend le score) |
| E11 | Post-Selection Estimation of Sharpe Ratios | S. E. Pav, juin 2026 | https://arxiv.org/abs/2606.01650 | Résumé seul | Moyenne |
| E12 | Sharpe Ratio Inference after Machine Learning | S. Barendse, M. Cheng (Université d'Amsterdam), novembre 2026 | https://arxiv.org/abs/2611.29747 | Résumé seul | Moyenne |
| E13 | AlgoXpert Alpha Research Framework: A Rigorous IS–WFA–OOS Protocol for Mitigating Overfitting in Quantitative Strategies | Nguyen T. N., Nguyen B. C., Pham T. A., 2026 | https://arxiv.org/abs/2603.09219 | Résumé seul | Moyenne-faible |
| E14 | DeepLOB: Deep Convolutional Neural Networks for Limit Order Books | Z. Zhang, S. Zohren, S. Roberts, 2018 (version de 2020) | https://arxiv.org/abs/1808.03668 | Résumé seul | Moyenne. Cité seulement comme point de départ des sources S23 et S24 |
| E15 | Backtest overfitting in the machine learning era: A comparison of out-of-sample testing methods in a synthetic controlled environment | H. Arian, D. Norouzi Mobarekeh, L. Seco, Knowledge-Based Systems 305, 2024 ; et une relecture critique faite par un tiers | https://www.sciencedirect.com/science/article/abs/pii/S0950705124011110 et https://open-familyoffice.com/research/literature/backtest-overfitting-ml-era.html | Résumé de l'article ; extrait de la relecture critique | Résumé : élevée (revue). Relecture critique : faible (source de seconde main) |
| E16 | SMOTE-ENN Destroyed My NIFTY Edge: A 4-Year Walk-Forward Autopsy | S. Tiwari, DEV Community, 6 décembre 2026 | https://dev.to/shaktitiwari/smote-enn-destroyed-my-nifty-edge-a-4-year-walk-forward-autopsy-4385 | Extrait long (début de l'article) | Faible. Le titre dit « 4 ans », le texte dit 147 séances |
| E17 | Message de forum (copie d'archive) : LightGBM sur étiquettes à triple barrière, 150 actions | Auteur anonyme, 2026 | https://reddit.sentinel-team.org/posts/1um3mn2/snapshots/2026-07-03T17%3A30%3A38.65575Z | Extrait | Faible |
| E18 | Lookahead Bias: From 3 Strategies to 1 | K. Iyer, mathandmarkets.com, novembre 2025 | https://mathandmarkets.com/p/lookahead-bias-from-3-strategies | Extrait | Faible |
| E19 | Articles MQL5 n° 12373 et n° 13451 (modèles ONNX dans MQL5 ; export de classifieurs scikit-learn) | MetaQuotes | https://www.mql5.com/en/articles/12373 et https://www.mql5.com/en/articles/13451 | Extraits renvoyés par la recherche | Faible (extraits) |

| E20 | Articles MQL5 n° 14926 et n° 15013 (« Data Science and Machine Learning », parties 23 et 24) : export de LightGBM et XGBoost en ONNX, chargement dans un Expert Advisor | O. J. Msigwa, 2024 | https://www.mql5.com/en/articles/14926 et https://www.mql5.com/en/articles/15013 | Longs extraits (code d'export et de chargement, journal d'exécution) | Moyenne pour la technique |
| E21 | The graveyard: case files (dossier « backtest-coroner ») | Compte GitHub « Cezart3 », date non relevée | https://github.com/Cezart3/backtest-coroner/blob/main/skills/backtest-coroner/references/graveyard.md | Fichier en entier (14 cas courts) | Faible à moyenne-faible : cas résumés, sans données jointes |
| E22 | ONNX usage on MQL5 (message de forum) | « Sei Tetsu He », 13 janvier 2025 | https://www.mql5.com/en/forum/479516 | Message en entier, sans réponse visible | Faible (un seul cas) |
| E23 | onnxmltools, `convert/lightgbm/convert.py` | Projet onnx | https://github.com/onnx/onnxmltools/blob/main/onnxmltools/convert/lightgbm/convert.py | Extrait du code et de sa documentation | Élevée pour la technique |
| E24 | High-Frequency Financial Time Series Return Prediction Oriented Towards Transaction Costs (future CSI 300, 1 minute) | H. You, 2025 | https://doi.org/10.62517/jse.202511612 | Résumé et extraits | Très faible : chiffres qui se contredisent (voir partie 4) |
| E25 | Neural Architecture Search with Intelligent Lock-up Strategy for Sub-millisecond Futures Trading (future CSI 300, ticks) | Auteurs non relevés | https://dl.acm.org/doi/pdf/10.1145/3772900.3772960 | Extraits, tableaux 1 et 2 | Faible à moyenne |
| E26 | I Was Certain Stopping After Two Losses Would Help. 3,447 Trades Proved Me Wrong. | Blog « level62 », 25 août 2026 | https://level62.substack.com/p/i-was-certain-stopping-after-two | Long extrait | Faible : ses propres trades, non vérifiables |
| E27 | A Validated Volatility-Volume-Gap Classifier for Regime Identification in MNQ Intraday Data | M. Mesfin, mai 2026 | https://arxiv.org/abs/2605.11423 | Résumé et début de l'introduction | Moyenne |

### Contrôle des citations (22 décembre 2026)

Le texte de départ a été écrit par un premier agent, coupé avant la fin. Ce qui a été contrôlé en rouvrant les sources :

- **Chiffres principaux recherchés un par un et retrouvés dans le PDF ou la page** : S1, S2, S3, S4, S11, S12, S13, S14, S15, S16, S17, S18, S19, S24, S25, S26, S31, S33, S34, E5, E9.
- **Relus en grande partie** : S6 (parties 2 à 4) et S10 (protocole, résultats, sensibilité, conclusion).
- **Relus par le résumé ou de longs extraits** : S5, S8, S9, S32.
- **Non rouverts** : S7, S20, S22, S23, S27 à S30, S35 à S38, et les autres sources E. Leurs chiffres viennent du premier passage seulement. S21 : seuls le nombre de jeux de données et le point sur les variables inutiles ont été recontrôlés.
- **Corrigé** : (a) S10 : les « 4 cas sur 4 » et « 3 sur 4 » mélangent les deux étiquettes et les deux monnaies, ce n'est pas le seul effet de la triple barrière (2.4, H5) ; (b) S34 : le verdict qui bascule entre 2 000 et 20 000 tirages concerne l'intervalle de l'AUC, pas les filtres au hasard, qui sont au nombre de 200 (2.7, H16) ; (c) S18 : le nombre de combinaisons imprimé dans l'article (12 780) semble être une coquille (2.7) ; (d) S6 : réserves ajoutées (2.2).

---

## 2) Ce qu'on y apprend

### 2.1 Prévoir le sens sur un indice en intrajournalier : ce que trouvent les tests propres

- **Micro-future Nasdaq, barres de 5 minutes (S1).** 72 604 barres de séance, décembre 2021 à septembre 2025, 944 jours. Question posée au modèle : la clôture de séance sera-t-elle au-dessus de l'ouverture de 10 h 30 plus 10 points ? (Réponse « oui » dans 51,80 % des cas.) Marche en avant en trois plis (tests sur 2023, 2024, 2025). Réglages des arbres figés d'avance (15 feuilles au plus, 50 exemples au moins par feuille, pas de 0,05, 200 itérations). Résultats hors échantillon : arbres boostés 50,00 %, 50,45 % et 50,89 % selon le jeu de variables ; LSTM (16 unités) 50,59 %. Test par permutation (200 mélanges des étiquettes) : p = 0,135 pour la meilleure version des arbres, 0,390 pour une autre, 0,515 pour le LSTM. Aucun ne passe le seuil de 0,05. Détail utile : un modèle entraîné sur des étiquettes mélangées atteint jusqu'à 61,31 % sur un pli. Un bon pli isolé ne prouve donc rien. L'auteur estime qu'il faudrait 500 000 à 5 millions de barres pour apprendre une structure de séquence. Pas de frais dans cette étude.
- **Futures Nasdaq et S&P à la minute, grands modèles pré-entraînés (S3).** Horizons de 5, 30, 60 et 120 minutes. Entraînement 2018-2022, validation 2023-2024, test « aveugle » du 1er janvier 2025 au 11 mai 2026 (333 jours), ouvert une seule fois, puis 39 jours de plus. Cinq grands modèles de séries temporelles, plus un modèle spécialisé en bougies (Kronos). Résultat : 0 case sur 160 bat la prévision « pas de changement » ; test de Hansen p = 1,000 ; 0 sur 120 sur la période ajoutée. L'erreur des modèles vaut 1,019 à 1,145 fois celle de « pas de changement » sur les prix bruts, et jusqu'à 2,07 fois avec d'autres représentations. Une simple régression ridge (rendements des 20 dernières minutes, plus les sommes sur 5, 15 et 60 minutes) fait 0,994 à 1,002 : elle égale « pas de changement », et aucun grand modèle ne lui ajoute quoi que ce soit (0 sur 80). Ré-entraîner Kronos de zéro donne 1,10 ; l'ajuster donne 1,99, donc pire.
  - Limite dite par l'auteur : le test ne prouve pas l'absence d'avantage. La borne haute à 95 % du gain brut par trade dépasse le coût (0,85 point sur le Nasdaq) dans 60 % des cases du Nasdaq (jusqu'à 13,1 points). Il « ne peut pas exclure » un avantage utile ; il dit seulement qu'il ne l'a pas trouvé.
  - Test de puissance avec un signal caché ajouté exprès (le signe d'une minute répète le précédent avec une probabilité de 0,5 + δ). Pour δ ≤ 0,05, même un « oracle » qui connaît le signal ne le détecte pas. L'oracle le détecte au moins une fois sur deux à partir de δ = 0,1 à 0,2 (à 5 minutes) ; une ridge de 20 variables à partir de δ = 0,2 à 0,3 (à 5 minutes), jamais à 30 minutes ; les grands modèles au mieux 55 % des fois, même à δ = 0,3. Un petit avantage peut donc exister sans qu'aucun test de cette taille puisse le voir.
  - Les grands modèles donnent des avis de sens de même taille sur du bruit que sur les vraies données : la taille d'une prévision ne dit rien de sa valeur.
- **Future Nasdaq, 16 ans, laboratoire à plan déposé d'avance (S4).** Données à la minute de septembre 2016 à septembre 2026, plus les transactions au tick sur 498 jours. Partie I : un filtre LightGBM sur une configuration de retour dans la zone de valeur (19 210 occasions, 7,7 par jour). Aucun des trois jalons ne bat la référence (détails en 2.3). Partie II : 24 familles d'hypothèses, 5 013 tests consignés, 480 181 règles générées. Le meilleur t réel (4,18) ne se distingue pas du meilleur t de 700 mondes placebo (médiane 4,01 ; p corrigé 0,31). La seule stratégie qui avait passé la validation (+12,1 points nets par trade) rend −2,59 points en confirmation, avec un IC de −15,77 à +12,13.
- **Micro-future Nasdaq, 14 familles de signaux de momentum sur bougies de 5 minutes (S2).** 947 jours, frais de 2,0 points l'aller-retour, entrée à l'ouverture de la barre suivante. Cinq critères à passer ensemble (t d'au moins 2 sur les gains nets hors échantillon, au moins 30 trades par pli, gain net positif, même sens sur les trois années de test, test par permutation). Aucune famille ne passe. Onze échouent parce que leur gain brut maximal (0,07 à 1,50 point par trade) est sous les frais. L'auteur en tire un « plafond » : sur des barres de 5 minutes, le gain brut d'un signal visible de tous se situe vers 1 à 2 points.
  - Deux « témoins positifs » passent : ils utilisent une classification de régime (mélange de gaussiennes) et tiennent la position 60 à 75 minutes. Hors échantillon : t = 3,11 (196 trades, +11,82 points nets) et t = 4,30 (247 trades, +4,09 points nets, win rate 61,54 %). L'auteur donne lui-même les réserves : au moins 53 combinaisons de réglages essayées avant de figer le premier, un pli contaminé, pas de comparaison pli par pli avec « toujours acheter ».
- **CFD US100, US500 et or, minute, 37 variables (S41).** Décision toutes les 30 minutes en séance américaine ; entrée à l'ouverture de la minute suivante ; sortie quand la prévision change de signe, à un stop de 0,5 ATR ou en fin de séance. LightGBM (régression et classification qui doivent être d'accord), réglages figés, ré-entraînement chaque année sur tout le passé, un jour de trou, test 2015-2020. Frais mesurés sur le compte, puis multipliés par 1,5 pour décider.

| Modèle | Trades | Brut (pb) | Net, frais mesurés (pb) | Net, frais prudents (pb) | t | Années positives | Win rate |
|---|---|---|---|---|---|---|---|
| US100, réglage A (test principal) | 1 975 | +1,89 | +0,81 | +0,26 | 0,16 | 3 sur 6 | 46 % |
| US100, réglage B | 2 299 | +2,14 | +1,06 | +0,52 | 0,38 | 3 sur 6 | 49 % |
| US100, modèle linéaire | 2 146 | +0,83 | −0,26 | −0,80 | −0,52 | 3 sur 6 | 47 % |
| US500, réglage A | 1 779 | −1,21 | −2,80 | −3,60 | −2,40 | 1 sur 6 | 43 % |

  « Être acheteur pendant la séance », sans modèle, gagne +0,93 pb par trade aux frais mesurés : autant que le modèle. Un choix de trades au hasard fait aussi bien (p = 0,22). Le test ne pouvait voir qu'un avantage d'au moins 4,5 pb sur US100 : là, « échec » veut dire « non prouvé ». Le déséquilibre du carnet et l'écart future-CFD n'ont rien apporté.
- **Dix marchés dont sept CFD d'indices, minute, 98 variables (S42).** Ridge et petit XGBoost (profondeur 2, 150 arbres), 79 combinaisons marché × heure × horizon (60 minutes ou clôture), test 2018-2022. Corrélation de rang hors échantillon : +0,0037 et +0,0064 (marché rendu aléatoire : −0,0050 et −0,0070). Il y a donc une structure réelle mais minuscule. Règle tirée des prévisions : −1,37 et −1,64 pb net par trade. Meilleures cases : dernière heure de la séance américaine (SPX +0,082, NQ +0,066), seulement +0,8 à +2,2 pb net, t sous 1,3.
- **Future CSI 300 au tick (E25, extraits).** Sept réseaux, dont un TCN : 51,3 à 53,5 % de bonnes directions (TCN 52,5 %, LSTM 52,8 %, Transformer 53,2 %). C'est la seule mesure d'un TCN trouvée sur un future d'indice ; elle ne le met pas devant.
- **Devises, 5 minutes (E4, résumé seul).** Aucune avance sur une référence naïve après frais et après correction du nombre d'essais. Selon l'auteur, la prévision de la volatilité est déjà presque entièrement captée par un modèle simple (HAR), et l'avantage restant est probablement dans le carnet d'ordres, que les barres d'un particulier ne montrent pas.
- **En journalier, même constat.** Sur le S&P 500 de 2006 à 2025, la prévision « demain = aujourd'hui » a une erreur de 53,16, contre 54,63 à 55,19 pour cinq régressions linéaires ; le meilleur LSTM est environ 0,90 point au-dessus de la référence naïve, donc moins bon (S26). Sur des futures en journalier, les Transformers génériques et les modèles à espace d'état font moins bien qu'un AR(1) (S30).

### 2.2 Le méta-étiquetage : ce que les tests donnent vraiment

Le principe (S7, S9) : on garde un signal de base qui donne le sens ; un second modèle apprend, sur les trades passés du signal, lesquels ont gagné ; il sert à sauter les trades douteux ou à régler la taille. « Si l'algorithme est mauvais, le méta-étiquetage ne ferait probablement que réduire les pertes » (S7).

| Source | Marché, unité de temps | Signal de base | AUC hors échantillon du filtre | Effet mesuré du filtre |
|---|---|---|---|---|
| S7 | Future S&P, barres « dollar », 2011-2019 | Bollinger à 1,5 écart-type, puis croisement de moyennes 20/50 | non donnée | Hors échantillon : précision de 0,17 à 0,20 (Bollinger) et de 0,48 à 0,54 (moyennes). Pas de frais, pas de test de significativité |
| S5 | 5 futures chinois dont un future d'indice (IC), 15 minutes | Croisement de moyennes mobiles | 0,48 à 0,52 pour tous les modèles | Le filtre garde 1,44 à 6,76 % des occasions (par exemple 23 sur 340 sur le future d'indice). Écart de rendement/perte maximale contre le signal brut : −0,122 ; −0,453 ; +1,620 ; +0,786 ; −0,505. Aucun IC n'exclut zéro. Deux contrats changent de signe avec une autre graine |
| S6 | Future de l'indice brésilien, 5 minutes | Cassure de sommets et de creux, 2 774 trades | 0,535 en moyenne sur 6 fenêtres (de 0,485 à 0,578) | Trades de 833 à 531 (−36,3 %) ; win rate de 68,55 % à 70,43 % ; rapport gain/perte de 1,95 à 2,42 ; gain total de 87 110 à 54 681 points (−37,2 %) ; perte maximale de 3 215 à 1 520 points. Pas de frais |
| S8 | 11 futures (4 d'indices actions), journalier | Signal directionnel | Ensemble : 0,509 (IC 0,454 à 0,567) | Le filtre fait tomber le Sharpe de 4,62 à 0,74 et aggrave la perte maximale de −2,33 % à −9,25 % |
| S33 | Trois signaux (cassure de canal, Bollinger + RSI, croisement de moyennes) ; instruments non donnés | — | 0,52 ; 0,52 ; 0,50 | Sur la période gardée de côté : +0,067 R, +0,035 R, +0,042 R par trade, mais chaque IC à 95 % contient zéro. Le filtre bat 99,6 %, 81,6 % et 94,8 % des filtres tirés au hasard |
| S34 | CFD d'indices (SP500, NAS100, US30, DAX40), 2021-2026 | Stratégie à règles, 653 trades | 0,564 (IC 0,498 à 0,630) : échec au critère fixé d'avance | Garder les trades de probabilité ≥ 0,50 améliore le rapport rendement/perte maximale (1,68 → 2,15 et 3,24 → 4,15), mais sauter au hasard la même part (35 %) fait aussi bien dans les deux moitiés 12 % du temps |
| S31 | Un instrument non nommé | Stratégie à règles | 0,49 à 0,51 pour toutes les variantes | Aucun |
| S35 | Cryptomonnaies | Signaux divers | 0,58 | +9 pp de précision dans le quart supérieur ; aucun avantage comme générateur d'entrées seul. Pas de tailles d'échantillon |

Réserves sur S6, vues à la relecture (lecture faite ici) : le signal de base gagne 69 % du temps avec un rapport objectif/stop de 1 pour 1, sans frais ni glissement ; il reste gagnant en moyenne même sur des marchés fabriqués par tirage de blocs (77 299 points en moyenne) ; le nombre de trades n'est pas le même d'une partie à l'autre (2 774 puis 2 903) ; et la dernière fenêtre va jusqu'à septembre 2026 alors que les données s'arrêtent en mai 2026. Une entrée supposée au prix exact de la cassure peut expliquer une partie du gain (l'auteur prévient lui-même que cela surestime le résultat). Ne retenir de S6 que la **comparaison** avant/après filtre. Le modèle était aussi entraîné avec un poids de classes, d'où un seuil de 0,4804 : ses sorties ne sont pas des probabilités honnêtes (S37).

Ce qu'il faut en retenir :

- **Un filtre multiplie un avantage, il n'en crée pas** (S31). Appliqué à une stratégie d'espérance proche de zéro, le meilleur filtre possible donne une stratégie d'espérance proche de zéro avec moins de trades. La bonne réaction à une AUC de 0,50 n'est pas « essayer un meilleur modèle », c'est retourner au signal de base (S31).
- **Les AUC réelles sont petites.** Sur des indices et des futures en intrajournalier : 0,48 à 0,58. Fait du projet : l'ancien robot EURUSD avait obtenu 0,52 à 0,54 avec un gradient boosting et une régression logistique sur 26 indicateurs (`README.md`). C'est le même ordre de grandeur.
- **Le win rate bouge peu, le nombre de trades beaucoup** (S5, S6). Dans S6, +1,88 pp de win rate coûte 36 % des trades et 37 % du gain total ; en échange, la perte maximale est divisée par deux.
- **Le win rate peut baisser quand le résultat monte.** Avec des étiquettes qui tiennent compte du stop et de l'objectif (devises, journalier), le win rate passe de 51,4 % à 48,9 % pendant que l'espérance passe de 0,18 R à 0,41 R (S27 ; fiabilité faible, pas de frais trouvés).
- **Le filtre peut se tromper de régime.** Dans S8, les signaux d'achat gagnaient 75 % du temps pendant l'entraînement et 31 % pendant le test ; les ventes passaient de 28 % à 81 %. Le filtre, entraîné sur l'ancien régime, a retiré les trades qui gagnaient.
- **Le méta-modèle doit savoir quelque chose que le modèle de base ne sait pas** (S32). Un méta-modèle entraîné sur les mêmes données qu'un modèle de base lui-même appris donne un Sharpe moyen plus bas qu'un seul modèle de bout en bout (« on ne presse pas deux fois la même orange ») ; un autre utilisateur a vu ses résultats nettement empirer. Conseils donnés dans le fil par un auteur de S9 : un type de modèle différent, des variables de régime en plus, des jeux d'entraînement séparés pour les deux modèles, accepter moins de rappel pour plus de précision, calibrer, régler le seuil à partir du gain moyen et de la perte moyenne.
- **Autres retours.** LightGBM sur étiquettes à triple barrière, 150 actions en journalier : 50,5 % hors échantillon contre 70 % sur l'entraînement (E17). Actions coréennes en journalier : un LSTM sur les bougies brutes fait à peu près comme XGBoost sur des indicateurs (E3).

### 2.3 La probabilité naïve `1 / (1 + rr)` : la référence à battre (S4)

- Pour un prix qui bouge au hasard, sans frais et sans limite de temps, la chance de toucher l'objectif avant le stop vaut `1 / (1 + rr)`, où `rr` = distance de l'objectif / distance du stop. Avec `rr` = 2, cela fait 33 %. Tout modèle qui « prévoit » cette chance sans rien savoir de plus ne fait que retrouver la géométrie du trade.
- Jalon 1a : LightGBM (contraintes monotones sur six variables, pas de 0,03, 7 ou 15 feuilles, 20, 50 ou 100 exemples par feuille), décision si l'espérance dépasse 0,1 R, marche en avant sur cinq fenêtres de six mois avec un jour d'embargo. Résultat : 591 trades, R moyen 0,009 (IC −0,114 à 0,135), facteur de profit 0,96. Score de Brier du modèle 0,1820 ; score de la formule naïve 0,1820. AUC du modèle 0,7555 ; AUC de la formule 0,7569.
- Jalon 1b (avec les données au tick) : la formule naïve bat les deux modèles dans les cinq fenêtres.
- La formule brute est un peu trop optimiste : elle annonce 0,378 en moyenne quand la réalité est 0,338. Une correction à deux paramètres (une régression logistique sur la formule) fait passer le score de 0,1820 à 0,1801.
- Jalon 1c : on fait partir les arbres de cette formule corrigée (les arbres n'apprennent que l'écart). Écart de Brier entre le modèle et la formule corrigée : −0,0007 (IC −0,0023 à +0,0010) : échec. 326 trades, R moyen −0,122 (IC −0,267 à +0,024). Les décisions ne sont pas stables : entre deux graines, la part commune des trades pris (indice de Jaccard) n'est que de 0,408.
- Défaut de la formule, dit par l'auteur : elle suppose qu'on attend sans limite de temps. Avec une limite de temps, il faut une formule « à horizon fini ».
- Leçon générale : **quand `rr` change d'une occasion à l'autre, une AUC de 0,75 peut venir entièrement de la géométrie.** Il faut toujours afficher, à côté du modèle, le score de la formule naïve et celui de la formule corrigée.
- LightGBM permet ce départ : `init_score` est « la prévision de base à partir de laquelle LightGBM va booster » (S37).

### 2.4 L'étiquette : ce qu'on apprend au modèle

- **Sortie à la limite de temps (S4).** 8,1 % des occasions finissent à la limite de temps. Les compter −1 R (comme un stop) est faux : elles valent en moyenne +0,605 R. Le biais est de 0,13 R par trade, et il pénalise surtout les trades à stop large. Une fois l'étiquette corrigée : espérance brute −0,017 R (IC −0,049 à +0,015), nette −0,093 R (IC −0,126 à −0,061). La configuration n'était donc pas « sous le hasard » : elle était au niveau du hasard, et ce sont les frais (0,75 point divisé par le stop) qui la rendent perdante.
- **Règle d'exécution dans le test (S4).** L'objectif demandait que le prix le dépasse d'un tick ; le stop était servi dès qu'il était touché. Cela crée une bande d'un tick où les deux sens perdent. Ce genre de convention doit être écrit et testé dans les deux sens.
- **Test « contre le hasard » sans paramètre (S4).** Si le prix n'a aucune tendance prévisible, alors pour n'importe quelle règle de sortie bornée dans le temps (stop, objectif, limite de temps), le gain brut moyen vaut zéro, quels que soient la géométrie, l'horizon et la volatilité, à condition de compter chaque sortie à son vrai prix. Le test devient : mesurer le gain brut moyen par occasion et le comparer à zéro, avec un IC par blocs de jours. Prix à payer : une variance plus grande (écart-type par occasion de 1,60 contre environ 1,2 avec l'ancienne mesure, donc des IC 30 % plus larges). Pour une stratégie qui trade toujours dans le même sens, la référence n'est pas zéro : c'est la dérive du marché pendant la durée du trade, estimée sur le passé seulement (dans S4 : une moyenne sur 252 séances, connue avant l'événement).
- **Test du « mur » (S4).** `g = fréquence observée de l'objectif − moyenne de 1 / (1 + rr)`. Si g est négatif ou nul, aucun modèle ne peut rendre gagnante cette paire stop/objectif : un filtre ne peut que choisir parmi des occasions dont la moyenne est déjà sous la ligne. Ce test a le défaut dit plus haut (il suppose qu'il n'y a pas de limite de temps) ; le test sans paramètre le remplace. Une formule « à horizon fini » est possible, mais elle dépend de la volatilité supposée : 10 % d'erreur sur la volatilité déplace g d'environ 0,005.
- **Test du miroir (S4).** Pour chaque occasion, on calcule aussi le trade inverse (sens opposé, mêmes distances). Dérive = (espérance du trade − espérance du miroir) / 2. Effet symétrique, propre à la position des barrières = (espérance du trade + espérance du miroir) / 2. Cela sépare « le prix allait dans ce sens » de « la barrière la plus proche est touchée plus souvent que prévu ». Exemple de S4 : trade +0,0381 R, miroir −0,0238 R, donc dérive +0,031 R et effet symétrique +0,007 R.
- **Unité de mesure (S4).** Le verdict peut changer selon l'unité. En R (chaque occasion pèse 1 / stop, ce qui suppose un risque constant par trade), le gain moyen vaut +0,003 avec un IC qui contient zéro ; en dollars à taille fixe, +30 par trade avec un IC qui exclut zéro. Il faut fixer l'unité avant le test, en accord avec la façon dont le bot règle sa taille.
- **Profondeur de l'excursion (S4 ; mesure faite après coup, non déposée d'avance).** L'espérance brute monte avec la profondeur du mouvement qui précède le retour. Du cinquième le moins profond au plus profond : −0,070 R ; −0,013 R ; +0,003 R ; +0,001 R ; +0,024 R (de −0,91 à +2,05 points). L'auteur précise que c'est une hypothèse à déposer, pas un résultat.
- **Triple barrière contre « prochaine bougie » (S10, cryptomonnaies).** Avec l'étiquette « sens de la prochaine barre », tous les modèles restent vers 50 % ; le meilleur atteint 54,94 % sans être rentable ; 29 expériences positives sur 210 ; un cas à 58,8 % de réussite reste perdant à cause des frais (0,1 % à l'ouverture et à la fermeture). Avec la triple barrière (limite de 24 périodes, barrières symétriques), un filtre d'événements CUSUM et un réseau ResNet-LSTM : le filtre CUSUM à 2 % est positif dans les 4 configurations (deux monnaies × deux étiquettes) et celui à 3 % dans 3 sur 4 ; Sharpe jusqu'à 2,0 dans la grille de sensibilité sur l'Ether. L'échelle n'est pas celle d'un scalp : barrières de 2,5 à 5 %, quelques barres par jour, frais de 0,1 % par côté. Les seuils de décision étaient fixés d'avance : achat si la probabilité dépasse 60 %, vente si elle est sous 40 %.
  - Les barrières réglées sur la volatilité n'ont pas amélioré les résultats et ont dégradé ceux du filtre CUSUM (S10).
  - Lecture faite ici : la grille de sensibilité est jugée sur la période de test elle-même, et les auteurs disent que le choix des réglages est « critique ». Ces résultats positifs sont donc à prendre avec prudence.
- **Filtre d'événements CUSUM (S7).** On cumule les écarts du rendement à sa valeur attendue : `S+(t) = max(0, S+(t−1) + y(t) − E[y(t)])`, `S−(t) = min(0, S−(t−1) + y(t) − E[y(t)])`. Un événement est déclenché quand `max(S+, −S−)` dépasse un seuil (dans S7 : la volatilité du moment). Avantages donnés : on n'étudie que les moments où il se passe quelque chose, et on évite les déclenchements à répétition quand le prix oscille autour d'un seuil.
- **Séparer le signal de la sortie (S31).** Étiqueter un trade par son résultat final mélange la qualité de l'entrée et la gestion de la sortie : un trade parti dans le bon sens puis sorti par un stop mal placé est compté perdant. L'auteur propose d'étiqueter sur la meilleure avancée du trade (excursion favorable maximale). Il ne l'a pas fait et dit qu'il aurait dû commencer par là.
- **Horizon de l'étiquette (E2, résumé et introduction).** L'horizon d'étiquette qui entraîne le mieux n'est souvent pas l'horizon sur lequel on est jugé.
- **Étiquettes qui se chevauchent (S8, S14).** Des trades ouverts en même temps ne sont pas des observations indépendantes. Dans S8, l'« unicité » moyenne d'un événement est de 0,018 : 4 968 événements ne valent qu'environ 90 observations indépendantes. S8 et S33 pondèrent chaque exemple par son unicité.
- **Étiquette trop rare (S1).** Une cible qui n'arrive que dans 6,95 % des cas a été écartée : trop déséquilibrée pour apprendre.
- Fait du projet : la fiche de l'étape 4 demande déjà « le résultat réel du trade avec son stop, son objectif et ses frais, pas la simple direction de la prochaine bougie ». Les sources vont dans ce sens.

### 2.5 Quelle famille de modèles ?

| Source | Données | Modèles comparés | Résultat |
|---|---|---|---|
| S1 | Micro-future Nasdaq, 5 minutes | Arbres boostés, LSTM | 50,00 à 50,89 % contre 50,59 % : aucun ne bat le hasard |
| S3 | Futures Nasdaq et S&P, 1 minute | 5 grands modèles pré-entraînés, Kronos, ridge, « pas de changement » | 0 sur 160 ; ridge = « pas de changement » |
| S6 | Future indice brésilien, 5 minutes | XGBoost, régression logistique | AUC 0,535 contre 0,536 ; test apparié p = 0,96. AUC d'entraînement 0,654 contre 0,547 en test |
| S8 | 11 futures, journalier | Logistique, XGBoost, GRU avec attention, petit réseau simple | Validation / test : 0,545 / 0,482 ; 0,503 / 0,564 ; 0,603 / 0,489 ; 0,576 / 0,486. Le classement s'inverse entre validation et test. Un réseau simple de 2 977 paramètres égale le GRU de 21 281 paramètres à 0,003 près |
| S11 | Bitcoin, 1 heure, frais de 10 pb | XGBoost, LSTM, iTransformer | Rendement annuel 65,40 %, 49,41 %, 34,87 % ; les écarts ne sont pas significatifs (XGBoost moins LSTM : 0,13 pb par heure, IC −0,19 à 0,46). Aucun ne bat « acheter et garder » après correction |
| S34 | CFD d'indices | Réseau simple, forêt aléatoire, gradient boosting, logistique | AUC 0,564 ; 0,518 ; 0,523 ; 0,540. Avec d'autres graines, le réseau tombe à 0,529 (IC 0,464 à 0,594) |
| S10 | Bitcoin et Ether, barres construites au tick | ResNet-LSTM, Transformers (dont Autoformer, FEDformer), XGBoost | ResNet-LSTM en tête avec la triple barrière ; les Transformers ne le battent pas ; XGBoost mauvais avec la triple barrière |
| S29 | 1 290 actions américaines, pas de 10 minutes | Réseau à états d'écho, linéaire, ridge, forêt aléatoire | Le réseau à états d'écho réduit l'erreur jusqu'à 0,87 % ; la forêt aléatoire fait pire que le linéaire. Après frais, un portefeuille à poids égaux peut battre tous les portefeuilles fondés sur les prévisions |
| S30 | Futures, journalier, 2010-2025 | 16 architectures profondes | Transformers génériques et modèles à espace d'état sous un AR(1). Meilleurs Sharpe : 2,40 ; 2,29 ; 1,79. Écarts souvent non significatifs dans un même groupe |
| S26 | S&P 500, journalier | Régressions linéaires, RNN, LSTM | « Demain = aujourd'hui » bat tout le monde |
| E7 | Séries temporelles générales | Transformers, modèle linéaire à une couche | Le modèle linéaire bat les Transformers sur les neuf jeux de données (résumé seul) |
| E1 | Actions de taille moyenne, journalier | Petits réseaux récurrents de 66 poids, Transformers jusqu'à 817 153 paramètres | Les petits réseaux sont classés premiers ; le deuxième modèle le plus précis perd de l'argent après frais |

Ce qu'il faut en retenir :

- **Sur des tableaux de variables, les arbres boostés restent une valeur sûre.** Sur 45 jeux de données d'environ 10 000 lignes, ils restent devant les réseaux de neurones quel que soit le budget de réglage ; les réseaux simples supportent mal les variables inutiles, alors que les arbres perdent très peu quand on retire jusqu'à la moitié des variables (S21). Sur 176 jeux de données, le débat « réseaux contre arbres » est jugé exagéré : souvent l'écart est négligeable, ou un léger réglage des arbres compte davantage ; les arbres sont nettement meilleurs quand les variables ont des queues épaisses ; CatBoost et TabPFN sont les meilleurs en moyenne (S22). Ce ne sont pas des données de marché.
- **Sur les marchés, la différence entre familles est plus petite que le bruit** (S1, S6, S8, S11, S34). La leçon de S8 : avec environ 90 observations indépendantes, les outils de choix de modèle ne sont pas fiables ; la moyenne simple de plusieurs modèles est le choix qui suppose le moins.
- **Les modèles profonds tiennent mal sur de nouvelles données.** Sur le carnet d'ordres d'actions, 15 modèles profonds chutent tous : 48 à 61 % de F1 sur des données récentes contre plus de 88 % annoncés ; le meilleur perd environ 19,6 points ; les modèles ont divergé dans environ la moitié des recherches de réglages (S24). Un fort pouvoir de prévision ne donne pas forcément un signal exploitable : quand on monte le seuil de probabilité, la mesure de classification monte, mais la chance de réussir une transaction complète baisse (S23).
- **Précision et profit ne se classent pas pareil.** Sur un carnet d'ordres de cryptomonnaies, LightGBM gagne les six comparaisons de prévision ; à 3 pb de frais, la meilleure méthode active change dans quatre cas sur six ; les trois estimations positives ont un IC qui contient zéro ; lisser et seuiller réduit la rotation de LightGBM sans rendre son score positif après frais (S25). Voir aussi E1.
- **Graines et répétitions.** Garder le meilleur de plusieurs entraînements gonfle les résultats de 1 à 3 points ; il faut donner la moyenne et l'écart-type sur 30 répétitions (S26). Dans S8, la graine retenue en validation donnait 0,603 ; la moyenne de 30 graines en test est 0,480 (écart-type 0,022).
- **Importance des variables.** Dans S1, la variable la plus importante change à chaque pli (rapport d'ATR, puis rendement sur 6 barres, puis sur 10 barres) : c'est un signe de bruit. Dans S8, les variables liées au sens du trade changent de signe entre validation et test.

### 2.6 Valider sans fuite : purge, embargo, marche en avant

- **Expérience sur du bruit pur (S15).** Série de 3 000 points, étiquette = rendement des 20 périodes suivantes, modèle du plus proche voisin. Il n'y a rien à prévoir, la bonne réponse est 0. Corrélation annoncée selon la méthode :

| Méthode de validation | Corrélation annoncée (vraie valeur : 0) |
|---|---|
| 5 plis mélangés | +0,318 ± 0,012 |
| 5 plis contigus, sans trou | +0,004 |
| 5 plis purgés (trou = horizon) | +0,000 |
| Marche en avant (trou = horizon) | +0,017 ± 0,015 |
| Dernier cinquième gardé de côté (trou = horizon) | +0,044 ± 0,028 |

  Avec un rayon d'exclusion croissant autour de chaque point de test : 0 → +0,340 ; 2 → +0,134 ; 4 → +0,071 ; 6 → +0,040 ; 8 → +0,023 ; 10 → +0,012 ; 12 → +0,004 ; 16 et plus → environ 0.
- **Règles pratiques de S15.** Trou = `H + c × τ`, avec H l'horizon de l'étiquette, τ la mémoire des variables (la plus longue fenêtre de calcul) et c entre 2 et 3. Si l'on peut croire que le marché ne change pas : plis purgés ou CPCV, en vérifiant que la part perdue par les trous reste petite. Si l'on veut annoncer une performance réelle : marche en avant à fenêtre croissante, avec la courbe pli par pli. Le réglage des paramètres se fait à l'intérieur ; le dernier segment n'est jamais touché. Le gagnant de N essais doit être dégonflé (voir 2.7). Les plis mélangés sont inutilisables. Et : « devant un test trop beau, le premier suspect est toujours une petite fuite, jamais un vrai avantage ».
- **Fuites discrètes (S14).** La normalisation apprise sur tout l'échantillon et les étiquettes qui se chevauchent sont deux fuites courantes. S14 demande un protocole où les paramètres sont fixés à l'aveugle.
- **Vérifier la chaîne avec une variable « canari » (S34, S31, S3).** On ajoute exprès une variable fabriquée avec le futur. Si la chaîne fonctionne, le modèle doit la trouver tout de suite (S34 : AUC 0,609 avec le canari, 0,680 avec le canari seul ; S31 : trouvé « immédiatement »). À l'inverse, avec des étiquettes mélangées, l'AUC doit retomber à 0,50 (S34 : 0,504).
- **Erreur de regard vers l'avant, en chiffres (E18).** Une stratégie optimisée par apprentissage annonçait +6 387 419 % ; après correction de la fuite : −27,97 %.
- **CPCV contre marche en avant (E15).** Un article publié conclut que la CPCV est nettement supérieure (PBO plus bas, meilleur DSR) et que la marche en avant est la plus faible. Une relecture critique faite par un tiers nuance : PBO médian d'environ 0,38 pour la CPCV contre 0,44 à 0,45 pour les autres, taille d'effet très petite (0,01), pas de différence avec les plis purgés sur le DSR, données entièrement simulées, et la CPCV fait la moyenne de plusieurs chemins alors que la marche en avant a moins de données de test. Les deux lectures sont partielles (résumé et extrait) : à ne pas trancher ici.
- **Un protocole en trois étages (E13, résumé seul).** Sur un cas USDJPY en 5 minutes : (1) dans l'échantillon, chercher des plateaux de réglages plutôt qu'un pic ; (2) marche en avant avec trous de purge, règle de majorité des fenêtres et veto en cas de fenêtre catastrophique ; (3) période finale avec paramètres verrouillés. Le classement des variantes s'inverse quand on passe de l'objectif « Sharpe » à l'objectif « perte maximale ».

### 2.7 Compter les essais : DSR, PBO, témoins

- **Un test sans le nombre d'essais ne vaut rien (S17).** Le meilleur Sharpe attendu sous le pur hasard monte avec le nombre d'essais indépendants et avec la dispersion entre essais. Le DSR est la probabilité que le vrai Sharpe soit positif, calculée avec un seuil de rejet égal à ce « meilleur Sharpe attendu par hasard », et en tenant compte de la longueur de l'échantillon, de l'asymétrie et des queues épaisses. Exemple de l'article : un Sharpe annualisé de 2,5 sur 5 ans en journalier n'est pas significatif à 95 % une fois les essais comptés (environ 90 %) ; il l'aurait été avec seulement 46 essais indépendants. Une période gardée de côté ne protège plus quand on la regarde plusieurs fois : 20 regards à 95 % suffisent pour attendre un faux positif.
- **PBO par le calcul CSCV (S18).** On range dans un tableau les gains de chaque essai (une colonne par essai, une ligne par période). On coupe les lignes en S blocs. Pour chaque façon de choisir la moitié des blocs comme « entraînement » (avec S = 16 : 12 780 façons d'après l'article ; le calcul fait ici donne 12 870, sans conséquence), on prend l'essai qui gagne à l'entraînement et on regarde son rang sur l'autre moitié. Le PBO est la part des cas où ce gagnant finit sous la médiane. Seuil habituel proposé : rejeter si le PBO dépasse 0,05. Exemples de l'article : 74 % (sur-optimisé) et 0,04 %. Limites dites par les auteurs : il faut **tous** les essais (en cacher fait sous-estimer le risque) ; le PBO ne dit rien sur la justesse du test lui-même (frais faux, fuite) ; il faut beaucoup plus de 10 essais ; l'échantillon doit faire le double de celui qui sert à choisir.
- **Combien d'essais « valent » vraiment ?** 100 candidats générés par une IA ne valent que 6 à 8 séries de gains réellement indépendantes (S16). 53 tests très liés entre eux valent environ 16 essais (S4). 400 réglages d'un même modèle valent 1,73 essai (S14). Le nombre brut d'essais surestime donc la correction ; le nombre « effectif » la donne mieux.
- **Faux positifs selon le nombre d'essais, sur du bruit (S14, 2 520 points).**

| Nombre d'essais | Force apparente du meilleur (dans l'échantillon) | Le meilleur paraît significatif |
|---|---|---|
| 1 | 0,81 | 5,3 % des cas |
| 10 | 1,90 | 40,2 % |
| 50 | 2,52 | 92,3 % |
| 100 | 2,79 | 99,9 % |
| 1 000 | 3,48 | 100 % |

  La même mesure en marche en avant reste à environ 0,80 : elle ne se laisse pas gonfler. Les signaux à seuil (on trade ou non) ont une multiplicité effective plus forte que les scores bruts (S14).
- **Mettre la barre dans la boucle de recherche (S16).** Barre `B = racine(max(V, V_plancher)) × K(N)`, où V est la dispersion des scores des essais, N leur nombre, et `K(N) = (1 − γ) × Φ⁻¹(1 − 1/N) + γ × Φ⁻¹(1 − 1/(N × e))` (Φ⁻¹ : fonction inverse de la loi normale ; γ : constante d'Euler-Mascheroni). Piège : des essais médiocres presque identiques font baisser V, donc la barre (« dilution de variance »). Défenses : un plancher de variance fixé d'avance, une barre qui ne redescend jamais, le rejet des doublons. Résultat : sur 37 recherches avec barrière, 36 concluent « aucune découverte certifiable » ; les 16 recherches sans barrière annoncent toutes une stratégie.
- **Règles placebo (S4).** 1 266 règles sans aucun sens (phases de la lune, heures tirées au hasard) passent par la même chaîne. Tant que des placebos passent les critères, les critères sont trop faibles. Avec le premier critère, des placebos passaient « tout » ; après correction : 0 placebo sur 300.
- **Filtres au hasard (S33, S34, S41).** Pour juger un filtre, on tire des filtres au hasard qui gardent la même part des trades et on regarde où se place le vrai filtre (2 000 tirages dans S33, 999 dans S41, 200 seulement dans S34). À part : dans S34, l'intervalle de confiance de l'AUC passait au-dessus de 0,50 avec 2 000 tirages de bootstrap (0,501) et en dessous avec 20 000 (0,498) : le verdict tenait au bruit du calcul.
- **Regarder en continu (E9, résumé seul).** Tester à répétition sans correction fait franchir le seuil dans 94,5 % des cas où il n'y a rien, contre 0,0 % avec un protocole fait pour cela.
- **Dégonfler le gagnant (E11, résumé seul ; S4).** Pour estimer le vrai Sharpe du meilleur d'une sélection, un rétrécissement de type James-Stein donne les meilleurs résultats en simulation (E11). Dans S4, les effets trouvés en fouillant se réduisent à 0,35 à 0,7 fois leur taille dès qu'ils sortent de l'échantillon où ils ont été choisis ; les vraies régularités restent entre 0,8 et 1,2. Dans S33, l'effet sur la période gardée de côté fait à peu près la moitié de l'effet en développement.
- **Un score tout-en-un ne remplace pas le jugement (E10, résumé seul).** Un score qui combine DSR, PBO, test de supériorité, durée minimale de suivi et stabilité par régime sépare très bien le vrai du faux sur des marchés simulés (0,989), mais ne montre aucun lien avec la suite sur de vraies données non vues (corrélation 0,013 ; p = 0,40), et reste proche du DSR seul.
- **Incertitude du Sharpe après apprentissage (E12, résumé seul).** L'erreur d'estimation du signal lui-même compte dans l'incertitude du Sharpe ; les intervalles corrigés peuvent différer nettement des intervalles habituels.

### 2.8 Calibrer les probabilités

- **Ce que les modèles font aux probabilités (S19).** Les méthodes à marge maximale (dont les arbres boostés testés dans cet article) repoussent les probabilités loin de 0 et de 1 ; les réseaux de neurones, les arbres en sac et la régression logistique sont déjà bien calibrés. Protocole de l'article : modèle entraîné sur 4 000 cas, calibré sur 1 000 autres.
- **Sigmoïde (Platt) ou isotonique ? (S19, S36)** Avec moins d'environ 200 à 1 000 exemples de calibration, la sigmoïde bat l'isotonique pour les neuf méthodes ; à partir d'environ 1 000, l'isotonique fait aussi bien ou mieux (S19). La documentation de scikit-learn dit la même chose : l'isotonique « n'est pas recommandée quand le nombre d'exemples de calibration est trop faible (bien moins de 1 000), car elle a alors tendance à sur-apprendre » (S36). Pour un modèle déjà bien calibré, calibrer n'apporte rien et peut dégrader quand l'échantillon est petit (S19).
- **Cas réel (S4).** Calibration isotonique sur 93 à 112 points par pli : le score de Brier passe de 0,1844 à 0,1913 et de 0,1803 à 0,1881. La calibration a abîmé le modèle (elle a doublé sa variance).
- **Données de calibration (S36).** Elles doivent être distinctes de celles qui ont servi à entraîner. Avec `ensemble=True`, scikit-learn fait la moyenne de plusieurs couples (modèle, calibrateur). La sigmoïde peut convenir mieux aux modèles très mal calibrés sur des données très déséquilibrées.
- **Ré-équilibrer les classes abîme les probabilités (S37, E16).** LightGBM prévient pour `is_unbalance` et `scale_pos_weight` : cela peut améliorer la mesure globale du modèle, mais donne « de mauvaises estimations des probabilités de chaque classe » ; même avertissement pour `class_weight`. Retour de praticien sur l'indice indien NIFTY à la minute, 147 séances, frais compris (E16, fiabilité faible) : XGBoost simple AUC 0,537 et gain net positif par trade ; avec SMOTE-ENN, AUC 0,516 et −0,47 % à −3,17 % par trade ; un empilement de trois modèles : AUC 0,464 ; score de Brier de 0,091 à 0,104 ; pente de calibration de 0,88 à 0,41 ; une règle de cinq lignes bat toutes les variantes d'IA.
- **Calibration et méta-étiquetage (S9, données simulées).** Après calibration isotonique, pour la règle « tout ou rien » : Sharpe +25,90 %, perte maximale −25,21 %. Le nombre de sorties au-dessus de 0,5 passe de 2 078 à 1 604 : la calibration réduit le nombre de trades. Pour les méthodes de taille apprises sur l'entraînement (fonction de répartition empirique, sigmoïde optimale), la calibration ne change presque rien (+1,59 % et +2,18 %).
- **Calibration et classement sont deux questions (S31).** Un modèle peut avoir une AUC modeste et des probabilités utiles, ou une forte AUC et des probabilités inutilisables. Pour régler une taille, c'est la calibration qui compte : courbe de fiabilité et score de Brier.
- **La calibration peut s'inverser d'un pli à l'autre (S1).** Dans un pli, le modèle donnait en moyenne 0,578 aux cas négatifs et 0,547 aux cas positifs. Le LSTM, lui, donnait presque la même valeur à tous (0,501 contre 0,506).

- **Calibré en moyenne, moins bien dans les extrêmes (S39).** Erreur de calibration de 0,007 à 0,011 sur toutes les minutes, mais trois à cinq fois plus grande (0,026 à 0,037) sur les 0,75 % de minutes où le modèle propose un trade. Il faut mesurer la calibration **sur les trades pris**, pas seulement sur tout l'échantillon.

### 2.9 Coûts et seuil de décision

- **Principe (S20).** La décision optimale peut être d'agir comme si une classe était vraie alors qu'une autre est plus probable, parce que les erreurs n'ont pas le même coût. Changer la proportion d'exemples positifs et négatifs à l'entraînement a peu d'effet sur les arbres de décision et les méthodes bayésiennes. Recommandation : apprendre sur les données telles qu'elles sont, puis calculer la décision à partir des probabilités et des coûts, en lissant les probabilités ou en ajustant le seuil par l'expérience si besoin.
- **Seuil en espérance (S4).** Prendre le trade si `EV_R = p × rr − (1 − p) − coût_R > 0,1`. Le coût en R vaut le coût en points divisé par la distance du stop.
- **Filtre « prévision contre coût » (S11, Bitcoin en barres d'une heure, 27 plis glissants, frais de 10 pb).** Règle naïve (suivre le signe de la prévision) : XGBoost en achat seul passe de +73,50 % par an sans frais à −64,00 % avec frais (10 619 trades) ; iTransformer achat/vente de +181,76 % à −98,62 % (17 943 trades). Règle avec coût : ne changer de position que si `|prévision| > λ × coût × |changement de position|`. Avec λ = 2 : +65,40 % par an, Sharpe 1,09, et 251 trades au lieu de 10 619.

| λ | Rendement annuel (XGBoost, achat seul) | Nombre de trades |
|---|---|---|
| 0,5 | 35,75 % | 1 679 |
| 1,0 | 36,17 % | 757 |
| 1,5 | 34,31 % | 411 |
| 2,0 | 65,40 % | 251 |
| 2,5 | 43,18 % | 179 |
| 3,0 | 62,77 % | 103 |
| 4,0 | 54,56 % | 59 |
| 5,0 | 42,83 % | 41 |

  Référence « acheter et garder » : 56,30 %, Sharpe 0,82. Aucune stratégie ne la bat de façon significative. 16 plis sur 27 sont gagnants ; la médiane est de 4 trades par pli ; 74 % des plis ont moins de 20 trades. Sensibilité aux frais : à 0 pb, 82,51 % (5 327 trades) ; à 10 pb, 65,34 % (197 trades) ; à 25 pb, 34,54 % (35 trades).
  - Lecture faite ici : la courbe n'est pas régulière (34 %, puis 65 %, puis 43 %, puis 63 %). Le pic à λ = 2 n'est pas entouré de voisins semblables : c'est le signe d'un résultat fragile, porté par peu de trades.
- **Le bon seuil n'est pas 0,5 (S9, S36, S10).** Sur données simulées, le meilleur seuil « tout ou rien » sur probabilités brutes est 0,57 ; les probabilités calibrées donnent un Sharpe plus stable et une perte maximale plus faible d'un seuil à l'autre, mais le Sharpe maximal était plus haut avec les probabilités brutes (S9). scikit-learn a un outil qui règle le seuil après coup sur un gain « métier » (`TunedThresholdClassifierCV`) ; dans son exemple, le seuil réglé vaut 0,03 à 0,05 et non 0,5. Attention : par défaut, cet outil utilise 5 plis stratifiés, qui ne respectent pas l'ordre du temps (le modèle y est entraîné sur des données postérieures à celles du test) ; pour une série temporelle, il faut lui passer un découpage temporel ou un modèle déjà entraîné (S36). S10 fixe ses seuils d'avance (60 % et 40 %).
- **Ne trader que les scores extrêmes, avec un seuil mobile (S39).** Moyenne de 5 LightGBM (600 arbres, 15 feuilles au plus, 8 000 exemples au moins par feuille) sur 90 variables, Bitcoin et Ether, chaque minute, horizon 5 et 10 minutes. Seuil du jour = quantile `q` des scores des `ℓ` jours précédents (haut pour acheter, bas pour vendre), `ℓ` = 14 ou 28 jours, `1 − q` entre 0,0015 et 0,0065. Période gardée de côté : 161 jours en 2026.
  - Résultat : 10,4 à 11,0 trades par jour ; win rate 58,58 %, 57,81 % (Bitcoin), 63,34 % et 62,75 % (Ether), pour un seuil de rentabilité de 55,56 % (gain fixe de 0,8 pour 1). En refaisant tout chaque trimestre sur 7 trimestres : 59,00 %, 59,84 %, 62,03 %, 61,93 % sur plus de 6 400 trades chacun. Après correction pour 32 tests, seuls les deux résultats sur l'Ether tiennent.
  - Un seuil fixe en probabilité est fragile : 0,55 donne 163 à 170 trades par jour, 0,60 en donne 6,5 à 10,8. Un seuil fixe calé sur l'entraînement tombe à 7,0-8,6 trades par jour dans le pire mois, contre 9,6 à 11,3 par mois avec le seuil mobile.
  - Moins de trades, meilleur win rate, mais pas partout : Ether à 10 minutes, 62,8 % à 10,4 trades par jour, 66,8 % à 4,8, 70,5 % à 1,9 (analyse faite après coup) ; Bitcoin plafonne vers 60 %.
  - Si les scores sautent d'un coup, le nombre de trades peut être multiplié par quatre ou cinq ; retour à la normale en 20 jours (médiane), 64 au pire. Les auteurs conseillent un plafond de trades indépendant.
  - Viser directement un win rate (60 %) en resserrant le seuil après chaque perte étouffe le robot : 0,6 à 0,8 trade par jour.
  - N'ont rien apporté : arbres plus profonds, poids plus forts pour le récent ou pour les grands mouvements, étiquettes qui ignorent les petits mouvements (−1,7 à −2,9 points sur Bitcoin 5 minutes).
  - **Limite forte pour nous, dite par les auteurs** : avec les seules variables de prix et un entraînement par monnaie, l'écart entre Ether et Bitcoin tombe de 4,76 à 0,15 point (5 minutes) et de 4,94 à 1,63 point (10 minutes). L'avantage de l'Ether vient donc surtout du flux d'ordres, que nous n'avons pas. Sur Bitcoin, ils disent être « près du point mort ». Ils parlent d'une preuve de principe de la **règle de seuil**, pas d'une preuve que le marché est prévisible ; la règle de seuil, elle, devrait se transférer.
  - Le nombre de trades est tenu au mois, pas au jour : environ deux jours sur trois sortent de la bande de 10 à 12.
  - Lecture faite ici : l'entrée se fait au prix de clôture, sans spread, et un gain d'un millième compte comme un gain entier. Sur un CFD, si gains et pertes ont la même taille moyenne `A`, un win rate de 63 % laisse `0,26 × A` avant frais : il faut que le mouvement moyen dépasse environ 4 fois le spread. À 58 %, il faut plus de 6 fois le spread.
- **S'abstenir aide surtout à moins perdre (S40).** Futures de métaux, barres de 30 minutes. Avec 0,3 tick de glissement, autoriser le modèle à s'abstenir améliore presque toujours le Sharpe (par exemple de −0,35 à 0,33 pour un réseau simple, de −0,03 à 0,28 pour une logistique), mais les meilleurs restent faibles (0,57 au plus) et les LSTM sont négatifs partout.
- **Seuil et volatilité (S14).** Avec un seuil fixé sur l'échantillon d'entraînement, le taux de déclenchement passe de 69,4 % en période calme à 88,7 % en forte volatilité. Le même effet apparaît sur un marché simulé sans aucun avantage (68,9 % → 79,1 %). « Le modèle trade plus quand ça bouge » est donc un effet mécanique, pas une preuve de savoir-faire.
- **Monter le seuil n'améliore pas forcément les trades complets (S23).** Sur le carnet d'ordres d'actions, quand on monte le seuil de probabilité, la mesure de classification monte, mais la probabilité de réussir une transaction complète (ouverture puis fermeture correctes) baisse ; elle vaut environ 0,06 à 0,12 pour les actions à petit tick.
- **Frais et rentabilité, autres chiffres.** Dans S8, la stratégie passe d'un Sharpe de 2,06 à 1,84 avec 1 pb de frais, à 0,97 avec 5 pb, et perd de l'argent à 10 pb. Dans S29, après frais, le portefeuille à poids égaux peut battre tous les portefeuilles fondés sur des prévisions à 10 minutes : « prévisibilité statistique » et « exploitabilité économique » sont deux choses.
- **Ordres limites (S4).** Ils ne sauvent pas les signaux : on est servi quand le signal a tort (sélection adverse), et les trades manqués valaient +4 à +17 points.
- **Délai d'entrée (S4).** Le seul effet fiable trouvé (après une excursion profonde) fond vite : +0,036 R en entrant à l'ouverture de la barre suivante, +0,023 R avec une minute de retard (−35 %), +0,009 R avec deux minutes (−76 %).

### 2.10 Dérive des modèles et ré-entraînement

- **La cadence de ré-entraînement peut tout changer (S12).** Indice chinois CSI 300, prévision du rendement du lendemain par XGBoost, marche en avant stricte. Sur la même fenêtre de 1 947 jours : ré-entraînement mensuel → 51,46 % de bonnes directions (p = 0,17) ; trimestriel → 53,52 % (p = 0,0010) ; semestriel → 51,57 % (p = 0,14). Sharpe de la stratégie : −0,378 ; 0,226 ; −0,634. Un résultat qui n'existe qu'à une seule cadence est fragile. La prévision de volatilité, elle, tient à toutes les cadences.
- **Même étude, par régime (S12).** Sur 2 004 jours hors échantillon : 53,49 % de bonnes directions (p = 0,0009). En régime de faible volatilité (1 620 jours) : 53,77 % (p = 0,0013). En forte volatilité (384 jours) : 52,34 % (p = 0,19), avec une corrélation négative (−0,0617). La stratégie tirée de ces prévisions (seuil au quantile 0,60, bande sans trade, frais de 5 pb) : Sharpe 0,255, neutre 66,77 % des jours, 163 trades ; test par blocs p = 0,182 : pas significatif.
- **Quel passé garder ? (S13)** Transformer sur actions, 5 à 120 minutes, 12 configurations (4 façons de choisir l'historique × 6, 12 ou 24 mois), ré-entraînement mensuel (264 ré-entraînements). À 5-15 minutes, les 6 derniers mois pondérés vers le récent sont en tête (corrélation de rang 1,90 %, 1,57 %, 1,00 %). À 60-120 minutes, 12 à 24 mois à poids égaux font mieux. Plus de données n'aide pas toujours. Et l'effet n'est pas stable dans le temps : la corrélation à 5 minutes de l'ensemble tombe de 3,72 % au premier semestre 2025 à 0,28 % au second, puis 1,01 % en 2026. L'auteur ne conclut ni à une règle universelle ni à un effet causal du « récent ».
- **Complexité et longueur de fenêtre se choisissent ensemble (S28, résumé et introduction).** Un modèle simple sur une fenêtre courte et récente peut battre un modèle complexe sur tout l'historique quand les conditions changent vite. Portefeuilles d'actions en journalier : R² hors échantillon de 0,049 (+14 % par rapport à la meilleure fenêtre fixe), gains concentrés dans les périodes de crise.
- **Cadence fixe ou déclenchement par alerte ? (E5, résumé seul ; pas des données de marché)** Sur 3 933 essais : si le modèle n'apprend pas en continu, un ré-entraînement périodique simple bat nettement les politiques « réactives » (seuil d'erreur, détecteur de dérive) quand la dérive est brusque ou progressive ; les politiques réactives ne gagnent que quand les mêmes régimes reviennent. Le détecteur de dérive ne voit pas les dérives lentes. Si le modèle apprend en continu à chaque exemple, aucune politique ne fait de différence utile.
- **Poser la question en coûts (E6, résumé seul).** Quand ré-entraîner dépend du coût du ré-entraînement, du coût des erreurs et de la performance future ; détecter un changement de distribution ne suffit pas, car cela ignore cet arbitrage.
- **Le régime se retourne (S2, S8, E8).** Un classifieur de journées « particulières » sur le micro-future Nasdaq repère bien des journées différentes, mais le bon sens change d'une année à l'autre : la règle « contrer l'ouverture » donne −11,45, +8,35 puis −22,76 points selon l'année de test (S2). Dans S8, c'est tout le lien entre sens du signal et gain qui s'inverse. Sur des actions en journalier, une stratégie testée sur 34 périodes est positive quand la volatilité est forte et négative quand elle est faible ; l'ensemble n'est pas significatif (p = 0,34) (E8).
- **Dépendance au régime de volatilité, sens contraire selon les sources.** S12 : la prévision de direction marche en régime calme. S10 (cryptomonnaies) : la stratégie marche quand la volatilité est forte et cale quand elle est faible. E8 : positif en forte volatilité. Ce point doit être mesuré, pas supposé.
- **Heure de la journée (S10).** Sur cryptomonnaies, pas d'effet significatif de la séance (test du khi-deux 0,40 ; p = 0,82).

- **Ré-entraîner change un peu les chiffres, même sans raison (S39).** Le même modèle ré-entraîné en retirant 5 à 20 lignes sur plus d'un million bouge de 0,1 à 1 point de win rate. Deux win rates à moins d'un point l'un de l'autre ne se distinguent pas.

### 2.11 Taille d'échantillon et puissance

- **Calculer ce que le test peut voir, avant de le lancer (S4).** Règle ajoutée au protocole : chaque plan de test déclare d'abord un effet plausible et calcule l'effet minimal détectable avec 80 % de puissance (« MDE80 ») ; si le test ne peut pas voir l'effet, il n'est pas lancé. Exemple : la stratégie la plus prometteuse avait un écart-type d'environ 100 points par trade et environ 77 trades par an ; l'IC en confirmation allait de −15,8 à +12,1 points sur 190 trades. Le bloc de confirmation « ne pouvait ni la promouvoir ni l'acquitter ».
- **Ce qu'un contrôleur de tests reconnaît (S4).** Avec 750 trades, un avantage vrai de 0,13 écart-type par trade est reconnu dans 99 % des cas ; un avantage de 0,065 écart-type, dans 55 % des cas. Le meilleur de 20 stratégies tirées au hasard obtient une bonne note dans 57,0 % des cas si l'on déclare « 1 essai », et dans 4,5 % des cas si l'on déclare honnêtement « 20 essais ».
- **Peu d'observations indépendantes (S8, S31, S11).** 4 968 événements ≈ 90 observations indépendantes (S8). « Quelques milliers de trades, c'est un petit jeu de données » ; ne pas trouver de signal à cette taille est une preuve faible de son absence (S31). Après un filtre de coût, 74 % des plis ont moins de 20 trades (S11).
- **Intervalles par blocs de jours (S4, S3, S8).** S4 : bootstrap par jour, 10 000 tirages. S3 : bootstrap stationnaire. S8 : 5 000 tirages de Politis-Romano.

### 2.12 Ce qui se prévoit quand même : l'amplitude, pas le sens

- **Volatilité du lendemain (S4).** Un modèle HAR sur le logarithme de la variance réalisée de la séance bat la moyenne sur 22 jours dans les trois blocs de temps (p ≈ 0,0001) ; R² hors échantillon d'environ 0,62 contre 0,40. L'amplitude de la nuit (18 h 00 à 9 h 30, heure de New York) prévoit l'amplitude de la séance, même en tenant compte de la veille. Ces deux régularités gardent leur taille d'un bloc à l'autre. « Elles disent de combien le prix bougera, pas dans quel sens. »
- **Forme du modèle HAR (S12).** `RV(t) = b0 + b1 × RV(t−1) + b2 × moyenne de RV sur les 5 jours précédents + b3 × moyenne de RV sur les 22 jours précédents`, où RV est la variance réalisée du jour.
- **Les modèles lourds n'ajoutent rien à la volatilité (S3, S14, E4, S4).** Un grand modèle bat le HAR sur la volatilité à 5 minutes (rapports 0,971 sur le Nasdaq et 0,981 sur le S&P), mais une simple moyenne mobile exponentielle des rendements au carré fait mieux (0,955 et 0,968) (S3). HAR : R² hors échantillon 0,238 contre 0,211 à 0,212 pour un Lasso (S14). Sur devises à 5 minutes, l'apprentissage sur variables de microstructure n'ajoute rien au HAR (E4). Prévision des quantiles de l'amplitude du jour : le modèle linéaire fait +1,29 % mieux que la référence (sous le seuil utile de 2 %), LightGBM fait −3,20 % (S4).
- **Calendrier (S4).** Un calendrier d'annonces connu d'avance porte une information réelle mais petite sur l'amplitude, presque seulement les jours où l'annonce tombe pendant la séance.
- **Piège de mesure (S3).** La corrélation de rang calculée à l'intérieur de chaque journée récompense une règle triviale de retour vers la moyenne du jour : +0,348 à 30 minutes et +0,604 à 120 minutes sur le Nasdaq, alors qu'une marche au hasard donne déjà +0,303 et +0,515. Et une corrélation positive ne fait pas un gain : un modèle journalier avec une corrélation de +0,116 (p = 0,015) gagne 4 682 dollars, moins que « toujours acheter » (13 587 dollars) et moins que le 95e centile de sens tirés au hasard (16 219 dollars) ; sur la période suivante, sa corrélation est de −0,008.

- **Même constat sur le CFD US100 (S41).** Volatilité de la séance suivante, test 2014-2020 : R² 0,65 pour le HAR, 0,63 pour LightGBM avec le VIX et le calendrier. S'en servir pour régler la taille des positions n'a pas amélioré le résultat après frais (dit par les auteurs, sans détail).

### 2.13 Mettre le modèle dans MetaTrader 5

- **Chemin officiel (S38).** Trois étapes : entraîner le modèle hors de MT5 (par exemple en Python), le convertir au format ONNX, l'inclure dans l'Expert Advisor. Le modèle peut être embarqué comme ressource dans le fichier compilé (`#resource "…model.onnx" as uchar ExtModel[]`), puis chargé avec `OnnxCreateFromBuffer` (ou `OnnxCreate` depuis un fichier), configuré avec `OnnxSetInputShape` et `OnnxSetOutputShape`, exécuté avec `OnnxRun`, libéré avec `OnnxRelease`. Le modèle se teste dans le testeur de stratégie « sans outil tiers ». Dans l'exemple officiel, la normalisation des entrées (moyenne et écart-type) est refaite dans le code MQL5 avant d'appeler le modèle : la préparation des variables doit donc être réécrite à l'identique dans l'EA.
- **Résultat de l'exemple officiel (S38).** Sur EURUSD en barres d'une heure, « un peu plus de 50 % » de prévisions de direction correctes sur l'année testée. D'après un extrait d'article MQL5 (E19), appliquer un modèle est la partie facile ; obtenir un modèle valable est bien plus difficile.
- **Export des modèles (E19, extraits).** Un article MQL5 traite de l'export en ONNX de classifieurs scikit-learn, dont un gradient boosting. L'export d'un LightGBM ou d'un XGBoost vers MQL5 est montré avec code et journal d'exécution (E20) ; le convertisseur officiel accepte `LGBMClassifier`, `LGBMRegressor` et `Booster` (E23). Pièges : par défaut la sortie des probabilités est une liste de dictionnaires (« ZipMap ») que MQL5 gère mal (erreur 5802 dans E20) : le convertisseur a une option `zipmap` pour la retirer (E23) ; LightGBM calcule en double précision et ONNX en simple, l'écart grandit avec le nombre d'arbres et l'option `split` le limite (E23) ; un utilisateur a obtenu dans MT5 des valeurs absurdes (2,4 × 10^26 pour une probabilité) alors que Python donnait des valeurs normales (E22). Règle à en tirer : comparer Python et MT5 ligne par ligne sur les mêmes entrées avant tout usage.
- **Ordre du travail (S31).** Le praticien avait construit l'export ONNX, l'exécution dans la plateforme et la gestion des versions avant de savoir si le modèle avait quelque chose à dire. « L'ordre correct : montrer un signal hors échantillon, ensuite construire le déploiement. »
- Fait du projet : le bot doit fonctionner seul dans MT5, sans appel à un service extérieur. Le chemin ONNX embarqué en ressource répond à cette contrainte ; un petit modèle (logistique, petits arbres) peut aussi être recopié directement en code MQL5.

### 2.14 Ce que cela change pour ScalpIA (faits du projet, pas des sources)

- **Coût en R d'un scalp.** Fait du projet : spread moyen annoncé du NAS100 chez Fusion = 0,80 point (`docs/fiches/00_contexte.md`). Calcul fait ici, avec la formule de S4 (`coût_R = coût / stop`) : stop à 4 points → 0,20 R ; 8 points → 0,10 R ; 16 points → 0,05 R ; 40 points → 0,02 R. Dans S4, le stop médian est de 20,75 points et les frais font passer l'espérance de −0,017 R à −0,093 R. Plus le stop est court, plus le coût en R est lourd : c'est le prix d'un scalp.
- **Win rate minimal pour ne pas perdre.** Calcul fait ici à partir de `EV_R = p × rr − (1 − p) − coût_R = 0` : `p_min = (1 + coût_R) / (1 + rr)`. Avec `rr` = 1 : 60 % si le coût est 0,20 R ; 55 % si 0,10 R ; 52,5 % si 0,05 R. Avec `rr` = 0,5 et un coût de 0,10 R : 73,3 %. Un win rate élevé obtenu avec un petit `rr` ne veut donc rien dire tout seul : il faut le comparer à `p_min`.
- **Trades longs seulement.** Fait du projet (provisoire, `docs/ETAT.md`) : sur le NAS100, l'IA simple de l'étape 2 n'a un gain positif que sur les achats. Les sources disent quoi vérifier : test du miroir et mesure de la dérive (S4), comparaison à « toujours acheter » aux mêmes moments (S3), comparaison pli par pli (S2).
- **Règle de service de l'objectif.** Fait du projet (D013) : le moteur sert le stop en priorité et ne sert l'objectif que s'il est dépassé. S4 utilise la même règle et signale qu'elle crée une bande d'un tick où le trade et son miroir perdent tous les deux. C'est une règle prudente ; il faut seulement en tenir compte quand on lit le test du miroir (H3).
- **Zone de contrôle.** Fait du projet : la période de contrôle (du 2025-12-01 au 2026-05-31) est comptée à chaque regard. S17 et E9 expliquent pourquoi : une période regardée plusieurs fois ne protège plus. Le calcul de puissance avant chaque regard (S4) évite de gaspiller des regards.
- **Ordre du travail.** Les sources donnent le même ordre que le plan du projet : d'abord la réserve de signaux (étape 3), avec une espérance nette positive avant tout filtre ; ensuite le filtre (étape 4). Si aucun signal de base n'est positif, le filtre n'y changera rien (S31, S7).

---

## 3) Hypothèses testables

Chaque hypothèse vient d'une source lue. Aucune ne vient d'un souvenir de l'histoire des marchés. Les chiffres « annoncés » sont ceux des sources, sur leurs marchés ; ils ne disent rien de sûr sur un CFD d'indice chez Fusion : c'est ce que les tests diront.

Avertissement honnête : cette famille ne donne **aucune règle d'entrée**. Les hypothèses ci-dessous portent sur la façon de construire, de régler et de juger le modèle d'IA qui trie les occasions de l'étape 3. Plusieurs sont des **mesures** et des **garde-fous**. Dans les sources, la plupart des comparaisons se terminent par « l'IA n'apporte rien de mesurable » : il faut s'attendre à ce résultat et savoir le reconnaître vite.

### Conventions communes (à figer avant tout test)

- **Occasion** : un instant `t` où un signal de base de l'étape 3 propose un trade. Elle porte un sens `d` (+1 achat, −1 vente), une distance de stop `s` et une distance d'objectif `g` (en points), et une limite de temps `H`. `rr = g / s`.
- **Exécution** (faits du projet, `docs/DECISIONS.md`) : décision au premier tick d'une bougie M1, exécution à la première cotation nouvelle qui suit ; achat à l'ask, vente au bid ; stop prioritaire dans la même seconde ; objectif servi seulement s'il est dépassé (D013). Stops et objectifs exprimés en multiples du spread du moment (D016). Scénarios de coûts : annoncé, base, dur, très dur ; le verdict exige un score positif en « dur » (D017).
- **Résultat d'un trade en R** : `R = d × (prix réel de sortie − prix réel d'entrée) / s`. Objectif touché : environ `+rr`. Stop touché : environ −1. Limite de temps : la valeur au vrai prix de sortie, **jamais −1** (S4).
- **Coût en R** : `coût_R = spread à l'entrée / s` (un aller-retour = un spread ; pas de commission chez Fusion). Calcul fait ici : si le stop vaut `k` fois le spread, le coût vaut `1 / k` R : 0,20 R pour 5 spreads, 0,10 R pour 10, 0,05 R pour 20.
- **Étiquettes** : `y_obj = 1` si l'objectif est touché avant le stop et avant `H` ; `y_pos = 1` si `R > 0` ; cible chiffrée : `R`.
- **Probabilité naïve** : `p0 = 1 / (1 + rr)` (S4). **Probabilité naïve corrigée** : `p0c = sigmoïde(a × logit(p0) + b)`, avec `a` et `b` appris sur l'entraînement de chaque pli (S4).
- **Espérance d'un trade** : `EV_R(p) = p × rr − (1 − p) − coût_R` (S4), quand les barrières sont mesurées sur le prix milieu. Si elles sont mesurées sur les prix réels d'exécution, le coût est déjà dans `R` : il ne faut pas le retirer une seconde fois. Choisir une écriture et la garder partout.
- **Win rate minimal pour ne pas perdre** : `p_min = (1 + coût_R) / (1 + rr)` (calcul fait ici à partir de la formule de S4). Un win rate ne se lit jamais seul : toujours à côté de `p_min`.
- **Découpage du temps** (fait du projet) : recherche jusqu'au 2025-11-30 ; contrôle du 2025-12-01 au 2026-05-31, chaque regard compté ; données scellées ensuite. Tous les réglages se font dans la période de recherche.
- **Validation** : marche en avant, plis de test contigus (3 à 6 mois), fenêtre d'entraînement croissante par défaut. Trou entre entraînement et test = `H + c × τ`, avec `τ` la plus longue fenêtre de calcul des variables et `c` = 2 ou 3 (S15), et au moins un jour (S4). Réglages choisis à l'intérieur de l'entraînement seulement. Normalisation apprise sur l'entraînement seul (S14).
- **Mesures affichées pour chaque essai** : `R` net moyen par trade avec IC à 95 % par bootstrap par blocs de jours (10 000 tirages, S4) ; gain net total ; win rate et `p_min` ; nombre de trades par jour ; score de Brier du modèle, de `p0` et de `p0c` ; AUC ; pente de calibration.
- **Témoins**, lancés avec le même code que l'essai :
  - T1 : 2 000 filtres tirés au hasard qui gardent la même part des occasions (nombre de S33 ; S34 et S41 utilisent le même principe) ;
  - T2 : étiquettes mélangées, 200 fois (S1, S33, S34) : tout doit retomber au hasard ;
  - T3 : variable « canari » fabriquée avec le futur : le modèle doit la trouver, sinon la chaîne est cassée (S31, S34) ;
  - T4 : trade miroir (sens opposé, mêmes distances) (S4) ;
  - T5 : la probabilité naïve `p0` et sa version corrigée `p0c` utilisées seules comme « modèle » (S4) ;
  - T6 : le signal brut sans filtre, et « toujours acheter » ou « toujours vendre » aux mêmes moments (S3, S2).
- **Graines** : tout modèle qui dépend du hasard est entraîné avec au moins 10 graines ; on donne la moyenne et l'écart-type, jamais le meilleur (S26, S8).
- **Comptage** : chaque variante essayée (modèle, jeu de variables, étiquette, seuil, cadence) est une ligne dans le journal des essais, avec sa série de gains par jour (S17, S18).
- **Interdits** : plis mélangés dans le temps (S15) ; ré-équilibrage des classes pour un modèle dont on utilise la probabilité (S37, E16) ; calibration isotonique avec moins de 1 000 exemples (S19, S36) ; choisir un réglage en regardant la zone de contrôle (S8, S17).
- **Échelle de coût de test** : faible = quelques heures de code sur un jeu d'occasions déjà construit ; moyen = plusieurs modèles ou plusieurs plis à ré-entraîner ; élevé = réseaux de neurones, nombreuses graines, ou nombreux ré-entraînements.
- **Échelle de gain attendu** : faible = les sources annoncent un effet nul ou dans le bruit ; moyen = effet réel mais petit, ou utile de façon indirecte ; élevé = garde-fou ou mesure qui décide de la suite du projet.

### H1 — Filtre d'IA sur les signaux de l'étape 3, jugé contre des filtres tirés au hasard

- **Sources** : S5, S6, S7, S8, S33, S34, S31, S32, S35.
- **Signal** : pour chaque occasion d'un signal de base, calculer les variables connues à `t` (liste en partie 5). Un modèle donne `p = P(y_obj = 1)`. Règle : prendre le trade si `EV_R(p) > m` ; sinon le sauter.
- **Sortie** : celle du signal de base (stop, objectif, limite de temps), inchangée.
- **Sens** : celui du signal de base. Le filtre ne choisit pas le sens.
- **Horizon** : celui du signal (limite de temps de 5 à 60 minutes pour un scalp).
- **Heures** : celles du signal. Résultats donnés à part pour la séance américaine, la séance européenne et la nuit.
- **À balayer** : marge `m` ∈ {0 ; 0,05 ; 0,1 ; 0,2 ; 0,3} R, ou part gardée ∈ {80, 65, 50, 35, 20 %} ; modèle ∈ {régression logistique, petit LightGBM} ; variables ∈ {géométrie seule ; + volatilité et heure ; + tout}.
- **Critères, tous ensemble** : (a) `R` moyen des trades gardés moins `R` moyen de tous les trades : IC à 95 % qui exclut zéro ; (b) le filtre bat au moins 97,5 % des filtres au hasard (T1) ; (c) avec des étiquettes mélangées (T2), l'écart retombe à zéro ; (d) le gain net **total** ne baisse pas plus que ce qui a été accepté d'avance ; (e) le score de Brier du modèle est meilleur que celui de `p0c` (H2).
- **Annoncé** : AUC hors échantillon de 0,48 à 0,58 (tableau du 2.2). Future d'indice brésilien : −36,3 % de trades, +1,88 pp de win rate, −37,2 % de gain total, perte maximale divisée par deux (S6). Trois signaux : +0,035 à +0,067 R par trade, IC contenant zéro (S33). CFD d'indices : AUC 0,564, IC de 0,498 à 0,630 ; le hasard fait aussi bien 12 % du temps (S34).
- **Échecs connus** : signal de base sans avantage → rien à filtrer (S31) ; trop peu de trades gardés pour conclure (S5) ; régime retourné : le filtre enlève les trades qui gagnent (S8) ; résultat qui change avec la graine (S5, S34) ; un filtre peut battre 99,6 % des filtres au hasard et garder un IC qui contient zéro (S33).
- **Coût de test** : moyen.
- **Gain attendu** : moyen. C'est le test central de l'étape 4. Les sources annoncent un effet petit, qui réduit surtout la perte maximale, au prix d'un tiers à plus de neuf dixièmes des trades.

### H2 — La probabilité naïve `1 / (1 + rr)` : référence obligatoire et point de départ du modèle

- **Sources** : S4, S37.
- **Mesure et modèle** : pour chaque jeu d'occasions, afficher le score de Brier et l'AUC de quatre « modèles » : `p0` ; `p0c` ; A = modèle libre ; B = arbres boostés démarrés sur `logit(p0c)` (paramètre `init_score` de LightGBM), de sorte que les arbres n'apprennent que l'écart à la géométrie. Critère : `Brier(B) − Brier(p0c) < 0`, avec un IC par blocs de jours qui exclut zéro.
- **Sens. Sortie. Horizon** : ceux du signal de base ; ceci ne change pas le trade, seulement le jugement du modèle.
- **Heures** : toutes.
- **À balayer** : avec ou sans contrainte monotone sur `rr` ; 7 ou 15 feuilles ; 20, 50 ou 100 exemples au moins par feuille ; pas de 0,03 (réglages de S4).
- **Annoncé** : sur le future Nasdaq, Brier du modèle 0,1820 = Brier de `p0` 0,1820 ; AUC 0,7555 contre 0,7569 ; `p0c` : 0,1801 ; modèle parti de `p0c` : écart −0,0007 (IC −0,0023 à +0,0010), échec (S4).
- **Échecs connus** : `p0` suppose qu'il n'y a pas de limite de temps (S4) ; une AUC élevée peut venir de la seule variation de `rr` d'une occasion à l'autre (S4).
- **Coût de test** : faible.
- **Gain attendu** : élevé comme garde-fou. Sans cette référence, on prend la géométrie du trade pour de l'intelligence.

### H3 — Étiquette honnête : sortie au temps à sa vraie valeur, test sans paramètre, miroir, dérive

- **Sources** : S4, S3, S2.
- **Mesure (pas une règle)**, pour chaque signal de base :
  - (a) part des occasions sorties à la limite de temps, et leur `R` moyen réel ; biais = `R` moyen avec la convention « sortie au temps = −1 » moins `R` moyen avec la vraie valeur ;
  - (b) gain **brut** moyen par occasion comparé à zéro, IC par blocs de jours (test sans paramètre de S4) ;
  - (c) trade miroir (T4) : dérive = (trade − miroir) / 2 ; effet symétrique = (trade + miroir) / 2 ;
  - (d) pour un signal qui ne trade que dans un sens : comparer à la dérive estimée sur le passé seulement (S4) et à « toujours acheter aux mêmes moments » (S3).
- **Sens. Sortie** : ceux du signal.
- **Horizon. À balayer** : `H` ∈ {5, 10, 15, 30, 60 minutes, fin de séance} ; règle de service de l'objectif ∈ {touché ; dépassé d'un tick} (S4).
- **Heures** : toutes, par séance.
- **Annoncé** : 8,1 % de sorties au temps valant +0,605 R ; biais de 0,13 R par trade ; brut −0,017 R (IC contenant zéro), net −0,093 R ; dérive +0,031 R, effet symétrique +0,007 R sur un sous-groupe (S4).
- **Échecs connus** : le test sans paramètre a une variance plus grande (IC 30 % plus larges) (S4) ; le verdict peut changer selon l'unité, R ou points (S4).
- **Coût de test** : faible.
- **Gain attendu** : élevé. Toute la suite dépend de la justesse de l'étiquette. Cela répond aussi au constat provisoire du projet (gain de l'IA simple sur les achats seulement) : il faut savoir si c'est la dérive de l'indice.

### H4 — Séparer l'entrée de la sortie : étiquette sur la meilleure avancée du trade

- **Sources** : S31 (idée que l'auteur dit ne pas avoir testée).
- **Mesure** : `MFE(H)` = la plus grande avancée du trade dans le bon sens pendant `H`, en R, sans tenir compte du stop. Étiquette `y_mfe(k) = 1` si `MFE(H) ≥ k`. Entraîner le même modèle, sur les mêmes variables, une fois sur `y_obj`, une fois sur `y_mfe(k)`. Comparer les deux AUC hors échantillon.
- **Lecture** : si l'AUC sur `y_mfe` est nettement plus haute que sur `y_obj`, les variables savent quelque chose de l'entrée et c'est la sortie qui gâche : aller travailler les sorties (étape 5). Si les deux sont à 0,50, les variables ne savent rien.
- **Sens. Sortie** : ceux du signal.
- **Horizon. À balayer** : `k` ∈ {0,5 ; 1 ; 1,5 ; 2} R ; `H` ∈ {5, 15, 30, 60 minutes}.
- **Heures** : toutes.
- **Annoncé** : rien. La source le propose comme le premier contrôle à faire, moins cher que ce qu'elle a fait.
- **Échecs connus** : une avancée dans le bon sens n'est pas un gain encaissable ; ce n'est qu'un diagnostic.
- **Coût de test** : faible.
- **Gain attendu** : moyen (diagnostic qui oriente le travail).

### H5 — L'IA trouve elle-même ses entrées : triple barrière sur événements CUSUM, contre « prochaine bougie »

- **Sources** : S10, S7 ; contre-exemples sur indices : S1, S2, S3, S41, S42.
- **Signal** :
  - événements : filtre CUSUM (formule de S7) sur les rendements à 1 minute du prix milieu `r(t)`, en prenant zéro comme valeur attendue d'un rendement d'une minute : `S+(t) = max(0, S+(t−1) + r(t))`, `S−(t) = min(0, S−(t−1) + r(t))` ; événement quand `max(S+, −S−) > k_c × σ(t)`, puis remise à zéro ; `σ(t)` = écart-type glissant de `r` (dans S7, le seuil est la volatilité du moment) ;
  - à chaque événement, étiquette à triple barrière avec deux barrières symétriques (haute et basse) et une limite de temps `H` ;
  - un modèle donne `p_haut` = chance que la barrière haute soit touchée en premier ; règle de S10 : achat si `p_haut > 0,60`, vente si `p_haut < 0,40`, sinon rien ;
  - à comparer avec la même chaîne où l'étiquette est le sens de la prochaine barre de 1 ou 5 minutes.
- **Sortie** : les barrières elles-mêmes (objectif = barrière du bon côté, stop = l'autre) ou la limite de temps, valorisée au vrai prix.
- **Sens** : les deux, choisi par le modèle.
- **Horizon** : `H` ∈ {10, 15, 30, 60 minutes}.
- **Heures** : toutes ; sur cryptomonnaies, aucun effet de séance (S10) ; sur indice, à mesurer par séance.
- **À balayer** : `k_c` ∈ {2, 3, 4, 6} ; barrières fixes ∈ {4, 6, 8, 12, 16 fois le spread} et barrières réglées sur la volatilité ∈ {1 ; 1,5 ; 2 fois l'écart-type attendu sur `H`} ; seuils ∈ {0,55/0,45 ; 0,60/0,40 ; 0,65/0,35}.
- **Annoncé** : cryptomonnaies : « prochaine barre » ≈ 50 %, 29 expériences positives sur 210 ; ResNet-LSTM sur événements CUSUM : positif dans 4 cas sur 4 (seuil 2 %) et 3 sur 4 (seuil 3 %), les deux étiquettes confondues, Sharpe jusqu'à 2,0 avec la triple barrière, à une échelle de plusieurs heures à plusieurs jours ; barrières réglées sur la volatilité : pas mieux, et pire avec CUSUM (S10). Sur indices : 50,0 à 50,9 % (S1), 0 sur 160 (S3), 14 familles sur 14 en échec (S2), US100 +0,26 pb par trade avec t = 0,16 (S41), 0 combinaison sur 79 (S42).
- **Échecs connus** : sens imprévisible sur indices (S1, S3) ; dans S10 la grille est jugée sur la période de test ; la stratégie ne marche qu'en forte volatilité (S10) ; frais (58,8 % de réussite et pourtant perdant, S10).
- **Coût de test** : moyen à élevé.
- **Gain attendu** : faible à moyen. La fiche de l'étape 4 demande cette comparaison ; les sources sur indices annoncent zéro.

### H6 — Un seul modèle de bout en bout, contre signal + filtre

- **Sources** : S32, S31, S7.
- **Essai** : sur les mêmes plis et avec les mêmes coûts, comparer : (A) signal à règles + filtre (H1) ; (B) un seul modèle qui décide tout (H5) ; (C) un modèle de base appris + un méta-modèle appris, entraînés sur des blocs de temps séparés, le méta-modèle recevant en plus des variables de régime (S32).
- **Sens. Sortie. Horizon** : selon la branche.
- **Heures** : toutes.
- **À balayer** : rien de plus que H1 et H5 ; l'essai porte sur l'architecture.
- **Critère** : `R` net total et par trade, IC par blocs de jours sur les écarts appariés.
- **Annoncé** : (C) donne un Sharpe moyen plus bas que (B) quand les deux modèles voient les mêmes données ; un utilisateur a vu ses résultats nettement empirer (S32). (A) n'aide que si le signal de base gagne déjà (S31, S7).
- **Échecs connus** : « on ne presse pas deux fois la même orange » (S32) ; fuite quand les deux modèles partagent leurs données d'entraînement (S32).
- **Coût de test** : élevé.
- **Gain attendu** : moyen (répond à une question posée par la fiche de l'étape 4).

### H7 — Course honnête entre familles de modèles

- **Sources** : S1, S3, S6, S8, S11, S34, S21, S22, S26, S30, E7, E1.
- **Essai** : mêmes occasions, mêmes plis, mêmes variables, même règle de décision. Concurrents : (0) `p0c` seule ; (1) régression logistique ou ridge sur une vingtaine de variables (S3) ; (2) arbres boostés à réglages petits et figés d'avance (S1 : 15 feuilles, 50 exemples par feuille, pas de 0,05, 200 itérations ; S4 : 7 ou 15 feuilles) ; (3) petit réseau simple ; (4) LSTM à 16 unités avec dropout 0,3 sur les dernières barres d'une minute (S1) ; (5) en option, un Transformer ou un réseau à convolutions temporelles ; (6) la moyenne simple de (1) à (4) (S8).
- **Sens. Sortie. Horizon** : ceux du signal filtré.
- **Heures** : toutes.
- **À balayer** : longueur de séquence ∈ {30, 60, 120 barres} ; 10 à 30 graines par réseau (S8, S26).
- **Critère** : écarts appariés de Brier et de `R` net, IC par blocs de jours ; test par permutation (200 mélanges, S1). Règle de choix : garder le modèle le plus simple dont l'écart au meilleur n'est pas significatif.
- **Annoncé** : écarts non significatifs entre arbres, logistique, LSTM et Transformers (S1, S6 : p = 0,96, S11, S34) ; ridge = « pas de changement » et grands modèles derrière (S3) ; références naïves devant (S26, S30, E7) ; petit réseau = gros réseau à 0,003 près (S8) ; arbres plus robustes aux variables inutiles (S21).
- **Échecs connus** : classement inversé entre validation et test (S8) ; meilleur de plusieurs graines (S26) ; modèles profonds qui divergent une fois sur deux (S24) ; le plus précis n'est pas le plus rentable (E1, S25).
- **Coût de test** : élevé.
- **Gain attendu** : faible à moyen. Les sources annoncent des écarts dans le bruit ; l'essai sert surtout à justifier le choix du modèle le plus simple, facile à porter dans MT5.

### H8 — Calibration : aucune, sigmoïde ou isotonique

- **Sources** : S19, S36, S4, S9, S1, S31.
- **Essai** : pour un même modèle, comparer les probabilités (a) brutes, (b) calibrées par sigmoïde, (c) calibrées par isotonique, (d) recalées par une régression logistique à deux paramètres. Le bloc de calibration est un bloc de temps **postérieur** à l'entraînement et distinct du test. Mesures : score de Brier, pente de calibration, courbe de fiabilité par dixièmes (avec le nombre de cas dans chaque dixième), et `R` net des décisions.
- **Sens. Sortie. Horizon** : ceux du signal filtré.
- **Heures** : toutes ; vérifier la calibration pli par pli et par séance.
- **À balayer** : taille du bloc de calibration ∈ {100, 200, 500, 1 000, 2 000 occasions}.
- **Annoncé** : sous 200 à 1 000 exemples, la sigmoïde bat l'isotonique ; au-dessus, l'isotonique fait aussi bien ou mieux (S19, S36). Isotonique sur 93 à 112 points : Brier dégradé de 0,007 à 0,008 (S4). Sur données simulées : Sharpe +25,9 % pour la règle tout ou rien, et moins de trades (2 078 → 1 604) (S9).
- **Échecs connus** : calibration qui s'inverse d'un pli à l'autre (S1) ; calibrer un modèle déjà calibré peut le dégrader (S19) ; bloc de calibration trop petit (S4).
- **Coût de test** : faible.
- **Gain attendu** : élevé. La règle de décision `EV_R(p)` n'a de sens que si `p` est honnête.

### H9 — Seuil de décision réglé sur l'espérance et sur le coût, pas à 50 %

- **Sources** : S20, S4, S11, S9, S10, S36, S23, S25.
- **Règles à comparer** :
  - règle A : prendre si `EV_R(p) > m` (S4) ;
  - règle B, pour un modèle qui prévoit un mouvement `f` en points : prendre si `|f| > λ × spread` (S11) ;
  - règle C : seuils fixes en probabilité, 0,60 / 0,40 (S10) ou 0,57 (S9) ;
  - règle D : seuil à 0,50 (témoin).
- **Réglage** : le seuil est choisi sur un bloc de validation **temporel** à l'intérieur de l'entraînement, puis gelé pour le pli de test. Avec l'outil de scikit-learn, passer un découpage temporel : le réglage par défaut ne respecte pas l'ordre du temps (S36).
- **Sens. Sortie. Horizon** : ceux du signal filtré.
- **Heures** : toutes.
- **À balayer** : `m` ∈ {0 ; 0,05 ; 0,1 ; 0,2 ; 0,3} R ; `λ` ∈ {0,5 ; 1 ; 1,5 ; 2 ; 2,5 ; 3 ; 4 ; 5} (grille de S11).
- **À afficher pour chaque seuil** : `R` net moyen, gain net total, win rate et `p_min`, nombre de trades par jour. Tracer les courbes : on cherche un **plateau**, pas un pic. Vérifier que monter le seuil améliore les trades complets et pas seulement la mesure de classement (S23).
- **Annoncé** : avec `λ` = 2 : de −64 % à +65,40 % par an, de 10 619 à 251 trades ; courbe irrégulière d'un `λ` à l'autre ; aucun gain significatif contre « acheter et garder » (S11). Meilleur seuil 0,57 et non 0,5 sur données simulées (S9). Seuiller et lisser réduit la rotation sans rendre le score positif (S25).
- **Échecs connus** : seuil choisi sur la période de test ; trop peu de trades après filtrage (4 par pli en médiane, S11) ; pic isolé (S11) ; classification meilleure mais transactions complètes moins bonnes (S23).
- **Coût de test** : faible.
- **Gain attendu** : élevé. C'est le réglage qui fixe l'arbitrage entre nombre de trades et gain par trade, cœur de l'objectif du projet.

### H10 — Un seuil fixe se déclenche plus quand la volatilité monte

- **Sources** : S14, S12, S10, E8.
- **Mesure** : taux de déclenchement du filtre par tiers de volatilité (volatilité réalisée des 30 dernières minutes, rapportée à sa valeur habituelle à la même heure). Puis comparer trois réglages : (a) un seuil unique ; (b) un seuil par tiers de volatilité, choisi pour garder la même part d'occasions dans chaque tiers ; (c) un score divisé par la volatilité prévue avant d'être seuillé.
- **Sens. Sortie. Horizon** : ceux du signal filtré.
- **Heures** : toutes ; croiser avec l'heure, car la volatilité dépend de l'heure.
- **À balayer** : fenêtre de volatilité ∈ {15, 30, 60 minutes} ; 2 ou 3 régimes.
- **Annoncé** : taux de déclenchement de 69,4 % (calme) à 88,7 % (agité) ; même effet sur un marché simulé sans avantage (68,9 % → 79,1 %) (S14). Direction prévisible en régime calme seulement (53,77 %, p = 0,0013, contre 52,34 %, p = 0,19) (S12). À l'inverse, stratégie qui ne marche qu'en forte volatilité sur cryptomonnaies (S10) et sur actions (E8).
- **Échecs connus** : prendre l'activité concentrée en période agitée pour du savoir-faire (S14) ; les sources ne s'accordent pas sur le « bon » régime.
- **Coût de test** : faible.
- **Gain attendu** : moyen.

### H11 — Apprentissage sensible aux coûts : poids des exemples et critère de choix du modèle

- **Sources** : S20, S37, E16, S8, S33, S25, E1, S11.
- **Essai** : comparer, pour un même modèle : (a) aucun poids ; (b) poids d'unicité (un trade qui chevauche beaucoup d'autres pèse moins) (S8, S33) ; (c) poids = `|R|` (les gros gains et les grosses pertes pèsent plus) ; (d) témoin négatif : classes ré-équilibrées (`is_unbalance` ou sur-échantillonnage). Et deux critères d'arrêt et de choix des réglages : (i) la perte de classification ; (ii) le `R` net des trades pris sur le bloc de validation.
- **Sens. Sortie. Horizon** : ceux du signal filtré.
- **Heures** : toutes.
- **À balayer** : les quatre pondérations × les deux critères.
- **Annoncé** : apprendre sur les données telles qu'elles sont, puis décider avec les coûts (S20) ; ré-équilibrer donne de mauvaises probabilités (S37) ; SMOTE-ENN : AUC de 0,537 à 0,516, pente de calibration de 0,88 à 0,41, gain par trade devenu négatif (E16) ; le classement par précision et le classement après frais ne coïncident pas (S25, E1) ; dans S11, le choix « meilleure perte » et le choix « meilleur ratio » donnent 65,40 % et 65,34 %, le choix « meilleure corrélation » 50,48 %.
- **Échecs connus** : (d) est attendu perdant ; (c) peut donner trop de poids à quelques trades extrêmes ; choisir sur le `R` net de validation ajoute du bruit quand les trades sont peu nombreux.
- **Coût de test** : faible à moyen.
- **Gain attendu** : faible à moyen.

### H12 — Un modèle par régime, ou un modèle unique

- **Sources** : S12, S2, S8, S10, E8, S28.
- **Essai** : définir le régime avec une information connue à `t` : tiers de volatilité, ou classes d'un mélange de gaussiennes à 3 états sur 4 ou 5 variables (S2). Le mélange est appris sur l'entraînement de chaque pli et refait à chaque pli (S2 signale qu'un apprentissage unique contamine un pli). Comparer : (a) un modèle unique avec le régime comme variable ; (b) un modèle par régime ; (c) une porte : ne trader que dans les régimes dont le `R` net de validation est positif ; (d) le vote de plusieurs modèles.
- **Sens. Sortie. Horizon** : ceux du signal filtré.
- **Heures** : toutes ; le régime et l'heure sont liés.
- **À balayer** : 2 ou 3 régimes ; définition du régime ∈ {volatilité ; mélange de gaussiennes}.
- **Annoncé** : porte « faible volatilité » : Sharpe 0,255 mais p = 0,182 (S12). Deux signaux à classification de régime et tenue de 60 à 75 minutes : t = 3,11 et 4,30 hors échantillon, win rate 61,54 % pour le second, avec les réserves de l'auteur (S2). Un modèle simple sur fenêtre courte peut battre un modèle complexe quand les conditions changent vite (S28).
- **Échecs connus** : le sens qui gagne dans un régime change d'une année à l'autre (S2 : −11,45 ; +8,35 ; −22,76 points) ; inversion complète entre entraînement et test (S8) ; moins de données par régime, donc plus de bruit ; plus d'essais à compter.
- **Coût de test** : moyen.
- **Gain attendu** : moyen.

### H13 — Prévoir l'amplitude plutôt que le sens, et s'en servir

- **Sources** : S4, S3, S12, S14, E4.
- **Mesure et usage** :
  - variance réalisée `RV` = somme des carrés des rendements à 1 minute du prix milieu sur la séance ; modèle HAR : `log RV(j) = b0 + b1 × log RV(j−1) + b2 × log(moyenne de RV sur 5 jours) + b3 × log(moyenne de RV sur 22 jours)` (S12, S4) ;
  - amplitude de la nuit (plus haut moins plus bas entre la clôture de la veille et l'ouverture de la séance) comme variable de plus (S4) ;
  - dans la journée : moyenne mobile exponentielle des rendements au carré, poids 0,05 (S3) ;
  - usages : (a) variables du modèle ; (b) porte d'entrée : ne trader que si l'amplitude prévue sur `H`, divisée par le spread, dépasse un seuil ; (c) barrières réglées sur l'amplitude prévue, contre barrières fixes en multiples du spread.
- **Sens** : aucun. L'amplitude ne dit pas le sens (S4).
- **Sortie. Horizon** : ceux du signal.
- **Heures** : toutes ; l'amplitude prévue doit être rapportée à l'heure.
- **À balayer** : seuil amplitude/spread ∈ {2, 3, 4, 6} ; barrières ∈ {fixes ; 1 ; 1,5 ; 2 fois l'écart-type prévu}.
- **Annoncé** : HAR : R² hors échantillon d'environ 0,62 contre 0,40 pour la moyenne sur 22 jours ; la nuit prévoit la séance (S4). La moyenne mobile exponentielle fait mieux qu'un grand modèle et que le HAR à 5 minutes (S3). Les modèles lourds n'ajoutent rien (S14, E4 ; LightGBM par quantiles −3,20 %, S4). Barrières réglées sur la volatilité : pas mieux sur cryptomonnaies (S10).
- **Échecs connus** : « avec l'avenir de l'amplitude seule, on ne peut rien encaisser » (S4) ; plus d'amplitude, c'est aussi plus de déclenchements mécaniques (H10).
- **Coût de test** : faible.
- **Gain attendu** : moyen (indirect : choix des moments, réglage des distances, variables).

### H14 — Horizon de l'étiquette différent de l'horizon du trade

- **Sources** : E2 (résumé et introduction seulement).
- **Essai** : entraîner le modèle sur des étiquettes d'horizon `H_e` ∈ {H/2 ; H ; 2H ; 3H}, ou sur la moyenne de plusieurs horizons, et le juger toujours sur le trade réel d'horizon `H`.
- **Sens. Sortie** : ceux du signal.
- **Heures** : toutes.
- **À balayer** : les quatre horizons d'étiquette ; chacun compte comme un essai.
- **Annoncé** : l'horizon d'étiquette qui entraîne le mieux diffère souvent de l'horizon d'évaluation (E2). Pas de chiffre lu.
- **Échecs connus** : un trou de purge plus long est nécessaire quand `H_e` augmente (S15) ; essais en plus.
- **Coût de test** : faible.
- **Gain attendu** : faible à moyen (source lue en résumé seulement).

### H15 — Sensibilité au délai d'entrée

- **Sources** : S4.
- **Mesure** : recalculer le `R` net de chaque signal, brut puis filtré, en retardant l'entrée de {0, 1, 2, 5, 10, 30 secondes ; 1, 2 minutes}.
- **Sens. Sortie. Horizon** : ceux du signal.
- **Heures** : toutes.
- **Lecture** : un avantage qui fond de moitié en moins d'une minute est un avantage de réaction ; il faut le savoir avant de compter dessus. Un avantage qui disparaît dès la première seconde sort de la réserve (règle du projet contre l'arbitrage de latence).
- **Annoncé** : +0,036 R à l'ouverture de la barre suivante ; +0,023 R après une minute (−35 %) ; +0,009 R après deux (−76 %) (S4).
- **Échecs connus** : « un opérateur qui met une demi-minute en a déjà perdu la moitié, et les frais absorbent le reste » (S4).
- **Coût de test** : faible.
- **Gain attendu** : moyen (diagnostic).

### H16 — Stabilité aux graines et aux plis : mêmes trades, mêmes variables

- **Sources** : S4, S5, S8, S34, S1, S26.
- **Mesure** : entraîner le même modèle avec K graines (K ≥ 10). Pour deux graines, indice de Jaccard = (trades pris par les deux) / (trades pris par au moins une). Mesurer aussi : la corrélation de rang de l'importance des variables d'un pli à l'autre ; le signe de l'effet de chaque variable en validation et en test.
- **Règle** : exiger un Jaccard moyen au-dessus d'un seuil, sinon ne décider que sur la moyenne des K modèles, et tester à nouveau la stabilité de cette moyenne.
- **Sens. Sortie. Horizon** : ceux du signal filtré.
- **Heures** : toutes.
- **À balayer** : seuil de Jaccard ∈ {0,5 ; 0,6 ; 0,7 ; 0,8} ; K ∈ {10, 30}.
- **Annoncé** : Jaccard de 0,370 à 0,408 : la règle change environ la moitié des trades quand la graine change (S4). AUC de 0,564 à 0,529 avec d'autres graines (S34). Deux contrats sur cinq changent de signe avec une autre graine (S5). La variable la plus importante change à chaque pli (S1). Les variables liées au sens changent de signe (S8). Le meilleur de plusieurs entraînements gonfle de 1 à 3 points (S26).
- **Échecs connus** : un verdict « réussi/raté » qui bascule entre 2 000 et 20 000 tirages du bootstrap (S34) : fixer au moins 10 000 tirages d'avance.
- **Coût de test** : moyen.
- **Gain attendu** : moyen (garde-fou).

### H17 — Cadence de ré-entraînement et longueur de la fenêtre, déclarées comme essais

- **Sources** : S12, S13, S28, E5, E6, S11.
- **Essai** : ré-entraîner tous les Δ ∈ {1 semaine, 1 mois, 3 mois, 6 mois, jamais} ; fenêtre ∈ {6, 12, 24 mois glissants ; croissante} ; poids des exemples ∈ {égaux ; plus forts pour le récent}. Chaque couple est un essai compté. Cadence fixe d'abord ; un déclenchement par alerte de dérive seulement en second.
- **Sens. Sortie. Horizon** : ceux du signal filtré.
- **Heures** : toutes.
- **Lecture** : on garde une cadence dont les voisines donnent un résultat proche. Un résultat qui n'existe qu'à une cadence est rejeté.
- **Annoncé** : mensuel 51,46 %, trimestriel 53,52 %, semestriel 51,57 % ; Sharpe −0,378 ; 0,226 ; −0,634 (S12). À 5-15 minutes, les 6 derniers mois pondérés vers le récent sont en tête ; l'effet passe de 3,72 % à 0,28 % puis 1,01 % (S13). Périodique devant réactif quand la dérive est brusque ou lente (E5). Dans S11 : 12 mois d'entraînement, 3 de validation, 3 de test, 16 plis gagnants sur 27.
- **Échecs connus** : fragilité à la cadence (S12) ; plus de données n'aide pas toujours (S13) ; détecteur de dérive aveugle aux dérives lentes (E5).
- **Coût de test** : élevé (beaucoup de ré-entraînements).
- **Gain attendu** : moyen. Conséquence pratique : dans MT5, le modèle embarqué est figé ; chaque ré-entraînement veut dire une nouvelle version du fichier du bot.

### H18 — Taille de position selon la probabilité, contre tout ou rien

- **Sources** : S9, S32, S34, S8.
- **Essai** : à partir de la même probabilité, comparer : (a) tout ou rien au-dessus du seuil ; (b) taille proportionnelle à la probabilité ; (c) taille donnée par le rang de la probabilité parmi les sorties du modèle sur l'entraînement (fonction de répartition empirique) (S9, S32) ; chaque variante avec et sans calibration.
- **Sens. Sortie. Horizon** : ceux du signal filtré.
- **Heures** : toutes.
- **À balayer** : les trois règles × calibré ou non ; plafond de taille fixé par les règles de risque du projet.
- **Annoncé** : sur données simulées, les méthodes apprises sur l'entraînement (répartition empirique, sigmoïde optimale) sont les meilleures au total ; la calibration aide surtout les règles fixes ; la formule de Kelly donne des tailles très fortes (S9). Sur CFD d'indices, une taille par tiers de probabilité a fait moins bien que la taille de base (S34).
- **Échecs connus** : S9 est entièrement simulé et sans frais ; avec un petit compte, la taille minimale d'un ordre limite la finesse du réglage (à vérifier sur le compte).
- **Coût de test** : faible.
- **Gain attendu** : faible à moyen. À traiter avec l'étape du risque plutôt qu'avec l'étape 4.

### H19 — Test de fuite sur du bruit pur, et réglage du trou de purge

- **Sources** : S15, S14, S34, S31, E18.
- **Mesure** : faire tourner **toute** la chaîne (variables → étiquettes → plis → modèle → seuil → résultat) sur des données où il n'y a rien à trouver : (a) étiquettes mélangées (T2) ; (b) série de prix rendue aléatoire en retournant chaque bougie d'une minute autour de son ouverture avec une chance sur deux. Résultat attendu : AUC 0,50, écart de `R` nul. Refaire avec un trou de {0 ; H/2 ; H ; H + τ ; H + 2τ ; H + 3τ}. Puis ajouter la variable canari (T3) : elle doit être trouvée.
- **Sens. Sortie. Horizon. Heures** : sans objet (contrôle de la chaîne).
- **Règle** : si la chaîne « trouve » quelque chose sur du bruit, il y a une fuite ; aucun vrai test n'est lancé avant correction. Le trou retenu est le plus petit qui ramène le bruit à zéro, majoré.
- **Annoncé** : plis mélangés : +0,318 au lieu de 0 ; trou nul : +0,340 ; trou de 8 : +0,023 ; trou de 16 et plus : 0 (S15). Canari : AUC 0,609 ; étiquettes mélangées : 0,504 (S34). Fuite corrigée : de +6 387 419 % à −27,97 % (E18).
- **Échecs connus** : normalisation apprise sur tout l'échantillon, étiquettes qui se chevauchent (S14).
- **Coût de test** : faible.
- **Gain attendu** : élevé (garde-fou ; à faire avant tout le reste).

### H20 — Audit de falsification : la chaîne entière sur des marchés fabriqués sans avantage

- **Sources** : S14, S4, S3, S42 (qui utilise la variante (e) : chaque bougie d'une minute retournée au hasard).
- **Mesure** : construire des séries d'une minute sans avantage possible : (a) bruit blanc ; (b) volatilité à régimes ; (c) rebond bid/ask (prix milieu au hasard, transactions tantôt au bid, tantôt à l'ask) ; (d) volatilité en grappes de type GARCH ; (e) vraies bougies retournées au hasard, qui gardent les heures, la volatilité et le spread réels. Lancer la recherche complète K fois (K ∈ {1, 10, 50, 100}) et compter combien de fois elle annonce une découverte.
- **Sens. Sortie. Horizon. Heures** : sans objet.
- **Règle** : le taux de fausses découvertes doit rester au niveau annoncé (5 %). Sinon, durcir les critères jusqu'à ce que ce soit le cas, avant de regarder les vraies données.
- **Annoncé** : le meilleur de 50 essais paraît significatif dans 92,3 % des cas, le meilleur de 100 dans 99,9 % ; la mesure en marche en avant reste à environ 0,80 (S14). Avec des critères trop faibles, des règles placebo passaient tout ; après correction, 0 sur 300 (S4). Les grands modèles donnent des avis de même taille sur du bruit (S3).
- **Échecs connus** : un marché fabriqué trop simple laisse passer des fuites qui tiennent aux vraies données (heures, spread) : d'où la variante (e).
- **Coût de test** : moyen.
- **Gain attendu** : élevé (garde-fou).

### H21 — Compter les essais : barre mobile, DSR, PBO, règles placebo

- **Sources** : S17, S18, S16, S14, S4, E9, E11.
- **Mesure** : garder le tableau des gains nets par jour de **toutes** les variantes essayées (une colonne par variante). En tirer :
  - le PBO par le calcul CSCV, avec S ∈ {8, 10, 16} blocs (S18) ;
  - la barre du « meilleur par hasard » : `B = racine(max(V, V_plancher)) × K(N)`, avec la formule de `K(N)` du 2.7 ; plancher de variance fixé d'avance, barre qui ne redescend jamais, doublons refusés (S16) ;
  - le nombre effectif d'essais indépendants (S16, S4, S14) ;
  - le DSR du candidat retenu (S17) ;
  - un lot de règles placebo sans aucun sens passé par la même chaîne : le meilleur vrai candidat doit dépasser nettement le meilleur placebo (S4).
- **Sens. Sortie. Horizon. Heures** : sans objet.
- **Seuils** : PBO au-dessus de 0,05 → rejet (seuil habituel proposé par S18) ; à durcir ou assouplir une seule fois, avant de voir les résultats.
- **Annoncé** : Sharpe de 2,5 sur 5 ans non significatif une fois les essais comptés (S17) ; PBO de 74 % sur un exemple sur-optimisé (S18) ; 100 candidats = 6 à 8 essais indépendants ; 36 recherches sur 37 sans découverte certifiable quand la barre est dans la boucle (S16) ; meilleur t réel 4,18 contre 4,01 pour le meilleur placebo (S4).
- **Échecs connus** : essais cachés (le PBO est alors sous-estimé) (S18) ; essais presque identiques qui font baisser la barre (S16) ; le PBO ne voit ni les frais faux ni les fuites (S18) ; regarder en continu sans correction (94,5 % de faux franchissements, E9).
- **Coût de test** : moyen.
- **Gain attendu** : élevé (garde-fou ; conditionne le droit d'annoncer un résultat).

### H22 — Puissance avant le test : ce que le test peut voir

- **Sources** : S4, S3, S8, S31.
- **Mesure** : avant chaque test, écrire l'effet plausible (en R net par trade) et calculer le plus petit effet que le test peut voir avec 80 % de puissance : `MDE80 ≈ 2,8 × écart-type de R / racine(n)`, où `n` est le nombre de trades **indépendants** (un jour entier de trades liés compte pour moins que leur nombre). Cette formule est l'approximation statistique habituelle ; elle ne vient pas d'une source lue et doit être vérifiée par simulation dans le code.
- **Sens. Sortie. Horizon. Heures** : sans objet.
- **Règle** : si l'effet plausible est plus petit que le MDE80, le test n'est pas lancé (S4). Cela vaut surtout pour la zone de contrôle, où chaque regard est compté.
- **Exemples (calculs faits ici)** : avec un écart-type de 1,6 R (valeur mesurée dans S4), 750 trades voient 0,16 R ; 3 000 trades voient 0,08 R ; 10 000 trades voient 0,045 R. Pour voir un avantage de 0,05 R par trade, il faut environ 8 000 trades indépendants, ou environ 3 100 si l'écart-type est de 1 R.
- **Annoncé** : un avantage de 0,13 écart-type par trade est reconnu 99 % du temps avec 750 trades ; 0,065 écart-type, 55 % du temps (S4). Une stratégie à 77 trades par an n'était « pas décidable à l'échelle d'une vie humaine » (S4). 4 968 événements ≈ 90 observations indépendantes (S8).
- **Échecs connus** : compter des trades qui se chevauchent comme indépendants (S8) ; conclure « pas de signal » d'un test qui ne pouvait rien voir (S31, S3).
- **Coût de test** : faible.
- **Gain attendu** : élevé. C'est aussi un argument pour beaucoup de trades par jour : plus de trades indépendants, des tests qui voient plus fin.

### H23 — Seuil mobile par quantile : tenir un nombre de trades par jour et ne prendre que les scores extrêmes

- **Sources** : S39 (résultat positif), S40, S14 ; prudence : S41, S42.
- **Signal** : un modèle donne un score `p(t)` à chaque occasion (ou à chaque clôture de minute). Chaque jour `D`, calculer `haut(D)` = quantile `q` et `bas(D)` = quantile `1 − q` des scores des `ℓ` jours de cotation précédents (jamais ceux du jour). Achat si `p ≥ haut(D)`, vente si `p ≤ bas(D)`, sinon rien. Pas de trade s'il y a moins de 10 jours ou 1 000 scores d'historique.
- **Pour un filtre de signaux (H1)** : un seul quantile, sur `EV_R(p)` : on prend les meilleurs `x %` des occasions, à condition que `EV_R(p) > 0`.
- **Sortie** : deux versions : (a) sortie au temps, 5 ou 10 minutes (celle de S39) ; (b) triple barrière en multiples du spread (H5).
- **Sens** : les deux ; résultats séparés achat / vente.
- **Horizon** : 5, 10, 15, 30 minutes.
- **Heures** : séance américaine et séance européenne à part, avec un quantile calculé par séance ; sur un indice, les scores d'une nuit calme ne se comparent pas à ceux de l'ouverture (choix fait ici, S39 porte sur un marché ouvert en continu).
- **À balayer** : `ℓ` ∈ {14, 21, 28, 60 jours} ; objectif de trades par jour ∈ {3, 5, 10, 20, 40}, qui fixe `q` sur l'entraînement ; témoin : seuil fixe donnant le même nombre de trades sur l'entraînement.
- **À afficher** : la courbe « trades par jour → win rate, R net, gain total », avec IC par blocs de jours ; c'est elle qui répond à la question du projet.
- **Annoncé** : 10,4 à 11,0 trades par jour, win rate 57,8 à 63,3 % avec une AUC générale de seulement 0,53 ; nombre de trades stable dans 26 trimestres sur 28 ; choisir `q` d'après le win rate d'entraînement n'apporte au plus que 0,26 point de mieux que de viser seulement le nombre de trades (S39).
- **Échecs connus** : cryptomonnaies avec volume et flux d'ordres, et l'avantage de l'Ether sur Bitcoin disparaît presque sans ce flux ; pas de spread à l'entrée ; un gain minuscule compte comme un gain ; sur US100, un LightGBM très surveillé ne bat pas le hasard (S41) ; saut des scores → trop de trades pendant 1 à 2 mois (S39), donc plafond de trades par jour obligatoire ; piloter le seuil sur le win rate récent tue l'activité (S39).
- **Coût de test** : faible pour la règle de seuil, moyen avec le modèle.
- **Gain attendu** : moyen pour la règle de seuil (nombre de trades stable), incertain pour le win rate. C'est la seule piste lue qui vise à la fois beaucoup de trades et un win rate élevé ; la preuve manque sur indices.

### H24 — Une troisième réponse : « le mouvement ne paiera pas les frais »

- **Sources** : S40, S39 (résultat contraire), S11, E24.
- **Essai** : étiquette à trois classes sur l'horizon `H` : hausse si le mouvement dépasse `+k × spread`, baisse s'il est sous `−k × spread`, sinon « rien ». Trade seulement si la classe hausse (ou baisse) dépasse le seuil. Comparer à deux classes, avec et sans abstention.
- **Sortie** : au temps `H`, ou triple barrière.
- **Sens** : les deux. **Horizon** : 5 à 30 minutes. **Heures** : toutes, par séance.
- **À balayer** : `k` ∈ {1, 2, 3, 4} ; `H` ∈ {5, 10, 15, 30 minutes}.
- **Annoncé** : à 0,3 tick de glissement, les forêts à trois classes avec abstention sont les meilleures du tableau (Sharpe 0,57 et 0,35), les mêmes sans abstention sont entre −0,10 et −1,46 (S40). À l'inverse, retirer les petits mouvements de l'entraînement a fait perdre 0 à 2,9 points de win rate (S39).
- **Échecs connus** : le modèle peut apprendre surtout la volatilité (la classe « rien » est facile à prévoir) sans rien savoir du sens (2.12) ; toutes les LSTM négatives (S40).
- **Coût de test** : faible.
- **Gain attendu** : faible à moyen ; les deux sources se contredisent.

### H25 — Les pertes se suivent-elles ? Trades et journées perdantes

- **Sources** : E26 ; demande de la fiche de l'étape 4.
- **Mesure** : (a) part de trades perdants après une perte, après deux pertes, contre la part générale, avec IC par blocs de jours ; (b) après la n-ième perte de la journée, R net moyen des trades restants ; (c) les mêmes mesures après avoir mélangé l'ordre des trades à l'intérieur d'une même heure et d'un même niveau de volatilité ; (d) ajouter au modèle les variables « résultat récent du signal » (partie 5) et mesurer le gain de Brier.
- **Règle à tester ensuite seulement si (a) ou (b) montre un effet** : arrêt après `n` pertes ou après `−X` R dans la journée.
- **Sens. Sortie. Horizon** : ceux du signal. **Heures** : toutes ; donner l'heure où la journée bascule.
- **À balayer** : `n` ∈ {2, 3, 4, 5} ; `X` ∈ {2, 3, 5} R.
- **Annoncé** : sur 3 447 trades et 1 493 jours, 43,0 % de pertes en général, 41,3 à 44,6 % après une perte ; les trades suivant la deuxième perte du jour restent gagnants en moyenne (E26 ; source faible).
- **Échecs connus** : sur petit échantillon, on voit des séries partout (E26) ; une règle d'arrêt se juge contre un arrêt au hasard de même fréquence (T1), et reste une protection du compte même si elle ne rapporte rien.
- **Coût de test** : faible.
- **Gain attendu** : faible pour le gain, utile pour le risque.

### H26 — Entraîner sur plusieurs indices, trader un seul

- **Sources** : S39 ; S42 dit ne pas l'avoir testé ; S24 pour la perte sur de nouvelles données.
- **Essai** : (a) modèle entraîné sur l'indice choisi seul ; (b) entraîné sur plusieurs indices avec des variables sans unité (multiples du spread, de l'ATR, de l'écart habituel à la même heure) ; (c) comme (b), avec un poids plus fort pour l'indice choisi. Test toujours sur l'indice choisi, avec ses propres frais.
- **Sens. Sortie. Horizon. Heures** : ceux du signal.
- **À balayer** : nombre d'indices ∈ {1, 3, 6} ; poids de l'indice choisi ∈ {1, 3}.
- **Annoncé** : l'entraînement commun Bitcoin + Ether a donné +0,5 à +0,7 point à l'Ether et a dégradé Bitcoin (S39).
- **Échecs connus** : deux indices qui bougent ensemble ne doublent pas l'information : la purge et les IC doivent se faire par jour, tous indices ensemble (déduit de S8 et S15) ; horaires d'ouverture différents.
- **Coût de test** : moyen.
- **Gain attendu** : moyen : c'est le moyen le moins cher d'avoir plus d'exemples, alors que le manque de données revient dans S1, S8 et S31.

### H27 — Audit des horodatages : décaler toutes les variables d'une minute

- **Sources** : S43, S41, E21.
- **Mesure** : (a) refaire le test avec toutes les variables retardées d'une minute, puis avec chaque groupe retardé seul (unité de temps plus grande, autres indices, calendrier) ; (b) modifier les prix **après** `t` et vérifier que les variables à `t` ne changent pas ; (c) vérifier l'heure du serveur contre les horaires officiels, y compris les semaines où l'heure d'été n'est pas la même aux États-Unis et en Europe ; (d) alarme : win rate au-dessus de 65 % **et** facteur de profit au-dessus de 2,5 → recherche de fuite avant toute autre chose (seuils de S41 et S43 ; à lire avec `p_min`, car un petit `rr` donne un win rate élevé sans fuite).
- **Sens. Sortie. Horizon. Heures** : sans objet.
- **Lecture** : un résultat qui s'effondre avec une minute de retard est soit une fuite, soit un avantage de vitesse (H15). Dans les deux cas, on ne peut pas compter dessus.
- **Annoncé** : une variable mal alignée de trois heures : AUC 0,75, puis 0,482 une fois alignée ; modèle US30 : AUC 0,64 → 0,50, et de 6 fenêtres réussies sur 6 à 0 sur 6 (S43). Filtre XGBoost de cassures : win rate 58,6 % et +0,597 R, puis 35,1 % et −0,020 R quand les bougies d'unité supérieure non terminées sont retirées (E21).
- **Échecs connus** : corriger le jeu de données sans ré-entraîner le modèle déjà déployé (E21).
- **Coût de test** : faible.
- **Gain attendu** : élevé (garde-fou, à lancer avec H19).

### Ordre de test conseillé

1. **Avant tout** : H19 (fuite sur bruit pur, canari), H27 (horodatages) et H20 (marchés fabriqués). Tant que la chaîne « trouve » quelque chose là où il n'y a rien, rien d'autre n'a de valeur.
2. **Sur chaque signal de base de l'étape 3** : H3 (étiquette, test sans paramètre, miroir, dérive) puis H2 (référence naïve). Un signal dont le gain brut n'est pas au-dessus de zéro ne reçoit pas de filtre.
3. **Avant chaque test** : H22 (puissance). **Pendant tout le travail** : H21 (journal et compte des essais).
4. **Le filtre** : H1, avec H8 (calibration), H9 (seuil) et H23 (seuil mobile, courbe trades par jour contre win rate). Commencer par une régression logistique et un petit LightGBM parti de la probabilité naïve corrigée.
5. **Solidité** : H16 (graines), H10 (volatilité), H15 (délai), H4 (entrée ou sortie ?).
6. **Comparaisons demandées par la fiche de l'étape 4** : H7 (familles de modèles), H6 (bout en bout), H5 (l'IA trouve ses entrées), H12 (modèle par régime), H25 (journées perdantes).
7. **Réglages de second rang** : H26 (plusieurs indices), H24 (trois classes), H13 (amplitude), H11 (poids), H14 (horizon d'étiquette), H17 (ré-entraînement), H18 (taille).
8. **En dernier, seulement si un filtre passe tout ce qui précède** : export ONNX et exécution dans MT5 (2.13).

---

## 4) Échecs et pièges documentés

### 4.1 L'IA n'apporte rien (comparaisons honnêtes)

| Ce qui a été essayé | Résultat | Source |
|---|---|---|
| Prévoir le sens de la séance, micro-future Nasdaq, arbres et LSTM | 50,0 à 50,9 %, aucun test significatif | S1 |
| Cinq grands modèles pré-entraînés, futures Nasdaq et S&P | 0 case sur 160 | S3 |
| LightGBM sur occasions de retour en zone de valeur, future Nasdaq | Pas mieux que `1 / (1 + rr)` | S4 |
| LightGBM, 37 variables, CFD US100 et US500 | +0,26 pb (t = 0,16) et −3,60 pb par trade | S41 |
| Ridge et XGBoost, 98 variables, sept CFD d'indices + trois marchés | −1,4 à −1,6 pb net par trade ; 0 sur 79 | S42 |
| Méta-étiquetage, cinq futures chinois | AUC autour de 0,5 ; aucun IC n'exclut zéro | S5 |
| Méta-étiquetage, onze futures en journalier | Sharpe de 4,62 à 0,74 : le filtre a retiré les bons trades | S8 |
| Filtre LightGBM sur trois signaux simples | +0,035 à +0,067 R, tous les IC contiennent zéro | S33 |
| Filtre sur stratégie à règles, CFD d'indices | AUC 0,564 (IC 0,498 à 0,630), 0,529 avec d'autres graines | S34 |
| XGBoost et CatBoost en filtre, un instrument | AUC 0,49 à 0,51 | S31 |
| Classifieur de journées agitées, micro-future Nasdaq | Repère de vraies journées à part (4,4 % des jours), mais 0 stratégie sur 8 passe | E27 |

### 4.2 Pièges qui fabriquent un faux bon résultat

1. **Donnée du futur par mauvais alignement** : bougie d'une unité de temps plus grande pas encore fermée, autre marché décalé de quelques heures (S43, E21). C'est la cause la plus citée par les praticiens. Garde-fou : H27.
2. **Plis mélangés, étiquettes qui débordent, normalisation sur tout l'échantillon** (S15, S14). Garde-fou : H19.
3. **Entrée et sortie dans la même bougie** : sur des bougies de 5 minutes, 78,6 % des trades d'une stratégie VWAP se dénouaient dans la bougie d'entrée, et 71,7 % de ces gains avaient l'objectif touché **avant** l'entrée ; au vrai chemin des prix, plus rien (E21). Le test sur marché mélangé ne voit pas ce défaut. Garde-fou : simulation au tick, déjà prévue au projet.
4. **Le meilleur de beaucoup d'essais** : 92,3 % de faux « significatifs » avec 50 essais (S14) ; une règle à t = 3,31 après 7 343 tests tombe à t = 0,61 sur la période gardée de côté (S42) ; environ 155 000 faux survivants sur 621 000 variantes (S43). Garde-fou : H21.
5. **La géométrie prise pour de l'intelligence** : AUC de 0,75 sans aucun savoir (S4). Garde-fou : H2.
6. **La hausse de l'indice prise pour de l'intelligence** : « toujours acheteur » égale ou bat le modèle (S41, S43, S3). Garde-fou : H3.
7. **Win rate lu sans son seuil de rentabilité** : un robot UK100 gagnait 64,5 à 66,3 % du temps en réel et perdait, car avec un rapport gain/perte de 0,48 il fallait 68 % (S43).
8. **Ré-équilibrage des classes** : probabilités faussées (S37, E16). **Isotonique sur trop peu de points** : Brier dégradé (S4).
9. **Meilleure graine, meilleure cadence, meilleur λ** : résultats qui n'existent qu'à un réglage (S8, S12, S11, S34).
10. **Frais oubliés ou faux** : de +73,5 % à −64 % par an (S11). L'erreur inverse existe : un modèle de spread 29 fois trop cher aurait tué de bonnes idées (E21).
11. **Chiffres trop beaux dans un article** : E24 annonce sur le future CSI 300 à la minute un R² hors échantillon de 0,982, 96,2 % de bonnes directions et un Sharpe de 10 dans son résumé, puis 59,2 % et un Sharpe de 1,21 dans son test de trading. Un tel R² apparaît d'habitude quand on prévoit le niveau du prix, pas son changement (lecture faite ici). Source non utilisée.

### 4.3 Pièges propres à la mise en service

- **Le robot ne trade plus** : un modèle propre et un seuil réglé sur un modèle qui fuyait → 0 trade (S43 : de 213 trades à 0). Le nombre de trades par jour attendu doit être surveillé comme le gain.
- **Le robot trade trop** : quand la volatilité ou les scores sautent (S14, S39). Garde-fou : plafond de trades.
- **Écart entre Python et MT5** : valeurs absurdes après export (E22), précision simple contre double (E23), variables recalculées autrement (S38). Garde-fou : test d'égalité ligne par ligne.
- **Avantage qui vit une minute** : −35 % après une minute de retard, −76 % après deux (S4).
- **Plus de trades n'arrange pas un signal nul** : 245 000 trades de scalping, meilleur cas brut +0,0198 R sans aucun frais, t = 1,87 (E21).

---

## 5) Variables utiles pour le modèle d'IA (features)

Règles : chaque variable est connue à la clôture de la minute **avant** la décision ; elle est écrite sans unité (multiple du spread, de l'ATR, ou rang par rapport aux jours passés à la même heure) ; elle est tournée dans le sens du trade quand elle a un sens. Toutes sont calculables avec les ticks bid/ask, sauf mention. Aucune source ne prouve que l'une d'elles donne le sens sur un indice : la liste sert à tester, par groupes, du plus simple au plus riche.

**A. Géométrie et coût (toujours présentes)**
1. `rr`, et `logit(p0c)` comme point de départ du modèle (S4, S37).
2. Distance du stop en spreads et en ATR ; `coût_R` (S4).
3. Limite de temps `H` rapportée à la volatilité : distance de l'objectif / (écart-type 1 minute × racine de `H`) (déduit de S4).

**B. Volatilité et amplitude (le mieux prévu)**
4. Volatilité réalisée sur 5, 15, 30, 60 minutes, et depuis l'ouverture, rapportée à la valeur habituelle à la même heure (S41, S14).
5. Moyenne mobile exponentielle des rendements au carré, poids 0,05 (S3).
6. Prévision HAR de la séance ; amplitude de la nuit (S4, S12).
7. Rapport ATR court / ATR long ; ATR de la séance précédente (S1, S41).

**C. Mouvement récent**
8. Rendements sur 1, 5, 15, 30, 60, 120 minutes, divisés par la volatilité (S3, S41).
9. RSI sur 14, 30, 60, 120 minutes : variables les plus utilisées sur les trades pris de S39 (cryptomonnaies).
10. Somme des 20 derniers rendements d'une minute (ridge de S3).

**D. Position**
11. Place dans l'amplitude du jour ; distance au plus haut, au plus bas, à l'ouverture (S1, S41).
12. Distance à la moyenne pondérée par le temps (TWAP) ; le VWAP demande un volume que nous n'avons pas (S41).
13. Distance entre le prix d'entrée et la moyenne mobile 20, pente de cette moyenne, taille du repli : les trois premières variables du filtre de S6.
14. Profondeur et durée de l'excursion avant un retour (S4 : l'espérance monte avec la profondeur, constat fait après coup).
15. Écart d'ouverture (gap), rendement des 30 premières minutes (S1, E27, S41).

**E. Temps et calendrier**
16. Heure en sinus/cosinus ou minutes depuis l'ouverture, jour de la semaine (S10, S4, S41).
17. Minutes depuis et avant la prochaine grande annonce ; jour de décision de la Fed, d'inflation, d'emploi (S41, S4). Demande un calendrier embarqué dans le robot.

**F. Autres indices**
18. Rendement sur 5 et 30 minutes d'un second indice, et écart normalisé entre les deux (S41 : US500 pour US100, 5e plus utile ; S39 : variable croisée parmi les premières). Demande un alignement strict des heures (S43).

**G. Ticks et spread**
19. Spread du moment / spread habituel à cette heure ; nombre de ticks par minute rapporté à l'habitude (demandé par la fiche de l'étape 4 ; aucune source de cette famille ne l'a testé sur CFD ; S42 prévient que le volume de ticks est souvent absent ou peu fiable dans ses données).
20. Part des ticks à la hausse sur 1 et 5 minutes (remplaçant très approché du flux d'ordres ; non testé dans les sources lues).

**H. Le signal lui-même**
21. Type du signal de base, sens, nombre de signaux déjà donnés dans la journée.
22. Résultat des derniers trades du signal, **clos avant `t`** seulement (H25 ; E26 n'y trouve rien).

**I. Régime**
23. Tiers de volatilité, ou classe d'un mélange de gaussiennes appris sur l'entraînement (S2, S12). À utiliser comme variable, pas comme règle de sens.

**À écarter ou à surveiller** : numéro du jour ou niveau brut du prix (le modèle apprend la période) ; variables dont l'effet change de signe d'un pli à l'autre (S8) ; toute variable qui domine soudain le modèle (S43, E21) ; volume réel, carnet d'ordres, positions ouvertes, VIX en direct (non disponibles dans nos données, et sans apport dans S41 pour le carnet du future et l'écart future-CFD).

**Témoins à ajouter au modèle** : une colonne de bruit pur (toute variable classée dessous est retirée) et, dans un essai séparé, la variable canari (S31, S34).

---

## 6) Pistes non trouvées ou non vérifiées

- **Aucune source lue ne montre un filtre d'IA qui améliore de façon prouvée un scalping sur CFD d'indice.** S34, S41 et S42 sont les plus proches ; toutes les trois sont négatives ou non concluantes. Aucune ne descend sous 30 minutes entre deux décisions, sauf erreur : le vrai scalping de 1 à 10 minutes sur CFD d'indice reste **non testé** dans ce que nous avons lu.
- **S39 sur un indice** : aucune réplication trouvée de sa règle hors cryptomonnaies.
- **TCN** : un seul chiffre sur un future d'indice (E25, extraits). Un article sur les actions du CSI 300 existe (https://doi.org/10.1109/mlccim60412.2023.00048), résumé seul, sans chiffre lu.
- **CatBoost** : pas de comparaison trouvée sur indices en intrajournalier ; seulement S22 (données générales) et S31 (résultat nul).
- **Livre de López de Prado** (*Advances in Financial Machine Learning*) : non lu ; ses méthodes sont décrites ici à travers S7, S9, S10, S17 et S18. Embargo et CPCV : S15 et E15 (en partie).
- **CPCV contre marche en avant** : désaccord non tranché (E15 contre S15).
- **Bon régime de volatilité** : les sources se contredisent (S12 et S39 plutôt calme, S10 et E8 plutôt agité).
- **Calibration en ligne, seuil conforme** : vu seulement à travers S39. Un article sur l'abstention pour la rotation de facteurs (Y. Guo, https://doi.org/10.2139/ssrn.7021298) n'a été vu qu'en résumé : Sharpe de 0,55 à 0,78 quand le modèle a le droit de ne pas trader ; pas de l'intrajournalier.
- **Fréquence de ré-entraînement pour un horizon de quelques minutes sur indice** : rien trouvé de direct ; S13 (actions) et S39 (chaque trimestre) sont les plus proches.
- **Formules du DSR (S17) et de S20** : abîmées à l'extraction ; à reprendre dans une version lisible avant de coder.
- **Tableaux de S7 et de S39** : non lisibles ; seuls les chiffres cités dans le texte sont repris.
- **Relevés de compte réels** d'un scalping avec IA sur CFD d'indice : aucun trouvé, sauf les échecs racontés par S43.
- **Exécution chez Fusion** (glissement, taille minimale, vitesse du modèle ONNX dans MT5) : non traité par les sources ; à mesurer sur le compte.

