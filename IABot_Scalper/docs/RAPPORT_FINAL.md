# Rapport final — IABot_Scalper v2.03 (EA MetaTrader 5)

Date : 2026-12-14. Ce rapport résume le projet en français simple. Le détail et les preuves sont dans
`docs/VALIDATION.md`, `docs/SPEC.md` et `docs/REVUE.md`. Chaque chiffre renvoie à un fichier du dépôt.

> **Verdict : NON VALIDÉ.**
> - Aucune des 10 stratégies étudiées n'a passé toutes les portes de validation fixées d'avance.
> - La stratégie livrée par défaut (C6) échoue à 5 portes sur 11 sur 2020-2025.
> - Elle a aussi perdu sur la dernière année, mesurée une seule fois : profit factor 0,84.
> - **L'argent réel est déconseillé.** Le robot est livré pour la démo, l'étude et le suivi de l'effet.
> - Les performances passées ne garantissent rien. Ce document n'est pas un conseil financier.

## 1. Le robot en 5 lignes

1. Il **vend l'EURUSD chaque jour ouvré de 13:45 à 14:00, heure de Francfort**. C'est 14:45 heure serveur chez
   Fusion Markets, ou 15:45 pendant les trois à quatre semaines par an où les heures d'été américaine et européenne
   diffèrent.
2. **Pourquoi** : avant le benchmark de change européen de 14:00 (WM/Reuters), les banques achètent les dollars
   qu'elles devront livrer à leurs clients. Le dollar monte donc juste avant. C'est un effet publié (Krohn, Mueller
   et Whelan, *Journal of Finance* 2024), pas un indicateur trouvé en fouillant l'historique.
3. **Sortie à l'heure** (15 minutes plus tard), avec un **stop de catastrophe** placé dès l'entrée : 3 fois la
   volatilité de la même fenêtre sur 20 jours, 17 pips en médiane sur 2020-2025. Pas de take profit.
4. **Taille** calculée pour risquer 0,25 %, 0,5 % ou 1 % du capital selon le profil, commission comprise.
   **Aucun paramètre n'a été optimisé** : les heures sont fixées par les institutions.
5. **Pas de trade** les jours de décision de la BCE, les jours fériés TARGET et du 24/12 au 02/01.
   **Garde-fous durs** :
   - arrêt définitif quand le drawdown atteint le seuil du profil ;
   - perte du jour de 2 % au plus ;
   - une seule instance active par compte ;
   - contrôle de l'heure du serveur avant chaque entrée ;
   - jamais de clôture volontaire avant 5 min 30.

## 2. Ce que vous avez demandé, et ce que vous obtenez

| Votre demande | Ce qui a été fait | Résultat honnête |
|---|---|---|
| Analyser tout le marché et choisir le meilleur symbole | 18 symboles comparés (forex, indices, métaux, crypto) : coût rapporté au mouvement typique, levier UE, marge (`research/RAPPORT_RECHERCHE.md` §0) | Aucun symbole n'a d'avantage « naïf ». La crypto est impraticable sur un compte UE : levier 1:2, coût de 11 % (BTC) et 41 % (ETH) du mouvement d'un quart d'heure. L'EURUSD a été retenu pour son mécanisme documenté |
| Scalping « super méga rentable » | 360 sources retenues, dont 261 lues en tout ou en partie. 10 stratégies préenregistrées sur 3 cycles, 187 essais comptés | Le scalping de quelques secondes ne survit pas aux coûts, et le contrat UE de Fusion l'interdit : une position de moins de 5 minutes est jugée abusive. La meilleure stratégie trouvée gagnait **+2,9 % par an** en simulation sur 2020-2025 au profil Standard. Elle **a perdu environ 3 %** sur la dernière année |
| Win rate le plus élevé possible | Objectif remplacé par l'espérance nette. Le win rate est toujours affiché avec le gain et la perte moyens | 51,9 % sur 2020-2025, 45,6 % sur la dernière année. Un win rate de 90 % s'obtient avec un petit gain et une grosse perte, puis un seul mauvais trade vide le compte : c'est exclu |
| Suroptimiser à chaque étape | Amélioration méthodique sur trois cycles. Chaque idée est écrite avant tout test et jugée hors échantillon. Le nombre d'essais corrige les statistiques (Sharpe dégonflé) | Plus on teste d'idées, plus un bon backtest peut venir du hasard. Avec 187 essais, il faudrait un t d'environ 4,4. Celui de C6 vaut 2,5, et seulement 1,8 une fois corrigé de la dépendance entre trades |
| S'adapter au marché en temps réel | Stop et taille ajustés à la volatilité du jour ; calendrier BCE en direct ; heures d'été calculées ; contrôle de l'horloge du serveur ; garde-fous ; outil de surveillance | Pas de réoptimisation automatique : ce serait du sur-ajustement en continu |
| Tous les indicateurs | Aucun indicateur classique | La recherche n'en soutient aucun après coûts en intrajournalier : sur 7 846 règles testées par Marshall et al. (2008), aucune n'est rentable après correction |
| Ajouter ce que vous avez oublié | Contrat Fusion UE (5 minutes, accord écrit pour les robots), coûts réels, holdout, Monte Carlo, trois profils de risque, reprise après redémarrage, journal des décisions, export des trades, outil de surveillance avec critères d'arrêt chiffrés, trois revues indépendantes du code et deux vérifications de leurs corrections | Voir les sections 6 à 9 |

## 3. Résultats : avant, pendant et après

Trades simulés avec les coûts du compte Fusion Zero : environ 0,57 pb par aller-retour, commission, spread et
glissement compris. R = résultat d'un trade divisé par le risque pris. Sources : `docs/VALIDATION.md` §3, §5.1
et §7.

| Période | Rôle | Trades | Win rate | Gain / perte moyens (R) | Profit factor | t ¹ | Drawdown à 0,5 % de risque |
|---|---|---:|---:|---|---:|---:|---|
| 2008-07 → 2016-06 | Ancien régime (échantillon de la littérature) | 1 918 | 57,7 % | 0,257 / −0,265 | 1,32 | 4,46 | — |
| 2016-07 → 2019-12 | Échantillon de l'article publié | 848 | 55,9 % | 0,233 / −0,249 | 1,18 | 1,82 | — |
| **2020-01 → 2025-11** | **Hors échantillon, décisif** | 1 444 | 51,9 % | 0,277 / −0,251 | **1,19** | 2,53 (**1,79** corrigé) | 6,5 % |
| **2025-12 → 2026-12** | **Holdout, mesuré une seule fois** | 250 | 45,6 % | 0,275 / −0,274 | **0,84** | −1,06 | 3,4 % |

¹ t calculé en supposant les trades indépendants. Or les bonnes et les mauvaises périodes durent. Corrigé de cette
dépendance (Newey-West), le t de 2020-2025 tombe de 2,53 à 1,79, sous le seuil de 2.

**Ce qu'il faut retenir.**
- **L'effet suit bien l'heure du benchmark.** Avec l'heure d'une autre époque (14:15 après 2016, 14:00 avant), la
  même règle capte un mouvement brut de sens contraire : −0,37 pb par trade sur 2008-2025 (t −5,1 ; −4,4 corrigé).
- **Mais il s'use.** Le mouvement moyen capté est passé de 1,46 pb (2008-2016) à 1,18, puis 0,88, puis 0,31 pb sur
  la dernière année. Il est maintenant **plus petit que le coût d'un aller-retour** (≈ 0,57 pb).
- Sur la dernière année, l'intervalle de confiance du mouvement capté va d'environ −0,45 à +1,07 pb. On ne peut donc
  dire ni qu'il a disparu, ni qu'il couvre encore les coûts. **Aucun avantage net n'y est visible.**
- **Portes échouées sur 2020-2025 (5 sur 11)** :
  - profit factor 1,19 pour 1,25 exigé ;
  - t corrigé 1,79 pour 2 ;
  - Sharpe dégonflé 0,41 pour 0,95 ;
  - 58 % de semestres positifs pour 60 % ;
  - profit factor 1,03 si les coûts augmentent de 50 %, pour 1,10.

## 4. Monte Carlo par profil de risque

10 000 tirages des trades de 2020-2025, par blocs de 60 trades consécutifs pour respecter la dépendance entre
trades (`reports/surveillance/calibration_C6.json`, `docs/VALIDATION.md` §6). **Ces chiffres supposent que
l'avenir ressemble à 2020-2025, ce que la dernière année dément.**

| Profil | Risque par trade | Arrêt automatique | Drawdown p95 / p99 sur 1 an | Rendement sur 1 an : pire 5 % / médian / meilleur 5 % | Probabilité de perte sur 1 an |
|---|---:|---:|---|---|---:|
| Prudent | 0,25 % | 10 % | 2,9 % / 3,8 % | −1,8 % / +1,5 % / +4,7 % | 22,9 % |
| Standard | 0,5 % | 15 % | 5,8 % / 7,5 % | −3,5 % / +3,0 % / +9,6 % | 23,1 % |
| Dynamique | 1 % | 20 % | 11,3 % / 14,5 % | −7,0 % / +6,1 % / +20,1 % | 23,4 % |

« 1 an » = 250 trades.
- **Même si l'avenir ressemble à 2020-2025, environ une année sur quatre est perdante.**
- Au profil Dynamique, la probabilité d'atteindre l'arrêt de 20 % en 6 ans vaut 5,3 %.
- Sur les 6 ans de 2020-2025, au profil Standard, le drawdown p95 vaut 10,6 % (p99 13,8 %). La probabilité de
  finir ces 6 ans en perte vaut 3,9 % (`reports/revue/validation_C6_P_oos_bloc60.txt`).

## 5. Attentes réalistes

- **Comptez sur une espérance nulle ou négative.**
  - La dernière année, la seule vraiment nouvelle, a perdu environ 3 % au profil Standard.
  - Si l'effet a disparu, il ne reste que les coûts : environ −4,8 % par an au profil Standard (−0,038 R par trade,
    × 250 trades, × 0,5 %).
- **Même dans le meilleur cas, le rendement attendu est modeste** : en médiane +1,5 %, +3,0 % ou +6,1 % par an
  selon le profil, si l'avenir ressemble à 2020-2025.
- **La démo ne prouvera pas vite que ça marche.**
  - L'avantage est si mince qu'il faudrait 1 800 à 2 300 trades, soit **7 à 9 ans**, pour le confirmer
    statistiquement.
  - En revanche, la démo mesure vite le **coût réel d'exécution**, qui décide de tout. Au-delà de 0,85 pb par
    aller-retour, la stratégie ne gagne plus rien.

## 6. Risques

1. **Contrat Fusion Markets UE.**
   - Les robots y sont interdits sans accord écrit préalable (clause 15.14). **L'accord est à obtenir par vous**
     avant tout compte réel.
   - Une position fermée en moins de 5 minutes est classée abusive. L'EA ne ferme jamais volontairement avant
     5 min 30.
   - Mais **le stop peut fermer une position plus tôt** : 10 trades sur 5 037 en 2005-2025, 2 sur 1 444 en
     2020-2025. Et si le courtier refusait un jour de poser le stop, l'EA fermerait lui-même la position dès que le
     prix le franchit, au besoin avant 5 minutes, en vous prévenant. Ces points sont à signaler dans la demande
     d'accord.
2. **Coûts.** L'avantage tenait à environ 0,3 pb par trade sur 2020-2025. Un spread ou un glissement un peu plus
   élevés que prévu suffisent à l'effacer.
3. **Usure de l'effet.** L'effet est publié depuis 2024. En moyenne, les effets publiés perdent plus de la moitié
   de leur rendement après publication (McLean et Pontiff, 2016).
4. **Changement d'institution.** Si l'heure du benchmark WM/Reuters ou celle des décisions de la BCE change, la
   règle ne vaut plus rien.
5. **Technique.**
   - Le code n'a **pas été compilé dans MetaEditor ni testé dans le testeur MT5 par Claude** : MT5 n'est pas
     disponible ici.
   - Il a été compilé et exécuté dans un émulateur MQL5, avec une parité exacte avec le simulateur de la
     validation (4 329 trades identiques sur 2008-2025).
   - Un écart de comportement propre à MT5 reste possible : d'où le backtest et la démo d'abord.
6. **Marché.** Un choc brutal pendant les 15 minutes peut faire glisser le stop au-delà de son niveau. La démo est
   souvent plus favorable que le réel.

## 7. Installation pas à pas (résumé de `docs/GUIDE_INSTALLATION.md`)

1. **Compiler.** Copier `mql5/IABot_Scalper/IABot_Scalper.mq5` dans `MQL5\Experts\IABot_Scalper\` du dossier
   des données MT5. L'ouvrir dans MetaEditor et compiler (F7). Attendu : 0 erreur, 0 avertissement.
2. **Profils.** Copier les trois profils `sets/*.set` dans `MQL5\Presets\` et `MQL5\Profiles\Tester\`.
3. **Backtest.** Dans le testeur, en « ticks réels », du 2020.01.01 au 2025.11.30, avec le profil Standard.
   - Attendu : environ 1 440 trades ; entrées à 14:45 heure serveur (15:45 pendant les semaines de décalage) ;
     sorties 15 minutes plus tard ; commission présente.
   - Le journal ne doit contenir ni `ERREUR_ORDRE`, ni `ANOMALIE`, ni `ATTENTION`.
   - Analyser l'export `IABot_Scalper_EURUSD_26120101_tester_trades.csv` avec `outils/validation.py`. Si la
     colonne Commission vaut 0, ajouter `--cout-lot 4.9` (4,5 × le cours d'EURUSD par lot chez Fusion).
4. **Démo.** Ouvrir une démo Fusion Markets UE (compte Zero, mode hedging).
   - Un seul graphique EURUSD, profil **Prudent**, dans **un seul terminal** : jamais à la fois sur votre PC et
     sur un VPS ou l'hébergement MetaQuotes.
   - Activer Algo Trading et les notifications push (MetaQuotes ID).
   - Le terminal doit rester ouvert : un VPS proche de New York (NY4) est conseillé.
5. **Chaque semaine**, depuis le dossier `IABot_Scalper` :
   ```
   python -I outils/surveillance.py suivi --trades IABot_Scalper_EURUSD_26120101_<login>_trades.csv --journal IABot_Scalper_EURUSD_26120101_<login>_log.csv --risque 0.25 --depot <capital>
   ```
   Ajouter `--devise-compte EUR` si le compte est en euros.

## 8. Quand arrêter le robot (critères fixés d'avance, `docs/SURVEILLANCE.md`)

**L'EA s'arrête tout seul**, de façon définitive jusqu'au réarmement manuel, quand le drawdown depuis le pic
atteint le seuil du profil (10, 15 ou 20 %), ou dès qu'une seule perte au stop suffirait à l'atteindre.

**Vous devez l'arrêter et enquêter** dès que l'outil de surveillance signale l'un de ces cas :
- pas d'accord écrit de Fusion : jamais de compte réel ;
- **coût réel** mesuré supérieur à 0,85 pb par aller-retour ;
- **drawdown** supérieur au p99 simulé pour le même nombre de trades ;
- **somme des R** sous la bande à 95 % ;
- **profit factor des 40 derniers trades** sous 0,8 deux fois de suite (règle très sensible : elle se déclenche
  aussi parfois sur une stratégie saine) ;
- changement de l'heure du benchmark ou des décisions BCE.

Toute modification du code ou des réglages crée une nouvelle stratégie, à revalider sur des données postérieures au
2026-12-11.

## 9. Qualité du code : revue indépendante

Détail dans `docs/REVUE.md`.
- **Première revue (v2.01).** 5 relecteurs sans contexte (exécution, horloge, compilation, méthode, outils), puis
  une vérification contradictoire.
  - 34 constats : 2 bloquants, 8 importants, 24 mineurs.
  - Tous ont été traités dans la v2.02.
  - Exemples : journaux du backtest et de la démo mélangés (le coût réel aurait été sous-estimé) ; un retrait
    d'argent pris pour une perte ; un arrêt de sécurité qui ne survivait pas à tout ; des statistiques qui
    supposaient les trades indépendants.
- **Seconde revue (v2.02).** 4 relecteurs, puis 4 vérificateurs contradictoires.
  - 25 constats : 1 bloquant, 10 importants, 14 mineurs. Tous corrigés dans la v2.03.
  - Exemples : une instance passive qui levait un arrêt de sécurité en prenant le relais ; un dépôt du dimanche
    compté deux fois ; `InpResetHalt` laissé à `true` qui réarmait à chaque redémarrage.
- **Troisième revue (changements de la v2.03).** 4 relecteurs, puis 4 vérificateurs contradictoires.
  - 14 constats distincts : 1 bloquant, 4 importants, 9 mineurs. Tous corrigés dans la v2.03 finale.
  - Le bloquant était un défaut ancien : pendant l'arrêt de sécurité, une position restée sans stop chez le
    courtier n'avait plus de sortie d'urgence. Le 30/11/2011, avec quatre cotations par minute, ce défaut faisait
    perdre 103 au lieu de 46 (compte de 5 000 ; détail et provenance des chiffres : `docs/REVUE.md` §6, TH-1).
  - Autres exemples : un dépôt arrivé dans l'historique avec plus de 10 minutes de retard, compté deux fois ;
    `InpResetHalt` qui réarmait un autre compte.
- **Vérification ciblée des corrections de la troisième revue.** 3 relecteurs, puis 3 vérificateurs
  contradictoires.
  - 10 constats distincts : 3 importants, 7 mineurs. Tous corrigés dans la v2.03 finale.
  - Cause commune des importants : la référence du solde reposait sur une heuristique et n'était gardée qu'en
    mémoire. Un dépôt ou un retrait en transit pouvait passer pour « déjà compté » : faux arrêt de sécurité ou
    drawdown oublié. La référence est désormais enregistrée avec le pic.
  - La sortie d'urgence a lieu à chaque cotation, et non plus une fois par minute. Le 30/11/2011, avec une
    cotation par seconde dans l'émulateur, la position sort à 15:00:22 pour 22,30, pour un risque prévu de 21,85
    (calcul : `docs/REVUE.md` §7.1). Avec quatre cotations par minute seulement, elle sort à 15:00:30 pour 47,35
    (46,35 à 15:01:00 avant la correction) : le gain dépend de la fréquence des cotations. Dans cet exemple, à
    cette densité, il n'y en a aucun : la perte est même plus forte de 1,00.
- **Contre-vérification des corrections.** 3 relecteurs chargés de les mettre en défaut, puis 3 vérificateurs qui
  ont refait chaque essai.
  - 11 constats distincts : 1 important, 10 mineurs. Dix sont corrigés dans la v2.03 finale ; le onzième est
    écarté, avec sa raison (`docs/REVUE.md` §8.2).
  - L'important : à la fin d'une attente de 24 heures, un dépôt ou un retrait fait pendant l'attente n'était pas
    reporté sur le pic. Faux arrêt après un retrait de 1 000, drawdown effacé après un dépôt.
- **Après correction.**
  - Les trades de la v2.03 finale sont identiques octet pour octet à ceux des v2.00, v2.01 et v2.02.
  - Les scénarios de panne T1 à T64 (redémarrages, dépôts et retraits, requotes, verrou, relais, horloge,
    calendrier, arrêt de sécurité, changement de compte, sortie d'urgence à la seconde) se comportent comme
    prévu.
  - Les trois profils `.set` chargés dans l'émulateur reconnaissent leurs 48 paramètres ; le profil Standard donne
    exactement les trades des réglages par défaut (`reports/fumee/profils_set_v203.txt`).
  - Les 87 tests des outils passent.

## 10. Prochaines étapes proposées

1. **Backtest dans le testeur MT5** avec les ticks réels de Fusion. M'envoyer ensuite le rapport, l'export et le
   journal de compilation : c'est la seule étape que je n'ai pas pu faire moi-même.
2. **Démo de 3 mois au moins** (50 trades), profil Prudent, avec la surveillance hebdomadaire. Objectif principal :
   mesurer le coût réel à 13:45 Francfort.
3. **Hypothèse du vendredi, à tester seulement sur l'avenir.**
   - Sur 2020-2025, le vendredi porte une grande part de l'avantage : profit factor 1,84, t 3,70 trade par trade.
   - C'est une observation faite après coup : l'appliquer maintenant serait du sur-ajustement.
   - Elle pourra être jugée sur les trades postérieurs au 2026-12-11 (règle écrite au §11).
4. **Chercher des coûts plus bas.** La qualité d'exécution est la variable décisive. Un compte dont le coût total
   par aller-retour reste nettement sous 0,5 pb changerait l'équation. À comparer en démo, sans changer la règle.
5. **Revalider chaque trimestre** sur les données cumulées de la démo, avec le même code et les mêmes portes
   (`docs/SURVEILLANCE.md` §2.4). Noter chaque bilan dans `CHANGELOG.md`.

## 11. Hypothèse préenregistrée pour l'avenir (vendredi)

Écrite le 2026-12-13, avant toute donnée postérieure au 2026-12-11 :
- **Règle** : C6 inchangée, mais seulement le vendredi.
- **Données** : trades de C6 du vendredi postérieurs au 2026-12-11 (démo ou historique futur), coûts réels.
- **Critère** :
  - au moins 100 trades du vendredi ;
  - profit factor ≥ 1,25 et t ≥ 2, corrigé de la dépendance (Newey-West, comme `outils/validation.py`) ;
  - sur les mêmes dates, profit factor du vendredi supérieur à celui des autres jours.
- **N pour le Sharpe dégonflé** : 188 (les 187 essais plus celui-ci).
- Avec environ 50 vendredis éligibles par an, il faudra environ deux ans de données.

## 12. Fichiers utiles

| Fichier | Contenu |
|---|---|
| `mql5/IABot_Scalper/IABot_Scalper.mq5` | L'EA (un seul fichier) |
| `sets/IABot_Scalper_{Prudent,Standard,Dynamique}.set` | Les trois profils |
| `docs/GUIDE_INSTALLATION.md` | Installation, backtest, démo, arrêt |
| `docs/SURVEILLANCE.md` | Suivi hebdomadaire et critères d'arrêt |
| `docs/VALIDATION.md` | Toutes les preuves chiffrées |
| `docs/REVUE.md` | Revues indépendantes du code et corrections |
| `docs/SPEC.md` | Conception, règles, candidats |
| `research/RAPPORT_RECHERCHE.md` | Synthèse de la recherche |
| `outils/surveillance.py`, `outils/validation.py` | Outils d'analyse (Python 3.8+, sans dépendance) |
| `CHANGELOG.md` | Versions et suivi de la démo |

**Rappel.** Le trading sur marge comporte un risque élevé de perte. Les résultats passés, simulés ou non, ne
garantissent pas les résultats futurs. Ce document n'est pas un conseil financier.
