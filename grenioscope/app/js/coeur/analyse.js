// Assemble le moteur : du premier coup d'œil au conseil d'achat.
import { calculerPrix } from "./prix.js";
import { controler, calculerConfiance } from "./controles.js";
import { classerCanaux, decider } from "./decision.js";

/** Prix immédiat, sans recherche web : cote de référence si elle existe, sinon première estimation. */
export function premierBilan(objet, reference) {
  const prix = calculerPrix({ comparables: [], etat: objet.etat, reference, estimation: objet.estimation });
  const controles = controler({ identification: objet.confiance, prix });
  return { prix, controles, confiance: calculerConfiance({ identification: objet.confiance, prix, controles, reference }) };
}

/** Bilan recalculé quand l'utilisateur corrige l'état ou confirme l'objet : aucune nouvelle recherche. */
export function refaireBilan({ objet, reference, comparables = [], rabaisAnnonce, confirme }) {
  const prix = calculerPrix({ comparables, etat: objet.etat, ancien: objet.ancien, reference, estimation: objet.estimation, rabaisAnnonce });
  const controles = controler({ identification: objet.confiance, prix, confirme });
  return { prix, controles, confiance: calculerConfiance({ identification: objet.confiance, prix, controles, reference }) };
}

/** Où revendre, ce qu'il reste, et ce qu'il faut répondre au prix demandé. */
export function conseiller({ objet, bilan, reference, demande, reglages, plateformes, emballage }) {
  if (!bilan.prix) return { canaux: [], net: 0, decision: null };
  const canaux = classerCanaux({ cat: objet.cat, envoi: objet.envoi, prix: bilan.prix.juste, plateformes, emballage, conseilles: reference?.canaux ?? [] });
  const net = canaux[0]?.net ?? bilan.prix.juste;
  return { canaux, net, decision: decider({ prix: bilan.prix, confiance: bilan.confiance, net, demande, reglages, alerte: objet.alerte ?? reference?.alerte }) };
}
