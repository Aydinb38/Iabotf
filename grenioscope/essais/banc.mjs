// Banc d'essai de l'interface : sert l'appli, installe un faux Claude et ouvre des pages comme un téléphone ou un ordinateur.
// Playwright n'est pas une dépendance de l'appli : « npm install --no-save playwright » avant de lancer les parcours.
import { test } from "node:test";
import assert from "node:assert/strict";
import { createServer } from "node:http";
import { mkdtemp, readFile } from "node:fs/promises";
import { tmpdir } from "node:os";
import { extname, join } from "node:path";
import { createRequire } from "node:module";

const { chromium } = createRequire(import.meta.url)("playwright");
const APP = join(import.meta.dirname, "../app");
const TYPES = { ".html": "text/html; charset=utf-8", ".js": "text/javascript", ".css": "text/css", ".json": "application/json", ".woff2": "font/woff2" };

export const ouvrirNavigateur = () => chromium.launch();

export function servir() {
  return new Promise((ok) => {
    const s = createServer(async (req, res) => {
      const chemin = new URL(req.url, "http://x").pathname;
      try {
        const f = join(APP, chemin === "/" ? "index.html" : chemin);
        const contenu = await readFile(f);
        res.writeHead(200, { "content-type": TYPES[extname(f)] ?? "application/octet-stream" }).end(contenu);
      } catch {
        res.writeHead(404).end("introuvable");
      }
    }).listen(0, "127.0.0.1", () => ok({ url: `http://127.0.0.1:${s.address().port}/`, fermer: () => s.close() }));
  });
}

/** Remplace window.claude avant le chargement de la page. Chaque appel consomme une réponse de la liste.
 *  Pannes à la demande : muet, reglagesMuets, claudeMuet (la base, les réglages, la connexion ne répondent pas),
 *  copie (ce que montre la copie locale avant la vraie réponse, ou à tout moment avec __temoin.copie), carnetDelai, ecritureDelai en ms ;
 *  refuserEcriture, refuserReglages, refuserFichier : code de l'erreur ; permis: false pour un visiteur qui ne peut rien écrire.
 *  Une réponse « retenue » n'arrive qu'une fois « livrer » posé. Elles se changent en cours de route avec pannes(). */
function installer(c) {
  // Le compte et les réponses déjà données survivent à un rechargement de la page, comme en vrai.
  const garde = JSON.parse(sessionStorage.getItem("banc") ?? "null") ?? { carnet: c.carnet, autres: c.reglages ? { reglages: c.reglages } : {}, reponses: 0 };
  const garder = () => sessionStorage.setItem("banc", JSON.stringify({ carnet: Object.fromEntries(magasin), autres: Object.fromEntries(autres), reponses: garde.reponses }));
  const magasin = new Map(Object.entries(garde.carnet)); // les lignes du carnet
  const autres = new Map(Object.entries(garde.autres)); // les règles d'achat, et la trace des objets retirés
  const ecouteurs = new Set();
  const attendre = (ms, signal) => new Promise((ok, ko) => {
    const t = setTimeout(ok, ms);
    signal?.addEventListener("abort", () => { clearTimeout(t); ko({ code: "cancelled", message: "" }); });
  });
  const tantQue = async (retenu, signal) => { while (retenu()) await attendre(20, signal); };
  const suite = c.reponses.slice(garde.reponses);
  const pannes = c;
  const temoin = { appels: [], magasin, telecharge: null, reglages: null, pannes };
  window.__temoin = temoin;

  const sample = async (consigne, o = {}) => {
    const appel = { consigne, images: o.images?.length ?? 0, octets: o.images?.map((b) => b.size), web: Boolean(o.webSearch), cache: o.cache, arrete: false };
    o.signal?.addEventListener("abort", () => { appel.arrete = !appel.fini; });
    temoin.appels.push(appel);
    const r = suite.shift() ?? { text: "{}" };
    garde.reponses++;
    garder();
    await attendre(r.delai ?? 30, o.signal);
    await tantQue(() => r.retenue && !pannes.livrer, o.signal);
    if (r.code) throw { ...r };
    if (o.onText) for (let i = 1; i <= 4; i++) { o.onText({ text: r.text.slice(0, (r.text.length * i) / 4), delta: "" }); await attendre(r.delai ? r.delai / 4 : 5, o.signal); }
    appel.fini = true;
    return { text: r.text, truncated: false, ...(o.webSearch ? { sources: r.sources ?? [] } : {}) };
  };
  sample.limits = async () => ({
    maxPromptBytes: 262144,
    ...(c.photos ? { images: { maxCount: 20, maxInputBytes: 2e7, mediaTypes: ["image/jpeg"] } } : {}),
    ...(c.web ? { webSearch: { maxSearches: 10 } } : {}),
  });

  const lu = (id, d, fromCache = false) => ({ id, exists: d !== undefined, data: () => d && Object.freeze(structuredClone(d)), metadata: { fromCache, hasPendingWrites: false } });
  const montrer = (docs, fromCache) => { for (const f of ecouteurs) f({ docs: Object.entries(docs).map(([id, d]) => lu(id, d, fromCache)), metadata: { fromCache, hasPendingWrites: false } }); };
  let ouvert = false;
  const annoncer = () => { if (ouvert && !pannes.muet) montrer(Object.fromEntries(magasin), false); };
  const ecrire = async (f) => {
    await attendre(pannes.ecritureDelai ?? 5);
    await tantQue(() => pannes.muet); // la vraie base garde l'envoi, et ne répond qu'au retour du réseau
    if (pannes.refuserEcriture) throw { code: pannes.refuserEcriture };
    f();
    garder();
    annoncer();
  };
  /** Comme la vraie base : « update » veut un document qui existe, et réunit les objets imbriqués. */
  const fauxDocument = (ou, id) => ({
    get: async () => { await attendre(5); await tantQue(() => pannes.muet); return lu(id, ou.get(id)); },
    set: (d) => ecrire(() => ou.set(id, structuredClone(d))),
    update: (d) => ecrire(() => { const la = ou.get(id); if (!la) throw { code: "invalid_argument" }; ou.set(id, { ...la, ...structuredClone(d), maj: { ...la.maj, ...d.maj } }); }),
    delete: () => ecrire(() => ou.delete(id)),
  });
  const db = {
    collection: (chemin) => (chemin.endsWith("/retires") ? { doc: (id) => fauxDocument(autres, `retires/${id}`) } : {
      onSnapshot(f) {
        ecouteurs.add(f);
        temoin.copie = (docs) => montrer(docs, true);
        if (c.copie) setTimeout(() => temoin.copie(c.copie), 10);
        setTimeout(() => { ouvert = true; annoncer(); }, c.carnetDelai ?? 20);
        return () => ecouteurs.delete(f);
      },
      doc: (id) => {
        const ligne = fauxDocument(magasin, id);
        return { ...ligne, update: (d) => { temoin.modifie = Object.keys(d); return ligne.update(d); } };
      },
    }),
    doc(chemin) {
      const nom = chemin.split("/").at(-1);
      const doc = fauxDocument(autres, nom);
      if (nom !== "reglages") return doc;
      const lire = async () => { await tantQue(() => pannes.reglagesMuets); if (pannes.refuserReglages) throw { code: pannes.refuserReglages }; return doc.get(); };
      const noter = (ecriture) => ecriture.then(() => { temoin.reglages = sansHeures(autres.get(nom)); });
      return { get: lire, set: (d) => noter(doc.set(d)), update: (d) => noter(doc.update(d)), onSnapshot: (f, rate) => { lire().then((d) => { f(d); temoin.reglagesLus = true; }, rate); return () => {}; } };
    },
  };
  const sansHeures = ({ maj, touche, ...d }) => d;
  // Ce que la personne fait sur un autre appareil.
  temoin.ailleurs = (id, valeurs) => {
    const la = magasin.get(id);
    const heure = Date.now();
    const suite = { ...valeurs, touche: heure };
    if (valeurs) magasin.set(id, { ...la, ...suite, maj: { ...la?.maj, ...Object.fromEntries(Object.keys(suite).map((k) => [k, heure])) } });
    else { magasin.delete(id); autres.set(`retires/${id}`, { heure }); }
    garder();
    annoncer();
  };
  const capacites = {
    sample: c.claude ? sample : null,
    db: c.compte ? db : null,
    user: c.compte ? { id: async () => "moi", can: async () => c.permis ?? null } : null,
    downloads: { save: async (f) => { if (pannes.refuserFichier) throw { code: pannes.refuserFichier }; temoin.telecharge = f; return { status: "saved" }; } },
  };
  window.claude = {
    use: async (nom) => { if (nom === "sample") await tantQue(() => pannes.claudeMuet); return capacites[nom] ?? null; },
    ...(c.chaud ? { hot: { data: c.chaud, snapshot: (f) => { temoin.copier = f; }, ready: (f) => f(c.chaud) } } : {}),
  };
}

const ORDINAIRE = { reponses: [], claude: true, photos: true, web: true, compte: true, carnet: {} };

/** Un second onglet du même navigateur. Il partage ce que l'appli y garde, pas le faux compte. */
export async function autreOnglet(page, claude) {
  const autre = await page.context().newPage();
  autre.setDefaultTimeout(6000);
  await autre.addInitScript(installer, { ...ORDINAIRE, ...claude });
  await autre.goto(new URL("/", page.url()).href);
  return autre;
}

/** Ouvre l'appli. Les erreurs de la page sont gardées dans page.erreurs.
 *  agrandi : texte grossi comme par les réglages du téléphone ; horloge : page.clock peut avancer le temps. */
export async function ouvrir(navigateur, url, claude = {}, { largeur = 390, hauteur = 780, sombre = false, theme, ancre = "", bloquer, agrandi, horloge = false } = {}) {
  const contexte = await navigateur.newContext({ viewport: { width: largeur, height: hauteur }, colorScheme: sombre ? "dark" : "light", hasTouch: largeur < 900, locale: "fr-FR", permissions: ["clipboard-read", "clipboard-write"] });
  const page = await contexte.newPage();
  page.erreurs = [];
  page.on("console", (m) => { if (m.type() === "error" && !/Failed to load resource/.test(m.text())) page.erreurs.push(m.text()); });
  page.on("pageerror", (e) => page.erreurs.push(`exception : ${e.stack ?? e}`));
  if (claude) await page.addInitScript(installer, { ...ORDINAIRE, ...claude });
  if (bloquer) await page.route(bloquer, (r) => r.abort());
  if (agrandi) await page.route("**/css/style.css", async (r) => { const css = await readFile(join(APP, "css/style.css"), "utf8"); await r.fulfill({ contentType: "text/css", body: grossir(css, agrandi) }); });
  if (horloge) await page.clock.install();
  await page.goto(url + ancre);
  if (theme) await page.evaluate((t) => { document.documentElement.dataset.theme = t; }, theme);
  return page;
}

/** Multiplie toutes les tailles de texte, et elles seules. */
const grossir = (css, k) => css.replace(/(font-size:|font:)([^;}]*)/g, (_, cle, v) => cle + v.replace(/([\d.]+)(px|vw)/g, (__, n, unite) => `${n * k}${unite}`));

const cote = JSON.parse(await readFile(join(APP, "data/cote.json"), "utf8"));
export const nomFiche = (id) => cote.find((f) => f.id === id).nom;
/** Une fiche choisie pour ce qu'elle a de particulier : un parcours ne dépend pas d'un prix qui changera. */
export const fiche = (critere) => cote.find(critere) ?? assert.fail(`aucune fiche : ${critere}`);

// Réponses de Claude, au format demandé par les consignes de l'appli.
export const objet = (o = {}) => ({
  nom: "Cocotte Le Creuset ronde 24 cm", categorie: "cuisine", marque: "Le Creuset", modele: "ronde 24", piste: "", epoque: "années 1990", matiere: "fonte émaillée", taille: "24 cm", quantite: 1, ancien: true,
  etat: "bon", defauts: ["petit éclat sur le couvercle"], confiance: 88, indices: ["« 24 » moulé dans la poignée"], a_verifier: ["Regarde l'émail du fond"],
  recherche: ["cocotte le creuset 24"], estimation: { bas: 40, juste: 62, haut: 105 }, envoi: "lourd", fiche: nomFiche("cocotte-le-creuset"), photo_utile: null, code: "", alerte: null, cadre: [200, 150, 900, 760], ...o,
});
export const reconnu = (...objets) => ({ text: JSON.stringify({ objets }) });
export const marche = (prix, infos = {}) => {
  const comparables = prix.map(([montant, statut, titre = "Cocotte Le Creuset 24 cm", site = "ebay.fr"], i) => ({ titre, prix: montant, statut, etat: "bon", ressemblance: 1, site, pays: "FR", devise: "EUR", url: `https://www.${site}/itm/${i}-${montant}`, date: "2026-11" }));
  return { text: JSON.stringify({ comparables, demande: "forte", precision: "", remarque: "", requetes: ["cocotte le creuset 24 prix"], recherche: "faite", ...infos }), sources: comparables.map((c) => ({ url: c.url, title: c.titre })) };
};

/** Prépare un fichier de parcours : le site, un navigateur, et une vraie photo JPEG (l'étal de la page d'accueil). */
export async function preparer() {
  const [site, navigateur, dossier] = await Promise.all([servir(), ouvrirNavigateur(), mkdtemp(join(tmpdir(), "parcours-"))]);
  const page = await ouvrir(navigateur, site.url, {}, { largeur: 1280 });
  const image = { name: "photo.jpg", mimeType: "image/jpeg", buffer: await page.locator(".etal").screenshot({ type: "jpeg" }) };
  await page.context().close();

  /** Un parcours : la page ne doit ni planter, ni déborder en largeur. */
  const parcours = (nom, claude, jouer, options) => test(nom, async () => {
    const p = await ouvrir(navigateur, site.url, claude, options);
    p.setDefaultTimeout(6000);
    try {
      await jouer(p);
      assert.deepEqual(p.erreurs, []);
      assert.ok((await debordement(p)) <= 0, "la page déborde en largeur");
    } catch (e) {
      const capture = join(dossier, `${nom.replace(/[^a-zà-ÿ0-9]+/gi, "-").slice(0, 60)}.png`);
      await p.screenshot({ path: capture }).catch(() => {});
      e.message += `\nCapture : ${capture}`;
      throw e;
    } finally {
      await p.context().close();
    }
  });
  return { parcours, image, fermer: async () => { await navigateur.close(); site.fermer(); } };
}

export const debordement = (page) => page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth);
export const texte = (page, selecteur) => page.locator(selecteur).first().innerText();
export const voir = (page, t) => page.getByText(t).first().waitFor();
export const bouton = (page, nom) => page.getByRole("button", { name: nom }).first().click();
export const appels = (page) => page.evaluate(() => window.__temoin.appels);
export const recherchesWeb = async (page) => (await appels(page)).filter((a) => a.web).length;
/** Change les pannes en cours de route. */
export const pannes = (page, valeurs) => page.evaluate((v) => { Object.assign(window.__temoin.pannes, v); }, valeurs);
/** Change d'écran, et ne rend la main qu'une fois le nouveau dessiné. */
export const aller = (page, ancre) => page.evaluate((a) => new Promise((ok) => {
  if (location.hash === `#${a}`) { ok(); return; }
  addEventListener("hashchange", () => ok(), { once: true });
  location.hash = a;
}), ancre);
/** Attend la fin des changements de couleur et des mouvements. */
export const immobile = (page) => page.evaluate(async () => {
  const image = () => new Promise(requestAnimationFrame);
  do { await image(); await image(); } while (document.getAnimations().some((a) => a.playState === "running" && a.effect.getComputedTiming().iterations !== Infinity));
});
const SIGNE = { analyser: ".accueil", cotes: ".fiches a", carnet: ".chiffres", reperes: ".frais li", fiche: ".prix.geant" };
/** Ouvre un écran et attend qu'il soit là, avec ses données, sans rien qui bouge encore. */
export async function ouvrirEcran(page, ecran) {
  await aller(page, ecran);
  await page.locator(SIGNE[ecran.split("-")[0]]).first().waitFor();
  await immobile(page);
}

export const ventes = marche([[62, "vendu"], [70, "vendu"], [58, "vendu"]]);
export const annonces = marche([[90, "annonce"], [110, "annonce"], [95, "annonce"], [85, "annonce"]]);
export const carnet = {
  a1: { nom: "Cocotte Le Creuset ronde 24 cm", cat: "cuisine", statut: "vu", vuLe: "2026-12-28", juste: 62, achatMax: 26, notes: "" },
  a2: { nom: "Lampe d'atelier Jieldé deux bras, grise", cat: "deco", statut: "achete", vuLe: "2026-12-20", acheteLe: "2026-12-20", paye: 60, juste: 220, conseil: "leboncoin", notes: "" },
  a3: { nom: "Game Boy classique avec Tetris", cat: "jeux-video", statut: "vendu", vuLe: "2026-11-10", acheteLe: "2026-11-10", venduLe: `${new Date().getFullYear()}-12-02`, paye: 15, vendu: 58, frais: 0, canal: "Vinted", juste: 55, notes: "" },
};
