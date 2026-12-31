import { test } from "node:test";
import assert from "node:assert/strict";
import { insecable, lireMontant, moisCourt, nomPays, saisieEuros } from "../app/js/dom.js";

test("les montants et la ponctuation française ne se coupent pas en fin de ligne", () => {
  const voir = (t) => insecable(t).replaceAll("\u00a0", "_");
  assert.equal(voir("plus de 5 000 € : 15 % ?"), "plus de 5_000_€_: 15_%_?");
  assert.equal(voir("« 24 » moulé"), "«_24_» moulé");
  assert.equal(voir("Lego 6376, 2 lots de 150 pièces"), "Lego 6376, 2 lots de 150 pièces");
  assert.equal(voir("https://a.fr/x?y=1"), "https://a.fr/x?y=1");
});

test("un montant tapé à la main est compris, le reste est refusé", () => {
  for (const [texte, montant] of [["5", 5], ["2,50", 2.5], ["1 250 €", 1250], ["0", 0], ["2€50", 2.5], ["2 € 50", 2.5], ["12 euros", 12], ["1.250", 1250], ["1.250,50 €", 1250.5], ["2.50", 2.5]]) assert.equal(lireMontant(texte), montant);
  for (const texte of ["", " ", "€", ",", "cinq", "-3", "5 ou 6", "2€5000", "1.2.3", "1 000 000"]) assert.equal(lireMontant(texte), undefined, texte);
  assert.deepEqual([undefined, 12, 12.5].map(saisieEuros), ["", "12", "12,50"]);
});

test("dates et pays d'un prix relevé se lisent en français", () => {
  assert.deepEqual(["2026-11", "2026-11-05", "2026-13", "nov. 2026", "", undefined].map(moisCourt), ["nov. 2026", "nov. 2026", "2026-13", "nov. 2026", "", ""]);
  assert.deepEqual(["US", "FR", "", undefined].map(nomPays), ["États-Unis", "", "", ""]);
});
