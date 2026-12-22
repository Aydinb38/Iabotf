# Mission « moteur » : rejeu au tick, vérifications du moteur, calibrage, pièges du moteur

Espace de travail : `/tmp/claude-0/s/414212951476/scratchpad/wt/moteur` (branche `corr/moteur`). Ton nom : `moteur`.
Fichiers à toi : `outils/rejouer_ticks.py`, `outils/verif_moteur.py`, `outils/calibrer_moteur.py`, `outils/verif_mt5.py`,
`labo/moteur_ticks.py` (point 9 seulement) ; `labo/horaires.py`, `labo/calendrier.py`, `labo/couts.py` seulement si le point 11 le prouve
nécessaire. Pièges : famille C (`pieges_moteur`) ; dans la famille D, les pièges D20 à D27 s'ils cassent, et tes nouveaux pièges
numérotés à partir de D29 (ajoute-les à la fin de `pieges_hasard_et_futur`, après D27/D28). Rapport : `rapports/etape1/corrections/moteur.md`.
Rapports de relecture à lire : `moteur_corrections_1.md` (N104, N107, N108) et `moteur_corrections_2.md` (tableau des verdicts, N201 à N208).

## Ce qui vient de changer (à connaître avant de commencer)
Le chef de projet a corrigé N104/N206 dans `labo/marche.py` : la fin utilisable d'une décision (`marche.limites`) ne lit plus les
silences futurs de la source. Elle vaut min(fin de la fenêtre officielle du courtier, fin HABITUELLE de cotation de la source) ;
l'horaire habituel d'une journée est connu la veille (`marche["hab_jour"]`, `marche["hab_fin"]`, fonction `_habitudes`, réglages
`habitudes` de `labo/config/moteur.json`). Conséquence : un ordre admis peut rencontrer un silence imprévu ; il le traverse et il est
soldé aux prix de la reprise (les moteurs et l'échelle le faisaient déjà, c'était le mode `--avec-trous`). `marche.traverse_silence`
compte ces ordres ; `marche.fin_cotation` existe encore mais lit le futur : information seulement. Pièges D5, D26, D28.

## Remarques à traiter
1. **N201** — `rejouer_ticks` recalcule lui-même `marche.limites` pour toutes les décisions (mois par mois) : une décision prise courtier
   fermé ou hors de l'horaire habituel (non admise pour sa durée), ou une `t_limite` fournie plus tardive que la limite recalculée, est un
   refus avec la raison (jamais un plantage) ; la `t_limite` utilisée est toujours la limite recalculée. Piège : décisions prises courtier fermé.
2. **N202** — le rejeu compte le nombre maximal de positions ouvertes en même temps dans la liste d'ordres du champion (un ordre découpé
   en morceaux de même groupe compte pour une position) ; refus si ce nombre dépasse `max_positions` ; le rapport écrit le réglage
   et le nombre observé. Piège : champion à deux positions rejoué avec une.
3. **N204** — un mois dont il manque des ticks est un refus : compare les ticks relus au total de la colonne `n` du marché sur la même
   plage (mesure d'abord, sur deux indices et deux mois, si l'égalité est exacte ; sinon justifie la tolérance). Piège : ticks retirés.
4. **N107** — `meme_liste` compare aussi `motif` et `cout_spread_frac` (liste falsifiée par l'une des deux colonnes : refus). Piège.
5. **N208 / N206** — le rapport du rejeu porte tout ce que la porte devra comparer au champion : indice, période exacte, scénario, délai,
   `max_positions`, empreintes des décisions et de la liste d'ordres ; et le nombre d'ordres qui ont traversé un silence imprévu avec
   leur résultat moyen (en spreads), pour le moteur rapide et pour le tick.
6. **Blocs mensuels** — `rejouer_par_mois` : si un ordre d'un bloc est encore ouvert à la fin du marché du bloc (silence plus long que
   la suite de `JOURS_DE_SUITE` jours) et que la période continue, le bloc est rejoué avec une suite plus longue, jusqu'à résolution ou fin
   de période. Piège : avec une suite volontairement trop courte, le résultat reste identique au rejeu d'un seul tenant.
7. **N108** — calibrage : ajoute le critère par indice (moyenne de ses mois ≤ +0,02 spread par ordre ; justifie le seuil par les moteurs
   truqués du relecteur : spread sous-payé de 4 %, 1 % des stops effacés) et le profil « objectif serré, stop large » (scalpeur à fort
   taux de réussite). Les ordres qui traversent un silence imprévu font maintenant partie du cas normal : le calibrage et
   `verif_moteur.py` les comparent par défaut (l'ancien mode `--avec-trous` devient la règle ; garde une option pour les isoler).
   NE LANCE PAS le calibrage complet (40 minutes, le chef de projet le fera) : essaie sur un indice et un mois, derrière le verrou.
8. **N207** — `verif_mt5.py` : le tirage « comme verif_moteur.py » appelle vraiment la fonction de `verif_moteur.py` ; quand un
   recoupement est impossible, le rapport dit pourquoi. Aucun lancement de MT5 ni de Wine (le chef de projet relancera la pièce).
9. **M13 (reste)** — `moteur_ticks.simuler_ticks` refuse des ordres sans `t_limite`, sauf `sans_limite=True` (comme le moteur rapide). Piège.
10. **N205, P10, P12, P14** — famille C : chaque piège est joué aussi en miroir (vente) ; C14 teste aussi l'échelle et la vente ; C15 teste
    l'arrêt dès la seconde suivante, une seconde à 50 ticks, achat et vente (le défaut d'origine remis dans l'échelle doit le faire rater) ;
    C16 en vente. Prouve-le par mutation dans une copie jetable : les cinq fautes de N205 mises une à une dans la vente du moteur
    (objectif dès la touche, stop seulement si dépassé, stop sans glissement, saut payé au stop, sortie au temps non plafonnée) doivent
    chacune faire rater au moins un piège ; écris le tableau dans ton rapport.
11. **M17, P9** — jours spéciaux. Avec la nouvelle règle, un arrêt anticipé que le calendrier du courtier ne connaît pas (vendredi saint
    2021 : la source s'arrête à 9:14:55 à New York, l'heure officielle dit 13:00) piège les ordres ouverts juste avant : c'est voulu
    (prudent). Ajoute un piège sur un vrai jour de ce genre : l'ordre est admis, traverse l'arrêt, la perte ou le gain de la reprise est
    compté, et le rejeu au tick donne le même ordre. Mesure ensuite si le « bord de spread » (spread élargi près des bords de fenêtre)
    est mal placé ces jours-là et ce que cela change en spreads par ordre sur l'année ; corrige si l'effet est favorable au robot,
    sinon écris la limite dans ton rapport.
12. **M18, M19, M22** — ils n'ont aucun piège : ajoutes-en un pour chacun (heure de Sydney du modèle de coûts contre `zoneinfo` ; mois
    absent : erreur qui nomme le mois ; `barres.agreger` : entrée vide et durées refusées).
Chaque correction a son piège, qui rate sur l'ancien code. Les familles C et D doivent rester entièrement attrapées (derrière le verrou).
