import { test } from "node:test";
import assert from "node:assert/strict";
import { alertesDe, estInterdit, premierBilan, refaireBilan, conseiller } from "../app/js/coeur/analyse.js";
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

test("un objet interdit n'a ni site, ni gain, ni prix d'achat, même quand on ne sait pas le chiffrer", () => {
  const refuse = { canaux: [], refus: [], net: 0, decision: { verdict: "laisse", raison: "interdit", achatMax: 0, benefice: 0 } };
  const { alertes, ...rendu } = conseil(alerte("interdit"), null);
  assert.deepEqual(rendu, refuse);
  const o = { ...objet, estimation: null, alerte: alerte("interdit") };
  assert.deepEqual(conseiller({ objet: o, bilan: premierBilan(o), reglages, plateformes }), refuse);
  assert.deepEqual([estInterdit(o), estInterdit(objet), estInterdit(objet, { alerte: alerte("interdit") }), estInterdit(objet, { alerte: alerte("regle") })], [true, false, true, false]);
});

test("une ligne de la cote au poids ne rend pas l'estimation plus sûre", () => {
  const auKilo = { revente: [8, 12, 18], fiab: "A", pieces: 0, auPoids: true };
  assert.equal(premierBilan(objet, auKilo).confiance, premierBilan(objet).confiance);
  assert.ok(premierBilan({ ...objet, estimation: null }, auKilo).confiance > premierBilan(objet).confiance, "seule, elle garde sa valeur");
});

test("une marque souvent copiée reste achetable, mais seulement après vérification", () => {
  const sans = conseil(null, null).decision;
  assert.equal(sans.verdict, "fonce");
  for (const [deClaude, deLaCote] of [[null, "copie"], ["copie", null], ["copie", "securite"]]) {
    const { decision } = conseil(deClaude && alerte(deClaude), deLaCote && alerte(deLaCote));
    assert.deepEqual(decision, { ...sans, verdict: "verifie", prudence: "copie" });
  }
  assert.equal(conseil(null, alerte("securite")).decision.verdict, "fonce", "une simple précaution d'usage");
});

test("l'avis de la fiche compte : mauvais achat, ou contrôle à faire avant de payer", () => {
  const avec = (avis, demande) => { const reference = { revente: [35, 60, 110], fiab: "A", avis }; return conseiller({ objet, bilan: premierBilan(objet, reference), reference, demande, reglages, plateformes }).decision; };
  assert.deepEqual([avec("laisse", 0).raison, avec("gratuit", 5).raison, avec("gratuit", 0).verdict], ["mauvais_achat", "mauvais_achat", "fonce"]);
  assert.deepEqual([avec("verifie", 5).verdict, avec("verifie", 5).prudence, avec("verifie").prudence], ["verifie", "controle", "controle"]);
  assert.equal(avec(undefined, 5).prudence, null);
  const copiee = { ...objet, alerte: alerte("copie") };
  assert.equal(conseiller({ objet: copiee, bilan: premierBilan(copiee), reference: { revente: [35, 60, 110], fiab: "A", avis: "laisse" }, demande: 5, reglages, plateformes }).decision.verdict, "laisse", "le mauvais achat l'emporte");
});

test("objet pas reconnu avec certitude : on ne dit pas « fonce », sauf s'il est donné", () => {
  const avec = (confiance, demande, plus = {}) => { const o = { ...objet, confiance, ...plus }; const { verdict, prudence } = conseiller({ objet: o, bilan: premierBilan(o), demande, reglages, plateformes }).decision; return [verdict, prudence]; };
  assert.deepEqual([avec(58, 5), avec(60, 5)], [["verifie", "doute"], ["fonce", null]]);
  assert.deepEqual(avec(58, undefined), ["plafond", "doute"]);
  assert.deepEqual(avec(58, 0), ["fonce", null], "gratuit : se tromper d'objet ne coûte rien");
  assert.deepEqual(avec(58, 0, { alerte: alerte("copie") }), ["verifie", "copie"], "une copie, même donnée, reste un ennui");
});

test("un neuf bien moins cher que les annonces : à vérifier avant de payer", () => {
  const annonces = [58, 60, 62, 61].map((prix, i) => ({ prix, titre: `${i}`, statut: "annonce", ressemblance: 1, recoupe: true }));
  const neuf = (prix) => ({ prix, titre: "neuf", statut: "neuf", ressemblance: 1, recoupe: true });
  const decision = (demande, ...neufs) => conseiller({ objet, bilan: refaireBilan({ objet, comparables: [...annonces, ...neufs] }), demande, reglages, plateformes }).decision;
  assert.deepEqual([decision(5, neuf(9)).verdict, decision(5, neuf(9)).prudence], ["verifie", "neuf"]);
  assert.deepEqual([decision(5, neuf(80)).verdict, decision(5, neuf(80)).prudence], ["fonce", null]);
  assert.equal(decision(0, neuf(9)).verdict, "fonce");
});

test("sans fiche, une guitare ne se vend pas sur Discogs", () => {
  const sites = [...plateformes, { id: "discogs", nom: "Discogs", ideal: ["musique"], seulement: ["disque"] }];
  const ids = (nom) => { const o = { ...objet, nom, cat: "musique", envoi: "petit" }; return conseiller({ objet: o, bilan: premierBilan(o), reglages, plateformes: sites }).canaux.map((c) => c.id); };
  assert.deepEqual([ids("Guitare folk"), ids("Disque 45 tours")], [["leboncoin"], ["discogs", "leboncoin"]]);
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
