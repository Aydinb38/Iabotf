# Guide d'installation — IABot_Scalper v2.01

> **À lire avant tout.**
> - **Le robot est NON VALIDÉ** : son holdout est perdant (PF 0,84). Il est livré pour la démo et pour suivre
>   l'effet, pas pour gagner de l'argent.
> - **Démo uniquement.** Le passage en réel est déconseillé, et il ne doit se faire que sur votre décision
>   explicite.
> - **Accord écrit de Fusion obligatoire.** Le contrat de Fusion Markets EU (clause 15.14) interdit les robots sans
>   cet accord, donné avant l'activation. Sans lui, pas de compte réel.
> - **Durée minimale de détention.** Le même contrat qualifie d'abusives les positions fermées en moins de
>   5 minutes. L'EA ne ferme jamais volontairement une position avant 330 s : `InpMinHoldSec`, minimum 300.
> - Ce n'est pas un conseil financier.

## 1. Ce que fait le robot (défauts = candidat C6)

- **Une vente d'EURUSD par jour ouvré**, de 13:45 à 14:00 heure de Francfort, juste avant le benchmark de change
  européen (WM/Reuters 14:00 CET). Les banques achètent des dollars avant ce fixing ; l'EA vend l'euro pendant ces
  15 minutes.
- **Stop de catastrophe** à 3 × la volatilité de la même fenêtre sur 20 jours. Sur 2020-2025 : 17 pips en
  médiane, entre 14 et 22 pips dans la moitié des cas.
  Taille calculée pour risquer 0,25, 0,5 ou 1 % du capital, commission comprise.
- **Jours sans trade** : décisions de la BCE, fériés TARGET, 24/12 → 02/01. Aucune position au-delà de la clôture
  du vendredi.
- **Fréquence** : environ 245 trades par an. Au plus une position à la fois avec les défauts.

## 2. Fichiers

| Fichier du dépôt | Destination dans MT5 |
|---|---|
| `IABot_Scalper/mql5/IABot_Scalper/IABot_Scalper.mq5` | `<dossier des données>\MQL5\Experts\IABot_Scalper\IABot_Scalper.mq5` |
| `IABot_Scalper/sets/IABot_Scalper_Prudent.set`, `_Standard.set`, `_Dynamique.set` | `<dossier des données>\MQL5\Presets\` (graphique) et `<dossier des données>\MQL5\Profiles\Tester\` (testeur) |
| `IABot_Scalper/outils/surveillance.py`, `outils/validation.py`, `reports/c2/C6_trades.csv` | Sur votre PC, dans le dossier `IABot_Scalper` du dépôt (Python 3.8 ou plus récent, sans autre bibliothèque) |

Le dossier des données s'ouvre depuis MT5 : `Fichier > Ouvrir le dossier des données`.

## 3. Compilation

1. Ouvrir `IABot_Scalper.mq5` dans MetaEditor (F4 depuis MT5), puis Compiler (F7).
2. **Résultat attendu : 0 erreur, 0 avertissement.** Ce résultat **n'a pas été vérifié par Claude dans
   MetaEditor**. Le code a été vérifié dans l'émulateur MQL5 du projet : lint, compilation C++ stricte sans aucun
   avertissement, exécution instrumentée sans erreur (`reports/fumee/LISEZMOI.md`).
3. En cas d'erreur ou d'avertissement, transmettre le journal de compilation (onglet `Erreurs`) pour correction.

En ligne de commande :
```
"C:\Program Files\<terminal>\metaeditor64.exe" /compile:"<dossier des données>\MQL5\Experts\IABot_Scalper\IABot_Scalper.mq5" /log:"C:\temp\compile.log"
```
Le journal est en UTF-16.

## 4. Backtest dans le testeur MT5 (à faire une fois, avant la démo)

1. Testeur de stratégie (Ctrl+R) :
   - Expert `IABot_Scalper\IABot_Scalper` ; symbole `EURUSD` ;
   - période du graphique : indifférente (l'EA lit les barres M1) ;
   - **Modélisation : « Chaque tick basé sur les ticks réels »** ;
   - dates 2020.01.01 → 2025.11.30 ; dépôt 5 000 USD ; levier 1:30 ;
   - onglet Paramètres : `Charger` → `IABot_Scalper_Standard.set`.
2. Après le test, vérifier :
   - **le nombre de trades** : environ 240 par an, donc environ 1 440 sur la période ;
   - **les heures d'entrée** : 14:45 heure serveur, ou 15:45 pendant les semaines où les heures d'été américaine
     et européenne diffèrent (mi-mars et fin octobre). Dans tous les cas, 13:45 à Francfort. **La sortie a lieu
     15 minutes plus tard** ;
   - **la colonne Commission du rapport.** Le testeur ne compte la commission que si le courtier l'a configurée sur
     son serveur. Si elle vaut 0, ajouter la commission de Fusion à l'analyse : `--cout-lot 4.9` dans
     `validation.py`, soit environ 4,50 USD par 100 000 USD de notionnel ;
   - **le journal** : aucune ligne `echec`, `ERREUR_ORDRE` ni `ATTENTION`.
3. Analyser l'export (`Common\Files\IABot_Scalper_EURUSD_26120101_trades.csv`) :
   ```
   python -I outils/validation.py IABot_Scalper_EURUSD_26120101_trades.csv --depot 5000 --essais 187 --seuil-dd 15
   ```
   Repère : la simulation de la validation donne PF 1,19, t 2,53, DD max 6,5 % sur cette période
   (`docs/VALIDATION.md`). Le résultat du testeur dépend des spreads réels de Fusion dans l'historique de ticks.
   **Un PF nettement plus bas signale un coût d'exécution plus élevé que prévu**, ce qui suffit à annuler
   l'avantage.

Automatisation possible avec un terminal de test en mode portable : fichier `run.ini`, section `[Tester]`, avec
`Expert=IABot_Scalper\IABot_Scalper`, `Symbol=EURUSD`, `Model=4`, `FromDate=2020.01.01`, `ToDate=2025.11.30`,
`Deposit=5000`, `Leverage=1:30`, `ExpertParameters=IABot_Scalper_Standard.set`, `Report=reports\C6_2020_2025`.
Lancement : `terminal64.exe /portable /config:run.ini`.

## 5. Démo (au moins 3 mois et 50 trades)

1. Ouvrir un compte démo Fusion Markets (entité UE, compte Zero, mode **hedging**) dans MT5.
2. Activer les notifications : `Outils > Options > Notifications`, saisir votre MetaQuotes ID (application MT5 du
   téléphone).
3. Ouvrir un graphique EURUSD et y glisser l'EA.
   - Onglet Commun : cocher « Autoriser le trading algorithmique ».
   - Onglet Paramètres : `Charger` → le profil choisi. **Prudent conseillé**, ou Standard.
   - Bouton « Algo Trading » de la barre d'outils : activé.
4. Vérifier dans l'onglet `Experts` :
   - `IABot_Scalper: pret sur EURUSD (risque …)` ;
   - `… dates de decision BCE chargees (derniere : 2027.12.16)` ;
   - **aucune ligne** `ATTENTION serveur a UTC…`. Si elle apparaît, l'horloge du serveur ne suit pas la règle
     « New York + 7 h » : ne pas continuer sans corriger `InpServerUtcWinter` et `InpServerDst`.
5. Laisser tourner en continu, terminal ouvert, et appliquer `docs/SURVEILLANCE.md` chaque semaine.

**Hébergement.**
- Les serveurs de Fusion sont à New York (Equinix NY4). Un VPS Windows proche (par exemple NYCServers, partenaire
  de Fusion) réduit la latence et garde le terminal ouvert.
- L'hébergement virtuel intégré à MT5 (MetaQuotes) fait tourner l'EA à distance. Les fichiers que l'EA écrit
  (export, journal) restent alors sur l'hébergement et ne reviennent pas dans votre terminal (à vérifier dans la
  documentation de MetaQuotes). Pour la surveillance, préférez un VPS auquel vous avez accès, ou votre PC.

**Paramètres à laisser tels quels** : heures, fuseaux, stop, jours, filtres, calendrier et horloge. Toute
modification crée une **nouvelle stratégie non validée**.

Paramètres modifiables :
- le profil de risque, en chargeant un autre `.set` ;
- `InpMagic`, s'il y a plusieurs graphiques ;
- `InpNotify` ;
- `InpEcbExtraDates`, pour les dates BCE au-delà de 2027.

## 6. Passage en réel (déconseillé)

Uniquement si **toutes** les conditions suivantes sont réunies :
1. accord écrit de Fusion Markets EU pour l'usage de ce robot (clause 15.14) ;
2. démo d'au moins 3 mois et 50 trades sans aucun critère d'arrêt (`docs/SURVEILLANCE.md`), avec un coût mesuré
   nettement sous 0,85 pb ;
3. décision explicite de votre part, en connaissance du verdict NON VALIDÉ et du holdout perdant ;
4. profil **Prudent** (0,25 % par trade), avec un capital que vous acceptez de perdre.

## 7. Arrêter le robot

- **Arrêt normal** : retirer l'EA du graphique. Une position en cours se ferme seule à 14:00 Francfort tant que le
  terminal tourne ; sinon, la fermer à la main.
- **Arrêt de sécurité automatique** : quand le drawdown depuis le pic atteint le seuil du profil, l'EA ferme tout,
  envoie une notification et refuse toute nouvelle entrée. Pour réarmer : `InpResetHalt=true`, puis le remettre à
  `false`. **Ne réarmer qu'après analyse** (`docs/SURVEILLANCE.md` §5).
