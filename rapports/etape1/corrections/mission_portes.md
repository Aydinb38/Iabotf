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

## Compléments relevés pendant la vague 1 (font partie de ta mission ; les rapports des correcteurs donnent le détail)

Rapports à lire en plus des six premiers : `silence.md` et `bis.md` s'ils sont présents dans `rapports/etape1/corrections/`.

**Gardien du scellé (`scelle.md`)**
- `verdict_final.py` inscrit son verdict par `scelle.inscrire_verdict(empreinte_table, verdict)` (le premier est définitif,
  `scelle.VerdictRefuse` sinon) et rappelle d'enregistrer le registre dans git ; la porte 10 et `verifier_livraison.py` comparent
  le verdict inscrit à la liste d'ordres gardée, au verdict recalculé et à l'empreinte du `.ex5`, et exigent que le registre du
  scellé soit identique à sa dernière version enregistrée (`empreintes.tete_git`).
- Toutes les portes : ligne non négociable « registres et journaux prolongent leurs versions de git » (`empreintes.prolonge_git`
  sur le registre du scellé, le journal des boucles et le journal des essais), et `empreintes.verifier_donnees` (tailles seules
  aux portes 2 à 9, complet aux portes 1, 10 et 11). La porte vide elle-même les caches (`empreintes.vider_caches`, refus si
  `caches_truques`).
- `verif_mt5.json` : la porte 1 vérifie l'empreinte des programmes de `outils/mt5/` lancés par le juge ; tu peux modifier
  `outils/verif_mt5.py` pour qu'il les écrive dans son rapport (rien d'autre dans ce fichier).
- Décision du chef de projet : le verdict final est lié à la première liste d'ordres inscrite. Un passage MT5 refait plus tard
  par le propriétaire n'est jamais un nouveau verdict : il relève de la surveillance (`outils/analyser_demo.py`).

**Compteur et boucles (`compteur.md`, `boucles.md`)**
- Distinguer le score mesuré du score officiel après un départage (`score_officiel`, `score_mesure`) ; la porte recalcule le score
  du champion et le compare à `score_mesure` du tour couronné.
- Porte 1 : exiger dans `niveau_prudent.json` le niveau des séries courtes, le champ `pire_scenario_plus_deux_erreurs` et
  l'empreinte de `outils/stats.py` ; ajouter `labo/mesures/niveau_prudent.py`, `labo/mesures/stop_cache.py` et
  `labo/mesures/horaire_habituel.py` aux fichiers dont l'empreinte est gelée (tu peux modifier `outils/empreintes.py` pour cela
  seulement : liste `JUGES`), puisque leurs rapports décident de réglages des juges.
- Correction du nombre d'essais (S15) : `essais.nombre_variantes(etape)` ; le témoin reçoit `n_variantes` au moins égal au compteur.
- Plateau : faux si un tour depuis le dernier progrès porte `progres_refuse_par_le_chercheur` ; ne compte ni les tours
  `sans_candidat`/hors de portée ni le « POINT DE DÉPART ». Champion : tour du journal de même empreinte, comparaison refaite avec
  les copies (`boucle._fichier_couronne`, `rapports/boucles/champions/`). Défi daté après le dernier « AMÉLIORÉ » ou « POINT DE
  DÉPART ». Familles comptées avec `boucle.meme_nom`. Étape commencée avant que la précédente soit franchie : refus (dernier cas
  de N03). `boucle.lire_journal` et `boucle.lire_etat` lèvent `ValueError` sur un fichier abîmé : la porte l'attrape et refuse.
- Après la réunion des branches, G15 et G16 doivent être relancés (ils passent par `comparer` et `couronner`).

**Moteur (`moteur.md`)**
- `calibrage_moteur_trous.json` n'existe plus : retirer cette pièce. Le rapport de calibrage est en version 5 (`indice`,
  `tolerance_indice_en_spreads`, `derive_en_spreads`, `tolerance_derive_en_spreads`) ; `verif_moteur` écrit le suffixe
  `_silences` au lieu de `_trous`.
- Rejeu au tick : la porte compare au manifeste du champion l'indice, la période, le scénario, le délai, le nombre de positions
  et les empreintes (`sha256_decisions`, `sha256_champion`) du rapport, et relit `decisions_non_admises`, `limites_trop_tardives`,
  `positions_simultanees_observees`, `mois_ticks_manquants`, `silences_imprevus_traverses`.

**Pièces (`pieces.md`)**
- La porte relance `temoin.juger_fichiers`, `causalite.juger_fichiers` et `stabilite.juger_fichiers(noter_regard=False)` avec les
  entrées écrites dans leurs rapports et exige le même verdict ; même `sha256_decisions` dans le témoin, la causalité et le rejeu ;
  période du champion partout (stabilité comprise) ; `n_coupes` ≥ 50 ; `n_variantes` ≥ compteur de l'étape ;
  `controle.regard_inscrit` vrai ; liste de contrôle et listes des voisins parmi les fichiers relancés par `reproduire.py`.
- `verdict_final.py` : exiger `tirages_du_juge` (fin de T205), supprimer ou borner `--sans-marche`, adopter le format des bornes
  de `stabilite` (`{nom: {cote, raison}}`), traiter les frais durs (reste de T107).

**Fichiers en plus dans ta liste** : `outils/verif_mt5.py` et `outils/empreintes.py`, pour les deux retouches dites ci-dessus
seulement. Tout le reste des juges de la vague 1 reste hors de ta liste.

## Compléments après la réunion de « pièces » et le rapport « silence » (font partie de ta mission)

Lis d'abord `rapports/etape1/corrections/pieces.md` (section « Après la contre-vérification ») et `silence.md` : ils disent
ce que leurs juges exigent maintenant de la porte.

- **Levier par indice (décision D065).** `score.levier_du_compte(indice)` rend 20 pour les neuf grands indices et 10 pour
  HK50, NETH25, CA60, E35 et CHINAH (champ `levier_retenu` de `labo/config/indices_fusion.json`). La fiche du champion
  nomme son indice ; la porte, le verdict final et la vérification de livraison relancent `score.calculer` avec
  `levier_max=score.levier_du_compte(indice)`. Piège G : un champion d'un petit indice dont l'exposition dépasse 10 fois le
  capital est refusé, le même sur un grand indice passe.
- **Stabilité.** `stabilite.juger` exige maintenant `symbole` et `decisions_controle` (.npz) dans son entrée : la fiche du
  champion les donne. La porte inscrit le regard une seule fois, puis relance avec `noter_regard=False` ; elle exige
  `regard_inscrit`, `memes_ordres_que_ses_decisions`, et lance aussi la causalité sur la zone de contrôle pour exiger
  `sha256_decisions` = `sha256_decisions_controle` (c'est ce qui prouve que la liste de contrôle vient du bot).
- **Voisins et liste de contrôle.** La fiche du champion donne la commande qui refait chaque liste de voisin et la liste de
  contrôle ; la porte les fait relancer par `outils/reproduire.py` (un voisin recopié et à peine retouché ne se voit que là).
- **Reproductibilité.** Pendant une relance, `reproduire.py` déplace le dossier `.git` et le coffre : la porte appelle
  toujours la remise en place (même après une erreur), refuse de commencer si une relance précédente n'a pas tout remis, et
  ne lance rien d'autre dans le projet pendant ce temps.
- **Silences.** La porte compare le nombre d'ordres marqués `silence` dans la liste du champion au champ
  `silences_imprevus_traverses.moteur_rapide.ordres` du rapport de rejeu au tick. `outils/verdict_final.py` : la liste du
  testeur MT5 doit porter la colonne `silence` calculée à partir des cotations du testeur (sinon un arrêt de la source
  ferait refuser la liste finale) ; dis dans ton rapport ce que l'export de l'EA devra écrire pour cela (étape 9).
- **Même décisions partout.** La même `sha256_decisions` dans le témoin, la causalité et le rejeu au tick ; `n_variantes`
  au moins égal au compteur (`essais.nombre_variantes`) ; `tirages_du_juge` exigé par `outils/verdict_final.py` ; bornes
  des réglages au format `{cote, raison}`.

- **Restes sans propriétaire et doutes relevés au contrôle des 119 remarques** (fichier complet :
  `/tmp/claude-0/s/414212951476/scratchpad/edition/relecture_etat_0228a7e.json`, une entrée par remarque avec `reste` et `doute`) :
  - A18 (reste) : la porte 1 accepte un `qualite_donnees.json` réduit à un mot et dix clés, et les pièces des étapes 4 à 6 ne
    sont contrôlées que par leur existence. Aucune pièce n'est crue sur sa seule présence : contenu attendu, empreinte des juges
    qui l'ont produite, et relance du juge quand c'est possible en moins d'une minute.
  - A04 (doute) : la preuve citée pour « limite atteinte » peut être n'importe quel fichier existant. Elle doit être un rapport de
    tour inscrit au journal des boucles de l'étape (et pas un fichier quelconque du dépôt).
  - A10 (doute) : le contrôle « ce journal ne fait que s'allonger » (`empreintes.prolonge_git`) doit couvrir aussi
    `docs/EMPREINTES.json`, `docs/EMPREINTES_DONNEES.json` et `rapports/boucles/etat.json`, pas seulement le registre du scellé,
    le journal des boucles et celui des essais (un journal des essais effacé remet le rang à 1).
  - N203 (doute) : pour le statut `NON_VERIFIE_DANS_MT5` (le statut réel d'aujourd'hui), la porte vérifie aussi
    `source_mql5_sha256` et `rapport_sha256`, écrits dans la pièce.
  - T105 et T203 (doute) : `outils/verdict_final.py` passe par `temoin.tirer`, qui ne compare que le nombre, l'instant, le sens
    et la taille : un faux objectif y passe. Le verdict final appelle `temoin.lier` (ou `temoin.juger_fichiers`).
  - S14 (reste) : `outils/mt5/tester.sh` passe `--du` et `--au` tels quels. Il refuse toute date de la zone scellée, sauf pendant
    l'ouverture inscrite au registre (demande-le au gardien `outils/scelle.py`, sans le modifier) ; ce fichier s'ajoute aux tiens.
  - S06 et T108 : une comparaison ne vaut que par la machine à boucles. La porte prend les comparaisons dans le journal des
    boucles (l'équipe « ter » y fait inscrire la période sur laquelle le champion a été jugé) et vérifie que cette période est
    celle de la fiche du champion.
- **Marque « silence » (note du réparateur « silence »).** Sans le marché, le juge des interdits croit une marque dont la durée
  est possible (plus de 600 s, au plus 4,75 jours), dans la limite de ses plafonds ; seul le rejeu au tick arrête une fausse
  marque. Dès qu'une liste présentée à une porte porte au moins un ordre marqué, la porte exige donc le rapport de rejeu au tick
  de cette liste, MÊME avant l'étape 4, et compare le nombre d'ordres marqués à `silences_imprevus_traverses.moteur_rapide.ordres`.
- **Équipes voisines.** En même temps que toi : « bis » (`outils/causalite.py`, `outils/temoin.py`, `outils/stabilite.py`,
  `outils/reproduire.py`, `outils/scelle.py` pour le compte des regards, pièges D et I), « ter » (`outils/boucle.py`,
  `outils/essais.py`, `outils/comparer.py`, `outils/stats.py`, `outils/score.py`, pièges A, B, F) et le banc de l'étape 2
  (`labo/banc/`). La branche « silence » est déjà réunie dans ta base.
- **État de la famille G sur ta base.** Les branches ont été réunies : G3, G4 et G5 ratent et la famille s'arrête ensuite sur
  une `TypeError` (l'étape « honnête de bout en bout » fabriquée par les pièges ne satisfait plus les juges réunis : 100
  journées au moins, colonnes obligatoires des listes, entrée nouvelle de la stabilité, témoin et causalité corrigés). C'est à
  toi de refaire cette fabrique avec ta nouvelle porte. Aucun seuil d'un juge ne bouge pour faire passer un piège.

## Limites

- Tu ne modifies pas les juges de la vague 1 (score, stats, comparer, essais, boucle, interdits, scellé, empreintes, témoin,
  causalité, stabilité, reproduire, rejeu) : si l'un d'eux doit offrir une fonction de plus, écris-le dans « à faire ailleurs »
  avec la signature souhaitée, et contourne en appelant sa commande.
- La porte 1 doit pouvoir être évaluée aujourd'hui sur le vrai dépôt : lance `python3 outils/porte.py 1` à la fin (sans rien
  enregistrer : dans ton espace, les pièces de l'étape 1 sont anciennes) et donne dans ton rapport la liste des lignes fausses et
  ce qu'il faudra régénérer pour qu'elle passe (c'est le chef de projet qui régénère les pièces et gèle les juges).
- Mémoire : la famille G est lourde — toujours derrière le verrou commun, une seule fois à la fois.
