// Assemble le moteur : du premier coup d'œil au conseil d'achat.
import { ALERTES } from "./categories.js";
import { calculerPrix } from "./prix.js";
import { SEUILS, controler, calculerConfiance } from "./controles.js";
import { classerCanaux, decider } from "./decision.js";

/** Prix immédiat, sans recherche web : la cote si elle connaît l'objet, et l'estimation de Claude. */
export function premierBilan(objet, reference) {
  const prix = calculerPrix({ comparables: [], etat: objet.etat, quantite: objet.quantite, reference, estimation: objet.estimation });
  const controles = controler({ identification: objet.confiance, prix });
  return { prix, controles, confiance: calculerConfiance({ identification: objet.confiance, prix, controles, reference }) };
}

/** Bilan recalculé quand l'utilisateur corrige l'état ou confirme l'objet : aucune nouvelle recherche. */
export function refaireBilan({ objet, reference, comparables = [], rabaisAnnonce, confirme }) {
  const prix = calculerPrix({ comparables, etat: objet.etat, quantite: objet.quantite, ancien: objet.ancien, reference, estimation: objet.estimation, rabaisAnnonce });
  const controles = controler({ identification: objet.confiance, prix, confirme });
  return { prix, controles, confiance: calculerConfiance({ identification: objet.confiance, prix, controles, reference }) };
}

/** Alertes de Claude et de la cote réunies : la plus grave d'abord, une seule par niveau. */
export function alertesDe(objet, reference) {
  const toutes = [objet.alerte, reference?.alerte].filter(Boolean);
  return Object.keys(ALERTES).map((niveau) => toutes.find((a) => a.niveau === niveau)).filter(Boolean);
}

export const estInterdit = (objet, reference) => alertesDe(objet, reference)[0]?.niveau === "interdit";

/** Ce qu'il faut contrôler avant de payer, même quand le prix est bon. Rien si tout est clair. */
function prudenceDe({ objet, bilan, reference, demande }) {
  if (alertesDe(objet, reference).some((a) => a.niveau === "copie")) return "copie"; // marque très copiée
  if (reference?.avis === "verifie") return "controle"; // par exemple dangereux s'il est trop vieux
  if (demande === 0) return null; // donné : se tromper d'objet ou de prix ne coûte rien
  if (objet.confiance < SEUILS.identification) return "doute";
  return bilan.prix.neuf?.plafonne === false ? "neuf" : null; // vendu neuf bien moins cher que les annonces d'occasion
}

/** Où revendre, ce qu'il reste, et ce qu'il faut répondre au prix demandé. */
export function conseiller({ objet, bilan, reference, demande, reglages, plateformes, emballage }) {
  const interdit = estInterdit(objet, reference);
  // Aider à vendre ce que la loi interdit de vendre : jamais, même avec un prix.
  if (interdit || !bilan.prix) return { canaux: [], refus: [], net: 0, decision: interdit ? { verdict: "laisse", raison: "interdit", achatMax: 0, benefice: 0 } : null };
  const refus = plateformes.filter((p) => objet.refus?.includes(p.id) || reference?.refus?.includes(p.id));
  const canaux = classerCanaux({ nom: objet.nom, cat: objet.cat, envoi: objet.envoi, prix: bilan.prix.juste, plateformes, emballage, conseilles: reference?.canaux, refus: refus.map((p) => p.id) });
  const net = canaux[0]?.net ?? bilan.prix.juste;
  const prudence = prudenceDe({ objet, bilan, reference, demande });
  const decision = decider({ prix: bilan.prix, confiance: bilan.confiance, net, demande, reglages, avis: reference?.avis ?? (prudence && "verifie") });
  return { canaux, refus: refus.map((p) => p.nom), net, decision: { ...decision, prudence } };
}
