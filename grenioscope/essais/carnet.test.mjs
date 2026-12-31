import { after, describe } from "node:test";
import assert from "node:assert/strict";
import { aller, bouton, carnet, objet, preparer, reconnu, texte, ventes, voir } from "./banc.mjs";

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
    const [range] = await p.evaluate(() => [...window.__temoin.magasin.values()]);
    assert.equal(range.photo, "f1");
    assert.equal(range.statut, "vu");
    assert.ok(range.juste > 0 && range.achatMax > 0);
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
});
