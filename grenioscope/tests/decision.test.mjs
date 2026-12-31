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
  assert.equal(netVendeur(5000, { frais_pct: 5, frais_max: 100 }, "lettre"), 4900, "une commission plafonnée");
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

test("un mauvais achat connu : à laisser même donné, ou à prendre seulement s'il est donné", () => {
  const avec = (avis, demande) => { const d = decider({ prix, confiance: 80, net: 58, demande, reglages, avis }); return [d.verdict, d.raison, d.achatMax]; };
  for (const demande of [0, 10, 200, undefined]) assert.deepEqual(avec("laisse", demande), ["laisse", "mauvais_achat", 0], `${demande}`);
  for (const demande of [10, 200, undefined]) assert.deepEqual(avec("gratuit", demande), ["laisse", "mauvais_achat", 0], `${demande}`);
  assert.deepEqual(avec("gratuit", 0), ["fonce", "gratuit", 0]);
});

test("à vérifier d'abord : même prix maximum et même gain, mais on ne dit plus « fonce »", () => {
  const avec = (avis, demande) => decider({ prix, confiance: 80, net: 58, demande, reglages, avis });
  assert.deepEqual(avec("verifie", 10), { ...avec(undefined, 10), verdict: "verifie" });
  assert.deepEqual(avec("verifie", 0), { ...avec(undefined, 0), verdict: "verifie" });
  for (const demande of [undefined, 40, 75]) assert.deepEqual(avec("verifie", demande), avec(undefined, demande));
});

test("Discogs ne prend que les disques, Cardmarket que les cartes, sauf si la fiche les conseille", () => {
  const sites = [...plateformes, { id: "discogs", nom: "Discogs", ideal: ["musique"], seulement: ["disque", "vinyle", "cd"] }];
  const ids = (nom, conseilles) => classerCanaux({ nom, cat: "musique", envoi: "petit", prix: 30, plateformes: sites, emballage, conseilles }).map((c) => c.id);
  for (const nom of ["Lot de 20 Vinyles variété", "CD Nirvana", "disque 33 tours"]) assert.equal(ids(nom)[0], "discogs", nom);
  for (const nom of ["Guitare folk Yamaha", "Accordéon Hohner", "Rétrodisque"]) assert.ok(!ids(nom).includes("discogs"), nom);
  assert.equal(ids("Pochettes de collection", ["discogs"])[0], "discogs");
});

test("chaque site dit s'il est conseillé par la fiche", () => {
  const c = classerCanaux({ cat: "vetements", envoi: "petit", prix: 30, plateformes, emballage, conseilles: ["leboncoin"] });
  assert.deepEqual(c.map((x) => [x.id, x.conseille]), [["leboncoin", true], ["vinted", false]]);
});

test("un prix trop incertain ne se confond pas avec un objet sans valeur", () => {
  const large = { prix: { bas: 5, juste: 30, haut: 90 }, confiance: 20, net: 29, reglages };
  assert.deepEqual(decider(large), { verdict: "laisse", raison: "incertain", achatMax: 0, benefice: 29 });
  assert.equal(decider({ ...large, demande: 4 }).raison, "incertain");
  assert.equal(decider({ ...large, demande: 0 }).raison, "gratuit", "donné, il se prend");
  assert.equal(decider({ prix: { bas: 1, juste: 3, haut: 5 }, confiance: 20, net: 2.2, reglages }).raison, "sans_valeur");
  // Un petit prix « à peu près sûr » : dire qu'il est incertain contredirait l'affichette. C'est la marge qui manque.
  const petit = { prix: { bas: 3, juste: 7, haut: 12 }, net: 7, reglages };
  assert.deepEqual([44, 45, 60].map((confiance) => decider({ ...petit, confiance }).raison), ["incertain", "sans_valeur", "sans_valeur"]);
});
