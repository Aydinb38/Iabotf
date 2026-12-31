// Le carnet : ce que tu as repéré, acheté et revendu, et ce que ça rapporte.
import { STATUTS_CARNET, avancer, beneficeDe, bilan, versCsv } from "../coeur/carnet.js";
import { prixMaximum } from "../coeur/decision.js";
import { aujourdhui, dateCourte, dialogue, euros, h, icone, lireMontant } from "../dom.js";
import { champEuros, etiquette, zone } from "./composants.js";

const PAGE = 60;
const SEUIL = { ventes: 30, montant: 2000 }; // à partir de 30 ventes, ou de plus de 2 000 €, un site transmet le total aux impôts
const SANS_SEUIL = ["Main propre", "autre", "Dépôt-vente", "Commissaire-priseur", "momox"]; // ce ne sont pas des sites de vente entre particuliers
const filtre = { onglet: "tous", nombre: PAGE }; // gardé quand on revient d'une analyse

const signe = (n) => (n > 0 ? `+${euros(n)}` : euros(n).replace("-", "−"));
const lireFrais = (texte) => (texte.trim() ? lireMontant(texte) : 0);
const FRAIS_ILLISIBLES = "Les frais ne sont pas lisibles. Exemple : 3,50.";
const recharger = () => location.reload();

export function vueCarnet(app) {
  /** Ce qui ne va pas entre ce qu'on voit ici et ce que garde le compte. */
  const avis = zone(h("div", { class: "avis" }), () => {
    const { etat, objets, attente, plein, fragile } = app.carnet;
    const lent = etat === "lent" && objets.length > 0;
    const support = app.stockage?.support;
    const ici = support === "memoire" || support === "navigateur";
    return ["injoignable", "erreur"].includes(etat) || lent || attente.length || ici || fragile ? { etat, lent, support, plein, fragile, attente: attente.length } : null;
  }, ({ etat, lent, support, plein, fragile, attente }) => {
    const carte = (titre, texte, reessayer) => h("section", { class: "carte" }, h("h2", null, titre), h("p", null, texte), reessayer && h("p", null, h("button", { type: "button", class: "bouton discret", onclick: reessayer }, "Réessayer")));
    const injoignable = etat === "injoignable";
    return [
      // Rien n'est gardé nulle part : surtout ne pas proposer de recharger.
      fragile ? carte("Ne ferme pas cette page.", `Ce navigateur ne garde rien, et ton compte n'a pas reçu ce que tu viens de noter. Si tu fermes ou recharges la page, ce sera perdu.${injoignable ? " Exporte ton carnet avant de partir." : ""}`, !injoignable && support === "compte" && app.renvoyer)
        : injoignable ? carte("Le carnet de ton compte est injoignable.", "Ce que tu notes en attendant reste dans ce navigateur. Ça rejoindra ton compte quand tu ouvriras l'appli en étant connecté à Claude.", recharger)
          : etat === "erreur" ? carte("Ton carnet ne répond pas.", "Rien n'est perdu.", recharger)
            : support === "navigateur" ? carte("Ici, ton carnet reste dans ce navigateur.", "Tu peux te servir de l'appli, mais ton compte ne peut rien y garder. Pense à exporter ton carnet de temps en temps.")
              : plein ? carte("Ton carnet est plein.", "Ce que tu viens de noter attend sur cet appareil. Supprime des objets : ça partira tout seul.", app.renvoyer)
                : attente > 0 && carte(attente > 1 ? `${attente} changements ne sont pas encore dans ton compte.` : "Un changement n'est pas encore dans ton compte.", "C'est noté sur cet appareil, et ça partira au retour du réseau.", app.renvoyer),
      lent && h("p", { class: "note claire" }, "Connexion difficile : ce que tu vois peut dater un peu."),
      support === "memoire" && h("p", { class: "note claire" }, "Ce navigateur refuse de garder ton carnet : il disparaîtra à la fermeture. Exporte-le avant de partir."),
    ];
  });

  // Les photos ne servent pas à savoir si quelque chose a changé : elles sont lourdes et ne bougent pas.
  const lignes = () => app.carnet.objets.map(({ photo, ...o }) => ({ ...o, enPhoto: Boolean(photo) }));

  const resume = zone(h("section"), () => (app.carnet.objets.length ? lignes() : null), (objets) => {
    const annee = new Date().getFullYear();
    const b = bilan(objets, { annee });
    const sites = Object.entries(b.annee.parCanal).filter(([nom]) => !SANS_SEUIL.includes(nom));
    return [
      h("dl", { class: "chiffres" },
        h("div", null, h("dt", null, "Bénéfice"), h("dd", null, signe(b.benefice))),
        h("div", null, h("dt", null, b.enStock > 1 ? `${b.enStock} objets en stock` : `${b.enStock} objet en stock`), h("dd", null, euros(b.valeurStock)), h("small", null, "au prix juste")),
        h("div", null, h("dt", null, "Payé en tout"), h("dd", null, euros(b.investi)))),
      sites.length > 0 && h("div", { class: "carte seuils" }, h("h2", null, `Ventes en ligne de ${annee}`),
        h("p", { class: "note" }, "Un site transmet ton total aux impôts à partir de 30 ventes, ou de plus de 2 000 € dans l'année. ", h("a", { href: "#reperes" }, "Ce que ça change")),
        sites.map(([nom, { ventes, montant }]) => {
          const atteint = ventes >= SEUIL.ventes || montant > SEUIL.montant;
          const part = 100 * Math.max(ventes / SEUIL.ventes, montant / SEUIL.montant);
          return h("div", { class: "seuil" }, h("p", null, h("b", null, nom), ` ${ventes} ${ventes > 1 ? "ventes" : "vente"}, ${euros(montant)}`), h("div", { class: `jauge ${atteint ? "depassee" : ""}` }, h("i", { style: { width: `${Math.min(100, Math.max(2, part))}%` } })), atteint && h("p", { class: "note" }, "Seuil atteint : le site transmettra ce total."));
        })),
    ];
  });

  const liste = zone(h("section"), () => ({ ...filtre, objets: lignes(), etat: app.carnet.etat, attente: app.carnet.attente, reglages: app.reglages }), ({ onglet, nombre, etat, attente }) => {
    const { objets } = app.carnet;
    if (!objets.length) {
      if (etat === "chargement") return h("p", { class: "attente" }, "J'ouvre ton carnet…");
      if (etat === "lent") return h("div", { class: "carte vide" }, h("h2", null, "La connexion est lente"), h("p", null, "Ton carnet s'affichera tout seul dès qu'il arrive."));
      if (etat !== "pret") return null;
      return h("div", { class: "carte vide" }, h("h2", null, "Ton carnet est vide"), h("p", null, "Quand un objet t'intéresse, garde-le ou note que tu l'as acheté. Tu verras ici ton stock, tes ventes et ton vrai bénéfice."), h("a", { class: "bouton principal", href: "#analyser" }, icone("photo"), "Analyser un objet"));
    }
    const choix = { tous: "Tout", ...STATUTS_CARNET };
    const visibles = objets.filter((o) => onglet === "tous" || o.statut === onglet).sort((a, b) => dernier(b).localeCompare(dernier(a)) || String(b.id).localeCompare(String(a.id)));
    const choisir = (id) => () => { Object.assign(filtre, { onglet: id, nombre: PAGE }); liste.maj(); };
    return [
      h("div", { class: "puces-choix", role: "group", "aria-label": "Filtrer" }, Object.entries(choix).map(([id, nom]) => h("button", { type: "button", "aria-pressed": String(onglet === id), onclick: choisir(id) }, `${nom} ${id === "tous" ? objets.length : objets.filter((o) => o.statut === id).length}`))),
      visibles.length ? h("ul", { class: "liste carnet" }, visibles.slice(0, nombre).map((o) => ligne(o, attente.includes(o.id)))) : h("p", { class: "attente" }, "Rien dans cette liste."),
      h("div", { class: "suite" },
        visibles.length > nombre && h("button", { type: "button", class: "bouton", onclick: () => { filtre.nombre += PAGE; liste.maj(); } }, `Voir la suite (${visibles.length - nombre})`),
        h("button", { type: "button", class: "bouton", onclick: () => app.telecharger(`carnet-${aujourdhui()}.csv`, versCsv(objets)) }, icone("fichier"), "Exporter pour un tableur")),
    ];
  });

  function image({ photo }) {
    const sans = () => h("span", { class: "sans-photo" }, icone("photo"));
    return /^data:image\//.test(photo ?? "") ? h("img", { src: photo, alt: "", width: 60, height: 60, onerror: (e) => e.target.replaceWith(sans()) }) : sans();
  }

  /** Le maximum suit la règle choisie aujourd'hui, même pour un objet noté il y a longtemps. */
  const maximum = ({ achatMax, net, confiance, ...prix }) => (achatMax && net ? prixMaximum({ prix, confiance, net, reglages: app.reglages }) : achatMax);

  function ligne(o, enAttente) {
    const gain = beneficeDe(o);
    const max = maximum(o);
    const paye = typeof o.paye === "number" ? `payé ${euros(o.paye)}` : "prix payé inconnu";
    const detail = { vu: [`vu le ${dateCourte(o.vuLe)}`, max ? `max ${euros(max)}` : ""], achete: [paye, o.juste ? `vaut ${euros(o.juste)}` : ""], vendu: [paye, `vendu ${euros(o.vendu ?? 0)}`, o.canal] }[o.statut].filter(Boolean).join(", ");
    return h("li", null,
      h("button", { type: "button", class: "fiche-carnet", onclick: () => modifier(o) }, image(o), h("span", { class: "nom" }, h("b", null, o.nom), h("small", null, detail), enAttente && h("small", null, "pas encore dans ton compte")),
        o.statut === "vendu" ? h("span", { class: `gain ${gain < 0 ? "perte" : ""}` }, signe(gain)) : etiquette(o.juste)),
      o.statut === "vu" && h("button", { type: "button", class: "bouton discret", onclick: () => acheter(o) }, "Je l'ai acheté"),
      o.statut === "achete" && h("button", { type: "button", class: "bouton principal", onclick: () => vendre(o) }, "Je l'ai vendu"));
  }

  /** @returns l'objet une fois acheté, ou null si on renonce */
  async function acheter(o) {
    const paye = await dialogue("Tu l'as payé combien ?", [h("p", null, o.nom), champEuros("paye", "Prix payé", undefined, "5")], { lire: (f) => lireMontant(f.get("paye")) ?? "Écris un montant, par exemple 5 ou 2,50." });
    if (paye === null) return null;
    const achete = avancer(o, { vers: "achete", prix: paye, date: aujourdhui() });
    app.corriger(o, achete, `Noté : payé ${euros(paye)}.`);
    return achete;
  }

  const choixCanal = (valeur) => {
    const noms = ["Main propre", ...app.plateformes.map((p) => p.nom)];
    if (valeur && !noms.includes(valeur)) noms.push(valeur);
    return h("p", null, h("label", { for: "canal" }, "Vendu où"), h("select", { id: "canal", name: "canal" }, noms.map((n) => h("option", { value: n, selected: n === valeur }, n))));
  };

  async function vendre(o) {
    const conseille = app.plateformes.find((p) => p.id === o.conseil)?.nom;
    const inconnu = typeof o.paye !== "number";
    const v = await dialogue("Bravo ! Vendu combien ?", h("div", null, h("p", null, o.nom), champEuros("vendu", "Prix de vente", undefined, String(o.juste ?? "")), choixCanal(o.canal ?? conseille),
      champEuros("frais", "Tes frais (commission, emballage)", undefined, "0"), inconnu && champEuros("paye", "Prix payé à l'achat", undefined, "5")), {
      lire(f) {
        const [prix, frais, paye] = [lireMontant(f.get("vendu")), lireFrais(f.get("frais")), inconnu ? lireMontant(f.get("paye")) : o.paye];
        if (prix === undefined) return "Écris le prix de vente, par exemple 25.";
        if (frais === undefined) return FRAIS_ILLISIBLES;
        if (paye === undefined) return "Écris aussi ce que tu l'as payé, ou 0 s'il était donné.";
        return { prix, frais, paye, canal: f.get("canal") };
      },
    });
    if (v) app.corriger(o, avancer({ ...o, paye: v.paye }, { vers: "vendu", prix: v.prix, frais: v.frais, canal: v.canal, date: aujourdhui() }), `Noté : vendu ${euros(v.prix)}.`);
  }

  async function modifier(o) {
    const date = (id, titre, valeur) => h("p", null, h("label", { for: id }, titre), h("input", { id, name: id, type: "date", value: valeur ?? "" }));
    const fermer = () => corps.closest("dialog").close();
    const analyse = app.enquetes.has(o.id) ? [`#vu-${o.id}`, "Revoir l'analyse"] : app.index.parId.has(o.fiche) ? [`#fiche-${o.fiche}`, "Voir la cote"] : null;
    const corps = h("div", null,
      h("p", null, h("label", { for: "nom" }, "Nom"), h("input", { id: "nom", name: "nom", value: o.nom, maxlength: 90 })),
      h("p", null, h("label", { for: "statut" }, "Où il en est"), h("select", { id: "statut", name: "statut" }, Object.entries(STATUTS_CARNET).map(([k, n]) => h("option", { value: k, selected: k === o.statut }, n)))),
      o.statut !== "vu" && h("div", { class: "paire" }, champEuros("paye", "Payé", o.paye), date("acheteLe", "Acheté le", o.acheteLe)),
      o.statut === "vendu" && [h("div", { class: "paire" }, champEuros("vendu", "Vendu", o.vendu), date("venduLe", "Vendu le", o.venduLe)), h("div", { class: "paire" }, champEuros("frais", "Frais", o.frais), choixCanal(o.canal))],
      h("p", null, h("label", { for: "notes" }, "Notes"), h("textarea", { id: "notes", name: "notes", rows: 2, maxlength: 500 }, o.notes ?? "")),
      h("div", { class: "rangee" }, analyse && h("a", { class: "bouton discret", href: analyse[0], onclick: fermer }, analyse[1]),
        h("button", { type: "button", class: "bouton discret", onclick: () => { fermer(); app.retirer(o); } }, icone("poubelle", 20), "Retirer")));
    const v = await dialogue("Modifier", corps, {
      lire(f) {
        const nouveau = { ...o, nom: f.get("nom").trim(), notes: f.get("notes").trim() };
        if (!nouveau.nom) return "Donne-lui un nom.";
        for (const cle of ["acheteLe", "venduLe", "canal"]) if (f.has(cle)) nouveau[cle] = f.get(cle) || null;
        for (const cle of ["paye", "vendu"]) if (f.has(cle)) nouveau[cle] = lireMontant(f.get(cle));
        if (f.has("frais")) nouveau.frais = lireFrais(f.get("frais"));
        if (f.has("paye") && nouveau.paye === undefined) return "Écris ce que tu l'as payé, ou 0 s'il était donné.";
        if (f.has("vendu") && nouveau.vendu === undefined) return "Écris le prix de vente, par exemple 25.";
        if (f.has("frais") && nouveau.frais === undefined) return FRAIS_ILLISIBLES;
        return { nouveau, vers: f.get("statut") };
      },
    });
    if (!v) return;
    const etapes = Object.keys(STATUTS_CARNET);
    const enAvant = etapes.indexOf(v.vers) > etapes.indexOf(o.statut);
    // En arrière, on efface ce qui n'a plus de sens. En avant, on garde d'abord ces corrections, puis on demande les vrais montants.
    const corrige = v.vers === o.statut || enAvant ? v.nouveau : avancer(v.nouveau, { vers: v.vers });
    app.corriger(o, corrige);
    if (!enAvant) return;
    const achete = o.statut === "vu" ? await acheter(corrige) : corrige;
    if (achete && v.vers === "vendu") vendre(achete);
  }

  return { el: h("div", { class: "page-carnet" }, h("h1", null, "Mon carnet"), avis.el, resume.el, liste.el), maj() { avis.maj(); resume.maj(); liste.maj(); } };
}

const dernier = (o) => String(o.venduLe ?? o.acheteLe ?? o.vuLe ?? "");
