# Contre-vérification des corrections du moteur : M12 à M22 et pièges P1 à P14

Relecteur : corr_moteur_b. Juges relus : empreinte `cdad61fa…` (la même que dans rapports/etape1/pieges.json).
Essais faits dans une copie, sur des données d'avant le 2025-12-01. Aucun fichier des juges n'a été modifié, ni MT5 ni Wine lancés.

## 1. En bref

- Les corrections M12 à M22 sont en place et je retrouve le bon comportement à l'essai. Une seule est partielle : M17 (jours spéciaux).
- Les 14 pièges demandés existent. Deux sont partiels : P10 (achat seulement, échelle non testée) et P12 (il ne voit pas le défaut d'origine si on le remet).
- Le moteur au tick et sa copie MQL5 suivent les mêmes règles. Les 26 règles changées sont toutes vues, avec les mêmes nombres que dans le rapport.
- Huit défauts nouveaux, dont trois importants : le rejeu au tick accepte des ordres pris courtier fermé (N201) ; il accepte un champion à deux positions rejoué à une seule (N202) ; la porte 1 accepte une pièce MT5 d'une ligne écrite à la main (N203).

## 2. Fichiers lus

docs/REGLES.md, docs/fiches/etape_01.md, docs/DECISIONS.md (D030 à D051), docs/A_FAIRE_PAR_MOI.md ; labo/moteur.py, moteur_ticks.py, marche.py, couts.py, etiquettes.py, horaires.py, calendrier.py, barres.py, donnees/acces.py, donnees/convertir.py et leurs réglages ; outils/verif_moteur.py, calibrer_moteur.py, rejouer_ticks.py, temps.py, score.py, interdits.py, porte.py, verif_mt5.py, mt5/VerifMoteur.mq5 ; rapports/etape1/verif_mt5.json. Lus en partie : outils/tests_pieges.py (familles C, D, H), outils/temoin.py, outils/verdict_final.py, labo/banc/calculs.py, rapports/etape1/verif_mt5_rejeu.json.

## 3. Verdicts

| Remarque | Verdict | Preuve | Reste à faire |
|---|---|---|---|
| M12 touche exacte | CORRIGEE | 1 500 prix × achat et vente × objectif et stop, dans le moteur rapide, le moteur au tick et l'échelle : 0 objectif à tort, tous les stops vus | Le piège C14 ne teste que l'achat et pas l'échelle (voir P10) |
| M13 valeurs par défaut | CORRIGEE | Sans `gliss`, `demi`, `n` ou `t_limite` : refus | `simuler_ticks` accepte encore des ordres sans `t_limite`, sans rien dire |
| M14 même seconde | CORRIGEE | Décision dans la seconde de sortie : non prise ; C13 rate si on remet `<=` | Rien |
| M15 échelle et arrêt de cotation | CORRIGEE | Achat et vente, silences de 10, 600 et 601 s, arrêt 1 ou 3 s après : moteur = échelle = -21,0 | Le piège C15 ne protège pas cette correction (voir P12) |
| M16 filtre des trous | CORRIGEE | verif_moteur.py passe par `marche.limites` ; décision 1 000 s avant un arrêt : refusée pour 3 600 s, 7 000 s avant : admise ; 39 rapports « _trous » et leur synthèse | L'ancien filtre faux reste dans outils/verif_mt5.py (N207) |
| M17 jours spéciaux | PARTIELLE | 9 jours spéciaux USTEC : `limites.fin` n'est jamais après la dernière cotation (vendredi saint 2021 : 9:14:55, officiel 13:00) | Le calendrier garde les mauvaises heures : le spread de bord (×3) reste mal placé ces jours-là. Aucun piège sur un jour férié. La fin vient d'un silence futur (N206) |
| M18 coûts | CORRIGEE | Heure de Sydney : 0 écart avec zoneinfo sur 52 704 instants de 2024. Minutes agitées USTEC : modèle ×1,22 à ×1,31 contre source ×1,12 à ×1,25 (2024-03) | En 2022-03 le modèle reste sous la source (×1,13 contre ×1,27 ; ×1,16 contre ×1,37). Aucun piège sur la séance AU ni sur l'agitation des coûts |
| M19 mois absents | CORRIGEE | 2019-05 à 2019-08 et 2018-01/02 : erreur qui nomme les mois | Aucun piège |
| M20 glissement de la seconde | CORRIGEE | Colonnes lisibles écrites en tête de marche.py ; D11 détecte la lecture de `gliss` et de `sec` | Rien |
| M21 ajout en gain | CORRIGEE | Perte au tick puis hausse : refusé ; gain au tick puis baisse : accepté ; achat et vente | C16 ne teste que l'achat |
| M22 agreger | CORRIGEE | Entrée vide : résultat vide ; 0, 7, 240 et 1 440 minutes : refus | Aucun piège |
| P1 | CORRIGEE | D3 | Rien |
| P2 | CORRIGEE | D10 | Rien |
| P3 | CORRIGEE | D11 | Rien |
| P4 | CORRIGEE | D12 : 20 variantes sur 20 | Rien |
| P5 | CORRIGEE | C10, relancé | Achat seulement (N205) |
| P6 | CORRIGEE | C11, relancé | Achat seulement (N205) |
| P7 | CORRIGEE | C12, relancé : 5 refus sur 5 | Ne couvre pas `simuler_ticks` |
| P8 | CORRIGEE | C13, relancé ; rate quand on remet la faute | Rien |
| P9 | CORRIGEE | D5 : arrêt 839 s après la décision, sortie forcée 779 s après | Ajouter un jour férié |
| P10 | PARTIELLE | C14 rate si la marge est retirée du moteur ; il reste vert si elle est retirée de l'échelle, ou si la vente est faussée | Ajouter la vente et l'échelle |
| P11 | CORRIGEE | E4 | Rien |
| P12 | PARTIELLE | Défaut d'origine remis dans l'échelle : -5,64 au lieu de -21,0, et C15 reste vert | Arrêt dès la seconde suivante, seconde à 50 ticks, achat et vente |
| P13 | CORRIGEE | D4 : 1 496 trades, aucune infraction | Deux semaines au lieu d'un mois : le verdict est « trop court », seul le motif « stop caché » est contrôlé |
| P14 | CORRIGEE | C16, relancé ; rate quand on remet la faute | Achat seulement |

La famille C a été relancée (17 sur 17). Pour D et E, je m'appuie sur le code lu et sur pieges.json, fait avec les mêmes juges.

## 4. Défauts nouveaux

**N201 — IMPORTANT — outils/rejouer_ticks.py l.214-215.** Si le fichier de décisions fournit `t_limite`, le juge ne la compare jamais à `marche.limites` et ne regarde pas si le courtier est ouvert. Essai : FR40, 2024-02 à 2024-04, 119 décisions toutes prises courtier fermé : « tient au tick », 10,18 pb/j, aucune raison de refus. (La liste est choisie en regardant le futur : elle montre le contrôle absent, pas un vrai gain.) Le score rend aussi OK, et ni score.py, ni interdits.py, ni porte.py ne regardent les horaires. Correction : recalculer les limites, refuser toute décision hors horaires ou `t_limite` plus tardive, et ajouter un piège.

**N202 — IMPORTANT — outils/rejouer_ticks.py l.203-222, outils/porte.py l.165-171.** Le nombre de positions du champion n'est pas contrôlé. Essai USTEC : un champion qui tient deux positions, rejoué avec le réglage par défaut (une), « tient » alors que 8 119 ordres sur 30 478 sont jetés (385,6 pb/j annoncés, 244,9 au tick). À l'inverse `--max-positions` est libre et la porte ne le lit pas. Correction : compter les positions simultanées de la liste rapide, refuser si le nombre dépasse le réglage, et faire vérifier ce réglage par la porte.

**N203 — IMPORTANT — outils/porte.py l.330 environ.** Un fichier verif_mt5.json réduit à `{"statut":"IDENTIQUE"}` valide la ligne MT5 et efface la mention « non vérifié ». Changer VerifMoteur.mq5 après coup ne change rien non plus : ni son empreinte ni celle du rapport ne sont contrôlées, et ces fichiers ne sont pas dans la liste des juges. La vraie pièce actuelle est honnête. Correction : exiger pour IDENTIQUE les nombres, le rapport et les empreintes ; vérifier celles du .mq5 et du rapport ; ajouter un piège.

**N204 — MINEUR — outils/rejouer_ticks.py l.130-160.** Un mois dont il manque une partie des ticks n'est pas signalé. Essai : ticks retirés du 24 à la fin de chaque mois : 4 433 ordres disparaissent en plus, `mois_sans_ticks` vide, « tient au tick ». Il faut une archive abîmée pour que cela arrive. Correction : comparer les ticks lus au total de la colonne `n` (3 337 131 contre 3 771 481 dans l'essai) et refuser s'il manque des ticks.

**N205 — MINEUR — outils/tests_pieges.py, famille C.** Le côté vente du moteur n'y est pas testé. Cinq fautes mises une par une dans la vente (objectif dès la touche, stop seulement si dépassé, stop sans glissement, saut payé au stop, sortie au temps non plafonnée) laissent la famille à 17 sur 17. Je n'ai pas pu le vérifier pour les autres familles (trop longues). Le code actuel est juste des deux côtés. Correction : jouer chaque piège en miroir.

**N206 — MINEUR — labo/marche.py (`limites`).** L'admission regarde le prochain silence de la source, que le robot ne connaîtra pas. Ordres de 30 minutes à ±10 spreads : écartés pour un arrêt imprévu, 0,1 à 0,6 % des décisions, mais leur résultat moyen est de -8,1 spreads (USTEC 2021), -4,3 (HK50 2024 et AUS200 2022) contre environ -1,5 pour les autres. Le pire cas (-848 spreads, 2021-03-02) est un trou de données de plus d'un jour. Le choix est écrit (D032), son effet favorable non. Correction : afficher dans le score le nombre de décisions écartées pour arrêt imprévu, et noter un scénario où elles sont jouées.

**N207 — MINEUR — outils/verif_mt5.py l.303-319 et l.660-680.** Le tirage dit « comme verif_moteur.py » ne l'est plus : il garde l'ancien filtre et tire 12 000 ordres contre 11 712 dans le rapport DE30 2025-10. Le recoupement rend alors « rien » sans le dire. La comparaison Python contre MQL5 n'est pas touchée. Correction : appeler la fonction de verif_moteur.py et écrire pourquoi un recoupement est impossible.

**N208 — MINEUR — outils/porte.py l.165-171.** La porte ne compare pas la période du rejeu à celle du champion. Même liste, trois périodes : 2,53, 2,66 et 1,63 pb/j, toutes « tient ». Correction : exiger la même période, le même indice, le scénario et le délai de référence.

## 5. Vérifié et trouvé correct

**Rejeu au tick.** Un mois sans ticks est un refus. Une liste qui ne vient pas des décisions est un refus (les listes prises courtier fermé, rejouées sans leur `t_limite` sur UK100, FR40 et DE30, sont refusées). Le demi-spread est bien aligné : sur 3,77 millions de ticks USTEC, aucune seconde ne manque dans S1. Le moteur rapide n'est pas plus favorable que le tick (-0,012 ± 0,005 spread sur 23 660 ordres). Le seuil de 50 % est large ; je n'ai pas prouvé qu'il laisse passer un champion sans valeur, car le score au tick doit aussi être positif.

**VerifMoteur.mq5 contre moteur_ticks.py.** Lecture règle par règle : décision, minute d'attente, distance minimale, délai, refus à l'arrivée, stop avant objectif, échéance, délai de sortie, fin des données, marge 1e-9 : aucune différence. Les prix sont écrits avec 17 chiffres et en hexadécimal 64 bits : la comparaison au bit près est possible. Limite : même auteur, donc une idée fausse commune ne se verrait pas.

**verif_mt5.py.** Six champs comparés sur tous les ordres. Les 26 règles changées, rejouées sur sept essais artificiels, donnent les mêmes nombres d'écarts que le rapport. Sept autres fautes de mon choix sont vues aussi (42 à 15 565 écarts). Les empreintes du .mq5, du .ex5, du moteur et du rapport correspondent. Le statut NON_VERIFIE_DANS_MT5 est honnête : quatre tentatives, la raison exacte et le travail laissé au propriétaire sont écrits.

## 6. Limites

Familles D et E non relancées en entier. Fautes remises dans la vente testées seulement avec la famille C. Rejeu essayé sur USTEC, UK100, FR40 et DE30, de 2024-02 à 2024-04. Aucun essai dans MT5.
