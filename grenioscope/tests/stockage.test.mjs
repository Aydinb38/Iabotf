// Le carnet du compte et son journal local, avec une fausse base dont on contrôle chaque réponse.
import { afterEach, beforeEach, mock, test } from "node:test";
import assert from "node:assert/strict";
import { ouvrirStockage } from "../app/js/services/stockage.js";

let ecritures; // { action, chemin, donnees, finir, rater } dans l'ordre où la base les reçoit
let ecoutes; // { ok, ko } de chaque écoute ouverte
let local; // ce que garde le navigateur, d'une visite à l'autre
const vraiDelai = globalThis.setTimeout;
globalThis.setTimeout = (...a) => vraiDelai(...a).unref(); // une alarme laissée derrière soi ne retient pas la fin des tests
const laisserFaire = async () => { for (let i = 0; i < 3; i++) await new Promise((ok) => setImmediate(ok)); };

const SANS_REGLAGES = { exists: false, metadata: { fromCache: false }, data: () => undefined };
function installerCompte({ id = "moi", db = true, reglages = SANS_REGLAGES } = {}) {
  ecritures = [];
  ecoutes = [];
  const ecrire = (action, chemin, donnees) => new Promise((finir, rater) => { ecritures.push({ action, chemin, donnees, finir, rater }); });
  const doc = (chemin) => ({ set: (d) => ecrire("set", chemin, d), update: (d) => ecrire("update", chemin, d), delete: () => ecrire("delete", chemin), get: async () => reglages });
  const base = { doc, collection: (c) => ({ doc: (n) => doc(`${c}/${n}`), onSnapshot: (ok, ko) => { ecoutes.push({ ok, ko }); return () => {}; } }) };
  const capacites = { db: db ? base : null, user: { id: async () => id } };
  globalThis.window = { claude: { use: async (nom) => capacites[nom] ?? null } };
}
const instantane = (docs, fromCache = false) => ({ metadata: { fromCache }, docs: Object.entries(docs).map(([id, d]) => ({ id, data: () => Object.freeze(d) })) });

/** Ouvre le carnet et suit ce qu'il annonce. */
async function visite() {
  const s = await ouvrirStockage();
  const vu = { liste: null, infos: null, erreurs: [], fois: 0 };
  s.ecouter((liste, infos) => { Object.assign(vu, { liste, infos, fois: vu.fois + 1 }); }, (e) => vu.erreurs.push(e.code));
  await laisserFaire();
  return { s, vu };
}
const gestes = () => ecritures.map((e) => [e.action, e.chemin.split("/").at(-1), e.donnees]);

beforeEach(() => {
  local = new Map();
  // Comme un vrai localStorage : les clés gardées sont aussi ses propriétés, et leur ordre n'est pas celui des écritures.
  globalThis.localStorage = new Proxy({}, {
    get: (_, nom) => ({ getItem: (k) => local.get(k) ?? null, setItem: (k, v) => local.set(k, String(v)), removeItem: (k) => local.delete(k) })[nom],
    ownKeys: () => [...local.keys()].sort(), getOwnPropertyDescriptor: () => ({ enumerable: true, configurable: true }),
  });
  installerCompte();
});
afterEach(() => { delete globalThis.window; delete globalThis.localStorage; mock.timers.reset(); });

test("deux gestes rapides sur le même objet s'écrivent l'un après l'autre, un autre objet n'attend pas", async () => {
  const { s } = await visite();
  const premier = s.enregistrer({ id: "a", statut: "vu", photo: undefined });
  await laisserFaire();
  const second = s.completer("a", { statut: "achete", paye: 0, vendu: undefined, canal: null });
  s.enregistrer({ id: "b", statut: "vu" });
  await laisserFaire();
  assert.deepEqual(gestes(), [["set", "a", { statut: "vu" }], ["set", "b", { statut: "vu" }]]);
  assert.equal(ecritures[0].chemin, "data/users/moi/lists/carnet/a");
  ecritures[0].finir();
  assert.deepEqual(await premier, { envoye: true });
  await laisserFaire();
  assert.deepEqual(gestes()[2], ["set", "a", { statut: "achete", paye: 0, canal: null }], "le second geste contient tout ce que le premier n'avait pas encore confirmé");
  ecritures[2].finir();
  assert.deepEqual(await second, { envoye: true });
  assert.deepEqual([...local.keys()].filter((k) => k.endsWith("/a")), []);
});

test("deux gestes dans le même instant partent en une seule écriture", async () => {
  const { s } = await visite();
  const suites = [s.enregistrer({ id: "a", statut: "vu", juste: 40 }), s.completer("a", { statut: "achete", paye: 12 })];
  await laisserFaire();
  assert.deepEqual(gestes(), [["set", "a", { statut: "achete", juste: 40, paye: 12 }]]);
  ecritures[0].finir();
  assert.deepEqual(await Promise.all(suites), [{ envoye: true }, { envoye: true }]);
});

test("réseau muet : on répond au bout de 5 s que c'est noté ici, et l'envoi continue", async () => {
  mock.timers.enable({ apis: ["setTimeout"] });
  const { s, vu } = await visite();
  ecoutes[0].ok(instantane({}));
  const achat = s.enregistrer({ id: "a", nom: "Cocotte" });
  await laisserFaire();
  assert.deepEqual(vu.infos.attente, [], "pas d'inquiétude tant que l'envoi est tout frais");
  mock.timers.tick(5000);
  assert.deepEqual(await achat, { envoye: false, durable: true, code: "lent" });
  assert.deepEqual(vu.infos.attente, ["a"]);
  ecritures[0].finir();
  await laisserFaire();
  assert.deepEqual([vu.infos.attente, local.size, ecritures.length], [[], 0, 1]);
  s.completer("a", { notes: "x" });
  await laisserFaire();
  ecritures[1].finir();
  await laisserFaire();
  const { fois } = vu;
  mock.timers.tick(5000);
  await laisserFaire();
  assert.deepEqual([vu.fois, vu.infos.attente], [fois, []], "envoyé à temps : rien à redire 5 s plus tard");
});

test("un objet qu'on vient de retirer ne revient pas par une correction en retard", async () => {
  const { s, vu } = await visite();
  s.supprimer("a");
  await assert.rejects(s.completer("a", { juste: 40 }), { code: "invalid_argument" });
  await laisserFaire();
  assert.deepEqual([gestes(), vu.liste], [[["delete", "a", undefined]], []]);
});

test("une fiche déjà rangée n'est jamais réécrite en entier : seules les valeurs changées partent", async () => {
  const { s, vu } = await visite();
  ecoutes[0].ok(instantane({ a: { nom: "Lampe", statut: "vendu", vendu: 210 } }));
  s.completer("a", { notes: "Ampoule à changer" });
  assert.deepEqual(vu.liste, [{ nom: "Lampe", statut: "vendu", vendu: 210, notes: "Ampoule à changer", id: "a" }], "visible tout de suite");
  await laisserFaire();
  assert.deepEqual(gestes(), [["update", "a", { notes: "Ampoule à changer" }]]);
});

test("sans réseau, l'achat est gardé dans le navigateur et part à la visite suivante", async () => {
  mock.timers.enable({ apis: ["setTimeout"] });
  const { s, vu } = await visite();
  ecoutes[0].ok(instantane({}));
  const achat = s.enregistrer({ id: "a", nom: "Cocotte", statut: "achete", paye: 12 });
  assert.equal(local.size, 1, "noté avant même la réponse du compte : la page peut se fermer");
  await laisserFaire();
  ecritures[0].rater({ code: "unavailable" });
  await laisserFaire();
  mock.timers.tick(2000);
  await laisserFaire();
  assert.equal(ecritures.length, 2, "un second essai, après une courte pause");
  ecritures[1].rater({ code: "unavailable" });
  assert.deepEqual(await achat, { envoye: false, durable: true, code: "unavailable" });
  assert.deepEqual([vu.liste.map((o) => o.paye), vu.infos.attente], [[12], ["a"]]);
  mock.timers.reset();

  installerCompte();
  const retour = await visite();
  assert.deepEqual([retour.vu.liste.map((o) => o.nom), retour.vu.infos], [["Cocotte"], { provisoire: true, attente: ["a"], plein: false }], "visible avant que le compte réponde");
  assert.equal(ecritures.length, 0);
  ecoutes[0].ok(instantane({ b: { nom: "Lampe" } }));
  await laisserFaire();
  assert.deepEqual(gestes(), [["set", "a", { nom: "Cocotte", statut: "achete", paye: 12 }]]);
  ecritures[0].finir();
  await laisserFaire();
  assert.deepEqual([local.size, retour.vu.infos.attente], [0, []]);
});

test("un échec ne tourne pas en boucle : on ne réessaie qu'au retour du réseau, ou à la demande", async () => {
  const { s, vu } = await visite();
  ecoutes[0].ok(instantane({}));
  s.enregistrer({ id: "a", nom: "Cocotte" });
  await laisserFaire();
  ecritures[0].rater({ code: "quota_exceeded" });
  await laisserFaire();
  assert.deepEqual([ecritures.length, vu.infos.attente], [1, ["a"]], "carnet plein : inutile d'insister");
  ecoutes[0].ok(instantane({ b: { nom: "Lampe" } }));
  await laisserFaire();
  assert.equal(ecritures.length, 1);
  const suite = s.reessayer();
  await laisserFaire();
  ecritures[1].finir();
  await suite;
  assert.deepEqual(vu.infos.attente, []);
});

test("la raison d'un échec se retient : carnet plein, ce n'est pas le réseau, et elle change avec l'essai suivant", async () => {
  mock.timers.enable({ apis: ["setTimeout"] });
  const { s, vu } = await visite();
  ecoutes[0].ok(instantane({}));
  s.enregistrer({ id: "a", nom: "Cocotte" });
  await laisserFaire();
  ecritures[0].rater({ code: "quota_exceeded" });
  await laisserFaire();
  mock.timers.tick(5000);
  await laisserFaire();
  assert.deepEqual([vu.infos.attente, vu.infos.plein], [["a"], true], "« trop lent » n'efface pas la vraie raison");
  s.reessayer();
  await laisserFaire();
  ecritures[1].rater({ code: "internal" });
  await laisserFaire();
  assert.deepEqual([vu.infos.attente, vu.infos.plein], [["a"], false]);
  s.reessayer();
  await laisserFaire();
  ecritures[2].finir();
  await laisserFaire();
  assert.deepEqual([vu.infos.attente, vu.infos.plein], [[], false]);
});

test("objet retiré sur un autre appareil : le modifier ici ne le fait pas revenir", async () => {
  const { s, vu } = await visite();
  ecoutes[0].ok(instantane({ a: { nom: "Lampe" } }));
  const geste = s.completer("a", { notes: "x" });
  await laisserFaire();
  ecritures[0].rater({ code: "invalid_argument" });
  await assert.rejects(geste, { code: "invalid_argument" });
  assert.deepEqual([vu.liste, vu.infos.attente, local.size], [[{ nom: "Lampe", id: "a" }], [], 0]);
  await assert.rejects(s.completer("parti", { juste: 40 }), { code: "invalid_argument" });
  assert.equal(ecritures.length, 1, "inutile de demander au compte de compléter un objet qui n'est plus au carnet");
});

test("retirer sans réseau, puis annuler : l'objet revient avec tout son contenu", async () => {
  const { s, vu } = await visite();
  ecoutes[0].ok(instantane({ a: { nom: "Lampe", paye: 60 } }));
  s.supprimer("a");
  assert.deepEqual(vu.liste, []);
  await laisserFaire();
  ecritures[0].rater({ code: "revoked" });
  await laisserFaire();
  assert.deepEqual([vu.liste, vu.infos.attente], [[], []], "un retrait en attente n'est pas un objet à montrer");
  s.enregistrer({ id: "a", nom: "Lampe", paye: 60 });
  assert.deepEqual(vu.liste, [{ nom: "Lampe", paye: 60, id: "a" }]);
  await laisserFaire();
  assert.deepEqual(gestes(), [["delete", "a", undefined], ["set", "a", { nom: "Lampe", paye: 60 }]]);
});

test("compte injoignable : on le dit, on note quand même, et tout rejoint le compte quand il revient", async () => {
  installerCompte({ db: false });
  const { s, vu } = await visite();
  assert.deepEqual(vu.erreurs, ["injoignable"]);
  assert.deepEqual(await s.enregistrer({ id: "a", nom: "Game Boy", paye: 15 }), { envoye: false, durable: true, code: "injoignable" });
  assert.deepEqual(vu.liste, [{ nom: "Game Boy", paye: 15, id: "a" }]);
  installerCompte({ id: "" });
  assert.deepEqual([(await visite()).vu.erreurs, ecoutes.length], [["injoignable"], 0], "une base, mais personne à qui rattacher le carnet");
  installerCompte();
  await visite();
  ecoutes[0].ok(instantane({}));
  await laisserFaire();
  assert.deepEqual(gestes(), [["set", "a", { nom: "Game Boy", paye: 15 }]]);
});

test("ce qu'on note avant que le compte s'ouvre l'emporte sur ce qui restait d'une visite précédente", async () => {
  const { s } = await visite();
  s.enregistrer({ id: "a", nom: "Vase", statut: "vu" });
  await laisserFaire();
  ecritures[0].rater({ code: "revoked" });
  await laisserFaire();
  installerCompte();
  const { use } = globalThis.window.claude;
  let ouvrir;
  const porte = new Promise((ok) => { ouvrir = ok; });
  globalThis.window.claude.use = async (nom) => { await porte; return use(nom); };
  const retour = await visite();
  retour.s.enregistrer({ id: "a", nom: "Vase", statut: "achete", paye: 8 });
  ouvrir();
  await laisserFaire();
  assert.deepEqual(gestes(), [["set", "a", { nom: "Vase", statut: "achete", paye: 8 }]]);
  ecritures[0].finir();
  await laisserFaire();
  assert.equal(local.size, 0, "rien ne reste qui partirait plus tard dans le compte d'une autre personne");
});

test("le réseau revient : ce qui attendait repart, mais pas plus d'une fois toutes les 30 s", async () => {
  mock.timers.enable({ apis: ["setTimeout", "Date"], now: 1e12 });
  let enLigne;
  globalThis.addEventListener = (nom, f) => { if (nom === "online") enLigne = f; };
  const { s } = await visite();
  delete globalThis.addEventListener;
  s.enregistrer({ id: "a", nom: "Cocotte" });
  await laisserFaire();
  const essais = async (attente) => {
    ecritures.at(-1).rater({ code: "revoked" });
    await laisserFaire();
    mock.timers.tick(attente);
    enLigne();
    await laisserFaire();
    return ecritures.length;
  };
  assert.deepEqual([await essais(0), await essais(29_000)], [2, 2], "un réseau qui clignote ne fait pas tout renvoyer sans cesse");
  assert.equal(await essais(2000), 3);
});

test("deux réglages changés coup sur coup s'écrivent dans l'ordre", async () => {
  const { s } = await visite();
  const suites = [s.ecrireReglages({ coef: 3 }), s.ecrireReglages({ coef: 4 })];
  await laisserFaire();
  assert.deepEqual(gestes(), [["set", "reglages", { coef: 3 }]]);
  ecritures[0].finir();
  await laisserFaire();
  assert.deepEqual(gestes()[1], ["set", "reglages", { coef: 4 }]);
  ecritures[1].finir();
  await Promise.all(suites);
});

test("des réglages absents de la seule copie locale ne passent pas pour absents du compte", async () => {
  const lire = async (reglages) => { installerCompte({ reglages }); return (await visite()).s.lireReglages(); };
  await assert.rejects(lire({ ...SANS_REGLAGES, metadata: { fromCache: true } }), { code: "unavailable" });
  assert.equal(await lire(SANS_REGLAGES), null);
  assert.deepEqual(await lire({ exists: true, metadata: { fromCache: true }, data: () => ({ coef: 3 }) }), { coef: 3 });
});

test("ce qu'une personne n'a pas pu envoyer ne part pas dans le compte d'une autre", async () => {
  const { s } = await visite();
  s.enregistrer({ id: "a", nom: "Cocotte" });
  await laisserFaire();
  ecritures[0].rater({ code: "revoked" });
  await laisserFaire();
  installerCompte({ id: "autre" });
  const { vu } = await visite();
  ecoutes[0].ok(instantane({}));
  await laisserFaire();
  assert.deepEqual([vu.liste, ecritures.length], [[], 0]);
  installerCompte({ id: "moi" });
  await visite();
  ecoutes[0].ok(instantane({}));
  await laisserFaire();
  assert.equal(ecritures.length, 1);
});

test("deux onglets : celui qui ouvre ne renvoie pas un geste que l'autre a déjà fait passer", async () => {
  const { s } = await visite();
  s.enregistrer({ id: "a", statut: "vu" });
  await laisserFaire();
  const [enCours] = ecritures;
  installerCompte();
  await visite(); // le second onglet voit le geste encore en route
  enCours.finir();
  await laisserFaire();
  ecoutes[0].ok(instantane({ a: { statut: "achete" } }));
  await laisserFaire();
  assert.deepEqual(gestes(), []);
});

test("deux onglets : celui qui renvoie prend la dernière version notée, pas la sienne", async () => {
  const { s } = await visite();
  s.enregistrer({ id: "a", statut: "vu" });
  await laisserFaire();
  ecritures[0].rater({ code: "revoked" });
  await laisserFaire();
  local.set([...local.keys()][0], JSON.stringify({ tout: true, valeurs: { statut: "achete", paye: 12 }, echec: true })); // acheté depuis l'autre onglet
  s.reessayer();
  await laisserFaire();
  assert.deepEqual(gestes()[1], ["set", "a", { statut: "achete", paye: 12 }]);
});

test("navigateur qui refuse de garder : on le sait, pour le dire", async () => {
  globalThis.localStorage = { get getItem() { throw new Error("interdit"); } };
  installerCompte({ db: false });
  const { s, vu } = await visite();
  assert.deepEqual(await s.enregistrer({ id: "a", nom: "Vase" }), { envoye: false, durable: false, code: "injoignable" });
  assert.equal(vu.liste.length, 1);
});

test("réseau muet : on prévient au bout de 10 s, et la liste s'affiche quand elle arrive enfin", async () => {
  mock.timers.enable({ apis: ["setTimeout"] });
  const { vu } = await visite();
  mock.timers.tick(9999);
  assert.deepEqual(vu.erreurs, []);
  mock.timers.tick(1);
  assert.deepEqual(vu.erreurs, ["lent"]);
  ecoutes[0].ok(instantane({ a: { nom: "Vase" } }));
  assert.deepEqual([vu.liste, vu.infos], [[{ nom: "Vase", id: "a" }], { provisoire: false, attente: [], plein: false }]);
});

test("le compte lui-même tarde à s'ouvrir : on prévient aussi", async () => {
  mock.timers.enable({ apis: ["setTimeout"] });
  globalThis.window.claude.use = () => new Promise(() => {});
  const { vu } = await visite();
  mock.timers.tick(10_000);
  assert.deepEqual(vu.erreurs, ["lent"]);
});

test("une vieille copie s'affiche mais n'arrête pas l'alarme ; la vraie réponse, si", async () => {
  for (const [fromCache, attendu] of [[true, ["lent"]], [false, []]]) {
    mock.timers.enable({ apis: ["setTimeout"] });
    installerCompte();
    const { vu } = await visite();
    ecoutes[0].ok(instantane({ a: { nom: "Vase" } }, fromCache));
    assert.deepEqual([vu.liste.length, vu.infos.provisoire], [1, fromCache]);
    mock.timers.tick(20_000);
    assert.deepEqual(vu.erreurs, attendu);
    mock.timers.reset();
  }
});

test("l'écoute tombée en panne repart toute seule ; retirée, elle s'arrête", async () => {
  mock.timers.enable({ apis: ["setTimeout"] });
  const { s, vu } = await visite();
  ecoutes[0].ok(instantane({ a: { nom: "Vase" } }));
  assert.equal(vu.infos.provisoire, false);
  ecoutes[0].ko({ code: "unavailable" });
  assert.deepEqual(vu.erreurs, ["lent"]);
  s.completer("a", { notes: "x" });
  assert.equal(vu.infos.provisoire, true, "sans écoute, la liste n'est plus sûre");
  mock.timers.tick(8000);
  assert.equal(ecoutes.length, 2);
  ecoutes[1].ko({ code: "revoked" });
  mock.timers.tick(120_000);
  assert.deepEqual([ecoutes.length, vu.erreurs], [2, ["lent", "revoked"]]);
});

test("l'écoute qui retombe attend plus longtemps à chaque fois", async () => {
  mock.timers.enable({ apis: ["setTimeout"] });
  await visite();
  const retomber = (attente) => { mock.timers.tick(attente); return ecoutes.length; };
  ecoutes[0].ko({ code: "unavailable" });
  assert.equal(retomber(8000), 2);
  ecoutes[1].ko({ code: "unavailable" });
  assert.deepEqual([retomber(7990), retomber(8010)], [2, 3]);
});

test("hors de Claude et sans base du navigateur, le carnet marche le temps de la visite", async () => {
  delete globalThis.window.claude;
  const { s, vu } = await visite();
  assert.equal(s.support, "memoire");
  await s.enregistrer({ id: "a", nom: "Vase" });
  await s.completer("a", { juste: 40 });
  assert.deepEqual(vu.liste, [{ nom: "Vase", juste: 40, id: "a" }]);
  await assert.rejects(s.completer("parti", { juste: 40 }), { code: "invalid_argument" });
  await s.supprimer("a");
  assert.deepEqual(vu.liste, []);
});
