// Recherche dans la cote de référence, sans réseau : tolère accents, pluriels, mots incomplets et fautes de frappe.
import { CATEGORIES } from "./categories.js";

const VIDES = new Set("a au aux avec d de des du en et l la le les ou par pour sans sur un une the of".split(" "));

export function normaliser(texte) {
  return String(texte ?? "").toLowerCase().replace(/œ/g, "oe").replace(/æ/g, "ae").normalize("NFD").replace(/[\u0300-\u036f]/g, "")
    .replace(/[^a-z0-9]+/g, " ").trim();
}

const mots = (texte) => normaliser(texte).split(" ").filter((m) => m && !VIDES.has(m));
const singulier = (m) => (m.length > 3 ? m.replace(/s$|(?<=[aeo]u)x$/, "") : m); // jouets, bijoux, mais pas « pyrex »

/** Distance d'édition, abandonnée dès qu'elle dépasse max. */
function distance(a, b, max) {
  if (Math.abs(a.length - b.length) > max) return max + 1;
  let ligne = Array.from({ length: b.length + 1 }, (_, i) => i);
  for (let i = 1; i <= a.length; i++) {
    const suivante = [i];
    for (let j = 1; j <= b.length; j++) suivante[j] = Math.min(ligne[j] + 1, suivante[j - 1] + 1, ligne[j - 1] + (a[i - 1] === b[j - 1] ? 0 : 1));
    if (Math.min(...suivante) > max) return max + 1;
    ligne = suivante;
  }
  return ligne[b.length];
}

function proximite(cherche, mot) {
  if (cherche === mot) return 1;
  if (singulier(cherche) === singulier(mot)) return 0.95;
  return cherche.length >= 3 && mot.startsWith(cherche) ? 0.5 : 0; // « vin » donne le vin avant les vinyles
}

const attaque = (m) => m.replace(/^h/, "")[0]; // on se trompe rarement sur la première lettre, sauf un h oublié

function presque(cherche, mot) {
  const max = cherche.length >= 9 ? 2 : cherche.length >= 5 ? 1 : 0;
  return max && attaque(cherche) === attaque(mot) && distance(cherche, mot, max) <= max ? 0.5 : 0;
}

export function creerIndex(fiches) {
  const entrees = fiches.map((fiche) => {
    const poids = new Map();
    const ajouter = (texte, p) => { for (const m of mots(texte)) poids.set(m, Math.max(poids.get(m) ?? 0, p)); };
    ajouter(CATEGORIES[fiche.cat], 0.6);
    ajouter(fiche.pepite?.quoi, 0.8);
    for (const m of fiche.mots) ajouter(m, 2);
    ajouter(fiche.nom, 3);
    ajouter(mots(fiche.nom)[0], 3.5); // « vélo » donne le vélo avant le siège pour vélo
    return { fiche, poids: [...poids] };
  });
  const noms = new Map(fiches.map((f) => [normaliser(f.nom), f]));
  return { fiches, entrees, parId: new Map(fiches.map((f) => [f.id, f])), parNom: (nom) => noms.get(normaliser(nom)) };
}

export function chercher(index, requete, { cat, max = Infinity } = {}) {
  const total = index.entrees.length;
  const compter = (d, comparer) => index.entrees.filter(({ poids }) => poids.some(([m]) => comparer(d, m))).length;
  const demandes = mots(requete).map((d) => {
    // On ne suppose une faute de frappe que si le mot n'existe nulle part : « pyrex » ne doit pas donner « père ».
    const comparer = compter(d, proximite) ? proximite : presque;
    // Un mot rare (« jieldé ») en dit plus qu'un mot courant (« lampe »).
    return { d, comparer, rarete: Math.log(1 + total / Math.max(1, compter(d, comparer))) };
  });
  const candidats = cat ? index.entrees.filter((e) => e.fiche.cat === cat) : index.entrees;
  if (!demandes.length) return normaliser(requete) ? [] : candidats.map((e) => e.fiche).slice(0, max);

  const notes = [];
  for (const { fiche, poids } of candidats) {
    let note = 0;
    let trouves = 0;
    for (const { d, comparer, rarete } of demandes) {
      const meilleur = Math.max(...poids.map(([m, p]) => comparer(d, m) * p));
      if (meilleur) trouves++;
      note += meilleur * rarete;
    }
    if (trouves) notes.push({ fiche, note, trouves });
  }
  // On garde les fiches qui répondent au plus grand nombre de mots.
  const mieux = Math.max(0, ...notes.map((n) => n.trouves));
  return notes.filter((n) => n.trouves === mieux).sort((a, b) => b.note - a.note).map((n) => n.fiche).slice(0, max);
}

/** Noms des fiches glissés dans la consigne de reconnaissance, rangés par famille. Claude recopie celui qui convient. */
export function resumePourConsigne(fiches) {
  const familles = new Map();
  for (const f of fiches) familles.set(f.cat, [...(familles.get(f.cat) ?? []), f.nom]);
  return [...familles].map(([cat, noms]) => [`[${CATEGORIES[cat]}]`, ...noms].join("\n")).join("\n");
}
