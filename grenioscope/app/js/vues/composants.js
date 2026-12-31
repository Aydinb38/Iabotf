// Morceaux d'écran partagés.
import { ETATS } from "../coeur/categories.js";
import { niveauConfiance } from "../coeur/controles.js";
import { euros, h, icone, lireMontant, saisieEuros } from "../dom.js";

/** Zone redessinée seulement quand ce qu'elle montre a changé : la saisie en cours n'est jamais perdue. */
export function zone(el, lire, dessiner) {
  let avant;
  return {
    el,
    maj() {
      const v = lire();
      const cle = JSON.stringify(v) ?? "";
      if (cle === avant) return;
      avant = cle;
      const contenu = v === null || v === undefined ? [] : [dessiner(v)].flat(Infinity).filter(Boolean);
      el.hidden = !contenu.length;
      el.replaceChildren(...contenu);
    },
  };
}

/** Bouton « photo » : ouvre l'appareil sur téléphone, le choix d'un fichier sur ordinateur. */
export function boutonPhoto({ id, texte, dessin = "photo", classe = "bouton", appareil = true, surFichier }) {
  return h("label", { class: classe },
    h("input", { type: "file", id, accept: "image/*", capture: appareil ? "environment" : null, onchange: (e) => {
      const [fichier] = e.target.files;
      e.target.value = "";
      if (fichier) surFichier(fichier);
    } }),
    dessin && icone(dessin), h("span", null, texte));
}

export const etiquette = (prix, classe = "") => h("span", { class: `prix ${classe}` }, prix === undefined || prix === null ? "?" : euros(prix));

const ORIGINES = { cote: "d'après la cote", deux_avis: "cote et première estimation", estimation: "première estimation" };
const NOMS_CONFIANCE = { solide: "Prix solide", correcte: "Prix à peu près sûr", fragile: "Prix fragile" };

function phraseVerdict({ decision, net }, demande) {
  const { verdict, raison, achatMax, benefice } = decision;
  const reste = (n) => (n >= 1 ? euros(Math.round(n)) : "presque rien");
  if (raison === "interdit") return ["Laisse", "La vente de cet objet est interdite."];
  if (raison === "gratuit") return ["Prends-le", `C'est gratuit et ça se revend : environ ${reste(benefice)} pour toi.`];
  if (raison === "sans_valeur") return ["Laisse", "Il se revend trop peu pour que ça vaille le coup."];
  if (verdict === "plafond") return [`${euros(achatMax)} maximum`, `C'est ton prix d'achat à ne pas dépasser. Il te restera environ ${reste(net - achatMax)} après la revente.`];
  if (verdict === "fonce") return ["Fonce", `À ${euros(demande)}, il te restera environ ${reste(benefice)} après la revente.`];
  if (verdict === "negocie") return ["Négocie", `Propose ${euros(achatMax)}. Il te restera environ ${reste(net - achatMax)} après la revente.`];
  return ["Laisse", `Trop cher : il faudrait descendre à ${euros(achatMax)}.`];
}

const COULEURS = { fonce: "vert", negocie: "orange", laisse: "rose", plafond: "jaune" };
export const couleurDe = (decision) => COULEURS[decision?.verdict] ?? "blanc";

/** Les prix trouvés, sur une échelle où doubler compte toujours autant (5 → 10 comme 50 → 100). */
function bande(prix) {
  const points = prix.retenus.map((c) => ({ v: c.valeur, conclu: c.statut === "vendu" || c.statut === "cote", titre: `${c.titre} : ${euros(c.prix)}` }));
  const toutes = [prix.bas, prix.haut, ...points.map((p) => p.v)];
  const min = Math.min(...toutes) / 1.15;
  const max = Math.max(...toutes) * 1.15;
  const x = (v) => `${(100 * Math.log(v / min)) / Math.log(max / min)}%`;
  const conclus = points.filter((p) => p.conclu).length;
  return [
    h("div", { class: "bande", role: "img", "aria-label": `De ${euros(prix.bas)} à ${euros(prix.haut)}, prix juste ${euros(prix.juste)}.${points.length ? ` ${points.length} prix trouvés.` : ""}` },
      h("i", { class: "plage", style: { left: x(prix.bas), right: `calc(100% - ${x(prix.haut)})` } }),
      h("i", { class: "juste", style: { left: x(prix.juste) } }),
      points.map((p) => h("i", { class: p.conclu ? "point plein" : "point", style: { left: x(p.v) }, title: p.titre }))),
    conclus > 0 && conclus < points.length && h("p", { class: "legende" }, h("i", { class: "point plein" }), "vendu ou coté", h("i", { class: "point" }), "en annonce"),
  ];
}

/** L'affichette fluo : le prix, puis la décision. Sa couleur dit le verdict. */
export function affiche(e, app) {
  const el = h("section", { class: "affiche" });
  const champ = h("input", { id: "prix-demande", inputmode: "decimal", autocomplete: "off", placeholder: "10", value: saisieEuros(e.prixDemande),
    oninput: (ev) => { e.prixDemande = lireMontant(ev.target.value); app.actualiser(); } });
  const lu = zone(h("small"), () => (e.prixDemande !== undefined && e.prixDemande === e.objet.prixAffiche ? true : null), () => "lu sur l'étiquette");
  const etat = h("select", { id: "etat-objet", onchange: (ev) => e.changerEtat(ev.target.value) }, Object.entries(ETATS).map(([k, v]) => h("option", { value: k }, v)));

  const lire = () => ({ bilan: e.bilan, objet: e.objet, demande: e.prixDemande, reglages: app.reglages, reference: e.reference?.id, frais: app.plateformes.length });
  const haut = zone(h("div"), () => ({ ...lire(), demande: null }), ({ bilan, objet }) => {
    const { prix, confiance } = bilan;
    const traits = [objet.marque, objet.modele, objet.taille, objet.epoque, objet.matiere].filter((t) => t && !objet.nom.toLowerCase().includes(t.toLowerCase()));
    const niveau = niveauConfiance(confiance);
    const origine = !prix ? "" : prix.origine === "marche" ? `${prix.retenus.length} prix trouvé${prix.retenus.length > 1 ? "s" : ""}` : ORIGINES[prix.origine];
    return [
      h("h1", null, objet.nom),
      traits.length > 0 && h("p", { class: "traits" }, traits.join(", ")),
      objet.piste && h("p", { class: "traits" }, h("b", null, `Peut-être ${objet.piste}`), ", à confirmer sur l'objet"),
      prix ? [
        h("div", { class: "montant" },
          h("p", null, h("span", { class: "sr" }, "Se revend environ "), etiquette(prix.juste, "geant")),
          h("p", { class: `confiance ${niveau}` }, h("b", null, NOMS_CONFIANCE[niveau]), h("span", null, origine), h("meter", { min: 0, max: 100, value: confiance, "aria-label": "Confiance" }), h("span", null, `${confiance} sur 100`))),
        bande(prix),
        h("dl", { class: "fourchette" }, h("div", null, h("dt", null, "Vente rapide"), h("dd", null, euros(prix.bas))), h("div", null, h("dt", null, "Prix juste"), h("dd", null, euros(prix.juste))), h("div", null, h("dt", null, "En patientant"), h("dd", null, euros(prix.haut)))),
        objet.quantite > 1 && h("p", null, `Prix pour les ${objet.quantite} pièces ensemble.`),
      ] : h("p", { class: "sans-prix" }, "Pas assez d'indices pour donner un prix. Ajoute une photo, ou précise ce que c'est."),
    ];
  });
  const verdict = zone(h("div", { class: "verdict", role: "status" }), lire, () => {
    const conseil = app.conseil(e);
    el.dataset.couleur = couleurDe(conseil.decision);
    if (!conseil.decision) return null;
    const [mot, phrase] = phraseVerdict(conseil, e.prixDemande);
    return [h("strong", null, mot), h("p", null, phrase)];
  });

  el.append(haut.el, h("div", { class: "decision" }, verdict.el,
    h("div", { class: "champs" },
      h("p", null, h("label", { for: "prix-demande" }, "Prix demandé"), h("span", { class: "avec-euro" }, champ, "€"), lu.el),
      h("p", null, h("label", { for: "etat-objet" }, "État"), etat))));
  return {
    el,
    maj() {
      haut.maj(); verdict.maj(); lu.maj();
      if (etat.value !== e.objet.etat) etat.value = e.objet.etat;
      if (lireMontant(champ.value) !== e.prixDemande) champ.value = saisieEuros(e.prixDemande); // une nouvelle photo a pu montrer l'étiquette
    },
  };
}
