// Le carnet : ce que tu as repéré, acheté et revendu, et ce que ça rapporte.
import { STATUTS_CARNET, avancer, beneficeDe, bilan, versCsv } from "../coeur/carnet.js";
import { aujourdhui, dateCourte, dialogue, euros, h, icone, lireMontant, saisieEuros } from "../dom.js";
import { etiquette, zone } from "./composants.js";

const SEUIL = { ventes: 30, montant: 2000 }; // au-delà, une plateforme transmet le total aux impôts
let onglet = "tous";

const champEuros = (id, nom, titre, valeur, aide) => h("p", null, h("label", { for: id }, titre), h("span", { class: "avec-euro" }, h("input", { id, name: nom, inputmode: "decimal", autocomplete: "off", value: saisieEuros(valeur), placeholder: aide }), "€"));
const signe = (n) => (n > 0 ? `+${euros(n)}` : euros(n).replace("-", "−"));

export function vueCarnet(app) {
  const images = new Map();
  const image = (o) => {
    if (!o.photo) return h("span", { class: "sans-photo" }, icone("photo"));
    const img = h("img", { alt: "", width: 60, height: 60, onerror: (e) => e.target.replaceWith(h("span", { class: "sans-photo" }, icone("photo"))) });
    if (!images.has(o.photo)) images.set(o.photo, app.stockage.urlPhoto(o.photo).catch(() => null));
    images.get(o.photo).then((url) => { if (url) img.src = url; });
    return img;
  };

  const resume = zone(h("section"), () => (app.carnet.objets.length ? app.carnet.objets : null), (objets) => {
    const annee = new Date().getFullYear();
    const b = bilan(objets, { annee });
    const plateformes = Object.entries(b.annee.parCanal).filter(([nom]) => nom !== "Main propre" && nom !== "autre");
    return [
      h("dl", { class: "chiffres" },
        h("div", null, h("dt", null, "Bénéfice"), h("dd", null, signe(b.benefice))),
        h("div", null, h("dt", null, b.enStock > 1 ? `${b.enStock} objets en stock` : `${b.enStock} objet en stock`), h("dd", null, euros(b.valeurStock)), h("small", null, "au prix juste")),
        h("div", null, h("dt", null, "Payé en tout"), h("dd", null, euros(b.investi)))),
      plateformes.length > 0 && h("div", { class: "carte seuils" }, h("h2", null, `Ventes en ligne de ${annee}`),
        h("p", { class: "note" }, "Une plateforme transmet ton total aux impôts à partir de 30 ventes ou de plus de 2 000 € dans l'année. ", h("a", { href: "#reperes" }, "Ce que ça change")),
        plateformes.map(([nom, { ventes, montant }]) => {
          const part = Math.max(ventes / SEUIL.ventes, montant / SEUIL.montant);
          return h("div", { class: "seuil" }, h("p", null, h("b", null, nom), ` ${ventes} ${ventes > 1 ? "ventes" : "vente"}, ${euros(montant)}`), h("div", { class: `jauge ${part >= 1 ? "depassee" : ""}` }, h("i", { style: { width: `${Math.min(100, Math.max(2, 100 * part))}%` } })), part >= 1 && h("p", { class: "note" }, "Seuil atteint : la plateforme transmettra ce total."));
        })),
    ];
  });

  const liste = zone(h("section"), () => ({ onglet, carnet: app.carnet }), ({ carnet: { objets, etat } }) => {
    if (!objets.length) {
      if (etat === "chargement") return h("p", { class: "attente" }, "J'ouvre ton carnet…");
      if (etat !== "pret") return h("div", { class: "carte" }, h("h2", null, "Ton carnet ne répond pas"), h("p", null, etat === "lent" ? "La connexion est lente. Il s'affichera tout seul dès qu'il arrive." : "Recharge la page pour réessayer. Rien n'est perdu."));
      return h("div", { class: "carte vide" }, h("h2", null, "Ton carnet est vide"), h("p", null, "Quand un objet t'intéresse, garde-le ou note que tu l'as acheté. Tu verras ici ton stock, tes ventes et ton vrai bénéfice."), h("a", { class: "bouton principal", href: "#analyser" }, icone("photo"), "Analyser un objet"));
    }
    const choix = { tous: "Tout", ...STATUTS_CARNET };
    const visibles = objets.filter((o) => onglet === "tous" || o.statut === onglet).sort((a, b) => dernier(b).localeCompare(dernier(a)) || String(b.id).localeCompare(String(a.id)));
    return [
      etat !== "pret" && h("p", { class: "note claire" }, "Connexion difficile : ce que tu vois peut dater un peu."),
      h("div", { class: "puces-choix", role: "group", "aria-label": "Filtrer" }, Object.entries(choix).map(([id, nom]) => h("button", { type: "button", "aria-pressed": String(onglet === id), onclick: () => { onglet = id; liste.maj(); } }, `${nom} ${id === "tous" ? objets.length : objets.filter((o) => o.statut === id).length}`))),
      visibles.length ? h("ul", { class: "liste carnet" }, visibles.map(ligne)) : h("p", { class: "attente" }, "Rien dans cette liste."),
      h("button", { type: "button", class: "bouton", onclick: () => app.telecharger(`carnet-${aujourdhui()}.csv`, versCsv(objets)) }, icone("fichier"), "Exporter pour un tableur"),
    ];
  });

  function ligne(o) {
    const gain = beneficeDe(o);
    const detail = { vu: [`vu le ${dateCourte(o.vuLe)}`, o.achatMax ? `max ${euros(o.achatMax)}` : ""], achete: [`payé ${euros(o.paye ?? 0)}`, o.juste ? `vaut ${euros(o.juste)}` : ""], vendu: [`payé ${euros(o.paye ?? 0)}`, `vendu ${euros(o.vendu ?? 0)}`, o.canal] }[o.statut].filter(Boolean).join(", ");
    return h("li", null,
      h("button", { type: "button", class: "fiche-carnet", onclick: () => modifier(o) }, image(o), h("span", { class: "nom" }, h("b", null, o.nom), h("small", null, detail)),
        o.statut === "vendu" ? h("span", { class: `gain ${gain < 0 ? "perte" : ""}` }, signe(gain)) : etiquette(o.juste)),
      o.statut === "vu" && h("button", { type: "button", class: "bouton discret", onclick: () => acheter(o) }, "Je l'ai acheté"),
      o.statut === "achete" && h("button", { type: "button", class: "bouton principal", onclick: () => vendre(o) }, "Je l'ai vendu"));
  }

  async function acheter(o) {
    const paye = await dialogue("Tu l'as payé combien ?", champEuros("paye", "paye", "Prix payé", undefined, "5"), { lire: (f) => lireMontant(f.get("paye")) ?? "Écris un montant, par exemple 5 ou 2,50." });
    if (paye !== null) app.enregistrer(avancer(o, { vers: "achete", prix: paye, date: aujourdhui() }));
  }

  const choixCanal = (valeur) => {
    const noms = ["Main propre", ...app.plateformes.filter((p) => !p.professionnel).map((p) => p.nom)];
    if (valeur && !noms.includes(valeur)) noms.push(valeur);
    return h("p", null, h("label", { for: "canal" }, "Vendu où"), h("select", { id: "canal", name: "canal" }, noms.map((n) => h("option", { value: n, selected: n === valeur }, n))));
  };

  async function vendre(o) {
    const conseille = app.plateformes.find((p) => p.id === o.conseil)?.nom;
    const v = await dialogue("Bravo ! Vendu combien ?", h("div", null, champEuros("vendu", "vendu", "Prix de vente", undefined, String(o.juste ?? "")), choixCanal(o.canal ?? conseille), champEuros("frais", "frais", "Tes frais (commission, emballage)", undefined, "0")), {
      lire(f) {
        const prix = lireMontant(f.get("vendu"));
        return prix === undefined ? "Écris le prix de vente, par exemple 25." : { prix, canal: f.get("canal"), frais: lireMontant(f.get("frais")) ?? 0 };
      },
    });
    if (v) app.enregistrer(avancer(o, { vers: "vendu", ...v, date: aujourdhui() }));
  }

  async function modifier(o) {
    const date = (id, titre, valeur) => h("p", null, h("label", { for: id }, titre), h("input", { id, name: id, type: "date", value: valeur ?? "" }));
    const corps = h("div", null,
      h("p", null, h("label", { for: "nom" }, "Nom"), h("input", { id: "nom", name: "nom", value: o.nom, maxlength: 90 })),
      h("p", null, h("label", { for: "statut" }, "Où il en est"), h("select", { id: "statut", name: "statut" }, Object.entries(STATUTS_CARNET).map(([k, n]) => h("option", { value: k, selected: k === o.statut }, n)))),
      o.statut !== "vu" && h("div", { class: "paire" }, champEuros("paye", "paye", "Payé", o.paye), date("acheteLe", "Acheté le", o.acheteLe)),
      o.statut === "vendu" && [h("div", { class: "paire" }, champEuros("vendu", "vendu", "Vendu", o.vendu), date("venduLe", "Vendu le", o.venduLe)), h("div", { class: "paire" }, champEuros("frais", "frais", "Frais", o.frais), choixCanal(o.canal))],
      h("p", null, h("label", { for: "notes" }, "Notes"), h("textarea", { id: "notes", name: "notes", rows: 2, maxlength: 500 }, o.notes ?? "")),
      h("div", { class: "rangee" }, app.enquetes.has(o.id) && h("a", { class: "bouton discret", href: `#vu-${o.id}`, onclick: () => corps.closest("dialog").close() }, "Revoir l'analyse"),
        !app.enquetes.has(o.id) && o.fiche && app.index.parId.has(o.fiche) && h("a", { class: "bouton discret", href: `#fiche-${o.fiche}`, onclick: () => corps.closest("dialog").close() }, "Voir la cote"),
        h("button", { type: "button", class: "bouton discret", onclick: () => { corps.closest("dialog").close(); app.retirer(o); } }, icone("poubelle", 20), "Retirer")));
    const v = await dialogue("Modifier", corps, {
      lire(f) {
        const nom = f.get("nom").trim();
        if (!nom) return "Donne-lui un nom.";
        const nouveau = { ...o, nom, notes: f.get("notes").trim() };
        for (const cle of ["paye", "vendu", "frais"]) if (f.has(cle)) {
          const m = lireMontant(f.get(cle));
          if (m === undefined && f.get(cle).trim()) return "Un montant n'est pas lisible. Exemple : 12,50.";
          nouveau[cle] = m ?? 0;
        }
        for (const cle of ["acheteLe", "venduLe", "canal"]) if (f.has(cle)) nouveau[cle] = f.get(cle);
        const vers = f.get("statut");
        if (vers === o.statut) return nouveau;
        // Changer d'étape ici sert surtout à revenir en arrière ; pour vendre, on demande le prix ensuite.
        return vers === "vendu" ? { ...nouveau, aVendre: true } : avancer(nouveau, { vers, prix: nouveau.paye ?? 0, date: nouveau.acheteLe ?? aujourdhui() });
      },
    });
    if (!v) return;
    const { aVendre, ...objet } = v;
    if (aVendre) vendre(objet);
    else app.enregistrer(objet);
  }

  return { el: h("div", { class: "page-carnet" }, h("h1", null, "Mon carnet"), resume.el, liste.el), maj() { resume.maj(); liste.maj(); } };
}

const dernier = (o) => String(o.venduLe ?? o.acheteLe ?? o.vuLe ?? "");
