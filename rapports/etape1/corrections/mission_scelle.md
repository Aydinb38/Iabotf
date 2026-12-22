# Mission « scelle » : gardien des données scellées, zone de contrôle, empreintes des juges

Espace de travail : `/tmp/claude-0/s/414212951476/scratchpad/wt/scelle` (branche `corr/scelle`). Ton nom : `scelle`.
Fichiers à toi : `outils/scelle.py`, `outils/empreintes.py`, `labo/donnees/acces.py` (seulement le gardien `_garde`, ses appels, et
`meta_mois`). Pièges : famille E (`pieges_scelle`) et famille K (`pieges_registres`, nouvelle : remplis la fonction déjà créée).
Rapport : `rapports/etape1/corrections/scelle.md`. Tu peux LIRE `outils/porte.py` et `outils/verdict_final.py` pour comprendre qui
t'appelle, sans les modifier (ils seront corrigés après, par un autre : écris précisément dans ton rapport ce qu'ils devront appeler).

Remarques à traiter :
1. **A06** (bloquant, partie gardien). Une seule ouverture, pour un seul robot et un seul verdict :
   - `ouvrir` exige que le fichier `mt5/ScalpIA.ex5` existe et que l'empreinte annoncée soit son SHA-256 ; il exige que la porte 9 soit
     franchie avec les juges actuels (appelle `outils.porte.evaluer(9)` par un import tardif ; dans tes pièges, remplace cet appel par un
     substitut) ; il refuse une période trop courte ou sans fin raisonnable (S20 : un jour, ou une fin en 2066).
   - pendant l'état OUVERT, chaque passage au gardien est consigné au registre (quand, motif, plage lue) ;
   - nouvelle fonction pour inscrire au registre l'empreinte de la liste d'ordres jugée et le verdict : la première inscription est
     définitive, une autre liste est refusée (le juge du verdict l'appellera).
2. **A09 = N106 = M09** : regards sur la zone de contrôle. Un regard = (étape, motif, empreinte du candidat) ; `regard_controle` accepte
   un troisième élément (l'empreinte) ; relire la même plage (même indice, même mois) sous la même clé compte un NOUVEAU regard ; chaque
   regard compte pour un essai (vérifie que `outils/essais.py` et `outils/boucle.py` lisent bien ce compte, sans les modifier). Le nombre
   de lectures reste inscrit. Le piège E4 consacrait l'ancien compte : réécris-le.
3. **A10** : un registre effacé ne remet rien à neuf. `geler` (empreintes) et `ouvrir` (scellé) refusent de créer un registre que git
   connaît déjà (présent dans l'historique de la branche courante) ; ajoute dans `outils/empreintes.py` une fonction réutilisable qui dit
   si un fichier de registre ou de journal est bien le PROLONGEMENT de sa version enregistrée dans git (HEAD) : journal `.jsonl` = les
   lignes de HEAD sont le début du fichier actuel ; registres `.json` = aucun compteur ne baisse, aucune entrée d'historique ne disparaît.
   La porte l'appellera pour le registre du scellé, le journal des essais, le journal des boucles et le registre des empreintes.
   Hors d'un dépôt git (bac à sable des pièges) : dis ce que la fonction répond et pourquoi.
4. **A11 = N105 = T207** (bloquant) : tout le code dont dépendent les juges est gelé. Ajoute à `JUGES` : `labo/donnees/exness.py`,
   `labo/donnees/alpari.py`, `labo/barres.py`, les `__init__.py` de `labo/` et `outils/` s'ils existent, `labo/config/indices_fusion.json`,
   `labo/mesures/niveau_prudent.py`, et tout autre module du projet importé par un juge (calcule la fermeture des imports par analyse du
   code source, fonction réutilisable ; un piège vérifie que la fermeture est dans `JUGES`). Ajoute les lecteurs de ticks et `labo/barres.py`
   aux groupes « moteur » et « moteur_ticks » selon ce qu'ils servent. `verifier` refuse tout fichier `.py` inconnu dans `outils/` et tout
   `.py` de `labo/` hors des dossiers de recherche (`labo/banc/`, `labo/mesures/` sauf le script ci-dessus, les téléchargeurs de
   `labo/donnees/` : fais la liste exacte et écris-la) — un fichier `outils/statistics.py` ou `outils/numba.py` ajouté doit être vu.
   Gèle aussi les données converties : `geler` écrit `docs/EMPREINTES_DONNEES.json` (SHA-256 et taille de chaque fichier de
   `donnees/s1`, `donnees/brut`, `donnees/scelle/s1`, `donnees/scelle/brut` : c'est un calcul sur des octets, pas une lecture de prix),
   et une fonction de vérification à deux vitesses (tailles seules ; empreintes complètes). Tes essais se font sur un petit dossier
   fabriqué (le dossier scellé n'est pas dans ton espace de travail).
5. **N109** : `acces.meta_mois` ne rend plus `prix_min` / `prix_max` (ni aucun champ de prix) pour un mois scellé verrouillé.
6. **S20** (reste mineur) : voir 1.
Chaque point a son piège (familles E ou K). Les pièges E et G1 existants doivent rester attrapés.
