// L'état de l'appli, partagé par tous les écrans, et les actions qui le changent.
import { creerIndex } from "./coeur/cote.js";
import { Enquete } from "./coeur/enquete.js";
import { conseiller } from "./coeur/analyse.js";
import { avancer } from "./coeur/carnet.js";
import { ouvrirClaude } from "./services/claude.js";
import { ouvrirStockage } from "./services/stockage.js";
import { miniature, preparerPhoto, vignette } from "./services/photo.js";
import { aujourdhui, lireMontant, prevenir } from "./dom.js";

const CLE_VUS = "grenioscope.vus";
const VUS_MAX = 15;
const REGLAGES = { coef: 2, beneficeMin: 5, rechercheAuto: true };

const lireLocal = () => { try { return JSON.parse(localStorage.getItem(CLE_VUS)) ?? []; } catch { return []; } };
const ecrireLocal = (v) => { try { localStorage.setItem(CLE_VUS, JSON.stringify(v)); } catch { /* confort seulement : tant pis si le navigateur refuse */ } };

async function lireDonnees(nom) {
  const r = await fetch(`data/${nom}.json`);
  if (!r.ok) throw new Error(`${nom} : ${r.status}`);
  return r.json();
}

/** @param annoncer prévient l'écran affiché que quelque chose a changé */
export function creerApp(memo, annoncer) {
  const app = {
    index: creerIndex([]),
    plateformes: [],
    loi: [],
    verifieLe: "",
    methode: {},
    donnees: "chargement", // puis "pretes" ou "erreur"
    claude: null, // null tant qu'on ne sait pas si Claude est joignable
    stockage: null,
    reglages: { ...REGLAGES },
    enquetes: new Map(),
    carnet: { objets: [], etat: "chargement" }, // puis "pret", "lent" ou "erreur"
    brouillon: { description: "", prix: "", ...memo.brouillon },
  };

  const contexte = {
    get demander() { return app.claude?.demander ?? null; },
    get web() { return Boolean(app.claude?.web); },
    get index() { return app.index; },
    get plateformes() { return app.plateformes; },
    get reglages() { return app.reglages; },
    get rabaisAnnonce() { return app.methode.rabais_annonce?.valeur; },
    surChangement(e) { if (!e.enCours) sauverVus(); annoncer(); },
  };

  const vus = () => [...app.enquetes.values()].filter((e) => !e.deLaCote).sort((a, b) => b.creeLe - a.creeLe).slice(0, VUS_MAX);
  const copies = () => vus().map((e) => e.instantane()).filter(Boolean);
  let minuteur;
  const sauver = () => { clearTimeout(minuteur); minuteur = undefined; ecrireLocal(copies()); };
  function sauverVus() { minuteur ??= setTimeout(sauver, 250); }
  // Un téléphone peut fermer la page dès qu'il ouvre l'appareil photo : on n'attend pas pour garder les analyses.
  addEventListener("pagehide", () => { if (minuteur) sauver(); });
  document.addEventListener("visibilitychange", () => { if (minuteur && document.hidden) sauver(); });

  const donneesPretes = Promise.all([lireDonnees("cote"), lireDonnees("plateformes")]).then(([fiches, p]) => {
    Object.assign(app, { index: creerIndex(fiches), plateformes: p.plateformes, loi: p.loi, methode: p.methode, verifieLe: p.verifie_le, donnees: "pretes" });
  }).catch(() => { app.donnees = "erreur"; }).then(() => {
    // Les prix retrouvés dépendent de la cote : on restaure une fois qu'elle est là.
    for (const copie of [...(memo.vus ?? []), ...lireLocal()]) {
      if (app.enquetes.has(copie?.id)) continue;
      const e = Enquete.restaurer(copie, contexte);
      if (e) app.enquetes.set(e.id, e);
    }
    annoncer();
  });

  const claudePret = ouvrirClaude().then((c) => { app.claude = c; annoncer(); });

  const stockagePret = ouvrirStockage().then(async (s) => {
    app.stockage = s;
    s.ecouter((objets, { provisoire }) => { app.carnet = { objets, etat: provisoire && !objets.length ? "chargement" : "pret" }; annoncer(); },
      (e) => { app.carnet = { ...app.carnet, etat: e?.code === "lent" ? "lent" : "erreur" }; annoncer(); });
    Object.assign(app.reglages, await s.lireReglages().catch(() => null));
    annoncer();
  });

  function creer(depart) {
    const e = new Enquete(depart, contexte);
    app.enquetes.set(e.id, e);
    return e;
  }

  async function lancer(e) {
    location.hash = `vu-${e.id}`;
    annoncer();
    await Promise.all([donneesPretes, claudePret]);
    await e.demarrer();
  }

  async function ouvrirPhoto(fichier, cadre) {
    try {
      const photo = await preparerPhoto(fichier, cadre);
      return { photos: [photo], miniature: await miniature(photo.blob) };
    } catch {
      prevenir("Cette photo ne s'ouvre pas. Essaie avec une autre.");
      return null;
    }
  }

  return Object.assign(app, {
    vus,
    memo: () => ({ brouillon: app.brouillon, vus: copies() }),
    actualiser() { sauverVus(); annoncer(); },

    /** Une photo prise ou choisie : on la prépare puis on lance l'analyse. */
    async analyserPhoto(fichier, mode) {
      const lue = await ouvrirPhoto(fichier);
      if (!lue) return;
      const { description, prix } = app.brouillon;
      app.brouillon = { description: "", prix: "" };
      await lancer(creer({ ...lue, mode, description, prixDemande: mode === "table" ? undefined : lireMontant(prix) }));
    },

    analyserTexte(description, prixDemande) {
      app.brouillon = { description: "", prix: "" };
      return lancer(creer({ description, prixDemande }));
    },

    /** Regarde de près un objet repéré sur la photo d'une table : on zoome dans l'original. */
    async analyserDeLaTable(entree, table) {
      if (app.enquetes.has(entree.enquete)) { location.hash = `vu-${entree.enquete}`; return; }
      const original = table.photos[0]?.original;
      const depart = { ...(original ? await ouvrirPhoto(original, entree.objet.cadre) : null), objet: { ...entree.objet, cadre: null }, prixDemande: entree.objet.prixAffiche ?? undefined, origine: table.id };
      const e = creer(depart);
      entree.enquete = e.id;
      sauverVus();
      await lancer(e);
      // Table retrouvée après un rechargement : la photo n'est plus là, on cherche directement les prix.
      if (!original && e.peutChercher) await e.chercher();
    },

    async ajouterPhoto(enquete, fichier) {
      const lue = await ouvrirPhoto(fichier);
      if (!lue) return;
      enquete.miniature ??= lue.miniature;
      await enquete.completer({ photo: lue.photos[0] });
    },

    /** Fiche de la cote ouverte comme un objet : même écran, sans photo. */
    depuisFiche(fiche, objetDepuisFiche) {
      const cle = `cote-${fiche.id}`;
      if (!app.enquetes.has(cle)) {
        const e = new Enquete({ id: cle, objet: objetDepuisFiche(fiche) }, contexte);
        e.deLaCote = true;
        e.demarrer();
        app.enquetes.set(cle, e);
      }
      return app.enquetes.get(cle);
    },

    conseil: (e) => conseiller({
      objet: e.objet, bilan: e.bilan, reference: e.reference, demande: e.prixDemande, reglages: app.reglages,
      plateformes: app.plateformes, emballage: app.methode.frais_emballage,
    }),

    /** Range l'objet dans le carnet, ou met à jour sa ligne s'il y est déjà. */
    async ranger(e, statut, prix) {
      await stockagePret;
      const { objet, bilan } = e;
      const cle = e.deLaCote ? `f${Date.now().toString(36)}` : e.id;
      const deja = app.carnet.objets.find((o) => o.id === cle);
      const conseil = app.conseil(e);
      const base = { ...(deja ?? { id: cle, vuLe: aujourdhui(), notes: "" }) };
      if (!base.photo && e.photos.length && app.stockage.photos) {
        base.photo = await app.stockage.garderPhoto(await vignette(e.photos[0].blob)).catch(() => null);
      }
      Object.assign(base, {
        nom: objet.nom, cat: objet.cat, etat: objet.etat, fiche: objet.fiche,
        bas: bilan.prix?.bas, juste: bilan.prix?.juste, haut: bilan.prix?.haut, confiance: bilan.confiance,
        achatMax: conseil.decision?.achatMax, conseil: conseil.canaux[0]?.id,
      });
      await app.enregistrer(avancer(base, { vers: statut, prix, date: aujourdhui() }));
    },

    async enregistrer(objet) {
      try {
        await app.stockage.enregistrer(objet);
        return true;
      } catch (e) {
        prevenir(e?.code === "quota_exceeded" ? "Ton carnet est plein. Supprime des objets pour en ajouter." : "Pas enregistré : vérifie ta connexion puis réessaie.");
        return false;
      }
    },

    async retirer(objet) {
      try {
        await app.stockage.supprimer(objet.id);
      } catch {
        prevenir("Pas retiré : vérifie ta connexion puis réessaie.");
        return;
      }
      const photo = objet.photo && setTimeout(() => app.stockage.oublierPhoto(objet.photo).catch(() => {}), 8000);
      prevenir("Objet retiré du carnet.", { texte: "Annuler", faire: () => { clearTimeout(photo); app.enregistrer(objet); } });
    },

    oublierVu(e) {
      app.enquetes.delete(e.id);
      sauverVus();
      annoncer();
    },

    async regler(changement) {
      Object.assign(app.reglages, changement);
      annoncer();
      await stockagePret;
      await app.stockage.ecrireReglages(app.reglages).catch(() => prevenir("Réglage gardé seulement pour cette visite."));
    },

    async telecharger(nom, texte) {
      if (window.claude?.use) {
        const d = await window.claude.use("downloads");
        if (!d) return prevenir("Le téléchargement n'est pas possible ici.");
        try { await d.save({ filename: nom, data: texte }); } catch (e) { if (e?.code !== "declined") prevenir("Le fichier n'a pas pu être enregistré."); }
        return undefined;
      }
      const a = Object.assign(document.createElement("a"), { href: URL.createObjectURL(new Blob([texte], { type: "text/csv" })), download: nom });
      a.click();
      setTimeout(() => URL.revokeObjectURL(a.href), 1000);
      return undefined;
    },
  });
}
