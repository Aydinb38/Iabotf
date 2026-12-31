// Une enquête : tout ce que l'appli sait d'un objet, de la photo au dernier tour de recherche.
// Aucun affichage ici ; l'écran est prévenu par surChangement et se redessine.
import { CATEGORIES, ENVOIS, ETATS } from "./categories.js";
import { EFFET_ETAT, arrondir } from "./prix.js";
import { consigneAnnonce, consigneReconnaitre } from "./consignes.js";
import { extraireJson, lireAnnonce, lireObjets, lireTexte, objetsDuFlux } from "./lecture.js";
import { SEUILS } from "./controles.js";
import { analyserMarche, estConfirme, vautLaRecherche } from "./boucle.js";
import { estInterdit, premierBilan, refaireBilan } from "./analyse.js";
import { normaliser, resumePourConsigne } from "./cote.js";

const PHOTOS_MAX = 3;
const SANS_INFOS = { demande: null, precision: null, remarque: null };

let compteur = 0;
const nouvelId = () => `a${Date.now().toString(36)}${(compteur++).toString(36)}`;

/** Objet décrit par une fiche de la cote : l'utilisateur dit lui-même « c'est ça ». */
export function objetDepuisFiche(fiche) {
  return {
    nom: fiche.nom, cat: fiche.cat, marque: "", modele: "", piste: "", epoque: "", matiere: "", taille: "", quantite: fiche.pieces || 1, ancien: false, etat: "bon", defauts: [], confiance: 80,
    indices: [], aVerifier: fiche.verifier ?? [], recherche: [fiche.nom, ...(fiche.mots ?? []).slice(0, 2)], estimation: null,
    envoi: fiche.envoi, fiche: fiche.id, prixAffiche: null, photoUtile: null, code: null, alerte: null, refus: [], cadre: null, deLaCote: true,
  };
}

/** Part des mots du texte le plus court qu'on retrouve dans l'autre. Rien d'écrit d'un côté : rien ne s'oppose. */
function enCommun(a, b, lettres = 1) {
  const [petit, grand] = [a, b].map((t) => new Set(normaliser(t).split(" ").filter((m) => m.length >= lettres))).sort((x, y) => x.size - y.size);
  return petit.size ? [...petit].filter((m) => grand.has(m)).length / petit.size : 1;
}
const chiffres = (taille) => (/environ/i.test(taille) ? "" : String(taille ?? "").match(/\d+/g)?.join(" ")); // devinée à l'œil, elle change d'une fois à l'autre
const avisNet = ({ estimation, etat }) => estimation && estimation.juste / EFFET_ETAT[etat]; // la première idée du prix, état mis à part

/** Les prix trouvés pour l'un valent-ils pour l'autre ? D'une réponse à l'autre, Claude change souvent quelques mots sans changer d'avis. */
function memeObjet(a, b) {
  const pareil = (k) => normaliser(a[k]) === normaliser(b[k]);
  if (a.quantite !== b.quantite || enCommun(chiffres(a.taille), chiffres(b.taille)) < 1) return false;
  // Une réédition, une copie : le nom reste, l'avis s'effondre. À la même photo, deux avis ne vont jamais plus loin que du simple au double.
  const [avant, apres] = [avisNet(a), avisNet(b)];
  if (avant && apres && Math.max(avant / apres, apres / avant) > SEUILS.desaccord) return false;
  if (pareil("nom") || (a.marque && a.modele && pareil("marque") && pareil("modele"))) return true;
  return a.cat === b.cat && pareil("marque") && enCommun(a.modele, b.modele) === 1 && enCommun(a.nom, b.nom, 3) >= 0.5;
}

/** Les prix qui comptent vraiment : ni mis de côté, ni neufs, ni introuvables dans les pages lues. */
const utiles = ({ prix }) => prix?.retenus.filter((c) => c.recoupe !== false) ?? [];
const aDesVentes = (bilan) => utiles(bilan).some((c) => c.statut === "vendu" || c.statut === "cote");

const estObjet = (o) => Boolean(o?.nom) && Object.hasOwn(CATEGORIES, o.cat) && Object.hasOwn(ETATS, o.etat) && Object.hasOwn(ENVOIS, o.envoi);

export class Enquete {
  #contexte;
  #arret = null; // interrompt le travail en cours
  #essais = 0;
  #connuPar = null; // objet connu avant tout regard : « repere » sur la photo d'une table, ou « connu » par une photo qu'on n'a plus
  #avant = null; // { journal, arret } des prix affichés, quand une nouvelle recherche n'a pas encore trouvé aussi bien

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
    this.etatChoisi = depart.etatChoisi ?? null; // corrigé à la main : une nouvelle photo n'y touche plus
    // Une fois au carnet : { cle: sa ligne, nomLu: le nom donné ce jour-là, etape: son dernier statut connu, donne: ce que le carnet a reçu de l'analyse }
    this.range = depart.range ?? null;
    this.etape = "attente";
    this.enVue = [];
    this.objets = [];
    this.incomplet = depart.incomplet ?? false; // table : la réponse a été coupée, il manque peut-être des objets
    this.erreur = null;
    this.rienVu = false; // Claude a répondu, mais n'a reconnu aucun objet
    this.annonce = null;
    this.#oublierMarche();
    this.objet = depart.objet ?? null;
    if (this.objet) this.#connuPar = this.photos.length ? "repere" : "connu";
    this.bilan = this.objet ? premierBilan(this.objet, this.reference) : null;
  }

  get reference() {
    return this.#contexte.index.parId.get(this.objet?.fiche);
  }

  get enCours() {
    return this.etape === "reconnaissance" || this.etape === "recherche";
  }

  /** La dernière recherche n'est pas allée au bout : les prix affichés n'ont pas été vérifiés jusqu'à la fin. */
  get inachevee() {
    return ["annule", "erreur", "coupee"].includes(this.arret);
  }

  get peutChercher() {
    return Boolean(this.#contexte.demander && this.#contexte.web && this.objet) && !this.enCours && !estInterdit(this.objet, this.reference);
  }

  /** Prix à afficher dans l'annonce : un peu au-dessus du juste prix, les acheteurs négocient. */
  get prixAnnonce() {
    return this.bilan?.prix ? arrondir(this.bilan.prix.juste * 1.1) : null;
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
    if (web && reglages.rechercheAuto && !estInterdit(this.objet, this.reference) && vautLaRecherche(this.objet, this.bilan.prix)) await this.#chercher(signal);
    else this.#passer("fini");
  }

  /** Lance ou relance la recherche de prix à la demande. @returns true quand une relance va au bout sans faire mieux que les prix déjà affichés */
  async chercher() {
    return Boolean(this.objet) && this.#chercher(this.#nouveauTravail());
  }

  arreter() {
    if (this.etape === "attente") this.#passer(this.objet ? "fini" : "arretee"); // Claude n'est pas encore joint : rien à interrompre
    this.#arret?.abort();
  }

  /** Ajoute une photo ou une précision écrite, et reprend depuis le début. */
  async completer({ photo, description }) {
    if (photo) this.photos = [...this.photos.slice(0, 1), ...[...this.photos.slice(1), photo].slice(1 - PHOTOS_MAX)];
    if (description) this.description = [this.description, description].filter(Boolean).join(". ");
    await this.demarrer();
  }

  /** La cote vient d'arriver, après coup : les prix en tiennent compte. */
  recalculer() {
    if (this.objet) this.#recalculer();
    for (const o of this.objets) o.bilan = premierBilan(o.objet, this.#contexte.index.parId.get(o.objet.fiche));
  }

  /** L'utilisateur corrige l'état : tout est recalculé sur place, sans rappeler Claude. */
  changerEtat(etat) {
    this.etatChoisi = etat;
    this.#appliquerEtat(etat);
    this.#recalculer();
    this.#prevenir();
  }

  async ecrireAnnonce({ canal, complement }) {
    const { objet, annonce } = this;
    const garde = annonce?.texte ?? null;
    this.annonce = { enCours: true, texte: garde, erreur: null };
    this.#prevenir();
    let suite;
    try {
      const { texte } = await this.#contexte.demander(consigneAnnonce({ objet, prix: this.prixAnnonce, canal, complement }), { neuf: Boolean(annonce) });
      suite = { enCours: false, texte: lireAnnonce(extraireJson(texte, "titre")), erreur: null };
    } catch (erreur) {
      suite = { enCours: false, texte: garde, erreur };
    }
    if (this.objet !== objet) return; // une nouvelle photo a changé l'objet : cette annonce parle de l'ancien
    this.annonce = suite;
    this.#prevenir();
  }

  /** Copie en données simples, pour retrouver l'analyse après un rechargement. */
  instantane() {
    const { id, creeLe, miniature, origine, description, prixDemande, etatChoisi, range, objet, comparables, infos, incomplet } = this;
    const { journal, arret } = this.#avant ?? this;
    if (this.mode === "table") return this.objets.length ? { id, creeLe, miniature, mode: "table", incomplet, objets: this.objets.map(({ objet: o, enquete }) => ({ objet: o, enquete })) } : null;
    if (!objet) return null;
    return {
      id, creeLe, miniature, origine, description, prixDemande, etatChoisi, range, objet, infos,
      arret: this.enCours ? "coupee" : arret, // cette copie ne servira que si la page se ferme maintenant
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
      t.objets = lus.map(({ objet, enquete }) => ({ objet, enquete }));
      t.recalculer();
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

  #appliquerEtat(etat) {
    const { estimation } = this.objet;
    const k = EFFET_ETAT[etat] / EFFET_ETAT[this.objet.etat];
    // L'estimation de Claude tient déjà compte de l'état qu'il a vu.
    if (estimation) this.objet.estimation = { bas: estimation.bas * k, juste: estimation.juste * k, haut: estimation.haut * k };
    this.objet.etat = etat;
  }

  #oublierMarche() {
    this.#avant = null;
    this.comparables = [];
    this.infos = { ...SANS_INFOS };
    this.journal = [];
    this.arret = null;
  }

  #nouveauTravail() {
    this.#arret?.abort();
    // La recherche interrompue ici ne reprendra pas : ses prix restent, ou ceux d'avant elle s'ils sont encore affichés.
    this.#revenir();
    if (this.journal.some((t) => t.enCours)) this.arret = "coupee";
    this.journal = this.journal.filter((t) => !t.enCours);
    this.#arret = new AbortController();
    this.erreur = null;
    this.rienVu = false;
    this.#essais++;
    return this.#arret.signal;
  }

  #revenir() {
    Object.assign(this, this.#avant);
    this.#avant = null;
  }

  #recalculer() {
    const { journal } = this.#avant ?? this;
    this.bilan = refaireBilan({ objet: this.objet, reference: this.reference, comparables: this.comparables, rabaisAnnonce: this.#contexte.rabaisAnnonce, confirme: estConfirme(journal) });
  }

  /** @returns true si un objet est connu et qu'on peut continuer */
  async #reconnaitre(signal) {
    const { demander, index, plateformes } = this.#contexte;
    const connu = this.objet; // déjà repéré sur la table, ou reconnu une première fois
    this.enVue = [];
    this.#passer("reconnaissance");
    try {
      const consigne = consigneReconnaitre({ photos: this.photos, mode: this.mode, description: this.description, cote: resumePourConsigne(index.fiches), plateformes, ...(this.#connuPar && { [this.#connuPar]: connu }) });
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
      const reponse = extraireJson(texte, "objets");
      const trouves = lireObjets(reponse, { largeur, hauteur, ligne: index.parNom });
      if (this.mode === "table") return this.#poserSurLaTable(trouves, Boolean(reponse.coupee));
      if (!trouves.length) {
        this.rienVu = true;
        this.#passer(connu ? "fini" : "vide");
        return false;
      }
      this.objet = trouves[0];
      if (this.etatChoisi) this.#appliquerEtat(this.etatChoisi);
      // Le prix écrit à la main reste. Celui qu'une photo précédente avait lu suit la nouvelle lecture.
      if (this.prixDemande === undefined || this.prixDemande === connu?.prixAffiche) this.prixDemande = this.objet.prixAffiche ?? this.prixDemande;
      if (!connu || !memeObjet(connu, this.objet)) this.#oublierMarche();
      this.annonce = null;
      this.#recalculer();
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

  #poserSurLaTable(trouves, incomplet) {
    this.objets = trouves.map((objet) => ({ objet, bilan: premierBilan(objet, this.#contexte.index.parId.get(objet.fiche)) }));
    this.incomplet = incomplet;
    this.#passer(trouves.length ? "table" : "vide");
    return Boolean(trouves.length);
  }

  async #chercher(signal) {
    const { demander, rabaisAnnonce } = this.#contexte;
    const relance = this.journal.length > 0;
    // Les prix déjà trouvés restent affichés et sauvés tant que cette recherche n'en a pas trouvé autant de bons.
    if (this.comparables.length) this.#avant = { journal: this.journal, arret: this.arret };
    const ancien = this.bilan;
    const deja = utiles(ancien).length;
    // De simples annonces ne font oublier des ventes conclues que si l'ensemble est plus fiable.
    const faitMieux = (r, minimum) => !this.#avant || (r.comparables.length > 0 && utiles(r).length >= minimum && (aDesVentes(r) || !aDesVentes(ancien) || r.confiance > ancien.confiance));
    this.journal = [];
    this.arret = null;
    const adopter = ({ comparables, demande, precision, remarque }) => {
      this.#avant = null;
      this.comparables = comparables;
      this.infos = { demande, precision, remarque };
      this.#recalculer();
    };
    this.#passer("recherche");
    const fin = await analyserMarche({
      objet: this.objet,
      reference: this.reference,
      signal,
      rabaisAnnonce,
      demander: (consigne, options) => demander(consigne, { ...options, neuf: relance }),
      surEvenement: (e) => {
        if (signal.aborted) return;
        if (e.type === "recherche") this.journal = [...this.journal, { tour: e.tour, strategie: e.strategie, enCours: true }];
        else {
          this.journal = [...this.journal.slice(0, -1), { tour: e.tour, strategie: e.strategie, enCours: false, nouveaux: e.nouveaux, ecartes: e.ecartes, illisible: e.illisible, confirme: e.confirme }];
          if (faitMieux(e, deja)) adopter(e);
        }
        this.#prevenir();
      },
    }).catch((erreur) => ({ arret: "erreur", erreur }));
    if (this.#arret.signal !== signal) return false;
    this.journal = this.journal.map((t) => ({ ...t, enCours: false }));
    this.arret = fin.arret;
    this.erreur = fin.erreur;
    // Aboutie, une relance l'emporte dès trois bons prix, même s'il y en avait plus avant : ils sont plus frais. Sinon, elle ne fait rien oublier.
    const aboutie = !fin.erreur && fin.arret !== "annule";
    if (this.#avant && aboutie && faitMieux(fin, Math.min(SEUILS.preuves, deja))) adopter(fin);
    const vaine = aboutie && this.#avant !== null;
    this.#revenir();
    if (vaine && this.inachevee) this.arret = "rien_de_nouveau"; // l'ancienne recherche avait été coupée, celle-ci est allée au bout
    this.#passer("fini");
    return vaine;
  }
}
