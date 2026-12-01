# Guide d'installation pas à pas : IABot EURUSD v11 chez IC Markets (compte Raw, 2 000 €)

> Commencez **obligatoirement sur un compte démo** IC Markets Raw : au moins 3 mois et 50 positions. Ne passez en réel
> qu'après la comparaison décrite dans `docs/SURVEILLANCE.md`, et seulement si vous le décidez vous-même.

## 1. Préparer MetaTrader 5 (10 minutes)

1. Ouvrez un **compte démo MT5 Raw Spread** chez IC Markets, en **EUR**, avec 2 000 € de dépôt fictif, levier 1:30, en mode **hedging** (mode par défaut chez IC).
2. Dans MT5 : **Fichier → Ouvrir le dossier des données**, puis :
   - copiez `MQL5/Experts/IABot/IABot_EURUSD.mq5` dans `MQL5/Experts/IABot/` ;
   - copiez les 5 fichiers `MQL5/Presets/IABot_EURUSD_*.set` dans `MQL5/Presets/`.
3. Ouvrez **MetaEditor** (F4), ouvrez `IABot_EURUSD.mq5` et cliquez sur **Compiler** (F7). Le résultat doit être « 0 errors, 0 warnings ». Sinon, envoyez-moi l'onglet **Erreurs**.

## 2. Vérifier l'heure du serveur (1 minute, indispensable)

Le robot compte en **heure serveur**. Chez IC Markets, l'heure serveur est GMT+2 l'hiver et GMT+3 pendant l'heure d'été américaine. La bougie de minuit doit donc tomber à 23 h à Paris l'hiver. Dans l'onglet **Journal**, au démarrage, le robot affiche ses réglages. Il ne doit pas y avoir de message « ATTENTION ».

## 3. Lancer le robot (2 minutes)

1. Ouvrez un graphique **EURUSD, M5**. Si votre symbole s'appelle autrement (par exemple `EURUSD.a`), utilisez celui-là.
2. Glissez **IABot_EURUSD** sur le graphique.
3. Onglet **Commun** : cochez **« Autoriser le trading algorithmique »**.
4. Onglet **Paramètres** : cliquez sur **Charger** et choisissez le profil :

| Fichier | Mise de base | Coupe-circuit | Pour qui |
|---|---:|---:|---|
| `IABot_EURUSD_Prudent.set` | 0,20 % | 15 % | Pour découvrir, ou si une perte de 300 € vous empêcherait de dormir |
| **`IABot_EURUSD_Equilibre.set` (recommandé)** | **0,30 %** | **20 %** | Le meilleur compromis validé |
| `IABot_EURUSD_Dynamique.set` | 0,39 % | 25 % | Plus de gain, des mois négatifs plus durs |
| `IABot_EURUSD_Maximum.set` | 0,50 % | 30 % | **Non validé** par le Monte Carlo : à vos risques |
| `IABot_EURUSD_HautePrecision.set` | 0,30 % | 20 % | Si vous tenez à voir plus de 80 % de trades gagnants : environ 11 % de gain en moins par an |

5. Activez le bouton **Algo Trading** de la barre d'outils : il doit être **vert**.
6. En haut à droite du graphique, le nom du robot doit apparaître avec un **chapeau bleu**.

## 4. Faire tourner 24 h/24 : un VPS

Le robot doit rester allumé du lundi au vendredi. Le week-end, il ne fait rien : le Forex est fermé.
- **Option simple** : le VPS intégré de MetaTrader (clic droit sur le compte → « Enregistrer un serveur virtuel »). Choisissez la **région la plus proche de New York**, car les serveurs IC Markets MT5 sont à Equinix NY4.
- **Option IC Markets** : VPS partenaire à New York (gratuit au-delà d'un certain volume mensuel ; conditions de l'entité UE à vérifier dans votre espace client).
- Activez les **notifications push** : MT5 sur téléphone → Paramètres → Messagerie → MetaQuotes ID, à saisir dans MT5 sur le VPS (Outils → Options → Notifications). Le robot vous préviendra en cas d'arrêt de sécurité.

## 5. Tester vous-même dans le testeur MT5 (recommandé)

1. **Affichage → Testeur de stratégie** (Ctrl+R).
2. Expert : `IABot\IABot_EURUSD` ; symbole **EURUSD** ; période **M5** ; modèle **« Chaque tick basé sur les ticks réels »** ; dépôt **2000 EUR** ; levier **1:30** ; dates **2019.01.01 → aujourd'hui**.
3. **Paramètres → Charger** `IABot_EURUSD_Equilibre.set`, puis **Démarrer**.
4. À la fin, le robot écrit la liste de ses positions dans `<dossier commun>\Files\IABot_EURUSD_EURUSD_trades.csv` (chemin affiché dans le Journal).
5. Envoyez-moi ce fichier et le rapport : je calcule le Monte Carlo et le Sharpe dégonflé avec `outils/validation.py`.

**Lire le rapport MT5.** MT5 compte chaque fermeture, y compris chaque encaissement partiel de 70 %, comme un trade. Le pourcentage de trades gagnants affiché (≈ 78-79 %) est donc plus élevé que par position (≈ 74 %). De même, le « gain moyen » paraît bien plus petit que la « perte moyenne ». Les bons repères sont le **profit factor**, le **drawdown** et la **courbe**.

## 6. Ce que le robot ne fait pas

- Il ne trade **ni le lundi**, ni les jours de **décision de la Fed**, ni le **dernier jour ouvré du mois**, ni du **24 décembre au 2 janvier**.
- Il ne trade **que de 8 h à 15 h, heure serveur** (7 h-14 h à Paris), et pas tous les jours : il faut que les 10 contrôles soient réunis.
- Il ne trade **pas de crypto** : le module BTC 7j/7 a été étudié et rejeté (aucun avantage hors échantillon).
