# Corrections des juges après la relecture finale — consignes communes

Projet ScalpIA : un laboratoire de recherche (Python) pour un robot de scalping sur indice (MetaTrader 5). Les « juges » sont
les scripts de `outils/` et de `labo/` listés dans `outils/empreintes.py` ; ils notent les stratégies et gardent les portes
entre les étapes. Ils seront gelés (empreintes SHA-256) à la fin de l'étape 1. Une relecture indépendante a trouvé des défauts ;
ta mission est d'en corriger un groupe. Les rapports de relecture sont dans `rapports/etape1/relecture/` :
`machine.md`, `machine_contre_verification.md`, `moteur_corrections_1.md`, `moteur_corrections_2.md`,
`statistiques_corrections_1.md`, `statistiques_corrections_2.md` (et les deux premiers rapports `statistiques.md`, `moteur.md`).
Les règles du projet sont dans `docs/REGLES.md` ; les décisions déjà prises dans `docs/DECISIONS.md`.

## Où tu travailles
- Uniquement dans TON espace de travail git (le dossier donné dans ta mission, sur sa branche `corr/...`). N'écris jamais dans
  `/home/user/Iabotf` ni dans l'espace d'un autre correcteur. `donnees/` y est un dossier de liens vers les vraies données : lecture seule.
- Tu modifies seulement : les fichiers nommés dans ta mission, la ou les familles de pièges qui te sont attribuées dans
  `outils/tests_pieges.py` (et les fabriques communes seulement si c'est indispensable, sans changer leur comportement pour les autres),
  et ton rapport. Aucun autre fichier. Si une correction demande de toucher un fichier hors de ta liste, ne le fais pas :
  écris-le dans ton rapport (rubrique « à faire ailleurs »).
- Scripts d'essai jetables : dans `/tmp/claude-0/s/414212951476/scratchpad/corrections/essais/<ton nom>/`, jamais dans le dépôt.

## Interdits (ce ne sont pas des questions)
- Ne lis, ne modifie, n'exécute rien dans `MQL5/`, `tools/`, `results/`, ni `README.md` ni le `.gitignore` de la racine : ils appartiennent
  à un autre robot (IABot_EURUSD).
- Ne lis aucune donnée de la zone scellée (à partir du 2026-06-01) ni de la zone de contrôle (2025-12-01 à 2026-06-01) : quand un essai
  porte sur ces dates, fabrique la liste d'ordres. Ne contourne jamais le gardien (`outils/scelle.py`, `labo/donnees/acces.py`).
- Pas de réseau, pas d'installation de paquets, pas de MT5 ni de Wine, pas de processus laissé en arrière-plan.
- N'affaiblis aucun piège existant. Si un piège consacrait le comportement fautif, réécris-le et dis-le dans ton rapport.

## Méthode
1. Lis d'abord en entier : ce fichier, ta mission, les remarques citées dans les rapports de relecture, puis les fichiers à corriger.
2. Pour chaque remarque : reproduis le défaut par un essai, corrige au plus simple, puis ajoute au moins un piège dans
   `outils/tests_pieges.py` qui RATE sur l'ancien code et est ATTRAPÉ sur le nouveau (dis dans ton rapport comment tu l'as vérifié).
   Un piège appelle les vrais juges ; il ne s'appuie pas sur une pièce écrite à la main quand le juge peut la produire.
3. Tout seuil nouveau doit être justifié par une mesure (simulation courte) : taux d'accusations à tort sur des stratégies honnêtes,
   taux de triches vues. Écris la mesure dans ton rapport. Aucun réglage « au jugé ».
4. Un juge ne doit ni accuser une stratégie honnête, ni laisser passer une triche, ni planter sur une entrée mal formée (il refuse avec
   une raison claire). En cas de doute, le juge refuse : se tromper par prudence est permis, l'inverse non.
5. Garde les interfaces publiques (noms de fonctions, d'options, de champs des rapports) sauf si la correction l'exige ; liste chaque
   changement d'interface dans ton rapport (les autres juges et les bancs en dépendent).
6. Lance les familles de pièges concernées : `TMPDIR=/tmp/claude-0/s/414212951476/scratchpad/tmp NUMBA_NUM_THREADS=1 python3 outils/tests_pieges.py <LETTRES>`
   (avec des lettres, aucun rapport n'est écrit). Ne lance JAMAIS la batterie sans lettre. Tout doit être ATTRAPÉ avant de finir.
   La machine est partagée (4 cœurs) : un seul calcul lourd à la fois, `NUMBA_NUM_THREADS=1`.
7. Style : le code, les commentaires et les messages sont en français simple, comme l'existant ; pas de dépendance nouvelle ;
   fonctions courtes ; pas de refonte hors sujet.
8. Enregistre dans git, sur ta branche seulement (`git add` des fichiers modifiés, jamais `git add -A`) : un ou plusieurs commits au
   message français clair. Termine chaque message de commit par ces deux lignes exactement :
   `Co-Authored-By: Claude Fable 5.2 <noreply@anthropic.com>` puis `Claude-Session: https://claude.ai/code/session_014Uj53JvnD2vk5TNiHXTSvd`.
   N'écris aucun nom de modèle ailleurs. Ne pousse rien (`git push` interdit), ne change pas de branche.
9. Écris ton rapport `rapports/etape1/corrections/<ton nom>.md` (et enregistre-le dans git) : pour chaque remarque — statut
   (corrigée / corrigée en partie / écartée avec la raison), ce qui a changé (fichier, fonction), le ou les pièges, la mesure ;
   puis « changements d'interface », « à faire ailleurs », « décisions à noter dans docs/DECISIONS.md » (une phrase chacune).

## Décisions de conception déjà prises (à respecter)
- Le score officiel, sa formule et le niveau prudent (2,5 %) ne changent pas.
- Une liste d'ordres (« table ») est le format d'échange : colonnes de `outils/score.py`. Les tables du projet viennent du moteur
  (`labo/moteur.py`, `vers_table`) ; un juge doit pourtant tenir face à une table fabriquée.
- Les données de marché se lisent par `labo.marche.charger(symbole, debut, fin, ...)`. Le marché d'un instant ne dépend pas de la
  période demandée (ancrage mensuel) : un calcul peut donc se faire mois par mois, avec un résultat identique à un calcul d'un seul
  tenant — voir `outils/rejouer_ticks.rejouer_par_mois` et les pièges D26 et D27. Cinq ans d'un indice ne tiennent pas en mémoire d'un
  seul bloc (environ 6 Go) : tout juge qui lit le marché d'un champion doit travailler mois par mois.
- La règle d'admission des ordres (`labo.marche.limites`) est en cours de correction par le chef de projet (remarques N104, N206) :
  n'y touche pas, utilise-la telle quelle par son interface (`fin`, `t_limite`, `admis(duree)`).
- `outils/rejouer_ticks.py`, `labo/marche.py`, `labo/moteur*.py`, `labo/etiquettes.py`, `outils/verif_*.py`, `outils/calibrer_moteur.py`
  et `outils/porte.py`, `outils/verifier_livraison.py`, `outils/verdict_final.py` ne sont PAS à toi (sauf mention contraire dans ta mission) :
  les portes seront corrigées après, quand vos corrections seront réunies.
