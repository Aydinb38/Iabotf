// La cote de référence : utilisable sans Claude, et sans réseau une fois la page ouverte.
import { ALERTES, CATEGORIES } from "../coeur/categories.js";
import { chercher } from "../coeur/cote.js";
import { arrondir } from "../coeur/prix.js";
import { euros, h, icone } from "../dom.js";
import { etiquette, zone } from "./composants.js";

const PAGE = 40;
const filtre = { texte: "", cat: "", tri: "nom", nombre: PAGE }; // gardé quand on revient d'une fiche

const interdit = (f) => f.alerte?.niveau === "interdit";
const vaut = (f) => (interdit(f) ? 0 : f.revente[1]);
const marge = (f) => vaut(f) - (f.achat[0] + f.achat[1]) / 2;
const TRIS = {
  nom: ["Par nom", (a, b) => a.nom.localeCompare(b.nom, "fr")],
  prix: ["Les plus chers", (a, b) => vaut(b) - vaut(a)],
  marge: ["Les meilleures marges", (a, b) => marge(b) - marge(a)],
};

export function vueCotes(app) {
  const recherche = h("input", { id: "recherche", type: "search", autocomplete: "off", enterkeyhint: "search", placeholder: "Pyrex, Game Boy, commode…", value: filtre.texte,
    oninput: (e) => { filtre.texte = e.target.value; filtre.nombre = PAGE; liste.maj(); },
    onkeydown: (e) => { if (e.key === "Enter") recherche.blur(); } }); // la liste est déjà là : on range seulement le clavier
  const choisir = (cat) => { filtre.cat = filtre.cat === cat ? "" : cat; filtre.nombre = PAGE; familles.maj(); liste.maj(); };

  const familles = zone(h("div", { class: "puces-choix", role: "group", "aria-label": "Familles d'objets" }), () => ({ cat: filtre.cat, presentes: [...new Set(app.index.fiches.map((f) => f.cat))] }), ({ cat, presentes }) =>
    Object.entries(CATEGORIES).filter(([id]) => presentes.includes(id)).map(([id, nom]) => h("button", { type: "button", "aria-pressed": String(cat === id), onclick: () => choisir(id) }, nom)));

  const liste = zone(h("div"), () => ({ ...filtre, donnees: app.donnees, total: app.index.fiches.length }), ({ texte, cat, tri, nombre, donnees }) => {
    if (donnees === "chargement") return h("p", { class: "attente" }, "La cote arrive…");
    if (donnees === "erreur") return h("div", { class: "carte vide" }, h("h2", null, "La cote n'a pas pu se charger"), h("p", null, "Vérifie ta connexion, puis réessaie."), h("button", { type: "button", class: "bouton principal", onclick: () => location.reload() }, "Réessayer"));
    const cherche = texte.trim();
    const famille = cat ? ` dans « ${CATEGORIES[cat]} »` : "";
    const trouves = chercher(app.index, texte, { cat: cat || undefined });
    if (!cherche) trouves.sort(TRIS[tri][1]);
    if (!trouves.length) return h("div", { class: "carte vide" }, h("h2", null, `Rien pour « ${cherche} »${famille}`),
      cat ? h("button", { type: "button", class: "bouton principal", onclick: () => choisir(cat) }, icone("chercher"), "Chercher dans toute la cote")
        : [h("p", null, "Essaie un mot plus général, ou photographie l'objet : l'analyse marche aussi pour ce qui n'est pas dans la cote."), h("a", { class: "bouton principal", href: "#analyser" }, icone("photo"), "Analyser une photo")]);
    const ligne = (f) => h("li", null, h("a", { href: `#fiche-${f.id}` },
      h("span", { class: "nom" }, h("b", null, f.nom), !interdit(f) && h("small", null, `de ${euros(arrondir(f.revente[0]))} à ${euros(arrondir(f.revente[2]))}`), f.alerte && h("small", { class: "alerte-courte" }, icone("attention", 16), ALERTES[f.alerte.niveau])),
      interdit(f) ? etiquette("Interdit", "rose") : etiquette(arrondir(f.revente[1]), "jaune")));
    return [
      h("div", { class: "rangee entete-liste" }, h("p", null, `${trouves.length.toLocaleString("fr-FR")} ${trouves.length > 1 ? "objets" : "objet"}${famille}`),
        !cherche && h("p", null, h("label", { for: "tri", class: "sr" }, "Trier"), h("select", { id: "tri", onchange: (e) => { filtre.tri = e.target.value; liste.maj(); } }, Object.entries(TRIS).map(([k, [nom]]) => h("option", { value: k, selected: k === tri }, nom))))),
      h("ul", { class: "liste fiches" }, trouves.slice(0, nombre).map(ligne)),
      trouves.length > nombre && h("button", { type: "button", class: "bouton", onclick: () => { filtre.nombre += PAGE * 2; liste.maj(); } }, `Voir la suite (${trouves.length - nombre})`),
    ];
  });

  return {
    el: h("div", { class: "cotes" }, h("h1", null, "La cote"),
      h("p", { class: "sous-titre" }, "Prix de revente entre particuliers en France, en bon état."),
      h("p", { class: "champ-recherche" }, h("label", { for: "recherche", class: "sr" }, "Chercher un objet"), icone("chercher"), recherche), familles.el, liste.el),
    maj() { familles.maj(); liste.maj(); },
  };
}
