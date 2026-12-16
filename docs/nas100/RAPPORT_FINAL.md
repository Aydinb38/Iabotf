# Rapport final — IABot NAS100

> **Test final : ÉCHEC.** Sur la période de réserve (juillet 2025 → novembre 2026), jamais regardée avant et testée
> une seule fois : **153 trades, facteur de profit 0,92, repli maximal 10,2 %** (borne fixée d'avance : 8,9 %).
>
> **NON VALIDÉ : porte du Sharpe dégonflé non franchie** (0,585 pour 0,95 exigé), et porte de la période de réserve
> non franchie.
>
> **Conclusion fixée avant le test pour cette issue : ne pas utiliser ce robot pour trader.** D'après les calculs
> faits avant l'ouverture, un tel échec arrive 9 à 10 fois sur 100 si l'avantage mesuré est intact, environ 25 fois
> sur 100 s'il est divisé par deux, et une fois sur deux s'il n'existe pas.
>
> Ceci n'est pas un conseil financier.

## 1. La demande et la réponse courte

**Demande :** un robot de trading « IA » en scalping sur le Nasdaq, avec la stratégie la plus rentable possible.

**Réponse courte :**

- Personne ne peut promettre « la stratégie la plus rentable du monde », et ce projet ne l'a pas trouvée. Il a
  cherché un avantage mesurable, l'a testé avec des règles écrites avant chaque test, puis l'a soumis à un test
  final sur des données jamais regardées. **Ce test final a échoué.**
- **Le scalping n'a pas de base sur ce marché pour un particulier.** Aux horizons de 1 à 30 minutes, aucun avantage
  mesuré sur 2011-2018 ne dépasse le coût d'un aller-retour sur un CFD (écart achat/vente et glissement). La
  recherche documentaire n'a trouvé aucune source montrant un scalping rentable, frais compris, sur un CFD Nasdaq 100.
- **L'apprentissage automatique a été essayé et rejeté.** Des arbres boostés et une régression logistique, appris
  sur le passé seulement, prévoyaient le mouvement à 15-30 minutes avec une corrélation de 0,02 à 0,05 hors
  échantillon, soit un gain égal au coût. Utilisés comme filtre, ils écartaient des trades qui faisaient mieux que
  ceux qu'ils gardaient.
- **Le meilleur candidat** est une règle de momentum de séance : trader seulement dans le sens de l'écart
  d'ouverture, quand le cours s'éloigne de l'ouverture plus que d'habitude à cette heure-là. Elle donne environ un
  trade tous les deux jours, tenu 1 h 30 en moyenne, et ne garde rien la nuit. L'« IA » du robot se limite à des
  statistiques adaptatives : bruit recalculé chaque jour, réglages re-sélectionnés tous les six mois.
- Sur 2019-2025, cette règle franchissait huit des neuf portes de la période de décision, avec un facteur de profit
  de 1,33 et une statistique t de 2,93. Seule manquait celle du Sharpe dégonflé, qui avertissait qu'un tel
  résultat, trouvé après 406 essais, pouvait venir du nombre d'essais. **Le test final va dans le sens de cet
  avertissement.**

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

Le robot MetaTrader reproduit le moteur de recherche trade par trade : 761 trades sur 761 sur la période de
décision, 153 sur 153 sur la réserve. Avec ses protections par défaut et le glissement du modèle de coûts, son
compte passe de 10 000 à 10 026,21 sur la réserve. Détail de toutes les mesures : [`VALIDATION.md`](VALIDATION.md).

## 3. Pourquoi l'échec ne vient pas de l'exécution ni des données

- **Exécution.** Le rejeu sur les cotations tick par tick de la réserve (juillet 2025 → mai 2026) donne le même
  facteur de profit que le moteur M1 : 0,87 dans les deux cas pour la configuration du robot.
- **Données.** Les mêmes règles sur les contrats à terme NQ et ES, d'autres flux de données, donnent 0,89 et 0,67.
- **Sens.** Ni les achats (0,81) ni les ventes (1,00) ne tiennent.
- **Procédure.** Au lancement, les 25 fenêtres antérieures de la marche avant ont été refaites à l'identique et les
  fichiers d'entrée vérifiés contre leurs empreintes figées ; la commande a été lancée une seule fois.

Un constat, à ne pas sur-interpréter : sur la réserve, la règle figée d'origine (sans re-sélection) fait mieux que
la marche avant (facteur de profit 1,28 sur 190 trades, t = 1,10), et 88 % des 108 combinaisons de réglages restent
rentables. Le réglage choisi pour le premier semestre 2026 a perdu 9,8 R à lui seul. Retenir maintenant une de ces
variantes serait un choix fait après avoir vu le résultat : ce n'est pas un résultat. Seul un test sur des données
futures pourrait les juger.

## 4. Ce qui a été construit

| Élément | Contenu | Où |
|---|---|---|
| Données | CFD Nasdaq 100 en bougies M1 2011 → 2026, ticks achat/vente 2021 → 2026, contrats à terme NQ et ES, de sources publiques, avec contrôles de qualité | [`ENVIRONNEMENT.md`](ENVIRONNEMENT.md) |
| Recherche documentaire | 462 sources recensées sur les avantages intrajournaliers du Nasdaq et sur les échecs documentés | [`research/nas100/RAPPORT_RECHERCHE.md`](../../research/nas100/RAPPORT_RECHERCHE.md) |
| Moteur de recherche | Simulation à la minute avec coûts réels, contrôlé de trois façons indépendantes (réécriture : 146 309 trades identiques des deux côtés ; perturbation du futur ; causalité de la marche avant) | `tools/nas100/`, [`REVUE.md`](REVUE.md) § 4 |
| Protocole | Découpage du temps verrouillé dans le code, 406 essais journalisés, portes écrites avant les tests, pré-enregistrement du test final, empreintes des données, témoin d'ouverture | [`JOURNAL_ESSAIS.md`](JOURNAL_ESSAIS.md), [`SPEC.md`](SPEC.md) |
| Robot MetaTrader 5 | `IABot_NAS100.mq5` : stop posé chez le courtier dès l'entrée et garde-fou permanent, coupe-circuits, horloge du serveur apprise, journal d'exécution, panneau | [`MQL5/Experts/IABot/IABot_NAS100.mq5`](../../MQL5/Experts/IABot/IABot_NAS100.mq5) |
| Banc d'essai du robot | Émulateur MQL5 du dépôt (compilation stricte, version instrumentée), 37 scénarios de pannes conformes, deux tours de relecture indépendante | `tools/mql5emu/`, [`REVUE.md`](REVUE.md) § 5 |

Les données, le moteur, le protocole et le banc d'essai restent utilisables pour juger une autre idée, vite et sans
se mentir.

## 5. Limites à connaître

- Le robot n'a **jamais été compilé dans MetaEditor** ni exécuté dans MetaTrader : il l'a été dans l'émulateur du
  dépôt, qui ne simule ni les exécutions partielles, ni la synchronisation réelle de l'historique, ni le régime
  d'horloge d'un vrai courtier ([`REVUE.md`](REVUE.md) § 5).
- Les coûts sont mesurés sur des données publiques, pas chez votre courtier.
- Sur 2019-2025, le gain reposait sur quelques grosses journées (sans les 5 % de meilleurs trades, facteur de profit
  0,90), et les ventes étaient à l'équilibre (1,04).
- Le régime de marché de la période de réserve était en partie connu de l'auteur avant l'ouverture, sans résultat
  de stratégie calculé ([`JOURNAL_ESSAIS.md`](JOURNAL_ESSAIS.md) § 3.8). Cela aurait pu avantager le test ; il a
  échoué quand même.

## 6. Et maintenant

- **Ne tradez pas ce robot**, ni en réel ni pour prendre une décision. Aucun profil de réglages prêt à charger n'est
  livré. Le [guide](GUIDE_INSTALLATION.md) reste publié pour qui veut l'étudier dans le testeur de stratégie ou sur
  un compte de démonstration.
- **Toute nouvelle idée doit être jugée sur des données postérieures au 30/11/2026** : la période de réserve est
  consommée. La seule méthode honnête : écrire la règle et ses seuils d'abord, puis la faire tourner en
  démonstration sans la modifier en cours de route, pendant au moins un an (une centaine de trades au rythme de
  cette règle), en sachant que même cela ne départage qu'imparfaitement ([`JOURNAL_ESSAIS.md`](JOURNAL_ESSAIS.md)
  § 4.3).
- **Méfiez-vous de tout robot vendu comme « scalping IA rentable »** sur un indice en CFD : ce projet n'en a trouvé
  aucune trace vérifiable dans la littérature, et ses propres mesures vont dans le même sens.

## 7. Documents

| Document | Contenu |
|---|---|
| [`VALIDATION.md`](VALIDATION.md) | Toutes les mesures, test final compris |
| [`JOURNAL_ESSAIS.md`](JOURNAL_ESSAIS.md) | Tout ce qui a été essayé, le pré-enregistrement (§ 4) et le résultat du test final (§ 5) |
| [`REVUE.md`](REVUE.md) | Relectures indépendantes, corrections, ce qui n'a pas pu être testé |
| [`SPEC.md`](SPEC.md) | Règles exactes de la stratégie et du robot |
| [`GUIDE_INSTALLATION.md`](GUIDE_INSTALLATION.md) | Installer et étudier le robot dans MetaTrader 5 |
| [`ENVIRONNEMENT.md`](ENVIRONNEMENT.md) | Données, outils, commandes pour tout rejouer |
| `reports/nas100/` | Résultats bruts (JSON, CSV) |
