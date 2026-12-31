// Le carnet joué au hasard : des gestes, des pannes, des pages fermées n'importe quand, sur un appareil, deux appareils ou deux
// onglets. À la fin, le réseau revient et tout est rouvert : le compte doit dire ce que la personne a voulu en dernier.
// L'horloge est simulée, chaque partie se rejoue à l'identique. SUITES=5000 pour en jouer plus, DEPART=5000 pour en jouer d'autres,
// GRAINE=42 pour en revoir une.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";

const SUITES = Number(process.env.SUITES ?? 150), DEPART = Number(process.env.DEPART ?? 0);
const lire = (f) => readFileSync(new URL(`../app/js/${f}`, import.meta.url), "utf8").replace(/^import .*$/gm, "").replace(/^export /gm, "");
const ouvrirCarnet = new Function("window", "localStorage", "setTimeout", "clearTimeout", "Date", "Math", "globalThis", `${lire("coeur/versions.js")}\n${lire("services/compte.js")}\nreturn dansLeCompte();`);

function hasard(graine) {
  let s = graine >>> 0;
  const rnd = () => { s = (s + 0x6d2b79f5) >>> 0; let t = Math.imul(s ^ (s >>> 15), 1 | s); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 2 ** 32; };
  return { rnd, entre: (a, b) => a + rnd() * (b - a), un: (l) => l[Math.floor(rnd() * l.length)] };
}

function creerHorloge() {
  let maintenant = 1.8e12, numero = 0;
  const file = [];
  return {
    maintenant: () => maintenant,
    dans(ms, f) {
      const r = { heure: maintenant + Math.max(0, ms), numero: numero++, f };
      const i = file.findIndex((x) => x.heure > r.heure);
      file.splice(i < 0 ? file.length : i, 0, r);
      return r;
    },
    annuler(r) { const i = file.indexOf(r); if (i >= 0) file.splice(i, 1); },
    async avancer(ms) {
      const fin = maintenant + ms;
      for (;;) {
        await new Promise((ok) => setImmediate(ok)); // laisse finir ce que le dernier réveil a déclenché
        if (!file.length || file[0].heure > fin) break;
        const r = file.shift();
        maintenant = r.heure;
        r.f();
      }
      maintenant = fin;
    },
  };
}

const CARNET = "data/users/moi/lists/carnet/";
const fusionner = (a, b) => ({ ...a, ...b, ...(b.maj && { maj: { ...a?.maj, ...b.maj } }) }); // « update » réunit les objets imbriqués

/** Le compte, partagé par toutes les pages. */
function creerMonde(graine, panne) {
  const h = hasard(graine);
  const horloge = creerHorloge();
  const docs = new Map();
  const pages = new Set();
  const trace = [];
  const monde = { ...h, horloge, docs, trace, panne };
  const appliquer = (op, chemin, d) => {
    if (op === "update" && !docs.has(chemin)) return false;
    if (op === "delete") docs.delete(chemin);
    else docs.set(chemin, op === "set" ? d : fusionner(docs.get(chemin), d));
    for (const p of pages) p.dans(h.entre(20, 400), p.rafraichir);
    return true;
  };

  /** Une page de l'appli. boite : ce que garde son navigateur ; plusieurs onglets partagent la même. */
  monde.ouvrir = async (nom, boite) => {
    const reveils = new Set(), enRoute = new Set(), ecoutes = new Set(), attente = new Map();
    let confirme = null;
    const page = { nom, boite, liste: [], infos: {}, abonnes: {} };
    page.dans = (ms, f) => { const r = horloge.dans(ms, () => { reveils.delete(r); f(); }); reveils.add(r); return r; };
    const duree = () => (monde.panne ? h.entre(20, 2500) : 20);
    const vue = (chemin) => { const m = attente.get(chemin); const la = confirme?.get(chemin); return !m ? la : m.op === "delete" ? undefined : m.op === "set" ? m.d : la && fusionner(la, m.d); };
    const instantane = (chemin, liste) => {
      const metadata = { fromCache: !confirme };
      const doc = (c) => { const d = vue(c); return { id: c.split("/").at(-1), exists: d !== undefined, data: () => d && structuredClone(d), metadata }; };
      return liste ? { metadata, docs: [...new Set([...confirme?.keys() ?? [], ...attente.keys()])].filter((c) => c.startsWith(chemin) && vue(c)).map(doc) } : doc(chemin);
    };
    const annoncer = () => { for (const e of ecoutes) e(); };
    page.rafraichir = () => { confirme = new Map(structuredClone([...docs])); annoncer(); };
    /** Une demande au compte : elle peut échouer avant ou après avoir été faite, ou rester sans réponse. */
    const demander = (faire) => new Promise((ok, ko) => {
      const sort = h.rnd() < monde.panne ? h.un(["avant", "apres", "perdue", "sans réponse"]) : "ok";
      const partie = { arriver() { enRoute.delete(partie); partie.resultat = faire(); } };
      if (sort !== "avant" && sort !== "perdue") enRoute.add(partie);
      page.dans(duree(), () => {
        if (enRoute.has(partie)) partie.arriver();
        page.dans(duree(), () => {
          if (sort === "ok") partie.resultat.erreur ? ko(partie.resultat.erreur) : ok(partie.resultat.valeur);
          else if (sort === "avant" || sort === "apres") ko({ code: "unavailable" });
        });
      });
    });
    const ecrire = (op, chemin, d) => {
      const m = { op, d: d && structuredClone(d) };
      attente.set(chemin, m);
      queueMicrotask(annoncer);
      const finir = () => { if (attente.get(chemin) === m) attente.delete(chemin); page.dans(10, page.rafraichir); };
      return demander(() => (appliquer(op, chemin, m.d) ? {} : { erreur: { code: "invalid_argument" } })).then(finir, (e) => { finir(); throw e; });
    };
    const ecouter = (chemin, liste) => (ok, ko) => {
      const dire = () => ok(instantane(chemin, liste));
      if (h.rnd() < monde.panne / 3) { page.dans(duree(), () => ko({ code: "unavailable" })); return () => {}; }
      page.dans(duree(), () => { ecoutes.add(dire); page.rafraichir(); });
      return () => ecoutes.delete(dire);
    };
    const doc = (chemin) => ({
      get: () => demander(() => ({ valeur: { exists: docs.has(chemin), data: () => structuredClone(docs.get(chemin)), metadata: { fromCache: false } } })),
      set: (d) => ecrire("set", chemin, d), update: (d) => ecrire("update", chemin, d), delete: () => ecrire("delete", chemin), onSnapshot: ecouter(chemin, false),
    });
    const injoignable = h.rnd() < monde.panne / 4, inconnu = injoignable && h.rnd() < 0.5;
    const capacites = { user: { id: async () => (inconnu ? null : "moi") }, db: injoignable ? null : { doc, collection: (c) => ({ doc: (id) => doc(`${c}/${id}`), onSnapshot: ecouter(`${c}/`, true) }) } };
    const changer = (cle) => { for (const p of pages) if (p !== page && p.boite === boite) p.dans(h.entre(1, 10), () => p.abonnes.storage?.({ key: cle })); };
    const local = new Proxy({}, {
      get: (_, m) => ({ getItem: (k) => boite.get(k) ?? null, setItem: (k, v) => { boite.set(k, v); changer(k); }, removeItem: (k) => { if (boite.delete(k)) changer(k); } })[m],
      ownKeys: () => [...boite.keys()], getOwnPropertyDescriptor: () => ({ enumerable: true, configurable: true }),
    });
    page.s = ouvrirCarnet({ claude: { use: async (n) => capacites[n] } }, local, (f, ms) => page.dans(ms, f), (r) => { horloge.annuler(r); reveils.delete(r); }, { now: horloge.maintenant },
      Object.assign(Object.create(Math), { random: h.rnd, max: Math.max, min: Math.min }), { addEventListener: (n, f) => { page.abonnes[n] = f; } });
    pages.add(page);
    page.s.ecouter((liste, infos) => Object.assign(page, { liste, infos }), () => {});
    page.s.ecouterReglages((regles) => { page.regles = regles; }, () => {});
    /** Ce qui était en route est arrivé, ou n'arrivera jamais. */
    page.fermer = () => { pages.delete(page); for (const r of reveils) horloge.annuler(r); for (const p of [...enRoute]) if (h.rnd() < 0.5) p.arriver(); enRoute.clear(); };
    trace.push(`${nom} : page ouverte${injoignable ? ", compte injoignable" : ""}`);
    return page;
  };
  return monde;
}

const sansHeures = ({ maj, touche, ...d }) => d;

/** Une personne fait des gestes, puis tout est rouvert avec un bon réseau. Rend ce qui n'est pas comme elle l'a voulu. */
async function jouer(graine, { appareils = 1, onglets = 1, ensemble = onglets > 1, panne = 0.35, gestes = 10 }) {
  const m = creerMonde(graine * 7919, panne);
  const { horloge, rnd, un, entre, trace } = m;
  const boites = Array.from({ length: appareils }, () => new Map());
  const noms = boites.flatMap((boite, a) => Array.from({ length: onglets }, (_, o) => ({ boite, nom: appareils > 1 ? `appareil ${a + 1}` : `onglet ${o + 1}` })));
  const ouvrir = (i) => m.ouvrir(noms[i].nom, noms[i].boite);
  const voulu = new Map(); // id → ce que la personne a noté elle-même (pas « juste », que l'appli met à jour), ou null une fois retiré
  const regles = {};
  const pages = [];
  for (let i = 0; i < (ensemble ? noms.length : 1); i++) pages[i] = await ouvrir(i);
  let ici = 0, n = 0;
  await horloge.avancer(3500);
  const modifier = (p, objet, valeurs) => {
    voulu.set(objet.id, { ...voulu.get(objet.id), ...valeurs }); // retiré ailleurs sans que cet écran le sache : le dernier geste le remet
    trace.push(`${p.nom} : modifier ${objet.id} ${JSON.stringify(valeurs)}`);
    p.s.completer(objet.id, valeurs, objet);
  };
  for (let g = 1; g <= gestes; g++) {
    const p = pages[ici];
    const de = rnd();
    const vus = p.liste.map((o) => o.id);
    if (de < 0.18 && noms.length > 1) { // la personne passe sur un autre appareil, ou un autre onglet
      await horloge.avancer(entre(0, 9000));
      if (!ensemble) p.fermer();
      ici = (ici + 1) % noms.length;
      if (!ensemble) { pages[ici] = await ouvrir(ici); await horloge.avancer(4500); }
      trace.push(`-- passe sur ${pages[ici].nom}, qui montre : ${pages[ici].liste.map((o) => `${o.id} ${o.statut}`).join(", ") || "rien"}`);
    } else if (de < 0.26) {
      p.fermer();
      pages[ici] = await ouvrir(ici);
      await horloge.avancer(entre(0, 4000));
    } else if (de < 0.32) {
      const regle = { [un(["coef", "beneficeMin"])]: g };
      Object.assign(regles, regle);
      trace.push(`${p.nom} : règle ${JSON.stringify(regle)}`);
      p.s.regler(regle);
    } else if (de < 0.5 || !vus.length) {
      const id = `x${++n}`;
      const o = { nom: id, statut: "vu", paye: null };
      voulu.set(id, o);
      trace.push(`${p.nom} : garder ${id}`);
      p.s.enregistrer({ id, ...o });
    } else if (de < 0.76) modifier(p, un(p.liste), un([{ statut: "achete", paye: g }, { statut: "vendu", vendu: g * 10 }, { notes: `note ${g}` }]));
    else if (de < 0.82) { // le prix suit l'analyse, sans que la personne y soit pour rien
      const id = un(vus);
      trace.push(`${p.nom} : prix de ${id} mis à jour tout seul`);
      p.s.suivre(id, { juste: g }).catch(() => {});
    } else if (de < 0.95) {
      const { id, ...o } = un(p.liste);
      voulu.set(id, null);
      trace.push(`${p.nom} : retirer ${id}`);
      p.s.supprimer(id);
      if (rnd() < 0.4) {
        await horloge.avancer(entre(0, 3000));
        const { juste, ...note } = o;
        voulu.set(id, note);
        trace.push(`${p.nom} : annuler le retrait de ${id}`);
        p.s.enregistrer({ id, ...o });
      }
    } else p.s.reessayer();
    await horloge.avancer(rnd() < 0.4 ? 50 : entre(0, 9000));
  }
  for (const p of pages) p?.fermer();
  m.panne = 0;
  await horloge.avancer(5000);
  for (let k = 1; k <= noms.length; k++) { const p = await ouvrir((ici + k) % noms.length); await horloge.avancer(90_000); p.fermer(); }

  const pb = [];
  for (const [id, o] of voulu) {
    const d = m.docs.get(CARNET + id);
    if (o && !d) pb.push(`${id} perdu`);
    else if (!o && d) pb.push(`${id} revenu alors qu'il était retiré : ${JSON.stringify(sansHeures(d))}`);
    else if (o && !d.nom) pb.push(`${id} incomplet : ${JSON.stringify(sansHeures(d))}`);
    else if (o) for (const [k, v] of Object.entries(o)) if ((d[k] ?? null) !== (v ?? null)) pb.push(`${id}.${k} : voulu ${v}, gardé ${d[k]}`);
  }
  const gardees = m.docs.get("data/users/moi/reglages") ?? {};
  for (const [k, v] of Object.entries(regles)) if (gardees[k] !== v) pb.push(`règle ${k} : voulu ${v}, gardé ${gardees[k]}`);
  for (const b of boites) if (b.size) pb.push(`encore en attente : ${[...b.keys()]}`);
  return { pb, trace };
}

const PARTIES = {
  "un appareil": {}, "deux appareils": { appareils: 2 }, "deux onglets": { onglets: 2 },
  "deux appareils ouverts ensemble": { appareils: 2, ensemble: true }, "deux appareils, sans panne": { appareils: 2, panne: 0 },
};
for (const [nom, options] of Object.entries(PARTIES)) {
  test(`${nom} : ${SUITES} parties au hasard, et le compte dit toujours la dernière volonté`, async () => {
    const graines = process.env.GRAINE ? [Number(process.env.GRAINE)] : Array.from({ length: SUITES }, (_, i) => DEPART + i + 1);
    const ratees = [];
    while (graines.length) {
      const lot = graines.splice(0, 50);
      const parties = await Promise.all(lot.map((g) => jouer(g, options)));
      parties.forEach(({ pb, trace }, i) => { if (pb.length) ratees.push({ graine: lot[i], pb, trace }); });
    }
    const [premiere] = ratees.sort((a, b) => a.trace.length - b.trace.length);
    assert.equal(ratees.length, 0, premiere && `${ratees.length} parties ratées, la plus courte (GRAINE=${premiere.graine}) :\n${premiere.trace.join("\n")}\n=> ${premiere.pb.join("\n=> ")}`);
  });
}
