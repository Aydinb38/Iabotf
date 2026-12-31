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

const POIDS_FICHE = { A: 1.2, B: 0.9, C: 0.5 };
const PART_DU_NEUF = 0.65; // au-delà, l'acheteur préfère le neuf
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

/** Moyenne pondérée de deux fourchettes, sur l'échelle des rapports. */
function melanger(fourchettes) {
  const total = fourchettes.reduce((s, f) => s + f.poids, 0);
  const cle = (k) => Math.exp(fourchettes.reduce((s, f) => s + f.poids * Math.log(f[k]), 0) / total);
  return { bas: cle("bas"), juste: cle("juste"), haut: cle("haut") };
}

/**
 * @param comparables   [{ prix, statut, etat?, ressemblance 0..1, recoupe }]
 * @param etat          état de l'objet analysé
 * @param reference     fiche de la cote { revente: [bas, juste, haut], fiab }
 * @param estimation    première idée de l'IA { bas, juste, haut }, déjà ajustée à l'état vu sur la photo
 * @param ancien        objet ancien ou de collection : le prix du neuf ne le concerne pas
 * @param rabaisAnnonce part du prix demandé réellement obtenue
 * @returns null si rien ne permet de donner un prix
 */
export function calculerPrix({ comparables = [], etat = "bon", reference, estimation, ancien = false, rabaisAnnonce = STATUTS.annonce.facteur }) {
  const fiche = triplet(reference?.revente);
  const idee = triplet(estimation);
  const ancres = [];
  if (fiche) {
    const k = effet(etat);
    ancres.push({ bas: fiche.bas * k, juste: fiche.juste * k, haut: fiche.haut * k, poids: POIDS_FICHE[reference.fiab] ?? 0.5 });
  }
  if (idee) ancres.push({ ...idee, poids: fiche ? 0.3 : 0.6 });

  const neufs = [];
  const preuves = [];
  for (const c of comparables) {
    if (!estPrix(c?.prix)) continue;
    const statut = STATUTS[c.statut] ?? STATUTS.annonce;
    if (c.statut === "neuf") { neufs.push(c); continue; }
    const ressemblance = Math.min(1, Math.max(0, c.ressemblance ?? 0.6));
    preuves.push({
      ...c,
      valeur: c.prix * (statut === STATUTS.annonce ? rabaisAnnonce : statut.facteur) * (effet(etat) / effet(c.etat)),
      poids: statut.poids * ressemblance ** 2 * (c.recoupe === false ? 0.5 : 1),
    });
  }
  const utiles = preuves.filter((p) => p.poids > 0.001);

  // Aucune preuve de marché : on s'en remet à la fiche, sinon à la première estimation.
  if (!utiles.length) {
    if (!ancres.length) return null;
    const f = melanger(fiche ? ancres.slice(0, 1) : ancres);
    return finir({ ...f, origine: fiche ? "cote" : "estimation", retenus: [], ecartes: [], neufs, force: 0, dispersion: null, mediane: null, repere: f.juste });
  }

  // Valeurs aberrantes : trop loin du centre, sur l'échelle des rapports.
  const pointsAncres = ancres.flatMap((a) => PARTS.map(([k, part]) => ({ valeur: a[k], poids: a.poids * part })));
  const tous = [...utiles, ...pointsAncres];
  const centre = quantile(tous, 0.5);
  const ecart = (p) => Math.abs(Math.log(p.valeur / centre));
  const typique = quantile(tous.map((p) => ({ valeur: Math.exp(ecart(p)), poids: p.poids })), 0.5);
  const seuil = Math.min(Math.log(6), Math.max(Math.log(2.5), 3 * 1.4826 * Math.log(typique)));
  const retenus = utiles.filter((p) => ecart(p) <= seuil);
  const ecartes = utiles.filter((p) => ecart(p) > seuil);
  const points = [...retenus, ...pointsAncres.filter((p) => ecart(p) <= seuil)];

  const force = retenus.reduce((s, p) => s + p.poids, 0);
  let bas = quantile(points, 0.25);
  let juste = quantile(points, 0.5);
  let haut = quantile(points, 0.75);

  // Peu de preuves : la fourchette ne doit pas paraître plus sûre qu'elle ne l'est.
  const marge = Math.min(1.5, 1 + 0.4 / Math.sqrt(Math.max(force, 0.5)));
  bas = Math.min(bas, juste / marge);
  haut = Math.max(haut, juste * marge);

  // Un objet courant encore vendu neuf ne se revend pas au prix du neuf, sauf si de vraies ventes le prouvent.
  const ventesSolides = retenus.filter((p) => p.statut === "vendu" && p.poids >= 0.5).length >= 2;
  const memesNeufs = neufs.filter((n) => (n.ressemblance ?? 0.6) >= 0.8).map((n) => n.prix);
  if (!ancien && !ventesSolides && memesNeufs.length) {
    const plafond = Math.min(...memesNeufs) * PART_DU_NEUF;
    if (juste > plafond) {
      const k = plafond / juste;
      bas *= k; juste *= k; haut *= k;
    }
  }

  return finir({
    bas, juste, haut, origine: retenus.length ? "marche" : fiche ? "cote" : "estimation",
    retenus, ecartes, neufs, force,
    dispersion: retenus.length > 1 ? quantile(retenus, 0.75) / quantile(retenus, 0.25) : null,
    mediane: retenus.length ? quantile(retenus, 0.5) : null,
    repere: ancres.length ? ancres[0].juste : null,
  });
}

function finir(r) {
  const juste = arrondir(r.juste);
  return { ...r, bas: Math.min(arrondir(r.bas), juste), juste, haut: Math.max(arrondir(r.haut), juste) };
}
