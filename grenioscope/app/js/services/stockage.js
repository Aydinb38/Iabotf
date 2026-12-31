// Le carnet et les réglages. Trois supports, une seule interface :
//  - page Claude : espace privé du compte, retrouvé sur tous les appareils ;
//  - version autonome : base du navigateur (IndexedDB) ;
//  - à défaut : mémoire, le temps de la visite.

const attendre = (requete) => new Promise((ok, ko) => { requete.onsuccess = () => ok(requete.result); requete.onerror = () => ko(requete.error); });
export const nouvelId = () => Array.from(crypto.getRandomValues(new Uint8Array(10)), (n) => "abcdefghijkmnpqrstuvwxyz23456789"[n % 32]).join("");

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
  if (window.claude?.use) {
    const [db, user, fichiers] = await Promise.all(["db", "user", "assets"].map((n) => window.claude.use(n)));
    const id = db && user ? await user.id() : null;
    if (id) return dansLeCompte(db, id, fichiers);
  }
  try {
    return await dansLeNavigateur();
  } catch {
    return enMemoire();
  }
}

function dansLeCompte(db, id, fichiers) {
  const carnet = db.collection(`data/users/${id}/lists/carnet`);
  const reglages = db.doc(`data/users/${id}/reglages`);
  const aLaSuite = fileParCle();
  return {
    support: "compte",
    photos: Boolean(fichiers),
    ecouter(surListe, surErreur) {
      // Le service peut rester muet sans réseau : on prévient au bout de 10 s, sans jamais couper l'écoute.
      const alarme = setTimeout(() => surErreur({ code: "lent" }), 10_000);
      return carnet.onSnapshot((instantane) => {
        if (!instantane.metadata.fromCache) clearTimeout(alarme);
        surListe(instantane.docs.map((d) => ({ ...d.data(), id: d.id })), { provisoire: instantane.metadata.fromCache });
      }, (e) => { clearTimeout(alarme); surErreur(e); });
    },
    enregistrer: ({ id: cle, ...objet }) => aLaSuite(cle, () => carnet.doc(cle).set(JSON.parse(JSON.stringify(objet)))),
    supprimer: (cle) => aLaSuite(cle, () => carnet.doc(cle).delete()),
    lireReglages: async () => (await reglages.get()).data() ?? null,
    ecrireReglages: (r) => aLaSuite("reglages", () => reglages.set({ ...r })),
    garderPhoto: async (blob) => (fichiers ? (await fichiers.upload(blob)).id : null),
    urlPhoto: async (ref) => `/_blob/${ref}`,
    oublierPhoto: async (ref) => { await fichiers?.delete(ref); },
  };
}

async function dansLeNavigateur() {
  const ouverture = indexedDB.open("grenioscope", 1);
  ouverture.onupgradeneeded = () => {
    for (const nom of ["carnet", "photos", "divers"]) ouverture.result.createObjectStore(nom);
  };
  const base = await attendre(ouverture);
  const dans = (nom, mode = "readonly") => base.transaction(nom, mode).objectStore(nom);
  let prevenirListe = () => {};
  const relire = async () => {
    const [cles, valeurs] = await Promise.all([attendre(dans("carnet").getAllKeys()), attendre(dans("carnet").getAll())]);
    prevenirListe(valeurs.map((v, i) => ({ ...v, id: cles[i] })), { provisoire: false });
  };
  return {
    support: "appareil",
    photos: true,
    ecouter(surListe, surErreur) { prevenirListe = surListe; relire().catch(surErreur); return () => { prevenirListe = () => {}; }; },
    async enregistrer({ id, ...objet }) { await attendre(dans("carnet", "readwrite").put(objet, id)); await relire(); },
    async supprimer(id) { await attendre(dans("carnet", "readwrite").delete(id)); await relire(); },
    lireReglages: async () => (await attendre(dans("divers").get("reglages"))) ?? null,
    ecrireReglages: (r) => attendre(dans("divers", "readwrite").put(r, "reglages")),
    async garderPhoto(blob) { const ref = nouvelId(); await attendre(dans("photos", "readwrite").put(blob, ref)); return ref; },
    async urlPhoto(ref) { const b = await attendre(dans("photos").get(ref)); return b ? URL.createObjectURL(b) : null; },
    oublierPhoto: (ref) => attendre(dans("photos", "readwrite").delete(ref)),
  };
}

function enMemoire() {
  const objets = new Map();
  let reglages = null;
  let prevenirListe = () => {};
  const annoncer = () => prevenirListe([...objets].map(([id, o]) => ({ ...o, id })), { provisoire: false });
  return {
    support: "memoire",
    photos: false,
    ecouter(surListe) { prevenirListe = surListe; annoncer(); return () => { prevenirListe = () => {}; }; },
    async enregistrer({ id, ...o }) { objets.set(id, o); annoncer(); },
    async supprimer(id) { objets.delete(id); annoncer(); },
    lireReglages: async () => reglages,
    ecrireReglages: async (r) => { reglages = r; },
    garderPhoto: async () => null,
    urlPhoto: async () => null,
    oublierPhoto: async () => {},
  };
}
