// Assemble le moteur : du premier coup d'œil au conseil d'achat.
import { ALERTES } from "./categories.js";
import { calculerPrix } from "./prix.js";
import { controler, calculerConfiance } from "./controles.js";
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

/** Où revendre, ce qu'il reste, et ce qu'il faut répondre au prix demandé. */
export function conseiller({ objet, bilan, reference, demande, reglages, plateformes, emballage }) {
  if (!bilan.prix) return { canaux: [], refus: [], net: 0, decision: null };
  const refus = plateformes.filter((p) => objet.refus?.includes(p.id) || reference?.refus?.includes(p.id));
  const canaux = classerCanaux({ cat: objet.cat, envoi: objet.envoi, prix: bilan.prix.juste, plateformes, emballage, conseilles: reference?.canaux, refus: refus.map((p) => p.id) });
  const net = canaux[0]?.net ?? bilan.prix.juste;
  const interdit = alertesDe(objet, reference)[0]?.niveau === "interdit";
  return { canaux, refus: refus.map((p) => p.nom), net, decision: decider({ prix: bilan.prix, confiance: bilan.confiance, net, demande, reglages, interdit }) };
}
