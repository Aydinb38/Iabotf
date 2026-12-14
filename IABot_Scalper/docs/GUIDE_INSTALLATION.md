# Guide d'installation — IABot_Scalper v2.03

> **À lire avant tout.**
> - **Le robot est NON VALIDÉ** : son holdout est perdant (PF 0,84). Il est livré pour la démo et pour suivre
>   l'effet, pas pour gagner de l'argent.
> - **Démo uniquement.** Le passage en réel est déconseillé. Il ne doit se faire que sur votre décision explicite.
> - **Accord écrit de Fusion obligatoire.** Le contrat de Fusion Markets EU (clause 15.14) interdit les robots sans
>   cet accord, donné avant l'activation. Sans lui, pas de compte réel.
> - **Durée minimale de détention.** Le même contrat qualifie d'abusives les positions fermées en moins de
>   5 minutes. L'EA ne ferme jamais volontairement une position avant 330 s (`InpMinHoldSec`, minimum 300).
>   - Seul le stop de catastrophe, placé chez le courtier, peut fermer une position plus tôt, toujours en perte.
>   - Fréquence : 10 trades sur 5 037 de 2005 à 2025, dont 2 sur 2020-2025, soit environ un tous les deux ans.
>   - Incident possible : si le courtier n'a pas posé ce stop et que le prix le franchit, l'EA ferme lui-même la
>     position, au besoin avant 5 minutes, et vous prévient (« AVANT la duree minimale »).
>   - À signaler à Fusion dans la demande d'accord.
> - Ce n'est pas un conseil financier.

## 1. Ce que fait le robot (défauts = candidat C6)

- **Une vente d'EURUSD par jour ouvré**, de 13:45 à 14:00 heure de Francfort, juste avant le benchmark de change
  européen (WM/Reuters 14:00 CET). Les banques achètent des dollars avant ce fixing ; l'EA vend l'euro pendant ces
  15 minutes.
- **Stop de catastrophe** à 3 × la volatilité de la même fenêtre sur 20 jours.
  - Sur 2020-2025 : 17 pips en médiane, entre 14 et 22 pips dans la moitié des cas.
  - Taille calculée pour risquer 0,25, 0,5 ou 1 % du capital, commission comprise.
- **Jours sans trade** : décisions de la BCE, fériés TARGET, du 24/12 au 02/01. Aucune position au-delà de la
  clôture du vendredi.
- **Fréquence** : environ 245 trades par an. Au plus une position à la fois avec les défauts.

## 2. Fichiers

| Fichier du dépôt | Destination dans MT5 |
|---|---|
| `IABot_Scalper/mql5/IABot_Scalper/IABot_Scalper.mq5` | `<dossier des données>\MQL5\Experts\IABot_Scalper\IABot_Scalper.mq5` |
| `IABot_Scalper/sets/IABot_Scalper_Prudent.set`, `_Standard.set`, `_Dynamique.set` | `<dossier des données>\MQL5\Presets\` (graphique) et `<dossier des données>\MQL5\Profiles\Tester\` (testeur) |
| `IABot_Scalper/outils/surveillance.py`, `outils/validation.py`, `reports/c2/C6_trades.csv` | Sur votre PC, dans le dossier `IABot_Scalper` du dépôt (Python 3.8 ou plus récent, sans autre bibliothèque) |

Le dossier des données s'ouvre depuis MT5 : `Fichier > Ouvrir le dossier des données`.

Fichiers que l'EA écrit dans le dossier commun (`Common\Files`) :

| Contexte | Export des trades | Journal des décisions | État (pic, référence du solde, arrêt) |
|---|---|---|---|
| Testeur | `IABot_Scalper_EURUSD_26120101_tester_trades.csv` | `IABot_Scalper_EURUSD_26120101_tester_log.csv` | — |
| Démo ou réel | `IABot_Scalper_EURUSD_26120101_<login>_trades.csv` | `IABot_Scalper_EURUSD_26120101_<login>_log.csv` | `IABot_Scalper_EURUSD_26120101_<login>_etat.csv` |

`<login>` est le numéro du compte. Un backtest, une démo et un compte réel ne mélangent donc jamais leurs fichiers.
**Ne supprimez pas le fichier `_etat.csv`** : il conserve l'arrêt de sécurité même si MT5 efface ses variables
globales, ce qui arrive après 4 semaines sans accès. S'il devient illisible, l'EA en garde une copie
(`..._etat.bak`) si elle peut être écrite (sinon la notification le dit), s'arrête par prudence et vous prévient :
vérifiez, puis réarmez (§7).

## 3. Compilation

1. Ouvrir `IABot_Scalper.mq5` dans MetaEditor (F4 depuis MT5), puis Compiler (F7).
2. **Résultat attendu : 0 erreur, 0 avertissement.**
   - Ce résultat **n'a pas été vérifié par Claude dans MetaEditor**.
   - Le code a été vérifié dans l'émulateur MQL5 du projet : lint, compilation C++ stricte sans aucun
     avertissement, exécution instrumentée sans erreur, scénarios de robustesse T1 à T64
     (`reports/fumee/LISEZMOI.md`).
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
   - **les heures d'entrée**, en heure du serveur :
     - 14:45 la plus grande partie de l'année ;
     - 15:45 pendant les semaines où les heures d'été américaine et européenne diffèrent : du 2e dimanche de mars
       au dernier dimanche de mars, et du dernier dimanche d'octobre au 1er dimanche de novembre (par exemple du
       1er au 5 novembre 2021) ;
     - dans tous les cas 13:45 à Francfort, et **la sortie a lieu 15 minutes plus tard** ;
   - **la colonne Commission du rapport.** Le testeur ne compte la commission que si le courtier l'a configurée sur
     son serveur. Si elle vaut 0, ajouter la commission de Fusion à l'analyse avec `--cout-lot` dans
     `validation.py`. Fusion facture 4,50 USD par 100 000 USD de notionnel, soit 4,5 × le cours d'EURUSD par lot :
     4,9 à 1,09, 5,3 à 1,17. Prendre le cours moyen de la période testée ;
   - **le journal** (onglet Journal du testeur et fichier `_tester_log.csv`) : aucune ligne `echec`,
     `ERREUR_ORDRE`, `ANOMALIE` ni `ATTENTION`.
3. Analyser l'export (`Common\Files\IABot_Scalper_EURUSD_26120101_tester_trades.csv`) :
   ```
   python -I outils/validation.py IABot_Scalper_EURUSD_26120101_tester_trades.csv --depot 5000 --essais 187 --seuil-dd 15
   ```
   Ajouter `--cout-lot 4.9` (ou la valeur du cours moyen, voir ci-dessus) si la colonne Commission vaut 0.
   Repères (`docs/VALIDATION.md`) :
   - la validation donne PF 1,19, t 2,53 (1,79 une fois corrigé de la dépendance entre trades) et un drawdown
     maximal de 6,5 % sur cette période ;
   - avec 0,72 pb de coût par aller-retour au lieu de 0,57, l'EA rejoué dans l'émulateur ne donne plus que PF 1,10
     (`reports/surveillance/suivi_emulateur_2020_2025.txt`).

   Le résultat du testeur dépend des spreads réels de Fusion dans l'historique de ticks. **Un PF nettement plus bas
   signale un coût d'exécution plus élevé que prévu**, ce qui suffit à annuler l'avantage.

Automatisation possible avec un terminal de test en mode portable :
- fichier `run.ini`, section `[Tester]`, avec `Expert=IABot_Scalper\IABot_Scalper`, `Symbol=EURUSD`, `Model=4`,
  `FromDate=2020.01.01`, `ToDate=2025.11.30`, `Deposit=5000`, `Leverage=1:30`,
  `ExpertParameters=IABot_Scalper_Standard.set` et `Report=reports\C6_2020_2025` ;
- lancement : `terminal64.exe /portable /config:run.ini`.

## 5. Démo (au moins 3 mois et 50 trades)

1. Ouvrir un compte démo Fusion Markets (entité UE, compte Zero, mode **hedging**) dans MT5.
   - Un compte en USD est le plus simple.
   - Avec un compte en EUR, ajoutez `--devise-compte EUR` aux commandes de `surveillance.py`.
2. Activer les notifications : `Outils > Options > Notifications`, puis saisir votre MetaQuotes ID (application MT5
   du téléphone).
3. Ouvrir **un seul** graphique EURUSD et y glisser l'EA.
   - Onglet Commun : cocher « Autoriser le trading algorithmique ».
   - Onglet Paramètres : `Charger` → le profil choisi. **Prudent conseillé**, ou Standard.
   - Bouton « Algo Trading » de la barre d'outils : activé.
   - **EURUSD seulement.** L'EA refuse de démarrer sur un autre symbole. Un suffixe du courtier (`EURUSD.a`) est
     accepté.
   - Une seconde instance sur le même compte, le même symbole et le même magic (deuxième graphique, profil chargé
     deux fois) reste **passive**. Elle n'envoie aucun ordre, n'écrit pas dans le journal et l'annonce par une
     notification. Si l'instance active est retirée (EA retiré, graphique fermé, modèle appliqué, paramètre
     refusé), la passive prend le relais dans la minute. Si l'instance active cesse de répondre sans s'arrêter
     (erreur critique, blocage), la passive le prend au bout de 4 à 5 minutes. Elle relit alors l'état (pic
     d'equity, arrêt de sécurité) et le notifie. Pour arrêter le robot, retirez l'EA de tous les graphiques.
   - **Un seul terminal par compte.** Le verrou ne voit pas un second terminal : n'attachez pas l'EA à la fois sur
     votre PC et sur un VPS, ou sur votre PC et sur l'hébergement MetaQuotes. Sinon, chaque terminal ouvre sa propre
     vente, et chacun ferme dès 5 min 30 la position de l'autre (notification « sans module libre »).
4. Vérifier dans l'onglet `Experts` :
   - `IABot_Scalper: pret sur EURUSD (risque …)` ;
   - `… dates de decision BCE chargees (derniere : 2027.12.16)` ;
   - `… journal IABot_Scalper_EURUSD_26120101_<login>_log.csv et export … dans …\Files` ;
   - `… pic d'equity … (reference du solde : …)`, avec la date de la référence du solde (voir « Dépôts et retraits »
     plus bas). La mention `provisoire : solde et historique ecartes de …` signale un dépôt ou un retrait pas encore
     arrivé dans l'historique du compte : l'EA attend qu'il y arrive ;
   - **aucune ligne** `ATTENTION horloge du serveur…`. Si elle apparaît, l'horloge du serveur ne suit pas la règle
     « New York + 7 h ».
     - L'EA refuse alors toute entrée tant que l'écart demeure, avec une notification à chaque refus.
     - Vérifier l'heure du PC, puis `InpServerUtcWinter` et `InpServerDst`.
     - Au démarrage du terminal, le contrôle attend que le compte soit connecté. L'EA le refait avant chaque
       entrée.
5. Laisser tourner en continu, terminal ouvert, et appliquer `docs/SURVEILLANCE.md` chaque semaine.

**Hébergement.**
- Les serveurs de Fusion sont à New York (Equinix NY4). Un VPS Windows proche (par exemple NYCServers, partenaire
  de Fusion) réduit la latence et garde le terminal ouvert.
- L'hébergement virtuel intégré à MT5 (MetaQuotes) fait tourner l'EA à distance. Les fichiers que l'EA écrit (export,
  journal, état) restent alors sur l'hébergement et ne reviennent pas dans votre terminal (à vérifier dans la
  documentation de MetaQuotes). Pour la surveillance, préférez un VPS auquel vous avez accès, ou votre PC.

**Paramètres à laisser tels quels** : heures, fuseaux, stop, jours, filtres, calendrier et horloge. Toute
modification crée une **nouvelle stratégie non validée**.

Paramètres modifiables :
- le profil de risque, en chargeant un autre `.set` ;
- `InpNotify` ;
- `InpEcbExtraDates`, pour les dates BCE au-delà de 2027 : dates dans l'ordre, après 2027.12.16. Une date mal écrite
  ou hors de cet ordre empêche le démarrage, avec un message ; chaque date acceptée est affichée.

**Dépôts et retraits.** Ils sont reconnus automatiquement, même faits le week-end ou pendant que l'EA est arrêté.
Crédits et bonus sont traités comme les dépôts et les retraits. Corrections de solde, frais, commissions, intérêts,
dividendes et taxes comptent dans le résultat.
- Le pic d'equity est décalé dans la même proportion que l'equity (ligne `SOLDE` au journal). Le drawdown en % reste
  celui d'avant l'opération : un retrait ne provoque pas de faux arrêt de sécurité, et un dépôt n'efface pas le
  drawdown en cours (sauf dans les cas rares de la fin de cette liste).
- L'EA garde une référence : le solde du compte à un instant donné (premier démarrage, réarmement, fin d'un écart
  de 24 heures). Le solde doit être égal à cette référence plus les deals de l'historique datés d'après. La
  référence est enregistrée avec le pic (variables globales et fichier `_etat.csv`) : un redémarrage, un changement
  de paramètre ou un relais d'instance ne la perd pas.
- Une opération entre dans le solde et dans l'historique, parfois l'un avant l'autre. Tant que les deux ne
  concordent pas, l'EA attend : il ne relève pas le pic, ne décide aucun arrêt et n'ouvre aucune position. Il
  prévient au bout de 10 minutes (ligne `ATTENTION` et notification). Un dépôt ou un retrait fait juste avant
  13:45 Francfort peut donc faire sauter l'entrée du jour (ligne `REFUS`).
- Un écart qui dure 24 heures est traité comme un dépôt ou un retrait : pic décalé, nouvelle référence, ligne
  `ATTENTION` et notification « depuis 24 h ». Les dépôts et retraits faits pendant ces 24 heures sont reportés en
  même temps (« depots/retraits de l'attente »). Regardez alors l'onglet `Historique` du terminal (un deal annulé
  par le courtier, par exemple). Le début de l'écart est enregistré : un redémarrage, un changement de paramètre ou
  un relais reprend le compte des 24 heures sans le recommencer, et l'alerte donne alors la durée réelle. Cette
  attente n'a lieu qu'une fois : la nouvelle référence est enregistrée.
- Une référence prise dans la seconde même de l'entrée (premier démarrage, ou fin d'un écart de 24 heures, à 13:45
  Francfort) fait refuser l'entrée du jour (`REFUS reference du solde datee de cette seconde ou d'apres`) : le deal
  d'entrée, daté d'avant la référence, ne serait pas compté.
- Cas rares, à éviter :
  - une opération déjà dans l'historique, mais pas encore dans le solde, au moment où une référence est prise
    (premier démarrage, réarmement, écart de 24 heures) : l'EA attend 24 heures avant de la traiter comme un dépôt
    ou un retrait ;
  - premier démarrage de la v2.03 à la place d'une version précédente : une opération en cours à cet instant (dans
    le solde mais pas encore dans l'historique, ou l'inverse) est oubliée ou comptée deux fois. Effet : faux arrêt
    de sécurité dans la minute, ou drawdown effacé sans message. Avant la mise à jour, vérifiez que la dernière
    opération figure à la fois dans le solde et dans l'onglet `Historique`, et notez le pic : ligne `peak` du
    fichier `_etat.csv`, que la v2.03 réécrit dès son démarrage. Au démarrage, le pic affiché (onglet `Experts`)
    doit être celui-là, décalé seulement par les lignes `SOLDE` des opérations déjà dans le solde. Sinon, un
    réarmement (§7) repart de l'equity actuelle : il oublie aussi le drawdown d'avant.

  Pour les éviter : pas de dépôt ni de retrait juste avant un premier démarrage, un réarmement ou une mise à jour de
  l'EA.
- Limite connue : la référence ne change qu'au premier démarrage, au réarmement et après un écart de 24 heures. Un
  deal déjà compté qui sortirait ensuite de l'historique sans changer le solde (archivage par le courtier, non
  observé sur MT5) serait, au bout de 24 heures, traité comme un dépôt (le drawdown grossit, faux arrêt possible)
  ou comme un retrait (le drawdown baisse d'autant).

## 6. Passage en réel (déconseillé)

Uniquement si **toutes** les conditions suivantes sont réunies :
1. accord écrit de Fusion Markets EU pour l'usage de ce robot (clause 15.14). La demande doit signaler qu'un stop
   peut fermer une position avant 5 minutes, environ une fois tous les deux ans ;
2. démo d'au moins 3 mois et 50 trades sans aucun critère d'arrêt (`docs/SURVEILLANCE.md`), avec un coût mesuré
   nettement sous 0,85 pb ;
3. décision explicite de votre part, en connaissance du verdict NON VALIDÉ et du holdout perdant ;
4. profil **Prudent** (0,25 % par trade), avec un capital que vous acceptez de perdre.

Le compte réel a un autre numéro : ses fichiers, son pic et son arrêt de sécurité sont séparés de ceux de la démo.

## 7. Arrêter le robot

- **Arrêt normal.** Retirer l'EA de tous les graphiques où il est attaché, **en dehors de 13:45-14:00 Francfort** :
  il n'a alors aucune position.
  - Retirer l'EA, fermer le graphique ou couper Algo Trading **ne ferme pas** une position en cours. Elle n'est plus
    gérée, ne sera pas fermée à 14:00, et seul son stop la protège. L'EA envoie alors une notification.
  - Si la notification compte une position **SANS STOP chez le courtier**, posez le stop à la main (le prix `stop=`
    de la ligne `ENTREE` du journal) ou relancez l'EA. Ne la fermez à la main qu'après 5 min 30 de détention, sauf si
    le prix a déjà franchi ce stop.
  - Si une position est ouverte, attendre la ligne `SORTIE` de 14:00 au journal, ou la fermer à la main **après au
    moins 5 min 30 de détention**.
- **Arrêt de sécurité automatique.** Il se déclenche quand le drawdown depuis le pic atteint le seuil du profil, ou
  dès qu'une seule perte au stop suffirait à l'atteindre. L'EA :
  - refuse toute nouvelle entrée ;
  - ferme ses positions dès qu'elles ont 5 min 30 de détention, avec un nouvel essai chaque minute ;
  - garde la sortie d'urgence : une position restée sans stop chez le courtier est fermée à la première cotation
    au-delà de son stop voulu, même avant 5 minutes. La fermeture se fait au prix du marché : si le prix saute, la
    perte peut dépasser le risque prévu. Un échec est notifié tout de suite, avec un nouvel essai à la minute
    suivante ;
  - envoie une notification.

  L'arrêt survit aux redémarrages : il est gardé dans les variables globales et dans le fichier `_etat.csv`.
- **Réarmer.** Régler `InpResetHalt=true` : l'EA efface l'arrêt et remet le pic à l'equity actuelle (ligne
  `REARMEMENT`, notification). Remettre ensuite `InpResetHalt=false`. **Ne réarmer qu'après analyse**
  (`docs/SURVEILLANCE.md` §5).
  - Le réarmement ne vaut qu'une fois. Laissé à `true`, le paramètre ne réarme pas de nouveau au redémarrage
    suivant : l'EA le signale par une notification.
  - Pour réarmer une seconde fois : `false`, puis `true`, puis `false`.
  - Après un changement de compte, le paramètre laissé à `true` ne réarme pas l'autre compte. Pour le réarmer :
    `false`, puis `true` (la notification cite le compte réarmé).
