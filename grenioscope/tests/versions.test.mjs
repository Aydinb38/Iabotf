import { test } from "node:test";
import assert from "node:assert/strict";
import { dater, derniere, fondre, plusRecent } from "../app/js/coeur/versions.js";

test("chaque valeur porte l'heure de son geste, et la plus récente gagne, valeur par valeur", () => {
  const compte = fondre(dater({ nom: "Lampe", statut: "achete", paye: 60 }, 10), dater({ statut: "vendu", vendu: 210 }, 30));
  assert.deepEqual(compte, { nom: "Lampe", statut: "vendu", paye: 60, vendu: 210, maj: { nom: 10, statut: 30, paye: 10, vendu: 30 } });
  const enRetard = dater({ statut: "achete", paye: 55 }, 20);
  assert.deepEqual(plusRecent(compte, enRetard), { paye: 55, maj: { paye: 20 } }, "l'achat corrigé passe, le statut dépassé non");
  assert.deepEqual(fondre(compte, enRetard), { ...compte, paye: 55, maj: { ...compte.maj, paye: 20 } });
  assert.equal(derniere(compte), 30);
});

test("l'ordre dans lequel les gestes arrivent ne change pas le résultat", () => {
  const gestes = [dater({ nom: "Vase", statut: "vu" }, 1), dater({ statut: "achete", paye: 8 }, 2), dater({ statut: "vendu", vendu: 30 }, 3), dater({ notes: "fêlé" }, 4)];
  const reference = gestes.reduce(fondre, undefined);
  const melanges = [[3, 2, 1, 0], [1, 0, 3, 2], [2, 3, 0, 1], [0, 0, 1, 2, 3, 1]];
  for (const ordre of melanges) assert.deepEqual(ordre.map((i) => gestes[i]).reduce(fondre, undefined), reference, `ordre ${ordre}`);
});

test("sans ligne, tout est plus récent ; à la même heure, rien ne repart", () => {
  const geste = dater({ nom: "Vase", paye: null }, 5);
  assert.deepEqual(plusRecent(undefined, geste), geste);
  assert.deepEqual(fondre(undefined, geste), geste);
  assert.equal(plusRecent(geste, geste), null);
  assert.equal(fondre(geste, geste), geste);
  assert.deepEqual(plusRecent({ nom: "Ancien" }, geste), geste, "une valeur sans heure est la plus vieille");
  assert.equal(plusRecent(geste, { nom: "Corrigé hors de l'appli" }), null);
  assert.deepEqual([derniere(undefined), derniere({ nom: "Ancien" })], [0, 0]);
});
