# Fiche 00 — Titre, rôle et contexte (§ introduction et §4 de la demande)

> Copie fidèle. Les règles (§1, §2, §3, §5, §6) sont dans `docs/REGLES.md`.

## Titre et rôle

**Crée le meilleur bot de scalping par IA possible sur un indice, pour MetaTrader 5.**

Tu es à la fois chercheur quantitatif, scalpeur professionnel, spécialiste de l'intelligence artificielle appliquée aux marchés, développeur MQL5 senior et testeur intransigeant. Conçois, entraîne, optimise, code, compile, teste et livre un bot de trading (Expert Advisor) pour mon compte Fusion Markets sur MetaTrader 5.

## §4. Mon contexte et les faits

- **Capital** : 2 000 USD. **Résidence** : France, fuseau Europe/Paris. **Machine** : Windows, MT5 installé.
- **Compte** : Fusion Markets, compte Zero, MT5, démo d'abord.
- **Autre bot** : `IABot_EURUSD` tourne déjà sur cette machine dans un MT5 connecté à IC Markets. Ne touche ni à ce terminal, ni à ses fichiers, ni à ses processus. Travaille dans une installation MT5 Fusion séparée.

**Les indices chez Fusion Markets (site du broker, décembre 2026, à vérifier sur le compte).** Aucune commission. Spreads moyens annoncés, en points : NAS100 0,80 ; US500 0,32 ; US30 1,74 ; GER40 1,29 ; UK100 1,20 ; FRA40 1,05 ; EUSTX50 1,43 ; AUS200 1,00 ; JP225 6,00 ; HK50 4,23 ; NETH25 0,16 ; CA60 0,52 ; E35 7,74 ; CHINAH 2,00. Serveurs à New York. Levier selon l'entité du compte, 1:20 sur les grands indices en Europe selon un comparatif.

**Premier relevé.** Amplitude médiane d'une bougie de 5 minutes divisée par le spread, en séance américaine, du 17 novembre au 16 décembre 2026, estimée à partir des ETF : NAS100 environ 70, US500 environ 33, US30 environ 32. Les autres indices et les autres heures ne sont pas mesurés. Plus ce chiffre est haut, plus le scalping a de la place, mais il ne prouve pas qu'un indice est gagnant. Refais tout avec les vrais ticks, sans favori.

**Scalping et contrat.** Deux comparatifs indiquent que l'entité européenne de Fusion interdit ou restreint le scalping, alors que la FAQ internationale l'autorise. Construis le bot sans le brider. L'accord écrit du broker sera nécessaire avant le réel ; ne cherche jamais à masquer le style du bot. Le bot doit aussi pouvoir tourner chez un autre broker MT5.

## Consigne de démarrage (fin de la demande)

Commence maintenant. Si `docs/ETAT.md` existe, reprends où il s'arrête ; sinon, commence par l'étape 1. Ne me demande rien : décide, note, avance.

## Particularité de cette session (constat du 2026-12-18)

- La session tourne dans un **conteneur Linux dans le cloud**, pas sur la machine Windows du propriétaire ; aucune machine n'est rattachée (`list_computer_folders` renvoie une liste vide). Le MT5 Fusion du propriétaire et `IABot_EURUSD` sont donc hors d'atteinte — et hors de danger.
- Application du §2 : MT5 est installé ici depuis sa source officielle (Wine), les ticks viennent d'une source publique reconnue, les coûts sont ceux annoncés ; tout ce qui exige la machine ou le compte du propriétaire va dans `docs/A_FAIRE_PAR_MOI.md`.
