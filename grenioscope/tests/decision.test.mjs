import { test } from "node:test";
import assert from "node:assert/strict";
import { netVendeur, decider, classerCanaux } from "../app/js/coeur/decision.js";

const plateformes = [
  { id: "vinted", nom: "Vinted", frais_pct: 0, frais_fixe: 0, remise_main_propre: false, ideal: ["vetements", "jouets"], eviter: ["mobilier"] },
  { id: "leboncoin", nom: "Leboncoin", frais_pct: 0, frais_fixe: 0, remise_main_propre: true, ideal: ["mobilier"], eviter: [] },
  { id: "catawiki", nom: "Catawiki", frais_pct: 12.5, frais_fixe: 0, remise_main_propre: false, ideal: ["art"], eviter: ["vetements"] },
];
const emballage = { lettre: 0.3, petit: 0.8, colis: 1.5, lourd: 3, surplace: 0 };
const reglages = { coef: 2, beneficeMin: 5 };
const prix = { bas: 40, juste: 60, haut: 90 };

test("le net vendeur retire commission et emballage", () => {
  assert.equal(netVendeur(100, plateformes[2], "colis", emballage), 100 - 12.5 - 1.5);
  assert.equal(netVendeur(100, plateformes[1], "surplace", emballage), 100);
});

test("le net vendeur compte la commission minimale et les frais fixes", () => {
  const site = { frais_pct: 10, frais_min: 3, frais_fixe: 0.5 };
  assert.equal(netVendeur(10, site, "surplace", emballage), 6.5);
  assert.equal(netVendeur(100, site, "surplace", emballage), 89.5);
});

test("bonne affaire : on fonce, avec le bénéfice annoncé", () => {
  const d = decider({ prix, confiance: 80, net: 58, demande: 10, reglages });
  assert.equal(d.verdict, "fonce");
  assert.equal(d.benefice, 48);
  assert.ok(d.achatMax >= 25 && d.achatMax <= 29);
});

test("trop cher mais rattrapable : on négocie jusqu'au prix max", () => {
  const d = decider({ prix, confiance: 80, net: 58, demande: 40, reglages });
  assert.equal(d.verdict, "negocie");
  assert.ok(d.achatMax < 40);
});

test("beaucoup trop cher : on laisse", () => {
  assert.equal(decider({ prix, confiance: 80, net: 58, demande: 75, reglages }).verdict, "laisse");
});

test("sans prix demandé, on donne le prix à ne pas dépasser", () => {
  const d = decider({ prix, confiance: 80, net: 58, reglages });
  assert.equal(d.verdict, "plafond");
  assert.ok(d.achatMax > 0);
});

test("objet sans valeur : on laisse même sans prix demandé", () => {
  assert.equal(decider({ prix: { bas: 1, juste: 3, haut: 5 }, confiance: 80, net: 2.2, reglages }).verdict, "laisse");
});

test("un objet donné vaut le coup dès que la revente couvre le bénéfice voulu", () => {
  assert.equal(decider({ prix, confiance: 80, net: 58, demande: 0, reglages }).verdict, "fonce");
  assert.equal(decider({ prix: { bas: 1, juste: 3, haut: 5 }, confiance: 80, net: 2.2, demande: 0, reglages }).verdict, "laisse");
});

test("un petit objet donné se prend même quand il ne vaudrait pas la peine d'être acheté", () => {
  const petit = { prix: { bas: 4, juste: 6, haut: 8 }, confiance: 80, net: 5.3, reglages };
  assert.equal(decider(petit).verdict, "laisse");
  assert.deepEqual(decider({ ...petit, demande: 0 }), { verdict: "fonce", raison: "gratuit", achatMax: 0, benefice: 5.3 });
});

test("le prix maximum s'arrondit vers le bas : jamais un euro de trop", () => {
  const max = (net) => decider({ prix, confiance: 80, net, reglages }).achatMax;
  assert.deepEqual([max(58), max(59), max(119)], [29, 29, 55]);
});

test("plus la confiance est faible, plus le prix d'achat maximum est prudent", () => {
  const sur = decider({ prix, confiance: 85, net: 58, reglages }).achatMax;
  const moyen = decider({ prix, confiance: 55, net: 58, reglages }).achatMax;
  const fragile = decider({ prix, confiance: 20, net: 58, reglages }).achatMax;
  assert.ok(sur > moyen && moyen > fragile, `${sur} ${moyen} ${fragile}`);
});

test("un objet interdit à la vente est toujours refusé", () => {
  const d = decider({ prix, confiance: 95, net: 58, demande: 1, reglages, interdit: true });
  assert.equal(d.verdict, "laisse");
  assert.equal(d.raison, "interdit");
});

test("les canaux adaptés passent devant, les meubles restent en remise en main propre", () => {
  const vetement = classerCanaux({ cat: "vetements", envoi: "petit", prix: 30, plateformes, emballage });
  assert.equal(vetement[0].id, "vinted");
  assert.ok(!vetement.some((c) => c.id === "catawiki"));
  const meuble = classerCanaux({ cat: "mobilier", envoi: "surplace", prix: 80, plateformes, emballage });
  assert.deepEqual(meuble.map((c) => c.id), ["leboncoin"]);
});

test("un site d'ordinaire à éviter reste proposé si la fiche le conseille", () => {
  const ids = (conseilles) => classerCanaux({ cat: "vetements", envoi: "petit", prix: 90, plateformes, emballage, conseilles }).map((c) => c.id);
  assert.ok(!ids([]).includes("catawiki"));
  assert.equal(ids(["catawiki"])[0], "catawiki");
});

test("un site fait pour les beaux objets n'est proposé qu'à partir de son prix minimum, même conseillé", () => {
  const sites = [...plateformes, { id: "encheres", nom: "Commissaire-priseur", frais_pct: 20, remise_main_propre: true, prix_min: 100, ideal: ["art"], eviter: [] }];
  const ids = (prix) => classerCanaux({ cat: "art", envoi: "colis", prix, plateformes: sites, emballage, conseilles: ["encheres"] }).map((c) => c.id);
  assert.ok(!ids(99).includes("encheres"));
  assert.equal(ids(100)[0], "encheres");
});

test("un site qui refuse l'objet ne revient pas, même conseillé par la fiche", () => {
  const ids = (refus) => classerCanaux({ cat: "vetements", envoi: "petit", prix: 30, plateformes, emballage, conseilles: ["vinted"], refus }).map((c) => c.id);
  assert.deepEqual(ids(undefined), ["vinted", "leboncoin"]);
  assert.deepEqual(ids(["vinted"]), ["leboncoin"]);
});

test("les canaux conseillés par la fiche passent en premier s'ils conviennent", () => {
  const c = classerCanaux({ cat: "vetements", envoi: "petit", prix: 30, plateformes, emballage, conseilles: ["leboncoin", "vinted"] });
  assert.equal(c[0].id, "leboncoin");
});
