// Lecture des réponses de Claude. Tout ce qui arrive ici est considéré comme douteux : on nettoie, on borne, on jette.
import { ALERTES, CATEGORIES, DEMANDES, ENVOIS, ETATS } from "./categories.js";
import { STATUTS, TAUX } from "./prix.js";

export class ErreurLecture extends Error {
  constructor(message) {
    super(message);
    this.name = "ErreurLecture";
    this.code = "json_invalide";
  }
}

const estObjet = (v) => v !== null && typeof v === "object" && !Array.isArray(v);
/** La valeur si elle fait partie du vocabulaire, sinon celle par défaut. */
const parmi = (choix, v, defaut) => (typeof v === "string" && Object.hasOwn(choix, v) ? v : defaut);

/**
 * Trouve l'objet JSON d'une réponse, même entouré de phrases ou de balises de code.
 * Réponse coupée en route : on garde les éléments déjà complets de la liste attendue, marqués « coupee ».
 */
export function extraireJson(texte, cle) {
  const brut = String(texte ?? "");
  const convient = (v) => estObjet(v) && (!cle || cle in v);
  const essayer = (s) => { try { return JSON.parse(s); } catch { return undefined; } };

  const direct = essayer(brut.trim());
  if (convient(direct)) return direct;

  let debut = brut.indexOf("{");
  for (let essais = 0; debut !== -1 && essais < 200; essais++) {
    const fin = finObjet(brut, debut);
    const valeur = fin > 0 ? essayer(brut.slice(debut, fin)) : undefined;
    if (convient(valeur)) return valeur;
    // Objet lisible mais sans la clé attendue : on saute par-dessus ; sinon on avance d'une accolade.
    debut = brut.indexOf("{", valeur !== undefined ? fin : debut + 1);
  }
  const complets = cle ? objetsDuFlux(brut, cle) : [];
  if (complets.length) return { [cle]: complets, coupee: true };
  throw new ErreurLecture("La réponse ne contient pas de données lisibles.");
}

function finObjet(s, debut) {
  let profondeur = 0;
  let dansTexte = false;
  for (let i = debut; i < s.length; i++) {
    const c = s[i];
    if (dansTexte) {
      if (c === "\\") i++;
      else if (c === '"') dansTexte = false;
    } else if (c === '"') dansTexte = true;
    else if (c === "{") profondeur++;
    else if (c === "}" && --profondeur === 0) return i + 1;
  }
  return -1;
}

/** Éléments déjà complets d'une liste encore en train de s'écrire, pour les afficher au fur et à mesure. */
export function objetsDuFlux(texte, cle = "objets") {
  const liste = new RegExp(`"${cle}"\\s*:\\s*\\[`).exec(String(texte ?? ""));
  if (!liste) return [];
  const objets = [];
  let i = texte.indexOf("{", liste.index + liste[0].length);
  while (i !== -1) {
    const fin = finObjet(texte, i);
    if (fin < 0) break;
    try { objets.push(JSON.parse(texte.slice(i, fin))); } catch { break; }
    i = texte.indexOf("{", fin);
  }
  return objets;
}

/** Texte reçu : sans caractère invisible, et raccourci à la fin d'une phrase s'il en contient, sinon à la fin d'un mot. */
export function lireTexte(v, max = 200) {
  if (typeof v !== "string" && typeof v !== "number") return "";
  const propre = String(v).replace(/[\u0000-\u001f\u007f\u200b-\u200f\u2028-\u202e\u2066-\u2069]+/g, " ").replace(/\s+/g, " ").trim();
  if (propre.length <= max) return propre;
  const debut = propre.slice(0, max);
  const phrase = max >= 200 ? debut.match(/^.*[.!?](?=\s)/)?.[0] ?? "" : "";
  if (phrase.length > max * 0.6) return phrase;
  const espace = debut.lastIndexOf(" ");
  return `${debut.slice(0, espace > max * 0.6 ? espace : max - 1)}…`;
}

const lireListe = (v, max, longueur) => (Array.isArray(v) ? v : []).filter((t) => typeof t === "string").map((t) => lireTexte(t, longueur)).filter(Boolean).slice(0, max);

const borner = (v, min, max, defaut) => {
  const n = typeof v === "string" ? Number(v) : v;
  return typeof n === "number" && Number.isFinite(n) ? Math.min(max, Math.max(min, n)) : defaut;
};

// Un nombre avec ses milliers (« 1 250,50 », « 1,250.00 »), ou un nombre simple (« 45,5 »).
const NOMBRES = /-?\d{1,3}(?:[\s.,]\d{3})+(?:[.,]\d{1,2})?(?!\d)|-?\d+(?:[.,]\d+)?/g;

/** Prix accepté en nombre ou en texte (« 1 250,50 € », « 2€50 »). Deux nombres (« 12-15 € », « 3 pour 10 € ») ne font pas un prix. */
export function lirePrix(v) {
  let n = v;
  if (typeof v === "string") {
    const trouves = v.replace(/(\d)\s*€\s*(\d\d)(?!\d)/, "$1,$2").match(NOMBRES);
    if (trouves?.length !== 1) return null;
    const [, entier, centimes = "0"] = /^(.*?)(?:[.,](\d{1,2}))?$/.exec(trouves[0]);
    n = Number(`${entier.replace(/[\s.,]/g, "")}.${centimes}`);
  }
  return typeof n === "number" && Number.isFinite(n) && n > 0 && n < 1e6 ? n : null;
}

/** Vérifie la clé d'un code-barres (EAN-13, EAN-8, UPC) ou d'un ISBN-10. Rend le code nettoyé, ou null. */
export function codeValide(v) {
  if (typeof v !== "string" && typeof v !== "number") return null;
  const code = String(v).toUpperCase().replace(/[\s-]/g, "");
  if (/^(\d{8}|\d{12}|\d{13})$/.test(code)) {
    const chiffres = [...code].map(Number);
    const cle = chiffres.pop();
    const somme = chiffres.reverse().reduce((s, d, i) => s + d * (i % 2 ? 1 : 3), 0);
    return (10 - (somme % 10)) % 10 === cle ? code : null;
  }
  if (/^\d{9}[\dX]$/.test(code)) {
    const somme = [...code].reduce((s, c, i) => s + (10 - i) * (c === "X" ? 10 : Number(c)), 0);
    return somme % 11 === 0 ? code : null;
  }
  return null;
}

function lireCadre(v, { largeur, hauteur } = {}) {
  if (!Array.isArray(v) || v.length !== 4 || !largeur || !hauteur) return null;
  const n = v.map((x) => borner(x, -1e6, 1e6, NaN));
  if (n.some(Number.isNaN)) return null;
  const part = (x, total) => Math.min(1, Math.max(0, x / total));
  const x1 = part(Math.min(n[0], n[2]), largeur);
  const x2 = part(Math.max(n[0], n[2]), largeur);
  const y1 = part(Math.min(n[1], n[3]), hauteur);
  const y2 = part(Math.max(n[1], n[3]), hauteur);
  const r = (x) => Math.round(x * 1e4) / 1e4;
  return x2 - x1 < 0.005 || y2 - y1 < 0.005 ? null : { x: r(x1), y: r(y1), l: r(x2 - x1), h: r(y2 - y1) };
}

function lireEstimation(v) {
  const [b, j, t] = [v?.bas, v?.juste, v?.haut].map(lirePrix);
  if (j === null) return null;
  const [bas, juste, haut] = [b ?? j / 2, j, t ?? j * 1.5].sort((x, y) => x - y);
  return { bas, juste, haut };
}

function lireAlerte(v) {
  const texte = lireTexte(v?.texte, 260);
  const niveau = parmi(ALERTES, v?.niveau);
  return texte && niveau ? { niveau, texte } : null;
}

/** Marque ou modèle probable mais non prouvé. Déjà donné comme marque ou modèle, ce n'est plus une piste. */
function lirePiste(o) {
  const piste = lireTexte(o.piste, 60);
  return [o.marque, o.modele].some((v) => lireTexte(v, 80).toLowerCase() === piste.toLowerCase()) ? "" : piste;
}

/**
 * Objets reconnus sur une photo ou décrits par écrit.
 * @param contexte { largeur, hauteur, ligne }  ligne(nom) : la fiche de la cote qui porte ce nom
 */
export function lireObjets(brut, contexte = {}) {
  if (!Array.isArray(brut?.objets)) throw new ErreurLecture("La réponse ne contient pas de liste d'objets.");
  return brut.objets.filter((o) => estObjet(o) && lireTexte(o.nom)).slice(0, 25).map((o) => [o, contexte.ligne?.(o.fiche)]).map(([o, fiche]) => ({
    nom: lireTexte(o.nom, 90),
    cat: fiche?.cat ?? parmi(CATEGORIES, o.categorie, "divers"),
    marque: lireTexte(o.marque, 60),
    modele: lireTexte(o.modele, 80),
    piste: lirePiste(o),
    epoque: lireTexte(o.epoque, 60),
    matiere: lireTexte(o.matiere, 80),
    taille: lireTexte(o.taille, 40),
    quantite: Math.round(borner(o.quantite, 1, 999, 1)),
    ancien: o.ancien === true,
    etat: parmi(ETATS, o.etat, "bon"),
    defauts: lireListe(o.defauts, 5, 120),
    confiance: Math.round(borner(o.confiance, 0, 100, 30)),
    indices: lireListe(o.indices, 4, 160),
    aVerifier: lireListe(o.a_verifier, 4, 180),
    recherche: lireListe(o.recherche, 4, 90),
    estimation: lireEstimation(o.estimation),
    envoi: parmi(ENVOIS, o.envoi, "petit"),
    fiche: fiche?.id ?? null,
    prixAffiche: lirePrix(o.prix_affiche),
    photoUtile: lireTexte(o.photo_utile, 140) || null,
    code: codeValide(o.code),
    alerte: lireAlerte(o.alerte),
    refus: lireListe(o.refus, 12, 20).map((s) => s.toLowerCase()),
    cadre: lireCadre(o.cadre, contexte),
  }));
}

function lireUrl(v) {
  try {
    const u = new URL(String(v));
    return u.protocol === "https:" || u.protocol === "http:" ? u : null;
  } catch {
    return null;
  }
}

/** Forme comparable d'une adresse : sans protocole, « www », paramètres ni barre finale. */
export function cleUrl(v) {
  const u = lireUrl(v);
  return u ? `${u.hostname.replace(/^(www|m)\./, "")}${u.pathname.replace(/\/+$/, "")}`.toLowerCase() : null;
}

const SYMBOLES = { "€": "EUR", EURO: "EUR", EUROS: "EUR", "$": "USD", "US$": "USD", "£": "GBP" };

/** Prix relevés sur le marché, recoupés avec les pages que la recherche a vraiment consultées. */
export function lireMarche(brut, sources) {
  if (!Array.isArray(brut?.comparables)) throw new ErreurLecture("La réponse ne contient pas de prix relevés.");
  const vues = Array.isArray(sources) ? new Set(sources.map((s) => cleUrl(s?.url ?? s)).filter(Boolean)) : null;
  // Aucune page consultée : ces prix sortent de la mémoire de Claude, pas du marché. (Une réponse coupée perd parfois sa liste de pages.)
  const deMemoire = vues?.size === 0 && !brut.coupee;
  const dejaVus = new Set();
  const comparables = [];
  for (const c of deMemoire ? [] : brut.comparables.slice(0, 40)) {
    const affiche = lirePrix(c?.prix);
    const code = lireTexte(c?.devise, 12).toUpperCase().replace(/\s/g, "") || "EUR";
    const devise = SYMBOLES[code] ?? code;
    if (affiche === null || !parmi(TAUX, devise)) continue;
    const prix = Math.round(affiche * TAUX[devise] * 100) / 100;
    const url = lireUrl(c.url);
    const cle = cleUrl(c.url);
    const identite = [cle, prix, lireTexte(c.titre, 120).toLowerCase(), c.date].join("|"); // une page de résultats montre plusieurs ventes au même prix
    if (dejaVus.has(identite)) continue;
    dejaVus.add(identite);
    comparables.push({
      titre: lireTexte(c.titre, 120) || "Sans titre",
      prix,
      statut: parmi(STATUTS, c.statut, "annonce"),
      etat: parmi(ETATS, c.etat),
      ressemblance: borner(c.ressemblance, 0, 1, 0.6),
      site: url ? url.hostname.replace(/^www\./, "") : lireTexte(c.site, 40), // jamais un autre nom que celui où le lien mène
      date: lireTexte(c.date, 30),
      pays: /^[a-z]{2}$/i.test(c.pays) ? c.pays.toUpperCase() : "",
      origine: devise === "EUR" ? "" : `${affiche} ${devise}`,
      url: url ? url.href : null,
      recoupe: vues ? cle !== null && vues.has(cle) : true,
    });
  }
  return {
    comparables,
    enPanne: brut.recherche === "en_panne" && !comparables.length,
    aEcarter: (Array.isArray(brut.a_ecarter) ? brut.a_ecarter : []).map(Number).filter((n) => Number.isInteger(n) && n > 0),
    requetes: lireListe(brut.requetes, 12, 90),
    demande: DEMANDES.includes(brut.demande) ? brut.demande : null,
    precision: lireTexte(brut.precision, 220) || null,
    remarque: lireTexte(brut.remarque, 260) || null,
  };
}

/** Annonce de revente prête à copier. */
export function lireAnnonce(brut) {
  const titre = lireTexte(brut?.titre, 100);
  const description = typeof brut?.description === "string" ? brut.description.trim().slice(0, 3000) : "";
  if (!titre || !description) throw new ErreurLecture("L'annonce reçue est incomplète.");
  return { titre, description, motsCles: lireListe(brut.mots_cles, 12, 40) };
}
