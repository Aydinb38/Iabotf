// Le carnet et les règles d'achat. Trois supports, une seule interface :
//  - page Claude : espace privé du compte, retrouvé sur tous les appareils (compte.js) ;
//  - version autonome : base du navigateur (IndexedDB) ;
//  - à défaut : mémoire, le temps de la visite.
// « enregistrer » écrit l'objet entier ; « completer » note ce que la personne change, avec le reste de l'objet au cas où il
// manquerait ; « suivre » met à jour les prix tout seul, et ne fait pas revenir un objet retiré.
// Tous répondent { envoye: true }, ou { envoye: false, durable, code } quand le compte n'a pas encore reçu le geste.
import { ABSENT, dansLeCompte } from "./compte.js";

const attendre = (requete) => new Promise((ok, ko) => { requete.onsuccess = () => ok(requete.result); requete.onerror = () => ko(requete.error); });

export async function ouvrirStockage() {
  if (window.claude?.use) return dansLeCompte();
  try {
    return await dansLeNavigateur();
  } catch {
    return enMemoire();
  }
}

async function dansLeNavigateur() {
  function ouvrir() {
    const ouverture = indexedDB.open("grenioscope", 1);
    ouverture.onupgradeneeded = () => {
      for (const nom of ["carnet", "divers"]) ouverture.result.createObjectStore(nom);
    };
    return attendre(ouverture);
  }
  let base = await ouvrir();
  /** Après une longue veille, le navigateur a pu fermer la base : on la rouvre, une fois. */
  async function avecLaBase(travailler) {
    try {
      return await travailler();
    } catch (e) {
      if (e?.name !== "InvalidStateError") throw e;
      base = await ouvrir();
      return travailler();
    }
  }
  const lire = (nom, geste) => avecLaBase(() => attendre(geste(base.transaction(nom).objectStore(nom))));
  /** Une écriture n'est faite que quand la transaction est finie : un téléphone plein la refuse au dernier moment. */
  const ecrire = (nom, geste) => avecLaBase(() => new Promise((ok, ko) => {
    const transaction = base.transaction(nom, "readwrite");
    transaction.oncomplete = () => ok({ envoye: true });
    transaction.onabort = () => ko({ code: transaction.error?.name === "QuotaExceededError" ? "quota_exceeded" : "unavailable" });
    geste(transaction.objectStore(nom), ko);
  }));
  /** Lecture et écriture dans la même transaction : rien ne se glisse entre les deux. @param sinon ce qui en tient lieu s'il manque */
  const completer = (nom, cle, valeurs, sinon) => ecrire(nom, (c, refuser) => {
    const lecture = c.get(cle);
    lecture.onsuccess = () => { const la = lecture.result ?? sinon; if (la) c.put({ ...la, ...valeurs }, cle); else refuser(ABSENT); };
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
    ecouterReglages(surRegles, surSilence) { lire("divers", (d) => d.get("reglages")).then((r) => surRegles(r ?? {}, true), surSilence); },
    enregistrer: ({ id, ...objet }) => puisRelire(ecrire("carnet", (c) => c.put(objet, id))),
    completer: (id, valeurs, { id: _, ...reste }) => puisRelire(completer("carnet", id, valeurs, reste)),
    suivre: (id, valeurs) => puisRelire(completer("carnet", id, valeurs)),
    supprimer: (id) => puisRelire(ecrire("carnet", (c) => c.delete(id))),
    regler: (changement) => completer("divers", "reglages", changement, {}),
    reessayer: async () => {},
  };
}

function enMemoire() {
  const objets = new Map();
  let prevenirListe = () => {};
  const annoncer = () => { prevenirListe([...objets].map(([id, o]) => ({ ...o, id })), { provisoire: false, attente: [] }); return { envoye: true }; };
  return {
    support: "memoire",
    ecouter(surListe) { prevenirListe = surListe; annoncer(); },
    ecouterReglages(surRegles) { surRegles({}, true); },
    async enregistrer({ id, ...o }) { objets.set(id, o); return annoncer(); },
    async completer(id, valeurs, { id: _, ...reste }) { objets.set(id, { ...reste, ...objets.get(id), ...valeurs }); return annoncer(); },
    async suivre(id, valeurs) {
      if (!objets.has(id)) throw ABSENT;
      objets.set(id, { ...objets.get(id), ...valeurs });
      return annoncer();
    },
    async supprimer(id) { objets.delete(id); return annoncer(); },
    regler: async () => ({ envoye: true }),
    reessayer: async () => {},
  };
}
