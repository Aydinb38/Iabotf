// Du prix de revente à la décision sur le stand : où vendre, combien il reste, combien payer au plus.
import { normaliser } from "./cote.js";
import { arrondir } from "./prix.js";

/** Ce qui reste au vendeur après commission et emballage (l'envoi est payé par l'acheteur). */
export function netVendeur(prix, plateforme, envoi, emballage = {}) {
  const commission = Math.min(Math.max((prix * (plateforme.frais_pct ?? 0)) / 100, plateforme.frais_min ?? 0), plateforme.frais_max ?? Infinity);
  return prix - commission - (plateforme.frais_fixe ?? 0) - (emballage[envoi] ?? 0);
}

/**
 * Classe les endroits où vendre : d'abord ceux que la fiche conseille, puis les spécialistes, puis le meilleur net.
 * Un site peut n'accepter qu'un genre d'objets : « seulement » liste les mots qui le reconnaissent dans le nom.
 */
export function classerCanaux({ nom, cat, envoi, prix, plateformes, emballage, conseilles = [], refus = [] }) {
  const rang = (id) => (conseilles.includes(id) ? conseilles.indexOf(id) : conseilles.length + 1);
  const mots = ` ${normaliser(nom)}`;
  return plateformes
    .filter((p) => !refus.includes(p.id))
    .filter((p) => (envoi === "surplace" ? p.remise_main_propre : true))
    .filter((p) => !(p.eviter ?? []).includes(cat) || conseilles.includes(p.id))
    .filter((p) => !p.seulement || conseilles.includes(p.id) || p.seulement.some((m) => mots.includes(` ${m}`)))
    .filter((p) => prix >= (p.prix_min ?? 0))
    .map((p) => ({ ...p, net: netVendeur(prix, p, envoi, emballage), specialiste: (p.ideal ?? []).includes(cat), conseille: conseilles.includes(p.id) }))
    .sort((a, b) => rang(a.id) - rang(b.id) || b.specialiste - a.specialiste || b.net - a.net);
}

/** Prix d'achat à ne pas dépasser. Moins on est sûr du prix, plus on part bas. */
export function prixMaximum({ prix, confiance, net, reglages }) {
  const prudence = confiance >= 70 ? 1 : confiance >= 45 ? (prix.bas + prix.juste) / 2 / prix.juste : prix.bas / prix.juste;
  const base = net * prudence;
  const max = Math.min(base / reglages.coef, base - reglages.beneficeMin);
  return max >= 0.5 ? arrondiBas(max) : 0;
}

function arrondiBas(v) {
  const a = arrondir(v);
  if (a <= v) return a;
  const pas = v < 5 ? 0.5 : v < 50 ? 1 : v < 200 ? 5 : v < 1000 ? 10 : 50;
  return Math.max(0, a - pas);
}

// On négocie facilement jusqu'à 40 % sur un vide-grenier ; au-delà, mieux vaut passer son chemin.
const NEGOCIABLE = 0.6;

/**
 * @param demande  prix demandé par le vendeur ; absent si l'on ne sait pas
 * @param avis     "laisse" : mauvais achat même donné (un piano coûte plus à déplacer qu'il ne rapporte) ;
 *                 "gratuit" : à prendre seulement s'il est donné ; "verifie" : un contrôle à faire avant de payer
 * @returns { verdict: "fonce" | "verifie" | "negocie" | "laisse" | "plafond", achatMax, benefice, raison }
 */
export function decider({ prix, confiance, net, demande, reglages, avis }) {
  const mauvaisAchat = avis === "laisse" || (avis === "gratuit" && demande !== 0);
  const achatMax = mauvaisAchat || avis === "gratuit" ? 0 : prixMaximum({ prix, confiance, net, reglages });
  const connu = typeof demande === "number" && Number.isFinite(demande) && demande >= 0;
  const benefice = Math.round((net - (connu ? demande : achatMax)) * 100) / 100;
  const rendre = (verdict, raison) => ({ verdict: verdict === "fonce" && avis === "verifie" ? "verifie" : verdict, raison, achatMax, benefice });
  if (mauvaisAchat) return rendre("laisse", "mauvais_achat");

  if (connu && demande === 0) return net >= reglages.beneficeMin ? rendre("fonce", "gratuit") : rendre("laisse", "sans_valeur");
  // Rien à payer, mais pourquoi ? Son prix est trop mal connu pour prendre un risque, ou il se vendrait trop peu.
  if (achatMax <= 0) return rendre("laisse", confiance < 45 && prixMaximum({ prix, confiance: 100, net, reglages }) > 0 ? "incertain" : "sans_valeur");
  if (!connu) return rendre("plafond", "prix_inconnu");
  if (demande <= achatMax) return rendre("fonce", "marge");
  if (achatMax >= demande * NEGOCIABLE) return rendre("negocie", "trop_cher");
  return rendre("laisse", "trop_cher");
}
