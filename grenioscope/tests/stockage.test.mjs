// Le carnet du compte et son journal local, avec une fausse base dont on contrôle chaque réponse.
import { afterEach, beforeEach, mock, test } from "node:test";
import assert from "node:assert/strict";
import { ouvrirStockage } from "../app/js/services/stockage.js";
import { dater, fondre } from "../app/js/coeur/versions.js";

let magasin; // ce que garde vraiment le compte : chemin → document
let ecritures; // { action, chemin, donnees, finir, rater } dans l'ordre où la base les reçoit
let lectures; // les chemins relus un par un
let ecoutes, ecoutesRegles; // { ok, ko } de chaque écoute ouverte
let local; // ce que garde le navigateur, d'une visite à l'autre
let abonnes; // ce que la page écoute : online, storage
let traceArrivee; // ce que la trace d'un retrait attend avant d'être écrite
const vraiDelai = globalThis.setTimeout;
globalThis.setTimeout = (...a) => vraiDelai(...a).unref(); // une alarme laissée derrière soi ne retient pas la fin des tests
const laisserFaire = async () => { for (let i = 0; i < 4; i++) await new Promise((ok) => setImmediate(ok)); };

const CHEZ_MOI = "data/users/moi/lists/carnet/";
const RETIRES = "data/users/moi/lists/retires/";
const lecture = (donnees, fromCache = false) => ({ exists: donnees !== undefined, metadata: { fromCache }, data: () => donnees && Object.freeze(donnees) });
/** @param copie la base ne rend que des copies d'ici, partout ou à certains chemins ; permis : ce que répond user.can */
function installerCompte({ id = "moi", db = true, copie = false, permis = null } = {}) {
  const [envois, relus] = [[], []];
  ecritures = envois;
  lectures = relus;
  ecoutes = [];
  ecoutesRegles = [];
  const appliquer = { set: (c, d) => magasin.set(c, d), update: (c, d) => magasin.set(c, { ...magasin.get(c), ...d, maj: { ...magasin.get(c)?.maj, ...d.maj } }), delete: (c) => magasin.delete(c) };
  const ecrire = (action, chemin, donnees) => new Promise((ok, rater) => {
    if (chemin.startsWith(RETIRES)) { // les traces de retrait passent toujours, comme le reste d'une base qui marche
      traceArrivee.then(() => { appliquer[action](chemin, donnees); ok(); }).catch(rater);
      return;
    }
    envois.push({ action, chemin, donnees, rater, finir: () => { appliquer[action](chemin, donnees); ok(); } });
  });
  const ecouter = (liste) => (ok, ko) => { liste.push({ ok, ko }); return () => {}; };
  const doc = (chemin) => ({ set: (d) => ecrire("set", chemin, d), update: (d) => ecrire("update", chemin, d), delete: () => ecrire("delete", chemin), get: async () => { relus.push(chemin); return lecture(magasin.get(chemin), typeof copie === "function" ? copie(chemin) : copie); }, onSnapshot: ecouter(ecoutesRegles) });
  const base = { doc, collection: (c) => ({ doc: (n) => doc(`${c}/${n}`), onSnapshot: ecouter(ecoutes) }) };
  const capacites = { db: db ? base : null, user: { id: async () => id, can: async () => permis } };
  globalThis.window = { claude: { use: async (nom) => capacites[nom] ?? null } };
}
const instantane = (docs, fromCache = false) => ({ metadata: { fromCache }, docs: Object.entries(docs).map(([id, d]) => ({ id, data: () => Object.freeze(d) })) });
/** Ce que le compte montre : sa vraie liste. */
const liste = (fromCache = false) => instantane(Object.fromEntries([...magasin].filter(([c]) => c.startsWith(CHEZ_MOI)).map(([c, d]) => [c.slice(CHEZ_MOI.length), d])), fromCache);
/** La personne a noté ceci sur un autre appareil, à cette heure. null : elle a retiré l'objet. */
function ailleurs(id, valeurs, heure = Date.now()) {
  if (valeurs) magasin.set(CHEZ_MOI + id, fondre(magasin.get(CHEZ_MOI + id), dater({ ...valeurs, touche: heure }, heure)));
  else { magasin.delete(CHEZ_MOI + id); magasin.set(RETIRES + id, { heure }); }
}

/** Ouvre le carnet et suit ce qu'il annonce. */
async function visite() {
  const s = await ouvrirStockage();
  const vu = { liste: null, infos: null, erreurs: [], fois: 0, regles: null, silences: 0 };
  s.ecouter((l, infos) => { Object.assign(vu, { liste: l, infos, fois: vu.fois + 1 }); }, (e) => vu.erreurs.push(e.code));
  s.ecouterReglages((r, sures) => { vu.regles = { r, sures }; }, () => { vu.silences++; });
  await laisserFaire();
  return { s, vu };
}
/** Une visite dont la liste est arrivée. */
async function visitePrete() {
  const v = await visite();
  ecoutes[0].ok(liste());
  await laisserFaire();
  return v;
}
/** Les écritures, sans les heures : on vérifie seulement que chaque valeur a la sienne. */
const gestes = () => ecritures.map(({ action, chemin, donnees }) => {
  const { maj, ...valeurs } = donnees ?? {};
  if (donnees) assert.deepEqual(Object.keys(maj).sort(), Object.keys(valeurs).sort(), "chaque valeur écrite porte son heure");
  delete valeurs.touche;
  return [action, chemin.split("/").at(-1), donnees && valeurs];
});
/** La personne change ces valeurs sur la ligne qu'elle voit. */
const modifier = ({ s, vu }, id, valeurs) => s.completer(id, valeurs, vu.liste.find((o) => o.id === id));
const rater = async (code, i = ecritures.length - 1) => { ecritures[i].rater({ code }); await laisserFaire(); };
const finir = async (i = ecritures.length - 1) => { ecritures[i].finir(); await laisserFaire(); };

beforeEach(() => {
  magasin = new Map();
  local = new Map();
  abonnes = {};
  traceArrivee = Promise.resolve();
  // Comme un vrai localStorage : les clés gardées sont aussi ses propriétés, et leur ordre n'est pas celui des écritures.
  globalThis.localStorage = new Proxy({}, {
    get: (_, nom) => ({ getItem: (k) => local.get(k) ?? null, setItem: (k, v) => local.set(k, String(v)), removeItem: (k) => local.delete(k) })[nom],
    ownKeys: () => [...local.keys()].sort(), getOwnPropertyDescriptor: () => ({ enumerable: true, configurable: true }),
  });
  globalThis.addEventListener = (nom, f) => { abonnes[nom] = f; };
  installerCompte();
});
afterEach(() => { delete globalThis.window; delete globalThis.localStorage; delete globalThis.addEventListener; mock.timers.reset(); });

test("deux gestes rapides sur le même objet s'écrivent l'un après l'autre, un autre objet n'attend pas", async () => {
  const v = await visitePrete();
  const { s } = v;
  const premier = s.enregistrer({ id: "a", statut: "vu", photo: undefined });
  await laisserFaire();
  const second = modifier(v, "a", { statut: "achete", paye: 0, vendu: undefined, canal: null });
  s.enregistrer({ id: "b", statut: "vu" });
  await laisserFaire();
  assert.deepEqual(gestes(), [["set", "a", { statut: "vu" }], ["set", "b", { statut: "vu" }]]);
  assert.equal(ecritures[0].chemin, "data/users/moi/lists/carnet/a");
  await finir(0);
  assert.deepEqual(await premier, { envoye: true });
  assert.deepEqual(gestes()[2], ["update", "a", { statut: "achete", paye: 0, canal: null }], "seul ce que le premier n'a pas déjà écrit part");
  await finir(2);
  assert.deepEqual(await second, { envoye: true });
  assert.deepEqual([...local.keys()].filter((k) => k.endsWith("/a")), []);
});

test("deux gestes dans le même instant partent en une seule écriture", async () => {
  const v = await visitePrete();
  const suites = [v.s.enregistrer({ id: "a", statut: "vu", juste: 40 }), modifier(v, "a", { statut: "achete", paye: 12 })];
  await laisserFaire();
  assert.deepEqual(gestes(), [["set", "a", { statut: "achete", juste: 40, paye: 12 }]]);
  ecritures[0].finir();
  assert.deepEqual(await Promise.all(suites), [{ envoye: true }, { envoye: true }]);
});

test("réseau muet : on répond au bout de 5 s que c'est noté ici, et l'envoi continue", async () => {
  mock.timers.enable({ apis: ["setTimeout"] });
  const { s, vu } = await visitePrete();
  const achat = s.enregistrer({ id: "a", nom: "Cocotte" });
  await laisserFaire();
  assert.deepEqual(vu.infos.attente, [], "pas d'inquiétude tant que l'envoi est tout frais");
  mock.timers.tick(5000);
  assert.deepEqual(await achat, { envoye: false, durable: true, code: "lent" });
  assert.deepEqual(vu.infos.attente, ["a"]);
  await finir(0);
  assert.deepEqual([vu.infos.attente, local.size, ecritures.length], [[], 0, 1]);
  modifier({ s, vu }, "a", { notes: "x" });
  await laisserFaire();
  await finir(1);
  const { fois } = vu;
  mock.timers.tick(5000);
  await laisserFaire();
  assert.deepEqual([vu.fois, vu.infos.attente], [fois, []], "envoyé à temps : rien à redire 5 s plus tard");
});

test("un objet qu'on vient de retirer ne revient pas parce que son prix a changé entre-temps", async () => {
  ailleurs("a", { nom: "Lampe" });
  const { s, vu } = await visitePrete();
  s.supprimer("a");
  await assert.rejects(s.suivre("a", { juste: 40 }), { code: "invalid_argument" });
  await laisserFaire();
  assert.deepEqual([gestes(), vu.liste], [[["delete", "a", undefined]], []]);
});

test("une fiche déjà rangée n'est jamais réécrite en entier : seules les valeurs changées partent", async () => {
  ailleurs("a", { nom: "Lampe", statut: "vendu", vendu: 210 });
  const v = await visitePrete();
  modifier(v, "a", { notes: "Ampoule à changer" });
  assert.deepEqual(v.vu.liste, [{ nom: "Lampe", statut: "vendu", vendu: 210, notes: "Ampoule à changer", id: "a" }], "visible tout de suite, sans les heures");
  await laisserFaire();
  assert.deepEqual(gestes(), [["update", "a", { notes: "Ampoule à changer" }]]);
});

test("sans réseau, l'achat est gardé dans le navigateur et part à la visite suivante", async () => {
  mock.timers.enable({ apis: ["setTimeout"] });
  const { s, vu } = await visitePrete();
  const achat = s.enregistrer({ id: "a", nom: "Cocotte", statut: "achete", paye: 12 });
  assert.equal(local.size, 1, "noté avant même la réponse du compte : la page peut se fermer");
  await laisserFaire();
  await rater("unavailable");
  mock.timers.tick(2000);
  await laisserFaire();
  assert.equal(ecritures.length, 2, "un second essai, après une courte pause");
  await rater("unavailable");
  assert.deepEqual(await achat, { envoye: false, durable: true, code: "unavailable" });
  assert.deepEqual([vu.liste.map((o) => o.paye), vu.infos.attente], [[12], ["a"]]);
  mock.timers.reset();

  installerCompte();
  ailleurs("b", { nom: "Lampe" });
  const retour = await visite();
  assert.deepEqual([retour.vu.liste.map((o) => o.nom), retour.vu.infos], [["Cocotte"], { provisoire: true, attente: ["a"], plein: false, fragile: false }], "visible avant que le compte réponde");
  assert.equal(ecritures.length, 0);
  ecoutes[0].ok(liste());
  await laisserFaire();
  assert.deepEqual(gestes(), [["set", "a", { nom: "Cocotte", statut: "achete", paye: 12 }]]);
  await finir();
  assert.deepEqual([local.size, retour.vu.infos.attente], [0, []]);
});

/** Un geste que le compte n'a pas confirmé, puis une page fermée. @param arrive le compte l'avait pourtant reçu */
async function resteEnRoute(faire, { arrive = false } = {}) {
  const v = await visitePrete();
  faire(v.s, v).catch(() => {});
  await laisserFaire();
  if (arrive) ecritures.at(-1).finir();
  const garde = new Map(local);
  if (!arrive) await rater("revoked");
  await laisserFaire();
  if (arrive) for (const [k, v] of garde) local.set(k, v); // la page s'est fermée avant d'apprendre que c'était passé
  assert.equal(local.size, 1);
  installerCompte();
}

test("un geste resté en route n'efface pas ce qu'un autre appareil a noté depuis", async () => {
  await resteEnRoute((s) => s.enregistrer({ id: "a", nom: "Lampe", statut: "achete", paye: 60 }), { arrive: true });
  ailleurs("a", { statut: "vendu", vendu: 210 }, Date.now() + 1000);
  const { vu } = await visitePrete();
  assert.deepEqual([gestes(), local.size, vu.infos.attente], [[], 0, []], "tout ce qu'il apporte est déjà là, ou dépassé");
  assert.deepEqual(vu.liste, [{ nom: "Lampe", statut: "vendu", paye: 60, vendu: 210, id: "a" }]);
});

test("un geste resté en route ne porte au compte que ce qui y est plus vieux que lui", async () => {
  ailleurs("a", { nom: "Lampe", statut: "vu", notes: "" }, 1000);
  await resteEnRoute((s, v) => modifier(v, "a", { statut: "achete", paye: 60 }));
  ailleurs("a", { statut: "vendu", vendu: 210 }, Date.now() + 1000);
  await visitePrete();
  assert.deepEqual(gestes(), [["update", "a", { paye: 60 }]], "le prix payé passe, la vente reste");
});

test("un objet retiré depuis sur un autre appareil ne revient pas ; un achat jamais arrivé part en entier", async () => {
  await resteEnRoute((s) => s.enregistrer({ id: "a", nom: "Lampe" }), { arrive: true });
  ailleurs("a", null, Date.now() + 1000);
  const { s, vu } = await visitePrete();
  assert.deepEqual([gestes(), local.size, vu.liste], [[], 0, []]);
  s.enregistrer({ id: "b", nom: "Vase" });
  await laisserFaire();
  await rater("revoked");
  installerCompte();
  ailleurs("c", null, Date.now() + 1000); // un autre objet retiré : rien à voir avec celui-ci
  await visitePrete();
  assert.deepEqual(gestes(), [["set", "b", { nom: "Vase" }]]);
});

test("un retrait resté en route s'efface devant un changement plus récent, et passe sinon", async () => {
  for (const [heure, attendu, reste] of [[Date.now() + 1000, [], ["Lampe"]], [2000, [["delete", "a", undefined]], []]]) {
    magasin.clear();
    local.clear();
    installerCompte();
    ailleurs("a", { nom: "Lampe" }, 1000);
    await resteEnRoute((s) => s.supprimer("a"));
    ailleurs("a", { paye: 5 }, heure);
    const { vu } = await visitePrete();
    assert.deepEqual([gestes(), vu.liste.map((o) => o.nom)], [attendu, reste]);
  }
});

test("une copie d'ici ne suffit pas pour décider : le geste attend une vraie réponse", async () => {
  await resteEnRoute((s) => s.enregistrer({ id: "a", nom: "Lampe" }));
  installerCompte({ copie: true });
  const { s, vu } = await visite();
  s.reessayer();
  await laisserFaire();
  assert.deepEqual([gestes(), vu.infos.attente, local.size], [[], ["a"], 1]);
});

test("comparé à une vieille copie, un geste resté en route pourrait effacer plus récent que lui : il attend", async () => {
  ailleurs("a", { nom: "Lampe", paye: 60 }, 1000);
  const ancienne = magasin.get(CHEZ_MOI + "a");
  await resteEnRoute((s, v) => modifier(v, "a", { paye: 55 }));
  ailleurs("a", { paye: 40 }, Date.now() + 1000);
  installerCompte({ copie: true });
  const { s, vu } = await visite();
  ecoutes[0].ok(instantane({ a: ancienne }, true));
  s.reessayer();
  await laisserFaire();
  assert.deepEqual([gestes(), vu.infos.attente], [[], ["a"]]);
});

test("liste sûre, mais le compte ne rend d'une ligne ou d'une trace de retrait qu'une copie : on n'en déduit rien", async () => {
  await resteEnRoute((s) => s.enregistrer({ id: "a", nom: "Lampe" }));
  installerCompte({ copie: true });
  const { vu } = await visitePrete();
  assert.deepEqual([gestes(), vu.infos.attente], [[], ["a"]], "il a pu être retiré ailleurs : la copie ne le dirait pas");

  local.clear();
  installerCompte();
  const v = await visitePrete();
  v.s.regler({ coef: 3 });
  await laisserFaire();
  await rater("revoked");
  magasin.set("data/users/moi/reglages", dater({ beneficeMin: 20 }, 1000));
  installerCompte({ copie: (chemin) => chemin === "data/users/moi/reglages" });
  await visitePrete();
  assert.deepEqual(gestes(), [], "réécrire toutes les règles effacerait celles des autres appareils");
});

test("l'horloge d'un autre appareil avance : le geste d'ici passe quand même devant ce qu'on voit", async () => {
  const demain = Date.now() + 86_400_000;
  ailleurs("a", { nom: "Lampe", paye: 60 }, demain);
  const { s, vu } = await visitePrete();
  modifier({ s, vu }, "a", { paye: 55 });
  assert.equal(vu.liste[0].paye, 55);
  await laisserFaire();
  assert.equal(ecritures[0].donnees.maj.paye, demain + 1);
  await finir();
  s.supprimer("a");
  await laisserFaire();
  assert.equal(vu.liste.length, 0);
  assert.equal(magasin.get(RETIRES + "a").heure, demain + 2);
  s.enregistrer({ id: "a", nom: "Lampe", paye: 55 }); // « Annuler », aussitôt
  assert.equal(vu.liste.length, 1);
});

test("un échec ne tourne pas en boucle : on réessaie de moins en moins souvent, ou à la demande", async () => {
  mock.timers.enable({ apis: ["setTimeout"] });
  const { s, vu } = await visitePrete();
  s.enregistrer({ id: "a", nom: "Cocotte" });
  await laisserFaire();
  await rater("quota_exceeded");
  assert.deepEqual([ecritures.length, vu.infos.attente], [1, ["a"]], "carnet plein : inutile d'insister");
  ecoutes[0].ok(liste());
  await laisserFaire();
  assert.equal(ecritures.length, 1);
  const essais = [];
  for (let i = 0; i < 3; i++) {
    const avant = ecritures.length;
    let secondes = 0;
    while (ecritures.length === avant && secondes < 1000) { mock.timers.tick(5000); secondes += 5; await laisserFaire(); }
    essais.push(secondes);
    await rater("quota_exceeded");
  }
  assert.deepEqual(essais, [20, 40, 80]);
  const suite = s.reessayer();
  await laisserFaire();
  await finir();
  await suite;
  assert.deepEqual(vu.infos.attente, []);
  mock.timers.tick(1_000_000);
  await laisserFaire();
  assert.equal(ecritures.length, 5, "plus rien n'attend : plus rien ne part");
  s.enregistrer({ id: "b", nom: "Vase" });
  await laisserFaire();
  await rater("quota_exceeded");
  mock.timers.tick(20_000);
  await laisserFaire();
  assert.equal(ecritures.length, 7, "un nouvel échec se rejoue de nouveau au bout de 20 s");
});

test("carnet plein : retirer un objet fait aussitôt partir ce qui attendait une place", async () => {
  ailleurs("vieux", { nom: "Vase" });
  const { s, vu } = await visitePrete();
  s.enregistrer({ id: "a", nom: "Cocotte" });
  await laisserFaire();
  await rater("quota_exceeded");
  assert.equal(vu.infos.plein, true);
  s.supprimer("vieux");
  await laisserFaire();
  await finir();
  assert.deepEqual(gestes().slice(1), [["delete", "vieux", undefined], ["set", "a", { nom: "Cocotte" }]]);
  await finir();
  assert.deepEqual([vu.infos.plein, vu.infos.attente, vu.liste.map((o) => o.id)], [false, [], ["a"]]);
});

test("la raison d'un échec se retient : carnet plein, ce n'est pas le réseau, et elle change avec l'essai suivant", async () => {
  mock.timers.enable({ apis: ["setTimeout"] });
  const { s, vu } = await visitePrete();
  s.enregistrer({ id: "a", nom: "Cocotte" });
  await laisserFaire();
  await rater("quota_exceeded");
  mock.timers.tick(5000);
  await laisserFaire();
  assert.deepEqual([vu.infos.attente, vu.infos.plein], [["a"], true], "« trop lent » n'efface pas la vraie raison");
  s.reessayer();
  await laisserFaire();
  await rater("internal");
  assert.deepEqual([vu.infos.attente, vu.infos.plein], [["a"], false]);
  s.reessayer();
  await laisserFaire();
  await finir();
  assert.deepEqual([vu.infos.attente, vu.infos.plein], [[], false]);
});

test("retiré sur un autre appareil, sans que cet écran le sache : le modifier ici le remet en entier, un simple prix à jour non", async () => {
  for (const [changer, attendu, reste] of [
    [(v) => modifier(v, "a", { statut: "achete", paye: 8 }), ["set", "a", { nom: "Lampe", juste: 30, statut: "achete", paye: 8 }], ["Lampe"]],
    [(v) => v.s.suivre("a", { juste: 40 }), undefined, []],
  ]) {
    magasin.clear();
    installerCompte();
    ailleurs("a", { nom: "Lampe", juste: 30 }, 1000);
    const v = await visitePrete();
    ailleurs("a", null, 2000);
    const suite = changer(v).then(() => "reçu", (e) => e.code);
    await laisserFaire();
    await rater("invalid_argument"); // le compte ne connaît plus cette ligne
    assert.deepEqual(gestes()[1], attendu);
    if (attendu) await finir();
    ecoutes[0].ok(liste());
    assert.deepEqual([await suite, v.vu.liste.map((o) => o.nom), v.vu.infos.attente, local.size], [attendu ? "reçu" : "invalid_argument", reste, [], 0]);
  }
  const { s } = await visitePrete();
  const { length } = ecritures;
  await assert.rejects(s.suivre("parti", { juste: 40 }), { code: "invalid_argument" });
  assert.equal(ecritures.length, length, "inutile de demander au compte de compléter un objet qui n'est plus au carnet");
});

test("remis après un retrait fait ailleurs, un objet garde les vraies heures de ses valeurs : un vieux geste ne passe pas devant", async () => {
  ailleurs("a", { nom: "Lampe", paye: 60 }, 5000);
  const v = await visitePrete();
  ailleurs("a", null, 6000);
  modifier(v, "a", { notes: "belle" });
  await laisserFaire();
  await rater("invalid_argument");
  await finir();
  ailleurs("a", { paye: 45 }, 3000); // noté avant le bon prix sur un appareil resté sans réseau, et qui n'arrive que maintenant
  assert.deepEqual([magasin.get(CHEZ_MOI + "a").paye, magasin.get(CHEZ_MOI + "a").notes], [60, "belle"]);
});

test("un autre appareil l'a retiré après mon geste resté en route : il ne revient pas ; avant : mon geste le remet", async () => {
  for (const [ecart, attendu] of [[1000, []], [-1000, [["set", "a", { nom: "Lampe", paye: 8 }]]]]) {
    magasin.clear();
    local.clear();
    installerCompte();
    ailleurs("a", { nom: "Lampe" }, 1000);
    await resteEnRoute((s, v) => modifier(v, "a", { paye: 8 }));
    ailleurs("a", null, Date.now() + ecart);
    await visitePrete();
    assert.deepEqual(gestes(), attendu);
    const { length } = lectures;
    ecoutes[0].ok(liste());
    await laisserFaire();
    assert.equal(lectures.length, length, "l'affaire est réglée : la liste suivante ne la rouvre pas");
  }
});

test("retirer sans réseau, puis annuler : l'objet revient avec tout son contenu", async () => {
  ailleurs("a", { nom: "Lampe", paye: 60 }, 1000);
  const { s, vu } = await visitePrete();
  s.supprimer("a");
  assert.deepEqual(vu.liste, []);
  await laisserFaire();
  await rater("revoked");
  assert.deepEqual([vu.liste, vu.infos.attente], [[], ["a"]], "le retrait attend, et on le dit");
  s.enregistrer({ id: "a", nom: "Lampe", paye: 60 });
  assert.deepEqual(vu.liste, [{ nom: "Lampe", paye: 60, id: "a" }]);
  await laisserFaire();
  assert.deepEqual(gestes().slice(1), [["update", "a", { nom: "Lampe", paye: 60 }]]);
  await finir();
  assert.deepEqual([vu.liste.length, vu.infos.attente], [1, []]);
});

test("retrait annulé avant même d'être parti : le compte garde l'objet, sans l'effacer pour le remettre", async () => {
  ailleurs("a", { nom: "Lampe", paye: 60 }, 1000);
  const { s, vu } = await visitePrete();
  s.supprimer("a");
  s.enregistrer({ id: "a", nom: "Lampe", paye: 60 }); // « Annuler », alors que le retrait se prépare encore
  await laisserFaire();
  assert.deepEqual(gestes().map(([action]) => action), ["update"]);
  await finir();
  assert.deepEqual([vu.liste, vu.infos.attente, local.size], [[{ nom: "Lampe", paye: 60, id: "a" }], [], 0]);
});

test("retrait annulé pendant qu'il part : l'objet n'est pas effacé pour être remis aussitôt", async () => {
  ailleurs("a", { nom: "Lampe", paye: 60 }, 1000);
  const { s, vu } = await visitePrete();
  let arriver;
  traceArrivee = new Promise((ok) => { arriver = ok; });
  s.supprimer("a");
  await laisserFaire();
  s.enregistrer({ id: "a", nom: "Lampe", paye: 60 });
  arriver();
  await laisserFaire();
  assert.deepEqual(gestes().map(([action]) => action), ["update"]);
  await finir();
  assert.deepEqual([vu.liste.length, vu.infos.attente, local.size], [1, [], 0]);
});

test("deux appareils écrivent en même temps : le plus vieil envoi arrive en dernier, et ne gagne pas", async () => {
  ailleurs("a", { nom: "Lampe", statut: "vu" }, 1000);
  const v = await visitePrete();
  modifier(v, "a", { statut: "achete" });
  await laisserFaire();
  await finir();
  modifier(v, "a", { paye: 8 });
  await laisserFaire();
  await finir();
  // Parti d'un autre appareil avant les nôtres, arrivé après : il écrase la ligne avec ses heures plus anciennes.
  magasin.set(CHEZ_MOI + "a", dater({ nom: "Lampe", statut: "vu", notes: "belle", touche: 2000 }, 2000));
  ecoutes[0].ok(liste());
  await laisserFaire();
  assert.deepEqual(gestes().slice(2), [["update", "a", { statut: "achete", paye: 8 }]], "on redonne seulement ce qui manque");
  await finir();
  const { statut, paye, notes } = magasin.get(CHEZ_MOI + "a");
  assert.deepEqual([statut, paye, notes], ["achete", 8, "belle"]);
  ecoutes[0].ok(liste());
  await laisserFaire();
  assert.equal(ecritures.length, 3, "tout tient : rien ne repart");
});

test("un vieil envoi arrive d'ailleurs alors qu'un geste attend ici : ni l'un ni l'autre de mes gestes ne se perd", async () => {
  ailleurs("a", { nom: "Lampe", notes: "" }, 1000);
  const v = await visitePrete();
  modifier(v, "a", { paye: 8 });
  await laisserFaire();
  await finir();
  modifier(v, "a", { notes: "belle" });
  await laisserFaire();
  await rater("revoked");
  magasin.set(CHEZ_MOI + "a", dater({ nom: "Lampe", notes: "", touche: 2000 }, 2000));
  ecoutes[0].ok(liste());
  v.s.reessayer();
  await laisserFaire();
  await finir();
  ecoutes[0].ok(liste());
  await laisserFaire();
  await finir();
  const { paye, notes } = magasin.get(CHEZ_MOI + "a");
  assert.deepEqual([paye, notes], [8, "belle"]);
});

test("un geste complète celui qui attendait : comme lui, il se compare au compte avant de partir", async () => {
  ailleurs("a", { nom: "Lampe", paye: 60 }, 1000);
  const v = await visitePrete();
  modifier(v, "a", { paye: 55 });
  await laisserFaire();
  await rater("revoked");
  ailleurs("a", { paye: 40 }, Date.now() + 1); // plus récent, et pas encore arrivé ici
  modifier(v, "a", { notes: "belle" });
  await laisserFaire();
  assert.deepEqual(gestes()[1], ["update", "a", { notes: "belle" }]);
});

test("un retrait dont la trace n'arrive pas attend ; si le compte refuse la trace parce qu'il est plein, le retrait passe", async () => {
  for (const [code, attendu] of [["unavailable", []], ["quota_exceeded", [["delete", "a", undefined]]]]) {
    mock.timers.enable({ apis: ["setTimeout"] });
    local.clear();
    ailleurs("a", { nom: "Lampe" }, 1000);
    installerCompte();
    const { s } = await visitePrete();
    traceArrivee = Promise.reject({ code });
    s.supprimer("a");
    await laisserFaire();
    mock.timers.tick(2000);
    await laisserFaire();
    assert.deepEqual(gestes(), attendu, "sans trace, un vieux geste resté sur un autre appareil le ferait revenir");
    mock.timers.reset();
  }
});

test("la liste n'est pas là : un simple prix à jour n'affiche pas un objet sans nom", async () => {
  const { s, vu } = await visite();
  s.suivre("a", { juste: 40 }).catch(() => {});
  ecoutes[0].ok(instantane({}, true));
  assert.deepEqual(vu.liste, []);
});

test("corrigé à la main dans le compte, bien après : l'appli ne remet pas son ancienne valeur", async () => {
  mock.timers.enable({ apis: ["Date"], now: 1e12 });
  ailleurs("a", { nom: "Lampe", paye: 60 }, 1000);
  const v = await visitePrete();
  modifier(v, "a", { paye: 55 });
  await laisserFaire();
  await finir();
  mock.timers.tick(200_000);
  magasin.set(CHEZ_MOI + "a", { nom: "Lampe", paye: 50 }); // hors de l'appli : sans heures
  ecoutes[0].ok(liste());
  await laisserFaire();
  assert.deepEqual([ecritures.length, v.vu.liste[0].paye], [1, 50]);
});

test("remis sur un autre appareil après mon retrait : il reste, et on ne redemande rien au compte", async () => {
  ailleurs("a", { nom: "Lampe" }, 1000);
  const { s, vu } = await visitePrete();
  s.supprimer("a");
  await laisserFaire();
  await finir();
  ailleurs("a", { nom: "Lampe", paye: 5 }, Date.now() + 1000);
  ecoutes[0].ok(liste());
  await laisserFaire();
  assert.deepEqual([vu.liste.map((o) => o.paye), ecritures.length, lectures], [[5], 1, []]);
});

test("un autre appareil change l'objet pendant que mon geste part : l'écran ne revient pas en arrière", async () => {
  ailleurs("a", { nom: "Lampe", paye: 60 }, 1000);
  const v = await visitePrete();
  modifier(v, "a", { notes: "belle" });
  await laisserFaire();
  ailleurs("a", { paye: 45 }, 2000);
  ecoutes[0].ok(liste());
  await finir();
  assert.deepEqual([v.vu.liste[0].paye, v.vu.liste[0].notes], [45, "belle"]);
});

test("après une longue coupure, ce qui attendait repart cinq par cinq : la base refuse trop d'envois d'un coup", async () => {
  installerCompte({ db: false });
  const { s } = await visite();
  for (let i = 0; i < 12; i++) s.enregistrer({ id: `o${i}`, nom: `Objet ${i}` });
  await laisserFaire();
  installerCompte();
  const { vu } = await visitePrete();
  const parties = [];
  for (let faites = 0; faites < ecritures.length;) {
    parties.push(ecritures.length - faites);
    for (; faites < ecritures.length; faites++) ecritures[faites].finir();
    await laisserFaire();
  }
  assert.deepEqual([parties, vu.infos.attente, local.size, vu.liste.length], [[5, 5, 2], [], 0, 12]);
});

test("retirer, puis annuler : l'objet revient, même si un autre appareil avait encore un geste en attente", async () => {
  ailleurs("a", { nom: "Lampe", paye: 60 }, 1000);
  const { s } = await visitePrete();
  s.supprimer("a");
  await laisserFaire();
  await finir();
  s.enregistrer({ id: "a", nom: "Lampe", paye: 60 });
  await laisserFaire();
  assert.deepEqual(gestes()[1], ["set", "a", { nom: "Lampe", paye: 60 }]);
});

test("compte injoignable : on le dit, on note quand même, et tout rejoint le compte quand il revient", async () => {
  installerCompte({ db: false });
  const { s, vu } = await visite();
  assert.deepEqual(vu.erreurs, ["injoignable"]);
  assert.deepEqual(await s.enregistrer({ id: "a", nom: "Game Boy", paye: 15 }), { envoye: false, durable: true, code: "injoignable" });
  assert.deepEqual(vu.liste, [{ nom: "Game Boy", paye: 15, id: "a" }]);
  assert.equal((await visite()).vu.liste.length, 1, "et c'est encore là la fois suivante");
  installerCompte({ id: "" });
  assert.deepEqual([(await visite()).vu.erreurs, ecoutes.length], [["injoignable"], 0], "une base, mais personne à qui rattacher le carnet");
  installerCompte();
  await visitePrete();
  assert.deepEqual(gestes(), [["set", "a", { nom: "Game Boy", paye: 15 }]]);
});

/** Une visite dont le compte ne s'ouvre qu'à l'appel de « ouvrir ». */
async function visiteFermee() {
  const { use } = globalThis.window.claude;
  let ouvrir;
  const porte = new Promise((ok) => { ouvrir = async () => { ok(); await laisserFaire(); }; });
  globalThis.window.claude.use = async (nom) => { await porte; return use(nom); };
  return { ...await visite(), ouvrir };
}

test("la liste n'est pas arrivée : le compte dit s'il faut compléter l'objet, ou le remettre avec ce que l'écran en sait", async () => {
  for (const [auCompte, attendu] of [
    [{ nom: "Vase", statut: "vu", juste: 30, notes: "fêlé" }, ["update", "a", { statut: "achete", paye: 8 }]],
    [null, ["set", "a", { nom: "Vase", statut: "achete", juste: 30, paye: 8 }]],
  ]) {
    local.clear();
    magasin.clear();
    installerCompte();
    if (auCompte) ailleurs("a", auCompte, 1000);
    const { s } = await visite();
    s.completer("a", { statut: "achete", paye: 8 }, { id: "a", nom: "Vase", statut: "vu", juste: 30 });
    await laisserFaire();
    assert.deepEqual(gestes(), [attendu]);
  }
});

test("modifier puis retirer sans réseau : il ne reste que le retrait", async () => {
  ailleurs("a", { nom: "Lampe" }, 1000);
  const v = await visitePrete();
  modifier(v, "a", { paye: 5 });
  await laisserFaire();
  await rater("revoked");
  v.s.supprimer("a");
  assert.deepEqual(v.vu.liste, []);
  await laisserFaire();
  await finir();
  assert.deepEqual([gestes()[1], local.size, magasin.has(CHEZ_MOI + "a")], [["delete", "a", undefined], 0, false]);
});

test("noté avant que le compte s'ouvre : ça part dès qu'il est là, et reste gardé ici au nom de cette personne tant qu'il n'a pas répondu", async () => {
  const { s, vu, ouvrir } = await visiteFermee();
  s.enregistrer({ id: "a", nom: "Vase" });
  assert.deepEqual([...local.keys()], ["grenioscope.attente//a"]);
  await ouvrir();
  assert.deepEqual(gestes(), [["set", "a", { nom: "Vase" }]]);
  assert.deepEqual([...local.keys()], ["grenioscope.attente/moi/a"]);
  await finir();
  assert.deepEqual([vu.liste, local.size], [[{ nom: "Vase", id: "a" }], 0]);
});

test("racheté avant que le compte s'ouvre : un vieux retrait resté en route ne l'emporte pas", async () => {
  ailleurs("a", { nom: "Vase", statut: "vu" }, 1000);
  await resteEnRoute((s) => s.supprimer("a"));
  await new Promise((ok) => vraiDelai(ok, 3)); // le temps de rouvrir la page : pas dans la même milliseconde
  const { s, vu, ouvrir } = await visiteFermee();
  s.completer("a", { statut: "achete", paye: 8 }, { id: "a", nom: "Vase", statut: "vu" });
  await ouvrir();
  assert.deepEqual(gestes(), [["update", "a", { statut: "achete", paye: 8 }]]);
  assert.deepEqual([...local].map(([cle, note]) => [cle, JSON.parse(note).valeurs?.paye]), [["grenioscope.attente/moi/a", 8]], "si la page se ferme maintenant, l'achat est bien gardé, au nom de cette personne");
  await finir();
  assert.deepEqual([vu.liste, local.size], [[{ nom: "Vase", statut: "achete", paye: 8, id: "a" }], 0]);
});

test("le prix d'un objet pas encore parti est mis à jour : l'objet part en entier, avec son nouveau prix", async () => {
  const { s, vu } = await visitePrete();
  s.enregistrer({ id: "a", nom: "Cocotte", juste: 30 });
  await laisserFaire();
  await rater("revoked");
  s.suivre("a", { juste: 40 });
  await laisserFaire();
  assert.deepEqual(gestes()[1], ["set", "a", { nom: "Cocotte", juste: 40 }]);
  await finir();
  assert.deepEqual([vu.liste, vu.infos.attente], [[{ nom: "Cocotte", juste: 40, id: "a" }], []]);
});

test("un retrait attend, et l'objet change sur un autre appareil : on le revoit aussitôt", async () => {
  ailleurs("a", { nom: "Lampe" }, 1000);
  const { s, vu } = await visitePrete();
  s.supprimer("a");
  await laisserFaire();
  await rater("revoked");
  ailleurs("a", { paye: 5 }, Date.now() + 1000);
  ecoutes[0].ok(liste());
  assert.deepEqual(vu.liste, [{ nom: "Lampe", paye: 5, id: "a" }]);
});

test("ce qu'on note avant que le compte s'ouvre complète ce qui restait d'une visite précédente", async () => {
  await resteEnRoute((s) => s.enregistrer({ id: "a", nom: "Vase", statut: "vu", juste: 30 }));
  const { ouvrir, ...retour } = await visiteFermee();
  retour.s.completer("a", { statut: "achete", paye: 8 }, { id: "a", nom: "Vase", statut: "vu", juste: 30 });
  await ouvrir();
  assert.deepEqual(gestes(), [["set", "a", { nom: "Vase", statut: "achete", juste: 30, paye: 8 }]]);
  await finir();
  assert.equal(local.size, 0, "rien ne reste qui partirait plus tard dans le compte d'une autre personne");
});

test("le réseau revient : ce qui attendait repart, mais pas plus d'une fois toutes les 30 s", async () => {
  mock.timers.enable({ apis: ["setTimeout", "Date"], now: 1e12 });
  const { s } = await visitePrete();
  s.enregistrer({ id: "a", nom: "Cocotte" });
  await laisserFaire();
  await rater("revoked");
  const essai = async (attente) => {
    mock.timers.setTime(Date.now() + attente);
    abonnes.online();
    await laisserFaire();
    const { length } = ecritures;
    if (gestes().length) await rater("revoked");
    return length;
  };
  assert.equal(await essai(31_000) > 1, true);
  const avant = ecritures.length;
  assert.equal(await essai(5000), avant, "un réseau qui clignote ne fait pas tout renvoyer sans cesse");
});

test("ce qu'une personne n'a pas pu envoyer ne part pas dans le compte d'une autre", async () => {
  await resteEnRoute((s) => s.enregistrer({ id: "a", nom: "Cocotte" }));
  installerCompte({ id: "autre" });
  const { vu } = await visite();
  ecoutes[0].ok(instantane({}));
  await laisserFaire();
  assert.deepEqual([vu.liste, ecritures.length], [[], 0]);
  installerCompte();
  await visitePrete();
  assert.equal(ecritures.length, 1);
});

test("un geste illisible dans le journal n'empêche pas de reprendre les autres", async () => {
  await resteEnRoute((s) => s.enregistrer({ id: "b", nom: "Cocotte" }));
  local.set("grenioscope.attente/moi/a", "{cassé");
  const { vu } = await visite();
  assert.deepEqual(vu.liste.map((o) => o.nom), ["Cocotte"]);
});

// Deux onglets du même navigateur partagent le journal, et s'écoutent.
const prevenirOnglet = (abonne) => { for (const key of [...local.keys(), "grenioscope.attente/moi/a"]) abonne.storage({ key }); };

test("deux onglets : un geste passé dans l'un n'est pas renvoyé par l'autre", async () => {
  const { s } = await visitePrete();
  s.enregistrer({ id: "a", statut: "vu" });
  await laisserFaire();
  const [enCours] = ecritures;
  installerCompte();
  const autre = await visite(); // le second onglet voit le geste encore en route
  assert.equal(autre.vu.liste.length, 1);
  enCours.finir();
  await laisserFaire();
  prevenirOnglet(abonnes);
  ecoutes[0].ok(liste());
  await autre.s.reessayer();
  assert.deepEqual(gestes(), []);
});

test("deux onglets : ce qu'on note dans l'un se voit dans l'autre, qui n'écrase pas la suite avec sa vieille version", async () => {
  ailleurs("a", { nom: "Lampe", statut: "vu" }, 1000);
  const premier = await visitePrete();
  const abonnesPremier = abonnes;
  modifier(premier, "a", { statut: "achete", paye: 60 });
  await laisserFaire();
  await rater("revoked");
  abonnes = {};
  installerCompte();
  const second = await visitePrete();
  await rater("revoked");
  modifier(second, "a", { statut: "vendu", vendu: 210 });
  prevenirOnglet(abonnesPremier);
  assert.deepEqual([premier.vu.liste[0].statut, premier.vu.liste[0].paye, premier.vu.infos.attente], ["vendu", 60, []], "le premier onglet le sait aussitôt");
  await laisserFaire();
  await rater("revoked");
  prevenirOnglet(abonnesPremier);
  assert.deepEqual(premier.vu.infos.attente, ["a"], "et que ça n'est pas passé");
  second.s.reessayer();
  await laisserFaire();
  await finir();
  assert.equal(local.size, 0);
  prevenirOnglet(abonnesPremier);
  assert.deepEqual(premier.vu.infos.attente, [], "passé dans l'autre onglet : plus rien n'attend ici");
  const { length } = ecritures;
  await premier.s.reessayer();
  assert.deepEqual([ecritures.length, premier.vu.infos.attente, magasin.get(`${CHEZ_MOI}a`).statut], [length, [], "vendu"]);
});

test("deux onglets : l'un note, puis se ferme : l'autre prend la suite", async () => {
  mock.timers.enable({ apis: ["setTimeout"] });
  ailleurs("a", { nom: "Lampe" }, 1000);
  const premier = await visitePrete();
  const duPremier = { ecritures, abonnes };
  abonnes = {};
  installerCompte();
  const second = await visitePrete();
  modifier(second, "a", { paye: 5 });
  second.s.regler({ coef: 4 });
  ({ ecritures } = duPremier); // ce que le second envoie n'arrivera jamais
  for (const key of [...local.keys(), "une.autre.cle"]) duPremier.abonnes.storage({ key });
  assert.deepEqual([premier.vu.liste[0].paye, premier.vu.regles.r], [5, { coef: 4 }]);
  assert.deepEqual(gestes(), []);
  mock.timers.tick(20_000);
  await laisserFaire();
  assert.deepEqual(gestes(), [["update", "a", { paye: 5 }], ["set", "reglages", { coef: 4 }]]);
});

test("deux onglets : noter ici ne fait pas perdre ce que l'autre vient de noter, même sans avoir été prévenu", async () => {
  mock.timers.enable({ apis: ["setTimeout"] });
  ailleurs("a", { nom: "Lampe" }, 1000);
  const premier = await visitePrete();
  installerCompte();
  const second = await visitePrete();
  modifier(second, "a", { paye: 5 });
  modifier(premier, "a", { notes: "belle" });
  const { valeurs } = JSON.parse(local.get("grenioscope.attente/moi/a"));
  assert.deepEqual([valeurs.paye, valeurs.notes], [5, "belle"]);
  mock.timers.tick(5000);
  await laisserFaire();
  assert.deepEqual(premier.vu.infos.attente, ["a"], "et si ça traîne, on le dit");
});

test("deux onglets : le premier note que son envoi traîne, sans effacer ce que le second vient de noter", async () => {
  mock.timers.enable({ apis: ["setTimeout"] });
  const premier = await visitePrete();
  premier.s.enregistrer({ id: "a", nom: "Vase", statut: "vu" });
  await laisserFaire();
  installerCompte();
  const second = await visite();
  mock.timers.tick(4999);
  modifier(second, "a", { statut: "vendu", vendu: 80 });
  mock.timers.tick(1); // le navigateur n'a pas encore prévenu le premier onglet
  await laisserFaire();
  const { valeurs, echec } = JSON.parse(local.get("grenioscope.attente/moi/a"));
  assert.deepEqual([valeurs.nom, valeurs.statut, valeurs.vendu, echec], ["Vase", "vendu", 80, undefined]);
  assert.equal(premier.vu.liste[0].statut, "vendu");
});

test("deux onglets : gardé dans l'un, retiré dans l'autre avant d'arriver au compte : il n'y arrive pas", async () => {
  mock.timers.enable({ apis: ["setTimeout"] });
  const premier = await visitePrete();
  premier.s.enregistrer({ id: "a", nom: "Vase" });
  await laisserFaire();
  await rater("unavailable"); // le premier onglet va réessayer dans un instant
  const duPremier = ecritures;
  installerCompte();
  const second = await visitePrete();
  await rater("revoked");
  second.s.supprimer("a");
  await laisserFaire();
  assert.deepEqual([second.vu.liste, local.size], [[], 0]);
  mock.timers.tick(2000);
  await laisserFaire();
  assert.deepEqual([duPremier.length, magasin.has(CHEZ_MOI + "a")], [1, false]);
});

test("deux onglets : mon envoi rate, mais l'autre onglet a fait passer le geste : c'est enregistré", async () => {
  const { s } = await visitePrete();
  const suite = s.enregistrer({ id: "a", nom: "Vase" });
  await laisserFaire();
  const [enCours] = ecritures;
  local.clear(); // l'autre onglet l'a envoyé, et le navigateur n'a pas encore prévenu celui-ci
  enCours.rater({ code: "revoked" });
  assert.deepEqual(await suite, { envoye: true });
});

test("deux onglets : l'autre complète le geste pendant qu'il part, puis se ferme : la suite part d'ici", async () => {
  mock.timers.enable({ apis: ["setTimeout"] });
  const premier = await visitePrete();
  premier.s.enregistrer({ id: "a", nom: "Vase", statut: "vu" });
  await laisserFaire();
  const [enCours] = ecritures;
  const compte = { ecritures, lectures, ecoutes, ecoutesRegles, abonnes, window: globalThis.window };
  abonnes = {};
  installerCompte();
  const second = await visite();
  modifier(second, "a", { statut: "achete", paye: 5 });
  ({ ecritures, lectures, ecoutes, ecoutesRegles, abonnes } = compte); // le second onglet se ferme avant d'avoir rien envoyé
  globalThis.window = compte.window;
  enCours.finir();
  await laisserFaire();
  assert.equal(local.size, 1, "ce que l'autre avait noté n'est pas effacé");
  prevenirOnglet(abonnes); // le navigateur ne prévient qu'après coup
  mock.timers.tick(20_000);
  await laisserFaire();
  assert.deepEqual(gestes()[1], ["update", "a", { statut: "achete", paye: 5 }]);
});

test("le navigateur se remplit : le geste suivant n'est plus gardé ici, et on le sait", async () => {
  const v = await visitePrete();
  const premier = v.s.enregistrer({ id: "a", nom: "Vase" });
  await laisserFaire();
  await rater("revoked");
  assert.equal((await premier).durable, true);
  globalThis.localStorage = { getItem: (k) => local.get(k) ?? null, setItem() { throw new Error("plein"); }, removeItem: (k) => local.delete(k) };
  const suite = modifier(v, "a", { paye: 5 });
  await laisserFaire();
  await rater("revoked");
  assert.deepEqual([await suite, v.vu.infos.fragile], [{ envoye: false, durable: false, code: "revoked" }, true]);
});

test("navigateur qui refuse de garder : on le sait, pour le dire", async () => {
  globalThis.localStorage = { get getItem() { throw new Error("interdit"); } };
  installerCompte({ db: false });
  const { s, vu } = await visite();
  assert.deepEqual(await s.enregistrer({ id: "a", nom: "Vase" }), { envoye: false, durable: false, code: "injoignable" });
  assert.deepEqual([vu.liste.length, vu.infos.fragile], [1, true]);
  installerCompte();
  const retour = await visitePrete();
  retour.s.enregistrer({ id: "a", nom: "Vase" });
  await laisserFaire();
  assert.equal(retour.vu.infos.fragile, false, "tant que l'envoi est tout frais, on n'inquiète pas pour rien");
  await finir();
  assert.deepEqual([retour.vu.infos.fragile, retour.vu.infos.attente], [false, []]);
});

test("visiteur sans droit d'écrire : rien ne part, le carnet reste ici et le dit", async () => {
  installerCompte({ permis: false });
  const { s, vu } = await visitePrete();
  assert.equal(s.support, "navigateur");
  assert.deepEqual(await s.enregistrer({ id: "a", nom: "Vase", statut: "vu" }), { envoye: false, durable: true, code: "lecture" });
  assert.deepEqual(await modifier({ s, vu }, "a", { statut: "achete", paye: 5 }), { envoye: false, durable: true, code: "lecture" });
  assert.deepEqual([vu.liste, vu.infos.attente, ecritures.length], [[{ nom: "Vase", statut: "achete", paye: 5, id: "a" }], [], 0], "aucune promesse d'envoi");
  installerCompte();
  await visitePrete();
  assert.deepEqual(gestes(), [["set", "a", { nom: "Vase", statut: "achete", paye: 5 }]], "s'il peut écrire un jour, tout rejoint son compte");
});

test("droit d'écrire inconnu : un refus alors que tout est en règle suffit pour comprendre, sans rien perdre", async () => {
  ailleurs("a", { nom: "Vase", statut: "achete", paye: 5 });
  for (const geste of [(s, vu) => modifier({ s, vu }, "a", { statut: "vendu", vendu: 30 }), (s) => s.supprimer("a"), (s) => s.enregistrer({ id: "b", nom: "Lampe" })]) {
    local.clear();
    installerCompte();
    const { s, vu } = await visitePrete();
    const suite = geste(s, vu);
    await laisserFaire();
    await rater("invalid_argument");
    await rater("invalid_argument");
    assert.deepEqual(await suite, { envoye: false, durable: true, code: "lecture" });
    assert.deepEqual([s.support, vu.infos.attente, local.size], ["navigateur", [], 1]);
    const { length } = ecritures;
    await s.enregistrer({ id: "c", nom: "Pichet" });
    assert.equal(ecritures.length, length, "on n'insiste plus");
  }
});

test("réseau muet : on prévient au bout de 10 s, et la liste s'affiche quand elle arrive enfin", async () => {
  mock.timers.enable({ apis: ["setTimeout"] });
  const { vu } = await visite();
  mock.timers.tick(9999);
  assert.deepEqual(vu.erreurs, []);
  mock.timers.tick(1);
  assert.deepEqual(vu.erreurs, ["lent"]);
  ecoutes[0].ok(instantane({ a: { nom: "Vase" } }));
  assert.deepEqual([vu.liste, vu.infos], [[{ nom: "Vase", id: "a" }], { provisoire: false, attente: [], plein: false, fragile: false }]);
});

test("le compte lui-même tarde à s'ouvrir : on prévient aussi", async () => {
  mock.timers.enable({ apis: ["setTimeout"] });
  globalThis.window.claude.use = () => new Promise(() => {});
  const { vu } = await visite();
  mock.timers.tick(10_000);
  assert.deepEqual([vu.erreurs, vu.silences], [["lent"], 1]);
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
  modifier({ s, vu }, "a", { notes: "x" });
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

// --- Les règles d'achat

test("les règles arrivent, même après une panne de lecture ; on sait dire quand elles tardent", async () => {
  mock.timers.enable({ apis: ["setTimeout"] });
  const { vu } = await visite();
  ecoutesRegles[0].ko({ code: "unavailable" });
  mock.timers.tick(5000);
  assert.deepEqual([vu.regles, vu.silences], [null, 1]);
  mock.timers.tick(8000);
  ecoutesRegles[1].ok(lecture(dater({ coef: 4, beneficeMin: 15 }, 1000)));
  assert.deepEqual(vu.regles, { r: { coef: 4, beneficeMin: 15 }, sures: true });
  ecoutesRegles[1].ok(lecture(dater({ coef: 3, beneficeMin: 15 }, 2000)));
  assert.equal(vu.regles.r.coef, 3, "changées sur un autre appareil : elles suivent");
});

test("des règles absentes de la seule copie locale ne passent pas pour absentes du compte", async () => {
  const { vu } = await visite();
  ecoutesRegles[0].ok(lecture(undefined, true));
  assert.equal(vu.regles, null);
  ecoutesRegles[0].ok(lecture(undefined));
  assert.deepEqual(vu.regles, { r: {}, sures: true });
});

test("changer une règle n'écrit qu'elle, et crée les règles la première fois", async () => {
  const { s, vu } = await visitePrete();
  ecoutesRegles[0].ok(lecture(undefined));
  const suite = s.regler({ coef: 3 });
  assert.deepEqual(vu.regles.r, { coef: 3 });
  await laisserFaire();
  assert.deepEqual(gestes(), [["set", "reglages", { coef: 3 }]]);
  await finir();
  assert.deepEqual(await suite, { envoye: true });
  magasin.set("data/users/moi/reglages", fondre(magasin.get("data/users/moi/reglages"), dater({ beneficeMin: 20 }, Date.now()))); // sur un autre appareil
  s.regler({ rechercheAuto: false });
  assert.deepEqual(vu.regles.r, { coef: 3, rechercheAuto: false }, "la première compte toujours, même si le compte ne l'a pas encore redonnée");
  await laisserFaire();
  assert.deepEqual(gestes()[1], ["update", "reglages", { rechercheAuto: false }]);
  await finir();
  assert.deepEqual([magasin.get("data/users/moi/reglages").beneficeMin, vu.liste], [20, []], "les règles ne sont pas un objet du carnet");
});

test("une règle effacée par un envoi plus ancien, parti d'un autre appareil, est redonnée au compte", async () => {
  const { s, vu } = await visitePrete();
  ecoutesRegles[0].ok(lecture(undefined));
  s.regler({ coef: 3 });
  await laisserFaire();
  await finir();
  const REGLAGES = "data/users/moi/reglages";
  magasin.set(REGLAGES, dater({ beneficeMin: 20 }, 2000));
  ecoutesRegles[0].ok(lecture(magasin.get(REGLAGES)));
  await laisserFaire();
  assert.deepEqual(gestes().slice(1), [["update", "reglages", { coef: 3 }]]);
  await finir();
  ecoutesRegles[0].ok(lecture(magasin.get(REGLAGES)));
  await laisserFaire();
  assert.deepEqual([vu.regles.r, ecritures.length], [{ coef: 3, beneficeMin: 20 }, 2]);
});

test("une règle changée sans réseau est gardée, s'applique tout de suite et part plus tard", async () => {
  const { s, vu } = await visitePrete();
  const suite = s.regler({ coef: 4 });
  await laisserFaire();
  await rater("revoked");
  assert.deepEqual([await suite, vu.regles, vu.infos.attente], [{ envoye: false, durable: true, code: "revoked" }, { r: { coef: 4 }, sures: false }, ["reglages"]]);
  assert.deepEqual(vu.liste, [], "ce n'est pas un objet du carnet");
  installerCompte();
  const retour = await visite();
  ecoutesRegles[0].ok(lecture(dater({ coef: 2, beneficeMin: 15 }, 1000)));
  assert.deepEqual(retour.vu.regles, { r: { coef: 4, beneficeMin: 15 }, sures: true });
});

test("sans compte, les règles gardées ici suffisent ; sans règles, on le dit", async () => {
  installerCompte({ db: false });
  const premiere = await visite();
  assert.deepEqual([premiere.vu.regles, premiere.vu.silences], [null, 1]);
  await premiere.s.regler({ coef: 4 });
  assert.deepEqual(premiere.vu.regles, { r: { coef: 4 }, sures: true });
  const retour = await visite();
  assert.deepEqual([retour.vu.regles, retour.vu.silences], [{ r: { coef: 4 }, sures: true }, 0]);
});

test("hors de Claude et sans base du navigateur, le carnet marche le temps de la visite", async () => {
  delete globalThis.window.claude;
  const { s, vu } = await visite();
  assert.deepEqual([s.support, vu.regles], ["memoire", { r: {}, sures: true }]);
  await s.enregistrer({ id: "a", nom: "Vase" });
  await s.suivre("a", { juste: 40 });
  await modifier({ s, vu }, "a", { paye: 5 });
  assert.deepEqual(vu.liste, [{ nom: "Vase", juste: 40, paye: 5, id: "a" }]);
  await assert.rejects(s.suivre("parti", { juste: 40 }), { code: "invalid_argument" });
  await s.completer("parti", { paye: 1 }, { id: "parti", nom: "Pichet" });
  assert.deepEqual(vu.liste[1], { nom: "Pichet", paye: 1, id: "parti" }, "retiré entre-temps : le modifier le remet");
  await s.supprimer("parti");
  assert.deepEqual(await s.regler({ coef: 3 }), { envoye: true });
  await s.supprimer("a");
  assert.deepEqual(vu.liste, []);
});
