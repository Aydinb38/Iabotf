# Vérification automatique de IABot_EURUSD v12
**19/19 scénarios réussis**

## ✅ 1. Référence EURUSD 2014-2017 : SL/TP/BE/trailing/risque/horaires conformes
_9640 trades, gain 75.1%, PF 1.37, DD 10.98%_
- OK  nombre de trades suffisant (9640)
- OK  chaque position a un SL et un TP dès l'ouverture
- OK  TP = 2 R (min 1.991 max 2.008, arrondi au point)
- OK  perte max par trade bornée (-1.77 R, gaps d'annonces inclus ; 17 trade(s) sous -1,15 R)
- OK  risque par trade <= 0.675 % (+commission) : max 0.676 %
- OK  risque médian cohérent avec la cible (0.155 %, comité / risque adaptatif inclus)
- OK  aucun échec d'ordre dans le journal
- OK  break-even à +0,1 R vérifié sur 2841 déplacements (écarts : 0)
- OK  trailing désactivé par défaut : aucun déplacement de trailing
- OK  entrées uniquement dans la fenêtre 8h-15h (heure serveur)
- OK  toutes les positions fermées au plus tard à 17h le jour même
- OK  aucune entrée le vendredi après 18h
- OK  aucune position gardée le week-end quand le marché cote après 22h le vendredi (0 cas, tous des vendredis fériés/clôture anticipée : 0)
- OK  jamais plus de 10 position(s) simultanée(s) (max observé 10)
- OK  au moins 15 min entre deux entrées (min observé 0 days 00:15:00)
- OK  max 10 trade(s) par jour (max observé 10)

## ✅ 2. GBPUSD et EURJPY : robot 100 % EURUSD, aucun trade sur une autre paire
- OK  GBPUSD : aucun ordre envoyé (0 trades)
- OK  GBPUSD : message clair dans le journal
- OK  EURJPY : aucun ordre envoyé (0 trades)
- OK  EURJPY : message clair dans le journal

## ✅ 3. Courtier IOC uniquement / RETURN uniquement : mode de remplissage détecté
- OK  IOC : aucun ordre rejeté (0)
- OK  IOC : mêmes trades que la référence (724 vs 724)
- OK  RETURN : aucun ordre rejeté (0)
- OK  RETURN : mêmes trades que la référence (724 vs 724)

## ✅ 4. Requotes aléatoires (30 % des ordres) : nouvelles tentatives automatiques
- OK  requotes simulés (540)
- OK  trades quasi identiques (724 vs 724)
- OK  SL toujours posé malgré les requotes

## ✅ 5. Courtier qui ignore SL/TP à l'ouverture : l'EA les pose immédiatement
- OK  SL/TP posés après ouverture sur chaque trade (724/724)
- OK  toutes les positions finissent protégées

## ✅ 6. Courtier qui refuse SL et TP : fermeture de sécurité immédiate (jamais de position sans SL)
- OK  fermeture de sécurité déclenchée (1450 fois / 725 trades)
- OK  chaque position non protégée est fermée dans la même seconde

## ✅ 7. Stops level élevé (or 300 pts / Forex 100 pts) et freeze level : aucune requête invalide
- OK  le robot trade toujours (724)
- OK  aucun rejet 'invalid stops'
- OK  aucun rejet 'frozen'

## ✅ 8. Compte netting
- OK  netting : une seule position à la fois, comme l'impose ce type de compte (188 trades contre 724 en hedging)
- OK  mode netting détecté

## ✅ 9. Clôture partielle activée : une seule fois par position
- OK  clôtures partielles exécutées (97)
- OK  jamais deux clôtures partielles sur la même position

## ✅ 10. Limite de perte journalière (risque 1 %, limite 1,5 %) : budget vérifié avant chaque entrée, arrêt pour la journée
- OK  aucun nouveau trade le jour même après la limite (2 déclenchement(s))
- OK  budget de perte du jour appliqué avant les entrées (entrées refusées les mauvais jours)
- OK  perte d'une journée bornée : pire jour 1.78 % (limite 1.5 % + glissement)

## ✅ 11. Coupe-circuit drawdown max (risque 1 %, limite 5 %) : arrêt définitif + fermeture
- OK  coupe-circuit déclenché
- OK  plus aucun trade après l'arrêt
- OK  positions fermées au déclenchement

## ✅ 12. Petit capital (300 USD) : jamais de risque supérieur à 2 % par trade
- OK  risque max 0.75 % <= 2 %
- OK  29 trades exécutés avec le lot minimum autorisé

## ✅ 13. Trading algorithmique désactivé : aucun ordre
- OK  aucune requête envoyée

## ✅ 14. Mode réel simulé + calendrier : pause autour des news à fort impact, panneau affiché
- OK  mode réel : le robot trade (724)
- OK  panneau d'information affiché
- OK  aucune entrée à +/-30 min des 15 news USD (0)
- OK  par défaut, une position gardée n'est pas fermée avant une news (option désactivée)
- OK  option activée : position gardée en perte fermée avant la news de 15 h 30 (57 fermeture(s) sur 20 jours testés, 0 après la news)

## ✅ 15. Session en heure GMT (testeur, décalage auto été/hiver US)
- OK  entrées entre 6h et 13h GMT (749 trades)

## ✅ 16. Paramètres invalides : initialisation refusée
- OK  INIT_PARAMETERS_INCORRECT renvoyé

## ✅ 17. Redémarrage du terminal en pleine position : reprise de la gestion (persistance)
- OK  position(s) ouverte(s) au moment de l'arrêt (1)
- OK  la position #1870 est toujours gérée après redémarrage
- OK  résultat final identique à 1 % près (10863.31 vs 10863.31)

## ✅ 19. Risque adaptatif : réduction après une série négative, retour à la normale, mémoire persistante
- OK  bascule en mode réduit (26 fois) et retour à la normale (26 fois)
- OK  chaque entrée utilise le bon risque (2435 entrées conformes, 0 écarts)
_(Relancé seul après correction du test : il attendait la mise du mode v12 alors que ce scénario tourne en mode v11 Classique, 0,30 %.)_

## ✅ 18. Exécution instrumentée (AddressSanitizer + UBSan + division par zéro) sur toutes les données
- OK  AUDUSD_IS.csv : aucune erreur mémoire / UB / division par zéro (0 trades)
- OK  AUDUSD_OOS2018.csv : aucune erreur mémoire / UB / division par zéro (0 trades)
- OK  AUDUSD_OOS2026.csv : aucune erreur mémoire / UB / division par zéro (0 trades)
- OK  EURUSD_ALL.csv : aucune erreur mémoire / UB / division par zéro (10124 trades)
- OK  EURUSD_IS.csv : aucune erreur mémoire / UB / division par zéro (9640 trades)
- OK  EURUSD_MT5c.csv : aucune erreur mémoire / UB / division par zéro (14446 trades)
- OK  EURUSD_OOS2018.csv : aucune erreur mémoire / UB / division par zéro (593 trades)
- OK  EURUSD_OOS2026.csv : aucune erreur mémoire / UB / division par zéro (336 trades)
- OK  GBPUSD_IS.csv : aucune erreur mémoire / UB / division par zéro (0 trades)
- OK  GBPUSD_OOS2018.csv : aucune erreur mémoire / UB / division par zéro (0 trades)
- OK  GBPUSD_OOS2026.csv : aucune erreur mémoire / UB / division par zéro (0 trades)
- OK  USDCAD_OOS2026.csv : aucune erreur mémoire / UB / division par zéro (0 trades)
- OK  USDCHF_OOS2026.csv : aucune erreur mémoire / UB / division par zéro (0 trades)
- OK  USDJPY_IS.csv : aucune erreur mémoire / UB / division par zéro (0 trades)
- OK  USDJPY_OOS2018.csv : aucune erreur mémoire / UB / division par zéro (0 trades)
- OK  USDJPY_OOS2026.csv : aucune erreur mémoire / UB / division par zéro (0 trades)
- OK  XAUUSD_IS.csv : aucune erreur mémoire / UB / division par zéro (0 trades)
- OK  XAUUSD_OOS2018.csv : aucune erreur mémoire / UB / division par zéro (0 trades)
- OK  XAUUSD_OOS2026.csv : aucune erreur mémoire / UB / division par zéro (0 trades)

