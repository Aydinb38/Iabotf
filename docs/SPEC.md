# Spécification — IABot EURUSD v11

## 1. Hypothèse (écrite avant tout test, sources A01-A05)

Pendant les heures de travail européennes, l'euro tend à baisser face au dollar. Deux mécanismes l'expliquent :
- les acteurs européens vendent des euros pour leurs besoins en dollars ;
- les banques couvrent cette demande jusqu'au fixing BCE (14 h 15, heure de Paris).

Un rebond rapide et « étiré » de l'EURUSD à la hausse pendant cette fenêtre va donc à contre-courant du flux. Il a plus de chances de se retourner que de continuer. L'effet est petit (environ 2 pb par séance aujourd'hui). La qualité d'entrée (rebond étiré) et une gestion qui encaisse vite apportent le reste.

## 2. Règles (barres M5 clôturées, aucun indicateur qui repeint)

| Élément | Règle | Type |
|---|---|---|
| Symbole / unité | EURUSD, M5 (ATR en H1) | fixé |
| Sens | Vente uniquement | fixé par l'hypothèse |
| Fenêtre d'entrée | 8 h → 15 h, heure serveur GMT+2/+3, du mardi au vendredi | fixé par l'hypothèse |
| Jours écartés | lundi, jour de décision de la Fed, dernier jour ouvré du mois, **24/12 → 2/01 (nouveau v11)** | fixés |
| Signal | RSI(3) > **65** et clôture > **1,5** écart-type au-dessus de la moyenne 20 | **paramètres 1 et 2** |
| Filtre du jour | amplitude de la veille ≥ **6** × ATR(14) H1 | **paramètre 3** |
| Filtre de volatilité | ATR(14) H1 ≤ **1,0** × ATR(240) H1 | **paramètre 4** |
| Spread | ≤ 2 pips et ≤ 10 % du stop | fixé |
| News (en réel) | pas d'entrée 30 min avant ou après une annonce à fort impact EUR ou USD (calendrier MT5) | fixé |
| Stop loss | **3** × ATR(14) H1 = 1 R | **paramètre 5** |
| Take profit | 2 R | fixé |
| Break-even | à +0,7 R, le stop passe à +0,1 R | fixé |
| Encaissement partiel | 70 % de la position à +1 R (préréglage Haute précision : +0,7 R) | fixé |
| Sortie | 15 h si la position gagne ≥ +0,05 R ; sinon dès qu'elle y revient, au plus tard à 17 h | fixé |
| Fréquence | 10 positions par jour au maximum, 15 min minimum entre deux entrées | fixé |
| Mise | profil × poids horaire (×1,5 à 8 h, 1,0, 0,9, 1,0, 0,6, 0,4, ×0,2 à 14 h) | fixé (appris sur 2007-2018) |
| Profils | Prudent 0,20 % / **Équilibré 0,30 %** / Dynamique 0,39 % / Maximum 0,50 % de base | calibré par Monte Carlo |
| Garde-fous | perte du jour 3 % (plus d'entrée jusqu'au lendemain) ; drawdown max depuis le sommet (15 / 20 / 25 / 30 % selon le profil) : arrêt définitif, fermeture des positions, notification, réarmement manuel | fixés |

**5 paramètres optimisables** au total, conformément à la règle de parcimonie. Les distances sont exprimées en ATR, jamais en pips fixes.

## 3. Chiffres de conception

- Fréquence attendue : environ 630 positions par an, sur environ 128 journées actives.
- Gain moyen par trade : environ +0,09 R net, soit environ 2,5 pips (R ≈ 25-30 pips). Coût aller-retour IC Markets Raw : environ 0,8-1,0 pip. Le gain net vaut donc environ 2,5 à 3 fois le coût, et le gain brut environ 3,5 fois.
- Win rate par position ≈ 74 % ; affiché par MT5 (chaque clôture partielle compte) ≈ 78-79 %. Le win rate d'équilibre au ratio gain/perte observé (≈ 0,5) est d'environ 67 %.

## 4. Critères d'abandon (en réel ou en démo)

- Drawdown supérieur au p99 du Monte Carlo du profil (voir `docs/VALIDATION.md`) : arrêt et enquête.
- Profit factor glissant sur 200 positions inférieur à 0,9, ou 6 mois consécutifs négatifs : passage en démo et revalidation.
- Fréquence ou trade moyen très différents du backtest (moins de 30 positions par mois ou plus de 120) : chercher un problème d'heure serveur ou de spread.

## 5. Candidats étudiés (détails dans `docs/JOURNAL_ESSAIS.md`)

| Candidat | Famille | Verdict |
|---|---|---|
| A — v10 inchangée (5 paramètres ci-dessus) | Retour à la moyenne intrajournalier + saisonnalité de séance | **Retenu** : plateau robuste, walk-forward positif |
| B — Haute précision (encaissement à +0,7 R) | Même famille, sortie plus tôt | **Option** (préréglage), −11 % de gain par an |
| C — Réoptimisation walk-forward semestrielle | Adaptation | Rejeté : moins bon que les réglages fixes, paramètres instables |
| D — Module BTC 7j/7 | Saisonnalité / tendance / contre-tendance crypto | Rejeté : rien de positif hors échantillon |
| E — Filtres de contexte (niveaux ronds, jour de forte hausse, plafond de risque ouvert) | Filtres | Rejetés : instables ou sans effet |
