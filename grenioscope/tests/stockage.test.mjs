// Le carnet enregistré dans l'espace privé du compte, avec une fausse base dont on contrôle chaque réponse.
import { afterEach, beforeEach, mock, test } from "node:test";
import assert from "node:assert/strict";
import { ouvrirStockage } from "../app/js/services/stockage.js";

let ecritures; // { action, chemin, donnees, finir, rater } dans l'ordre où la base les reçoit
let ecouteur;
const laisserFaire = () => new Promise((ok) => setImmediate(ok));

function installerCompte({ id = "moi", assets = null } = {}) {
  ecritures = [];
  const ecrire = (action, chemin, donnees) => new Promise((finir, rater) => { ecritures.push({ action, chemin, donnees, finir, rater }); });
  const doc = (chemin) => ({ set: (d) => ecrire("set", chemin, d), delete: () => ecrire("delete", chemin), get: async () => ({ data: () => undefined }) });
  const db = { doc, collection: (c) => ({ doc: (n) => doc(`${c}/${n}`), onSnapshot: (ok, ko) => { ecouteur = { ok, ko }; return () => {}; } }) };
  const capacites = { db, user: { id: async () => id }, assets };
  globalThis.window = { claude: { use: async (nom) => capacites[nom] ?? null } };
}
const instantane = (docs, fromCache = false) => ({ metadata: { fromCache }, docs: Object.entries(docs).map(([id, d]) => ({ id, data: () => Object.freeze(d) })) });

beforeEach(() => installerCompte());
afterEach(() => { delete globalThis.window; mock.timers.reset(); });

test("deux gestes rapides sur le même objet s'écrivent l'un après l'autre, même si le premier échoue", async () => {
  const s = await ouvrirStockage();
  const premier = s.enregistrer({ id: "a", statut: "vu" });
  const second = s.enregistrer({ id: "a", statut: "achete" });
  const autre = s.enregistrer({ id: "b", statut: "vu" });
  await laisserFaire();
  assert.deepEqual(ecritures.map((e) => `${e.chemin} ${e.donnees.statut}`), ["data/users/moi/lists/carnet/a vu", "data/users/moi/lists/carnet/b vu"], "un autre objet n'attend pas");
  ecritures[0].rater({ code: "unavailable" });
  await assert.rejects(premier, { code: "unavailable" });
  await laisserFaire();
  assert.equal(ecritures[2].donnees.statut, "achete");
  ecritures[1].finir(); ecritures[2].finir();
  await Promise.all([second, autre]);
});

test("l'identifiant ne se répète pas dans l'objet et les champs vides ne partent pas", async () => {
  const s = await ouvrirStockage();
  s.enregistrer({ id: "a", nom: "Vase", photo: undefined, paye: 0 });
  await laisserFaire();
  assert.deepEqual(ecritures[0].donnees, { nom: "Vase", paye: 0 });
  assert.ok(!("photo" in ecritures[0].donnees));
});

test("réseau muet : on prévient au bout de 10 s, et la liste s'affiche quand elle arrive enfin", async () => {
  const s = await ouvrirStockage();
  mock.timers.enable({ apis: ["setTimeout"] });
  const recu = [];
  s.ecouter((liste, { provisoire }) => recu.push([liste, provisoire]), (e) => recu.push(e.code));
  mock.timers.tick(9999);
  assert.deepEqual(recu, []);
  mock.timers.tick(1);
  assert.deepEqual(recu, ["lent"]);
  ecouteur.ok(instantane({ a: { nom: "Vase" } }));
  assert.deepEqual(recu[1], [[{ nom: "Vase", id: "a" }], false]);
});

test("une copie locale s'affiche mais n'arrête pas l'alarme ; la vraie réponse, si", async () => {
  for (const [fromCache, attendu] of [[true, ["liste", "lent"]], [false, ["liste"]]]) {
    const s = await ouvrirStockage();
    mock.timers.enable({ apis: ["setTimeout"] });
    const recu = [];
    s.ecouter(() => recu.push("liste"), (e) => recu.push(e.code));
    ecouteur.ok(instantane({}, fromCache));
    mock.timers.tick(20_000);
    assert.deepEqual(recu, attendu);
    mock.timers.reset();
  }
});

test("photos : gardées dans le compte quand c'est possible, sinon simplement absentes", async () => {
  assert.equal(await (await ouvrirStockage()).garderPhoto("blob"), null);
  const efface = [];
  installerCompte({ assets: { upload: async (b) => ({ id: `id-${b}` }), delete: async (id) => { efface.push(id); } } });
  const s = await ouvrirStockage();
  assert.equal(s.photos, true);
  const ref = await s.garderPhoto("blob");
  assert.equal(await s.urlPhoto(ref), "/_blob/id-blob");
  await s.oublierPhoto(ref);
  assert.deepEqual(efface, ["id-blob"]);
});

test("sans compte ni base du navigateur, le carnet marche le temps de la visite", async () => {
  installerCompte({ id: null });
  const s = await ouvrirStockage();
  assert.equal(s.support, "memoire");
  let liste;
  s.ecouter((l) => { liste = l; }, () => {});
  await s.enregistrer({ id: "a", nom: "Vase" });
  assert.deepEqual(liste, [{ nom: "Vase", id: "a" }]);
  await s.supprimer("a");
  assert.deepEqual(liste, []);
});
