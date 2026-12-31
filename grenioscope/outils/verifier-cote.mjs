// Contrôle automatique de la cote de référence : c'est le critère d'arrêt de la boucle de recherche.
// Usage : node outils/verifier-cote.mjs donnees            (tout le dossier)
//         node outils/verifier-cote.mjs donnees/jouets.json (un fichier)
import { readFileSync, readdirSync, statSync } from "node:fs";
import { join, basename } from "node:path";
import { pathToFileURL } from "node:url";
import { CATEGORIES, ENVOIS, DEMANDES } from "../app/js/coeur/categories.js";

export const CANAUX = ["vinted", "leboncoin", "ebay", "catawiki", "selency", "etsy", "discogs", "cardmarket", "delcampe", "rakuten", "momox", "depot-vente", "encheres"];
const NIVEAUX = ["interdit", "regle", "securite"];
const TEXTE_MAX = 170;

const nombre = (v) => typeof v === "number" && Number.isFinite(v);
const texte = (v, max = TEXTE_MAX) => typeof v === "string" && v.trim().length > 0 && v.length <= max;

export function verifierFiche(f) {
  const e = [];
  const exiger = (ok, message) => { if (!ok) e.push(message); };

  exiger(/^[a-z0-9]+(-[a-z0-9]+)*$/.test(f.id ?? ""), "id : minuscules sans accent, chiffres et tirets");
  exiger(texte(f.nom, 80), "nom : texte de 80 caractères au plus");
  exiger(f.cat in CATEGORIES, `cat : inconnue (${f.cat})`);
  exiger(Array.isArray(f.mots) && f.mots.length >= 3 && f.mots.length <= 14 && f.mots.every((m) => texte(m, 40)), "mots : 3 à 14 mots-clés de recherche");

  const [amin, amax] = f.achat ?? [];
  exiger(f.achat?.length === 2 && nombre(amin) && nombre(amax) && amin >= 0 && amin < amax, "achat : [min, max] en euros");
  const [bas, juste, haut] = f.revente ?? [];
  const prixOk = f.revente?.length === 3 && [bas, juste, haut].every(nombre) && bas > 0 && bas < juste && juste < haut;
  exiger(prixOk, "revente : [bas, juste, haut] croissants, en euros");
  if (prixOk) {
    exiger(haut / bas <= 12, `revente : fourchette trop large (${bas} à ${haut}), séparer en deux fiches ou utiliser « pepite »`);
    exiger(amin < haut, "achat : le prix d'achat minimum dépasse le haut de la revente");
  }

  exiger(DEMANDES.includes(f.demande), "demande : forte, moyenne ou faible");
  exiger(Number.isInteger(f.delai) && f.delai >= 1 && f.delai <= 365, "delai : jours entiers, 1 à 365");
  exiger(f.envoi in ENVOIS, `envoi : inconnu (${f.envoi})`);
  exiger(Array.isArray(f.canaux) && f.canaux.length >= 1 && f.canaux.length <= 4 && f.canaux.every((c) => CANAUX.includes(c)), `canaux : 1 à 4 parmi ${CANAUX.join(", ")}`);

  for (const cle of ["plus", "moins", "verifier", "pieges"])
    exiger(Array.isArray(f[cle]) && f[cle].length <= 5 && f[cle].every((t) => texte(t)), `${cle} : liste de 5 textes au plus, ${TEXTE_MAX} caractères chacun`);
  exiger((f.verifier ?? []).length >= 1, "verifier : au moins un geste à faire sur place");

  if (f.pepite != null) {
    const [p1, p2] = f.pepite.prix ?? [];
    exiger(texte(f.pepite.quoi) && nombre(p1) && nombre(p2) && p1 < p2, "pepite : { quoi, prix: [min, max] }");
    if (prixOk && nombre(p2)) exiger(p2 > haut, "pepite : son prix doit dépasser le haut de la fiche");
  }
  if (f.alerte != null) exiger(NIVEAUX.includes(f.alerte.niveau) && texte(f.alerte.texte, 220), "alerte : { niveau: interdit|regle|securite, texte }");

  const sources = Array.isArray(f.sources) ? f.sources : [];
  exiger(sources.length <= 5 && sources.every((s) => /^https:\/\/[^\s]+\.[^\s]+/.test(s?.u ?? "") && texte(s?.p, 160)), "sources : { u: lien https, p: prix relevé et contexte }");
  exiger(["A", "B", "C"].includes(f.fiab), "fiab : A, B ou C");
  if (f.fiab === "A") exiger(sources.length >= 2, "fiab A : au moins 2 sources");
  if (f.fiab === "B") exiger(sources.length >= 1, "fiab B : au moins 1 source");
  return e;
}

export function verifierListe(fiches, nom) {
  const problemes = [];
  if (!Array.isArray(fiches)) return [`${nom} : le fichier doit contenir une liste`];
  const vus = new Set();
  for (const [i, f] of fiches.entries()) {
    for (const m of verifierFiche(f ?? {})) problemes.push(`${nom} #${i + 1} ${f?.id ?? "?"} : ${m}`);
    if (vus.has(f?.id)) problemes.push(`${nom} #${i + 1} ${f.id} : id en double`);
    vus.add(f?.id);
  }
  return problemes;
}

export function lireFamilles(chemin) {
  const fichiers = statSync(chemin).isDirectory()
    ? readdirSync(chemin).filter((n) => n.endsWith(".json") && !n.startsWith("_")).sort().map((n) => join(chemin, n))
    : [chemin];
  return fichiers.map((f) => ({ nom: basename(f), fiches: JSON.parse(readFileSync(f, "utf8")) }));
}

if (import.meta.url === pathToFileURL(process.argv[1] ?? "").href) {
  const familles = lireFamilles(process.argv[2] ?? "donnees");
  const problemes = familles.flatMap(({ nom, fiches }) => verifierListe(fiches, nom));
  const toutes = familles.flatMap((f) => f.fiches);
  const compte = new Map();
  for (const f of toutes) compte.set(f.id, (compte.get(f.id) ?? 0) + 1);
  for (const [id, n] of compte) if (n > 1 && familles.length > 1) problemes.push(`id présent ${n} fois dans l'ensemble : ${id}`);

  const par = (cle) => Object.entries(Object.groupBy(toutes, (f) => String(f[cle]))).map(([k, v]) => `${k} ${v.length}`).join(", ");
  console.log(`${toutes.length} fiches | fiabilité : ${par("fiab")} | familles : ${par("cat")}`);
  if (problemes.length) {
    console.log(`\n${problemes.length} problème(s) :\n- ${problemes.join("\n- ")}`);
    process.exit(1);
  }
  console.log("Tout est conforme.");
}
