// Toute une table sur une photo : chaque objet repéré porte un numéro et son prix.
import { alertesDe } from "../coeur/analyse.js";
import { euros, h, icone } from "../dom.js";
import { couleurDe, etiquette, zone } from "./composants.js";
import { attenteReconnaissance } from "./resultat.js";

/** Le conseil en quelques mots. Rien si l'objet n'a pas de prix, ou s'il est interdit : l'alerte le dit déjà. */
function conseilCourt({ demande, decision }) {
  if (!decision || decision.raison === "interdit") return "";
  if (decision.raison === "sans_valeur") return "À laisser : il se revend trop peu";
  if (decision.verdict === "plafond") return `Paie ${euros(decision.achatMax)} au plus`;
  return `Demandé ${euros(demande)} : ${{ fonce: "fonce", negocie: `propose ${euros(decision.achatMax)}`, laisse: "laisse" }[decision.verdict]}`;
}

export function vueTable(e, app) {
  const attente = attenteReconnaissance(e, app);
  const ouvrir = (i) => app.analyserDeLaTable(e.objets[i], e);

  /** Ce qu'on sait d'un objet de la table : mis à jour s'il a déjà été regardé de près, avec la décision qui va avec. */
  const regarder = (o) => {
    const suite = app.enquetes.get(o.enquete);
    const { objet, bilan, demande } = suite?.objet ? { objet: { ...suite.objet, cadre: o.objet.cadre }, bilan: suite.bilan, demande: suite.prixDemande } : { ...o, demande: o.objet.prixAffiche ?? undefined };
    const reference = app.index.parId.get(objet.fiche);
    return { objet, bilan, demande, alerte: alertesDe(objet, reference)[0], decision: app.conseil({ objet, bilan, reference, prixDemande: demande }).decision };
  };

  const contenu = zone(h("div"), () => (e.etape === "table" ? { objets: e.objets.map(regarder), image: e.photos[0]?.url } : null), ({ objets, image }) => {
    const total = objets.reduce((s, o) => s + (o.bilan.prix?.juste ?? 0), 0);
    return [
      h("h1", null, objets.length > 1 ? `${objets.length} objets repérés` : "Un objet repéré"),
      h("p", { class: "sous-titre" }, total ? "Prix de revente, du plus cher au moins cher. Touche un objet pour chercher ses vrais prix." : "Touche un objet pour chercher ses vrais prix."),
      h("div", { class: "deux-colonnes" },
        image && h("figure", { class: "table-photo" }, h("img", { src: image, alt: "La table photographiée" }),
          objets.map(({ objet, bilan, decision }, i) => objet.cadre && h("button", { type: "button", class: `reperage ${objet.cadre.x + objet.cadre.l / 2 > 0.6 ? "a-gauche" : ""}`, style: { left: `${100 * (objet.cadre.x + objet.cadre.l / 2)}%`, top: `${100 * (objet.cadre.y + objet.cadre.h / 2)}%` }, "aria-label": `${i + 1}. ${objet.nom}`, onclick: () => ouvrir(i) },
            h("b", null, i + 1), bilan.prix && etiquette(bilan.prix.juste, couleurDe(decision))))),
        h("ol", { class: "liste reperes-table" }, objets.map(({ objet, bilan, demande, alerte, decision }, i) => h("li", null, h("button", { type: "button", onclick: () => ouvrir(i) },
          h("b", { class: "numero" }, i + 1),
          h("span", { class: "nom" }, h("b", null, objet.nom), h("small", null, bilan.prix ? `de ${bilan.prix.bas.toLocaleString("fr-FR")} à ${bilan.prix.haut.toLocaleString("fr-FR")} €${objet.confiance < 60 ? ", à vérifier" : ""}` : "prix inconnu"), h("small", { class: "conseil-court" }, conseilCourt({ demande, decision })), alerte && h("small", { class: "alerte-courte" }, icone("attention", 16), alerte.texte)),
          etiquette(bilan.prix?.juste, couleurDe(decision))))))),
    ];
  });
  return { el: h("article", { class: "table" }, h("a", { class: "retour", href: "#analyser" }, icone("retour", 20), "Retour"), attente.el, contenu.el), maj() { attente.maj(); contenu.maj(); } };
}
