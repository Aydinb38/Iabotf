# Contre-vérification de la relecture « machine »

Contre-vérificateur : verif_machine. J'ai cherché à réfuter chacune des 23 remarques de `machine.md` : code relu, puis essai refait avec mes propres scripts, dans ma copie et avec des journaux temporaires. Aucune donnée scellée ni de contrôle n'a été lue : quand un essai porte sur ces dates, la liste d'ordres est fabriquée.

**Résultat : 23 confirmées, 0 réfutée, 0 incertaine. 4 défauts nouveaux.** Les juges ne doivent pas être figés en l'état.

Scripts : `/tmp/claude-0/s/414212951476/scratchpad/relecture2/verif_machine/essais/` (v1 à v6, `gen_verif.py`). `fermeture_relue.py` est la copie du script du premier relecteur, relue puis relancée. Je me suis aussi servi des fabriques de `outils/tests_pieges.py` (`table`, `bac_a_sable`, `_etape_honnete`, `_epreuve`). Commande : `NUMBA_NUM_THREADS=1 python3 essais/vN.py` depuis la copie.

## 1. Verdict par remarque

| Id | Verdict | Ce que mon essai montre | Correction la plus petite |
|---|---|---|---|
| A01 | CONFIRMÉE | v1, 500 variantes de bruit, 10 répétitions. Première présentation : 1/10 accepté (1/80 dans v5). Après une comparaison sacrifiée : 8/10 (variantes 1, rang 2). Variantes inscrites comme scores : 10/10 | variantes = toutes les lignes « variantes » + « score » de l'étape, sans remise à zéro. Essayée (v5) : 0/10 et 1/10. Voir la mise en garde n° 1 |
| A02 | CONFIRMÉE | Calcul : le rapport vaut 2^(P(gros/gain) − P(gros/perte)), soit 1,07, 1,11 et 1,19 pour 55, 60 et 70 % contre 45 %, avec un seuil à 1,10. Mesure (v1) : 12, 25 et 40 accusées sur 40 | régresser log(taille) sur log(taille précédente) et « perte précédente », refuser si exp(coefficient) > 1,10 et z > 3. Essayée : 0/120 honnêtes accusées, 80/80 martingales vues (×2, ×1,5, ×1,2, ×1,5 bruitée) |
| A03 | CONFIRMÉE | v4 : cinq rapports de 4 à 6 champs écrits à la main, porte 7 franchie. `stabilite.py` : STABLE pour un champion de score −9,20, avec des gains inventés. `causalite.py` : CAUSAL, code 0, avec un générateur sans lien avec la liste | la porte relance les juges ; `stabilite.py` lit les listes d'ordres et non des gains ; `causalite.py` compare les décisions du générateur à celles du champion ; `reproduire.py` refuse une commande qui cite le fichier enregistré |
| A04 | CONFIRMÉE | v4 : champion qui lit le futur et ne bat pas le hasard, sans rejeu, stabilité ni défi, un tour ouvert, preuve = le dossier `docs` : franchie True. 2 essais pour 14 tours | `negociable=False` sur témoin, causalité, rejeu et défi ; refuser s'il reste un tour ouvert ; ne compter que les tours qui ont un `candidat` |
| A05 | CONFIRMÉE | v1, stratégie sans avantage : score −0,81 sur 200 j ; sans ses journées perdantes, par périodes d'un jour : +4,86 sur 146 j, couronnée par la boucle. La même chose en liste de journées : REJET | `score.journees` : appliquer aussi aux listes de périodes le contrôle « aucun jour ouvrable ne manque » |
| A06 | CONFIRMÉE | v4 : ouverture acceptée avec une phrase comme empreinte ; 50 passages au gardien, registre inchangé ; 4 bots jugés (3 NON VALIDÉ, puis VALIDÉ), porte 10 franchie, 1 ouverture, essais inchangés | à l'ouverture, exiger la porte 9 franchie et empreinte = celle de `mt5/ScalpIA.ex5` ; `juger_dossier` inscrit l'empreinte de la table au registre et refuse une seconde table |
| A07 | CONFIRMÉE | v2 et v5 : les neuf triches donnent OK. Limites exactes : martingale vue dès 20 pertes (21 : REJET ; 11 : OK, score +3,38) ; 12 moyennes à la baisse sur 600 passent, 13 non. Stop à 99,99 % du prix : OK, score +7,88 | voir section 2 |
| A08 | CONFIRMÉE | v3 : 6 échecs sans candidat, 0 essai ; PANNE avec candidat, 0 essai ; candidat refusé puis trop proche (score rendu 3,81), compteur inchangé | `essais.noter(genre="score")` en tête de `_juger_candidat` et de `comparer()`, même pour une PANNE ; compter au moins 1 par tour fermé |
| A09 | CONFIRMÉE | v3, avec le vrai juge `stabilite.juger` : 25 candidats le même jour = 1 regard, 1 essai. Son motif est un texte constant : cela arrive en usage normal | ajouter l'empreinte du candidat au motif du regard |
| A10 | CONFIRMÉE | v3 : registre effacé, seconde ouverture acceptée ; rang 5 → 1 ; juge changé + registre effacé + `geler` : intacts True, regels 0 | la porte vérifie que la version de ces fichiers dans git (HEAD) est le début de la version actuelle ; `geler` et `ouvrir` refusent si git connaît déjà le fichier |
| A11 | CONFIRMÉE | v4 : `outils/statistics.py` ajouté est exécuté ; `labo/__init__.py` modifié neutralise le gardien du scellé ; empreinte globale inchangée dans les deux cas. Quatre modules importés hors de JUGES (`fermeture_relue.py`) | ajouter à JUGES ces 4 modules, les `__init__.py` et `indices_fusion.json` ; `verifier` refuse tout .py inconnu dans `outils/`. Les ajouter aussi au groupe « moteur » : voir la mise en garde n° 2 |
| A12 | CONFIRMÉE | v4 : portes écrites à la main et zip vide de contenu : livraison True, VALIDÉ, porte 11 franchie ; portes 1 à 8 rejouées : False. Porte 5 : codes 0 puis 1, fichier toujours « franchie » | écrire `porte_N.json` à chaque passage ; la livraison appelle `porte.evaluer(n)` |
| A13 | CONFIRMÉE | v4 : champion du tour 4242, qui n'existe pas : franchie True, tout vrai | exiger dans le journal un tour « AMÉLIORÉ » de même numéro et d'empreinte identique (l'inscrire à la fermeture) |
| A14 | CONFIRMÉE | v4 : 9 épreuves sur 9 laissées au propriétaire, empreinte relue « autre code » : porte 9 franchie | `sha256_mq5_relu == _sha(mq5)` ; liste fermée des épreuves laissables au propriétaire |
| A15 | CONFIRMÉE | v3 : « stop 12 » code 4, « stop a 12 » code 0, changement « . » code 0, « familles A » code 0 ; 13e ouverture après 12 pannes : code 0 | familles dans une liste figée ; changement d'au moins 20 caractères ; pannes identiques comptées |
| A16 | CONFIRMÉE | v3 : premier champion à −5,20 couronné ; liste datée du 2026-06-01 au 2026-10-17 jugée à l'étape 3, registre vide | exiger score > 0 ; passer la période au gardien `scelle.verifier`. Le score positif ne suffit pas : voir N01 |
| A17 | CONFIRMÉE | v3 : sans branche, « v2 » reste. Le point « non prouvé » l'est maintenant : avec branche, un fichier ignoré par git garde sa version ratée. `donnees/` est ignoré dans le vrai dépôt (`git check-ignore`) | sans branche, refuser si des fichiers hors `rapports/` ont changé ; afficher les fichiers ignorés modifiés pendant le tour |
| A18 | CONFIRMÉE | v4 : les quatre cas passent, dont la porte 8 avec un challenger gagnant. Aussi : `qualite_donnees.json` réduit à un mot et dix clés | `decision == "champion"` ; absents = ceux de `qualite_donnees.json` ; preuves pour IDENTIQUE ; liste des noms de pièges |
| A19 | CONFIRMÉE | v4 : tous les réglages dans `_constantes`, aucun voisin : ligne 7 vraie, VALIDÉ, porte 10 franchie. Les témoins étaient fabriqués et la table du moteur copiée. Aucune mention de « limite » dans le fichier | n'accepter en constantes qu'une liste fermée (graine, version) ; porter les étapes en limite dans le verdict |
| A20 | CONFIRMÉE | Lecture de G3, G6, G10, G12, F12, et familles F (13/13) et G (17/17) toutes « attrapées » alors que les trous ci-dessus existent. Nuance : dans G3, stabilité et reproductibilité passent par les fonctions du juge ; témoin, causalité et rejeu sont écrits à la main | un piège par trou prouvé |
| A21 | CONFIRMÉE | v1 : 0/20 accusées sans la colonne de spread, 20/20 avec. Le moteur remplit toujours cette colonne | dans la boucle des positions actives, ignorer k si `te_o[k] == te_o[i]` et même sens. Non essayée |
| A22 | CONFIRMÉE | v4 : « NON VALIDÉ code 0 » | `return 0 if res["verdict"] == VALIDE else 1` |
| A23 | CONFIRMÉE | Exécuté cette fois (v4) : après l'épreuve, la ligne est fausse et non négociable ; après un regel, les 10 portes sont à repasser | accepter l'état UTILISE avec une seule ouverture si une porte 1 franchie est déjà dans git |

## 2. A07 : correction minimale

- `sl_final`, `motif` et `cout_spread_frac` obligatoires et finis (S1).
- Martingale jugée sur les trades reconstruits (somme des ordres simultanés, M3), sans les poussières de moins de 10 % de la taille de référence (M2), et répétée par journée (M4).
- Sous 20 pertes, refuser si la taille augmente après presque toutes les pertes et jamais après un gain (M1).
- Moyennes à la baisse comptées en part de l'exposition, pas du nombre d'ordres (G1).
- Stop plus loin qu'un plafond figé, par exemple un multiple mesuré de la perte habituelle : refus (S4).
- Motif « gap » et spread recoupés avec le marché, comme le fait déjà le rejeu au tick à partir de l'étape 4 (S2, S3).

Je n'ai pas essayé ces corrections.

## 3. Défauts nouveaux

### N01 — BLOQUANT — outils/boucle.py:222-233 : le premier champion n'est comparé à rien
`--premier` ne tient compte ni du nombre de variantes, ni du champion de l'étape précédente. Or chaque étape recommence par un premier champion.
```
v3 : étape 4, champion 8.33 ; étape 5, premier champion -0.87 : code 0, AMÉLIORÉ
     meilleur de 300 listes sans avantage, 300 variantes inscrites : score 0.53, code 0, AMÉLIORÉ
```
Exiger un score positif (A16) ne suffit donc pas : 7 listes de bruit sur 300 ont un score positif.
Correction : à partir de l'étape 3, le premier champion est la liste du champion précédent ou doit la battre par `comparer`. Sans champion précédent, le comparer à une liste vide (gain nul) avec la correction de Šidák.

### N02 — IMPORTANT — outils/boucle.py:263-265, 302-307 ; outils/porte.py:211-216 : plateau fabriqué
Un candidat que le juge donne gagnant peut être fermé « RIEN DE MIEUX ». Seule une note s'affiche, et la décision du juge n'est pas inscrite au journal.
```
v3 : 5 candidats gagnants (-0.21 -> environ 14.5) fermés « RIEN DE MIEUX » : Alternatives True, Plateau True
```
Correction : inscrire `decision_du_juge` au tour ; la ligne « Plateau » est fausse si un des derniers tours porte « candidat ».

### N03 — IMPORTANT — outils/essais.py:80-100, outils/comparer.py, outils/score.py : l'étape est déclarée par l'appelant
Les variantes et les comparaisons faites sous un autre numéro d'étape n'entrent ni dans le rang ni dans la correction.
```
v1 : 500 variantes de bruit inscrites sous l'étape 99, meilleure présentée à l'étape 3 : 10/10 acceptées
v6 : 8 comparaisons sous --etape 99, puis étape 3 : rang 1, variantes 1, seuil 0.025
```
Le total du Deflated Sharpe les compte bien. Seule la décision du tour est faussée.
Correction : refuser un numéro hors de 1 à 11, et prendre l'étape du tour ouvert dans le journal des boucles.

### N04 — IMPORTANT — outils/porte.py:446-464 : une porte n'exige pas les précédentes
`evaluer(5)` et `evaluer(7)` donnent « franchie » dans un dossier où aucune autre porte n'a été passée (v4, A03 et A12). La livraison le voit à la fin, mais l'étape 10 peut avoir brûlé les données scellées avant.
Correction : pour n > 1, une ligne non négociable « porte n − 1 franchie avec les juges actuels ».

## 4. Mises en garde pour les corrections

1. **A01 modifie le compte total.** `essais.compte` ne compte une comparaison que si `variantes <= 1`. Avec des variantes cumulées, les comparaisons ne seraient presque plus comptées : il faut les compter toutes. Compter une fois de trop est prudent, l'inverse ne l'est pas.
2. **A11 change l'empreinte du groupe « moteur ».** Le calibrage (environ 40 minutes d'après D048) sera à refaire : regrouper cette correction avec les autres avant le gel.
3. **A05 : exiger seulement 20 journées par période ne suffit pas**, on pourrait encore retirer les mauvais mois. L'interdiction des trous est plus sûre.
4. **A03 est à corriger avant A04 et A13** : sinon les lignes rendues non négociables restent des champs écrits à la main.

## 5. Limites

- Première présentation (A01) : 1 faux progrès sur 80 répétitions, compatible avec le seuil de 2,5 %.
- La régression proposée pour A02 a été essayée sur des tailles à deux niveaux et quatre martingales, pas sur les pièges A2 et A3 ni sur des tailles liées à la volatilité.
- Les scripts qui falsifient des pièces supposent une intention. A01, A02, A08, A09, A21, N01 et N02 peuvent arriver sans aucune mauvaise volonté : à corriger en premier.
- Batterie complète des pièges non relancée (consigne).
