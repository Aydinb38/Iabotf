// Recherche dans la cote de référence, sans réseau : tolère accents, pluriels, mots incomplets et fautes de frappe.
import { CATEGORIES } from "./categories.js";

const VIDES = new Set("a au aux avec d de des du en et l la le les ou par pour sans sur un une of".split(" "));
// Ils précisent l'objet sans dire lequel c'est : ils départagent deux fiches, jamais ils n'en écartent une.
const VAGUES = new Set(("ancien ancienne vieux vieil vieille vintage retro antique petit petite grand grande gros grosse beau bel belle joli jolie neuf neuve complet complete "
  + "signe signee decoratif decorative rond ronde carre carree bleu bleue rouge vert verte blanc blanche noir noire jaune rose gris grise marron dore doree "
  + "homme femme enfant garcon fille annee lot paire pas cher chere").split(" "));
// Plusieurs façons d'écrire la même chose, justes ou non.
const PAREILS = [[/\bclefs?\b/g, "cle"], [/\bt(?:ee)? ?shirts?\b/g, "tshirt"], [/\b(33|45|78) ?t\b/g, "$1 tours"], [/\bv[iy]n[iy]l(?:es?|s)?\b/g, "vinyle"], [/\bcds\b/g, "cd"],
  [/\bplay stations?\b/g, "playstation"], [/\bpoucet+es?\b/g, "poussette"]];

export function normaliser(texte) {
  return String(texte ?? "").toLowerCase().replace(/œ/g, "oe").replace(/æ/g, "ae").normalize("NFD").replace(/[\u0300-\u036f]/g, "")
    .replace(/[^a-z0-9]+/g, " ").trim();
}

const mots = (texte) => PAREILS.reduce((t, [ecrit, commun]) => t.replace(ecrit, commun), normaliser(texte)).split(" ").filter((m) => m && !VIDES.has(m));
const singulier = (m) => (m.length > 3 ? m.replace(/s$|(?<=[aeo]u)x$/, "") : m); // jouets, bijoux, mais pas « pyrex »
const estVague = (m) => VAGUES.has(m) || VAGUES.has(singulier(m)) || /^[2-9]0$/.test(m); // « années 70 »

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
  return max && attaque(cherche) === attaque(mot) && distance(singulier(cherche), singulier(mot), max) <= max ? 0.5 : 0;
}

const FAMILLE = 0.6; // un mot du nom de la famille, qui ne vaut pas un mot de la fiche…
const UNE_SORTE = new Set(["jeux-video", "mobilier", "cuisine"]); // … sauf si la famille ne nomme qu'une sorte d'objet : toutes ses fiches y répondent

export function creerIndex(fiches) {
  const entrees = fiches.map((fiche) => {
    const poids = new Map();
    const ajouter = (texte, p) => { for (const m of mots(texte)) poids.set(m, Math.max(poids.get(m) ?? 0, p)); };
    ajouter(CATEGORIES[fiche.cat], UNE_SORTE.has(fiche.cat) ? 0.7 : FAMILLE);
    ajouter(fiche.pepite?.quoi, 0.8);
    for (const m of fiche.mots) ajouter(m, 2);
    ajouter(fiche.nom.replace("la pièce", ""), 3); // « (la pièce) » dit la quantité, pas l'objet
    ajouter(mots(fiche.nom)[0], 3.5); // « vélo » donne le vélo avant le siège pour vélo
    return { fiche, poids: [...poids] };
  });
  const noms = new Map(fiches.map((f) => [normaliser(f.nom), f]));
  return { fiches, entrees, parId: new Map(fiches.map((f) => [f.id, f])), parNom: (nom) => noms.get(normaliser(nom)) };
}

export function chercher(index, requete, { cat, max = Infinity } = {}) {
  const total = index.entrees.length;
  const compter = (d, comparer, minimum = 0) => index.entrees.filter(({ poids }) => poids.some(([m, p]) => p > minimum && comparer(d, m))).length;
  const tapes = mots(requete);
  const precis = tapes.filter((d) => !estVague(d));
  const demandes = tapes.map((d) => {
    // On ne suppose une faute de frappe que si le mot n'existe nulle part : « pyrex » ne doit pas donner « père ».
    const comparer = compter(d, proximite) ? proximite : presque;
    // « radio en bronze » : la famille « Hi-fi, photo et radio » ne fait pas d'un Kodak une radio, puisque la cote en a de vraies.
    const minimum = precis.length > 1 && compter(d, comparer, FAMILLE) ? FAMILLE : 0;
    const compte = !precis.length || precis.includes(d);
    // Un mot rare (« jieldé ») en dit plus qu'un mot courant (« lampe »).
    return { d, comparer, minimum, compte, rarete: Math.log(1 + total / Math.max(1, compter(d, comparer, minimum))) * (compte ? 1 : 0.3) };
  });
  const candidats = cat ? index.entrees.filter((e) => e.fiche.cat === cat) : index.entrees;
  if (!demandes.length) return normaliser(requete) ? [] : candidats.map((e) => e.fiche).slice(0, max);

  const notes = [];
  for (const { fiche, poids } of candidats) {
    let note = 0;
    let trouves = 0;
    for (const { d, comparer, minimum, compte, rarete } of demandes) {
      const meilleur = Math.max(0, ...poids.filter(([, p]) => p > minimum).map(([m, p]) => comparer(d, m) * p));
      if (meilleur && compte) trouves++;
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
