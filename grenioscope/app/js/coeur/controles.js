// Contrôles qualité d'un prix. C'est du code qui juge, pas l'IA : la boucle s'arrête quand tout passe.
// ok : true (réussi), false (raté, on peut y remédier), null (pas encore évaluable).
export const SEUILS = { identification: 60, preuves: 3, force: 1.2, dispersion: 2.5, eclatement: 5, contestes: 0.5, ecartRepere: 2.5, desaccord: 2, sources: 0.5 };

const euros = (v) => `${Number.isInteger(v) ? v : v.toFixed(2).replace(".", ",")} €`;
const pluriel = (n, mot) => `${n} ${mot}${n > 1 ? "s" : ""}`;
const peser = (liste) => liste.reduce((s, c) => s + c.poids, 0);

/** Prix que le calcul a mis de côté tout seul, quand ils pèsent assez pour annoncer deux versions du même objet. */
export function contestes({ retenus, ecartes, force }, seuil = SEUILS.contestes) {
  const rejetes = ecartes.filter((c) => !c.ecarte);
  return retenus.length && peser(rejetes) >= seuil * force ? rejetes : [];
}

/** @param confirme un deuxième avis a déjà cherché à contredire ces prix et n'y est pas arrivé */
export function controler({ identification, prix, confirme = false }) {
  const retenus = prix?.retenus ?? [];
  const n = retenus.length;
  const ventes = retenus.filter((c) => c.statut === "vendu" || c.statut === "cote").length;
  const recoupes = retenus.filter((c) => c.recoupe !== false).length;
  const repere = prix?.repere ?? null;
  const ecart = n && repere ? Math.max(prix.mediane / repere, repere / prix.mediane) : null;
  const autres = prix ? contestes(prix) : [];
  const montants = [...retenus, ...autres].map((c) => c.prix);

  const liste = [
    {
      id: "identification",
      ok: identification >= SEUILS.identification,
      bon: "Objet bien reconnu",
      mauvais: "Objet pas reconnu avec certitude",
    },
    {
      id: "preuves",
      ok: n >= SEUILS.preuves && prix.force >= SEUILS.force,
      bon: `${pluriel(n, "prix comparable")} trouvés`,
      mauvais: n === 0 ? "Aucun prix comparable trouvé" : n < SEUILS.preuves ? `Seulement ${n} prix comparable${n > 1 ? "s" : ""}` : "Prix trouvés trop peu ressemblants",
    },
    {
      id: "ventes",
      ok: n ? ventes > 0 : null,
      bon: ventes > 1 ? `Dont ${ventes} ventes conclues ou cotes` : "Dont une vente conclue ou une cote",
      mauvais: "Que des prix demandés, aucune vente conclue",
    },
    {
      id: "accord",
      ok: autres.length ? false : prix?.dispersion ? prix.dispersion <= SEUILS.dispersion : null,
      bon: "Les prix se tiennent",
      mauvais: n ? `Prix très écartés, de ${euros(Math.min(...montants))} à ${euros(Math.max(...montants))}` : "",
    },
    {
      id: "coherence",
      ok: ecart === null ? null : ecart <= SEUILS.ecartRepere || confirme,
      bon: ecart > SEUILS.ecartRepere ? "Loin de notre repère, mais confirmé par un deuxième avis" : "En accord avec notre repère",
      mauvais: repere ? `Loin de notre repère (${euros(Math.round(repere))})` : "",
    },
    {
      id: "sources",
      ok: n ? recoupes / n >= SEUILS.sources : null,
      bon: "Prix retrouvés dans les pages consultées",
      mauvais: "Prix pas assez retrouvés dans les pages consultées",
    },
  ];
  return liste.map(({ bon, mauvais, ...c }) => ({ ...c, texte: c.ok === null ? "" : c.ok ? bon : mauvais }));
}

const BONUS_FICHE = { A: 24, B: 16, C: 6 };

/** Confiance de 0 à 100 dans le prix affiché. */
export function calculerConfiance({ identification, prix, controles, reference }) {
  if (!prix) return 0;
  const rate = (id) => controles.some((c) => c.id === id && c.ok === false);
  const reconnu = 0.35 * identification;
  let note;
  if (!prix.retenus.length) {
    // Une cote qui contredit la photo ne rassure pas : l'une des deux se trompe d'objet ou de version. Une cote qui n'a pas servi non plus.
    const fiche = prix.origine === "estimation" || prix.desaccord > SEUILS.desaccord ? 0 : BONUS_FICHE[reference?.fiab] ?? 0;
    note = Math.min(reconnu + fiche, fiche ? 60 : 45);
  } else {
    const conclues = peser(prix.retenus.filter((c) => c.statut === "vendu" || c.statut === "cote")) / prix.force;
    const recoupees = peser(prix.retenus.filter((c) => c.recoupe !== false)) / prix.force;
    const quantite = Math.min(1, prix.force / 3);
    const accord = prix.dispersion ? Math.max(0, 1 - Math.log(prix.dispersion) / Math.log(4)) : 0.3;
    note = reconnu + 30 * quantite + 20 * accord + 15 * (0.6 * conclues + 0.4 * recoupees);
    if (rate("coherence")) note *= 0.8;
  }
  // « Solide » veut dire que tous les contrôles passent. « Fragile » : des prix introuvables dans les pages lues, qui ont pu être inventés,
  // des prix qui vont du simple au quintuple, ou autant de prix mis de côté que de prix gardés.
  const fragile = rate("sources") || prix.dispersion > SEUILS.eclatement || contestes(prix, 1).length > 0;
  const plafond = fragile ? 44 : controles.some((c) => c.ok === false) ? 69 : 100;
  // Un prix bien établi pour le mauvais objet ne vaut rien.
  return Math.round(Math.max(0, Math.min(plafond, note, identification + 15)));
}

export function niveauConfiance(note) {
  return note >= 70 ? "solide" : note >= 45 ? "correcte" : "fragile";
}
