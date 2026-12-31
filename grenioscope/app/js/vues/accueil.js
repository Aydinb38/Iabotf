import { dateCourte, h, icone, lireMontant } from "../dom.js";
import { boutonPhoto, couleurDe, etiquette, occupe, prixAffiche, zone } from "./composants.js";
import { etal } from "./etal.js";

const ETAPES = { attente: "Connexion…", reconnaissance: "Je regarde…", recherche: "Je cherche les prix…" };

export function vueAccueil(app) {
  const dessin = etal(app);
  const saisie = h("textarea", { id: "description", rows: 2, placeholder: "Lampe d'atelier Jieldé grise, deux bras", value: app.brouillon.description, oninput: (e) => { app.brouillon.description = e.target.value; } });
  const prix = h("input", { id: "prix-vu", inputmode: "decimal", autocomplete: "off", placeholder: "15", value: app.brouillon.prix, oninput: (e) => { app.brouillon.prix = e.target.value; } });
  const erreur = h("p", { class: "erreur", role: "alert" });

  const photo = (mode) => (fichier) => app.analyserPhoto(fichier, mode);
  const envoyer = (e) => {
    e.preventDefault();
    const texte = saisie.value.trim();
    if (texte.length < 3) { erreur.textContent = "Écris au moins ce que c'est."; saisie.focus(); return; }
    app.analyserTexte(texte, lireMontant(prix.value));
  };

  const avecClaude = h("div", { class: "saisie" },
    h("div", { class: "photos" },
      boutonPhoto({ id: "photo-objet", texte: "Photographier un objet", classe: "bouton principal", surFichier: photo("objet") }),
      boutonPhoto({ id: "photo-table", texte: "Scanner une table entière", dessin: "table", surFichier: photo("table") })),
    h("p", { class: "ou" }, "Tu as déjà la photo ? ", boutonPhoto({ id: "photo-galerie", texte: "Choisis-la", dessin: null, classe: "lien", appareil: false, surFichier: photo("objet") })),
    h("form", { class: "carte description", novalidate: true, onsubmit: envoyer },
      h("p", null, h("label", { for: "description" }, "Ou décris l'objet"), saisie),
      h("div", { class: "rangee" },
        h("p", null, h("label", { for: "prix-vu" }, "Prix demandé, si tu le sais"), h("span", { class: "avec-euro" }, prix, "€")),
        h("button", { class: "bouton principal" }, "Estimer")),
      erreur));

  const sansClaude = h("div", { class: "carte", hidden: true },
    h("h2", null, "L'analyse par photo n'est pas disponible ici"),
    h("p", null, "Elle a besoin de Claude. En attendant, la cote fonctionne : cherche l'objet, choisis son état, et tu as son prix et ta limite d'achat."),
    h("div", { class: "rangee" }, h("a", { class: "bouton principal", href: "#cotes" }, icone("chercher"), "Chercher dans la cote"),
      h("button", { type: "button", class: "bouton discret", onclick: () => location.reload() }, "Réessayer")));
  const aide = zone(h("p", { class: "aide" }), () => app.donnees === "erreur", (absente) => (absente ? "La cote n'a pas pu se charger, mais l'analyse marche quand même." : "Prix de revente tirés de la cote. Touche un objet pour voir sa fiche."));

  const vus = zone(h("section", { class: "vus" }), () => {
    const liste = app.recentes().filter((e) => e.etape !== "vide").slice(0, 15);
    return liste.length ? liste.map((e) => {
      const { decision } = e.bilan ? app.conseil(e) : {};
      return {
        id: e.id, image: e.miniature, prix: prixAffiche({ bilan: e.bilan, decision }), couleur: couleurDe(decision, occupe(e)), creeLe: e.creeLe,
        nom: e.objet?.nom ?? (e.mode === "table" ? (e.objets.length ? `Table : ${e.objets.length} objet${e.objets.length > 1 ? "s" : ""}` : "Table") : e.description || "Objet"),
        note: ETAPES[e.etape] ?? (["erreur", "arretee"].includes(e.etape) ? "À réessayer" : ""),
      };
    }) : null;
  }, (liste) => [
    h("h2", null, "Vus récemment"),
    h("ul", { class: "liste" }, liste.map((v) => h("li", null, h("a", { href: `#vu-${v.id}` },
      v.image ? h("img", { src: v.image, alt: "", width: 52, height: 52 }) : h("span", { class: "sans-photo" }, icone("chercher")),
      h("span", { class: "nom" }, h("b", null, v.nom), h("small", null, v.note || dateCourte(jour(v.creeLe)))),
      v.prix !== undefined && etiquette(v.prix, v.couleur)),
    h("button", { type: "button", class: "rond", "aria-label": `Oublier ${v.nom}`, onclick: () => app.oublierVu(app.enquetes.get(v.id)) }, icone("non", 20))))),
  ]);

  const el = h("div", { class: "accueil" },
    h("section", { class: "devant" }, h("h1", null, "Combien ça se revend ?"), dessin.el, aide.el),
    h("div", { class: "comptoir" }, avecClaude, sansClaude, vus.el));

  // Sur ordinateur : on peut aussi déposer ou coller une photo.
  const deposer = (e) => {
    const fichier = [...((e.dataTransfer ?? e.clipboardData)?.files ?? [])].find((f) => f.type.startsWith("image/"));
    if (!fichier) return;
    e.preventDefault();
    photo("objet")(fichier);
  };
  const survoler = (e) => e.preventDefault();
  const ecoutes = [["dragover", survoler], ["drop", deposer], ["paste", deposer]];
  for (const [nom, f] of ecoutes) document.addEventListener(nom, f);

  return {
    el,
    maj() {
      dessin.maj();
      aide.maj();
      vus.maj();
      const absent = app.claude?.mode === "aucun";
      avecClaude.hidden = absent;
      sansClaude.hidden = !absent;
      if (app.claude && !absent) for (const b of avecClaude.querySelectorAll(".photos, .ou")) b.hidden = !app.claude.photos;
    },
    fermer() { for (const [nom, f] of ecoutes) document.removeEventListener(nom, f); },
  };
}

function jour(ms) {
  const d = new Date(ms);
  return `${d.getFullYear()}-${d.getMonth() + 1}-${d.getDate()}`;
}
