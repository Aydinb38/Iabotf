# Cycle 3 - resume genere par outils/exp_c2.py

N (essais pour le DSR) = 187 ; selection : None

| Variante | Periode | Trades | Reussite % | PF | Esp. R | t | Gain moyen R | Perte moyenne R | DD (R) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| C9 | P_ancien | 1916 | 58.3 | 1.519 | 0.0523 | 6.68 | 0.263 | -0.242 | 4.9 |
| C9 | P_nouveau | 847 | 50.9 | 1.086 | 0.0101 | 0.89 | 0.25 | -0.238 | 13.5 |
| C9 | P_oos | 1443 | 51.3 | 1.171 | 0.0208 | 2.21 | 0.278 | -0.25 | 11.1 |
| C9 | P_complet | 4206 | 54.4 | 1.297 | 0.033 | 6.18 | 0.265 | -0.244 | 15.4 |
| C10 | P_ancien | 3833 | 55.6 | 1.366 | 0.0399 | 6.97 | 0.268 | -0.245 | 8.7 |
| C10 | P_nouveau | 1696 | 52.4 | 1.124 | 0.0149 | 1.75 | 0.258 | -0.252 | 18.5 |
| C10 | P_oos | 2887 | 51.7 | 1.118 | 0.015 | 2.25 | 0.274 | -0.263 | 16.9 |
| C10 | P_complet | 8416 | 53.6 | 1.224 | 0.0263 | 6.81 | 0.268 | -0.253 | 22.1 |

## Portes (P_oos)

- C9 : 1_trades OK, 2_pf ECHEC, 3_t OK, 4_dsr ECHEC, 5_wfe OK, 6_fenetres OK, 7_dd_mc OK, 8_couts_x1.5 ECHEC, 9_voisinage OK, 10_pas_d_alarme OK, 11_complet_positif OK
- C10 : 1_trades OK, 2_pf ECHEC, 3_t OK, 4_dsr ECHEC, 5_wfe OK, 6_fenetres OK, 7_dd_mc OK, 8_couts_x1.5 ECHEC, 9_voisinage OK, 10_pas_d_alarme OK, 11_complet_positif OK

## Reproduction (rendement brut de la fenetre, pb, sens EURUSD)

- P_ancien : S -2.287 (KMW -1.5, n 1916) ; L 1.378 (KMW 0.96, n 1917)
- P_nouveau : S -0.894 (KMW None, n 847) ; L 0.989 (KMW 1.04, n 849)
- P_oos : S -1.052 (KMW None, n 1443) ; L 0.687 (KMW None, n 1444)

## Livraison si echec (N = 187)

- C6 : n 1444 ; PF 1.188 ; t 2.5291 ; DSR 0.4142 ; MC DD p95 6.466%
- C7 : n 1444 ; PF 1.0671 ; t 0.9706 ; DSR 0.0381 ; MC DD p95 9.965%
- C8 : n 2888 ; PF 1.1252 ; t 2.4686 ; DSR 0.3913 ; MC DD p95 9.403%
- C9 : n 1443 ; PF 1.167 ; t 2.2104 ; DSR 0.2961 ; MC DD p95 7.125%
- C10 : n 2887 ; PF 1.1156 ; t 2.2522 ; DSR 0.3113 ; MC DD p95 10.015%
- candidat livre : C6 (docs/prereg_cycle2.json) - NON VALIDE
