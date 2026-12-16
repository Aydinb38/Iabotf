# Contre-vérifications du moteur de recherche (Nasdaq 100)

Scripts écrits par les relecteurs pendant la revue indépendante (15-16/12/2026), versés ici pour que chacun puisse
les rejouer. Ils **ne modifient rien dans le dépôt** : aucun essai n'est inscrit au journal (`journal=False`
partout), et les caches et sorties vont dans un dossier temporaire (`$NAS100_VERIF_TMP`, à défaut
`<dossier temporaire>/nas100_verif`). Ils **ne lisent jamais la période de réserve** : les lectures sont bornées au
2025-06-30.

Le résultat attendu de chaque script est indiqué ci-dessous ; le compte rendu complet est dans
`docs/nas100/REVUE.md`.

```bash
cd tools/nas100/verif
export NAS100_VERIF_TMP=/chemin/vers/un/dossier/temporaire     # facultatif
python3 compare_grid.py        # ≈ 3 min (construit d'abord un cache de séances de ≈ 70 Mo)
python3 t10_ref.py             # ≈ 15 s
python3 t16_fuzz.py            # ≈ 5 s
python3 t07b_perturb.py        # ≈ 5 min
python3 t08_okb.py ; python3 t12_despike.py ; python3 t17_prolongement.py
python3 t09_wf_causal.py       # ≈ 1 min
python3 t20_check_past.py
```

## 1. Réimplémentation indépendante

| Fichier | Rôle | Résultat attendu |
|---|---|---|
| `reimpl.py` | La règle réécrite en Python pur, lente et lisible, d'après `docs/nas100/SPEC.md` seulement (aucun module du dépôt importé, `engine.py` non lu au moment de l'écriture). Les choix faits là où la spécification était muette sont listés en tête du fichier (A1 à A8). | — |
| `compare.py` | Comparaison trade par trade (date, minute d'entrée, sens, prix d'entrée et de sortie à 0,02 point près, minute et motif de sortie). | — |
| `compare_grid.py` | Les 108 combinaisons de la grille sur 2011-01 → 2025-06, moteur contre réimplémentation. | 146 309 trades des deux côtés, 146 221 identiques, 0 trade présent d'un seul côté, 88 différents (prix de sortie d'un stop, 0,10 à 0,56 point, cinq dates de janvier-février 2013 où la distance du stop était inférieure à l'écart achat/vente). |

## 2. Second simulateur de référence et données synthétiques

| Fichier | Rôle | Résultat attendu |
|---|---|---|
| `refsim.py` | Second simulateur, écrit par un autre relecteur à partir de la spécification (seul emprunt au dépôt : le calendrier par règles). | — |
| `t10_ref.py` | Six combinaisons sur les données réelles, moteur contre `refsim`. | 9 432 trades appariés sur 9 432, aucun trade d'un seul côté, écart de prix maximal de l'ordre de 10⁻¹¹ point. |
| `t16_fuzz.py` | Données synthétiques violentes (sauts, bougies manquantes, écarts variables). | 2 005 trades appariés sur 2 005, aucun désaccord. |

## 3. Fuites du futur

| Fichier | Rôle | Résultat attendu |
|---|---|---|
| `t07b_perturb.py` | Perturbation : tout ce qui suit un instant donné est remplacé par du bruit, supprimé ou tronqué, puis on compare ce qui précède. 720 coupures, 9 configurations. | Aucun trade ni aucune décision antérieurs à la coupure ne changent, à deux exceptions connues et sans effet : l'écart achat/vente des minutes **non cotées** (rempli par la médiane de la minute sur tout l'échantillon), et la décision d'entrée prise sur la dernière bougie avant la coupure quand la bougie d'exécution est supprimée (le moteur exige que la bougie d'exécution soit cotée). |
| `t08_okb.py` | Effet de la condition « bougie d'exécution cotée ». | 6 cas de 2011 à 2025-06 ; marche avant identique avec ou sans la condition (762 trades, facteur de profit 1,3286) ; 0 trade modifié sur 146 309. |
| `t12_despike.py` | Effet du nettoyage des pointes de cotation (qui regarde la bougie suivante). | 18 bougies reconstruites, dont une en séance ; marche avant identique ; 0 trade modifié sur 146 309. |
| `t17_prolongement.py` | Effet du remplissage des écarts par la médiane, et d'un historique plus court. | Cellules de séance remplies sur 5 jours seulement ; il faudrait 1 948 jours supplémentaires pour déplacer une médiane de séance ; trades antérieurs à 2024 identiques pour les 108 combinaisons que l'historique s'arrête fin 2023 ou mi-2025 (130 085 trades). |
| `t09_wf_causal.py` | Causalité de la marche avant : la sélection de chaque fenêtre est refaite sur des données coupées au début de la fenêtre de test. | 25 fenêtres identiques ; 2 700 séries d'apprentissage comparées, 0 différente ; compte recalculé identique à `wf.money`. |
| `t20_check_past.py` | Le contrôle de procédure de `holdout.py` (`check_past`) appliqué aux 25 fenêtres connues, données verrouillées. | Passe ; le témoin d'ouverture de la réserve est absent. |

## Limites

- Ces scripts contrôlent **le moteur de recherche** (la simulation), pas la rentabilité future de la règle.
- Ils ont été écrits par des relecteurs automatiques dont la session a été interrompue avant le rapport final ;
  l'auteur du projet les a rejoués lui-même et a vérifié les chiffres ci-dessus sur leurs sorties. Ce n'est donc
  pas une revue entièrement indépendante (voir `docs/nas100/REVUE.md`).
- Le robot MQL5 est contrôlé séparément : 31 scénarios dans l'émulateur (`emu_scenarios.py`) et équivalence trade
  par trade avec le moteur (`compare_emu.py`).
