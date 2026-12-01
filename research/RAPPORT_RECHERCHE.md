# Rapport de recherche (phase 1, décembre 2026)

**126 sources listées** dans `research/sources.csv`, dont environ **110 réellement lues** :
- 23 articles scientifiques lus en entier ;
- 36 textes de praticiens, de régulateurs et de retours d'expérience ;
- 54 pages de documentation MQL5, IC Markets et banques centrales.

Le reste a été lu sous forme de résumé seulement ou n'a pas pu être ouvert ; c'est indiqué dans chaque fichier de notes. Aucune vidéo n'a été « regardée ». Trois podcasts ont été pris en compte par leurs notes d'émission seulement, car aucune transcription n'était accessible. Myfxbook, Forex Peace Army, ForexFactory et Reddit ont bloqué la lecture automatique : aucun de leurs chiffres n'est utilisé.

Notes détaillées :
- `research/notes_A_science.md` : science, 33 sources ;
- `research/notes_BC_practice.md` : praticiens et retours d'expérience, 39 sources ;
- `research/notes_DEF_tech_broker_context.md` : technique MQL5, IC Markets et contexte de marché, 54 sources.

## 1. Résumé

1. **L'hypothèse du robot est l'une des mieux documentées du Forex.** L'euro tend à baisser face au dollar pendant les heures européennes. Cinq équipes indépendantes l'ont mesuré, de 1977 à 2026 : Cornett et al. 1995, Ranaldo 2009, Breedon & Ranaldo 2013, Krohn et al. 2024 et une réplication 2003-2026.
   - L'explication est économique : les acteurs locaux vendent leur devise pendant leurs heures, et les banques couvrent la demande de dollars jusqu'aux fixings.
   - L'effet a **diminué de moitié environ** depuis sa publication : de 4 points de base par jour (1999-2005) à environ 1,8 pb par séance (2003-2026). C'est cohérent avec McLean & Pontiff (−26 à −58 % après publication).
2. **Les frais décident de tout.** Avec les frais d'un serveur institutionnel, seul l'EURUSD restait rentable (Breedon & Ranaldo). Avec le spread affiché complet, la stratégie brute de Krohn et al. perd de l'argent.
   - Le robot ne vit pas de la tendance brute. Il vit de **meilleurs points d'entrée** (rebonds étirés) dans une fenêtre où la tendance est favorable.
   - Coût aller-retour visé : 1 pip maximum. IC Markets Raw est à environ 0,8 pip (0,1 pip de spread + 6,50 € de commission par lot).
3. **L'effet se retourne au fixing BCE** (14 h 15 heure de Paris = 15 h 15 heure serveur). La séance américaine est favorable à l'euro. La fin des entrées à 15 h est donc juste ; il ne faut pas l'allonger.
4. **Un win rate de plus de 80 % n'est pas un objectif sain.**
   - Il s'obtient avec un gros stop et un petit gain, donc une asymétrie négative : une perte efface 6 à 10 gains.
   - Les systèmes « 90 % de réussite » vendus au détail sont presque toujours des grilles ou des martingales. Exemples : Waka Waka, de +400 % à 0 en 3 jours ; 19 % de 43 EA « or » populaires ruinés.
   - Le vainqueur de l'expérience Alpha Arena (IA contre marché réel) avait 25-30 % de trades gagnants. 4 grands modèles d'IA sur 6 ont perdu de 30 à 63 % en 17 jours.
5. **Les backtests prédisent mal le rendement, mais bien le risque.**
   - Sur 888 stratégies Quantopian, le Sharpe du backtest explique environ 2 % du Sharpe réel ; la volatilité (R² 0,67) et le drawdown (0,34) se transmettent.
   - Il faut s'attendre à une baisse de 25 à 60 % hors échantillon.
   - Il faut dimensionner le risque sur le drawdown Monte Carlo p95, qui vaut environ **1,5 à 2,5 fois le drawdown du backtest**.
6. **Rendements réalistes.**
   - Les régulateurs (CFTC, AMF, FCA) considèrent les promesses de 5 à 15 % par mois comme un signal d'escroquerie.
   - Les fonds professionnels font 10 à 20 % par an. Viser 50 % par an ou plus rapproche le risque de ruine de 1 (Clenow).
   - 73,46 % des comptes CFD de particuliers perdent de l'argent chez IC Markets EU.
7. **Crypto 7j/7.** Les effets d'heure et de jour sur le **rendement** du bitcoin ne persistent pas. Seuls la **volatilité** et la liquidité ont des cycles fiables. Les avantages intrajournaliers publiés (3 à 10 pb) sont inférieurs aux frais d'un particulier.

## 2. Ce qui a des preuves (niveau)

| Idée | Niveau | Utilisation dans le robot |
|---|---|---|
| Faiblesse de l'euro en séance européenne (A01, A02, A03, A05) | A : 4 revues à comité de lecture + 1 réplication | Sens VENTE, fenêtre 8 h-15 h serveur |
| Retournement au fixing BCE et en séance US (A03, A01) | A | Plus d'entrée après 15 h ; sortie au plus tard à 17 h |
| Pas de martingale ni de grille : la mise après une perte transforme le surapprentissage en pertes (A10) | A | Mise fixe en % du capital, SL sur chaque trade |
| Ciblage de volatilité : moins de queues, pas plus de Sharpe en devises (A19, A20) | A | Stop en multiples d'ATR, filtre de volatilité |
| Sharpe dégonflé, PBO, t > 3 pour un nouveau filtre (A11, A12, A13) | A | `outils/validation.py`, journal des essais |
| Regroupement d'ordres sur les niveaux ronds (A06) | A | Testé : **instable** sur nos données (voir journal) |
| Prolongement des sur-réactions journalières (A08, A09) | A | Testé (veto jour de forte hausse) : **sans effet** sur 19 ans |
| Incubation 6-12 mois, réconciliation des trades, règle d'arrêt (B07, B09, B10) | B | `docs/SURVEILLANCE.md` |

## 3. Ce qui échoue (et pourquoi)

Les 15 causes d'échec en réel les plus citées sont détaillées dans `notes_BC_practice.md`, section 2. Les principales :
- surapprentissage et essais non comptés ;
- frais supérieurs à l'avantage ;
- écart d'exécution (spread, glissement, ticks réels) ;
- changement de régime ;
- grilles et martingales ;
- levier excessif ;
- asymétrie négative des « win rates » élevés ;
- news ;
- faux historiques et biais du survivant ;
- objectifs de rendement irréalistes ;
- absence d'incubation et de règle d'arrêt ;
- marketing « IA ».

## 4. Pièges ajoutés à la liste noire (§10)

- **Semaines de décalage horaire** : du 14 au 28 mars 2027, l'heure d'été est active aux États-Unis mais pas en Europe. Le serveur passe à GMT+3 et l'ouverture de Londres tombe à 11 h serveur. Même chose fin octobre et début novembre. Le robot travaille en heure serveur, avec les mêmes horaires que le backtest : rien à changer, mais à savoir.
- **Calendrier MT5 absent du testeur** (erreur 4014). Le robot utilise une table des décisions de la Fed (2007 → mars 2027), complétée en direct par le calendrier.
- **MT5 compte chaque clôture partielle comme un « trade »**, ce qui fait monter le win rate affiché : 78,5 % au lieu de 74 % par position.
- **Exécutions démo plus favorables qu'en réel.**

## 5. Hypothèses candidates classées

| Rang | Hypothèse | Source de l'avantage | Horizon | Sensibilité aux frais | Verdict après test |
|---|---|---|---|---|---|
| 1 | Vente de rebonds étirés EURUSD en séance européenne (v10) | Flux et inventaire, faiblesse de l'euro en heures européennes | 15 min à 9 h | Forte (avantage d'environ 0,09 R ≈ 2-3 pips par trade) | **Retenue**, validée par walk-forward |
| 2 | Profil haute précision (encaissement à +0,7 R) | Même source, sortie plus tôt | idem | Plus forte | Option, −11 % de gain par an |
| 3 | Veto des jours de forte hausse de l'euro | Prolongement des sur-réactions | jour | – | Rejetée (sans effet sur 19 ans) |
| 4 | Niveaux ronds (Osler) | Microstructure des ordres | minutes | – | Rejetée (signe inversé après 2018) |
| 5 | Module BTC 7j/7 (saisonnalité, cassure, contre-tendance) | Aucune source robuste pour le rendement | heures | Très forte | Rejetée : aucune variante positive hors échantillon |
| 6 | Méta-étiquetage par apprentissage automatique | Filtrer les signaux | – | – | Déjà testé en v5-v6 (AUC 0,52-0,54) : trop faible |

## 6. Plages de paramètres justifiées

| Paramètre | Plage | Justification |
|---|---|---|
| Fenêtre d'entrée | 8 h-15 h serveur, sortie ≤ 17 h | Littérature : de l'ouverture européenne au fixing BCE (15 h 15 serveur) |
| Stop | 2,5 à 3,5 ATR(14) H1 | Plateau : tous les voisins rentables |
| RSI(3) mini | 60 à 75 | Plateau |
| Écart Bollinger mini | 1,0 à 2,0 | Plateau |
| Coût aller-retour maximal | ≤ 1 pip | A01, A03, A05 ; le PF reste à 1,36 avec +50 % de frais |
| Mise par position | 0,20 à 0,50 % (jusqu'à 10 positions liées par jour) | Monte Carlo par journées (voir VALIDATION) |

## 7. Questions ouvertes

- Le veto « jour de forte hausse » améliore 2026 (+0,04 à +0,08 R par trade sur 200 à 250 trades) mais rien sur 19 ans : à réévaluer au contrôle trimestriel, sans l'activer avant.
- Le recul progressif de l'effet de séance se poursuit-il ? L'année 2024 était faible (PF 1,08 au coût des données). À suivre chaque trimestre avec `outils/validation.py`.
- Calendrier des fêtes 2026-2027 d'IC Markets : non publié au 26 novembre. Le robot ne trade pas du 24/12 au 2/01 dans tous les cas.
