import { after, describe } from "node:test";
import assert from "node:assert/strict";
import { aller, annonces, appels, bouton, debordement, marche, objet, preparer, recherchesWeb, reconnu, texte, ventes, voir } from "./banc.mjs";

const { parcours, image, fermer } = await preparer();
after(fermer);

describe("analyser", { concurrency: 3 }, () => {
  parcours("une photo donne un premier prix, puis la boucle le vérifie et s'arrête", { reponses: [reconnu(objet()), { ...annonces, delai: 600 }, { ...ventes, delai: 600 }] }, async (p) => {
    await p.fill("#description", "couvercle ébréché");
    await p.setInputFiles("#photo-objet", image);
    await p.locator(".prix.geant").waitFor();
    assert.match(await texte(p, ".recherche"), /Je vérifie le prix sur le web/, "le premier prix s'affiche avant la fin des recherches");
    await voir(p, "Tous les contrôles passent, je m'arrête là.");
    assert.equal(await p.locator(".journal li").count(), 2);
    assert.match(await texte(p, ".journal"), /Modèle précis.*4 nouveaux prix[\s\S]*Ventes conclues.*3 nouveaux prix/);
    assert.equal(await p.locator(".controles .rate").count(), 0);
    await p.locator(".cote summary").click();
    await p.fill("#prix-demande", "10");
    assert.equal(await texte(p, ".verdict strong"), "Fonce");
    assert.equal(await p.locator(".cote details").evaluate((d) => d.open), true, "changer le prix demandé ne referme pas ce qu'on lit");
    await p.fill("#prix-demande", "500");
    assert.equal(await texte(p, ".verdict strong"), "Laisse");
    const prix = await texte(p, ".prix.geant");
    await p.selectOption("#etat-objet", "abime");
    assert.notEqual(await texte(p, ".prix.geant"), prix, "un objet abîmé vaut moins");
    const [vu] = await appels(p);
    assert.deepEqual([vu.images, vu.web], [1, false]);
    assert.match(vu.consigne, /couvercle ébréché/);
    await aller(p, "analyser");
    assert.equal(await p.inputValue("#description"), "", "l'objet suivant part d'une page blanche");
    await p.goBack();
    await p.locator(".prix.geant").waitFor();
    await p.fill("#prix-demande", "480");
    await p.reload(); // tout de suite : un téléphone peut fermer la page sans prévenir
    await p.locator(".prix.geant").waitFor();
    assert.equal(await p.inputValue("#prix-demande"), "480", "l'analyse est retrouvée telle quelle après un rechargement");
  });

  parcours("une table entière : objets triés, alerte visible, puis un objet de près", { reponses: [
    reconnu(objet({ nom: "Petit lot de verres", categorie: "vaisselle", fiche: null, estimation: { bas: 2, juste: 4, haut: 8 }, cadre: [10, 10, 100, 100] }), objet({ cadre: [500, 200, 630, 300] }), objet({ nom: "Statuette en ivoire", categorie: "art", fiche: null, estimation: { bas: 20, juste: 50, haut: 90 }, alerte: { niveau: "interdit", texte: "Vente d'ivoire interdite sans certificat." }, cadre: [200, 100, 300, 300] })),
    reconnu(objet({ nom: "Cocotte Le Creuset 24 cm volcanique" })), ventes,
  ] }, async (p) => {
    await p.setInputFiles("#photo-table", image);
    await voir(p, "3 objets repérés");
    assert.deepEqual(await p.locator(".reperes-table .nom > b").allInnerTexts(), ["Cocotte Le Creuset ronde 24 cm", "Statuette en ivoire", "Petit lot de verres"]);
    await voir(p, "Vente d'ivoire interdite sans certificat.");
    assert.equal(await p.locator(".reperage").count(), 3);
    assert.ok((await debordement(p)) <= 0);
    await p.locator(".reperes-table button").first().click();
    await voir(p, "Tous les contrôles passent, je m'arrête là.");
    await p.locator(".retour").click();
    await voir(p, "3 objets repérés");
    assert.equal(await texte(p, ".reperes-table .nom > b"), "Cocotte Le Creuset 24 cm volcanique", "la table suit ce qu'on a appris de près");
    await p.locator(".reperes-table button").first().click();
    const faits = await appels(p);
    assert.equal(faits.length, 3, "un objet déjà regardé ne relance rien");
    assert.ok(faits[1].octets[0] < faits[0].octets[0] / 2, `on zoome sur l'objet : ${faits[1].octets} octets pour ${faits[0].octets}`);
  });

  parcours("un objet interdit à la vente est refusé, même donné", { web: false, reponses: [reconnu(objet({ nom: "Statuette en ivoire", categorie: "art", fiche: null, alerte: { niveau: "interdit", texte: "Vente d'ivoire interdite sans certificat." } }))] }, async (p) => {
    await p.setInputFiles("#photo-objet", image);
    await voir(p, "Vente d'ivoire interdite sans certificat.");
    await p.fill("#prix-demande", "0");
    assert.match(await texte(p, ".verdict"), /^Laisse\s+La vente de cet objet est interdite\.$/);
  });

  parcours("une description écrite suffit, prix demandé compris", { reponses: [reconnu(objet()), ventes] }, async (p) => {
    await p.fill("#description", "Cocotte Le Creuset 24");
    await p.fill("#prix-vu", "0");
    await bouton(p, "Estimer");
    await p.locator(".prix.geant").waitFor();
    assert.equal(await texte(p, ".verdict strong"), "Prends-le");
    const [premier] = await appels(p);
    assert.equal(premier.images, 0);
    assert.match(premier.consigne, /Cocotte Le Creuset 24/);
  });

  parcours("un petit prix sûr ne déclenche pas de recherche, mais on peut la demander", { reponses: [reconnu(objet({ nom: "Verre à moutarde", categorie: "vaisselle", fiche: null, confiance: 95, estimation: { bas: 1, juste: 2, haut: 3 } })), marche([[2, "vendu", "Verre à moutarde"]])] }, async (p) => {
    await p.setInputFiles("#photo-galerie", image);
    await voir(p, "C'est un petit prix, je n'ai pas lancé de recherche.");
    assert.equal(await recherchesWeb(p), 0);
    await bouton(p, "Chercher les prix");
    await p.locator(".journal li").first().waitFor();
    assert.ok((await recherchesWeb(p)) >= 1);
  });

  parcours("préciser par écrit ou par une photo refait l'analyse avec tout ce qu'on sait", { reponses: [reconnu(objet({ confiance: 30, photo_utile: "le dessous" })), reconnu(objet({ confiance: 45 })), marche([]), marche([]), reconnu(objet()), ventes] }, async (p) => {
    await p.setInputFiles("#photo-objet", image);
    await voir(p, "La photo qui aiderait le plus : le dessous.");
    await bouton(p, "Écrire");
    await p.fill("#precision", "Marquée 24 dessous");
    await bouton(p, "Refaire l'analyse");
    await p.waitForFunction(() => window.__temoin.appels.length >= 3);
    assert.match((await appels(p))[1].consigne, /Marquée 24 dessous/);
    await p.locator("#photo-plus").waitFor({ state: "attached" });
    await p.setInputFiles("#photo-plus", image);
    await voir(p, "Tous les contrôles passent, je m'arrête là.");
    const derniers = (await appels(p)).filter((a) => a.images);
    assert.equal(derniers.at(-1).images, 2);
    assert.match(derniers.at(-1).consigne, /Marquée 24 dessous/);
  });

  parcours("l'annonce de vente s'écrit et se copie", { reponses: [reconnu(objet()), ventes, { text: JSON.stringify({ titre: "Cocotte Le Creuset 24 cm", description: "Belle cocotte.\n\nRemise à [ta ville].", mots_cles: ["creuset", "fonte"] }) }, { code: "rate_limited", retryable: true }] }, async (p) => {
    await p.setInputFiles("#photo-objet", image);
    await voir(p, "Tous les contrôles passent, je m'arrête là.");
    await p.fill("#complement", "couvercle inclus");
    await bouton(p, "Écrire l'annonce");
    await voir(p, "Belle cocotte.");
    assert.match((await appels(p)).at(-1).consigne, /couvercle inclus/);
    await p.locator(".copiable").nth(1).getByRole("button", { name: "Copier" }).click();
    await voir(p, "Description : copié.");
    assert.equal(await p.evaluate(() => navigator.clipboard.readText()), "Belle cocotte.\n\nRemise à [ta ville].");
    await p.evaluate(() => { navigator.clipboard.writeText = async () => { throw new Error("refusé"); }; });
    await p.locator(".copiable").nth(1).getByRole("button", { name: "Copier" }).click();
    await voir(p, "Copie refusée ici.");
    assert.equal(await p.evaluate(() => getSelection().toString()), "Belle cocotte.\n\nRemise à [ta ville].", "le texte est prêt à être copié à la main");
    await bouton(p, "Réécrire");
    await voir(p, "Trop de demandes d'un coup.");
    await voir(p, "Belle cocotte."); // l'annonce précédente reste là
  });
});
