// Toute une table sur une photo : chaque objet repéré porte un numéro et son prix.
import { h, icone } from "../dom.js";
import { etiquette, zone } from "./composants.js";
import { attenteReconnaissance } from "./resultat.js";

export function vueTable(e, app) {
  const attente = attenteReconnaissance(e, app);
  const ouvrir = (i) => app.analyserDeLaTable(e.objets[i], e);

  // Un objet déjà regardé de près affiche son prix à jour.
  const aJour = (o) => { const suite = app.enquetes.get(o.enquete); return suite?.objet ? { objet: { ...suite.objet, cadre: o.objet.cadre }, bilan: suite.bilan } : o; };

  const contenu = zone(h("div"), () => (e.etape === "table" ? { objets: e.objets.map(aJour), image: e.photos[0]?.url } : null), ({ objets, image }) => {
    const total = objets.reduce((s, o) => s + (o.bilan.prix?.juste ?? 0), 0);
    return [
      h("h1", null, objets.length > 1 ? `${objets.length} objets repérés` : "Un objet repéré"),
      h("p", { class: "sous-titre" }, total ? "Du plus cher au moins cher. Touche un objet pour chercher ses vrais prix." : "Touche un objet pour chercher ses vrais prix."),
      h("div", { class: "deux-colonnes" },
        image && h("figure", { class: "table-photo" }, h("img", { src: image, alt: "La table photographiée" }),
          objets.map(({ objet, bilan }, i) => objet.cadre && h("button", { type: "button", class: `reperage ${objet.cadre.x + objet.cadre.l / 2 > 0.6 ? "a-gauche" : ""}`, style: { left: `${100 * (objet.cadre.x + objet.cadre.l / 2)}%`, top: `${100 * (objet.cadre.y + objet.cadre.h / 2)}%` }, "aria-label": `${i + 1}. ${objet.nom}`, onclick: () => ouvrir(i) },
            h("b", null, i + 1), bilan.prix && etiquette(bilan.prix.juste)))),
        h("ol", { class: "liste reperes-table" }, objets.map(({ objet, bilan }, i) => h("li", null, h("button", { type: "button", onclick: () => ouvrir(i) },
          h("b", { class: "numero" }, i + 1),
          h("span", { class: "nom" }, h("b", null, objet.nom), h("small", null, bilan.prix ? `de ${bilan.prix.bas.toLocaleString("fr-FR")} à ${bilan.prix.haut.toLocaleString("fr-FR")} €${objet.confiance < 60 ? ", à vérifier" : ""}` : "prix inconnu"), objet.alerte && h("small", { class: "alerte-courte" }, icone("attention", 16), objet.alerte.texte)),
          etiquette(bilan.prix?.juste)))))),
    ];
  });
  return { el: h("article", { class: "table" }, h("a", { class: "retour", href: "#analyser" }, icone("retour", 20), "Retour"), attente.el, contenu.el), maj() { attente.maj(); contenu.maj(); } };
}
