import { test } from "node:test";
import assert from "node:assert/strict";
import { bilan, versCsv, avancer } from "../app/js/coeur/carnet.js";

const objets = [
  { id: "a", nom: "Cocotte", cat: "cuisine", statut: "vendu", paye: 10, frais: 2, vendu: 60, canal: "leboncoin", venduLe: "2026-05-02", acheteLe: "2026-04-12", juste: 60 },
  { id: "b", nom: "Vase; \"grand\"", cat: "deco", statut: "achete", paye: 5, acheteLe: "2026-05-10", juste: 20 },
  { id: "c", nom: "Lampe", cat: "deco", statut: "vu", juste: 100 },
  { id: "d", nom: "Vieux jeu", cat: "jouets", statut: "vendu", paye: 1, vendu: 30, canal: "vinted", venduLe: "2025-12-30" },
];

test("bilan additionne achats, ventes et bénéfice sans compter les objets seulement vus", () => {
  const b = bilan(objets, { annee: 2026 });
  assert.equal(b.investi, 16);
  assert.equal(b.encaisse, 90);
  assert.equal(b.benefice, 90 - 11 - 2);
  assert.equal(b.enStock, 1);
  assert.equal(b.valeurStock, 20);
  assert.equal(b.vendus, 2);
});

test("bilan suit le seuil déclaratif année par année et plateforme par plateforme", () => {
  const b = bilan(objets, { annee: 2026 });
  assert.deepEqual(b.annee, { ventes: 1, montant: 60, parCanal: { leboncoin: { ventes: 1, montant: 60 } } });
});

test("un carnet vide donne des zéros, pas des NaN", () => {
  const b = bilan([], { annee: 2026 });
  assert.equal(b.benefice, 0);
  assert.equal(b.enStock, 0);
  assert.equal(b.annee.ventes, 0);
});

test("versCsv protège guillemets, séparateurs et formules de tableur", () => {
  const csv = versCsv([...objets, { id: "e", nom: "=HYPERLINK(\"x\")", statut: "vu" }]);
  assert.ok(csv.startsWith("\ufeffObjet;"), "sans cette marque, Excel abîme les accents");
  const lignes = csv.replace(/^\ufeff/, "").trim().split("\r\n");
  assert.equal(lignes.length, 6);
  assert.ok(lignes[0].startsWith("Objet;"));
  assert.ok(csv.includes('"Vase; ""grand"""'));
  assert.ok(csv.includes("'=HYPERLINK"));
  assert.ok(lignes[1].includes("60") && lignes[1].includes("48"));
  assert.match(versCsv([{ nom: "Vase", statut: "vendu", paye: 12.5, vendu: 10 }]), /;12,5;;10;-2,5;/, "les nombres restent des nombres, avec une virgule");
});

test("avancer fait passer un objet de vu à acheté puis vendu, avec ses dates", () => {
  const achete = avancer({ id: "x", statut: "vu" }, { vers: "achete", prix: 8, date: "2026-06-01" });
  assert.deepEqual([achete.statut, achete.paye, achete.acheteLe], ["achete", 8, "2026-06-01"]);
  const vendu = avancer(achete, { vers: "vendu", prix: 25, date: "2026-06-20", canal: "vinted" });
  assert.deepEqual([vendu.statut, vendu.vendu, vendu.venduLe, vendu.canal, vendu.paye], ["vendu", 25, "2026-06-20", "vinted", 8]);
  const retour = avancer(vendu, { vers: "achete" });
  assert.deepEqual([retour.statut, retour.vendu, retour.paye], ["achete", undefined, 8]);
  assert.deepEqual(avancer({ ...vendu, notes: "Rayé" }, { vers: "vu" }), { id: "x", statut: "vu", notes: "Rayé" });
});
