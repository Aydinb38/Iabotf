# Contre-vérification des corrections « statistiques » — remarques S12 à S23 et pièges (relecteur corr_stats_b)

Essais faits dans une copie du dépôt : `/tmp/claude-0/s/414212951476/scratchpad/relecture2/corr_stats_b/copie`. Scripts et sorties : dossier `/tmp/claude-0/s/414212951476/scratchpad/relecture2/corr_stats_b/essais`. Lancement : `cd <copie> && NUMBA_NUM_THREADS=1 python3 ../essais/<script>`. Aucune donnée de la zone de contrôle ni de la zone scellée n'a été lue : quand une date de ces zones apparaît, l'ordre est inventé. Pendant ma relecture, `outils/rejouer_ticks.py` et `outils/tests_pieges.py` (famille D) ont changé dans le vrai dépôt ; ces changements (rejeu mois par mois, pièges D26 et D27) ne touchent aucune conclusion ci-dessous.

## En bref

Les juges ne sont **pas prêts à être gelés**. Cinq points à traiter d'abord :

1. **T201 (bloquant)** : la correction du nombre de variantes disparaît dès la deuxième présentation d'un même banc. Avec un banc de 200 variantes de bruit, un faux progrès est accepté dans 41 à 50 % des étapes (promis : moins de 10 %).
2. **T202 (bloquant)** : pour un scalpeur à petits gains et rares grosses pertes, le test de Student par blocs est trop favorable : 20 à 45 % des étapes de bruit pur acceptent un faux progrès. Avec des journées liées : 12 à 16 %.
3. **T203 (bloquant)** : le témoin croit le fichier des décisions. En y ajoutant des décisions non exécutées, une stratégie sans talent bat le témoin dans 92 % des cas au lieu de 4 %.
4. **T204 (bloquant)** : la ligne 7 du verdict devient vraie sans aucun voisin si les réglages sont déclarés `_constantes`, écrits en texte, ou nommés avec « _ » devant.
5. **S14 n'est pas corrigée** : le juge du score note toujours des ordres datés dans la zone scellée verrouillée, sans refus ni trace.

## Fichiers lus

En entier : `outils/stats.py`, `score.py`, `comparer.py`, `essais.py`, `temoin.py`, `stabilite.py`, `verdict_final.py`, `scelle.py`, `boucle.py`, `interdits.py`, `labo/config/decoupage.json`, `labo/mesures/niveau_prudent.py`, `rapports/etape1/niveau_prudent.json`, `docs/REGLES.md`, `docs/fiches/etape_01.md`. En partie : `docs/DECISIONS.md` (D024 à D051), `outils/porte.py`, `outils/rejouer_ticks.py`, `outils/empreintes.py`, `labo/marche.py`, `outils/tests_pieges.py` (familles A, B, F, G, témoins de D), et du rapport `statistiques.md` : S12 à S23 et les sections 4 à 7.

## Remarques S12 à S23

| Remarque | Verdict | Preuve (essai) | Reste à faire |
|---|---|---|---|
| S12 borne basse | PARTIELLE | `a_borne.py`, 4000 séries par case, erreur de mesure 0,34 point. À 140 journées : 3,2 à 4,9 % dans la plupart des cas, mais 5,4 % (scalpeur 98 %), 5,5 % (scalpeur 98 % à journées liées), 6,1 % (liens de 0,5). À 60 journées, minimum accepté par le juge : 4,8 à 7,9 %. | Exiger plus de journées ou un niveau plus bas quand il y en a peu. Ajouter à la mesure un cas « pertes rares ET journées liées » et un cas à 60 journées. |
| S13 « AMÉLIORÉ » sur parole | PARTIELLE | Pièges F4, F6, F7, F11 relancés : 13/13 en famille F. Le fichier écrit à la main ne sert plus. Mais `d_faits.py` : champion d'étape 4 à +9,0 pb/j, puis « premier champion » d'étape 5 à −4,7 pb/j accepté (code 0). | Comparer le premier champion d'une étape à celui de l'étape précédente, au moins exiger un score non inférieur. |
| S14 dates scellées | NON_CORRIGEE | `d_faits.py` : ordres datés du 2026-06-08 au 2026-10-24, registre VERROUILLÉ → verdict OK, score 5,5 ; `comparer` → « candidat » ; 0 refus, 0 regard inscrits. Même chose en zone de contrôle. `score.py` et `comparer.py` n'appellent pas `scelle`. | Voir la correction du premier rapport. D041 cite S14 comme traitée, mais seul « hors période annoncée » l'est. Aucun piège. |
| S15 essais multiples | PARTIELLE | `comparer` applique Šidák et le rang ; le verdict calcule le DSR. Mais `i_suite.py` : la meilleure de N stratégies au hasard « bat le hasard » (deux témoins + score > 0) dans 0,7 % des cas pour N = 1, 7 % pour 20, 23 % pour 50, 36 % pour 100. Le DSR de `stabilite.py` est seulement affiché : aucune porte ne le lit. | Corriger `temoin.juger` du nombre d'essais, ou rendre le DSR obligatoire à la porte. Voir T201 et T202. |
| S16 score non fini | CORRIGEE | `p_valeur_temoin(NaN / None / infini)` = 1,0 ; `juger` avec croissance NaN, None ou texte → faux. Piège B9. | — |
| S17 heures locales | CORRIGEE | 755 journées déplacées par indice : 0 % d'heures locales différentes pour JP225, HK50, DE30, USTEC ; 0,8 % pour AUS200 (jours du changement d'heure). Pièges D15, D16. | — |
| S18 taille et réglages du témoin | PARTIELLE | `fraction` et `parametres_moteur` obligatoires, tailles vérifiées contre la table, commande qui écrit `temoin.json`. Mais seul le sens « ordre de la table → décision » est vérifié. | T203. |
| S19 sévérité du DSR | CORRIGEE | Recalcul : barre 0,0956 par jour, Sharpe minimal 0,237 par jour (3,8 par an). L'en-tête (0,096 ; 0,24 ; 3,8) est exact. Règle de variance écrite, piège B3. | Savoir qu'un vrai bot de Sharpe annuel 4 n'est validé que dans 57 % des cas (5 : 83 %, 6 : 96 %). |
| S20 frontières | CORRIGEE | Les deux secondes de part et d'autre de chaque frontière sont dans deux journées différentes. Période annoncée à l'ouverture. Regard de qualité noté au registre. Pièges E3, E5. | Mineur : `ouvrir` accepte une période d'un jour ou finissant en 2066 et brûle l'unique ouverture. |
| S21 trop peu de journées | CORRIGEE | 1, 2 et 4 journées → « pas au-delà du bruit » ; `comparer` refuse à 29 journées différentes. Piège G15. | Limite écrite dans l'en-tête : à 30 journées, retirer après coup les pertes des pires journées passe encore (p = 0,0001). Rien ne prouve que la table vient du hors échantillon. |
| S22 reculs | CORRIGEE | Taille × 2 → recul `perte_max` listé ; `boucle.py` exige une phrase écrite. D042, piège F10. | — |
| S23 entrées mal formées | PARTIELLE | Corrigés : NaN dans les journées, texte dans les prix, voisin en texte, clé « champion » absente, gain None. Restent : `sharpe` d'une série constante = 4,6e15 et DSR = 1,0 ; `sharpe_deflate(n_essais=None)` plante ; texte dans `sl_initial` ou `sl_final` → `score.calculer` plante ; réglage du champion en texte ou voisin qui n'est pas un dictionnaire → `stabilite` plante ; journal des essais abîmé → plantage ; registre abîmé (liste) → le verdict plante ; dossier d'épreuve sans `epreuve.json` → plantage ; `verdict_final.py` rend 0 pour NON VALIDÉ. | D046 affirme « la commande rend 1 pour NON VALIDÉ » : c'est faux (`main` finit par `return 0`). |

## Section 4 : les pièges demandés

| N° | Sujet | Verdict | Pièges actuels et ce qui manque |
|---|---|---|---|
| P1 | S01 valeurs absentes ou absurdes | PARTIELLE | A18, A19. Manque : colonne `frais_frac` absente → encore « OK » (frais comptés 0, sans message). |
| P2 | S02 taille | CORRIGEE | A21, A23 à A26. |
| P3 | S03 chaîne de bruit | PARTIELLE | B7, G16. B7 ne teste que du bruit normal et indépendant : il ne voit pas T202 (20 à 45 %). |
| P4 | S04 comptage | PARTIELLE | B2, F8, G4. Manque : essais d'un banc non inscrits (aucun fichier de `labo/` n'appelle `essais.noter`), journal abîmé. |
| P5 | S05 verdict | CORRIGEE | G6 à G10 (frais durs copiés, compteur vide, période autre que l'annonce, chiffres tout faits). |
| P6 | S06 journées | CORRIGEE | A15, A27 à A30, F11. Liste vide : REJET vérifié, sans piège. |
| P7 | S07 groupes | CORRIGEE | A14, A20, A21, A22. |
| P8 | S08 forfait | CORRIGEE | G15. |
| P9 | S09 voisins | PARTIELLE | G13, G14. Manque : tous les réglages déclarés `_constantes`, en texte ou en « _nom » (T204). |
| P10 | S10 stabilité | PARTIELLE | G13 (contrôle perdant, court, faible). Manquent : liste mélangée, contrôle sans dates, avantage éteint sur le dernier tiers (essai : « périodes ok = vrai » avec +0,7 et −4,4 pb/j sur les deux derniers blocs ; mélangée : vrai aussi). |
| P11 | S11 toujours acheteur | CORRIGEE | D17. |
| P12 | S12 borne basse | CORRIGEE | B4 (400 journées liées, limite 5 %), B5 (140 journées, pertes rares, limite 5,6 %). Le cumul des deux défauts n'est pas testé. |
| P13 | S13 comparaison à la main | CORRIGEE | F4, F6, F7, F11 : aucun fichier de comparaison n'est plus lu. |
| P14 | S14 dates des zones | NON_CORRIGEE | Aucun piège ; le défaut est là. E1 et E4 ne testent que la lecture des données. |
| P15 | S15 meilleure de 50 | PARTIELLE | B7, B8 (`p_sidak` appelée), B1 (DSR). Manque : la meilleure de 50 stratégies au hasard face aux témoins (23 % de réussite). |
| P16 | S16, S18 témoin | CORRIGEE | B9, D18, D19. |
| P17 | S21 peu de journées | CORRIGEE | G15 (20 journées). |
| P18 | S23 entrées tordues | PARTIELLE | A18, B9, B10, G9, G13. Non couverts : les plantages listés en S23. |

## Défauts nouveaux

**T201 — BLOQUANT — `outils/essais.py`, `enregistrer_comparaison`.** Le nombre de variantes est remis à zéro après chaque comparaison. On mesure 200 variantes, on présente la meilleure (Šidák sur 200), puis la deuxième : elle est jugée comme si elle était seule. `e_nouveaux.py`, journal réel, 200 étapes, au plus 10 présentations, un seul des deux tests du comparateur (risque promis 5 %) :
```
V=50  n=300 : 7.5 %   V=50  n=1250 : 9.0 %
V=200 n=300 : 41.5 %  V=200 n=1250 : 49.5 %   variantes comptees : {1: 200, 2: 1, 3: 1, ...}
```
De bout en bout avec `comparer.comparer` et des listes d'ordres (`i_suite.py`) : 7 étapes sur 25 couronnent une variante de bruit, par exemple au rang 2 avec `variantes_du_candidat: 1`, p = 0,0037 sous le seuil 0,0083. Autre trou : 20 listes notées par `outils/score.py` ne comptent pas comme variantes (`variantes: 1`).
*Correction* : compter toutes les variantes inscrites dans l'étape, sans remise à zéro, listes notées (`genre = score`) comprises. Démonstration : si la r-ième meilleure passe son seuil, la meilleure passait déjà le premier seuil, plus large ; le risque du banc reste donc sous le premier seuil. Piège : un banc de 200 variantes de bruit, 10 présentations.

**T202 — BLOQUANT — `outils/stats.py`, `p_student_par_blocs` et `comparaison_appariee`.** Le Student n'est exact que pour des écarts normaux et indépendants. Quand les pertes sont rares et grosses, un échantillon où il en manque a une moyenne haute et un écart-type trop petit. Étapes de 20 tours × 8 variantes de bruit, règle complète, meilleure moyenne présentée (`b_chaine.py` 1000 étapes, `b2.py` 400 étapes) ; premier nombre : niveau 0,10, second : un seul test du comparateur, niveau 0,05 :
```
                        n=60          n=150         n=300
normale              8.2 /  3.7    8.5 /  4.5    8.4 /  4.8
journees liees 0,3  16.1 /  9.3   14.4 /  8.2   13.1 /  6.2     (n=1250 : 12.0 / 6.7)
liees 0,3 + Student3 12.2 / 6.2   12.8 /  7.3   11.3 /  5.4     (n=1250 : 10.0 / 6.0)
scalpeur 90 % 20/j  14.0 /  8.0   12.5 /  7.0   12.8 /  8.2
scalpeur 95 %  5/j  37.5 / 27.5   25.2 / 16.0   20.2 / 10.8
scalpeur 98 % 10/j  45.2 / 33.8   30.2 / 21.8   20.8 / 12.8
```
La phrase « reste sous 10 % quel que soit le nombre de tours » (en-tête, D039) est donc fausse pour le type de bot visé.
*Correction essayée* (`j_fin.py`) : blocs deux fois plus longs et correction d'asymétrie de Hall, T + aT²/3 + a²T³/27 + a/(6m), où T = moyenne / écart-type des m blocs et a = asymétrie des journées × racine(m/n). Résultat au niveau 0,10, 600 étapes : normale 8,5 à 10,0 % ; liées 10,7 à 11,5 % ; scalpeurs 0,3 à 7,8 %. Avec des blocs trois fois plus longs : 7,2 à 10,7 % et 1,0 à 6,0 %. Blocs plus longs seuls : insuffisant (encore 14 à 18 % à blocs × 3 pour les scalpeurs). La puissance de ce remède n'a pas été mesurée. Piège : B7 avec un scalpeur à 98 % et des journées liées.

**T203 — BLOQUANT — `outils/temoin.py`, `tirer`.** Une décision du fichier `.npz` qui n'a donné aucun ordre dans la table est quand même rejouée par le témoin, qui paie donc des spreads que la stratégie n'a pas payés. `f_temoin.py` : stratégie au hasard, 5 ordres par jour, 24 marchés, 50 tirages, témoin « jour et sens » ; on ajoute 22 décisions par jour non exécutées :
```
part p<0,04 : decisions exactes 0.042 | fichier gonfle 0.917 ; mediane p 0.578 -> 0.020
```
Une erreur honnête (donner les décisions avant le filtre « une position à la fois ») a le même effet. La porte ne compare pas `sha256_decisions` de `temoin.json` avec celui de `rejeu_ticks.json`, et le verdict final n'a aucun contrôle.
*Correction* : dans `temoin.py`, rejouer les décisions et exiger la liste d'ordres de la stratégie (`rejouer_ticks.meme_liste` le fait déjà) ; exiger la même empreinte des décisions dans les deux rapports. Piège : fichier gonflé → erreur.

**T204 — BLOQUANT — `outils/stabilite.py`, `reglages_chiffres` ; `outils/verdict_final.py`, ligne 7.** `e_nouveaux.py`, épreuve sans aucun voisin, avec une phrase `sans_voisin` :
```
{'tp':10,'sl':10}                              -> NON VALIDÉ [7]
{'tp':10,'sl':10,'_constantes':['tp','sl']}    -> VALIDÉ []
{'tp':'10','sl':'10'}                          -> VALIDÉ []
{'_tp':10,'_sl':10}                            -> VALIDÉ []
```
C'est une ligne vraie sur simple déclaration, à la porte comme au verdict.
*Correction* : liste fermée de noms admis comme constantes (graine, version) figée dans le juge ; un texte qui se lit comme un nombre et une clé « _ » contenant un nombre comptent comme réglages.

**T205 — IMPORTANT — `outils/verdict_final.py`, ligne 2 ; `outils/porte.py`, étape 10.** Un `temoins.json` écrit à la main (200 fois −1,0) avant le verdict, avec `--sans-marche`, donne p = 0,005 et VALIDÉ (`e_nouveaux.py`). Le cas « honnête » du piège G10 est lui-même construit ainsi : témoins fabriqués, `avec_marche=False`, porte franchie.
*Correction* : le verdict enregistré doit porter « témoins tirés maintenant » ; écrire au registre, pendant l'ouverture et par le juge, l'empreinte de `temoins.json` et celle du marché ; la porte refuse un verdict d'origine « relus ».

**T206 — IMPORTANT — `labo/banc/`, `outils/essais.py`.** L'en-tête d'`essais.py` et D040 disent que chaque banc inscrit ses essais. `grep -rn "noter(" labo` ne trouve aucun appel : `labo/banc/etape2.py` garde ses comptes dans son propre rapport (`res["essais"]`). Le compteur, donc Šidák et le DSR, ignore ces essais. Rien ne le détecte.
*Correction* : appeler `essais.noter` dans les bancs ; inscrire les essais déjà faits à l'étape 2 ; la porte refuse si la somme des `essais` des rapports dépasse le compteur.

**T207 — MINEUR — `labo/mesures/niveau_prudent.py`, `rapports/etape1/niveau_prudent.json`.** La porte 1 lit ce rapport, mais le script n'est pas dans `JUGES` et le rapport ne porte pas l'empreinte de `stats.py`. Le pire cas (4,95 % pour un maximum de 5 %) est retenu alors que l'erreur de mesure est de 0,28 point, contrairement à l'en-tête (« marge d'échantillonnage comprise »).
*Correction* : ajouter le script à `JUGES`, écrire l'empreinte de `stats.py`, retenir le niveau dont le taux + 2 erreurs de mesure reste sous 5 %.

## Réponses aux quatre questions

- **(i) Borne basse à 2,5 %.** Sous 5 % à 300 journées dans tous les cas essayés (3,3 à 4,5 %). À 140 journées, autour de 5 % dans les cas durs (jusqu'à 6,1 %). À 60 journées, non (jusqu'à 7,9 %, et 10,0 % dans `j_fin.py` pour « 98 % + liées », 2500 séries). À 60 journées et au niveau 1,5 %, on trouve 2,4 à 5,0 %, sauf ce dernier cas (7,6 %).
- **(ii) Comparaisons.** Bruit normal : 8,2 à 8,5 %, conforme. Journées liées et scalpeurs : non conforme (T202). Plusieurs présentations d'un banc : non conforme (T201). Puissance, sur 300 journées et pour un écart de Sharpe annuel 4 : 99 % au rang 1 sans variantes, 88 % au rang 1 avec 8 variantes, 66 % au rang 5, 48 % au rang 20. Sur 1250 journées, au rang 1 sans variantes : 54 % pour un écart de 1, 98 % pour un écart de 2. Au rang 20 avec 8 variantes, par le calcul seulement : environ 50 % pour 1,9. Le test ne rend donc pas tout progrès impossible, mais il devient lent.
- **(iii) Deflated Sharpe.** La formule concorde avec la simulation : 0,1237 contre 0,1229 ± 0,0011 (200 essais, 500 journées) ; 0,0956 contre 0,0944 ± 0,0011 (2000 essais, 1300 journées). Le meilleur de 200 stratégies sans valeur passe dans 0 à 1 % des cas. L'exemple de l'en-tête est exact.
- **(iv) Lignes vraies par défaut.** Pièces vides ou absentes → NON VALIDÉ. Le rang (+1) et le seuil sont justes : avec 200 tirages, au plus un témoin peut faire aussi bien. Deux lignes peuvent toutefois devenir vraies sur déclaration : la ligne 7 (T204) et la ligne 2 (T205).

## Vérifié et trouvé correct

- La somme des seuils k(k+1) vaut bien le niveau annoncé ; `p_sidak` est juste ; le comparateur partage 5 % + 5 % entre score et départage.
- Tirages du bootstrap identiques d'un lancement à l'autre ; série vide, à une journée ou non finie traitée.
- Table vide → score 0 (jamais positif) ; moins de deux journées → REJET ; période invalide → REJET.
- Pièges relancés dans la copie : famille F, 13/13 ; famille B, B1 à B6 attrapés. B7 à B10 non relancés jusqu'au bout (limite de temps, machine partagée).

## Limites

- T202 suppose des écarts candidat − champion ayant la forme d'un scalpeur ; un écart réel peut être moins asymétrique. Non mesuré sur de vraies stratégies.
- T203 : 24 marchés seulement et 50 tirages au lieu de 200, un seul des deux témoins ; l'écart (4 % contre 92 %) dépasse de loin l'erreur de mesure.
- Les essais S15 tirent les témoins dans la même loi que la stratégie, sans passer par le moteur.
