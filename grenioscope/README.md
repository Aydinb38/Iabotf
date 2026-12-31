# Grenioscope

Tu photographies un objet sur un vide-grenier. L'appli te dit combien il se revend en France, jusqu'à combien le payer, et où le revendre.

Elle marche pour tout : vaisselle, jouets, outils, disques, vêtements, meubles, bijoux…

## Ce qu'elle fait

- **Une photo, un prix.** Elle reconnaît l'objet et affiche tout de suite un premier prix, tiré de deux avis indépendants : la cote et Claude.
- **Une table entière.** Une seule photo du stand : chaque objet repéré reçoit un numéro et un prix, du plus cher au moins cher.
- **Une décision.** Tape le prix demandé, ou laisse l'appli lire l'étiquette : « Fonce », « Négocie » (avec le prix à ne pas dépasser), « Vérifie d'abord » (et pourquoi) ou « Laisse ».
- **Des preuves.** Les prix trouvés sont listés avec leur lien, et les ventes conclues sont séparées des simples annonces.
- **Où revendre.** Les sites qui conviennent à l'objet, avec ce qu'il te reste après les frais. Ceux qui le refusent sont écartés.
- **Des alertes** : vente interdite, marque souvent copiée, règle à respecter, danger.
- **Une cote de référence** de plusieurs centaines d'objets, avec les pièges et ce qu'il faut vérifier. Elle se consulte sans Claude.
- **Un carnet** : ce que tu as vu, acheté, revendu, ton vrai bénéfice, et l'export vers un tableur.

## La boucle d'analyse

L'appli suit la méthode du *loop engineering* : agir, vérifier, corriger, recommencer, avec une règle d'arrêt claire.

1. **Agir** : elle cherche des ventes et des annonces sur le web.
2. **Vérifier** : du code, pas l'IA, contrôle le résultat. Assez de prix ? De vraies ventes ? Des prix qui se tiennent ? Un prix cohérent avec la cote ? Des pages réellement consultées ?
3. **Corriger** : si un contrôle échoue, la recherche suivante vise ce point précis.
4. **S'arrêter** : tous les contrôles passent, ou trois tours sont faits, ou plus rien de nouveau n'arrive, ou la recherche web est en panne.

Tu vois chaque tour en direct, et tu peux arrêter quand tu veux. L'appli elle-même a été construite de cette façon : le journal est dans [LOOP.md](LOOP.md).

## Lancer la version autonome

Il faut [Node.js](https://nodejs.org) 22 ou plus, et un accès à l'API Claude (payant, à l'usage).

```bash
npm install
ant auth login   # or set ANTHROPIC_API_KEY, ant CLI: https://platform.claude.com/docs/en/cli-sdks-libraries/cli/quickstart
npm start
```

Ouvre ensuite http://localhost:3000. Sans accès à Claude, la console le dit, et la cote et le carnet marchent quand même.

**Sur ton téléphone**, connecté au même Wi-Fi : lance `HOTE=0.0.0.0 npm start` et ouvre l'adresse affichée (sous Windows, dans PowerShell : `$env:HOTE="0.0.0.0"; npm start`). Toute personne connectée à ce réseau pourra alors utiliser ton accès : ne le fais que chez toi.

Le carnet reste dans le navigateur, pour cette adresse. Si ta box en donne une autre à l'ordinateur, il paraîtra vide : garde la même adresse, ou exporte le carnet avant.

| Réglage | Effet |
|---|---|
| `PORT` | Port d'écoute, 3000 par défaut |
| `HOTE` | Adresse d'écoute, `127.0.0.1` par défaut (cet ordinateur seulement) |
| `GRENIOSCOPE_MODELE` | Modèle Claude à utiliser, 4.6 ou plus récent. Par défaut, l'Opus le plus récent |

## Vérifier et modifier

```bash
npm test            # le moteur, la lecture des réponses, le serveur
npm run verifier    # le format des fiches de la cote
npm run cote        # reconstruit app/data/cote.json à partir de donnees/
npm install --no-save playwright && npx playwright install chromium
npm run parcours    # joue l'appli dans un vrai navigateur, pannes comprises
```

- `app/` : l'appli. `app/js/coeur/` contient le calcul, sans affichage ni réseau.
- `donnees/` : la cote, une famille par fichier, avec les sources de chaque prix.
- `serveur.mjs` : la version autonome.
- [docs/conception.md](docs/conception.md) : les choix de conception.

## Ce qu'il faut savoir

- Un prix est une **estimation**. Pour un bijou, un tableau ou un objet rare, demande l'avis d'un commissaire-priseur.
- La cote repose surtout sur des prix **demandés**, baissés pour approcher le prix obtenu, et sur moins de ventes conclues. Chaque fiche indique sa fiabilité et ses sources.
- Une photo ne prouve pas l'authenticité. L'appli dit quoi vérifier, pas « c'est un vrai ».
- Acheter régulièrement pour revendre est une activité à déclarer. La rubrique Repères résume les règles, avec leurs sources.
