// Le carnet dans le compte Claude : une ligne par objet, retrouvée sur tous les appareils.
// Chaque geste est d'abord noté dans un journal du navigateur, et n'en sort qu'une fois reçu par le compte : sans réseau, ou si la
// page se ferme trop tôt, rien n'est perdu. Un geste qui a attendu est comparé au compte avant de partir. Entre deux appareils, le
// dernier geste de la personne gagne, valeur par valeur ; il gagne aussi sur un retrait plus ancien.
import { dater, derniere, fondre, plusRecent } from "../coeur/versions.js";

const JOURNAL = "grenioscope.attente/";
const REGLES = "reglages"; // les règles d'achat suivent le même chemin que les objets
const REFUS = "invalid_argument";
export const ABSENT = { code: REFUS, message: "cet objet n'est plus au carnet" };
const LECTURE = { code: "lecture", message: "ici, ce compte peut lire mais pas écrire" };
const PASSAGER = { code: "unavailable", message: "le compte n'a pas répondu" };
const FINS_D_ECOUTE = [REFUS, "resource_exhausted", "revoked", "not_granted", "capability_disabled", "capability_removed", "transform_error"];
const RENVOI = { premier: 20_000, dernier: 300_000 };
const CROISEMENT = 180_000; // le temps qu'une écriture peut rester en vol
const DE_FRONT = 5; // la base refuse trop d'écritures d'un coup

const pause = (ms) => new Promise((ok) => { setTimeout(ok, ms); });
const net = (valeurs) => JSON.parse(JSON.stringify(valeurs)); // la base refuse undefined
/** Ce que la personne a noté elle-même. « touche » le retient : une mise à jour automatique ne pèse rien face à un retrait. */
const voulu = (valeurs, heure) => dater({ ...net(valeurs), touche: heure }, heure);
const toucheeLe = (ligne) => ligne?.touche ?? 0;
const pourLAppli = ({ maj, touche, ...valeurs }) => valeurs;

/** Une écriture à la fois par document : deux gestes rapides s'enregistrent dans l'ordre. */
function fileParCle() {
  const files = new Map();
  return (cle, ecrire) => {
    const suite = (files.get(cle) ?? Promise.resolve()).catch(() => {}).then(ecrire);
    files.set(cle, suite);
    return suite;
  };
}

/** Écoute sans fin. Une écoute tombée en panne ne reprend pas : on en ouvre une autre, de moins en moins souvent. */
function ecouterToujours(source, surInstantane, surErreur) {
  let delai = 4000;
  const ouvrir = () => source.onSnapshot((instantane) => {
    if (!instantane.metadata?.fromCache) delai = 4000;
    surInstantane(instantane);
  }, (e) => {
    const finie = FINS_D_ECOUTE.includes(e?.code);
    surErreur(finie ? e : { code: "lent" });
    if (finie) return;
    setTimeout(ouvrir, delai * (1 + Math.random()));
    delai = Math.min(60_000, delai * 2);
  });
  ouvrir();
}

// Un geste : { valeurs, sinon } ou { retire: heure }. « sinon » : le reste de l'objet, qui ne sert que s'il manque au compte.
// « echec » dit pourquoi son envoi a raté, ou « lent » s'il traîne.
const heureDe = (geste) => geste.retire ?? toucheeLe(geste.valeurs);
/** Deux gestes sur un même objet n'en font plus qu'un. */
function reunir(a, b) {
  if (!a || !b) return a ?? b;
  const [avant, apres] = heureDe(a) > heureDe(b) ? [b, a] : [a, b];
  if (apres.retire) return apres;
  return { valeurs: fondre(avant.valeurs, apres.valeurs), sinon: apres.sinon, echec: apres.echec };
}

export function dansLeCompte() {
  const journal = new Map(); // id → geste pas encore reçu par le compte
  const notes = new Map(); // id → ce que le navigateur garde vraiment de ce geste
  const frais = new WeakSet(); // gestes faits à l'instant sur une liste sûre : rien dans le compte ne peut être plus récent
  const passes = new Map(); // id → { geste, recu } : ce que le compte vient de recevoir d'ici
  const aLaSuite = fileParCle();
  let compte = "", base = null;
  let recus = new Map(); // id → ligne, d'après la dernière liste du compte
  let regles = null; // la ligne des règles d'achat, quand le compte l'a donnée
  let provisoire = true, injoignable = false, lectureSeule = false;
  let dernierRenvoi = 0, renvoi = null, delai = RENVOI.premier;
  let prevenirListe = () => {}, prevenirRegles = () => {};

  // --- Le journal du navigateur
  const cleDe = (id) => `${JOURNAL}${compte}/${id}`;
  function garder(id) {
    relire(id); // sans écraser ce qu'un autre onglet vient d'y noter
    const geste = journal.get(id);
    try {
      if (!geste) localStorage.removeItem(cleDe(id));
      notes.delete(id);
      if (!geste) return;
      const texte = JSON.stringify(geste);
      localStorage.setItem(cleDe(id), texte);
      notes.set(id, texte);
    } catch { /* le navigateur refuse de garder : on le dira avec « durable: false » */ }
  }
  /** Un autre onglet a pu compléter ce geste, ou le faire partir. */
  function relire(id, cle = cleDe(id)) {
    try {
      const note = localStorage.getItem(cle);
      if (note === (notes.get(id) ?? null)) return;
      if (note === null) { journal.delete(id); notes.delete(id); return; }
      journal.set(id, reunir(journal.get(id), JSON.parse(note)));
      notes.set(id, note);
    } catch { /* journal illisible ou refusé : on garde ce qu'on a en mémoire */ }
  }
  /** Reprend les gestes restés en route à une visite précédente. Ceux d'une autre personne restent où ils sont. */
  function reprendre(id) {
    let cles = [];
    try { cles = Object.keys(localStorage).filter((k) => k.startsWith(JOURNAL)); } catch { /* rien à reprendre */ }
    compte = id;
    for (const cle of cles) {
      const [de, objet] = cle.slice(JOURNAL.length).split("/");
      if (de && de !== id) continue;
      relire(objet, cle);
      if (de !== id) { localStorage.removeItem(cle); notes.delete(objet); } // noté avant de savoir dans quel compte on est
    }
    for (const objet of journal.keys()) garder(objet);
  }

  // --- Ce qu'on montre : le compte, avec les gestes d'ici par-dessus
  function ligne(id) {
    const la = id === REGLES ? regles : recus.get(id);
    const geste = journal.get(id);
    if (geste?.retire) return toucheeLe(la) > geste.retire ? la : undefined; // changé depuis sur un autre appareil : il reste
    return geste && (la || geste.sinon) ? fondre(la ?? geste.sinon, geste.valeurs) : la;
  }
  function publier() {
    const objets = [...new Set([...recus.keys(), ...journal.keys()])].filter((id) => id !== REGLES && ligne(id)).map((id) => ({ ...pourLAppli(ligne(id)), id }));
    const rates = [...journal].filter(([, geste]) => geste.echec);
    prevenirListe(objets, {
      provisoire,
      attente: lectureSeule ? [] : rates.map(([id]) => id),
      plein: rates.some(([, geste]) => geste.echec === "quota_exceeded"),
      fragile: rates.some(([id]) => !notes.has(id)),
    });
  }
  const publierRegles = () => prevenirRegles(pourLAppli(ligne(REGLES) ?? {}), regles !== null || injoignable);

  // --- L'envoi
  const joint = (async () => {
    const [db, user] = await Promise.all(["db", "user"].map((n) => window.claude.use(n)));
    const id = (await user?.id()) ?? "";
    reprendre(id);
    if (!db || !id) throw new Error("ni compte ni base");
    const chez = `data/users/${id}`;
    base = { carnet: db.collection(`${chez}/lists/carnet`), regles: db.doc(`${chez}/reglages`), retires: db.collection(`${chez}/lists/retires`) };
    user.can?.("data.write").then((permis) => { if (permis === false) { lectureSeule = true; publier(); } }, () => {});
  })().catch((e) => { injoignable = true; throw { code: "injoignable", message: String(e?.message ?? e) }; });
  joint.catch(() => {}); // l'échec est annoncé par « ecouter »

  const docDe = (id) => (id === REGLES ? base.regles : base.carnet.doc(id));
  /** Ce que le compte garde vraiment. Une copie d'ici peut ignorer ce qu'un autre appareil a changé. */
  async function relue(id) {
    const d = await docDe(id).get();
    if (!d.metadata?.fromCache) return d.data();
    if (provisoire || id === REGLES) throw PASSAGER;
    return recus.get(id);
  }
  /** Retient quand un objet a été retiré : un vieux geste resté sur un autre appareil ne le fera pas revenir. */
  async function tracer(id, heure) {
    try {
      await base.retires.doc(id).set({ heure });
    } catch (e) {
      if (e?.code === PASSAGER.code) throw e; // toute autre raison n'empêche pas de retirer : c'est ainsi qu'on fait de la place
    }
  }
  async function retraitDe(id) {
    const d = await base.retires.doc(id).get();
    if (d.metadata?.fromCache) throw PASSAGER;
    return d.data()?.heure ?? 0;
  }

  /** Fait passer un geste dans le compte, et rend la ligne telle qu'elle y est ensuite. Sauf un geste tout frais (« direct »),
   *  on relit d'abord le compte : seul ce qui est plus récent part. */
  async function passer(id, geste, direct) {
    const doc = docDe(id);
    const la = direct ? recus.get(id) : await relue(id);
    // Refusé alors que tout est en règle : on n'a pas le droit d'écrire. Un geste direct est d'abord revérifié.
    const ecrire = (envoi) => (direct ? envoi : envoi.catch((e) => { throw e?.code === REFUS ? LECTURE : e; }));
    if (geste.retire) {
      if (la && toucheeLe(la) > geste.retire) return la;
      await tracer(id, geste.retire); // même s'il n'y est pas : un autre onglet peut être en train de l'envoyer
      if (!la || journal.get(id) !== geste) return la; // rien à effacer, ou annulé entre-temps
      await ecrire(doc.delete());
      return undefined;
    }
    if (la) {
      const neuf = plusRecent(la, geste.valeurs);
      if (neuf) await ecrire(doc.update(neuf));
      return fondre(la, geste.valeurs);
    }
    if (!geste.sinon) throw ABSENT;
    if (!direct && await retraitDe(id) > heureDe(geste)) return undefined;
    const entier = fondre(geste.sinon, geste.valeurs);
    await ecrire(doc.set(entier));
    return entier;
  }

  async function envoyer(id) {
    await joint;
    const geste = journal.get(id);
    if (!geste) return;
    if (lectureSeule) throw LECTURE;
    const apres = await passer(id, geste, frais.delete(geste)).catch(async (e) => {
      if (e === ABSENT || ![REFUS, PASSAGER.code].includes(e?.code)) throw e;
      if (e.code === PASSAGER.code) await pause(700 + 800 * Math.random());
      return passer(id, geste, false); // un second essai, pas plus
    });
    if (id === REGLES) regles = fondre(regles, apres);
    else if (apres) recus.set(id, fondre(recus.get(id), apres));
    else recus.delete(id);
    if (apres || geste.retire) passes.set(id, { geste: reunir(passes.get(id)?.geste, geste), recu: Date.now() });
    if (journal.get(id) === geste) { journal.delete(id); garder(id); }
    if (!journal.size) delai = RENVOI.premier;
    publier();
    if (geste.retire && [...journal.values()].some((g) => g.echec === "quota_exceeded")) reessayer(); // de la place s'est libérée
  }
  /** Un envoi plus ancien, parti d'un autre appareil, a pu arriver après le nôtre et l'effacer : on redonne ce qui manque. */
  function recoller() {
    for (const [id, { geste, recu }] of passes) {
      const la = id === REGLES ? regles : recus.get(id);
      const tient = geste.retire ? !la || toucheeLe(la) > geste.retire : la && !plusRecent(la, geste.valeurs);
      if (tient || journal.has(id) || Date.now() - recu > CROISEMENT) continue;
      passes.delete(id);
      journal.set(id, geste);
      garder(id);
      faireSuivre(id).catch(() => {});
    }
  }
  function reporter(id, geste, code) { // le geste reste noté ici ; il partira plus tard
    const raison = code === "lent" ? geste?.echec || code : code ?? "inconnu"; // « trop lent » n'efface pas une raison plus précise
    if (geste && journal.get(id) === geste && geste.echec !== raison) { geste.echec = raison; garder(id); publier(); }
    programmer();
    return { envoye: false, durable: notes.has(id), code };
  }
  async function faireSuivre(id) {
    try {
      await aLaSuite(id, () => envoyer(id));
      return { envoye: true };
    } catch (e) {
      relire(id);
      const geste = journal.get(id);
      if (e === ABSENT) { // retiré sur un autre appareil : une mise à jour automatique ne le fait pas revenir
        if (geste && !geste.sinon && !geste.retire) { journal.delete(id); garder(id); publier(); }
        throw e;
      }
      if (!geste) return { envoye: true }; // un autre onglet l'a fait passer entre-temps
      if (e === LECTURE) lectureSeule = true;
      return reporter(id, geste, e?.code);
    }
  }
  /** Tant que quelque chose attend, on réessaie de soi-même, de moins en moins souvent. */
  function programmer() {
    if (renvoi || lectureSeule || !journal.size) return;
    renvoi = setTimeout(() => { renvoi = null; reessayer(); }, delai);
    renvoi.unref?.();
    delai = Math.min(RENVOI.dernier, delai * 2);
  }
  async function reessayer() {
    dernierRenvoi = Date.now();
    const ids = [...journal.keys()];
    // Un envoi sans réponse ne retient pas les suivants.
    for (let i = 0; i < ids.length; i += DE_FRONT) await Promise.all(ids.slice(i, i + DE_FRONT).map((id) => Promise.race([faireSuivre(id).catch(() => {}), pause(5000)])));
    publier();
  }
  // Le compte répond de nouveau : ce qui attendait repart, sans jamais tourner en boucle.
  const reprise = () => { if (journal.size && Date.now() - dernierRenvoi > 30_000) reessayer(); };
  globalThis.addEventListener?.("online", reprise);
  globalThis.addEventListener?.("storage", ({ key }) => { // un geste fait ou parti dans un autre onglet
    if (!key?.startsWith(cleDe(""))) return;
    const id = key.slice(cleDe("").length);
    relire(id);
    publier();
    if (id === REGLES) publierRegles();
    programmer(); // si cet autre onglet se ferme trop tôt, la suite part d'ici
  });

  /** Note un geste ici, puis l'envoie. */
  function noter(id, construire) {
    relire(id);
    const [avant, la] = [journal.get(id), ligne(id)];
    // Toujours plus tard que ce qu'on voit : l'horloge d'un autre appareil peut avancer.
    const heure = Math.max(Date.now(), 1 + derniere(la), 1 + (avant ? heureDe(avant) : 0));
    const geste = reunir(avant, construire(heure, la));
    journal.set(id, geste);
    if (!avant && !provisoire && id !== REGLES) frais.add(geste);
    garder(id);
    publier();
    if (id === REGLES) publierRegles();
    // Réseau muet : la base garde l'envoi pour plus tard, mais la personne n'a pas à attendre pour le savoir.
    return Promise.race([faireSuivre(id), pause(5000).then(() => reporter(id, geste, "lent"))]);
  }

  return {
    get support() { return lectureSeule ? "navigateur" : "compte"; },
    ecouter(surListe, surErreur) {
      prevenirListe = surListe;
      // Le service peut rester muet sans réseau : on prévient au bout de 10 s, sans jamais couper l'écoute.
      const alarme = setTimeout(() => surErreur({ code: "lent" }), 10_000);
      joint.then(() => {
        if (journal.size) publier();
        ecouterToujours(base.carnet, (instantane) => {
          const retour = provisoire && !instantane.metadata.fromCache;
          provisoire = instantane.metadata.fromCache;
          recus = new Map(instantane.docs.map((d) => [d.id, d.data()]));
          if (!provisoire) clearTimeout(alarme);
          publier();
          if (!provisoire) recoller();
          if (retour) reprise();
        }, (e) => {
          clearTimeout(alarme);
          provisoire = true; // la liste ne se met plus à jour : elle n'est plus sûre
          surErreur(e);
        });
      }).catch((e) => { clearTimeout(alarme); publier(); surErreur(e); });
    },
    ecouterReglages(surRegles, surSilence) {
      prevenirRegles = surRegles;
      const alarme = setTimeout(surSilence, 5000);
      joint.then(() => ecouterToujours(base.regles, (d) => {
        if (!d.exists && d.metadata?.fromCache) return; // absentes de la copie locale, pas forcément du compte
        clearTimeout(alarme);
        regles = d.data() ?? { maj: {} };
        publierRegles();
        if (!d.metadata?.fromCache) recoller();
      }, () => {})).catch(() => {
        clearTimeout(alarme);
        if (journal.has(REGLES)) publierRegles();
        else surSilence();
      });
    },
    enregistrer: ({ id, ...objet }) => noter(id, (heure) => ({ valeurs: voulu(objet, heure), sinon: {} })),
    completer: (id, valeurs, { id: _, ...reste }) => noter(id, (heure, la) => ({ valeurs: voulu(valeurs, heure), sinon: la ?? dater(net(reste), 1) })),
    async suivre(id, valeurs) {
      if (journal.get(id)?.retire) throw ABSENT;
      return noter(id, (heure) => ({ valeurs: dater(net(valeurs), heure) }));
    },
    supprimer: (id) => noter(id, (heure) => ({ retire: heure })),
    regler: (changement) => noter(REGLES, (heure) => ({ valeurs: voulu(changement, heure), sinon: {} })),
    reessayer,
  };
}
