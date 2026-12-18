# Fiche étape 9 — Un fichier qui compile et ne bugue pas

> Copie fidèle du §7, étape 9.

**Un seul fichier source, `ScalpIA.mq5`**, qui contient tout : le code, le modèle d'IA et les meilleurs réglages comme valeurs par défaut. Je l'ouvre dans MetaEditor, je le compile, je le pose sur le graphique et il fonctionne. Intègre le modèle dans le source, soit converti en code MQL5, soit en tableau d'octets chargé par `OnnxCreateFromBuffer`. Si sa taille rend cela impossible, explique-le et livre le dossier le plus simple possible. Fournis aussi `ScalpIA.ex5`, déjà compilé.

**Construction solide :**

- nombre de données reçues, prix, volumes, distances, marge et session contrôlés avant chaque ordre ; chaque code retour traité ; aucun renvoi aveugle après un délai dépassé ;
- filling et caractéristiques lus sur le symbole ; taille calculée avec `OrderCalcProfit` et `OrderCalcMargin`, conversion de devise comprise ; pas de trade si le lot minimum dépasse le risque choisi ;
- calculs assez légers pour suivre les ticks les plus rapides ;
- changements d'heure américain et européen, pause quotidienne, demi-séances, jours fériés, gaps et annonces gérés ;
- si l'IA ne se charge pas ou reçoit une donnée invalide, le bot ne trade pas et affiche pourquoi ;
- `InpAutoriserReel=false` par défaut : en démo le bot trade tout de suite, en réel c'est moi qui l'active.

**Les épreuves anti-bug.** Écris la liste des pannes possibles, provoque-les une par une, corrige, puis relance **toutes** les épreuves :

| Épreuve | Résultat exigé |
|---|---|
| Compilation dans une installation MT5 vierge, avec le seul `.mq5` | aucune erreur, aucun avertissement |
| Prédictions de l'IA dans MT5 et dans Python, sur les mêmes exemples | identiques à la précision numérique près |
| Trades du `.ex5` et du moteur de recherche | identiques |
| Test complet sur tout l'historique autorisé | aucun message d'erreur au journal |
| Coupure internet, redémarrage de MT5 ou du PC avec une position ouverte | reprise exacte, aucun ordre en double |
| Marché fermé, spread énorme, prix figé, gap, ordre refusé, exécution partielle | refus propre, aucun blocage |
| Capital trop faible, lot invalide, marge insuffisante | refus propre et message clair |
| Autre graphique, autre unité de temps, bot posé deux fois, suffixe de symbole, mode hedging ou netting | fonctionne ou refuse avec une explication |
| Fonctionnement prolongé | mémoire et temps de calcul stables |

Enfin, un sous-agent qui n'a pas écrit le code le relit ligne par ligne, cherche les bugs et ce qui met le compte en danger, pas les questions de style.
