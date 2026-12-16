# Rapport final — IABot NAS100

> **Test final : ÉCHEC.** Sur la période de réserve (juillet 2025 → novembre 2026), testée une seule fois et sur
> laquelle aucun résultat de cette stratégie n'avait été calculé avant (son régime de marché, ses coûts et des
> résultats publiés de variantes de la même famille étaient en partie connus :
> [`JOURNAL_ESSAIS.md`](JOURNAL_ESSAIS.md) § 3.8) : **153 trades, facteur de profit 0,92, repli maximal 10,2 %**
> (borne fixée d'avance : 8,9 %).
>
> **NON VALIDÉ : porte du Sharpe dégonflé non franchie** (0,585 pour 0,95 exigé), et porte de la période de réserve
> non franchie.
>
> **Conclusion fixée avant le test pour cette issue** ([`JOURNAL_ESSAIS.md`](JOURNAL_ESSAIS.md) § 4.5) : **« NON
> VALIDÉ, porte de la réserve non franchie, et le test contredit l'avantage mesuré : ne pas l'utiliser. »** Ni en
> réel, ni en démonstration. D'après les calculs faits avant l'ouverture, un tel échec arrive 9 à 10 fois sur 100 si
> l'avantage mesuré est intact, environ 25 fois sur 100 s'il est divisé par deux, et une fois sur deux s'il n'existe
> pas.
>
> Ceci n'est pas un conseil financier. Le trading de CFD avec effet de levier peut faire perdre rapidement le capital
> engagé.

## 1. La demande et la réponse courte

**Demande :** un robot de trading « IA » en scalping sur le Nasdaq, avec la stratégie la plus rentable possible.

**Réponse courte :**

- Personne ne peut promettre « la stratégie la plus rentable possible », et ce projet ne l'a pas trouvée. Il a
  cherché un avantage mesurable, l'a testé avec des règles écrites avant chaque test, puis l'a soumis à un test
  final sur une période jamais testée. **Ce test final a échoué.**
- **Le scalping n'a pas de base sur ce marché pour un particulier.** Aux horizons de 1 à 30 minutes, aucun avantage
  mesuré sur 2011-2018 ne dépasse le coût d'un aller-retour sur un CFD (écart achat/vente et glissement). La
  recherche documentaire n'a trouvé aucune source montrant un scalping rentable, frais compris, sur un CFD Nasdaq 100.
- **L'apprentissage automatique a été essayé et rejeté.** Des arbres boostés, appris sur 2011-2015 et testés sur
  2016-2018, prévoyaient le mouvement à 15-30 minutes avec une corrélation de 0,02 à 0,05 hors échantillon, soit un
  gain égal au coût. Utilisés comme filtre des trades, avec une régression logistique (marche avant 2014-2018), ces
  modèles écartaient des trades qui faisaient mieux que ceux qu'ils gardaient.
- **Le meilleur candidat** est une règle de momentum de séance : trader seulement dans le sens de l'écart
  d'ouverture, quand le cours s'éloigne de l'ouverture plus que d'habitude à cette heure-là. Elle donne environ un
  trade tous les deux jours, tenu 1 h 30 en moyenne, et ne garde rien la nuit. L'« IA » du robot se limite à des
  statistiques adaptatives : le robot recalcule chaque jour le bruit habituel de chaque heure ; ses réglages
  devaient être re-sélectionnés tous les six mois hors du robot (`tools/nas100/reselect.py`), règle sans objet
  depuis l'échec.
- Sur 2019-2025, cette règle franchissait huit des neuf portes de la période de décision, avec un facteur de profit de
  1,33 et une statistique t de 2,93. Parmi les trois portes recalculées sans 2021
  ([`JOURNAL_ESSAIS.md`](JOURNAL_ESSAIS.md) § 3.7), deux ne tenaient qu'avec cette année (sans elle : facteur de
  profit 1,245 et efficacité de la marche avant 0,40) ; la statistique t tombait sans elle à 2,02, juste au-dessus du
  seuil de 2. Sans 2024, l'efficacité passait aussi sous son seuil de 0,5 (0,495, que le journal arrondit à 0,50).
  Seule manquait la porte du Sharpe dégonflé, qui avertissait qu'un tel résultat, trouvé après 406 essais, pouvait
  venir du nombre d'essais. **Le test final contredit l'avantage mesuré, comme cet avertissement le laissait
  craindre.**

## 2. Chiffres clés

| | Période de décision 2019-01 → 2025-06 (marche avant) | Période de réserve 2025-07 → 2026-11 (test final) |
|---|---:|---:|
| Trades | 762 | 153 |
| Facteur de profit (rendements en % du prix, net de coûts) | 1,33 | **0,92** |
| Résultat moyen par trade | +5,0 pb | −1,34 pb |
| Statistique t | 2,93 | −0,45 |
| Trades gagnants | 40,7 % | 36,6 % |
| Compte simulé, dépôt 10 000, risque 0,5 % par trade | +74,2 % en 6,5 ans | +0,15 % en 1 an et 5 mois |
| Repli maximal du compte | 9,9 % | **10,2 %** |

Le robot MetaTrader, exécuté dans l'émulateur du dépôt, reproduit le moteur de recherche trade par trade : 761 trades
sur 761 sur la période de décision avec ses réglages de signal par défaut fixes (1,2 ; 0,5 ; 60 ; 1,0 ; 2), ce qui est
une autre simulation que la marche avant du tableau, et 153 sur 153 sur la réserve avec les réglages choisis par la
marche avant. Les deux comparaisons suivent les mêmes conventions : lot fixe, sans glissement, sans décision
anticipée, sans filtre d'écart ni coupe-circuits (`tools/nas100/equivalence_emu.py` pour 2019-2025,
`tools/nas100/holdout_ea.py` pour la réserve ; résultats dans `reports/nas100/equivalence_emu_2019_2025.json` et
`holdout_robot.json`). Avec tous ses réglages par défaut, dans l'émulateur (qui n'exerce pas la décision anticipée de
5 s), le robot prend 748 trades sur la période de décision : son filtre d'écart refuse 14 des 761 trades, et l'un de
ces refus en libère un autre plus tard dans la journée. Avec ses protections par défaut et le glissement du modèle de
coûts, son compte passe de 10 000 à 10 026,21 sur la réserve.

**Analyses secondaires** (fixées d'avance, descriptives, sans effet sur l'issue : journal § 4.4). La règle figée
d'origine, sans re-sélection, donne un facteur de profit de 1,28 sur 190 trades (t = 1,10) ; la médiane des 108
combinaisons de réglages tombe à 1,12 (1,32 sur 2019-2025) ; aucune de ces lectures n'atteint une statistique t de 2.
Le premier semestre 2026 a perdu 9,8 R avec le réglage choisi pour lui (k = 1,5, un trade par jour) ; le repli
maximal, du 24/11/2025 au 30/07/2026 (dates tirées de `reports/nas100/holdout_trades.csv`), comprend aussi décembre
2025 (−4,2 R) et juillet 2026 (−7,5 R). Retenir maintenant une de ces variantes serait un choix fait après avoir vu
le résultat : ce n'est pas un résultat. Détail de toutes les mesures : [`VALIDATION.md`](VALIDATION.md).

## 3. L'échec ne vient ni de l'exécution simulée ni des données

- **Exécution.** Sur la partie de la réserve couverte par les cotations tick par tick (juillet 2025 → 24 mai 2026 :
  81 trades du moteur sur 153, 80 dans le rejeu), le rejeu dans la configuration du robot donne le même facteur de
  profit que le moteur M1 : 0,87 dans les deux cas. L'exécution chez un vrai courtier, elle, n'a pas été testée
  (§ 5).
- **Données.** Les mêmes règles sur les contrats à terme NQ (données jusqu'au 24/11/2026, 150 trades) et ES
  (jusqu'au 31/07/2026 seulement, 94 trades), d'autres flux de données, donnent 0,89 et 0,67.
- **Sens.** Achats en perte (0,81), ventes à l'équilibre (1,00 ; +5,0 R) : aucun des deux sens ne porte l'avantage
  mesuré.
- **Procédure.** Au lancement, les 25 fenêtres antérieures de la marche avant ont été refaites à l'identique et les
  fichiers d'entrée vérifiés contre leurs empreintes figées ; la commande a été lancée une seule fois.

## 4. Ce qui a été construit

| Élément | Contenu | Où |
|---|---|---|
| Données | CFD Nasdaq 100 en bougies M1 2011 → 2026, ticks achat/vente 2021 → 2026, contrats à terme NQ et ES, de sources publiques, avec contrôles de qualité | [`ENVIRONNEMENT.md`](ENVIRONNEMENT.md) |
| Recherche documentaire | 462 sources recensées sur les avantages intrajournaliers du Nasdaq et sur les échecs documentés | [`research/nas100/RAPPORT_RECHERCHE.md`](../../research/nas100/RAPPORT_RECHERCHE.md) |
| Moteur de recherche | Simulation à la minute avec coûts réels, contrôlée de trois façons indépendantes (réécriture : 146 309 trades des deux côtés, aucun d'un seul côté, 146 221 identiques et 88 écarts de 0,10 à 0,56 point sur une sortie au stop ; perturbation du futur ; causalité de la marche avant) | `tools/nas100/`, [`REVUE.md`](REVUE.md) § 4 |
| Protocole | Découpage du temps verrouillé dans le code, 406 essais journalisés, portes écrites avant les tests, pré-enregistrement du test final, empreintes des données, témoin d'ouverture | [`JOURNAL_ESSAIS.md`](JOURNAL_ESSAIS.md), [`SPEC.md`](SPEC.md) |
| Robot MetaTrader 5 | `IABot_NAS100.mq5` : stop posé chez le courtier dès l'entrée et garde-fou permanent, coupe-circuits, horloge du serveur apprise, journal d'exécution, panneau | [`MQL5/Experts/IABot/IABot_NAS100.mq5`](../../MQL5/Experts/IABot/IABot_NAS100.mq5) |
| Banc d'essai du robot | Émulateur MQL5 du dépôt (compilation stricte, version instrumentée), 37 scénarios de pannes conformes, deux tours de relecture indépendante | `tools/mql5emu/`, [`REVUE.md`](REVUE.md) § 5 |

Les données, le moteur, le protocole et le banc d'essai restent utilisables pour explorer une autre idée ; la juger
demandera des données postérieures au 30/11/2026 (§ 6).

## 5. Limites à connaître

- Le robot n'a **jamais été compilé dans MetaEditor** ni exécuté dans MetaTrader : il l'a été dans l'émulateur du
  dépôt, qui ne simule ni les exécutions partielles, ni la synchronisation réelle de l'historique, ni le régime
  d'horloge d'un vrai courtier ([`REVUE.md`](REVUE.md) § 5).
- Les coûts sont mesurés sur des données publiques, pas chez votre courtier.
- Sur 2019-2025, le gain reposait sur quelques grosses journées (sans les 5 % de meilleurs trades, facteur de profit
  0,90), et les ventes étaient à l'équilibre (1,04).
- Le régime de marché et les coûts de la période de réserve, ainsi que des résultats publiés de variantes de la
  même famille, étaient en partie connus de l'auteur avant l'ouverture, sans résultat de cette stratégie calculé
  ([`JOURNAL_ESSAIS.md`](JOURNAL_ESSAIS.md) § 3.8). Cela aurait pu avantager le test ; il a échoué quand même.

## 6. Et maintenant

- **N'utilisez pas ce robot, ni en réel ni en démonstration.** C'est la conclusion fixée d'avance pour un ÉCHEC ;
  l'usage en démonstration était la suite prévue pour l'issue NON CONCLUANT. Le § 4.6 du journal prévoyait de livrer
  les réglages choisis pour la fenêtre en cours ; l'ÉCHEC prime : ni ces réglages ni aucun profil ne sont livrés, et
  les valeurs par défaut du robot ne sont pas une recommandation. Le code et le [guide](GUIDE_INSTALLATION.md)
  restent publiés comme documentation ; un rejeu dans le testeur de stratégie, à titre d'étude, n'a aucune valeur de
  validation.
- **Écart déclaré à [`REGLES.md`](REGLES.md) § 8.4.** En cas d'échec, les règles prévoient un retour à la
  conception (trois cycles au plus), puis, si rien ne passe, de livrer le meilleur candidat marqué NON VALIDÉ, de
  déconseiller l'argent réel et de proposer des pistes. L'échec au sens du § 8.4 était acquis avant le test final
  (porte du Sharpe dégonflé : [`JOURNAL_ESSAIS.md`](JOURNAL_ESSAIS.md) § 3.7 et § 4.5) : le retour à la conception
  était dû dès ce moment. Le projet a préféré soumettre le candidat existant au test final pré-enregistré ; cette
  décision est notée au journal (§ 3.7 : « prise après avoir vu un bon résultat »), mais pas comme un écart à cette
  règle. Depuis l'ouverture de la réserve, toutes les données du dépôt ont été vues : un nouveau cycle ne pourrait
  être jugé que sur des données postérieures au 30/11/2026. Le candidat est livré marqué NON VALIDÉ et l'argent réel
  est déconseillé.
- **Pistes.**
  1. Juger une version figée et écrite d'avance sur des données postérieures au 30/11/2026, avec le moteur du dépôt,
     sans faire tourner le robot. Aucune variante ne se distingue aujourd'hui : la règle d'origine sans re-sélection,
     par exemple, fait 1,28 sur la réserve (t = 1,10), mais 1,20 sur 2019-2025 (t = 1,85 ; 102ᵉ des 108 combinaisons
     au facteur de profit, journal § 3.7, et 82ᵉ au Sharpe, critère de la marche avant, d'après
     `tools/nas100/grid_report.py`), et 88 % des 108 combinaisons sont rentables sur la réserve (médiane 1,12). Tout
     choix fait maintenant l'est après coup. Au rythme de 2019-2025 (118 trades par an pour la marche avant, environ
     130 pour la règle d'origine), une centaine de trades demande neuf à dix mois, et onze au rythme de la marche
     avant sur la réserve (153 trades en 17 mois) ; le § 4.3 du journal, calculé pour la marche avant, montre que même
     120 à 200 trades ne départagent qu'imparfaitement.
  2. Toute autre idée ou tout autre horizon est un nouveau cycle de recherche, avec ses règles écrites avant les
     tests. La recherche n'a trouvé aucun avantage de scalping net de coûts ; la seule règle intrajournalière qu'elle
     a trouvée avec des preuves répliquées, frais compris, sur le Nasdaq est le momentum de séance « zone de bruit »
     (Zarattini, Aziz, Barbon, 2024 ; [`RAPPORT_RECHERCHE.md`](../../research/nas100/RAPPORT_RECHERCHE.md) § 1).
     Ce sont des backtests, publiés pour la plupart dans des blogs ou des prépublications non relus (même rapport,
     § 3.1 et § 7), et c'est la famille de ce robot, dont la variante étudiée ici a échoué sur la réserve.
  3. Ne pas trader cette stratégie est une issue légitime.
- **Le risque des CFD est réel.** Avec l'effet de levier, le capital engagé peut fondre vite : 74 à 89 % des comptes
  CFD de particuliers européens perdent de l'argent
  ([`RAPPORT_RECHERCHE.md`](../../research/nas100/RAPPORT_RECHERCHE.md) § 1).
- **Méfiez-vous de tout robot vendu comme « scalping IA rentable »** sur un indice en CFD : ce projet n'en a trouvé
  aucune trace vérifiable dans la littérature, et ses propres mesures vont dans le même sens.

## 7. Documents

| Document | Contenu |
|---|---|
| [`VALIDATION.md`](VALIDATION.md) | Toutes les mesures, test final compris |
| [`JOURNAL_ESSAIS.md`](JOURNAL_ESSAIS.md) | Tout ce qui a été essayé, le pré-enregistrement (§ 4) et le résultat du test final (§ 5) |
| [`REVUE.md`](REVUE.md) | Relectures indépendantes, corrections, ce qui n'a pas pu être testé |
| [`SPEC.md`](SPEC.md) | Règles exactes de la stratégie et du robot |
| [`GUIDE_INSTALLATION.md`](GUIDE_INSTALLATION.md) | Documentation du robot : compilation, rejeu d'étude dans le testeur, messages, journal d'exécution |
| [`ENVIRONNEMENT.md`](ENVIRONNEMENT.md) | Données, outils, commandes pour tout rejouer |
| `reports/nas100/` | Résultats bruts (JSON, CSV) |
