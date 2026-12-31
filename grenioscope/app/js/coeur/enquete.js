// Une enquête : tout ce que l'appli sait d'un objet, de la photo au dernier tour de recherche.
// Aucun affichage ici ; l'écran est prévenu par surChangement et se redessine.
import { CATEGORIES, ENVOIS, ETATS } from "./categories.js";
import { EFFET_ETAT } from "./prix.js";
import { consigneAnnonce, consigneReconnaitre } from "./consignes.js";
import { extraireJson, lireAnnonce, lireObjets, lireTexte, objetsDuFlux } from "./lecture.js";
import { analyserMarche, estConfirme, vautLaRecherche } from "./boucle.js";
import { premierBilan, refaireBilan } from "./analyse.js";
import { resumePourConsigne } from "./cote.js";

const PHOTOS_MAX = 3;
const SANS_INFOS = { demande: null, precision: null, remarque: null };

let compteur = 0;
const nouvelId = () => `a${Date.now().toString(36)}${(compteur++).toString(36)}`;

/** Objet décrit par une fiche de la cote : l'utilisateur dit lui-même « c'est ça ». */
export function objetDepuisFiche(fiche) {
  return {
    nom: fiche.nom, cat: fiche.cat, marque: "", modele: "", piste: "", epoque: "", matiere: "", taille: "", quantite: 1, ancien: false, etat: "bon", defauts: [], confiance: 80,
    indices: [], aVerifier: fiche.verifier ?? [], recherche: [fiche.nom, ...(fiche.mots ?? []).slice(0, 2)], estimation: null,
    envoi: fiche.envoi, fiche: fiche.id, prixAffiche: null, photoUtile: null, code: null, alerte: null, refus: [], cadre: null,
  };
}

const estObjet = (o) => Boolean(o?.nom) && Object.hasOwn(CATEGORIES, o.cat) && Object.hasOwn(ETATS, o.etat) && Object.hasOwn(ENVOIS, o.envoi);

export class Enquete {
  #contexte;
  #arret = null; // interrompt le travail en cours
  #essais = 0;

  /**
   * @param depart   { photos?, description?, mode?, prixDemande?, objet?, miniature?, origine? }  origine : la table d'où vient l'objet
   * @param contexte { demander | null, web, index, plateformes?, reglages, rabaisAnnonce?, surChangement }
   */
  constructor(depart, contexte) {
    this.#contexte = contexte;
    this.id = depart.id ?? nouvelId();
    this.creeLe = depart.creeLe ?? Date.now();
    this.mode = depart.mode ?? "objet";
    this.photos = depart.photos ?? [];
    this.miniature = depart.miniature ?? null;
    this.origine = depart.origine ?? null;
    this.description = depart.description ?? "";
    this.prixDemande = depart.prixDemande;
    this.etape = "attente";
    this.enVue = [];
    this.objets = [];
    this.erreur = null;
    this.annonce = null;
    this.#oublierMarche();
    this.objet = depart.objet ?? null;
    this.bilan = this.objet ? premierBilan(this.objet, this.reference) : null;
  }

  get reference() {
    return this.#contexte.index.parId.get(this.objet?.fiche);
  }

  get enCours() {
    return this.etape === "reconnaissance" || this.etape === "recherche";
  }

  get peutChercher() {
    return Boolean(this.#contexte.demander && this.#contexte.web && this.objet) && !this.enCours;
  }

  /** Reconnaît l'objet s'il y a de quoi, puis cherche son prix si ça en vaut la peine. */
  async demarrer() {
    const { demander, web, reglages } = this.#contexte;
    if (!demander || (!this.photos.length && !this.description)) {
      this.#passer(this.objet ? "fini" : "arretee");
      return;
    }
    const signal = this.#nouveauTravail();
    const reussi = await this.#reconnaitre(signal);
    if (!reussi || signal.aborted || this.mode === "table") return;
    if (web && reglages.rechercheAuto && vautLaRecherche(this.objet, this.bilan.prix)) await this.#chercher(signal);
    else this.#passer("fini");
  }

  /** Lance ou relance la recherche de prix à la demande. */
  async chercher() {
    if (this.objet) await this.#chercher(this.#nouveauTravail());
  }

  arreter() {
    this.#arret?.abort();
  }

  /** Ajoute une photo ou une précision écrite, et reprend depuis le début. */
  async completer({ photo, description }) {
    if (photo) this.photos = [...this.photos.slice(0, 1), ...[...this.photos.slice(1), photo].slice(1 - PHOTOS_MAX)];
    if (description) this.description = [this.description, description].filter(Boolean).join(". ");
    await this.demarrer();
  }

  /** L'utilisateur corrige l'état : tout est recalculé sur place, sans rappeler Claude. */
  changerEtat(etat) {
    const k = EFFET_ETAT[etat] / EFFET_ETAT[this.objet.etat];
    const { estimation } = this.objet;
    // La première estimation tenait déjà compte de l'état vu sur la photo.
    if (estimation) this.objet.estimation = { bas: estimation.bas * k, juste: estimation.juste * k, haut: estimation.haut * k };
    this.objet.etat = etat;
    this.#recalculer();
    this.#prevenir();
  }

  async ecrireAnnonce({ canal, complement }) {
    const garde = this.annonce?.texte ?? null;
    this.annonce = { enCours: true, texte: garde, erreur: null };
    this.#prevenir();
    try {
      const { texte } = await this.#contexte.demander(consigneAnnonce({ objet: this.objet, prix: this.bilan.prix.juste, canal, complement }), { neuf: Boolean(garde) });
      this.annonce = { enCours: false, texte: lireAnnonce(extraireJson(texte, "titre")), erreur: null };
    } catch (erreur) {
      this.annonce = { enCours: false, texte: garde, erreur };
    }
    this.#prevenir();
  }

  /** Copie en données simples, pour retrouver l'analyse après un rechargement. */
  instantane() {
    const { id, creeLe, miniature, origine, description, prixDemande, objet, comparables, infos, journal, arret } = this;
    if (this.mode === "table") return this.objets.length ? { id, creeLe, miniature, mode: "table", objets: this.objets.map(({ objet: o, enquete }) => ({ objet: o, enquete })) } : null;
    if (!objet) return null;
    return {
      id, creeLe, miniature, origine, description, prixDemande, objet, infos, arret,
      comparables: comparables.map(({ titre, prix, statut, etat, ressemblance, site, date, pays, origine: affiche, url, recoupe, ecarte }) => ({ titre, prix, statut, etat, ressemblance, site, date, pays, origine: affiche, url, recoupe, ecarte })),
      journal: journal.filter((t) => !t.enCours),
    };
  }

  static restaurer(copie, contexte) {
    if (!copie?.id) return null;
    if (copie.mode === "table") {
      const lus = (Array.isArray(copie.objets) ? copie.objets : []).filter((x) => estObjet(x?.objet));
      if (!lus.length) return null;
      const t = new Enquete({ ...copie, photos: [] }, contexte);
      t.objets = lus.map(({ objet, enquete }) => ({ objet, enquete, bilan: premierBilan(objet, contexte.index.parId.get(objet.fiche)) }));
      t.etape = "table";
      return t;
    }
    if (!estObjet(copie.objet)) return null;
    const e = new Enquete(copie, contexte);
    e.comparables = Array.isArray(copie.comparables) ? copie.comparables : [];
    e.infos = { ...SANS_INFOS, ...copie.infos };
    e.journal = Array.isArray(copie.journal) ? copie.journal : [];
    e.arret = copie.arret ?? null;
    e.etape = "fini";
    e.#recalculer();
    return e;
  }

  #prevenir() {
    this.#contexte.surChangement(this);
  }

  #passer(etape) {
    this.etape = etape;
    this.#prevenir();
  }

  #oublierMarche() {
    this.comparables = [];
    this.infos = { ...SANS_INFOS };
    this.journal = [];
    this.arret = null;
  }

  #nouveauTravail() {
    this.#arret?.abort();
    this.#arret = new AbortController();
    this.erreur = null;
    this.#essais++;
    return this.#arret.signal;
  }

  #recalculer() {
    this.bilan = refaireBilan({ objet: this.objet, reference: this.reference, comparables: this.comparables, rabaisAnnonce: this.#contexte.rabaisAnnonce, confirme: estConfirme(this.journal) });
  }

  /** @returns true si un objet est connu et qu'on peut continuer */
  async #reconnaitre(signal) {
    const { demander, index, plateformes } = this.#contexte;
    const connu = this.objet; // déjà repéré sur la table, ou reconnu une première fois
    this.enVue = [];
    this.#passer("reconnaissance");
    try {
      const consigne = consigneReconnaitre({ photos: this.photos, mode: this.mode, description: this.description, cote: resumePourConsigne(index.fiches), plateformes });
      const { texte } = await demander(consigne, {
        images: this.photos.map((p) => p.blob),
        signal,
        neuf: this.#essais > 1,
        surTexte: (t) => {
          const noms = objetsDuFlux(t).map((o) => lireTexte(o.nom, 90)).filter(Boolean);
          if (!signal.aborted && noms.length > this.enVue.length) { this.enVue = noms; this.#prevenir(); }
        },
      });
      if (signal.aborted) return this.#abandonner(signal);
      const { largeur, hauteur } = this.photos[0] ?? {};
      const trouves = lireObjets(extraireJson(texte, "objets"), { largeur, hauteur, ligne: index.parNom });
      if (this.mode === "table") return this.#poserSurLaTable(trouves);
      if (!trouves.length) {
        this.#passer(connu ? "fini" : "vide");
        return false;
      }
      this.objet = trouves[0];
      this.prixDemande ??= this.objet.prixAffiche ?? undefined;
      this.#oublierMarche();
      this.annonce = null;
      this.bilan = premierBilan(this.objet, this.reference);
      this.#prevenir();
      return true;
    } catch (erreur) {
      if (signal.aborted || erreur?.code === "cancelled") return this.#abandonner(signal);
      this.erreur = erreur;
      this.#passer(connu ? "fini" : "erreur");
      return false;
    }
  }

  #abandonner(signal) {
    // Si un nouveau travail a déjà pris la suite, c'est lui qui décide de l'étape.
    if (this.#arret.signal === signal) this.#passer(this.objet ? "fini" : "arretee");
    return false;
  }

  #poserSurLaTable(trouves) {
    this.objets = trouves
      .map((objet) => ({ objet, bilan: premierBilan(objet, this.#contexte.index.parId.get(objet.fiche)) }))
      .sort((a, b) => (b.bilan.prix?.juste ?? 0) - (a.bilan.prix?.juste ?? 0));
    this.#passer(trouves.length ? "table" : "vide");
    return Boolean(trouves.length);
  }

  async #chercher(signal) {
    const { demander, rabaisAnnonce } = this.#contexte;
    const relance = this.journal.length > 0;
    this.#oublierMarche();
    this.#passer("recherche");
    const { arret, erreur } = await analyserMarche({
      objet: this.objet,
      reference: this.reference,
      signal,
      rabaisAnnonce,
      demander: (consigne, options) => demander(consigne, { ...options, neuf: relance }),
      surEvenement: (e) => {
        if (signal.aborted) return;
        if (e.type === "recherche") this.journal = [...this.journal, { tour: e.tour, strategie: e.strategie, enCours: true }];
        else {
          this.journal = [...this.journal.slice(0, -1), { tour: e.tour, strategie: e.strategie, enCours: false, nouveaux: e.nouveaux, ecartes: e.ecartes, illisible: e.illisible }];
          this.comparables = e.comparables;
          this.infos = { demande: e.demande, precision: e.precision, remarque: e.remarque };
          this.#recalculer();
        }
        this.#prevenir();
      },
    });
    if (this.#arret.signal !== signal) return;
    this.journal = this.journal.map((t) => ({ ...t, enCours: false }));
    this.arret = arret;
    this.erreur = erreur;
    this.#passer("fini");
  }
}
