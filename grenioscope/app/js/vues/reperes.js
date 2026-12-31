// Repères : mes règles d'achat, les frais des sites, la loi en bref, et comment l'appli calcule.
import { euros, h, liensSources, lireMontant, saisieEuros } from "../dom.js";
import { REGLES_PERDUES, zone } from "./composants.js";

const SUPPORTS = {
  compte: "Ton carnet est rangé dans ton espace privé Claude. Tu le retrouves sur tous tes appareils.",
  injoignable: "Le carnet de ton compte est injoignable. Ce que tu notes reste dans ce navigateur, et rejoindra ton compte quand tu ouvriras l'appli en étant connecté à Claude.",
  navigateur: "Ici, ton compte ne peut rien garder : ton carnet reste dans ce navigateur, et tu ne le verras pas sur tes autres appareils. Pense à l'exporter de temps en temps.",
  appareil: "Ton carnet est gardé dans ce navigateur, pour cette adresse seulement : si elle change, il paraît vide. Pense à l'exporter de temps en temps.",
  memoire: "Ton carnet ne peut pas être gardé ici : il disparaîtra à la fermeture. Exporte-le avant de partir.",
};

const pourcent = (n) => `${n.toLocaleString("fr-FR")} %`;

export function vueReperes(app) {
  const benefice = h("input", { id: "benefice", inputmode: "decimal", autocomplete: "off", onchange: (e) => { const v = lireMontant(e.target.value); if (v === undefined) e.target.value = saisieEuros(app.reglages.beneficeMin); else app.regler({ beneficeMin: v }); } });
  const coef = h("select", { id: "coef", onchange: (e) => app.regler({ coef: Number(e.target.value) }) }, [[1.5, "une fois et demie"], [2, "deux fois"], [3, "trois fois"], [4, "quatre fois"]].map(([v, t]) => h("option", { value: v }, `${t} le prix payé`)));
  const auto = h("input", { id: "auto", type: "checkbox", onchange: (e) => app.regler({ rechercheAuto: e.target.checked }) });

  /** Les réglages du compte peuvent arriver après l'écran : on les recopie, sauf dans le champ où l'on écrit. */
  function relire() {
    const { coef: fois, beneficeMin, rechercheAuto } = app.reglages;
    if (document.activeElement !== benefice) benefice.value = saisieEuros(beneficeMin);
    if (document.activeElement !== coef) coef.value = String(fois);
    auto.checked = rechercheAuto;
  }

  const frais = zone(h("section", { class: "carte" }), () => (app.plateformes.length ? app.plateformes : null), (sites) => [
    h("h2", null, "Ce que prennent les sites"),
    h("p", { class: "note" }, `Pour un vendeur particulier. Vérifié le ${app.verifieLe.split("-").reverse().join("/")}.`),
    h("ul", { class: "liste frais" }, sites.map((s) => {
      const parts = s.rachat ? ["Rachat", `tu touches environ ${pourcent(100 - s.frais_pct)} du prix`]
        : [s.frais_pct && pourcent(s.frais_pct), s.frais_fixe && `et ${euros(s.frais_fixe)}`, s.frais_min && `au moins ${euros(s.frais_min)}`].filter(Boolean);
      return h("li", null, h("span", { class: "nom" }, h("b", null, s.nom), h("small", null, s.conseil), s.refuse && h("small", null, h("b", null, "Refuse : "), `${s.refuse}.`), h("small", null, "Source : ", liensSources(s.sources), s.certitude === "incertain" ? " (à confirmer)" : "")), h("span", { class: "net" }, h("b", null, parts[0] ?? "Gratuit"), parts.length > 1 && h("small", null, parts.slice(1).join(", "))));
    })),
  ]);

  const loi = zone(h("section", { class: "carte" }), () => (app.loi.length ? app.loi : null), (regles) => [
    h("h2", null, "La loi en bref"),
    h("p", { class: "note" }, "Un résumé pour t'orienter, pas un conseil juridique."),
    regles.map((r) => h("details", null, h("summary", null, r.titre), h("p", null, r.texte), h("p", { class: "note" }, "Source : ", liensSources([r.source]), r.certitude === "incertain" ? " (à confirmer)" : ""))),
  ]);

  const rangement = zone(h("p", { class: "note claire" }), () => (app.carnet.etat === "injoignable" ? "injoignable" : app.stockage?.support ?? null), (support) => SUPPORTS[support]);
  const perdues = zone(h("p", { class: "note claire" }), () => app.reglesPerdues, (cas) => REGLES_PERDUES[cas]);

  const el = h("div", { class: "reperes" }, h("h1", null, "Repères"),
    h("div", { class: "deux-colonnes" },
      h("div", { class: "gauche" },
        h("section", { class: "carte" }, h("h2", null, "Mes règles d'achat"), perdues.el,
          h("p", null, h("label", { for: "coef" }, "Je veux revendre au moins"), coef),
          h("p", null, h("label", { for: "benefice" }, "Et gagner au minimum"), h("span", { class: "avec-euro" }, benefice, "€")),
          h("p", { class: "coche" }, auto, h("label", { for: "auto" }, "Chercher les prix sur le web dès qu'un objet en vaut la peine")),
          h("p", { class: "note" }, "Le prix d'achat maximum suit ces règles, frais et emballage déduits.")),
        h("section", { class: "carte" }, h("h2", null, "Comment je trouve un prix"),
          h("ol", { class: "etapes" },
            h("li", null, h("b", null, "Je reconnais l'objet"), " et je donne tout de suite un premier prix : l'avis de la cote et le mien, faits chacun de leur côté."),
            h("li", null, h("b", null, "Je cherche des ventes réelles"), " et des annonces sur le web, avec leurs liens."),
            h("li", null, h("b", null, "Je contrôle"), " : assez de prix ? de vraies ventes ? des prix qui se tiennent ? des pages retrouvées ?"),
            h("li", null, h("b", null, "Si un contrôle rate, je recommence"), " avec une recherche qui vise ce point précis. Trois tours au plus, et tu peux arrêter quand tu veux.")),
          h("p", { class: "note" }, "Ce sont des estimations. Pour un bijou, un tableau ou un objet rare, demande l'avis d'un commissaire-priseur : l'estimation est souvent gratuite.")),
        rangement.el),
      h("div", { class: "droite" }, frais.el, loi.el)));

  return { el, maj() { relire(); perdues.maj(); frais.maj(); loi.maj(); rangement.maj(); } };
}
