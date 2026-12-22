# Relecture « machine » : boucles, portes, scellé, interdits, empreintes, compteur

Relecteur : sous-agent « machine ». Tous les essais ont été faits dans une copie, avec des journaux temporaires. Aucune donnée scellée ni de contrôle n'a été ouverte : quand un essai porte sur ces dates, la liste d'ordres est fabriquée. Rien n'a été modifié dans le dépôt, sauf ce rapport.

Scripts d'essai : dossier `/tmp/claude-0/s/414212951476/scratchpad/relecture2/machine/essais/`, lancés depuis `/tmp/claude-0/s/414212951476/scratchpad/relecture2/machine/copie` par `NUMBA_NUM_THREADS=1 python3 <script>`. Les noms entre crochets renvoient à ces scripts.

**Avis : ne pas geler en l'état.** 8 remarques BLOQUANTES, 12 IMPORTANTES, 3 MINEURES. Les plus graves pour la recherche honnête, sans aucune tricherie, sont A01 (le bruit pur passe) et A02 (une bonne IA est accusée de martingale).

## 1. Périmètre lu

En entier : outils/boucle.py (426 lignes), porte.py (500), empreintes.py (163), essais.py (144), scelle.py (248), reproduire.py (160), verifier_livraison.py (173), verdict_final.py (383), interdits.py (166), tests_pieges.py (2078), labo/donnees/acces.py (180), ranger_scelle.py (43), labo/config/decoupage.json (26), docs/REGLES.md (149), docs/DECISIONS.md (55), docs/etapes étape 1 (15), et aussi outils/score.py (460), comparer.py (163), stats.py (312), stabilite.py (264), temoin.py (243).
En partie : rejouer_ticks.py (à partir de la ligne 90), causalite.py (à partir de la ligne 290). Non lu : labo/banc/*.

## 2. Vérifié correct

- Familles de pièges relancées dans la copie : F 13/13, G 17/17, E 5/6. E2 rate seulement parce que la copie n'a pas de dossier scellé : ce n'est pas un défaut du dépôt. Les autres familles n'ont pas été relancées.
- `pieges.json` a été fait avec les juges actuels : même empreinte globale `cdad61fa...` que celle recalculée.
- Compteur, usage normal : 1000 variantes notées puis un seul candidat présenté : 0 faux progrès sur 12 [c2_variantes].
- Une deuxième ouverture du scellé est refusée tant que le registre existe [b_scelle, b1].
- Un juge modifié est vu tant que le registre des empreintes existe [a_porte, e1].
- Interdits, pas d'accusation à tort : tailles variées indépendantes 0/200, capital réinvesti 0/40, trade découpé en deux ordres sans colonne de spread 0/40 [i_interdits].
- Le score inscrit au journal est celui du juge (F6) ; un champion échangé après son couronnement est refusé (F11) ; une liste de journées trouée est refusée par le score (mais voir A05).
- `causalite.py` reçoit bien un vrai générateur, et sa commande tourne (mais voir A03).

## 3. Réponses courtes aux questions

- **(a) Portes.** La porte recalcule elle-même : le score et l'empreinte du champion, les empreintes des juges, l'état du scellé, la baisse du compteur, l'empreinte des fichiers relancés, et à l'étape 10 le verdict. Elle croit sur parole : témoin, causalité, rejeu au tick, stabilité, reproductibilité, défi, classement, challenger, et presque toute l'étape 1 et l'étape 9. Oui, cela laisse de vrais trous (A03, A04, A12, A13, A14, A18). Un rapport copié d'un autre champion est refusé, sauf si l'on change le champ `sha256_champion`.
- **(b) Scellé.** Lecture par le gardien : gardée. Mais l'ouverture unique peut servir à plusieurs bots (A06), et le registre effacé permet une deuxième ouverture (A10). La période ne peut pas être choisie après l'ouverture ; elle peut l'être avant, à l'annonce. Une lecture directe des fichiers .npz ne laisserait pas de trace : non prouvé, je n'ai pas essayé.
- **(c) Compteur.** Oui, des essais échappent (A01, A08, A09, A10). La formule du rang est respectée, mais son entrée « variantes » est fausse.
- **(d) Interdits.** Oui aux deux : des martingales passent (A07), et une stratégie honnête est accusée (A02).
- **(e) Empreintes.** Non, il manque des fichiers importés (A11).
- **(f) Boucles.** Interdictions contournées par un simple mot (A15), premier champion perdant accepté (A16), annulation incomplète avec `--sans-branche` (A17).
- **(g) Livraison et verdict.** Oui, « livrable » et « VALIDÉ » ont été obtenus avec des pièces écrites à la main (A06, A12, A19).
- **(h) Pièges.** Voir A20.

## 4. Remarques

### A01 — BLOQUANT — outils/essais.py:93-100 — le nombre de variantes est perdu
Les variantes en attente repartent à zéro après n'importe quelle comparaison. Et les essais de genre « score » ne sont jamais comptés comme variantes. Le meilleur de 1000 essais est alors jugé comme s'il était seul.
Preuve [c2_variantes] : 1000 variantes de bruit pur (gain vrai nul), 12 répétitions.
```
direct    | bruit pur accepté « score au-delà du bruit » : 0/12   (variantes 1000)
sacrifice | 11/12 ; ex : variantes 1, rang 2, p 0.001, seuil 0.0083
score     | 12/12 ; ex : variantes 1, rang 1, p 0.001, seuil 0.025
```
« sacrifice » = un mauvais candidat est comparé d'abord. Ce n'est pas forcément une tricherie : présenter deux candidats du même banc suffit.
Correction : le nombre de variantes d'une comparaison = tous les essais de l'étape (variantes + scores distincts) depuis le dernier champion couronné, sans remise à zéro par une comparaison perdue.

### A02 — BLOQUANT — outils/interdits.py:127-140 — une IA qui mise plus quand elle est plus sûre est accusée de martingale
Le juge compare (taille suivante / taille du trade clôturé) après une perte et après un gain. Si les gros trades gagnent plus souvent, le trade perdu est plus souvent un petit : le rapport monte tout seul, sans aucun lien entre perte et taille suivante.
Preuve [i_interdits H1, h1] : tailles tirées au hasard, indépendantes du passé, gros trades × 2.
```
1200 trades ; gros 70 % / petits 45 % : 30/30 accusées
1200 trades ; gros 60 % / petits 45 % : 18/30 accusées
1200 trades ; gros 55 % / petits 45 % :  4/30 accusées
```
Cela rejette justement le bon usage du risque aux étapes 6 à 8. L'explication de la décision D049 est donc fausse dans ce cas.
Correction : comparer la taille suivante après perte et après gain, à taille du trade précédent égale (par classes de taille), et ajouter ce cas honnête aux pièges.

### A03 — BLOQUANT — outils/porte.py:137-171, 246-257 ; outils/reproduire.py:118-138 ; outils/stabilite.py ; outils/causalite.py — pièces crues sur parole ou sans lien avec le champion
La porte vérifie quatre champs, que n'importe qui peut écrire. Et même les vraies commandes signent l'empreinte d'un fichier qu'elles n'ont pas jugé.
Preuve [a_porte a0, a1, a3] et commande `outils/causalite.py` :
```
a0 porte 5, témoin/causalité/rejeu écrits à la main        -> franchie True
a1 stabilite.json réduit à 4 champs                        -> franchie True
   relance acceptée : cp tables/champion.parquet {sortie}  -> identique True
a3 stabilite.py avec des gains inventés, --champion = liste perdante
   STABLE, code 0 ; sha du champion noté : True ; score réel du champion -8.94
causalite.py --generateur gen_momentum --champion <liste d'une autre stratégie>
   CAUSAL, code 0, sha256_champion = celui de l'autre liste
```
Correction : la porte relance elle-même les juges (comme à l'étape 10). `stabilite.py` calcule les gains depuis la liste d'ordres du champion. `causalite.py` exige que le générateur redonne la liste du champion. `reproduire.py` refuse une commande qui lit ou copie le fichier attendu.

### A04 — BLOQUANT — outils/porte.py:77, 158-171, 270-288 — « limite atteinte » excuse un champion qui lit le futur
Seules les lignes 5 et 6 ne sont pas négociables. Les tours sans liste d'ordres comptent comme « tentatives ».
Preuve [a_porte a2] : causalité fausse, ni témoin, ni rejeu, ni stabilité, ni défi, un tour encore ouvert ; preuve citée : `docs/EMPREINTES.json`.
```
-> franchie True, tout_vrai False ; essais comptés : 2 pour 14 tours
```
Correction : rendre non négociables causalité, témoin, rejeu au tick et tour ouvert ; ne compter que les tours où un candidat a été jugé ; exiger le défi.

### A05 — BLOQUANT — outils/score.py:112-117 (utilisé par boucle.py --periodes) — on peut retirer les jours sans trade
Une liste trouée de journées est refusée, mais la même chose écrite en « liste de périodes d'un jour » est acceptée.
Preuve [c_essais c5] : bot qui traite un jour sur quatre.
```
période entière : score 1.62 (400 j) ; 100 périodes d'un jour : score 6.59 (100 j)
boucle, premier champion : code 0, score inscrit 6.59
```
Rien n'empêche non plus d'enlever les mauvaises journées de cette façon.
Correction : n'accepter plusieurs périodes que si elles viennent d'un découpage figé, chacune longue (par exemple 20 journées au moins) ; fixer la période de chaque étape dans un fichier figé.

### A06 — BLOQUANT — outils/scelle.py (ouvrir), outils/porte.py (étape 10), outils/verdict_final.py — plusieurs bots jugés pendant l'unique ouverture
Pendant l'état OUVERT, les lectures ne sont pas consignées et le verdict peut être recalculé sans limite. La liste d'ordres n'est pas liée au .ex5 annoncé.
Preuve [b_scelle b2, b4] :
```
ouverture avec l'empreinte « n importe quoi, aucun fichier » : acceptée
1000 lectures ; registre inchangé : True
verdicts successifs : NON VALIDÉ, NON VALIDÉ, NON VALIDÉ, VALIDÉ ; porte 10 franchie True ; ouvertures 1 ; essais 500 -> 500
```
Le « VALIDÉ » est obtenu avec des témoins écrits à la main et une « table du moteur » copiée de la table du testeur.
Correction : inscrire chaque verdict au registre, le premier est définitif ; exiger la porte 9 et le vrai .ex5 à l'ouverture ; consigner les lectures ; lire la liste d'ordres depuis le rapport MT5 gardé avec son empreinte.

### A07 — BLOQUANT — outils/interdits.py:55-60, 85, 121, 127, 162 — triches évidentes acceptées
Preuve [i_interdits], verdict du juge du score :
```
M1 martingale × 4, win rate 97 % (17 pertes, minimum 20)      OK  score +3.48
M2 martingale × 2, un trade-poussière gagnant après la perte  OK
M3 martingale en nombre d'ordres 1,2,4,8,16                   OK  (sans cout_spread_frac)
M4 taille doublée le lendemain d'un jour perdant              OK
S1 sl_final vide, ou colonne retirée                          OK
S2 pertes de 6 fois le stop, motif « gap » partout            OK
S3 les mêmes, spread déclaré de 10 points                     OK
S4 stop à 1 point pour un prix de 20 000                      OK  score +9.70
G1 12 moyennes à la baisse × 10 (2 % des ordres)              OK  score +2.53
```
Correction : rendre `sl_final`, `motif` et `cout_spread_frac` obligatoires et finis ; raisonner par exposition totale (ordres groupés) ; suivre la taille après une perte sur plusieurs trades et par journée ; compter les moyennes à la baisse en part du risque, avec un seuil absolu très bas ; contrôler les gaps avec les prix ; refuser un stop dont la perte dépasserait une part du capital ou qui n'est presque jamais touché ; sous 20 pertes, dire « indéterminé » et non OK.

### A08 — IMPORTANT — outils/boucle.py:210-213, 285-299 ; outils/comparer.py:85-102 — des essais ratés ne sont pas comptés
Preuve [c_essais c1, c4] :
```
10 tours RIEN DE MIEUX sans liste d'ordres : n_essais 0, n_tours 10
PANNE avec candidat : essais 0
candidat refusé, puis candidat trop proche (score rendu 0.696) : essais inscrits 0
```
Contraire à « ratés compris ». Le Deflated Sharpe est trop indulgent.
Correction : inscrire l'essai avant de juger ; chaque tour fermé compte au moins 1 ; exiger la liste d'ordres pour un échec aux étapes 2 à 8, ou une raison écrite.

### A09 — IMPORTANT — outils/scelle.py:155-170 — regards sur la zone de contrôle sous-comptés
Preuve [b_scelle b3] : 200 lectures le même jour avec le même motif : `1 regard, 200 lectures ; essais comptés 1`. Des dizaines de candidats différents peuvent être choisis sur cette zone pour le prix d'un essai.
Correction : ajouter l'empreinte du candidat à la clé du regard.

### A10 — IMPORTANT — outils/scelle.py:85-88 ; outils/essais.py ; outils/empreintes.py — un fichier effacé remet tout à neuf
Preuve [b_scelle b1, c_essais c3, a_porte e1] :
```
registre du scellé effacé : deuxième ouverture acceptée, ouvertures 1
journal des essais effacé : rang 6 -> 1
docs/EMPREINTES.json effacé puis « geler » : intacts True, regels 0
```
La porte ne voit une baisse du compteur que par rapport à une porte antérieure.
Correction : un fichier absent = refus, sauf création unique ; chaîner les lignes par empreinte ; comparer à l'historique git (les lignes déjà enregistrées doivent toujours être là).

### A11 — BLOQUANT — outils/empreintes.py:26-52 — du code dont dépendent les juges n'est pas gelé
Hors de JUGES et pourtant importés : labo/donnees/exness.py, alpari.py, telecharger_secondaire.py, labo/barres.py (par les pièges), labo/__init__.py. Le fichier labo/config/indices_fusion.json (lu par la porte 1) manque aussi. Un fichier ajouté dans outils/ peut remplacer un module standard.
Preuve [e_fermeture, a_porte e1, y_reste] :
```
exness.py remplacé, outils/__init__.py et outils/numba.py ajoutés : intacts True
outils/statistics.py ajouté : « CODE INTRUS EXECUTE » ; empreinte globale inchangée : True
labo/__init__.py modifié : NIVEAU_PRUDENT 0.5 au lieu de 0.025 ; empreinte globale inchangée
```
Correction : calculer la fermeture des imports et exiger qu'elle soit dans JUGES (un piège peut le vérifier) ; refuser tout .py inconnu dans outils/ et labo/ hors dossiers de recherche ; geler aussi les empreintes des données converties.

### A12 — IMPORTANT — outils/verifier_livraison.py:78-88 ; outils/porte.py:489-495 — portes écrites à la main, ou refermées, encore crues
Preuve [a_porte g1, y_reste] :
```
10 fichiers porte_N.json écrits à la main, fichiers du zip vides : tout_vrai True, verdict VALIDÉ
les mêmes portes rejouées : 1 à 8 False
porte 5 rejouée après retrait d'une pièce : codes 0 puis 1 ; porte_5.json : franchie = True ; livraison : True
```
Correction : la livraison relance `porte.evaluer(n)` ; une porte refermée réécrit son fichier ; vérifier le contenu du zip par empreinte.

### A13 — IMPORTANT — outils/porte.py:107-130 — champion posé à la main dans etat.json
Preuve [a_porte a4] : table, empreinte et score écrits dans etat.json avec le tour 999, qui n'existe pas : `franchie True`. Le compteur ne voit rien.
Correction : exiger le tour correspondant dans le journal, fermé « AMÉLIORÉ » avec la même empreinte, et refaire sa comparaison.

### A14 — IMPORTANT — outils/porte.py:382-410 — porte 9 sans aucune épreuve
Preuve [a_porte a6] : les 9 épreuves « à faire par le propriétaire », le code relu a une empreinte « une vieille version », le journal de compilation est un fichier quelconque : `porte 9 -> franchie True`.
Correction : `sha256_mq5_relu` = empreinte du .mq5 actuel ; lire « 0 errors, 0 warnings » dans le journal ; fermer la liste des épreuves qui peuvent être laissées au propriétaire.

### A15 — IMPORTANT — outils/boucle.py:112-125 — interdictions contournées par un mot
Preuve [c_essais f1] :
```
« orb 15 min » : code 4 ; « orb 15 min bis » : code 0 ; --changement x : code 0
« famille A » : code 4 ; « famille A2 » : code 0
20 PANNES de suite, même approche : 21e ouverture code 0
```
Correction : liste fermée de familles dans un fichier figé ; changement d'au moins 20 caractères ; comparer aussi l'empreinte des candidats ; compter les pannes répétées.

### A16 — IMPORTANT — outils/boucle.py:222-233 — premier champion perdant, ou sur des dates scellées, accepté « AMÉLIORÉ »
Preuve [z_reste, c_essais c6] : score -8.94 : code 0, couronné. Liste d'ordres fabriquée du 2026-06-01 au 2026-11-14 à l'étape 3 : code 0, registre sans aucune trace. Tout progrès suivant se mesure contre un champion très mauvais.
Correction : exiger un score positif (ou inscrire le champion comme simple point de départ, sans « AMÉLIORÉ ») ; refuser hors étape 10 toute période qui touche la zone scellée, et compter un regard si elle touche le contrôle.

### A17 — IMPORTANT — outils/boucle.py (cmd_fermer, --sans-branche) — un tour raté n'est pas annulé
Preuve [c_essais f2] : fichier passé de « v1 » à « v2 rate », tour fermé RIEN DE MIEUX : code 0, le fichier contient toujours « v2 rate ». Aucun avertissement. Avec branche, l'annulation marche (F13).
Non prouvé : fichiers ignorés par git (modèles, .npz, .parquet) non remis en état ; conflit de fusion laissant un journal « AMÉLIORÉ » sans champion.
Correction : sans branche, refuser de fermer un échec si l'arbre de travail a changé.

### A18 — IMPORTANT — outils/porte.py:142-150, 192-193, 302-357 — pièces de fond non contrôlées
Preuve [a_porte a5, a7] :
```
porte 2, 12 indices sur 14 « pas eu le temps de le mesurer » : franchie True
porte 8, challenger.json dit que le challenger GAGNE, fichiers exigés vides : franchie True
porte 1, verif_mt5.json = {"statut":"IDENTIQUE"} : ligne vraie ; 60 pièges au même nom « x » : ligne vraie
```
Correction : n'accepter « sans données » que pour les indices constatés sans données par qualite_donnees.json ; exiger `decision == "champion"` à l'étape 8 ; exiger pour « IDENTIQUE » les mêmes preuves que pour le rejeu ; exiger la liste exacte des noms de pièges.

### A19 — IMPORTANT — outils/verdict_final.py (lignes 2, 7 et 10 du verdict) — lignes gagnées par déclaration
Preuve [b_scelle b4, b5] : témoins écrits à la main avec `--sans-marche`, table du moteur copiée, aucune trace MT5 : VALIDÉ. Tous les réglages déclarés `_constantes` et aucun voisin : ligne 7 vraie, VALIDÉ. De plus, le mot « limite » n'existe pas dans verdict_final.py (grep vide), alors que le §2 dit « le verdict final en tient compte ».
Correction : refuser `_constantes` pour un réglage chiffré sans raison écrite ; lier les tirages des témoins à une graine et les refaire ; exiger le rapport MT5 et son empreinte ; afficher les étapes en « limite atteinte » dans le verdict.

### A20 — IMPORTANT — outils/tests_pieges.py:1429 et suivantes — pièges qui reposent sur des pièces écrites à la main, et pièges absents
G3 ouvre la porte avec des rapports de témoin, de causalité et de rejeu écrits par le piège lui-même : il prouve le trou A03, pas la sûreté. Le cas « bon » de G12 est un simple `cp`. G6 et G10 valident une épreuve sans aucune trace MT5. Le cas « bon » de F12 est un `ok: true` écrit à la main.
Preuve : [a_porte a0, b_scelle b4] et lecture.
Pièges à ajouter : bruit pur après un candidat sacrifié et après des scores (A01) ; taille selon la confiance (A02) ; futur excusé par la limite (A04) ; périodes trouées (A05) ; plusieurs bots pendant l'ouverture (A06) ; les neuf triches de A07 ; échecs comptés (A08) ; fichiers effacés (A10) ; fermeture des imports (A11) ; porte refermée (A12) ; champion sans tour (A13).

### A21 — MINEUR — outils/interdits.py:142-163 — un trade découpé en deux ordres simultanés est accusé de grille
Preuve [i_interdits H2, H2b] : sans `cout_spread_frac` 0/40 accusées, avec 40/40. Le deuxième ordre voit le premier « en perte » du spread.
Correction : ne pas compter comme moyenne à la baisse des ordres de même instant, même sens et même groupe (mais les additionner pour la martingale, voir M3).

### A22 — MINEUR — outils/verdict_final.py:379 — code de retour
Preuve [z_reste] : `VERDICT : NON VALIDÉ code 0`. La décision D046 dit que la commande rend 1.
Correction : `return 0 if res["verdict"] == "VALIDÉ" else 1`.

### A23 — MINEUR — outils/porte.py:370-373 — la porte 1 ne peut plus être repassée après l'ouverture du scellé
Elle exige « aucune ouverture », alors que la livraison exige que chaque porte porte l'empreinte des juges actuels (verifier_livraison.py:80). Un regel après l'étape 10 bloque donc la livraison pour toujours. Établi par lecture, non exécuté.
Correction : accepter l'ouverture si une porte 1 antérieure est enregistrée dans git.

## 5. Limites de cette relecture

- Beaucoup de trous demandent une pièce fausse écrite exprès. Ils comptent parce que ces juges doivent tenir même contre l'erreur ou la complaisance de celui qui cherche. A01, A02, A08, A09 et A21 arrivent sans aucune mauvaise intention.
- Non prouvé : pertes de lignes si deux sous-agents écrivent en même temps dans les journaux (aucun verrou vu dans le code).
- La suite complète des pièges n'a pas été relancée (consigne).
