import { test } from "node:test";
import assert from "node:assert/strict";
import { premierBilan, refaireBilan, conseiller } from "../app/js/coeur/analyse.js";
import { objetsDuFlux } from "../app/js/coeur/lecture.js";

const objet = { nom: "Cocotte", cat: "cuisine", etat: "bon", envoi: "lourd", confiance: 85, estimation: { bas: 40, juste: 60, haut: 90 }, alerte: null };
const plateformes = [{ id: "leboncoin", nom: "Leboncoin", frais_pct: 0, remise_main_propre: true, ideal: ["cuisine"], eviter: [] }];
const reglages = { coef: 2, beneficeMin: 5 };

test("premier bilan : la cote de référence prime sur l'estimation", () => {
  const reference = { revente: [35, 55, 110], fiab: "A" };
  assert.equal(premierBilan(objet, reference).prix.juste, 55);
  assert.equal(premierBilan(objet).prix.juste, 60);
  assert.equal(premierBilan({ ...objet, estimation: null }).prix, null);
});

test("corriger l'état change le prix sans nouvelle recherche", () => {
  const comparables = [58, 60, 62].map((prix) => ({ prix, statut: "vendu", etat: "bon", ressemblance: 1, recoupe: true }));
  const bon = refaireBilan({ objet, comparables }).prix.juste;
  const abime = refaireBilan({ objet: { ...objet, etat: "abime" }, comparables }).prix.juste;
  assert.ok(abime < bon * 0.6, `${abime} pour ${bon}`);
});

test("bilan refait : le rabais sur les annonces et le deuxième avis comptent toujours", () => {
  const annonces = [100, 100, 100, 100].map((prix, i) => ({ prix, titre: `${i}`, statut: "annonce", etat: "bon", ressemblance: 1, recoupe: true }));
  const juste = (rabaisAnnonce) => refaireBilan({ objet: { ...objet, estimation: null }, comparables: annonces, rabaisAnnonce }).prix.juste;
  assert.ok(juste(0.5) < juste(0.9), `${juste(0.5)} et ${juste(0.9)}`);
  const loin = [200, 205, 210].map((prix) => ({ prix, statut: "vendu", etat: "bon", ressemblance: 1, recoupe: true }));
  const coherence = (confirme) => refaireBilan({ objet, comparables: loin, confirme }).controles.find((c) => c.id === "coherence").ok;
  assert.deepEqual([coherence(false), coherence(true)], [false, true]);
});

test("les endroits conseillés par la fiche passent devant", () => {
  const sites = [...plateformes, { id: "ebay", nom: "eBay", frais_pct: 0, remise_main_propre: false, ideal: [], eviter: [] }];
  const reference = { revente: [35, 60, 110], fiab: "A", canaux: ["ebay"] };
  const bilan = premierBilan(objet, reference);
  assert.deepEqual(conseiller({ objet, bilan, reference, reglages, plateformes: sites }).canaux.map((c) => c.id), ["ebay", "leboncoin"]);
});

test("conseiller relie le prix, les frais et la décision", () => {
  const bilan = premierBilan(objet, { revente: [35, 60, 110], fiab: "A" });
  const c = conseiller({ objet, bilan, demande: 5, reglages, plateformes, emballage: { lourd: 3 } });
  assert.equal(c.canaux[0].id, "leboncoin");
  assert.equal(c.net, 57);
  assert.equal(c.decision.verdict, "fonce");
  assert.equal(c.decision.benefice, 52);
});

test("l'alerte de la fiche s'applique même si Claude ne l'a pas signalée", () => {
  const reference = { revente: [35, 60, 110], fiab: "A", alerte: { niveau: "interdit", texte: "Vente interdite" } };
  const bilan = premierBilan(objet, reference);
  assert.equal(conseiller({ objet, bilan, reference, demande: 1, reglages, plateformes }).decision.verdict, "laisse");
});

test("sans prix possible, pas de décision inventée", () => {
  const bilan = premierBilan({ ...objet, estimation: null });
  assert.equal(conseiller({ objet, bilan, reglages, plateformes }).decision, null);
});

test("objetsDuFlux rend les objets déjà complets d'une réponse en cours d'écriture", () => {
  const texte = '{"objets":[{"nom":"Vase {bleu}","estimation":{"bas":1}},{"nom":"Lampe","estimation":{"bas":2}},{"nom":"Coco';
  assert.deepEqual(objetsDuFlux(texte).map((o) => o.nom), ["Vase {bleu}", "Lampe"]);
  assert.deepEqual(objetsDuFlux('{"obj'), []);
  assert.deepEqual(objetsDuFlux(""), []);
});
