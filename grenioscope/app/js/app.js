// L'état de l'appli, partagé par tous les écrans, et les actions qui le changent.
import { creerIndex } from "./coeur/cote.js";
import { Enquete, objetDepuisFiche } from "./coeur/enquete.js";
import { conseiller } from "./coeur/analyse.js";
import { estDefinitif, expliquer, ouvrirClaude } from "./services/claude.js";
import { ouvrirStockage } from "./services/stockage.js";
import { miniature, preparerPhoto } from "./services/photo.js";
import { aujourdhui, lireMontant, prevenir, saisieEuros } from "./dom.js";

const CLE_VUS = "grenioscope.vus";
const CLE_BROUILLON = "grenioscope.brouillon";
const CLE_REGLES = "grenioscope.regles"; // les dernières lues, pour les jours où le compte ne répond pas
const VUS_MAX = 15;
const REGLAGES = { coef: 2, beneficeMin: 5, rechercheAuto: true };
const PATIENCE_COTE = 6000;
const PLEIN = "Ton carnet est plein. Supprime des objets pour en ajouter.";

// Confort seulement : tant pis si le navigateur refuse de lire ou de garder.
const lire = (boite, cle) => { try { return JSON.parse(window[boite].getItem(cle)); } catch { return null; } };
const garder = (boite, cle, v) => { try { window[boite].setItem(cle, JSON.stringify(v)); } catch { /* voir au-dessus */ } };
const pause = (ms) => new Promise((ok) => { setTimeout(ok, ms); });

async function lireDonnees(nom) {
  const r = await fetch(`data/${nom}.json`);
  if (!r.ok) throw new Error(`${nom} : ${r.status}`);
  return r.json();
}

/** Ce que la personne a tapé pour lancer cette analyse. */
const ecritPour = (e) => ({ description: e.description, prix: saisieEuros(e.prixDemande) });

/** Les valeurs de « apres » qui diffèrent de « avant ». null : valeur retirée. */
function ecarts(avant, apres) {
  return Object.fromEntries(Object.entries(apres).filter(([k, v]) => JSON.stringify(v ?? null) !== JSON.stringify(avant[k] ?? null)).map(([k, v]) => [k, v ?? null]));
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
    reglages: { ...REGLAGES, ...lire("localStorage", CLE_REGLES) },
    reglesPerdues: null, // le compte ne les donne pas : on compte avec la « copie » d'ici, ou avec celles de « depart »
    enquetes: new Map(),
    vusRetrouves: false, // les analyses d'une visite précédente sont rouvertes
    // etat : "chargement", puis "pret" quand la liste est sûre ; sinon "lent", "injoignable" ou "erreur".
    // attente : notés ici, pas encore dans le compte ; plein : parce que le compte n'a plus de place ; fragile : même le navigateur ne les garde pas
    carnet: { objets: [], attente: [], plein: false, fragile: false, etat: "chargement" },
    brouillon: { description: "", prix: "", ...lire("sessionStorage", CLE_BROUILLON), ...memo.brouillon },
  };

  const contexte = {
    get demander() { return app.claude?.demander ?? null; },
    get web() { return Boolean(app.claude?.web); },
    get index() { return app.index; },
    get plateformes() { return app.plateformes; },
    get reglages() { return app.reglages; },
    get rabaisAnnonce() { return app.methode.rabais_annonce?.valeur; },
    surChangement(e) {
      e.retrouvee = false; // reprise ici : ce qu'elle dit maintenant fait foi
      if (!e.enCours || e.objet) sauverVus(e);
      suivre(e);
      annoncer();
    },
  };

  // --- Les dernières analyses, gardées dans le navigateur
  const gardees = () => [].concat(lire("localStorage", CLE_VUS) ?? []).filter((c) => c?.id);
  let aRestaurer = [].concat(memo.vus ?? [], gardees());
  const touchees = new Set(); // changées dans cette page. Les autres, un autre onglet a pu les faire avancer : on n'y touche pas
  const oubliees = new Set();
  const recentes = () => [...app.enquetes.values()].filter((e) => !e.deLaCote).sort((a, b) => b.creeLe - a.creeLe);
  const copies = () => recentes().map((e) => e.instantane()).filter(Boolean);
  let minuteur;
  function sauver() {
    clearTimeout(minuteur);
    minuteur = undefined;
    const ici = copies().filter((c) => touchees.has(c.id));
    const ailleurs = gardees().filter((c) => !oubliees.has(c.id) && !ici.some((i) => i.id === c.id));
    garder("localStorage", CLE_VUS, [...ici, ...ailleurs].sort((a, b) => b.creeLe - a.creeLe).slice(0, VUS_MAX));
  }
  function sauverVus(e) {
    touchees.add(e.id);
    minuteur ??= setTimeout(sauver, 250);
  }
  /** Ce qu'on a écrit. Une fois l'analyse lancée, on le garde encore jusqu'à ce que l'objet soit reconnu : la page peut se fermer avant. */
  function saisie() {
    const [derniere] = recentes();
    const { description, prix } = app.brouillon;
    return description || prix || !derniere || derniere.objet || derniere.objets.length ? app.brouillon : ecritPour(derniere);
  }
  // Un téléphone peut fermer la page dès qu'il ouvre l'appareil photo : on n'attend pas pour garder ce qui est en cours.
  const partir = () => { garder("sessionStorage", CLE_BROUILLON, saisie()); if (minuteur) sauver(); };
  addEventListener("pagehide", partir);
  document.addEventListener("visibilitychange", () => { if (document.hidden) partir(); });

  const donneesPretes = Promise.all([
    lireDonnees("plateformes").then((p) => Object.assign(app, { plateformes: p.plateformes, loi: p.loi, methode: p.methode, verifieLe: p.verifie_le })),
    lireDonnees("cote").then((fiches) => { app.index = creerIndex(fiches); }),
  ]).then(() => { app.donnees = "pretes"; }, () => { app.donnees = "erreur"; }).then(() => {
    for (const e of app.enquetes.values()) e.recalculer();
    retrouverVus();
  });
  pause(PATIENCE_COTE).then(retrouverVus); // sans la cote, leurs prix trouvés sur le web valent encore

  function retrouverVus() {
    for (const copie of aRestaurer) {
      if (app.enquetes.has(copie?.id)) continue;
      const e = Enquete.restaurer(copie, contexte);
      if (e) app.enquetes.set(e.id, Object.assign(e, { retrouvee: true }));
    }
    aRestaurer = [];
    app.vusRetrouves = true;
    toutSuivre();
    annoncer();
  }

  const claudePret = ouvrirClaude().then((c) => { app.claude = c; annoncer(); });

  // --- Le carnet et les réglages
  const ligneDe = (id) => app.carnet.objets.find((o) => o.id === id);
  let reglesSures = false;
  const stockagePret = ouvrirStockage().then((s) => {
    app.stockage = s;
    s.ecouter((objets, { provisoire, attente, plein = false, fragile = false }) => {
      const { etat } = app.carnet;
      app.carnet = { objets, attente, plein, fragile, etat: !provisoire ? "pret" : etat === "pret" ? "lent" : etat };
      toutSuivre();
      annoncer();
    }, (e) => {
      app.carnet = { ...app.carnet, etat: ["lent", "injoignable"].includes(e?.code) ? e.code : "erreur" };
      annoncer();
    });
    s.ecouterReglages((regles, sures) => {
      reglesSures ||= sures;
      if (sures) app.reglesPerdues = null;
      app.reglages = { ...REGLAGES, ...(sures ? null : lire("localStorage", CLE_REGLES)), ...regles };
      if (sures) garder("localStorage", CLE_REGLES, app.reglages);
      toutSuivre();
      annoncer();
    }, () => {
      app.reglesPerdues = lire("localStorage", CLE_REGLES) ? "copie" : "depart";
      annoncer();
    });
    return s;
  });

  /** Dit où est ce qu'on vient de noter, quand le compte ne l'a pas reçu. */
  function direSuite({ durable, code }) {
    if (code === "quota_exceeded") prevenir(PLEIN);
    else if (!durable) prevenir("Ce navigateur ne garde rien, et ton compte n'a pas reçu ce que tu viens de noter. Ne ferme pas la page et ne la recharge pas, sinon ce sera perdu.", code === "lecture" ? undefined : { texte: "Réessayer", faire: () => app.renvoyer() });
    else prevenir(code === "lecture" ? "Noté dans ce navigateur." : "Noté sur cet appareil, pas encore dans ton compte.");
  }
  /** Attend la fin d'une écriture au carnet, et dit ce qui mérite de l'être. Rend false si rien n'est noté, même ici. */
  async function ecrire(ecriture, reussi) {
    try {
      const suite = await ecriture;
      if (!suite.envoye) direSuite(suite);
      else if (reussi) prevenir(reussi);
      return true;
    } catch (e) {
      prevenir(e?.code === "quota_exceeded" ? PLEIN : "Pas enregistré. Réessaie.");
      return false;
    }
  }

  /** Ce que le carnet retient d'une analyse. */
  function resumer(e) {
    const { objet, bilan } = e;
    const { decision, canaux, net } = app.conseil(e);
    const prix = decision?.raison === "interdit" ? null : bilan.prix;
    return {
      cat: objet.cat, fiche: objet.fiche, etat: objet.etat, photo: e.miniature,
      bas: prix?.bas, juste: prix?.juste, haut: prix?.haut, confiance: bilan.confiance, achatMax: decision?.achatMax, net, conseil: canaux[0]?.id,
    };
  }

  const empreinte = (resume, nom) => JSON.stringify({ ...resume, photo: resume.photo?.length, nom });

  /** Le carnet suit l'analyse (prix, conseil, nom) tant que l'objet n'est pas revendu. Un nom corrigé à la main reste.
   *  On ne lui donne que ce qui a changé depuis la dernière fois : un vieil onglet ne remet pas son ancien prix. */
  function suivre(e) {
    const ligne = e.range && !e.enCours && ligneDe(e.range.cle);
    if (!ligne) return;
    if (ligne.statut !== e.range.etape) { e.range = { ...e.range, etape: ligne.statut }; sauverVus(e); }
    // Refait sans la cote ou sans mes règles, un prix d'une visite précédente vaudrait moins que celui du carnet.
    if (ligne.statut === "vendu" || (e.retrouvee && (app.donnees !== "pretes" || !reglesSures))) return;
    const resume = resumer(e);
    const donne = empreinte(resume, e.objet.nom);
    if (donne === e.range.donne) return;
    const nom = ligne.nom === e.range.nomLu ? e.objet.nom : ligne.nom;
    const suite = ecarts(ligne, { ...resume, nom });
    e.range = { ...e.range, donne, ...(suite.nom && { nomLu: nom }) };
    sauverVus(e);
    if (Object.keys(suite).length) app.stockage.suivre(ligne.id, suite).catch(() => {}); // retiré ailleurs entre-temps : tant pis pour ce prix
  }
  function toutSuivre() { for (const e of app.enquetes.values()) suivre(e); }

  // --- Les analyses
  function creer(depart) {
    const e = new Enquete(depart, contexte);
    app.enquetes.set(e.id, e);
    return e;
  }

  /** Attend Claude, puis analyse. La cote a quelques secondes pour arriver : sur un réseau faible, mieux vaut partir sans elle.
   *  @returns false si l'analyse a été arrêtée ou oubliée entre-temps */
  async function lancer(e) {
    e.debut = Date.now();
    location.hash = `vu-${e.id}`;
    annoncer();
    await Promise.all([claudePret, Promise.race([donneesPretes, pause(PATIENCE_COTE)])]);
    if (e.etape !== "attente" || !app.enquetes.has(e.id)) return false;
    await e.demarrer();
    // Rien reconnu dans un texte : on le rend, quel que soit le chemin du retour. Mais pas à qui est déjà passé à autre chose.
    if (e.etape === "vide" && !e.photos.length && location.hash === `#vu-${e.id}`) app.brouillon = ecritPour(e);
    return true;
  }

  /** Refait une analyse. Quand l'objet est déjà connu, l'écran garde son prix : c'est ici qu'on dit ce qui se passe. */
  async function refaire(e, travailler) {
    const connu = e.objet;
    if (connu) prevenir("Je regarde de plus près. Le prix peut bouger.");
    await travailler();
    if (!connu || e.objet !== connu || !(e.erreur || e.rienVu)) return;
    prevenir(e.erreur ? expliquer(e.erreur) : "Je n'en ai rien tiré de plus.", estDefinitif(e.erreur) ? undefined : { texte: "Réessayer", faire: () => app.reprendre(e) });
  }

  async function ouvrirPhoto(fichier, cadre) {
    prevenir("J'ouvre la photo…"); // une seconde ou deux sur un téléphone : l'appui a bien été vu
    try {
      const photo = await preparerPhoto(fichier, cadre);
      const lue = { photos: [photo], miniature: await miniature(photo.blob) };
      prevenir("");
      return lue;
    } catch {
      prevenir("Cette photo ne s'ouvre pas. Essaie avec une autre.");
      return null;
    }
  }

  const enPreparation = new WeakSet(); // objets d'une table dont on découpe la photo : un second appui ne lance rien de plus

  return Object.assign(app, {
    recentes,
    ligneDe,
    memo: () => ({ brouillon: saisie(), vus: [...copies(), ...aRestaurer] }),
    actualiser(e) { sauverVus(e); annoncer(); },

    /** Une photo prise ou choisie : on la prépare puis on lance l'analyse. */
    async analyserPhoto(fichier, mode) {
      const lue = await ouvrirPhoto(fichier);
      if (!lue) return;
      const { description, prix } = app.brouillon;
      app.brouillon = { description: "", prix: "" };
      await lancer(creer({ ...lue, mode, description, prixDemande: lireMontant(prix) }));
    },

    analyserTexte(description, prixDemande) {
      app.brouillon = { description: "", prix: "" };
      return lancer(creer({ description, prixDemande }));
    },

    /** Reprend une analyse arrêtée ou ratée. */
    reprendre: (e) => refaire(e, () => {
      e.etape = "attente";
      return lancer(e);
    }),

    /** Regarde un objet de plus près, avec une photo ou une précision de plus. */
    completer: (e, ajout) => refaire(e, () => e.completer(ajout)),

    /** Regarde de près un objet repéré sur la photo d'une table : on zoome dans l'original. */
    async analyserDeLaTable(entree, table) {
      if (app.enquetes.has(entree.enquete)) { location.hash = `vu-${entree.enquete}`; return; }
      if (enPreparation.has(entree)) return;
      enPreparation.add(entree);
      const original = table.photos[0]?.original;
      const depart = { ...(original ? await ouvrirPhoto(original, entree.objet.cadre) : null), objet: { ...entree.objet, cadre: null }, prixDemande: entree.objet.prixAffiche ?? undefined, origine: table.id };
      enPreparation.delete(entree);
      const e = creer(depart);
      entree.enquete = e.id;
      sauverVus(table);
      const parti = await lancer(e);
      // Table retrouvée après un rechargement : la photo n'est plus là, on cherche directement les prix.
      if (parti && !original && e.peutChercher && app.reglages.rechercheAuto) await e.chercher();
    },

    async ajouterPhoto(enquete, fichier) {
      const lue = await ouvrirPhoto(fichier);
      if (!lue) return;
      enquete.miniature ??= lue.miniature;
      await app.completer(enquete, { photo: lue.photos[0] });
    },

    /** Fiche de la cote ouverte comme un objet : même écran, sans photo. */
    depuisFiche(fiche) {
      const cle = `cote-${fiche.id}`;
      if (!app.enquetes.has(cle)) {
        const e = new Enquete({ id: cle, objet: objetDepuisFiche(fiche) }, contexte);
        e.deLaCote = true;
        e.demarrer();
        app.enquetes.set(cle, e);
      }
      return app.enquetes.get(cle);
    },

    /** Rouvrir une fiche part d'un autre exemplaire : prix demandé vide, bon état. Les prix trouvés sur le web restent. */
    nouvelExemplaire(id) {
      const e = app.enquetes.get(`cote-${id}`);
      if (!e) return;
      Object.assign(e, { prixDemande: undefined, annonce: null, range: null });
      e.changerEtat("bon");
    },

    conseil: (e) => conseiller({
      objet: e.objet, bilan: e.bilan, reference: e.reference, demande: e.prixDemande, reglages: app.reglages,
      plateformes: app.plateformes, emballage: app.methode.frais_emballage,
    }),

    /** Range l'objet dans le carnet, ou complète sa ligne s'il y est déjà. Un achat ou une vente déjà notés ne bougent pas. */
    async ranger(e, statut, prix) {
      const cle = e.range?.cle ?? (e.deLaCote ? `f${Date.now().toString(36)}` : e.id); // une fiche sert autant de fois qu'on veut : chaque exemplaire a sa ligne
      const ligne = ligneDe(cle);
      if (ligne && ligne.statut !== "vu") { prevenir("Cet objet est déjà dans ton carnet."); return; }
      const date = aujourdhui();
      const { nom } = e.objet;
      const resume = resumer(e);
      const achat = statut === "achete" ? { statut, paye: prix, acheteLe: date } : null;
      const connu = ligne ?? { id: cle, nom, statut: "vu", vuLe: date, notes: "", ...resume };
      const deja = Boolean(ligne || e.range); // la liste peut manquer : ce qu'on y a déjà noté ne se réécrit pas
      e.range = { cle, nomLu: ligne ? e.range?.nomLu : nom, etape: statut, donne: empreinte(resume, nom) };
      sauverVus(e);
      const ecriture = stockagePret.then((s) => (deja ? s.completer(cle, ecarts(connu, { ...resume, ...achat }), connu) : s.enregistrer({ ...connu, ...achat })));
      if (e.deLaCote && achat) e.range = null; // cet exemplaire est acheté : la fiche attend le suivant
      annoncer();
      const note = await ecrire(ecriture, e.deLaCote && (achat ? "Ajouté à ton stock." : "Ajouté à ton carnet."));
      if (!note && !ligneDe(cle)) e.range = null;
    },

    /** Écrit seulement ce qui a changé entre deux versions d'une ligne : le reste a pu bouger sur un autre appareil. */
    async corriger(avant, apres, reussi) {
      const suite = ecarts(avant, { ...Object.fromEntries(Object.keys(avant).map((k) => [k, null])), ...apres });
      return !Object.keys(suite).length || ecrire(stockagePret.then((s) => s.completer(avant.id, suite, avant)), reussi);
    },

    /** Renvoie ce qui attend sur cet appareil, et dit toujours où ça en est. */
    async renvoyer() {
      prevenir("J'essaie…");
      await Promise.race([stockagePret.then((s) => s.reessayer()), pause(5000)]);
      const { attente, fragile } = app.carnet;
      prevenir(!attente.length ? "C'est dans ton compte." : fragile ? "Toujours pas dans ton compte. Garde cette page ouverte." : "Toujours pas dans ton compte. C'est noté ici, rien n'est perdu.");
    },

    retirer(objet) {
      prevenir("Objet retiré du carnet.", { texte: "Annuler", faire: () => ecrire(stockagePret.then((s) => s.enregistrer(objet))) });
      return stockagePret.then((s) => s.supprimer(objet.id)).catch(() => prevenir("Pas retiré. Réessaie."));
    },

    oublierVu(e) {
      const poser = (la) => {
        if (la) { app.enquetes.set(e.id, e); oubliees.delete(e.id); } else { app.enquetes.delete(e.id); oubliees.add(e.id); }
        sauverVus(e);
        annoncer();
      };
      e.arreter();
      poser(false);
      prevenir("Analyse oubliée.", { texte: "Annuler", faire: () => poser(true) });
    },

    async regler(changement) {
      Object.assign(app.reglages, changement);
      garder("localStorage", CLE_REGLES, app.reglages);
      app.reglesPerdues &&= "copie";
      toutSuivre();
      annoncer();
      await ecrire(stockagePret.then((s) => s.regler(changement)));
    },

    async telecharger(nom, texte) {
      if (window.claude?.use) {
        const d = await window.claude.use("downloads");
        if (!d) return prevenir("Le téléchargement n'est pas possible ici.");
        try { await d.save({ filename: nom, data: texte }); } catch (e) {
          if (e?.code !== "declined") prevenir(e?.code === "host_unavailable" ? "Impossible d'enregistrer un fichier ici. Ouvre la page dans un navigateur ou sur un ordinateur." : "Le fichier n'a pas pu être enregistré.");
        }
        return undefined;
      }
      const a = Object.assign(document.createElement("a"), { href: URL.createObjectURL(new Blob([texte], { type: "text/csv" })), download: nom });
      a.click();
      setTimeout(() => URL.revokeObjectURL(a.href), 1000);
      return undefined;
    },
  });
}
