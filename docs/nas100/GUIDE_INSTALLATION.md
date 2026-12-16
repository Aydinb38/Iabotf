# Guide d'installation — IABot NAS100 (MetaTrader 5)

> **À lire d'abord : le test final de ce robot a échoué.** Sur la période de réserve (juillet 2025 → novembre 2026),
> testée une seule fois avec des règles fixées d'avance, la stratégie a obtenu un facteur de profit de 0,92 sur
> 153 trades ([`RAPPORT_FINAL.md`](RAPPORT_FINAL.md)). Conclusion fixée avant le test
> ([`JOURNAL_ESSAIS.md`](JOURNAL_ESSAIS.md) § 4.5) : **ne pas l'utiliser**, ni en réel ni en démonstration. L'usage
> en démonstration était la suite prévue pour l'issue NON CONCLUANT, pas pour un ÉCHEC. Ce guide n'est conservé que
> comme documentation du code ; un rejeu dans le testeur de stratégie, à titre d'étude, n'a aucune valeur de
> validation. Aucun gain n'est garanti. Ceci n'est pas un conseil financier.

## 1. Ce qu'il vous faut

| Élément | Exigence | Pourquoi |
|---|---|---|
| Plateforme | MetaTrader 5 (Windows) | Le robot est un Expert Advisor MQL5 |
| Symbole | Le CFD **Nasdaq 100** de votre courtier (USTEC, NAS100, US100, USTECH, NDX100… selon le courtier) | Seul marché étudié |
| Écart (spread) | **Environ 1 à 2 points d'indice** pendant la séance américaine | Le robot a été mesuré avec 1,4 point ; à 3 fois ce coût, l'avantage mesuré sur 2019-2025 disparaissait presque (facteur de profit 1,11 contre 1,33) |
| Cotation M1 | Au moins **4 mois d'historique M1** chez le courtier avant le début du test | Le robot calcule ses repères sur les 60 dernières séances complètes (réglage par défaut) |
| Type de compte | Couverture (hedging) ou compensation (netting) : les deux fonctionnent | Les deux modes font partie des scénarios du banc d'essai |
| Capital | Voir §6 : il dépend du lot minimal du courtier | Avec trop peu de capital, le robot refuse de trader plutôt que de risquer trop |
| Horaires | Le robot lit l'ouverture de 09:30 et trade de 10:00 à 15:55, heure de New York | Soit 15 h 30 à 21 h 55 à Paris la plupart de l'année, une heure plus tôt pendant les semaines où les heures d'été américaine et européenne sont décalées (environ trois semaines en mars, une semaine fin octobre) |

## 2. Installation et compilation (10 minutes)

1. Dans MetaTrader 5 : **Fichier → Ouvrir le dossier des données**. Copiez
   [`MQL5/Experts/IABot/IABot_NAS100.mq5`](../../MQL5/Experts/IABot/IABot_NAS100.mq5) dans `MQL5/Experts/IABot/`
   (créez le dossier `IABot` s'il n'existe pas).
2. Ouvrez **MetaEditor** (touche F4), ouvrez `IABot_NAS100.mq5` et cliquez sur **Compiler** (F7).
   Le résultat attendu est « 0 errors, 0 warnings ».
   > **Franchise.** Le fichier a été compilé et exécuté ici dans un émulateur MQL5 (compilation stricte, 37 scénarios),
   > mais **jamais dans MetaEditor lui-même** : ce poste n'a pas Windows. Si MetaEditor signale une erreur ou un
   > avertissement, copiez la ligne de l'onglet **Erreurs** et envoyez-la : c'est en général une correction d'une ligne.
3. Pour l'étudier, lancez-le dans le **testeur de stratégie** (§7). Ne le placez pas sur le graphique d'un compte,
   réel ou de démonstration : c'est l'usage que la conclusion du test final exclut.

## 3. Vérifier que tout est en ordre

Au démarrage, le robot écrit dans le journal (onglet **Journal** du testeur) :

| Ligne du journal | Ce qu'il faut vérifier |
|---|---|
| `démarré sur USTEC \| k=… mémoire=… séances …` | Les réglages sont bien ceux que vous avez choisis |
| `contrat USTEC - 1 point d'indice sur 1 lot = 1.00 USD \| lot minimal 0.1, pas 0.1 …` | Valeur du point et lot minimal de **votre** courtier : ils servent au calcul du §6 |
| `ATTENTION - ce symbole ne ressemble pas à un Nasdaq 100` | Le symbole choisi dans le testeur n'est pas le bon |
| `historique M1 insuffisant - 23 séance(s) complète(s) trouvée(s), 60 nécessaires` | Le courtier ne fournit pas assez d'historique M1 avant le début du test : commencez le test plus tard (§7). Le robot ne trade pas tant qu'il en manque ; le « remède » qu'il écrit à la suite vise un terminal connecté |

Dans le testeur, le mode d'horloge automatique devient « Serveur = New York + N heures » sans rien écrire au journal
(§4). Les lignes `horloge - …` et `ATTENTION - horloge automatique…` ne sont écrites que sur un terminal connecté.

Chaque jour de bourse, à 09:30 (New York), il écrit le plan du jour, par exemple (valeurs fictives) :

```
IABot NAS100: Écart d'ouverture +0.44 x mouvement typique -> achats seulement | ouverture 25010.50, veille 24925.10 (séance du 2026.03.12), mouvement typique 0.78% | stop 97.54 pts, objectif 195.08 pts
```

Le **panneau** en haut à gauche du graphique (mode visuel du testeur) affiche en continu l'heure de New York, l'état
(« En attente : cours dans la bande de bruit », « Position suivie », « Pas de trade aujourd'hui »…), la bande, le
nombre de trades du jour, les capitaux, le drawdown et les mesures d'exécution.

**Ce qui est normal :**
- **aucun trade certains jours** : environ un trade tous les deux jours en moyenne. Quand l'écart d'ouverture est trop
  faible, le robot ne trade pas de la journée ;
- les ordres partent **5 secondes avant** l'heure pile ou la demie (10:00, 10:30 … 15:00 à New York) ;
- toute position est fermée à **15:55 (New York)** au plus tard. Rien ne reste ouvert la nuit ni le week-end ;
- pas de trade les jours fériés américains ni les jours de clôture anticipée (veille de Noël, lendemain de
  Thanksgiving…) : le calendrier est intégré.

## 4. L'heure du serveur

Le robot raisonne en heure de New York. Il doit donc connaître le décalage du serveur de votre courtier, **pour le
jour même et pour chacune des 60 séances passées qu'il relit** : c'est là que les changements d'heure comptent.

**Dans le testeur de stratégie**, choisissez le réglage d'après le régime du serveur :

| Serveur du courtier | Réglage `Horloge du serveur` |
|---|---|
| « New York + 7 h » toute l'année (minuit serveur = 17:00 New York ; le plus courant) | Automatique ou « Serveur = New York + N heures », avec N = 7 (défaut) |
| GMT + N fixe toute l'année | « Serveur = GMT + N heures, sans heure d'été », et `Décalage GMT d'hiver` = N |
| GMT + 2 l'hiver et GMT + 3 l'été aux dates **européennes** | « Serveur = GMT + N heures, heure d'été européenne », et `Décalage GMT d'hiver` = 2 |

**Comment vérifier dans le testeur :** les premières entrées doivent tomber à xx:00 ou xx:30 **heure de New York**,
entre 10:00 et 15:00 (soit 17:00 à 22:00 sur un serveur « New York + 7 »). Si vous voyez des entrées décalées d'une
heure pendant trois semaines en mars ou une semaine fin octobre, le mode d'horloge n'est pas le bon.

**Mode automatique sur un terminal connecté** (comportement du code, décrit pour la documentation : cet usage est
exclu depuis l'échec du test final). Le robot mesure chaque heure l'écart entre l'heure du serveur et l'heure GMT de
l'ordinateur, et en déduit l'écart avec New York (ligne `horloge - serveur …`). Il ne décide rien avant la première
mesure, prise dès la connexion (panneau : `Horloge automatique : décalage du serveur pas encore mesuré`). Il doit
aussi savoir comment le serveur change d'heure : avec New York (le cas le plus courant, « New York + 7 h » toute
l'année), aux dates européennes, ou jamais (GMT fixe). Il l'apprend tout seul au premier changement d'heure qui
distingue ces cas (mi-mars, fin mars, fin octobre ou début novembre), sur une mesure confirmée une heure plus tard,
et l'écrit : `horloge - changement d'heure mesuré : le serveur suit l'heure de New York`. Le résultat est gardé d'un
redémarrage à l'autre. D'ici là, il suppose « New York + 7 h » ; si un changement d'heure récent tombe dans les
séances qu'il relit, il l'écrit au démarrage puis chaque lundi (`ATTENTION - horloge automatique…`). Si le serveur
ne suit pas New York, une **alerte** le signale ; le robot s'adapte de lui-même. L'alerte ne donne le réglage manuel
équivalent qu'une fois le régime entièrement mesuré : au printemps, la première alerte (changement d'heure
américain) dit seulement de **ne pas changer** `InpServerClock` pour l'instant ; la seconde, au changement d'heure
européen deux ou trois semaines plus tard, donne le réglage. Le robot n'a pas besoin qu'on le reporte. Il prend
l'heure GMT de l'ordinateur : une horloge ou un fuseau horaire faux faussent la mesure, ou la font rejeter si le
décalage obtenu sort de 0 à 16 heures. Avec un régime choisi dans `InpServerClock`, il n'y a pas d'apprentissage.

## 5. Réglages livrés : aucun

Le § 4.6 du journal prévoyait de livrer les réglages choisis par la marche avant pour la fenêtre en cours (k 1,0 ;
stop 0,5 ; mémoire 30 séances ; objectif 1,0 ; 2 trades par jour, valables jusqu'au 31/12/2026), et la phase 5 des
règles du projet, trois profils de risque. L'issue ÉCHEC (journal § 4.5 : « ne pas l'utiliser ») prime : ni ces
réglages ni aucun profil ne sont livrés, et la re-sélection de janvier 2027 est sans objet. Les valeurs par défaut du
robot, ci-dessous, sont des valeurs techniques, pas une recommandation.

| Réglage (onglet Paramètres d'entrée) | Valeur par défaut |
|---|---:|
| `Risque par trade (% du capital)` | 0,5 |
| `Perte journalière maximale (%, 0 = sans)` | 3 |
| `Drawdown maximal avant arrêt (%, 0 = sans)` | 20 |
| `Risque maximal accepté au lot minimal (%)` | 1 |

Le résultat et le drawdown sont à peu près proportionnels au risque par trade. Repères mesurés avec 0,5 % de risque
par trade (dépôt 10 000, gains réinvestis, coûts du modèle) :

| Période | Trades | Résultat | Drawdown maximal |
|---|---:|---:|---:|
| 2019-01 → 2025-06, période de décision (marche avant) | 762 | +74,2 % | 9,9 % (au plus 12,6 % dans 95 % des tirages Monte Carlo) |
| 2025-07 → 2026-11, test final | 153 | +0,15 % | 10,2 % |

Réglages de signal : les valeurs par défaut (k = 1,2, mémoire 60 séances, stop 0,5, objectif 1,0, 2 trades par
jour) sont celles que la marche avant avait choisies pour juillet → décembre 2025, première fenêtre du test final.
Pour juillet → décembre 2026, elle avait choisi k = 1,0 et une mémoire de 30 séances
([`VALIDATION.md`](VALIDATION.md) § 6).

## 6. Capital et taille des positions

Le robot calcule le volume pour que la perte au stop soit égale au risque choisi :

```
volume = capital × risque % ÷ (distance du stop en points × valeur du point pour 1 lot)
```

- La **distance du stop** vaut la moitié du mouvement typique d'une séance : de **60 à 80 points d'indice** la
  plupart des jours en 2024-2025 (indice vers 20 000), jusqu'à **150 à 270 points** quand la volatilité explose.
  Comptez environ 0,4 % du cours de l'indice.
- La **valeur du point** et le **lot minimal** sont écrits par le robot au démarrage (ligne « contrat … »).

| Exemple (1 point sur 1 lot = 1 USD, stop de 80 points) | Lot minimal 0,1 | Lot minimal 0,01 |
|---|---:|---:|
| Perte au stop avec le lot minimal | 8 USD | 0,80 USD |
| Capital pour que cela fasse 0,5 % (risque par défaut) | 1 600 USD | 160 USD |
| Capital en dessous duquel le robot refuse de trader (limite 1 % au lot minimal) | 800 USD | 80 USD |

Avec un capital proche du minimum, le volume ne peut pas suivre exactement le risque demandé (il est arrondi au pas
de volume, vers le bas) : le résultat s'écarte alors de la simulation. Au lot minimal, le robot accepte un risque
**jusqu'à** la limite `Risque maximal accepté au lot minimal` (1 % par défaut), soit jusqu'au double du risque
demandé : c'est le prix de pouvoir trader avec un petit capital. Dans le testeur, un dépôt d'au moins 5 fois le
capital « 0,5 % au lot minimal » du courtier limite l'effet de cet arrondi.

Si le capital est insuffisant, le journal affiche :
`Signal non exécuté - Lot minimal 1 = risque 2.84% (> 1.00%) : capital trop faible pour ce stop`.
C'est une protection, pas une panne. Ne relevez pas la limite `Risque maximal accepté au lot minimal` pour forcer le trade.

## 7. Tester dans le testeur de stratégie de MetaTrader

| Réglage du testeur | Valeur |
|---|---|
| Expert | `IABot\IABot_NAS100` |
| Symbole, unité de temps | votre Nasdaq 100, **M1** |
| Modélisation | **« Chaque tick basé sur des ticks réels »** (à défaut « Chaque tick ») |
| Période | Commencez par les 12 derniers mois ; le testeur charge seul l'historique antérieur dont le robot a besoin |
| Dépôt, levier | 10 000 et le levier par défaut du testeur, comme les simulations du dépôt (il s'agit d'étudier le robot, pas de préparer un compte) |
| Paramètres | Valeurs par défaut (§5) ; `Horloge du serveur` selon le §4 |

Les repères du [`RAPPORT_FINAL.md`](RAPPORT_FINAL.md) (nombre de trades, part des trades gagnants, profit factor)
viennent de la marche avant, dont les réglages changent chaque semestre, avec les coûts du modèle : écart du fichier
de données, plus 0,25 point de glissement par ordre au marché et 0,5 point sur stop, sans commission
([`VALIDATION.md`](VALIDATION.md) § 1). Leur profit factor est calculé en % du prix ; celui du testeur l'est en
argent : avec le risque en % par défaut, le compte réinvestit ses gains ; à lot fixe, sur un compte en dollars et sans
commission, cela revient à un profit factor en points d'indice. Un rejeu à réglages fixes est donc une autre
simulation. Pour s'approcher du moteur, il faut un test par semestre, avec les réglages de signal de ce semestre
([`VALIDATION.md`](VALIDATION.md) § 2 et § 6), un lot fixe, et la décision anticipée (`InpAnticipationSec`), le filtre
d'écart (`InpMaxSpreadPctStop`) et les deux coupe-circuits à 0 : ce sont les conventions de
`tools/nas100/holdout_ea.py`, qui comparent le robot au moteur sans glissement. À cotations égales, écart compris, et
sans commission, un tel rejeu sans glissement est donc plus favorable que les repères. Même ainsi, le résultat
dépendra des cotations, de l'écart et des commissions de **votre** courtier : une commission peut suffire à inverser
ce sens. Un tel rejeu porte en tout ou partie sur des périodes déjà vues par la recherche (jusqu'au 30/11/2026) ; même
sur des données postérieures, un rejeu sans protocole écrit d'avance n'a aucune valeur de validation.

Pour exporter la liste des trades d'un test (comparaison trade par trade), mettez `Testeur : exporter les trades` sur
`true` : le fichier est écrit dans le dossier commun de MetaTrader.

## 8. Redémarrages et coupures (comportement du code)

- **Redémarrage du terminal** : le robot retrouve sa position ouverte (elle a normalement son stop chez le courtier),
  recompte ses trades du jour dans l'historique du compte et reprend le suivi. Le sommet de capitaux, un éventuel
  arrêt drawdown, l'arrêt « perte journalière » du jour et le régime d'horloge du serveur sont mémorisés dans les
  variables globales du terminal (réécrites chaque jour : le terminal efface celles qui restent 4 semaines sans
  usage). Ces variables sont écrites sur le disque à chaque modification. Après un redémarrage, le robot attend que
  l'historique M1 soit synchronisé avant de préparer la journée et de faire ses contrôles (entrées, sortie suiveuse ;
  alerte si l'attente dépasse 5 minutes) ; les clôtures décrites ci-dessous et les coupe-circuits n'attendent pas
  cette synchronisation. Redémarré en séance avec une position, il rejoue le contrôle le plus récent, pas ceux qu'il a
  manqués.
- **Position d'un autre jour ou hors séance** : au redémarrage comme à tout moment, le robot demande aussitôt la
  clôture d'une position ouverte un autre jour, ou encore ouverte hors de la séance ou après l'heure de sortie (motif
  « position hors séance » ou « sortie horaire »). Si le marché est fermé (week-end, pause quotidienne du courtier) ou
  le trading impossible, la demande est renouvelée toutes les 2 secondes jusqu'à son exécution (alerte
  `clôture impossible depuis plus d'une minute`, § 9) ; entre-temps, le stop déjà posé chez le courtier reste en
  place.
- **Une position du robot n'a plus de stop** (retiré à la main, refusé par le courtier, redémarrage au mauvais
  moment) : le robot le repose dans les secondes qui suivent, à la distance du jour ; s'il n'y arrive pas, il demande
  la fermeture de la position (renouvelée toutes les 2 secondes si elle échoue, la position restant alors sans stop),
  donne une alerte et ne prend plus de nouvelle entrée ce jour-là (blocage tenu en mémoire seulement : un redémarrage
  du terminal, ou le robot retiré puis remis sur le graphique, le lève ; un changement de paramètres, de symbole ou
  d'unité de temps, qui laisse le robot en mémoire, ne le lève pas).
- **Coupure pendant une position** : le stop et l'objectif sont chez le courtier, ils restent actifs. Seules la
  sortie suiveuse et la sortie de 15:55 demandent que le terminal tourne. **Si le terminal reste éteint jusqu'après
  15:55, la position reste ouverte avec son stop** tant que le terminal est éteint.
- **Dépôt ou retrait** : le robot le détecte et ajuste son sommet de capitaux ; le drawdown en % n'est pas faussé.
- **Numéro magique.** Le robot reconnaît ses positions à son `Numéro magique` : deux exemplaires portant le même
  numéro sur un même compte et un même symbole confondraient leurs positions.
- **Les coupe-circuits regardent tout le compte.** La perte journalière et le drawdown sont mesurés sur les capitaux
  du compte entier : des positions manuelles ou d'autres robots les déclenchent aussi.
- **Réarmement.** Laissé sur `true`, `Réarmer le robot après un arrêt drawdown` réarme le robot à **chaque**
  redémarrage et efface chaque fois le sommet de capitaux mémorisé : le drawdown repart alors des capitaux du moment.
  Ce réglage n'est prévu que pour un réarmement ponctuel.

## 9. Messages du robot

Ce tableau documente les messages du code et ce que fait le robot. La plupart ne peuvent apparaître que sur un
terminal connecté, usage exclu par la conclusion du test final.

| Message (journal ou panneau) | Sens | Ce que fait le robot, remarque |
|---|---|---|
| `Trading automatique désactivé dans le terminal` | Bouton Algo Trading éteint | Le robot ne trade pas |
| `Trading non autorisé pour ce robot` | Case « Autoriser le trading algorithmique » non cochée | Le robot ne trade pas |
| `historique M1 insuffisant` | Pas assez de séances M1 en mémoire | Pas de trade tant qu'il en manque. Dans le testeur : commencer le test plus tard (§3) |
| `cause probable - l'horloge du serveur n'est pas encore mesurée…` (après le message précédent) | Terminal connecté, horloge automatique : régime du serveur pas encore appris, et un changement d'heure tombe dans les 60 séances relues | Le robot reprend seul quand le régime est mesuré ou que le changement d'heure sort des séances relues (jusqu'à trois mois selon la date d'installation ; un mois dans nos essais). Un régime choisi dans `InpServerClock` (§4) supprime cette attente |
| `Signal non exécuté - Écart trop large (…)` | L'écart du courtier dépassait 8 % de la distance du stop au moment du signal | Le trade est sauté. Fréquent, ce message signale un écart trop élevé pour ce robot |
| `Signal non exécuté - Lot minimal … capital trop faible pour ce stop` | Voir §6 | Le trade est sauté. Dans le testeur : un dépôt plus élevé (§6) |
| `SL/TP trop proches du prix (niveau de stops du courtier)` | Le courtier impose une distance minimale supérieure au stop | Rare sur un indice ; systématique, il signale que le robot ne convient pas aux conditions de ce courtier |
| `échec ACHAT … retcode=…` | Ordre refusé par le serveur | Requote, prix modifié, pas de cotation pour traiter l'ordre, trop de requêtes, requête bloquée pendant son traitement : jusqu'à 5 envois, puis abandon du signal (`échec … après plusieurs tentatives`) ; mode de remplissage refusé : le robot en essaie un autre ; tout autre refus (marché fermé, trading désactivé…) : abandon immédiat du signal. Le code de retour indique la cause. Une marge insuffisante est d'ordinaire arrêtée avant l'envoi (`Marge libre insuffisante`, `Ordre refusé par la vérification`) |
| `stop impossible à poser -> fermeture immédiate par sécurité` | Le courtier a ouvert la position sans accepter le stop (trois essais) | Voir l'alerte suivante |
| Alerte `le courtier refuse le stop - position fermée par sécurité, plus de nouvelle entrée aujourd'hui` | Le stop n'a pas pu être posé ou reposé ; le robot a demandé la fermeture de la position (l'alerte part sans en attendre le résultat). Panneau : `Pas de nouvelle entrée aujourd'hui : le courtier a refusé le stop` | Plus de nouvelle entrée ce jour-là (blocage tenu en mémoire seulement : un redémarrage du terminal, ou le robot retiré puis remis sur le graphique, le lève ; un changement de paramètres, de symbole ou d'unité de temps, non) ; le robot reprend le lendemain et, si le refus persiste, refermera de même. L'alerte renvoie aux conditions du compte (niveau de stops, mode d'exécution) ; elle part aussi après une coupure de connexion, avec le trading algorithmique coupé ou, après un redémarrage en séance, si la distance de stop du jour n'est pas encore connue au bout de 30 secondes. Avec le trading algorithmique coupé, et d'ordinaire après une coupure de connexion, la fermeture échoue elle aussi : la position reste ouverte sans stop, et le robot réessaie toutes les 2 secondes (alerte `clôture impossible depuis plus d'une minute`) |
| `#… stop manquant reposé -> SL=… TP=…` | Une position du robot était sans stop (redémarrage, stop retiré ou refusé à l'ouverture) | Le stop est reposé à la distance du jour, comptée depuis le prix d'entrée (l'objectif aussi, s'il manquait). En cas d'échec, le message est `échec modification SL/TP (stop manquant reposé) …`, suivi de la ligne suivante |
| `position sans stop, pose refusée -> fermeture par sécurité` | Le stop n'a pas pu être reposé : pose refusée (précédée de `échec modification SL/TP (stop manquant reposé) …`) ou, après un redémarrage en séance, distance de stop du jour encore inconnue au bout de 30 secondes (aucune pose n'est alors tentée et cette ligne paraît seule) | Fermeture demandée (si elle échoue : alerte `clôture impossible depuis plus d'une minute`) ; alerte `le courtier refuse le stop` (terminal connecté) et plus de nouvelle entrée ce jour-là, sauf redémarrage du terminal ou robot retiré puis remis sur le graphique |
| `ordre exécuté mais position pas encore visible` | Le serveur a répondu avant que la position n'apparaisse | Le robot termine au battement suivant (stop vérifié) |
| `réponse du serveur perdue … ordre d'entrée non renvoyé` | Délai dépassé ou connexion coupée pendant l'envoi. Panneau : `Réponse du serveur perdue : résultat de l'ordre inconnu, vérifié pendant une minute` | Le robot ne renvoie jamais une entrée dans ce cas (elle a pu passer). Si la position apparaît, il vérifie son stop |
| `réponse du serveur perdue et aucune position en 60 secondes - ordre d'entrée tenu pour non exécuté` | Suite du message précédent : l'ordre n'est pas passé | Rien de plus ; répété, ce message signale une connexion instable |
| `réponse du serveur perdue mais position soldée - clôture tenue pour exécutée` | Réponse perdue pendant une clôture, mais la position est bien fermée | La sortie est relue dans l'historique |
| `position déjà soldée chez le courtier - sortie lue dans l'historique` | Le stop ou l'objectif a été touché juste avant la clôture demandée par le robot | Rien de plus |
| Alerte `clôture impossible depuis plus d'une minute` | Terminal connecté : une position doit être fermée et ne peut pas l'être (trading algorithmique coupé, marché fermé, connexion) | Le robot réessaie toutes les 2 secondes ; l'alerte revient toutes les heures. La position garde son stop chez le courtier, sauf si sa fermeture a été demandée parce que le stop n'a pas pu être posé ou reposé (lignes précédentes) : elle reste alors sans stop jusqu'à sa fermeture |
| `Historique M1 en cours de synchronisation` | Le terminal télécharge l'historique (démarrage, reconnexion) | La décision du jour est prise dès que c'est fini |
| Alerte `historique M1 toujours en cours de synchronisation après 5 minutes - pas de trade` | L'historique ne se synchronise pas | Le robot continue d'attendre ; pas de trade avant la synchronisation |
| `Horloge automatique : décalage du serveur pas encore mesuré…` (panneau et journal) | Hors testeur, horloge automatique : terminal pas encore connecté au serveur du courtier, ou mesure rejetée (décalage hors de 0 à 16 heures : horloge ou fuseau horaire de l'ordinateur faux) | Aucune décision avant la première mesure valable (§4) |
| `En attente de la première cotation de 09:30` | La bougie de l'ouverture n'est pas encore arrivée | Une minute au plus |
| `Pas de cotation récente à l'ouverture de 09:30 - pas de trade` | Aucune cotation dans le quart d'heure avant l'ouverture | Pas de trade ce jour-là |
| `ATTENTION - données inhabituelles : clôture de la veille prise sur la séance du …` | La séance de la veille manque ou est incomplète dans l'historique | Normal après une fermeture exceptionnelle du marché (la date peut être ajoutée à `InpSkipDates`) ; sinon, l'historique M1 est incomplet |
| `contrôle de … min abandonné - données M1 de la séance indisponibles` | Les bougies M1 n'ont pas pu être lues pendant une minute | Le contrôle est abandonné. Dans le testeur, vérifier que le test est lancé en M1 (§7) |
| Alerte `le serveur du courtier ne suit pas l'heure de New York` | Terminal connecté : le robot a mesuré le régime d'horloge du serveur | Il en tient compte. Si le changement d'heure américain est mesuré avant l'européen, l'alerte dit `Ne changez pas InpServerClock pour l'instant` ; au changement européen suivant, une nouvelle alerte donne le réglage manuel équivalent (§4) |
| `perte journalière maximale atteinte` | Coupe-circuit du jour | Le robot ferme sa position ouverte ; plus de trade ce jour-là, redémarrage compris ; il reprend le lendemain |
| `DRAWDOWN MAXIMAL ATTEINT (…) - robot arrêté` | Coupe-circuit général | Le robot ferme sa position ouverte (`Fermer la position si le drawdown maximal est atteint`, activé par défaut) et reste arrêté, redémarrage compris, jusqu'à un démarrage avec `Réarmer le robot après un arrêt drawdown` sur `true` (§8) |
| `mouvement de fonds détecté` | Dépôt ou retrait | Le sommet de capitaux est ajusté ; le drawdown en % est inchangé |
| `journal d'exécution indisponible` | Le fichier CSV de suivi est ouvert dans un autre programme qui le verrouille | Les ordres ne sont pas affectés ; les lignes ne sont pas écrites tant que le fichier reste verrouillé |

## 10. Le journal d'exécution

Le robot écrit une ligne par événement (entrée, sortie, stop, objectif, autre clôture et, sur un terminal connecté
seulement, un relevé `CONTROLE` à chaque contrôle) dans `IABot_NAS100_execution_<symbole>_<numéro magique>.csv`
(sauf en optimisation). Sur un terminal connecté, le fichier est dans `MQL5/Files` (menu **Fichier → Ouvrir le
dossier des données**). Dans le testeur, il est écrit dans le dossier `MQL5/Files` de l'agent de test
(`Tester/Agent-<IP>-<port>/MQL5/Files`), pas dans celui du terminal, et le robot le vide au début de chaque test ;
d'après le livre de MetaQuotes « MQL5 Programming for Traders » (chapitre sur les fichiers), il est effacé du
dossier de l'agent à la fin du test : ne comptez pas le retrouver. L'export des trades (§7), écrit dans le dossier
commun, reste après le test. Le fichier s'ouvre dans un tableur. Tant qu'un autre programme le garde ouvert et
verrouillé, le robot ne peut plus y écrire : les ordres ne sont pas affectés, mais ces lignes sont perdues.

| Colonne | Contenu |
|---|---|
| `heure_serveur`, `heure_new_york` | Instant de l'événement |
| `evenement` | `ENTREE`, `SORTIE` (décidée par le robot), `STOP`, `OBJECTIF` (exécutés par le courtier), `AUTRE` (clôture manuelle, appel de marge), `CONTROLE` (relevé de l'écart à chaque contrôle ; terminal connecté seulement) |
| `sens`, `volume` | Achat ou vente, volume en lots |
| `prix_demande`, `prix_obtenu` | Prix vu au moment de la décision (ou niveau du stop / de l'objectif), prix réellement obtenu |
| `glissement` | En points d'indice ; **positif = défavorable** |
| `ecart` | Écart achat-vente au moment de l'ordre, en points d'indice |
| `delai_ms`, `envois` | Durée de l'aller-retour avec le serveur, nombre d'envois (plus de 1 = requote ou refus) |
| `ticket`, `note` | Numéro de position, remarque |
| `ecart_heure_pile_s` | Instant d'exécution par rapport à l'heure pile du contrôle (10:00, 10:30…), en secondes ; **négatif = avant l'heure pile**, ce qui est voulu. Calculé sur l'heure d'exécution du serveur, à la milliseconde. Vide pour les stops, les objectifs et les relevés |

Le panneau du graphique et le message d'arrêt du robot donnent le résumé (moyennes et maximums).

## 11. Si quelque chose ne fonctionne pas

Envoyez :
- la ligne de l'onglet **Erreurs** de MetaEditor (problème de compilation) ;
- ou les 30 dernières lignes de l'onglet **Journal** du testeur ;
- la ligne `démarré sur …` et la ligne `contrat …` écrites au démarrage.
