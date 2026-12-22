# Mission « portes » (vague 2) : les portes, le verdict final et la vérification de livraison

Espace de travail : `/tmp/claude-0/s/414212951476/scratchpad/wt/portes` (branche `corr/portes`), créé APRÈS la réunion des corrections
de la vague 1 (compteur, boucles, interdits, scellé, pièces, moteur). Ton nom : `portes`.
Fichiers à toi : `outils/porte.py`, `outils/verifier_livraison.py`, `outils/verdict_final.py`, et dans `outils/tests_pieges.py` la
famille G (`pieges_portes`) plus les pièges des autres familles qui reposent encore sur des pièces écrites à la main (A20).
Rapport : `rapports/etape1/corrections/portes.md`.

Lis d'abord, en entier : `rapports/etape1/corrections/CONSIGNES.md`, puis les six rapports de la vague 1
(`rapports/etape1/corrections/{compteur,boucles,interdits,scelle,pieces,moteur}.md`) — surtout leurs rubriques « changements
d'interface » et « à faire ailleurs » : tout ce qui y concerne les portes, le verdict ou la livraison fait partie de ta mission
(dresse-en la liste au début de ton rapport, avec le sort de chaque point). Puis les remarques d'origine dans
`rapports/etape1/relecture/` (machine.md A03-A23, machine_contre_verification.md N02 et N04, moteur_corrections_2.md N202, N203, N208,
statistiques_corrections_1.md T105, T107, T110, T112, statistiques_corrections_2.md T204, T205, T206 et la ligne S15/S23 du tableau).

## Principe (décision du chef de projet, à appliquer) : la porte ne croit plus les pièces, elle relance les juges

1. **Manifeste du champion** : `rapports/etape<N>/champion.json`, écrit par le script de l'étape (pas par la porte). Il dit où sont :
   la liste d'ordres du champion et son empreinte, le fichier des décisions (pour le témoin), l'indice, la période exacte, le scénario
   du moteur (délai, positions simultanées, réglages), la commande ou le générateur qui refabrique la liste (causalité,
   reproductibilité), les réglages chiffrés et leurs voisins (listes d'ordres des voisins), le commit git. Définis ce schéma dans
   l'en-tête de `porte.py` (c'est le contrat que les étapes 2 à 8 suivront) et refuse un manifeste incomplet avec une raison claire.
2. **Lien avec la machine à boucles (A13)** : l'empreinte de la liste du manifeste doit être celle du dernier tour couronné de
   l'étape dans le journal des boucles (tour fermé « AMÉLIORÉ » ou « POINT DE DÉPART », même empreinte, identifiant du tour dans
   `etat.json`) ; la porte REFAIT la comparaison de ce tour à partir des copies de tables gardées par la boucle (voir le rapport
   « boucles ») et recalcule le score du champion avec le juge du score. Un champion posé à la main dans `etat.json` est refusé.
3. **Juges relancés par la porte (A03, A18, T105, T110, N202, N208)** : pour les étapes 2 à 8, la porte appelle elle-même les
   fonctions des juges sur le champion du manifeste — témoin au hasard (tirages refaits, graine fixée par l'empreinte du champion),
   causalité (le générateur doit redonner la liste du champion), rejeu au tick (même indice, même période, même scénario, mêmes
   positions simultanées que le champion), stabilité (gains recalculés depuis les listes d'ordres), reproductibilité (relance de
   la commande ; une commande qui lit ou copie le fichier attendu est refusée), interdits. Les rapports JSON de ces juges restent
   sur le disque pour le lecteur, mais une ligne de la porte n'est vraie que par le résultat de SA relance ; si un rapport présent
   contredit la relance, la ligne est fausse et le dit. Utilise les fonctions déjà corrigées par la vague 1 (ne recopie pas leur
   logique). Si une fonction manque pour appeler un juge sans passer par sa ligne de commande, note-le dans « à faire ailleurs »
   et appelle la commande en sous-processus.
4. **Chaîne des portes (N04)** : pour n > 1, ligne non négociable « porte n − 1 franchie avec les juges actuels » : la porte n − 1
   est réévaluée en mode « liens » (tout ce qui se lit dans les journaux et les fichiers + score recalculé du champion gardé + son
   fichier `porte_<n-1>.json` identique à celui enregistré dans git au commit qu'il cite), sans relancer les juges lourds.
5. **Livraison (A12)** : `verifier_livraison.py` relance `porte.evaluer(n)` — en entier pour les portes 1, 8, 9 et 10 (elles jugent le
   laboratoire et le robot livré), en mode « liens » pour 2 à 7 (leurs champions vivent dans des commits anciens : la relance
   complète de leurs générateurs demanderait le code de l'époque ; la porte 8 rejuge de toute façon le robot complet). L'affichage
   dit pour chaque ligne si elle a été relancée ou vérifiée par lien. Une porte qui se referme réécrit son fichier
   (`franchie: false`). Le contenu du zip est vérifié fichier par fichier, par empreinte (un fichier vide ou différent : refus).
6. **Durée** : la porte complète peut durer longtemps sur de vraies données (c'est voulu) ; les pièges, eux, tournent sur de petits
   marchés fabriqués et doivent rester rapides (famille G entière en moins de 10 minutes).

## Remarques à traiter (chacune avec son piège en famille G, qui rate sur l'ancien code)

1. **A03, A18, T105, T110, N203** : voir le principe. Pour la porte 1 : `verif_mt5.json` réduit à `{"statut":"IDENTIQUE"}` ne vaut
   rien — exiger pour « IDENTIQUE » les mêmes preuves que pour le rejeu (empreintes de `VerifMoteur.mq5`, du rapport du testeur, de
   la table comparée, nombre de trades comparés, empreintes des juges) ; exiger la liste EXACTE des noms de pièges (celle que
   `tests_pieges.py` déclare, lue par import), tous attrapés, rapport lié aux juges actuels ; porte 2 : « sans données » accepté
   seulement pour les indices que `rapports/etape1/qualite_donnees.json` constate sans données ; porte 8 : `decision == "champion"`
   exigée dans `challenger.json`, et fichiers exigés non vides.
2. **A04** : « limite atteinte » ne peut excuser ni la causalité, ni le témoin, ni le rejeu au tick, ni un tour encore ouvert, ni
   l'absence de défi, ni la reproductibilité, ni les juges intacts, ni la porte précédente. Seuls les tours où un candidat a été
   jugé (décision du juge inscrite) comptent comme tentatives.
3. **A06 (partie portes et verdict), T205** : chaque verdict calculé pendant l'ouverture du scellé est inscrit au registre par le juge ;
   le premier est définitif (un deuxième calcul rend le premier). L'ouverture exige la porte 9 franchie et l'empreinte du vrai
   `.ex5`. La liste d'ordres jugée vient du rapport du testeur MT5 gardé avec son empreinte. Le verdict enregistré porte « témoins
   tirés maintenant » (tirages refaits par le juge, graine liée au champion) ; un verdict fait avec `--sans-marche` ou des témoins
   « relus » ne peut pas être enregistré ni franchir la porte 10. (Lis dans le rapport « scellé » ce que le gardien offre déjà.)
4. **A13** : voir le principe 2.
5. **A14** : porte 9 — `sha256_mq5_relu` doit être l'empreinte du `.mq5` actuel ; le journal de compilation doit contenir
   « 0 errors, 0 warnings » pour CE fichier ; la liste des épreuves qui peuvent rester « à faire par le propriétaire » est fermée
   (uniquement celles qui exigent son compte : écris-la), les autres doivent avoir leur preuve.
6. **A19, T204, T107** : verdict final — ligne 2 : témoins refaits (voir 3) ; ligne 4 (frais durcis) : vérifier sur les ordres
   communs que le rendement baisse d'à peu près le surcoût de spread annoncé (prix identiques et colonne multipliée = refus), et
   refuser un voisin dont l'empreinte est celle du champion ; ligne 7 (voisins) : un réglage chiffré ne peut pas être déclaré
   `_constantes`, écrit en texte ou nommé avec « _ » devant pour échapper aux voisins, sauf raison écrite (≥ 40 caractères) listée
   dans le verdict ; ligne 10 : rapport MT5 et son empreinte exigés. Les étapes passées en « limite atteinte » sont affichées dans
   le verdict (§2 : « le verdict final en tient compte ») : écris la règle (proposée : chaque étape en limite atteinte est citée en
   tête de `VERDICT.md` ; le verdict reste celui des dix lignes).
7. **A22 = T112** : `verdict_final.py` rend 0 seulement pour « VALIDÉ ».
8. **A23** : la porte 1 peut être repassée après l'ouverture du scellé si une porte 1 antérieure à l'ouverture est enregistrée dans git.
9. **N02 (partie porte)** : la ligne « Plateau » est fausse si l'un des derniers tours porte une décision du juge favorable au
   candidat alors que le tour est fermé autrement (`progres_refuse_par_le_chercheur`), et un « POINT DE DÉPART » ne compte pas
   comme tour de plateau.
10. **T206 (partie porte)** : la porte refuse si la somme des essais annoncés par les rapports de l'étape dépasse ce que le compteur
    a enregistré pour cette étape, et si un tour fermé de l'étape n'a aucun essai inscrit.
11. **S15 (partie porte)** : la ligne « Juges intacts » (ou une ligne propre) applique au champion la correction du nombre d'essais
    de l'étape, telle que le rapport « compteur » la fournit (probabilité corrigée / Sharpe dégonflé avec le nombre d'essais lu
    dans le compteur, jamais déclaré) ; le verdict final lit le nombre d'essais dans le compteur.
12. **S23** : aucune entrée mal formée (JSON tronqué, champ en texte, NaN, liste vide, fichier absent) ne fait planter une porte,
    le verdict ou la livraison : la ligne est fausse avec sa raison, et le code de retour est 1.
13. **A20** : réécris G3, G6, G10, G12 (et tout piège dont le cas « bon » est fabriqué à la main) pour que le cas honnête passe par
    les vraies commandes des juges sur un petit marché fabriqué ; ajoute les pièges manquants de ta partie : futur excusé par la
    limite (A04), plusieurs verdicts pendant l'ouverture (A06), porte refermée (A12), champion sans tour (A13), porte sans la
    précédente (N04), plateau fabriqué (N02), pièces MT5 d'une ligne (N203), période ou positions du rejeu différentes (N202, N208),
    `_constantes` (T204), témoins relus (T205), essais non inscrits (T206).

## Limites

- Tu ne modifies pas les juges de la vague 1 (score, stats, comparer, essais, boucle, interdits, scellé, empreintes, témoin,
  causalité, stabilité, reproduire, rejeu) : si l'un d'eux doit offrir une fonction de plus, écris-le dans « à faire ailleurs »
  avec la signature souhaitée, et contourne en appelant sa commande.
- La porte 1 doit pouvoir être évaluée aujourd'hui sur le vrai dépôt : lance `python3 outils/porte.py 1` à la fin (sans rien
  enregistrer : dans ton espace, les pièces de l'étape 1 sont anciennes) et donne dans ton rapport la liste des lignes fausses et
  ce qu'il faudra régénérer pour qu'elle passe (c'est le chef de projet qui régénère les pièces et gèle les juges).
- Mémoire : la famille G est lourde — toujours derrière le verrou commun, une seule fois à la fois.
