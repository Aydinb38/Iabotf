import { after, describe } from "node:test";
import assert from "node:assert/strict";
import { aller, bouton, carnet, marche, objet, pannes, preparer, reconnu, texte, ventes, voir } from "./banc.mjs";

const { parcours, image, fermer } = await preparer();
after(fermer);

describe("carnet", { concurrency: 3 }, () => {
  parcours("acheter, revendre, modifier, retirer, annuler, exporter", { carnet }, async (p) => {
    await aller(p, "carnet");
    await bouton(p, "Je l'ai acheté");
    await bouton(p, "Enregistrer");
    await voir(p, "Écris un montant, par exemple 5 ou 2,50.");
    await p.fill("#paye", "20,50");
    await bouton(p, "Enregistrer");
    await voir(p, "2 objets en stock");
    await p.locator(".carnet li", { hasText: "Jieldé" }).getByRole("button", { name: "Je l'ai vendu" }).click();
    assert.equal(await p.inputValue("#canal"), "Leboncoin");
    await p.fill("#vendu", "210,50");
    await bouton(p, "Enregistrer");
    await voir(p, "+193,50 €");
    await p.locator(".fiche-carnet", { hasText: "Jieldé" }).click();
    await p.fill("#frais", "3");
    await bouton(p, "Enregistrer");
    await voir(p, "+190,50 €");
    await p.locator(".fiche-carnet", { hasText: "Jieldé" }).click();
    await bouton(p, "Retirer");
    await p.waitForFunction(() => !window.__temoin.magasin.has("a2"));
    await bouton(p, "Annuler");
    await p.waitForFunction(() => window.__temoin.magasin.get("a2")?.vendu === 210.5);
    await bouton(p, "Exporter pour un tableur");
    await p.waitForFunction(() => window.__temoin.telecharge);
    const { filename, data } = await p.evaluate(() => window.__temoin.telecharge);
    assert.match(filename, /^carnet-\d{4}-\d\d-\d\d\.csv$/);
    assert.match(data, /Jieldé deux bras, grise;.*;60;3;210,5;147,5;Leboncoin/);
  });

  parcours("un objet analysé se garde avec sa photo, puis s'achète", { reponses: [reconnu(objet()), ventes] }, async (p) => {
    await p.setInputFiles("#photo-objet", image);
    await voir(p, "Tous les contrôles passent, je m'arrête là.");
    await p.fill("#prix-demande", "12");
    await bouton(p, "Garder");
    await voir(p, "Dans ton carnet : à voir");
    await p.waitForFunction(() => window.__temoin.magasin.size === 1);
    const rangee = () => p.evaluate(() => [...window.__temoin.magasin.values()][0]);
    const range = await rangee();
    assert.match(range.photo, /^data:image\/jpeg;base64,/);
    assert.ok(range.photo.length < 15_000, `${range.photo.length} caractères`);
    assert.equal(range.statut, "vu");
    assert.ok(range.juste > 0 && range.achatMax > 0);
    await bouton(p, "Je l'achète"); // gardé d'abord, acheté ensuite, sans quitter l'écran
    assert.equal(await p.inputValue("#prix-paye"), "12");
    await bouton(p, "Ajouter au stock");
    await voir(p, "Dans ton carnet : en stock");
    await p.waitForFunction(() => [...window.__temoin.magasin.values()][0].paye === 12);
    assert.deepEqual([(await rangee()).photo, await p.evaluate(() => window.__temoin.magasin.size)], [range.photo, 1]);
    await aller(p, "carnet");
    assert.ok(await p.locator(".carnet img").evaluate((i) => i.decode().then(() => i.naturalWidth > 60)), "la photo se voit dans le carnet");
  });

  parcours("gardé pendant la recherche : le carnet reçoit le prix final, sans toucher à ce qu'on y a écrit", { reponses: [reconnu(objet()), { ...marche([[150, "vendu"], [160, "vendu"], [155, "vendu"], [158, "vendu"], [152, "vendu"]]), retenue: true }] }, async (p) => {
    const rangee = () => p.evaluate(() => [...window.__temoin.magasin.values()][0]);
    await p.setInputFiles("#photo-objet", image);
    await p.locator(".prix.geant").waitFor();
    await bouton(p, "Garder");
    await voir(p, "Dans ton carnet : à voir");
    await p.waitForFunction(() => window.__temoin.magasin.size === 1);
    const provisoire = await rangee();
    await aller(p, "carnet");
    await p.locator(".fiche-carnet").first().click();
    await p.fill("#nom", "Cocotte de mamie");
    await bouton(p, "Enregistrer");
    await pannes(p, { livrer: true });
    await p.waitForFunction((avant) => { const [o] = window.__temoin.magasin.values(); return o.juste > avant && o.nom === "Cocotte de mamie"; }, provisoire.juste);
    await p.goBack();
    await voir(p, "Tous les contrôles passent, je m'arrête là.");
    const final = Number((await texte(p, ".prix.geant")).replace(/\D/g, ""));
    const suivi = await rangee();
    assert.deepEqual([suivi.juste, suivi.nom, suivi.vuLe, suivi.photo], [final, "Cocotte de mamie", provisoire.vuLe, provisoire.photo]);
    await p.selectOption("#etat-objet", "abime");
    await p.waitForFunction((avant) => [...window.__temoin.magasin.values()][0].juste < avant, final);
    const max = (await rangee()).achatMax;
    await aller(p, "reperes");
    await p.selectOption("#coef", "4");
    await p.waitForFunction((avant) => [...window.__temoin.magasin.values()][0].achatMax < avant, max);
  });

  parcours("changer d'étape dans « Modifier » demande les vrais montants", { carnet }, async (p) => {
    const lire = (id) => p.evaluate((i) => window.__temoin.magasin.get(i), id);
    await aller(p, "carnet");
    const ouvrir = (nom) => p.locator(".fiche-carnet", { hasText: nom }).click();
    await ouvrir("Cocotte");
    await p.selectOption("#statut", "vendu");
    await p.fill("#notes", "poignée abîmée");
    await bouton(p, "Enregistrer");
    await voir(p, "Tu l'as payé combien ?");
    await p.keyboard.press("Escape");
    await p.locator("dialog").waitFor({ state: "detached" });
    assert.deepEqual([(await lire("a1")).statut, (await lire("a1")).notes, (await lire("a1")).paye], ["vu", "poignée abîmée", undefined], "renoncer garde la note, sans rien inventer");
    await ouvrir("Cocotte");
    await p.selectOption("#statut", "vendu");
    await bouton(p, "Enregistrer");
    await p.fill("#paye", "10");
    await bouton(p, "Enregistrer");
    await voir(p, "Bravo ! Vendu combien ?");
    await p.fill("#vendu", "45");
    await p.fill("#frais", "trois");
    await bouton(p, "Enregistrer");
    await voir(p, "Les frais ne sont pas lisibles. Exemple : 3,50.");
    await p.fill("#frais", "3€50");
    await bouton(p, "Enregistrer");
    await voir(p, "+31,50 €");
    // Et en arrière : l'objet revendu par erreur retrouve son prix d'achat.
    await ouvrir("Game Boy");
    await p.selectOption("#statut", "achete");
    await bouton(p, "Enregistrer");
    await p.waitForFunction(() => window.__temoin.magasin.get("a3").statut === "achete");
    const { paye, acheteLe, vendu, canal } = await lire("a3");
    assert.deepEqual([paye, acheteLe, vendu, canal], [15, "2026-11-10", null, null]);
    // Vendu sans que le prix payé soit connu : on le demande, on ne l'invente pas.
    await p.evaluate(() => window.__temoin.ailleurs("a3", { paye: null }));
    await p.locator(".carnet li", { hasText: "Game Boy" }).getByRole("button", { name: "Je l'ai vendu" }).click();
    await p.fill("#vendu", "50");
    await bouton(p, "Enregistrer");
    await voir(p, "Écris aussi ce que tu l'as payé");
    await p.fill("#paye", "0");
    await bouton(p, "Enregistrer");
    await voir(p, "+50 €");
  });

  parcours("seuil des impôts : 2 000 € tout rond ne le dépassent pas, un euro de plus si ; un dépôt-vente n'est pas une vente en ligne", { carnet: { b3: { nom: "Miroir", cat: "deco", statut: "vendu", vuLe: "2026-01-02", venduLe: `${new Date().getFullYear()}-01-02`, paye: 10, vendu: 3000, canal: "Dépôt-vente" }, b1: { nom: "Commode", cat: "mobilier", statut: "vendu", vuLe: "2026-01-02", venduLe: `${new Date().getFullYear()}-01-02`, paye: 100, vendu: 2000, canal: "Vinted" }, b2: { nom: "Lampe", cat: "deco", statut: "vendu", vuLe: "2026-01-02", venduLe: `${new Date().getFullYear()}-01-02`, paye: 100, vendu: 2001, canal: "eBay" } } }, async (p) => {
    await aller(p, "carnet");
    const seuils = await p.locator(".seuil").allInnerTexts();
    const [vinted, ebay] = [seuils.find((t) => t.includes("Vinted")), seuils.find((t) => t.includes("eBay"))];
    assert.equal(seuils.length, 2);
    assert.doesNotMatch(vinted, /Seuil atteint/);
    assert.match(ebay, /Seuil atteint/);
  });

  parcours("écriture refusée : on le dit, rien ne se perd", { carnet, refuserEcriture: "quota_exceeded" }, async (p) => {
    await aller(p, "carnet");
    await bouton(p, "Je l'ai acheté");
    await p.fill("#paye", "20");
    await bouton(p, "Enregistrer");
    await voir(p, "Ton carnet est plein.");
    assert.equal(await p.locator(".carnet li").count(), 3);
  });

  parcours("carnet vide : on explique à quoi il sert", {}, async (p) => { await aller(p, "carnet"); await voir(p, "Ton carnet est vide"); });

  parcours("les règles d'achat changent la limite, et sont gardées", { carnet }, async (p) => {
    await aller(p, "cotes");
    await p.fill("#recherche", "game boy");
    await p.locator(".fiches a").first().click();
    const avant = parseFloat(await texte(p, ".verdict strong"));
    await aller(p, "reperes");
    await p.selectOption("#coef", "4");
    await p.goBack();
    await p.locator(".verdict strong").waitFor();
    assert.ok(parseFloat(await texte(p, ".verdict strong")) < avant);
    assert.equal(await p.evaluate(() => window.__temoin.reglages.coef), 4);
  });

  parcours("mes règles gardées s'affichent, et un changement fait avant leur arrivée n'est pas perdu", { reglages: { coef: 3, beneficeMin: 12, rechercheAuto: false }, reglagesMuets: true }, async (p) => {
    assert.equal(await p.inputValue("#benefice"), "5");
    await p.selectOption("#coef", "4");
    await pannes(p, { reglagesMuets: false });
    await p.waitForFunction(() => document.getElementById("benefice").value === "12");
    assert.deepEqual([await p.inputValue("#coef"), await p.isChecked("#auto")], ["4", false]);
    await p.waitForFunction(() => window.__temoin.reglages);
    assert.deepEqual(await p.evaluate(() => window.__temoin.reglages), { coef: 4, beneficeMin: 12, rechercheAuto: false });
  }, { ancre: "#reperes" });
});
