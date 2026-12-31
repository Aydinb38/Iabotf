import { test } from "node:test";
import assert from "node:assert/strict";
import { alertesDe, premierBilan, refaireBilan, conseiller } from "../app/js/coeur/analyse.js";
import { objetsDuFlux } from "../app/js/coeur/lecture.js";

const objet = { nom: "Cocotte", cat: "cuisine", etat: "bon", envoi: "lourd", confiance: 85, estimation: { bas: 40, juste: 60, haut: 90 }, alerte: null };
const plateformes = [{ id: "leboncoin", nom: "Leboncoin", frais_pct: 0, remise_main_propre: true, ideal: ["cuisine"], eviter: [] }];
const reglages = { coef: 2, beneficeMin: 5 };

test("premier bilan : la cote et l'estimation se complètent ; si elles se contredisent, la confiance baisse", () => {
  const accord = premierBilan(objet, { revente: [25, 40, 80], fiab: "A" });
  assert.ok(accord.prix.juste > 40 && accord.prix.juste < 60, `juste = ${accord.prix.juste}`);
  const conflit = premierBilan(objet, { revente: [10, 25, 40], fiab: "A" });
  assert.ok(conflit.confiance < accord.confiance, `${conflit.confiance} et ${accord.confiance}`);
  assert.equal(conflit.confiance, premierBilan(objet).confiance, "une cote qui contredit la photo ne rassure pas");
  assert.equal(premierBilan(objet).prix.juste, 60);
  assert.equal(premierBilan({ ...objet, estimation: null }).prix, null);
});

test("un lot vaut plus qu'une pièce, au premier bilan comme aux suivants", () => {
  const reference = { revente: [5, 10, 20], fiab: "A" };
  const lot = { ...objet, estimation: null, quantite: 4 };
  assert.equal(premierBilan(lot, reference).prix.juste, 40);
  assert.equal(refaireBilan({ objet: lot, reference }).prix.juste, 40);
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

const alerte = (niveau, texte = niveau) => ({ niveau, texte });
const conseil = (deClaude, deLaCote, demande = 1) => {
  const o = { ...objet, alerte: deClaude };
  const reference = { revente: [35, 60, 110], fiab: "A", alerte: deLaCote };
  return { ...conseiller({ objet: o, bilan: premierBilan(o, reference), reference, demande, reglages, plateformes }), alertes: alertesDe(o, reference).map((a) => a.niveau) };
};

test("un objet interdit est refusé, que l'alerte vienne de Claude ou de la cote, même si l'autre dit moins grave", () => {
  for (const [deClaude, deLaCote] of [[null, "interdit"], ["interdit", null], ["securite", "interdit"], ["interdit", "securite"]]) {
    const { decision, alertes } = conseil(deClaude && alerte(deClaude), deLaCote && alerte(deLaCote));
    assert.equal(decision.raison, "interdit", `${deClaude} et ${deLaCote}`);
    assert.equal(alertes[0], "interdit", "la plus grave en premier");
  }
});

test("une marque souvent copiée reste achetable : on prévient, on ne refuse pas", () => {
  const { decision, alertes } = conseil(null, alerte("copie"));
  assert.equal(decision.verdict, "fonce");
  assert.deepEqual(alertes, ["copie"]);
});

test("deux alertes du même niveau n'en font qu'une, celle de Claude, qui a vu l'objet", () => {
  assert.deepEqual(alertesDe({ alerte: alerte("regle", "de Claude") }, { alerte: alerte("regle", "de la cote") }), [alerte("regle", "de Claude")]);
  assert.deepEqual(alertesDe({ alerte: null }, undefined), []);
});

test("un site qui refuse l'objet n'est jamais conseillé, que ce soit Claude ou la cote qui le sache", () => {
  const sites = [...plateformes, { id: "vinted", nom: "Vinted", frais_pct: 0, remise_main_propre: false, ideal: [], eviter: [] }];
  const ids = (refusClaude, refusCote) => {
    const o = { ...objet, refus: refusClaude };
    const reference = { revente: [35, 60, 110], fiab: "A", canaux: ["vinted"], refus: refusCote };
    return conseiller({ objet: o, bilan: premierBilan(o, reference), reference, reglages, plateformes: sites }).canaux.map((c) => c.id);
  };
  assert.deepEqual(ids([], undefined), ["vinted", "leboncoin"]);
  assert.deepEqual(ids(["vinted"], undefined), ["leboncoin"]);
  assert.deepEqual(ids([], ["vinted"]), ["leboncoin"]);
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
