# Revue indépendante du code (phase 7)

Un agent relecteur sans le contexte de conception a audité `IABot_EURUSD.mq5` v11 contre la checklist « zéro erreur » (§7) et la liste noire (§10). Rapport brut : `docs/REVUE_BRUTE.md`. Il a trouvé 3 points BLOQUANTS, 12 IMPORTANTS et 22 MINEURS.

## Points corrigés

| Id | Gravité | Problème | Correction (v11) |
|---|---|---|---|
| B1 | BLOQUANT | Après un TIMEOUT, une coupure ou un LOCKED, l'ordre d'ouverture était renvoyé jusqu'à 5 fois sans vérifier s'il avait été exécuté : positions en double possibles | `IsAmbiguous` + `DealExecutedAnyway` : après un code ambigu, le robot attend 1,5 s puis vérifie (une position de plus ? un volume réduit ? une position disparue ?). Il ne renvoie l'ordre que s'il n'a pas été exécuté, et abandonne après 2 réponses ambiguës. |
| B2 | BLOQUANT | Le coupe-circuit pouvait se réarmer sans qu'on le voie : sommet réinitialisé au redémarrage, `Réarmer=true` effaçait l'arrêt à chaque démarrage, arrêt non écrit sur disque, préfixe calculé avec un login à 0 | Réarmement seulement quand le paramètre passe de false à true. `GlobalVariablesFlush()` dès l'arrêt. Sommet réinitialisé seulement à la première installation : ensuite, les dépôts et retraits sont suivis. Tout l'état du compte est initialisé seulement quand le compte est connecté (`InitAccountState`). |
| B3 | BLOQUANT | La perte journalière de 3 % ne bloquait que les nouvelles entrées : pire jour possible de 12 fois la mise, soit 3,6 à 6 % | `FitDailyBudget` : avant chaque entrée, le robot calcule le pire cas (tous les SL touchés + résultat clôturé du jour + nouveau trade). Il réduit ou refuse l'entrée pour rester sous la limite. Effet mesuré : drawdown Maximum de 17,1 à 14,9 %, Dynamique de 13,5 à 13,1 % ; tous les profils passent la porte Monte Carlo. |
| I1 | IMPORTANT | Tolérance au lot minimum de 2 % | Abaissée à 0,75 % (risque maximal prévu par trade). Sans effet à 2 000 €, où 0,01 lot ≈ 0,1-0,2 %. |
| I2 | IMPORTANT | Clôture « 70 % » arrondie vers le bas (0,04 lot → 0,02, soit 50 %) | Arrondi au pas le plus proche (0,04 → 0,03). Pour 0,01 lot, une partielle reste impossible (limite du courtier) : c'est documenté. |
| I5 | IMPORTANT | Un retrait de 25 % déclenchait l'arrêt définitif et fermait les positions | `BalanceOperationsSince` / `ApplyBalanceOps` : dépôts, retraits, crédits et corrections décalent le sommet et le solde du jour. Ils sont vérifiés avant tout arrêt et toutes les 30 s. |
| I6 | IMPORTANT | `OnInit` avant la connexion : solde du jour à 0, garde-fou journalier coupé, mode hedging mal détecté | Initialisation différée jusqu'à la connexion du compte. |
| I7 | IMPORTANT | Deux graphiques avec le même numéro magique ouvraient chaque signal deux fois | Verrou par compte et numéro magique, avec un battement toutes les 30 s : le second graphique reste inactif et l'indique. |
| I8 | IMPORTANT | Fermeture sur coupe-circuit tentée une seule fois, aucune notification push | Nouvel essai toutes les 30 s tant qu'il reste des positions, et `SendNotification` en réel. |
| I9 | IMPORTANT | Après une ouverture, une position plus ancienne pouvait recevoir les données (R, volume) de la nouvelle | La position est retrouvée par `res.deal → DEAL_POSITION_ID`. En secours, seule une position sans données mémorisées est prise. |
| I11 | IMPORTANT | Filtre de volatilité passant si l'ATR(240) était illisible ; handle non vérifié | Handle vérifié dans `OnInit` ; entrée refusée si la volatilité est illisible. |
| I12 | IMPORTANT | Risque personnalisé accepté jusqu'à 10 %, magic 0, glissement négatif | Risque personnalisé limité à 1 % ; magic > 0, glissement ≥ 0 et risque au lot minimum de 0 à 2 % vérifiés (`INIT_PARAMETERS_INCORRECT`). |
| M18 | MINEUR, traité comme important | Si la pose du SL et la fermeture échouaient toutes les deux, la position restait sans SL | `ManagePositions` vérifie à chaque tick qu'aucune position du robot n'est sans SL. Sinon, il pose le SL à 1 R ou ferme la position. |
| M16, M19 | MINEUR | Table Fed jusqu'en 2026 ; pas de pause des fêtes | Dates Fed de janvier et mars 2027 ajoutées (au-delà : détection en direct dans le calendrier MT5). Pause du 24/12 au 2/01 (`InpSkipYearEnd`). |

## Points acceptés (non corrigés) et pourquoi

| Id | Point | Raison |
|---|---|---|
| I3 | Marge à 1:30 : avec 10 positions en profil Maximum, les dernières entrées sont réduites | `CalcLots` réduit déjà le volume à 90 % de la marge libre. Testé à levier 30 : 0 ordre refusé sur 19 ans. |
| I4 | Drawdown p95 de Dynamique et Maximum au-dessus de 20 % | Les préréglages fixent le coupe-circuit à 25 % et 30 %, et le budget journalier (B3) ramène le p95 sous ces seuils. Le paramètre par défaut reste 20 %, plus prudent. |
| I10 | Filtre news inactif dans le testeur et sans effet si le calendrier est indisponible | Les décisions de la Fed sont dans la table (testeur). Le reste est documenté : le filtre news avait un effet mesuré faible dans les versions précédentes. En réel, IC Markets fournit le calendrier. |
| M1-M15, M17, M20-M22 | Journalisation, CPU du panneau, commentaires, statistiques du rapport MT5, semaines de décalage horaire, maintien des positions perdantes après 15 h (testé dans les versions précédentes : identique), etc. | Sans risque financier direct ; listés pour une version ultérieure. |

## Vérifications après corrections

- Compilation stricte dans l'émulateur (`-Wall -Wextra -Werror`, entrées en lecture seule) : **0 erreur, 0 avertissement**. La compilation dans MetaEditor doit être refaite chez vous (F7).
- Résultats sur 19 ans **identiques au centime** avant et après la correction M18 (Équilibré +3 130,93 %).
- 19 scénarios automatiques : voir `tools/verify/last_report_eurusd.md`.
