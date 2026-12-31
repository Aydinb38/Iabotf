// Le carnet du chineur : ce qui a été vu, acheté, revendu, et ce que ça a rapporté.
import { CATEGORIES } from "./categories.js";

export const STATUTS_CARNET = { vu: "À voir", achete: "En stock", vendu: "Revendu" };

const somme = (liste, f) => Math.round(liste.reduce((s, x) => s + (Number(f(x)) || 0), 0) * 100) / 100;

export function beneficeDe(o) {
  return o.statut === "vendu" ? Math.round(((o.vendu ?? 0) - (o.paye ?? 0) - (o.frais ?? 0)) * 100) / 100 : null;
}

export function bilan(objets, { annee }) {
  const vendus = objets.filter((o) => o.statut === "vendu");
  const stock = objets.filter((o) => o.statut === "achete");
  const deLAnnee = vendus.filter((o) => String(o.venduLe ?? "").startsWith(String(annee)));
  const parCanal = {};
  for (const o of deLAnnee) {
    const c = (parCanal[o.canal || "autre"] ??= { ventes: 0, montant: 0 });
    c.ventes++;
    c.montant = Math.round((c.montant + (o.vendu ?? 0)) * 100) / 100;
  }
  return {
    investi: somme([...stock, ...vendus], (o) => o.paye),
    encaisse: somme(vendus, (o) => o.vendu),
    benefice: somme(vendus, beneficeDe),
    enStock: stock.length,
    valeurStock: somme(stock, (o) => o.juste),
    vendus: vendus.length,
    annee: { ventes: deLAnnee.length, montant: somme(deLAnnee, (o) => o.vendu), parCanal },
  };
}

/** Change le statut d'un objet. Revenir en arrière efface ce qui n'a plus de sens. */
export function avancer(objet, { vers, prix, date, canal, frais }) {
  const o = { ...objet, statut: vers };
  if (vers === "achete") {
    if (prix !== undefined) o.paye = prix;
    if (date) o.acheteLe = date;
  }
  if (vers === "vendu") Object.assign(o, { vendu: prix, venduLe: date, canal, ...(frais !== undefined ? { frais } : {}) });
  else for (const cle of ["vendu", "venduLe", "canal", "frais"]) delete o[cle];
  if (vers === "vu") for (const cle of ["paye", "acheteLe"]) delete o[cle];
  return o;
}

const COLONNES = [
  ["Objet", (o) => o.nom], ["Famille", (o) => CATEGORIES[o.cat]], ["Statut", (o) => STATUTS_CARNET[o.statut]],
  ["Payé", (o) => o.paye], ["Frais", (o) => o.frais], ["Revendu", (o) => o.vendu], ["Bénéfice", beneficeDe],
  ["Où", (o) => o.canal], ["Acheté le", (o) => o.acheteLe], ["Revendu le", (o) => o.venduLe],
  ["Prix juste estimé", (o) => o.juste], ["Notes", (o) => o.notes],
];

function cellule(v) {
  if (v === null || v === undefined) return "";
  if (typeof v === "number") return String(v).replace(".", ",");
  // Un texte qui commence par = + - @ serait exécuté comme une formule par le tableur.
  const s = /^[=+\-@\t\r]/.test(v) ? `'${v}` : String(v);
  return /[;"\r\n]/.test(s) ? `"${s.replace(/"/g, '""')}"` : s;
}

/** Fichier lisible par Excel et LibreOffice en français : point-virgule, virgule décimale, accents. */
export function versCsv(objets) {
  const lignes = [COLONNES.map(([titre]) => titre), ...objets.map((o) => COLONNES.map(([, lire]) => lire(o)))];
  return `\ufeff${lignes.map((l) => l.map(cellule).join(";")).join("\r\n")}\r\n`;
}
