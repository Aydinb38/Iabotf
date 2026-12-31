// Le carnet et les réglages. Trois supports, une seule interface :
//  - page Claude : espace privé du compte, retrouvé sur tous les appareils ;
//  - version autonome : base du navigateur (IndexedDB) ;
//  - à défaut : mémoire, le temps de la visite.
// « enregistrer » écrit l'objet entier ; « completer » ne touche qu'aux valeurs données, et ne fait pas revenir un objet
// retiré. Les deux répondent { envoye: true }, ou { envoye: false, durable, code } quand le compte n'a pas encore reçu le geste.

const ABSENT = { code: "invalid_argument", message: "cet objet n'est plus au carnet" };
const attendre = (requete) => new Promise((ok, ko) => { requete.onsuccess = () => ok(requete.result); requete.onerror = () => ko(requete.error); });
const pause = (ms) => new Promise((ok) => { setTimeout(ok, ms); });

/** Une écriture à la fois par objet : deux gestes rapides s'enregistrent dans l'ordre. */
function fileParCle() {
  const files = new Map();
  return (cle, ecrire) => {
    const suite = (files.get(cle) ?? Promise.resolve()).catch(() => {}).then(ecrire);
    files.set(cle, suite);
    return suite;
  };
}

export async function ouvrirStockage() {
  if (window.claude?.use) return dansLeCompte();
  try {
    return await dansLeNavigateur();
  } catch {
    return enMemoire();
  }
}

const JOURNAL = "grenioscope.attente/";

/** Le carnet du compte, doublé d'un journal dans le navigateur : chaque geste y est noté avant de partir, et n'en sort
 *  qu'une fois reçu par le compte. Sans réseau, ou si la page se ferme trop tôt, rien n'est perdu. */
function dansLeCompte() {
  const journal = new Map(); // id → { tout, valeurs } ou { retire: true } ; « echec » : pourquoi l'envoi a raté, ou « lent » s'il traîne
  const notes = new Set(); // gestes que le navigateur garde vraiment
  const aLaSuite = fileParCle();
  let compte = "", carnet = null, reglages = null;
  let recus = []; // la dernière liste donnée par le compte
  let provisoire = true, dernierRenvoi = 0, prevenirListe = () => {};

  const cleDe = (id) => `${JOURNAL}${compte}/${id}`;
  function garder(id) {
    try {
      if (journal.has(id)) { localStorage.setItem(cleDe(id), JSON.stringify(journal.get(id))); notes.add(id); }
      else { localStorage.removeItem(cleDe(id)); notes.delete(id); }
    } catch { /* le navigateur refuse de garder : on le dira avec « durable: false » */ }
  }
  /** Reprend les gestes restés en route à une visite précédente. Ceux d'une autre personne restent où ils sont. */
  function reprendre(id) {
    try {
      for (const cle of Object.keys(localStorage).filter((k) => k.startsWith(JOURNAL))) {
        const [de, objet] = cle.slice(JOURNAL.length).split("/");
        if (de && de !== id) continue;
        if (!journal.has(objet)) journal.set(objet, JSON.parse(localStorage.getItem(cle)));
        if (!de && id) localStorage.removeItem(cle); // noté avant de savoir dans quel compte on est
      }
    } catch { /* journal illisible ou refusé : il ne vaut que pour cette visite */ }
    compte = id;
    for (const objet of journal.keys()) garder(objet);
  }

  function appliquer(lignes, id, { retire, tout, valeurs }) {
    if (retire) lignes.delete(id);
    else if (tout) lignes.set(id, { ...valeurs, id });
    else if (lignes.has(id)) lignes.set(id, { ...lignes.get(id), ...valeurs });
    return lignes;
  }
  const lignes = () => [...journal].reduce((l, [id, geste]) => appliquer(l, id, geste), new Map(recus.map((o) => [o.id, o])));
  function publier() {
    const l = lignes();
    const attente = [...journal.keys()].filter((id) => journal.get(id).echec && l.has(id));
    prevenirListe([...l.values()], { provisoire, attente, plein: attente.some((id) => journal.get(id).echec === "quota_exceeded") });
  }

  const joint = (async () => {
    const [db, user] = await Promise.all(["db", "user"].map((n) => window.claude.use(n)));
    const id = (await user?.id()) ?? "";
    reprendre(id);
    if (!db || !id) throw new Error("ni compte ni base");
    carnet = db.collection(`data/users/${id}/lists/carnet`);
    reglages = db.doc(`data/users/${id}/reglages`);
  })().catch((e) => { throw { code: "injoignable", message: String(e?.message ?? e) }; });
  joint.catch(() => {}); // l'échec est annoncé par « ecouter »

  async function envoyer(id) {
    await joint;
    const geste = journal.get(id);
    if (!geste) return;
    const doc = carnet.doc(id);
    const ecrire = () => (geste.retire ? doc.delete() : geste.tout ? doc.set(geste.valeurs) : doc.update(geste.valeurs));
    await ecrire().catch(async (e) => {
      if (e?.code !== "unavailable") throw e;
      await pause(700 + 800 * Math.random()); // panne passagère : un second essai, pas plus
      await ecrire();
    });
    recus = [...appliquer(new Map(recus.map((o) => [o.id, o])), id, geste).values()];
    if (journal.get(id) !== geste) return; // un autre geste a suivi : il partira à son tour
    journal.delete(id);
    garder(id);
    publier();
  }
  function reporter(id, geste, code) { // le geste reste noté ici ; il partira plus tard
    const raison = code === "lent" ? geste?.echec || code : code ?? "inconnu"; // « trop lent » n'efface pas une raison plus précise
    if (geste && journal.get(id) === geste && geste.echec !== raison) { geste.echec = raison; garder(id); publier(); }
    return { envoye: false, durable: notes.has(id), code };
  }
  async function faireSuivre(id) {
    try {
      await aLaSuite(id, () => envoyer(id));
      return { envoye: true };
    } catch (e) {
      const geste = journal.get(id);
      if (e?.code === ABSENT.code && geste && !geste.tout && !geste.retire) { // retiré sur un autre appareil
        journal.delete(id);
        garder(id);
        publier();
        throw e;
      }
      return reporter(id, geste, e?.code);
    }
  }
  function noter(id, geste) {
    const avant = journal.get(id);
    const suivi = geste.retire || geste.tout || !avant ? geste : { tout: avant.tout, valeurs: { ...avant.valeurs, ...geste.valeurs } };
    journal.set(id, suivi);
    garder(id);
    publier();
    // Réseau muet : la base garde l'envoi pour plus tard, mais la personne n'a pas à attendre pour le savoir.
    return Promise.race([faireSuivre(id), pause(5000).then(() => reporter(id, suivi, "lent"))]);
  }
  async function reessayer() {
    dernierRenvoi = Date.now();
    await Promise.all([...journal.keys()].map((id) => {
      try { // un autre onglet a pu envoyer ce geste, ou le compléter, depuis qu'on l'a lu
        const note = localStorage.getItem(cleDe(id));
        if (note) journal.set(id, JSON.parse(note));
        else if (notes.has(id)) journal.delete(id);
      } catch { /* pas de journal ici : on renvoie ce qu'on a en mémoire */ }
      return faireSuivre(id).catch(() => {});
    }));
    publier();
  }
  // Le compte répond de nouveau : ce qui attendait repart, sans jamais tourner en boucle.
  const reprise = () => { if (journal.size && Date.now() - dernierRenvoi > 30_000) reessayer(); };
  globalThis.addEventListener?.("online", reprise);

  const net = (valeurs) => JSON.parse(JSON.stringify(valeurs)); // la base refuse undefined
  return {
    support: "compte",
    ecouter(surListe, surErreur) {
      prevenirListe = surListe;
      // Le service peut rester muet sans réseau : on prévient au bout de 10 s, sans jamais couper l'écoute.
      const alarme = setTimeout(() => surErreur({ code: "lent" }), 10_000);
      let delai = 4000;
      const suivre = () => carnet.onSnapshot((instantane) => {
        const retour = provisoire && !instantane.metadata.fromCache;
        provisoire = instantane.metadata.fromCache;
        recus = instantane.docs.map((d) => ({ ...d.data(), id: d.id }));
        if (!provisoire) { clearTimeout(alarme); delai = 4000; }
        publier();
        if (retour) reprise();
      }, (e) => {
        clearTimeout(alarme);
        provisoire = true; // la liste ne se met plus à jour : elle n'est plus sûre
        surErreur(e?.code === "unavailable" ? { code: "lent" } : e);
        if (e?.code !== "unavailable") return;
        setTimeout(suivre, delai * (1 + Math.random())); // seule une nouvelle écoute peut reprendre
        delai = Math.min(60_000, delai * 2);
      });
      joint.then(() => { if (journal.size) publier(); suivre(); }).catch((e) => { clearTimeout(alarme); publier(); surErreur(e); });
    },
    enregistrer: ({ id, ...objet }) => noter(id, { tout: true, valeurs: net(objet) }),
    async completer(id, valeurs) {
      if (journal.get(id)?.retire || (!provisoire && !lignes().has(id))) throw ABSENT;
      return noter(id, { tout: false, valeurs: net(valeurs) });
    },
    supprimer: (id) => noter(id, { retire: true }),
    reessayer,
    async lireReglages() {
      await joint;
      const d = await reglages.get();
      if (!d.exists && d.metadata?.fromCache) throw { code: "unavailable" }; // absent de la copie locale, pas forcément du compte
      return d.data() ?? null;
    },
    async ecrireReglages(r) { await joint; await aLaSuite("reglages", () => reglages.set({ ...r })); },
  };
}

async function dansLeNavigateur() {
  const ouverture = indexedDB.open("grenioscope", 1);
  ouverture.onupgradeneeded = () => {
    for (const nom of ["carnet", "divers"]) ouverture.result.createObjectStore(nom);
  };
  const base = await attendre(ouverture);
  const lire = (nom, geste) => attendre(geste(base.transaction(nom).objectStore(nom)));
  /** Une écriture n'est faite que quand la transaction est finie : un téléphone plein la refuse au dernier moment. */
  const ecrire = (nom, geste) => new Promise((ok, ko) => {
    const transaction = base.transaction(nom, "readwrite");
    transaction.oncomplete = () => ok({ envoye: true });
    transaction.onabort = () => ko({ code: transaction.error?.name === "QuotaExceededError" ? "quota_exceeded" : "unavailable" });
    geste(transaction.objectStore(nom), ko);
  });
  let prevenirListe = () => {};
  const relire = async () => {
    const [cles, valeurs] = await Promise.all([lire("carnet", (c) => c.getAllKeys()), lire("carnet", (c) => c.getAll())]);
    prevenirListe(valeurs.map((v, i) => ({ ...v, id: cles[i] })), { provisoire: false, attente: [] });
  };
  const puisRelire = async (ecriture) => { const r = await ecriture; await relire(); return r; };
  return {
    support: "appareil",
    ecouter(surListe, surErreur) { prevenirListe = surListe; relire().catch(surErreur); },
    enregistrer: ({ id, ...objet }) => puisRelire(ecrire("carnet", (c) => c.put(objet, id))),
    completer: (id, valeurs) => puisRelire(ecrire("carnet", (c, refuser) => { // lecture et écriture dans la même transaction : rien ne se glisse entre les deux
      const lecture = c.get(id);
      lecture.onsuccess = () => (lecture.result ? c.put({ ...lecture.result, ...valeurs }, id) : refuser(ABSENT));
    })),
    supprimer: (id) => puisRelire(ecrire("carnet", (c) => c.delete(id))),
    reessayer: async () => {},
    lireReglages: async () => (await lire("divers", (d) => d.get("reglages"))) ?? null,
    ecrireReglages: (r) => ecrire("divers", (d) => d.put(r, "reglages")),
  };
}

function enMemoire() {
  const objets = new Map();
  let reglages = null;
  let prevenirListe = () => {};
  const annoncer = () => { prevenirListe([...objets].map(([id, o]) => ({ ...o, id })), { provisoire: false, attente: [] }); return { envoye: true }; };
  return {
    support: "memoire",
    ecouter(surListe) { prevenirListe = surListe; annoncer(); },
    async enregistrer({ id, ...o }) { objets.set(id, o); return annoncer(); },
    async completer(id, valeurs) {
      if (!objets.has(id)) throw ABSENT;
      objets.set(id, { ...objets.get(id), ...valeurs });
      return annoncer();
    },
    async supprimer(id) { objets.delete(id); return annoncer(); },
    reessayer: async () => {},
    lireReglages: async () => reglages,
    ecrireReglages: async (r) => { reglages = r; },
  };
}
