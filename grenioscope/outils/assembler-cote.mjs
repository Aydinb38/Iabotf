// Réunit donnees/*.json en un seul fichier pour l'appli : une fiche par ligne, triées par famille puis par nom.
import { mkdirSync, writeFileSync } from "node:fs";
import { CATEGORIES } from "../app/js/coeur/categories.js";
import { lireFamilles, verifierListe } from "./verifier-cote.mjs";

const fiches = lireFamilles("donnees").flatMap((f) => f.fiches);
const problemes = verifierListe(fiches, "cote"); // vérifie aussi qu'aucun identifiant ne revient dans deux familles
if (problemes.length) {
  console.error(problemes.join("\n"));
  process.exit(1);
}
const rang = Object.keys(CATEGORIES);
fiches.sort((a, b) => rang.indexOf(a.cat) - rang.indexOf(b.cat) || a.nom.localeCompare(b.nom, "fr"));
mkdirSync("app/data", { recursive: true });
writeFileSync("app/data/cote.json", `[\n${fiches.map((f) => JSON.stringify(f)).join(",\n")}\n]\n`);
console.log(`${fiches.length} fiches assemblées dans app/data/cote.json`);
