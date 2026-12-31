import { h, icone } from "./dom.js";
import { creerApp } from "./app.js";
import { vueAccueil } from "./vues/accueil.js";
import { vueResultat } from "./vues/resultat.js";
import { vueTable } from "./vues/table.js";
import { vueCotes } from "./vues/cotes.js";
import { vueCarnet } from "./vues/carnet.js";
import { vueReperes } from "./vues/reperes.js";

const ONGLETS = [["analyser", "Analyser", "photo"], ["cotes", "Cotes", "chercher"], ["carnet", "Carnet", "carnet"], ["reperes", "Repères", "reperes"]];

function demarrer(memo) {
  const ecran = document.getElementById("ecran");
  document.getElementById("barre").append(...ONGLETS.map(([id, nom, dessin]) => h("a", { href: `#${id}` }, icone(dessin), nom)));

  let vue = null;
  let prevu = false;
  const app = creerApp(memo ?? {}, () => {
    // Plusieurs changements à la suite ne redessinent l'écran qu'une fois.
    if (prevu) return;
    prevu = true;
    queueMicrotask(() => { prevu = false; afficher(false); });
  });

  /** Écran correspondant à l'adresse. Rend la clé de l'écran et de quoi le construire. */
  function route() {
    const nom = location.hash.slice(1);
    if (nom.startsWith("vu-")) {
      const e = app.enquetes.get(nom.slice(3));
      if (e?.mode === "table") return [`table-${e.id}`, "analyser", () => vueTable(e, app)];
      if (e) return [nom, "analyser", () => vueResultat(e, app)];
      if (app.donnees === "chargement") return ["attente", "analyser", () => ({ el: h("p", { class: "attente" }, "Je retrouve ton analyse…") })];
    }
    if (nom.startsWith("fiche-")) {
      const fiche = app.index.parId.get(nom.slice(6));
      if (fiche) return [nom, "cotes", () => vueResultat(app.depuisFiche(fiche), app)];
      if (app.donnees === "chargement") return ["attente", "cotes", () => ({ el: h("p", { class: "attente" }, "J'ouvre la cote…") })];
    }
    if (nom === "cotes") return ["cotes", "cotes", () => vueCotes(app)];
    if (nom === "carnet") return ["carnet", "carnet", () => vueCarnet(app)];
    if (nom === "reperes") return ["reperes", "reperes", () => vueReperes(app)];
    return ["analyser", "analyser", () => vueAccueil(app)];
  }

  const defilements = new Map();
  let cleActuelle = null;
  function afficher(navigation) {
    const [cle, onglet, construire] = route();
    if (cle === cleActuelle) { vue.maj?.(); return; }
    if (cleActuelle) defilements.set(cleActuelle, window.scrollY);
    vue?.fermer?.();
    app.precedente = cleActuelle; // « Retour » ramène d'où l'on vient
    cleActuelle = cle;
    vue = construire();
    ecran.replaceChildren(vue.el);
    vue.maj?.();
    for (const a of document.querySelectorAll(".onglets a, .barre a")) {
      if (a.hash === `#${onglet}`) a.setAttribute("aria-current", "page");
      else a.removeAttribute("aria-current");
    }
    window.scrollTo(0, defilements.get(cle) ?? 0);
    if (navigation) {
      const titre = ecran.querySelector("h1");
      titre?.setAttribute("tabindex", "-1");
      titre?.focus({ preventScroll: true });
    }
  }

  // Suivre un lien vers une fiche ouvre un autre exemplaire ; « précédent » retrouve celui qu'on a laissé.
  document.addEventListener("click", (e) => {
    const lien = e.target.closest?.("a")?.getAttribute("href");
    if (lien?.startsWith("#fiche-")) app.nouvelExemplaire(lien.slice(7));
  });
  addEventListener("hashchange", () => afficher(true));
  afficher(false);
  window.claude?.hot?.snapshot?.(() => app.memo());
}

if (window.claude?.hot?.ready) window.claude.hot.ready(demarrer);
else demarrer(window.claude?.hot?.data ?? {});
