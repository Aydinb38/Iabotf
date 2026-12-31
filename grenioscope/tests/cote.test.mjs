import { test } from "node:test";
import assert from "node:assert/strict";
import { normaliser, creerIndex, chercher, resumePourConsigne } from "../app/js/coeur/cote.js";

const fiche = (id, nom, cat, mots, revente = [5, 10, 20]) => ({ id, nom, cat, mots, revente, achat: [1, 5] });
const index = creerIndex([
  fiche("cocotte-le-creuset", "Cocotte en fonte émaillée Le Creuset", "cuisine", ["le creuset", "fonte émaillée", "volcanique"], [35, 60, 110]),
  fiche("cocotte-minute-seb", "Cocotte-minute SEB", "cuisine", ["seb", "autocuiseur", "clipso"]),
  fiche("voitures-majorette", "Petites voitures Majorette", "jouets", ["majorette", "miniature", "voiture"]),
  fiche("lampe-jielde", "Lampe d'atelier Jieldé", "deco", ["jieldé", "lampe industrielle", "atelier"], [120, 200, 350]),
  fiche("bol-breton", "Bol breton à prénom", "vaisselle", ["bol", "faïence", "prénom"]),
  fiche("vase-courant", "Vase courant sans marque", "deco", ["vase", "verre", "céramique"], [2, 5, 10]),
]);
const ids = (r) => r.map((f) => f.id);

test("normaliser ignore accents, casse et ponctuation", () => {
  assert.equal(normaliser("  Jieldé — l'Œuvre D’ATELIER! "), "jielde l oeuvre d atelier");
});

test("chercher trouve sans accent, au pluriel, au début d'un mot et avec une faute", () => {
  assert.equal(ids(chercher(index, "jielde"))[0], "lampe-jielde");
  assert.equal(ids(chercher(index, "lampes atelier"))[0], "lampe-jielde");
  assert.equal(ids(chercher(index, "major"))[0], "voitures-majorette");
  assert.equal(ids(chercher(index, "bols"))[0], "bol-breton");
  assert.equal(ids(chercher(index, "majorete"))[0], "voitures-majorette");
  assert.equal(ids(chercher(index, "cocotte creuset"))[0], "cocotte-le-creuset");
});

test("une faute de frappe n'est supposée que pour un mot inconnu de la cote", () => {
  const deux = creerIndex([{ id: "pyrex", nom: "Plat Pyrex", cat: "cuisine", mots: ["pyrex"] }, { id: "castor", nom: "Album du Père Castor", cat: "livres", mots: ["pyre"] }]);
  assert.deepEqual(ids(chercher(deux, "pyrex")), ["pyrex"]);
  assert.deepEqual(ids(chercher(deux, "pyrax")), ["pyrex"]);
});

test("chercher filtre par famille et rend tout quand la recherche est vide", () => {
  assert.deepEqual(new Set(ids(chercher(index, "", { cat: "cuisine" }))), new Set(["cocotte-le-creuset", "cocotte-minute-seb"]));
  assert.equal(chercher(index, "").length, 6);
  assert.deepEqual(chercher(index, "zzzzqq"), []);
  assert.deepEqual(chercher(index, "cocotte", { cat: "jouets" }), []);
});

test("les petits mots ne faussent pas la recherche", () => {
  assert.deepEqual(chercher(index, "de la"), []);
  assert.deepEqual(ids(chercher(index, "le vase")), ["vase-courant"]);
});

test("le résumé donné à Claude nomme chaque ligne, sans prix ni identifiant", () => {
  const r = resumePourConsigne(index.fiches);
  assert.ok(r.split("\n").includes("Cocotte en fonte émaillée Le Creuset"));
  assert.doesNotMatch(r, /35|60|110|cocotte-le-creuset/);
  assert.equal(r.split("\n").length, 6 + 4, "une ligne par objet et une par famille");
});

test("une ligne recopiée par Claude est retrouvée malgré la casse, l'accent ou la ponctuation, et rien d'autre", () => {
  assert.equal(index.parNom("Cocotte en fonte émaillée Le Creuset")?.id, "cocotte-le-creuset");
  assert.equal(index.parNom("cocotte en fonte emaillee le creuset.")?.id, "cocotte-le-creuset");
  for (const autre of ["Cocotte en fonte", "", null, undefined, 4]) assert.equal(index.parNom(autre), undefined);
});
