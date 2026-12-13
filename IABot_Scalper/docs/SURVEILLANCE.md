# Surveillance de la démo — IABot_Scalper v2.01 (candidat C6, NON VALIDÉ)

Ce document dit quoi surveiller, comment et quand arrêter. Les critères d'arrêt ont été fixés dans `docs/SPEC.md`
(§3.5) avant toute démo. Ce document les précise sans les assouplir. Les chiffres viennent de
`reports/surveillance/calibration_C6.json` (`python3 -I outils/surveillance.py calibrer`).

## 1. Ce que la démo peut montrer, et ce qu'elle ne peut pas montrer

**L'avantage est trop mince pour être confirmé vite.**
- Sur 2020-2025, le Sharpe par trade vaut 0,067. Il faudrait environ (2 / 0,067)² ≈ 900 trades, soit **3 ans et
  demi de démo**, pour qu'une espérance de cette taille donne t = 2.
- Sur 60 trades (3 mois), la somme des R d'une stratégie qui fonctionne comme en 2020-2025 tombe entre −4,0 et
  +6,7 R dans 95 % des cas. Une stratégie qui ne gagne plus rien avant coûts se situerait en moyenne vers −2,3 R :
  les deux se recouvrent largement.

**Ce que la démo mesure vite et bien : le coût réel d'exécution.** C'est l'inconnue qui décide de tout.
- Le résultat net tient à environ 0,3 pb par trade.
- Il disparaît entre 0,85 et 1 pb de coût par aller-retour (`docs/VALIDATION.md` §4).
- À partir de la v2.01, l'EA note au journal le bid, l'ask et le prix exécuté de chaque ordre. Le coût moyen par
  aller-retour se mesure donc avec précision en quelques semaines. La variabilité de ce coût d'un trade à l'autre
  (spread, glissement) est bien plus faible que celle du résultat.

**Ce qu'elle montre aussi :**
- le bon fonctionnement sur le flux réel de Fusion : heures d'entrée, ordres acceptés, aucun rejet, reprise après
  redémarrage ;
- l'effet brut de la fenêtre (mouvement du milieu de fourchette pendant le trade). Il valait +0,88 pb en 2020-2025
  et +0,31 pb sur le holdout. Son écart-type est d'environ 6 pb par trade : l'erreur type de sa moyenne est donc
  d'environ 0,8 pb sur 60 trades et 0,4 pb sur 250 trades (`reports/surveillance/suivi_emulateur_2020_2025.txt` :
  0,159 pb sur 1 444 trades).

## 2. Procédure

**Chaque semaine** (5 minutes) :
1. Ouvrir le dossier commun de MT5 : `Fichier > Ouvrir le dossier des données`, remonter d'un niveau, puis
   `Common\Files`. Sur Windows, c'est d'habitude `%APPDATA%\MetaQuotes\Terminal\Common\Files`.
2. Copier les deux fichiers de l'EA :
   - `IABot_Scalper_EURUSD_26120101_trades.csv`, l'export des trades. Il est réécrit après chaque clôture, chaque
     jour à 00:05 serveur et à l'arrêt de l'EA ;
   - `IABot_Scalper_EURUSD_26120101_log.csv`, le journal des décisions.
3. Lancer, depuis le dossier `IABot_Scalper` (Python 3.8 ou plus récent, sans autre bibliothèque) :
   ```
   python -I outils/surveillance.py suivi --trades <export> --journal <journal> --risque 0.5 --depot 5000
   ```
   - `--risque` : risque du profil choisi (0.25, 0.5 ou 1).
   - `--depot` : capital au début de la démo.
4. Lire la dernière ligne :
   - `VERDICT : rien a signaler` → continuer ;
   - `VERDICT : ARRETER ET ENQUETER -> …` → retirer l'EA du graphique et suivre le §4.

   Code retour : 0 si tout va bien, 1 si un critère est atteint, 2 en cas d'erreur de lecture.

**Chaque jour** : lire la notification de bilan (equity, drawdown, état) et le journal `Experts` de MT5. Il ne doit
y avoir ni `echec`, ni `ERREUR_ORDRE`, ni `ATTENTION`.

**Chaque trimestre** :
- noter dans `CHANGELOG.md` (à créer) le nombre de trades, le coût mesuré, l'effet brut et la somme des R ;
- vérifier la liste des dates BCE. L'EA prévient 60 jours avant la fin de sa liste intégrée (dernière date :
  2027-12-16). Les dates suivantes se saisissent dans `InpEcbExtraDates`, au format `AAAA.MM.JJ;AAAA.MM.JJ`, depuis
  le calendrier publié par la BCE.

## 3. Critères d'arrêt (fixés d'avance) et leur fiabilité

« Fausse alerte » : probabilité que le critère se déclenche alors que la stratégie fonctionne exactement comme en
2020-2025. « Détection » : probabilité qu'il se déclenche si l'avantage brut a disparu, de sorte que seuls les
coûts restent (espérance −0,038 R par trade). Tirages : bootstrap des 1 444 trades de 2020-2025.

| # | Critère (déclencheur) | Fausse alerte en 60 / 120 / 250 trades | Détection en 60 / 120 / 250 trades |
|---|---|---|---|
| 0 | **Pas d'accord écrit de Fusion EU** (clause 15.14) : jamais de compte réel | — | — |
| 1 | **Coût réel** : coût moyen mesuré par aller-retour > 0,85 pb | Très faible : le coût se mesure avec précision | Sans objet : il mesure l'exécution, pas l'avantage |
| 2 | **Drawdown** : drawdown réalisé > p99 du drawdown simulé sur le même nombre de trades | 3,0 % / 3,8 % / 5,1 % | 18,8 % / 37,1 % / 67,6 % |
| 3 | **Espérance** : somme des R sous la borne basse de la bande à 95 %, vérifiée après chaque trade dès le 20e | 9,7 % / 13,1 % / 16,6 % | 43,4 % / 66,2 % / 89,2 % |
| 4 | **PF glissant** : PF des 40 derniers trades, évalué tous les 20 trades, < 0,8 deux fois de suite | 6,7 % / 21,0 % / 43,8 % | 40,5 % / 76,0 % / 96,6 % |
| 5 | **Changement institutionnel** : heure du benchmark WM/Reuters ou des décisions BCE modifiée | — | — |

**Comment lire ce tableau.**
- La règle du PF glissant est **très sensible**. Sur un an, elle arrêterait à tort une stratégie saine dans 44 %
  des cas.
- Elle est gardée telle quelle, parce que les erreurs n'ont pas le même coût :
  - arrêter à tort une stratégie **non validée** ne coûte presque rien ;
  - continuer une stratégie dont l'avantage a disparu fait perdre de l'argent, et le holdout va dans ce sens.
- Un déclenchement des critères 3 ou 4 sans critère 1 ni 2 veut dire « l'avantage n'est plus visible ». Ce n'est
  pas la preuve qu'il a disparu. **La décision reste la même : on arrête.** Toute reprise est une nouvelle version,
  à revalider (`docs/SPEC.md` §3.5).

## 4. Bandes de référence par profil

Drawdown maximal simulé en % du capital (p95 / p99), d'après les trades de 2020-2025 :

| Profil | Risque | 60 trades (≈ 3 mois) | 120 trades | 250 trades (≈ 1 an) | Arrêt dur de l'EA |
|---|---:|---|---|---|---:|
| Prudent | 0,25 % | 1,16 % / 1,54 % | 1,55 % / 2,05 % | 2,07 % / 2,67 % | 10 % |
| Standard | 0,5 % | 2,31 % / 3,06 % | 3,08 % / 4,07 % | 4,11 % / 5,27 % | 15 % |
| Dynamique | 1 % | 4,57 % / 6,03 % | 6,08 % / 7,98 % | 8,09 % / 10,31 % | 20 % |

Somme des R, bande à 95 % (p2,5 / médiane / p97,5) :
- 60 trades : −3,95 / +1,34 / +6,71 ;
- 120 trades : −4,59 / +2,76 / +10,41 ;
- 250 trades : −5,02 / +5,72 / +16,75.

`surveillance.py suivi` recalcule ces bandes pour le nombre exact de trades réalisés.

## 5. En cas d'arrêt

1. Retirer l'EA du graphique (ou désactiver Algo Trading). La position en cours éventuelle se ferme seule à 14:00
   Francfort, ou bien la fermer à la main.
2. Conserver l'export, le journal et les journaux `Experts` du terminal.
3. Chercher la cause dans le journal :
   - coût : spread à la décision et glissement entrée/sortie ;
   - heures d'entrée hors de 13:45 Francfort ;
   - rejets d'ordres.
4. Ne rien modifier pour « réparer » le résultat. Toute modification ouvre une nouvelle version, à revalider sur des
   données postérieures au 2026-12-11. Le holdout a déjà servi.
