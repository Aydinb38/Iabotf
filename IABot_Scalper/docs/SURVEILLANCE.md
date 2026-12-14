# Surveillance de la démo — IABot_Scalper v2.03 (candidat C6, NON VALIDÉ)

Ce document dit quoi surveiller, comment, et quand arrêter. Les critères d'arrêt ont été fixés dans `docs/SPEC.md`
(§3.5) avant toute démo. Ce document les précise sans les assouplir.

Les chiffres viennent de `reports/surveillance/calibration_C6.json`, produit par
`python3 -I outils/surveillance.py calibrer --json reports/surveillance/calibration_C6.json` (sans `--json`, la
commande affiche les résultats sans écrire de fichier).

**Changement de la v2.02 : les tirages se font par blocs.** Les simulations tirent des blocs de 60 trades consécutifs
au lieu de trades isolés. Les résultats de C6 ne sont pas indépendants d'un trade à l'autre : les bonnes et les
mauvaises périodes durent. Sur 2020-2025, la variance de la somme des R vaut, par rapport à des trades
indépendants :
- 1,5 fois sur 20 trades ;
- 2,0 fois sur 60 trades ;
- 2,6 fois sur 120 trades ;
- 2,4 fois sur 250 trades.

Un tirage trade par trade donnait donc des bandes et des drawdowns trop étroits, ainsi que des fausses alertes
sous-estimées. Les chiffres de l'ancienne méthode restent consultables dans
`reports/surveillance/calibration_C6_bloc1.txt`.

## 1. Ce que la démo peut montrer, et ce qu'elle ne peut pas montrer

**L'avantage est trop mince pour être confirmé vite.**
- Sur 2020-2025, le Sharpe par trade vaut 0,067.
- Avec des trades indépendants, il faudrait environ (2 / 0,067)² ≈ 900 trades pour qu'une espérance de cette taille
  donne t = 2.
- Avec la dépendance mesurée, il en faut 2 à 2,6 fois plus, soit **1 800 à 2 300 trades : 7 à 9 ans de démo**.
- Sur 60 trades (3 mois), une stratégie qui fonctionne comme en 2020-2025 finit avec une somme des R entre −6,0 et
  +8,2 R dans 95 % des cas.
- Une stratégie qui ne gagne plus rien avant coûts finirait en moyenne vers −2,3 R : les deux cas se recouvrent
  largement.

**Ce que la démo mesure vite et bien : le coût réel d'exécution.** C'est l'inconnue qui décide de tout.
- Le résultat net tient à environ 0,3 pb par trade.
- Il disparaît entre 0,85 et 1 pb de coût par aller-retour (`docs/VALIDATION.md` §4).
- L'EA note au journal le bid, l'ask et le prix exécuté de chaque ordre. Le coût moyen par aller-retour se mesure
  donc avec précision en quelques semaines : il varie bien moins d'un trade à l'autre que le résultat.

**Ce qu'elle montre aussi :**
- le bon fonctionnement sur le flux réel de Fusion : heures d'entrée, ordres acceptés, aucun rejet, reprise après
  redémarrage ;
- l'effet brut de la fenêtre, c'est-à-dire le mouvement du milieu de fourchette pendant le trade.
  - Il valait +0,88 pb en 2020-2025 et +0,31 pb sur le holdout.
  - Son écart-type est d'environ 6 pb par trade. L'erreur type de sa moyenne vaut donc environ 0,8 pb sur 60 trades
    et 0,4 pb sur 250 trades, si les trades sont indépendants. Avec la dépendance observée, elle est probablement
    plus large.
  - Référence : `reports/surveillance/suivi_emulateur_2020_2025.txt`, 0,159 pb sur 1 444 trades.

## 2. Procédure

### 2.1 Les fichiers de l'EA

Ils sont dans le dossier commun de MT5 : `Fichier > Ouvrir le dossier des données`, remonter d'un niveau, puis
`Common\Files`. Sur Windows, c'est d'habitude `%APPDATA%\MetaQuotes\Terminal\Common\Files`.

Le numéro du compte fait partie du nom (`<login>` ci-dessous) : une démo et un compte réel ne mélangent jamais leurs
fichiers.

| Fichier | Contenu | Quand il change |
|---|---|---|
| `IABot_Scalper_EURUSD_26120101_<login>_trades.csv` | Export de tous les trades clos de l'EA sur ce compte | Après chaque clôture, chaque jour à 00:05 serveur et à l'arrêt de l'EA |
| `IABot_Scalper_EURUSD_26120101_<login>_log.csv` | Journal des décisions : entrées, sorties, refus, alertes, avec les cotes | À chaque décision (ajout en fin de fichier) |
| `IABot_Scalper_EURUSD_26120101_<login>_etat.csv` | Copie de l'état : pic d'equity, référence du solde, arrêt de sécurité | Au démarrage, à chaque nouveau pic, dépôt ou retrait, écart durable et arrêt de sécurité, chaque jour et à l'arrêt de l'EA. **Ne pas supprimer** |

Les fichiers du testeur portent `_tester` à la place du numéro de compte, par exemple
`IABot_Scalper_EURUSD_26120101_tester_trades.csv`. **Ne jamais les utiliser pour le suivi de la démo.**

### 2.2 Chaque semaine (5 minutes)

1. Copier l'export et le journal du compte de démo.
2. Lancer, depuis le dossier `IABot_Scalper` (Python 3.8 ou plus récent, sans autre bibliothèque) :
   ```
   python -I outils/surveillance.py suivi --trades <export> --journal <journal> --risque 0.5 --depot 5000
   ```
   - `--risque` : le risque du profil choisi (0.25, 0.5 ou 1).
   - `--depot` : le capital au début de la démo. Il ne sert qu'au drawdown en argent, affiché pour information :
     un dépôt ou un retrait pendant la démo le fausse. La règle du drawdown (critère 2) est calculée en R au
     risque du profil, sans le capital ni les dépôts et retraits.
   - `--devise-compte EUR` si le compte est en euros (USD par défaut) : le coût en pb dépend de la devise.
   - `--entree-attendue` : laisser `auto`. L'outil vérifie que chaque entrée a eu lieu à 13:45 Francfort.
3. Lire la dernière ligne :

| Dernière ligne | Code retour | Que faire |
|---|---:|---|
| `VERDICT : rien a signaler` | 0 | Continuer |
| `VERDICT : ARRETER ET ENQUETER -> …` | 1 | Un critère d'arrêt est atteint : suivre le §5 |
| `VERDICT : A EXAMINER AVANT DE CONCLURE -> …` | 2 | Les fichiers posent problème : entrée hors de l'heure prévue, journal antérieur au premier trade (fichier d'un autre essai), journal coupé (moins de lignes `ENTREE` que de trades sur la période de l'export), plus de 10 % de trades sans risque connu, lignes illisibles, fichier inattendu. Corriger la cause, puis relancer |

### 2.3 Chaque jour

- Lire la notification de bilan : equity, drawdown, état actif ou ARRETE.
- Lire l'onglet `Experts` de MT5. Il ne doit y avoir ni `echec`, ni `ERREUR_ORDRE`, ni `ANOMALIE`, ni `ATTENTION`.
  Depuis la v2.03, les lignes `ERREUR_ORDRE`, `ANOMALIE` et `ATTENTION` du journal `_log.csv` y sont aussi
  affichées. Avant, elles n'étaient que dans le fichier.
- L'EA envoie aussi une notification pour chacun des cas suivants :
  - arrêt de sécurité, réarmement, `InpResetHalt` laissé à `true` ;
  - fichier d'état illisible (arrêt de sécurité par prudence) ;
  - clôture impossible ;
  - stop absent, et fermeture d'urgence d'une position sans stop dont le prix a franchi le stop voulu ;
  - position introuvable ;
  - position de l'EA sans module libre (souvent un second terminal sur le même compte) ;
  - horloge du serveur décalée (entrée refusée) ;
  - seconde instance passive, et prise de relais par cette instance ;
  - EA retiré, compte changé ou démarrage refusé avec une position ouverte ;
  - liste BCE bientôt épuisée.

  Une notification de plus de 255 caractères est tronquée, car MT5 refuse les messages plus longs : le texte
  complet reste dans l'onglet `Experts`. Pour une même position, chaque motif (stop absent, clôture impossible,
  position sans module) n'est notifié qu'une fois.

### 2.4 Chaque trimestre

1. **Noter dans `CHANGELOG.md`**, section « Suivi de la démo » : le nombre de trades, le coût mesuré, l'effet brut
   et la somme des R.
2. **Revalider l'effet sur toutes les données de la démo**, avec le même code et les mêmes portes que la validation
   (`docs/VALIDATION.md` §3) :
   ```
   python -I outils/validation.py <export> --depot 5000 --essais 187 --seuil-dd 15
   ```
   - L'export de l'EA contient déjà tous ses trades depuis le début du compte.
   - **Environ 60 trades par trimestre n'ont aucune puissance statistique.** Un trimestre seul ne prouve rien,
     ni dans un sens ni dans l'autre. On cumule les trimestres, et la revalidation ne peut rien conclure avant au
     moins 200 trades (porte « trades OOS »).
   - Un verdict « VALIDE » ne permet pas de passer en réel tant que les conditions du `docs/GUIDE_INSTALLATION.md`
     §6 ne sont pas toutes réunies.
3. **Vérifier la liste des dates BCE.**
   - La liste intégrée à l'EA s'arrête au 2027-12-16.
   - Dans les 60 jours qui précèdent cette date, l'EA envoie une notification. Il vérifie chaque jour, et prévient
     une fois tant qu'il n'est pas redémarré.
   - Au-delà de cette date, il s'appuie sur le calendrier économique de MT5 (`InpEcbLiveCalendar`). Si ce calendrier
     ne répond pas, il l'écrit au journal et envoie une notification.
   - Les dates suivantes se saisissent dans `InpEcbExtraDates`, au format `AAAA.MM.JJ;AAAA.MM.JJ`, d'après le
     calendrier publié par la BCE, dans l'ordre et après le 2027-12-16. Une date mal écrite ou hors de cet ordre
     (faute sur l'année, par exemple) empêche l'EA de démarrer, avec un message dans l'onglet `Experts`. Une date
     bien formée mais fausse (mauvais jour) ne peut pas être détectée : recopiez le calendrier avec soin.

## 3. Critères d'arrêt (fixés d'avance) et leur fiabilité

Définitions :
- **« Fausse alerte »** : probabilité que le critère se déclenche alors que la stratégie fonctionne exactement comme
  en 2020-2025.
- **« Détection »** : probabilité qu'il se déclenche si l'avantage brut a disparu et que seuls les coûts restent,
  soit une espérance de −0,038 R par trade.

Tirages : bootstrap circulaire par blocs de 60 trades consécutifs, sur les 1 444 trades de 2020-2025, avec
10 000 simulations pour le critère 4 et 2 000 pour les critères 2 et 3. Les taux de ces deux critères sont donc
arrondis au point : leur incertitude vaut environ ±1 point.

| # | Critère (déclencheur) | Fausse alerte en 60 / 120 / 250 trades | Détection en 60 / 120 / 250 trades |
|---|---|---|---|
| 0 | **Pas d'accord écrit de Fusion EU** (clause 15.14) : jamais de compte réel | — | — |
| 1 | **Coût réel** : coût moyen mesuré par aller-retour > 0,85 pb | Très faible : le coût se mesure avec précision | Sans objet : il mesure l'exécution, pas l'avantage |
| 2 | **Drawdown** : drawdown des trades clos, calculé en R au risque du profil, > p99 du drawdown simulé de la même façon sur le même nombre de trades, vérifié après chaque trade dès le 20e | 4 % / 5 % / 7 % | 21 % / 32 % / 49 % |
| 3 | **Espérance** : somme des R sous la borne basse de la bande à 95 %, vérifiée après chaque trade dès le 20e | 8 % / 12 % / 14 % | 27 % / 42 % / 65 % |
| 4 | **PF glissant** : PF des 40 derniers trades, évalué tous les 20 trades, < 0,8 deux fois de suite | 14,1 % / 33,8 % / 61,5 % | 38,2 % / 71,1 % / 94,5 % |
| 5 | **Changement institutionnel** : heure du benchmark WM/Reuters ou des décisions BCE modifiée | — | — |

**Comment lire ce tableau.**
- Avec des trades dépendants, les critères 2 et 3 détectent moins bien que ne l'annonçait l'ancienne méthode. La
  règle du PF glissant déclenche plus souvent, à tort comme à raison.
- La règle du PF glissant est **très sensible**. Sur un an, elle arrêterait à tort une stratégie saine dans 62 % des
  cas.
- Cela se vérifie sur la période de référence elle-même. L'EA, rejoué dans l'émulateur sur 2020-2025 puis passé dans
  `surveillance.py`, déclenche cette règle dès le 120e trade (`reports/surveillance/suivi_emulateur_2020_2025.txt`).
- La règle est gardée telle quelle, parce que les erreurs n'ont pas le même coût :
  - arrêter à tort une stratégie **non validée** ne coûte presque rien ;
  - continuer une stratégie dont l'avantage a disparu fait perdre de l'argent, et le holdout va dans ce sens.
- Un déclenchement des critères 3 ou 4, sans le critère 1 ni le 2, veut dire « l'avantage n'est plus visible ».
  Ce n'est pas la preuve qu'il a disparu. **La décision reste la même : on arrête.** Toute reprise est une nouvelle
  version, à revalider (`docs/SPEC.md` §3.5).

**Critère 2 depuis la v2.03 (seconde revue, constat outils_docs-1).** Le drawdown suivi était celui de l'equity en
argent depuis `--depot` : un retrait pendant la démo comptait comme une perte, et pouvait déclencher le critère à
tort. Il est maintenant calculé exactement comme dans la simulation : une equity qui part de 1 et qui est multipliée
par 1 + risque × R à chaque trade clos.

Ces critères sont des **alertes** : l'EA ne s'arrête pas tout seul sur eux. Seuls ses garde-fous durs l'arrêtent
(§6).

## 4. Bandes de référence par profil

Drawdown maximal simulé, en % du capital (p95 / p99), d'après les trades de 2020-2025, tirés par blocs :

| Profil | Risque | 60 trades (≈ 3 mois) | 120 trades | 250 trades (≈ 1 an) | Arrêt dur de l'EA |
|---|---:|---|---|---|---:|
| Prudent | 0,25 % | 1,54 % / 1,93 % | 2,06 % / 2,74 % | 2,93 % / 3,83 % | 10 % |
| Standard | 0,5 % | 3,07 % / 3,83 % | 4,08 % / 5,41 % | 5,79 % / 7,52 % | 15 % |
| Dynamique | 1 % | 6,06 % / 7,52 % | 8,01 % / 10,56 % | 11,28 % / 14,53 % | 20 % |

Somme des R, bande à 95 % (p2,5 / médiane / p97,5) :
- 60 trades : −6,00 / +1,72 / +8,17 ;
- 120 trades : −8,00 / +3,00 / +12,88 ;
- 250 trades : −9,49 / +6,06 / +20,87.

`surveillance.py suivi` recalcule ces bandes pour le nombre exact de trades réalisés.

## 5. En cas d'arrêt

1. **Ne pas retirer l'EA pendant une position.** Retirer l'EA du graphique, fermer le graphique ou couper Algo
   Trading **ne ferme pas** la position en cours. Elle n'est plus gérée : elle ne sera pas fermée à 14:00 Francfort,
   et seul son stop la protège. L'EA envoie alors une notification.
   - **Entre 13:45 et 14:00 Francfort**, attendre la ligne `SORTIE` de 14:00 au journal, puis retirer l'EA.
   - Sinon, fermer la position à la main, **après au moins 5 min 30 de détention** : une clôture avant 5 minutes est
     abusive au sens du contrat de Fusion UE.
   - Si la notification compte une position **SANS STOP chez le courtier**, poser le stop à la main (le prix `stop=`
     de la ligne `ENTREE` du journal) ou relancer l'EA. Ne la fermer avant 5 min 30 que si le prix a déjà franchi ce
     stop.
   - En dehors de cette fenêtre, l'EA n'a aucune position et peut être retiré à tout moment.
   - Avec une instance passive sur un autre graphique, la notification « EA arrete » est suivie dans la minute de
     « relais pris par cette instance » : c'est alors elle qui gère la position. Pour arrêter le robot, retirer
     l'EA de tous les graphiques.
2. Conserver l'export, le journal, le fichier d'état (et sa copie `_etat.bak` s'il y en a une) et les journaux
   `Experts` du terminal.
3. Chercher la cause dans le journal :
   - coût : spread à la décision et glissement à l'entrée et à la sortie ;
   - heures d'entrée hors de 13:45 Francfort (`surveillance.py` les signale) ;
   - rejets d'ordres (`ERREUR_ORDRE`) ;
   - lignes `ATTENTION` (horloge, calendrier BCE) et `ANOMALIE`.
4. Ne rien modifier pour « réparer » le résultat. Toute modification ouvre une nouvelle version, à revalider sur des
   données postérieures au 2026-12-11 : le holdout a déjà servi.

## 6. Ce que l'EA fait tout seul (garde-fous durs)

- **Arrêt de sécurité sur drawdown.** Le drawdown se mesure depuis le pic d'equity. Quand il atteint le seuil du
  profil (10 / 15 / 20 %), l'EA :
  - refuse toute nouvelle entrée ;
  - ferme ses positions dès qu'elles ont 5 min 30 de détention, avec un nouvel essai chaque minute ;
  - garde la sortie d'urgence : une position restée sans stop chez le courtier est fermée à la première cotation
    au-delà de son stop voulu, même avant 5 minutes, au prix du marché (si le prix saute, la perte peut dépasser le
    risque prévu) ; un échec de cette fermeture est notifié tout de suite ;
  - envoie une notification ;
  - attend un réarmement manuel : `InpResetHalt=true`, puis le remettre à `false`. Le réarmement ne vaut qu'une
    fois : laissé à `true`, le paramètre ne réarme pas de nouveau au redémarrage suivant, et l'EA le signale. Pour
    réarmer une seconde fois : `false`, puis `true`. Après un changement de compte, le paramètre laissé à `true` ne
    réarme pas l'autre compte : pour le réarmer, `false`, puis `true` (la notification cite le compte réarmé).
- **Arrêt anticipé.** Si une seule perte au stop suffisait à franchir le seuil, l'EA s'arrête à l'heure d'entrée au
  lieu d'ouvrir le trade. L'arrêt peut donc survenir un peu avant le seuil nominal, d'au plus le risque d'un trade.
- **Confirmation avant l'arrêt.** En réel, un franchissement du seuil n'arrête l'EA que s'il dure encore 30 secondes
  plus tard (ligne `ATTENTION`).
- **Solde contrôlé contre l'historique (v2.03).** Un dépôt ou un retrait entre dans le solde et dans l'historique
  du compte, parfois l'un avant l'autre (le week-end, par exemple). L'EA garde une référence : le solde à un instant
  donné (premier démarrage, réarmement), enregistrée avec le pic. Le solde doit être égal à cette référence plus les
  deals de l'historique datés d'après. Tant que ce n'est pas le cas, l'EA ne relève pas le pic, ne décide aucun
  arrêt et n'entre pas ; il prévient au bout de 10 minutes. Avant une entrée, si le solde n'est pas encore
  expliqué (le plus souvent juste après une clôture), il réessaie pendant 2 secondes au plus avant de refuser. Un
  écart qui dure 24 heures est traité comme un dépôt ou un retrait,
  avec les dépôts et retraits faits pendant l'attente (pic décalé, nouvelle référence enregistrée, ligne
  `ATTENTION`, notification) : regarder alors l'onglet `Historique` du terminal. Le début de l'écart est enregistré :
  un redémarrage ne relance pas les 24 heures. Pendant l'attente, le bilan quotidien et le panneau affichent « DD en
  attente » au lieu d'un drawdown calculé sur un pic provisoire. Cas rares, à éviter (GUIDE §5) : une opération en
  cours au moment précis d'un premier démarrage, d'un réarmement, de la fin d'un écart de 24 heures ou d'une mise à
  jour de l'EA (pour la mise à jour : faux arrêt de sécurité ou drawdown effacé).
- **Dépôts et retraits.** Crédits et bonus compris, ils ne comptent ni comme un gain ni comme une perte : le pic
  est décalé dans la même proportion que l'equity (ligne `SOLDE` au journal), et le drawdown en % reste celui
  d'avant l'opération. Ils sont vus même faits le week-end ou pendant l'arrêt de l'EA. Corrections de solde, frais,
  commissions, intérêts, dividendes et taxes comptent dans le résultat.
- **État durable.** Le pic, la référence du solde et l'arrêt sont gardés dans les variables globales du terminal et
  dans le fichier `_etat.csv`. MT5 efface les variables globales après 4 semaines sans accès ; le fichier, lui,
  n'expire pas. Un arrêt survit donc à un redémarrage, même long. Le fichier est écrit à part puis remplacé : une
  coupure pendant l'écriture laisse l'ancien intact. S'il est illisible, l'EA en garde une copie (`_etat.bak`) si
  elle peut être écrite (sinon la notification le dit), s'arrête par prudence (un arrêt de sécurité était peut-être
  perdu) et prévient.
- **Verrou d'instance.** Une seule instance est active par compte, symbole et magic dans un terminal. Une seconde
  (deuxième graphique, profil chargé deux fois) reste passive : aucun ordre, aucune ligne au journal. Elle prend le
  relais dans la minute si la première est retirée, au bout de 4 à 5 minutes si elle se tait sans s'arrêter
  (erreur critique, blocage). Elle relit alors l'état (pic, arrêt de sécurité) et le notifie.
  **Le verrou ne voit pas un second terminal** (PC et VPS, ou hébergement MetaQuotes) : n'attachez l'EA qu'à un seul
  terminal par compte. Sinon, chaque terminal ouvre sa propre vente, et chacun ferme dès 5 min 30 de détention la
  position ouverte par l'autre, qu'il ne sait pas gérer, avec une notification « sans module libre ».
- **Horloge.** Avant chaque entrée, l'EA compare l'heure du serveur à la règle « New York + 7 h ». En cas d'écart,
  il refuse l'entrée, l'écrit au journal et envoie une notification.
- **Entrée manquée.** S'il n'y a pas de barre à 13:45 Francfort (coupure, trou de cotation, démarrage tardif),
  l'entrée n'est pas rattrapée. Une ligne `REFUS` en donne le motif : jour exclu (férié TARGET, décision BCE, fin
  d'année), démarrage ou relais après l'heure d'entrée, solde et historique pas encore concordants (opération en
  transit), ou `entree manquee`. Si l'entrée du jour avait déjà été faite avant un redémarrage ou un relais, même
  pendant la minute d'entrée, l'EA n'entre pas une seconde fois et ne l'écrit pas au journal comme un refus (une
  ligne dans l'onglet `Experts`).
- **Symbole.** En démo et en réel, l'EA ne démarre que sur un symbole dont le nom contient `EURUSD` (suffixe du
  courtier accepté, par exemple `EURUSD.a`).
- **Perte du jour (2 %).** Elle n'agit qu'entre deux entrées du même jour serveur. C6 n'entre qu'une fois par jour :
  elle ne peut donc pas se déclencher avec les réglages livrés. C'est une sécurité pour les options à deux jambes.
