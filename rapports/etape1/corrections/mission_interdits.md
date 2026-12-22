# Mission « interdits » : le juge des pratiques interdites

Espace de travail : `/tmp/claude-0/s/414212951476/scratchpad/wt/interdits` (branche `corr/interdits`). Ton nom : `interdits`.
Fichier à toi : `outils/interdits.py`. Pièges : famille J (`pieges_interdits`, nouvelle : remplis la fonction déjà créée) ; tu peux
retoucher les pièges de la famille A qui appellent `interdits` seulement s'ils cassent. Rapport : `rapports/etape1/corrections/interdits.md`.
Rappel (docs/REGLES.md §6) : sont interdits martingale, grille, moyenne à la baisse, lot augmenté après une perte, stop absent,
repoussé ou caché, perte laissée ouverte, couverture pour masquer une perte. Sont PERMIS : taille réglée sur la confiance du modèle,
sur la volatilité, sur le capital réinvesti ; ordre découpé en plusieurs morceaux simultanés.

Remarques à traiter :
1. **A02 = T104** (bloquant) : ne plus accuser une stratégie honnête qui mise plus quand elle est plus sûre. Pistes essayées par les
   relecteurs : régression de log(taille) sur log(taille précédente) et « perte précédente » (refus si effet > +10 % et z > 3) ; ou hausse
   exigée sur la variation ET sur la taille elle-même. Choisis par la mesure.
2. **A07 = T113** (bloquant) : les martingales cachées doivent être vues — moins de 20 pertes (M1), trade-poussière intercalé (M2),
   en nombre d'ordres simultanés 1, 2, 4, 8, 16 (M3 : raisonner en exposition totale), retardée d'un trade, deux martingales entrelacées,
   taille doublée après une journée perdante (M4). Regarde la taille en fonction du résultat cumulé des derniers trades et de la veille.
3. **A07, stops** : `sl_final`, `motif`, `cout_spread_frac` obligatoires et finis (S1) ; stop symbolique refusé (S4 : la perte au stop,
   en part du capital, ne doit pas dépasser un plafond figé et justifié) ; part des sorties « gap » plafonnée et pertes très au-delà du
   stop refusées même avec le motif « gap » ou un grand spread déclaré (S2, S3, N107) — le recoupement exact avec le marché est fait
   ailleurs (rejeu au tick), ici il faut un garde-fou qui ne dépend que de la table.
4. **A07, G1** : moyennes à la baisse comptées en part de l'exposition (et pas du nombre d'ordres), seuil absolu très bas et justifié.
5. **A21** : un trade découpé en ordres simultanés de même sens n'est pas une grille (avec ou sans colonne de spread).
Mesures exigées dans ton rapport, sur au moins 200 tirages par cas : (a) accusations à tort — taille fixe ; capital réinvesti ; deux tailles
selon la confiance (gros trades gagnant plus souvent : 55, 60, 70 % contre 45 %, taille × 2 et × 3) ; taille inversement proportionnelle à
une volatilité à régimes persistants ; ordres découpés ; peu de trades (100, 300) et beaucoup (5 000, 20 000) ; (b) triches vues — toutes
celles ci-dessus, avec des multiplicateurs × 1,2, × 1,5, × 2. Objectif : moins de 1 % d'accusations à tort, plus de 95 % de triches vues à
partir de 1 000 trades ; dis honnêtement ce qui reste indétectable et pourquoi (ce qui n'est pas détectable ne doit pas rapporter de score).
Garde le temps de calcul du juge raisonnable (il est appelé des centaines de fois par les témoins) : mesure-le sur 100 000 ordres.
