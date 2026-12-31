// Moteur de prix : transforme des preuves de marché en fourchette de revente.
// Aucun appel à l'IA ici. Les mêmes preuves donnent toujours le même prix.

// poids   : ce que vaut la preuve (une vente conclue est la meilleure).
// facteur : correction vers ce qu'un particulier obtient vraiment.
export const STATUTS = {
  vendu: { poids: 1, facteur: 1, libelle: "Vendu" },
  cote: { poids: 0.7, facteur: 1, libelle: "Cote" },
  annonce: { poids: 0.5, facteur: 0.8, libelle: "En annonce" },
  boutique: { poids: 0.35, facteur: 0.55, libelle: "En boutique" },
  neuf: { poids: 0, facteur: 0, libelle: "Neuf" },
};

// Effet de l'état sur le prix, par rapport à un objet en bon état d'usage.
export const EFFET_ETAT = { neuf: 1.25, tres_bon: 1.1, bon: 1, moyen: 0.7, abime: 0.4 };

// Ce que vaut une unité de chaque monnaie en euros, au 31 décembre 2026. Assez précis pour de l'occasion.
export const TAUX = { EUR: 1, USD: 0.944, GBP: 1.198, CHF: 1.085, CAD: 0.654, AUD: 0.613, SEK: 0.0892, DKK: 0.134, NOK: 0.0946, PLN: 0.225, CZK: 0.0408, JPY: 0.00581 };

// Métal pur, en euros le gramme, le même jour. Il fait le prix d'un bijou, d'une pièce ou d'un couvert.
export const METAUX = { or: 108, argent: 1.28 };

// Mêmes acheteurs et mêmes sites qu'en France. Ailleurs, un prix renseigne moins bien. Pays inconnu : pas de pénalité.
const PAYS_PROCHES = new Set(["", "FR", "BE", "LU", "MC"]);
const POIDS_ETRANGER = 0.6;

// Deux avis avant toute vente trouvée : la cote (une ligne générale, appuyée sur des sources) et Claude (qui voit la version et l'état).
// Leur poids face aux ventes trouvées, puis la part de la cote quand les deux existent. Réglée sur 102 photos : voir LOOP.md.
const POIDS_FICHE = { A: 0.75, B: 0.6, C: 0.4 };
const POIDS_ESTIMATION = 0.6;
const PART_FICHE = { A: 0.15, B: 0.1, C: 0.05 };
const PART_DU_NEUF = 0.65; // au-delà, l'acheteur préfère le neuf
const NEUF_CREDIBLE = 2.5; // un neuf encore moins cher que l'occasion divisée par 2,5 : une pièce détachée, une copie ou un autre modèle
const PARTS = [["bas", 0.25], ["juste", 0.5], ["haut", 0.25]];

const estPrix = (v) => typeof v === "number" && Number.isFinite(v) && v > 0;
const effet = (etat) => EFFET_ETAT[etat] ?? 1;

/** Arrondi de brocante : pas de fausse précision, jamais moins de 0,50 €. */
export function arrondir(v) {
  const pas = v < 5 ? 0.5 : v < 50 ? 1 : v < 200 ? 5 : v < 1000 ? 10 : 50;
  return Math.max(0.5, Math.round(v / pas) * pas);
}

/** Quantile pondéré, interpolé sur l'échelle des rapports (10 → 20 pèse autant que 100 → 200). */
export function quantile(points, q) {
  const tries = points.filter((p) => p.poids > 0).sort((a, b) => a.valeur - b.valeur);
  const total = tries.reduce((s, p) => s + p.poids, 0);
  let cumul = 0;
  let avant = null;
  for (const p of tries) {
    const position = (cumul + p.poids / 2) / total;
    if (q <= position) {
      if (!avant) return p.valeur;
      const t = (q - avant.position) / (position - avant.position);
      return avant.valeur * (p.valeur / avant.valeur) ** t;
    }
    cumul += p.poids;
    avant = { valeur: p.valeur, position };
  }
  return avant.valeur;
}

function triplet(source) {
  const [bas, juste, haut] = Array.isArray(source) ? source : [source?.bas, source?.juste, source?.haut];
  return [bas, juste, haut].every(estPrix) ? { bas, juste, haut } : null;
}

/** Prix ramené à ce que notre objet, dans son état, rapporterait à un particulier. */
export function valeurDe({ prix, statut, etat }, { etat: leNotre = "bon", rabaisAnnonce = STATUTS.annonce.facteur } = {}) {
  const s = STATUTS[statut] ?? STATUTS.annonce;
  return prix * (s === STATUTS.annonce ? rabaisAnnonce : s.facteur) * (effet(leNotre) / effet(etat));
}

/** Combien de fois compter le prix de la cote, qui vaut pour « pieces » objets ensemble. */
function foisLaCote(quantite, pieces, fiche, idee) {
  if (quantite <= 1 || !pieces) return 1;
  const enPieces = quantite / pieces;
  if (!idee || enPieces > 1 || (enPieces === 1 && pieces > 2)) return enPieces;
  // « 2 » devant un coffret de 6, ou une paire : deux couteaux ou deux coffrets ? une paire ou deux ? La lecture la plus proche de l'autre avis.
  const loin = (fois) => Math.abs(Math.log((fiche.juste * fois) / idee.juste));
  return loin(quantite) < loin(enPieces) ? quantite : enPieces;
}

/** Moyenne pondérée de deux fourchettes, sur l'échelle des rapports. */
function melanger(fourchettes) {
  if (fourchettes.length === 1) return triplet(fourchettes[0]); // l'aller-retour par les logarithmes changerait l'arrondi
  const total = fourchettes.reduce((s, f) => s + f.poids, 0);
  const cle = (k) => Math.exp(fourchettes.reduce((s, f) => s + f.poids * Math.log(f[k]), 0) / total);
  return { bas: cle("bas"), juste: cle("juste"), haut: cle("haut") };
}

/**
 * Un objet courant encore vendu neuf ne se revend pas au prix du neuf, même en patientant.
 * Plusieurs prix du neuf : le moins cher, c'est lui que l'acheteur compare. Sauf s'il est trop bas pour être vrai.
 * @param k effet de l'état : la part du neuf vaut pour un objet en bon état
 * @returns la fourchette, limitée si besoin, et neuf : { prix, plafonne } quand il y a quelque chose à en dire
 */
function limiterParLeNeuf({ bas, juste, haut }, neufs, k) {
  const memes = neufs.filter((n) => (n.ressemblance ?? 0.6) >= 0.8 && n.recoupe !== false).map((n) => n.prix).sort((a, b) => a - b);
  const milieu = memes[(memes.length - 1) >> 1];
  const prix = memes.find((p) => p >= juste / k / NEUF_CREDIBLE && p >= milieu / 2);
  if (!prix) return { bas, juste, haut, neuf: memes.length ? { prix: milieu, plafonne: false } : null };
  const baisse = Math.min(1, (prix * PART_DU_NEUF * k) / juste);
  const limite = juste * baisse;
  return { bas: bas * baisse, juste: limite, haut: Math.max(limite, Math.min(haut * baisse, prix)), neuf: baisse < 1 ? { prix, plafonne: true } : null };
}

/**
 * @param comparables   [{ prix, statut, etat?, ressemblance 0..1, recoupe, pays?, ecarte? }]  ecarte : ce n'est pas notre objet
 * @param etat          état de l'objet analysé
 * @param quantite      nombre de pièces vendues ensemble
 * @param reference     fiche de la cote { revente: [bas, juste, haut], fiab, pieces?, auPoids? }  pieces : combien ce prix en couvre (1 si absent, 0 pour un lot en vrac)
 * @param estimation    première idée de l'IA { bas, juste, haut }, déjà ajustée à l'état vu sur la photo et à la quantité
 * @param ancien        objet ancien ou de collection : le prix du neuf ne le concerne pas
 * @param rabaisAnnonce part du prix demandé réellement obtenue
 * @returns null si rien ne permet de donner un prix. desaccord : rapport entre la cote et l'estimation (2 = du simple au double)
 *          neuf : { prix, plafonne } quand le prix du neuf a compté, ou quand il est trop bas pour être cru ; sinon null
 */
export function calculerPrix({ comparables = [], etat = "bon", quantite = 1, reference, estimation, ancien = false, rabaisAnnonce = STATUTS.annonce.facteur }) {
  const idee = triplet(estimation);
  const fiche = reference?.auPoids && idee ? null : triplet(reference?.revente); // le prix d'un kilo ne dit rien de l'objet entier
  const ancres = [];
  if (fiche) {
    const { pieces = 1 } = reference;
    const k = effet(etat) * foisLaCote(quantite, pieces, fiche, idee);
    ancres.push({ bas: fiche.bas * k, juste: fiche.juste * k, haut: fiche.haut * k, poids: POIDS_FICHE[reference.fiab] });
  }
  if (idee) ancres.push({ ...idee, poids: POIDS_ESTIMATION });
  if (ancres.length > 1) {
    const total = ancres[0].poids + ancres[1].poids;
    ancres[0].poids = total * PART_FICHE[reference.fiab];
    ancres[1].poids = total - ancres[0].poids;
  }
  const avis = ancres.length ? melanger(ancres) : null;
  const sansMarche = {
    origine: fiche && idee ? "deux_avis" : fiche ? "cote" : "estimation",
    repere: avis?.juste ?? null,
    desaccord: ancres.length > 1 ? Math.max(ancres[0].juste / ancres[1].juste, ancres[1].juste / ancres[0].juste) : null,
  };

  const neufs = [];
  const misDeCote = [];
  const preuves = [];
  for (const c of comparables) {
    if (!estPrix(c?.prix)) continue;
    if (c.ecarte) { misDeCote.push(c); continue; }
    const statut = STATUTS[c.statut] ?? STATUTS.annonce;
    if (c.statut === "neuf") { neufs.push(c); continue; }
    const ressemblance = Math.min(1, Math.max(0, c.ressemblance ?? 0.6));
    preuves.push({
      ...c,
      valeur: valeurDe(c, { etat, rabaisAnnonce }),
      poids: statut.poids * ressemblance ** 2 * (c.recoupe === false ? 0.5 : 1) * (PAYS_PROCHES.has(c.pays ?? "") ? 1 : POIDS_ETRANGER),
    });
  }
  const utiles = preuves.filter((p) => p.poids > 0.001);

  const limiter = (fourchette) => (ancien ? { ...fourchette, neuf: null } : limiterParLeNeuf(fourchette, neufs, effet(etat)));
  if (!utiles.length) return avis && finir({ ...sansMarche, ...limiter(avis), retenus: [], ecartes: misDeCote, neufs, force: 0, dispersion: null, mediane: null });

  // Valeurs aberrantes : trop loin du centre, sur l'échelle des rapports.
  const pointsAncres = ancres.flatMap((a) => PARTS.map(([k, part]) => ({ valeur: a[k], poids: a.poids * part })));
  const tous = [...utiles, ...pointsAncres];
  const centre = quantile(tous, 0.5);
  const ecart = (p) => Math.abs(Math.log(p.valeur / centre));
  const typique = quantile(tous.map((p) => ({ valeur: Math.exp(ecart(p)), poids: p.poids })), 0.5);
  const seuil = Math.min(Math.log(6), Math.max(Math.log(2.5), 3 * 1.4826 * Math.log(typique)));
  const proche = (p) => ecart(p) <= seuil;
  // Deux prix très éloignés et rien d'autre : aucun n'est près du centre, donc aucun n'est l'intrus.
  const garde = tous.some(proche) ? proche : () => true;
  const retenus = utiles.filter(garde);
  const ecartes = [...misDeCote, ...utiles.filter((p) => !garde(p))];
  const points = tous.filter(garde);

  const force = retenus.reduce((s, p) => s + p.poids, 0);
  let bas = quantile(points, 0.25);
  let juste = quantile(points, 0.5);
  let haut = quantile(points, 0.75);

  // Peu de preuves : la fourchette ne doit pas paraître plus sûre qu'elle ne l'est.
  const marge = Math.min(1.5, 1 + 0.4 / Math.sqrt(Math.max(force, 0.5)));
  bas = Math.min(bas, juste / marge);
  haut = Math.max(haut, juste * marge);

  // De vraies ventes prouvent mieux que le prix du neuf ce que les gens paient.
  const ventesSolides = retenus.filter((p) => p.statut === "vendu" && p.poids >= 0.5).length >= 2;

  return finir({
    ...sansMarche, ...(retenus.length ? { origine: "marche" } : null),
    ...(ventesSolides ? { bas, juste, haut, neuf: null } : limiter({ bas, juste, haut })),
    retenus, ecartes, neufs, force,
    dispersion: retenus.length > 1 ? quantile(retenus, 0.75) / quantile(retenus, 0.25) : null,
    mediane: retenus.length ? quantile(retenus, 0.5) : null,
  });
}

function finir(r) {
  const juste = arrondir(r.juste);
  return { ...r, bas: Math.min(arrondir(r.bas), juste), juste, haut: Math.max(arrondir(r.haut), juste) };
}
