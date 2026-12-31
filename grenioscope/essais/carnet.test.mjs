import { after, describe } from "node:test";
import assert from "node:assert/strict";
import { aller, bouton, carnet, marche, objet, pannes, preparer, reconnu, texte, ventes, voir } from "./banc.mjs";

const { parcours, image, fermer } = await preparer();
after(fermer);

describe("carnet", { concurrency: 3 }, () => {
  parcours("acheter, revendre, modifier, retirer, annuler, exporter", { carnet }, async (p) => {
    await aller(p, "carnet");
    const dernier = (o) => o.venduLe ?? o.acheteLe ?? o.vuLe;
    assert.deepEqual(await p.locator(".fiche-carnet .nom > b").allInnerTexts(), Object.values(carnet).sort((a, b) => dernier(b).localeCompare(dernier(a))).map((o) => o.nom), "le plus récent d'abord");
    await bouton(p, "Je l'ai acheté");
    await bouton(p, "Enregistrer");
    await voir(p, "Écris un montant, par exemple 5 ou 2,50.");
    assert.match(await texte(p, "dialog"), /Tu l'as payé combien\s\?\s+Cocotte Le Creuset ronde 24 cm/, "dans une longue liste, on sait de quel objet il s'agit");
    await p.fill("#paye", "20,50");
    await bouton(p, "Enregistrer");
    await voir(p, "2 objets en stock");
    assert.match(await texte(p, "#message"), /^Noté\s: payé 20,50\s€\.$/);
    await p.locator(".carnet li", { hasText: "Jieldé" }).getByRole("button", { name: "Je l'ai vendu" }).click();
    assert.match(await texte(p, "dialog"), /Bravo\s! Vendu combien\s\?\s+Lampe d'atelier Jieldé/);
    assert.equal(await p.inputValue("#canal"), "Leboncoin");
    await p.fill("#vendu", "210,50");
    await bouton(p, "Enregistrer");
    await voir(p, "+193,50 €");
    assert.match(await texte(p, "#message"), /^Noté\s: vendu 210,50\s€\.$/);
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
    assert.ok(range.juste > 0 && range.achatMax > 0 && range.net > range.achatMax, "de quoi refaire le maximum si les règles changent");
    await bouton(p, "Je l'achète"); // gardé d'abord, acheté ensuite, sans quitter l'écran
    assert.equal(await p.inputValue("#prix-paye"), "12");
    await bouton(p, "Ajouter au stock");
    await voir(p, "Dans ton carnet : en stock");
    await p.waitForFunction(() => [...window.__temoin.magasin.values()][0].paye === 12);
    assert.deepEqual([(await rangee()).photo, await p.evaluate(() => window.__temoin.magasin.size)], [range.photo, 1]);
    assert.ok(!(await p.evaluate(() => window.__temoin.modifie)).includes("photo"), "la photo n'est pas renvoyée pour rien");
    await aller(p, "carnet");
    assert.ok(await p.locator(".carnet img").evaluate((i) => i.decode().then(() => i.naturalWidth > 60)), "la photo se voit dans le carnet");
    await p.locator(".fiche-carnet").click();
    await p.getByRole("link", { name: "Revoir l'analyse" }).click();
    assert.equal(await texte(p, ".retour"), "Mon carnet");
    await p.locator(".retour").click();
    await p.locator(".fiche-carnet").waitFor();
  });

  parcours("gardé depuis une fiche de la cote, puis acheté : une seule ligne, qui suit la fiche ; le suivant en fait une autre", { reponses: [marche([[25, "vendu"], [26, "vendu"], [24, "vendu"], [25, "vendu"], [27, "vendu"]])] }, async (p) => {
    const rangees = () => p.evaluate(() => [...window.__temoin.magasin.values()]);
    const quand = (condition) => p.waitForFunction((c) => { const l = [...window.__temoin.magasin.values()]; return c === "suivi" ? l.length === 1 && l[0].juste < 40 : c === "achete" ? l[0]?.paye === 6 : l.length === 2; }, condition);
    await aller(p, "fiche-cocotte-le-creuset");
    await bouton(p, "Garder");
    await voir(p, "Dans ton carnet : à voir");
    await bouton(p, "Chercher les prix");
    await quand("suivi");
    await p.selectOption("#etat-objet", "moyen");
    await bouton(p, "Je l'achète");
    await p.fill("#prix-paye", "6");
    await bouton(p, "Ajouter au stock");
    await quand("achete");
    const [achat] = await rangees();
    assert.deepEqual([(await rangees()).length, achat.statut, achat.etat], [1, "achete", "moyen"]);
    await voir(p, "Ajouté à ton stock.");
    await p.selectOption("#etat-objet", "bon"); // la fiche sert déjà à l'exemplaire suivant
    await bouton(p, "Garder");
    await quand("deux");
    assert.deepEqual((await rangees()).find((o) => o.statut === "achete"), achat, "ce qui est acheté ne bouge plus avec la fiche");
    // Rouvrir la fiche, c'est regarder encore un autre exemplaire.
    await aller(p, "cotes");
    await p.fill("#recherche", "cocotte le creuset");
    await p.locator('.fiches a[href="#fiche-cocotte-le-creuset"]').click();
    await p.getByRole("button", { name: "Garder" }).waitFor();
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

  parcours("gardé, puis reconnu interdit à la vente : le carnet n'affiche plus de prix, et ne propose plus de l'acheter", { web: false, reponses: [reconnu(objet({ nom: "Statuette blanche", categorie: "art", fiche: null })), reconnu(objet({ nom: "Statuette en ivoire", categorie: "art", fiche: null, alerte: { niveau: "interdit", texte: "Vente d'ivoire interdite sans certificat." } }))] }, async (p) => {
    await p.setInputFiles("#photo-objet", image);
    await p.locator(".prix.geant").waitFor();
    await bouton(p, "Garder");
    await p.waitForFunction(() => [...window.__temoin.magasin.values()][0]?.juste > 0);
    await p.setInputFiles("#photo-plus", image);
    await voir(p, "La vente de cet objet est interdite.");
    await p.waitForFunction(() => [...window.__temoin.magasin.values()][0].nom === "Statuette en ivoire");
    const { bas, juste, haut, achatMax } = await p.evaluate(() => [...window.__temoin.magasin.values()][0]);
    assert.deepEqual([bas, juste, haut, achatMax], [null, null, null, 0]);
    assert.equal(await texte(p, ".actions"), "Dans ton carnet\u00a0: à voir");
    await aller(p, "carnet");
    assert.doesNotMatch(await texte(p, ".carnet li"), /€/);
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
    await voir(p, "prix payé inconnu");
    await p.locator(".carnet li", { hasText: "Game Boy" }).getByRole("button", { name: "Je l'ai vendu" }).click();
    await p.fill("#vendu", "50");
    await bouton(p, "Enregistrer");
    await voir(p, "Écris aussi ce que tu l'as payé");
    await p.fill("#paye", "0");
    await bouton(p, "Enregistrer");
    await voir(p, "+50 €");
    // Une correction illisible ne passe pas, et une perte se voit comme telle.
    await ouvrir("Game Boy");
    await p.fill("#nom", " ");
    await bouton(p, "Enregistrer");
    await voir(p, "Donne-lui un nom.");
    await p.fill("#nom", "Game Boy");
    await p.fill("#frais", "trois");
    await p.fill("#paye", "");
    await bouton(p, "Enregistrer");
    await voir(p, "Écris ce que tu l'as payé, ou 0 s'il était donné.");
    await p.fill("#paye", "60");
    await bouton(p, "Enregistrer");
    await voir(p, "Les frais ne sont pas lisibles. Exemple : 3,50.");
    await p.fill("#frais", "3");
    await bouton(p, "Enregistrer");
    await p.locator(".gain.perte", { hasText: /^−13\s€$/ }).waitFor();
    await ouvrir("Game Boy");
    await p.fill("#venduLe", "");
    await bouton(p, "Enregistrer");
    await p.waitForFunction(() => window.__temoin.magasin.get("a3").venduLe === null); // une date effacée n'est pas une date vide
  });

  const trente = Object.fromEntries(Array.from({ length: 30 }, (_, i) => [`e${i}`, { nom: `Vase ${i}`, cat: "deco", statut: "vendu", vuLe: "2026-01-01", venduLe: `${new Date().getFullYear()}-01-01`, paye: 1, vendu: 5, canal: "Etsy", photo: "https://exemple.test/espion.png" }]));
  parcours("seuil des impôts : 2 000 € tout rond ne le dépassent pas, un euro de plus si, trente petites ventes aussi ; un dépôt-vente n'est pas une vente en ligne", { carnet: { ...trente, b3: { nom: "Miroir", cat: "deco", statut: "vendu", vuLe: "2026-01-02", venduLe: `${new Date().getFullYear()}-01-02`, paye: 10, vendu: 3000, canal: "Dépôt-vente" }, b1: { nom: "Commode", cat: "mobilier", statut: "vendu", vuLe: "2026-01-02", venduLe: `${new Date().getFullYear()}-01-02`, paye: 100, vendu: 2000, canal: "Vinted" }, b2: { nom: "Lampe", cat: "deco", statut: "vendu", vuLe: "2026-01-02", venduLe: `${new Date().getFullYear()}-01-02`, paye: 100, vendu: 2001, canal: "eBay" } } }, async (p) => {
    await aller(p, "carnet");
    const seuils = await p.locator(".seuil").allInnerTexts();
    const [vinted, ebay, etsy] = ["Vinted", "eBay", "Etsy"].map((site) => seuils.find((t) => t.includes(site)));
    assert.equal(seuils.length, 3);
    assert.doesNotMatch(vinted, /Seuil atteint/);
    assert.match(ebay, /Seuil atteint/);
    assert.match(etsy, /30 ventes, 150\s€\s+Seuil atteint/);
    assert.equal(await p.locator(".carnet img").count(), 0, "une photo ne se charge jamais depuis un autre site");
  });

  parcours("écriture refusée : on le dit, rien ne se perd", { carnet, refuserEcriture: "quota_exceeded" }, async (p) => {
    await aller(p, "carnet");
    await p.locator(".fiche-carnet").first().click();
    await bouton(p, "Enregistrer"); // rien n'a changé : rien à envoyer, donc rien à dire
    await p.locator("dialog").waitFor({ state: "detached" });
    await p.waitForTimeout(150);
    assert.equal(await p.locator("#message").textContent(), "");
    await bouton(p, "Je l'ai acheté");
    await p.fill("#paye", "20");
    await bouton(p, "Enregistrer");
    await voir(p, "Ton carnet est plein.");
    assert.equal(await p.locator(".carnet li").count(), 3);
    await p.locator(".avis", { hasText: "Supprime des objets" }).waitFor();
    assert.doesNotMatch(await texte(p, ".avis"), /réseau/, "ce n'est pas le réseau");
    await bouton(p, "Réessayer");
    await voir(p, "Toujours pas dans ton compte. C'est noté ici, rien n'est perdu.");
    await pannes(p, { refuserEcriture: null });
    await bouton(p, "Réessayer");
    await voir(p, "C'est dans ton compte.");
    assert.equal(await p.locator(".avis").isVisible(), false);
  });

  parcours("fichier refusé : on dit quoi faire ; annulé exprès, on ne dit rien", { carnet, refuserFichier: "host_unavailable" }, async (p) => {
    await aller(p, "carnet");
    const exporter = async () => {
      await p.evaluate(() => document.getElementById("message").replaceChildren()); // sur un petit écran, le message passe devant le bouton
      await bouton(p, "Exporter pour un tableur");
    };
    await exporter();
    await voir(p, "Impossible d'enregistrer un fichier ici. Ouvre la page dans un navigateur ou sur un ordinateur.");
    await pannes(p, { refuserFichier: "unavailable" });
    await exporter();
    await voir(p, "Le fichier n'a pas pu être enregistré.");
    await pannes(p, { refuserFichier: "declined" });
    await exporter();
    await p.waitForTimeout(150);
    assert.equal(await p.locator("#message").textContent(), "");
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

  parcours("le maximum d'une ancienne ligne suit la règle choisie aujourd'hui", { carnet: { n: { nom: "Lampe", cat: "deco", statut: "vu", vuLe: "2026-10-02", bas: 80, juste: 100, haut: 130, confiance: 80, achatMax: 50, net: 100 }, v: { nom: "Vase", cat: "deco", statut: "vu", vuLe: "2026-10-01", juste: 60, achatMax: 28 }, d: { nom: "Piano", cat: "musique", statut: "vu", vuLe: "2026-09-01", bas: 100, juste: 200, haut: 300, confiance: 80, achatMax: 0, net: 200 } } }, async (p) => {
    const details = () => p.locator(".fiche-carnet .nom small:first-of-type").allInnerTexts();
    await aller(p, "carnet");
    await voir(p, "Lampe");
    assert.deepEqual((await details()).map((t) => t.replace(/^.*?20\d\d/, "")), [", max 50\u00a0€", ", max 28\u00a0€", ""]);
    await aller(p, "reperes");
    await p.selectOption("#coef", "4");
    await aller(p, "carnet");
    await voir(p, "Lampe");
    assert.deepEqual((await details()).map((t) => t.replace(/^.*?20\d\d/, "")), [", max 25\u00a0€", ", max 28\u00a0€", ""], "notée avant que l'appli sache le refaire : le vieux maximum reste");
  });

  parcours("mes règles gardées s'affichent, et un changement fait avant leur arrivée n'est pas perdu", { reglages: { coef: 3, beneficeMin: 12, rechercheAuto: false }, reglagesMuets: true }, async (p) => {
    assert.deepEqual([await p.inputValue("#benefice"), await p.inputValue("#coef"), await p.isChecked("#auto")], ["5", "2", true]);
    await p.selectOption("#coef", "4");
    await pannes(p, { reglagesMuets: false });
    await p.waitForFunction(() => document.getElementById("benefice").value === "12");
    assert.deepEqual([await p.inputValue("#coef"), await p.isChecked("#auto")], ["4", false]);
    await p.waitForFunction(() => window.__temoin.reglages);
    assert.deepEqual(await p.evaluate(() => window.__temoin.reglages), { coef: 4, beneficeMin: 12, rechercheAuto: false });
  }, { ancre: "#reperes" });

  parcours("mes règles gardées arrivent pendant qu'on écrit : la saisie reste ; un montant illisible reprend l'ancien", { reglages: { coef: 3, beneficeMin: 12, rechercheAuto: true }, reglagesMuets: true }, async (p) => {
    await p.fill("#benefice", "8");
    await pannes(p, { reglagesMuets: false });
    await p.waitForFunction(() => document.getElementById("coef").value === "3");
    assert.equal(await p.inputValue("#benefice"), "8");
    await p.press("#benefice", "Tab");
    await p.waitForFunction(() => window.__temoin.reglages?.beneficeMin === 8);
    await p.fill("#benefice", "beaucoup");
    await p.press("#benefice", "Tab");
    assert.equal(await p.inputValue("#benefice"), "8");
  }, { ancre: "#reperes" });
});
