# Guide d'installation — IABot NAS100 (MetaTrader 5)

> **À lire d'abord : le test final de ce robot a échoué.** Sur la période de réserve (juillet 2025 → novembre 2026),
> testée une seule fois avec des règles fixées d'avance, la stratégie a obtenu un facteur de profit de 0,92 sur
> 153 trades ([`RAPPORT_FINAL.md`](RAPPORT_FINAL.md)). Conclusion fixée avant le test : **ne pas utiliser ce robot
> pour trader.** Ce guide reste publié pour qui veut l'étudier dans le testeur de stratégie ou sur un compte de
> démonstration, jamais avec de l'argent réel. Aucun gain n'est garanti. Ceci n'est pas un conseil financier.

## 1. Ce qu'il vous faut

| Élément | Exigence | Pourquoi |
|---|---|---|
| Plateforme | MetaTrader 5 (ordinateur Windows ou VPS Windows) | Le robot est un Expert Advisor MQL5 |
| Symbole | Le CFD **Nasdaq 100** de votre courtier (USTEC, NAS100, US100, USTECH, NDX100… selon le courtier) | Seul marché étudié |
| Écart (spread) | **Environ 1 à 2 points d'indice** pendant la séance américaine | Le robot a été mesuré avec 1,4 point ; à 3 fois ce coût, l'avantage mesuré sur 2019-2025 disparaît presque (facteur de profit 1,11 contre 1,33) |
| Cotation M1 | Au moins **4 mois d'historique M1** disponible chez le courtier | Le robot calcule ses repères sur les 60 dernières séances complètes (réglage par défaut) |
| Type de compte | Couverture (hedging) ou compensation (netting) : les deux fonctionnent | Sur un compte netting, ne tradez pas ce symbole à la main en même temps |
| Capital | Voir §6 : il dépend du lot minimal du courtier | Avec trop peu de capital, le robot refuse de trader plutôt que de risquer trop |
| Disponibilité | Terminal allumé du lundi au vendredi, de 15 h 30 à 22 h (heure de Paris) | Le robot trade de 10:00 à 15:55, heure de New York |

## 2. Installation (10 minutes)

1. Dans MetaTrader 5 : **Fichier → Ouvrir le dossier des données**. Copiez
   [`MQL5/Experts/IABot/IABot_NAS100.mq5`](../../MQL5/Experts/IABot/IABot_NAS100.mq5) dans `MQL5/Experts/IABot/`
   (créez le dossier `IABot` s'il n'existe pas).
2. Ouvrez **MetaEditor** (touche F4), ouvrez `IABot_NAS100.mq5` et cliquez sur **Compiler** (F7).
   Le résultat attendu est « 0 errors, 0 warnings ».
   > **Franchise.** Le fichier a été compilé et exécuté ici dans un émulateur MQL5 (compilation stricte, 37 scénarios),
   > mais **jamais dans MetaEditor lui-même** : ce poste n'a pas Windows. Si MetaEditor signale une erreur ou un
   > avertissement, copiez la ligne de l'onglet **Erreurs** et envoyez-la : c'est en général une correction d'une ligne.
3. **Historique M1.** Menu **Outils → Options → Graphiques** : réglez « Barres max. dans le graphique » sur
   **Unlimited**, puis redémarrez MetaTrader. Ouvrez un graphique **M1** du symbole et appuyez sur la touche **Début**
   plusieurs fois pour faire remonter l'historique sur 4 mois au moins.
4. Ouvrez un graphique **M1** du symbole Nasdaq et glissez **IABot_NAS100** dessus. Le robot lit toujours les
   bougies M1 ; sur un graphique M1, le terminal les garde à jour en permanence (sur une autre unité de temps, il
   peut devoir les recharger au moment d'une décision).
5. Onglet **Commun** : cochez **« Autoriser le trading algorithmique »**. Onglet **Paramètres d'entrée** : les
   valeurs par défaut sont celles du profil Standard ; pour un autre profil, changez les quatre réglages du §5.
   Validez.
6. Activez le bouton **Algo Trading** de la barre d'outils (il doit être vert).

## 3. Vérifier que tout est en ordre

Ouvrez l'onglet **Experts** de la boîte à outils. Au démarrage, le robot écrit :

| Ligne du journal | Ce qu'il faut vérifier |
|---|---|
| `démarré sur USTEC \| k=… mémoire=… séances …` | Les réglages sont bien ceux que vous avez choisis |
| `horloge - serveur …, New York … (serveur = New York + 7.0 h)` | L'heure de New York affichée est la bonne (comparez avec une horloge mondiale). Voir §4 |
| `contrat USTEC - 1 point d'indice sur 1 lot = 1.00 USD \| lot minimal 0.1, pas 0.1 …` | Valeur du point et lot minimal de **votre** courtier : ils servent au calcul du §6 |
| `ATTENTION - ce symbole ne ressemble pas à un Nasdaq 100` | Vous avez mis le robot sur le mauvais graphique |
| `historique M1 insuffisant - 23 séance(s) complète(s) trouvée(s), 60 nécessaires` | Refaites l'étape 3 du §2. Le robot ne trade pas tant qu'il manque de l'historique, et le redemande tout seul chaque minute |
| `ATTENTION - horloge automatique : un changement d'heure a eu lieu pendant la période que le robot relit…` | Normal pendant les premières semaines si un changement d'heure est récent : voir §4 |

Chaque jour de bourse, à 09:30 (New York), il écrit le plan du jour :

```
IABot NAS100: Écart d'ouverture +0.42 x mouvement typique -> achats seulement | ouverture 25010.50, veille 24925.10, mouvement typique 0.78% | stop 97.54 pts, objectif 195.08 pts
```

Le **panneau** en haut à gauche du graphique affiche en continu l'heure de New York, l'état (« En attente : cours dans
la bande de bruit », « Position suivie », « Pas de trade aujourd'hui »…), la bande, le nombre de trades du jour, les
capitaux, le drawdown et les mesures d'exécution.

**Ce qui est normal :**
- **aucun trade certains jours** : environ un trade tous les deux jours en moyenne. Quand l'écart d'ouverture est trop
  faible, le robot ne trade pas de la journée ;
- les ordres partent **5 secondes avant** l'heure pile ou la demie (10:00, 10:30 … 15:00 à New York) ;
- toute position est fermée à **15:55 (New York)** au plus tard. Rien ne reste ouvert la nuit ni le week-end ;
- pas de trade les jours fériés américains ni les jours de clôture anticipée (veille de Noël, lendemain de
  Thanksgiving…) : le calendrier est intégré.

## 4. L'heure du serveur

Le robot raisonne en heure de New York. Il doit donc connaître le décalage de votre courtier, **aujourd'hui et pour
chacune des 60 séances passées qu'il relit** : c'est là que les changements d'heure comptent.

**En mode automatique (défaut, compte réel ou démo)**, le robot mesure chaque heure, terminal connecté, l'écart entre
l'heure du serveur et l'heure GMT de l'ordinateur, et en déduit l'écart avec New York (ligne `horloge - serveur …`).
Il ne décide rien avant la première mesure, prise dès la connexion (panneau : `Horloge automatique : décalage du
serveur pas encore mesuré`). Il doit aussi savoir
comment le serveur change d'heure : avec New York (le cas le plus courant, « New York + 7 h » toute l'année), aux
dates européennes, ou jamais (GMT fixe). Il l'apprend tout seul au premier changement d'heure qui distingue ces cas
(mi-mars, fin mars, fin octobre ou début novembre), sur une mesure confirmée une heure plus tard, et l'écrit : `horloge - changement d'heure mesuré : le serveur suit
l'heure de New York`. Le résultat est gardé d'un redémarrage à l'autre. D'ici là, il suppose « New York + 7 h » ; si
un changement d'heure récent tombe dans les séances qu'il relit, il l'écrit au démarrage puis chaque lundi
(`ATTENTION - horloge automatique…`). Si le serveur ne suit pas New York, une **alerte** le signale ; le robot s'adapte de
lui-même. L'alerte ne donne le réglage manuel équivalent qu'une fois le régime entièrement mesuré : au printemps, la
première alerte (changement d'heure américain) dit seulement de **ne pas changer** `InpServerClock` pour l'instant ;
la seconde, au changement d'heure européen deux ou trois semaines plus tard, donne le réglage. Le reporter n'est pas
obligatoire.

Deux conditions : **l'horloge et le fuseau horaire de l'ordinateur (ou du VPS) doivent être justes** (synchronisation
automatique de l'heure activée), puisque l'heure GMT vient de l'ordinateur ; et si vous connaissez le régime de votre
courtier, le choisir à la main supprime toute période d'apprentissage.

| Situation | Réglage `Horloge du serveur` |
|---|---|
| **Compte réel ou démo** (cas général) | **Automatique** (défaut), ou le réglage manuel qui correspond à votre courtier s'il est connu |
| Courtier dont le serveur vaut « New York + 7 h » toute l'année (minuit serveur = 17:00 New York) | « Serveur = New York + N heures », avec N = 7 (défaut) |
| **Testeur de stratégie**, courtier dont le serveur vaut « New York + 7 h » toute l'année (minuit serveur = 17:00 New York ; le plus courant) | Automatique ou « Serveur = New York + N heures », avec N = 7 (défaut) |
| Testeur, serveur en GMT + N fixe toute l'année | « Serveur = GMT + N heures, sans heure d'été », et `Décalage GMT d'hiver` = N |
| Testeur, serveur en GMT + 2 l'hiver et GMT + 3 l'été aux dates **européennes** | « Serveur = GMT + N heures, heure d'été européenne », et `Décalage GMT d'hiver` = 2 |

**Comment vérifier dans le testeur :** les premières entrées doivent tomber à xx:00 ou xx:30 **heure de New York**,
entre 10:00 et 15:00 (soit 17:00 à 22:00 sur un serveur « New York + 7 »). Si vous voyez des entrées décalées d'une
heure pendant trois semaines en mars ou une semaine fin octobre, le mode d'horloge n'est pas le bon.

## 5. Les trois profils

Les trois profils utilisent **la même stratégie et les mêmes réglages de signal** ; seuls la taille des positions et
les coupe-circuits changent. Aucun fichier de réglages prêt à charger n'est livré, puisque le test final a échoué :
les valeurs par défaut du robot sont celles du profil Standard ; pour un autre profil, changez ces quatre réglages.

| Réglage (onglet Paramètres d'entrée) | Prudent | Standard (défaut) | Dynamique |
|---|---:|---:|---:|
| `Risque par trade (% du capital)` | 0,25 | 0,5 | 1 |
| `Perte journalière maximale (%, 0 = sans)` | 1,5 | 3 | 4 |
| `Drawdown maximal avant arrêt (%, 0 = sans)` | 10 | 20 | 30 |
| `Risque maximal accepté au lot minimal (%)` | 0,5 | 1 | 2 |

Le résultat et le drawdown sont à peu près proportionnels au risque par trade. Repères mesurés au profil Standard
(dépôt 10 000, gains réinvestis, coûts du modèle) :

| Période | Trades | Résultat | Drawdown maximal |
|---|---:|---:|---:|
| 2019-01 → 2025-06, période de décision (marche avant) | 762 | +74,2 % | 9,9 % (12,6 % dans 95 % des tirages) |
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
| Capital pour que cela fasse 0,5 % (profil Standard) | 1 600 USD | 160 USD |
| Capital en dessous duquel le robot refuse de trader (limite 1 % au lot minimal) | 800 USD | 80 USD |

Avec un capital proche du minimum, le volume ne peut pas suivre exactement le risque demandé (il est arrondi au pas
de volume, vers le bas) : le résultat s'écarte alors de la simulation. Au lot minimal, le robot accepte un risque
**jusqu'à** la limite `Risque maximal accepté au lot minimal` (1 % au profil Standard), soit jusqu'au double du
risque demandé : c'est le prix de pouvoir trader avec un petit capital. **Capital conseillé : au moins 5 fois le capital
« 0,5 % au lot minimal »** de votre courtier, pour que l'arrondi reste petit.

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
| Dépôt, levier | Votre capital réel envisagé, le levier de votre compte |
| Paramètres | Valeurs par défaut, ou un profil du §5 ; `Horloge du serveur` selon le §4 |

Comparez ensuite avec les repères du [`RAPPORT_FINAL.md`](RAPPORT_FINAL.md) : nombre de trades (une centaine par an),
part des trades gagnants, profit factor. Votre résultat dépendra des cotations et de l'écart de **votre** courtier ;
un écart de quelques dixièmes de profit factor entre deux courtiers est normal sur une seule année.

Pour exporter la liste des trades d'un test (comparaison trade par trade), mettez `Testeur : exporter les trades` sur
`true` : le fichier est écrit dans le dossier commun de MetaTrader.

## 8. Redémarrages, VPS, coupures

- **Redémarrage du terminal ou du VPS** : le robot retrouve sa position ouverte (elle a toujours son stop chez le
  courtier), recompte ses trades du jour dans l'historique du compte et reprend le suivi. Le sommet de capitaux, un
  éventuel arrêt drawdown, l'arrêt « perte journalière » du jour et le régime d'horloge du serveur sont mémorisés
  dans les variables globales du terminal (réécrites chaque jour : le terminal efface celles qui restent 4 semaines
  sans usage). Ces variables sont écrites sur le disque à chaque modification. Après un redémarrage, le robot
  attend que l'historique M1 soit synchronisé avant de décider quoi que ce soit (alerte si l'attente dépasse 5
  minutes) ; redémarré en séance avec une position, il rejoue le contrôle le plus récent, pas ceux qu'il a manqués.
- **Une position du robot n'a plus de stop** (retiré à la main, refusé par le courtier, redémarrage au mauvais
  moment) : le robot le repose dans les secondes qui suivent, à la distance du jour ; s'il n'y arrive pas, il ferme
  la position, donne une alerte et ne prend plus de nouvelle entrée ce jour-là.
- **Coupure pendant une position** : le stop et l'objectif sont chez le courtier, ils restent actifs. Seules la
  sortie suiveuse et la sortie de 15:55 demandent que le terminal tourne. **Si le terminal reste éteint jusqu'après
  15:55, la position reste ouverte avec son stop** : fermez-la à la main. Un VPS évite ce cas.
- **Dépôt ou retrait** : le robot le détecte et ajuste son sommet de capitaux ; le drawdown en % n'est pas faussé.
- **Changement de réglages en cours de journée** : évitez. Changez les réglages le soir ou le week-end.
- **Un seul exemplaire par compte et par symbole.** Si vous lancez deux exemplaires, donnez-leur des
  `Numéro magique` différents — mais il n'y a aucune raison de le faire.
- **Les coupe-circuits regardent tout le compte.** La perte journalière et le drawdown sont mesurés sur les capitaux
  du compte entier : des positions manuelles ou d'autres robots les déclenchent aussi. Un compte dédié est préférable.
- **Réarmement.** Laissé sur `true`, `Réarmer le robot après un arrêt drawdown` réarme le robot à **chaque**
  redémarrage : remettez-le sur `false` dès que le robot est reparti.

## 9. Messages et remèdes

| Message (onglet Experts ou panneau) | Sens | Que faire |
|---|---|---|
| `Trading automatique désactivé dans le terminal` | Bouton Algo Trading éteint | L'activer |
| `Trading non autorisé pour ce robot` | Case non cochée | F7 → onglet Commun → cocher « Autoriser le trading algorithmique » |
| `historique M1 insuffisant` | Pas assez de séances M1 en mémoire | §2 étape 3 |
| `cause probable - l'horloge du serveur n'est pas encore mesurée…` (après le message précédent) | Régime d'horloge pas encore appris, et un changement d'heure tombe dans les 60 séances relues | Si vous connaissez le régime de votre courtier, choisissez-le dans `InpServerClock` (§4) ; sinon le robot reprend seul quand le régime est mesuré ou que le changement d'heure sort des séances relues (jusqu'à trois mois selon la date d'installation ; un mois dans nos essais) |
| `Signal ignoré - Écart trop large (…)` | L'écart du courtier dépassait 8 % de la distance du stop au moment du signal | Rien : le trade est sauté. Si c'est fréquent, l'écart de ce courtier est trop élevé pour ce robot |
| `Signal non exécuté - Lot minimal … capital trop faible pour ce stop` | Voir §6 | Plus de capital, ou un courtier au lot minimal plus petit |
| `SL/TP trop proches du prix (niveau de stops du courtier)` | Le courtier impose une distance minimale supérieure au stop | Rare sur un indice ; changer de courtier si c'est systématique |
| `échec ACHAT … retcode=…` | Ordre refusé (requote, marché fermé, marge) | Le robot réessaie quelques fois puis abandonne ce signal. Notez le code si cela se répète |
| `stop impossible à poser -> fermeture immédiate par sécurité` | Le courtier a ouvert la position sans accepter le stop (trois essais) | Voir l'alerte suivante |
| Alerte `le courtier refuse le stop - position fermée par sécurité, plus de nouvelle entrée aujourd'hui` | Le stop a été refusé ; la position est fermée. Panneau : `Pas de nouvelle entrée aujourd'hui : le courtier a refusé le stop` | **Agir** : vérifier les conditions du compte (niveau de stops, mode d'exécution). Le robot reprend le lendemain ; si le refus persiste, il refermera de même |
| `stop manquant reposé` | Une position du robot était sans stop (redémarrage, stop retiré ou refusé à l'ouverture) | Rien : le stop est reposé. Si c'est fréquent, signalez-le |
| `position sans stop, pose refusée -> fermeture par sécurité` | Le stop n'a pas pu être reposé | Rien : la position est fermée |
| `ordre exécuté mais position pas encore visible` | Le serveur a répondu avant que la position n'apparaisse | Rien : le robot termine au battement suivant (stop vérifié) |
| `réponse du serveur perdue … ordre d'entrée non renvoyé` | Délai dépassé ou connexion coupée pendant l'envoi. Panneau : `Réponse du serveur perdue : résultat de l'ordre inconnu, vérifié pendant une minute` | Rien : le robot ne renvoie jamais une entrée dans ce cas (elle a pu passer). Si la position apparaît, il vérifie son stop ; vérifiez la connexion |
| `réponse du serveur perdue et aucune position en 60 secondes - ordre d'entrée tenu pour non exécuté` | Suite du message précédent : l'ordre n'est pas passé | Rien ; vérifiez la connexion si cela se répète |
| `réponse du serveur perdue mais position soldée - clôture tenue pour exécutée` | Réponse perdue pendant une clôture, mais la position est bien fermée | Rien : la sortie est relue dans l'historique |
| `position déjà soldée chez le courtier - sortie lue dans l'historique` | Le stop ou l'objectif a été touché juste avant la clôture demandée par le robot | Rien |
| Alerte `clôture impossible depuis plus d'une minute` | Une position doit être fermée et ne peut pas l'être (trading algorithmique coupé, marché fermé, connexion) | **Agir** : rallumer Algo Trading, vérifier la connexion ; sinon fermer à la main. L'alerte revient toutes les heures |
| `Historique M1 en cours de synchronisation` | Le terminal télécharge l'historique (démarrage, reconnexion) | Attendre ; la décision du jour est prise dès que c'est fini |
| Alerte `historique M1 toujours en cours de synchronisation après 5 minutes - pas de trade` | L'historique ne se synchronise pas | Vérifier la connexion ; ouvrir un graphique M1 du symbole |
| `Horloge automatique : décalage du serveur pas encore mesuré` (panneau) | Le terminal n'est pas encore connecté au serveur | Attendre la connexion ; si cela dure, vérifier la connexion, l'horloge et le fuseau de l'ordinateur (§4) |
| `En attente de la première cotation de 09:30` | La bougie de l'ouverture n'est pas encore arrivée | Rien (une minute au plus) |
| `Pas de cotation récente à l'ouverture de 09:30 - pas de trade` | Aucune cotation dans le quart d'heure avant l'ouverture | Rien : pas de trade ce jour-là ; vérifiez l'historique si cela se répète |
| `ATTENTION - données inhabituelles : clôture de la veille prise sur la séance du …` | La séance de la veille manque ou est incomplète dans l'historique | Normal après une fermeture exceptionnelle du marché (vous pouvez ajouter la date à `InpSkipDates`) ; sinon, vérifiez l'historique M1 |
| `contrôle de … min abandonné - données M1 de la séance indisponibles` | Les bougies M1 n'ont pas pu être lues pendant une minute | Rien ; si cela se répète, mettre le robot sur un graphique M1 (§2) |
| Alerte `le serveur du courtier ne suit pas l'heure de New York` | Le robot a mesuré le régime d'horloge du serveur | Rien : il en tient compte. Si l'alerte dit `Ne changez pas InpServerClock pour l'instant`, ne touchez à rien : la seconde alerte donnera le réglage manuel, que vous pourrez reporter (§4) |
| `perte journalière maximale atteinte` | Coupe-circuit du jour | Rien : le robot reprend le lendemain |
| `DRAWDOWN MAXIMAL ATTEINT - robot arrêté` | Coupe-circuit général | **Ne pas réarmer par réflexe.** Cherchez d'abord la cause (coûts, horloge, historique) ; si vous décidez de reprendre l'étude, mettez une fois `Réarmer le robot après un arrêt drawdown` sur `true`, validez, puis remettez-le sur `false` |
| `mouvement de fonds détecté` | Dépôt ou retrait | Rien |
| `journal d'exécution indisponible` | Le fichier CSV de suivi est ouvert dans un autre programme | Fermez-le dans Excel. Les ordres ne sont pas affectés |

## 10. Le journal d'exécution

Le robot écrit une ligne par ordre dans `MQL5/Files/IABot_NAS100_execution_<symbole>_<numéro magique>.csv`
(menu **Fichier → Ouvrir le dossier des données**, puis `MQL5/Files`). Le fichier s'ouvre dans un tableur.
Fermez-le après lecture : tant qu'il est ouvert dans Excel, le robot ne peut plus y écrire (les ordres ne sont pas
affectés, mais les lignes de la journée sont perdues).

| Colonne | Contenu |
|---|---|
| `heure_serveur`, `heure_new_york` | Instant de l'événement |
| `evenement` | `ENTREE`, `SORTIE` (décidée par le robot), `STOP`, `OBJECTIF` (exécutés par le courtier), `AUTRE` (clôture manuelle, appel de marge), `CONTROLE` (relevé de l'écart à chaque contrôle) |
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
- ou les 30 dernières lignes de l'onglet **Experts** (terminal) ou **Journal** (testeur) ;
- la ligne `contrat …` et la ligne `horloge …` écrites au démarrage.
