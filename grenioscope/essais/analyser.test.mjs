import { after, describe } from "node:test";
import assert from "node:assert/strict";
import { aller, annonces, appels, bouton, debordement, marche, nomFiche, objet, preparer, recherchesWeb, reconnu, texte, ventes, voir } from "./banc.mjs";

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

  parcours("quand la cote et la photo se contredisent, les deux avis sont montrés et la confiance baisse", { web: false, reponses: [reconnu(objet({ estimation: { bas: 150, juste: 240, haut: 400 } })), reconnu(objet())] }, async (p) => {
    await p.setInputFiles("#photo-objet", image);
    await voir(p, "cote et première estimation");
    assert.match(await texte(p, ".cote"), /Mon avis à moi\s: 240\s€\. C'est loin de la cote/);
    const confiance = () => p.locator(".confiance meter").evaluate((m) => m.value);
    const conflit = await confiance();
    await aller(p, "analyser");
    await p.setInputFiles("#photo-objet", image);
    await voir(p, "cote et première estimation");
    assert.doesNotMatch(await texte(p, ".cote"), /loin de la cote/);
    assert.ok(await confiance() > conflit, `${await confiance()} et ${conflit}`);
  });

  parcours("un lot sans marque prouvée : piste, quantité, pays et prix écartés sont dits clairement", { reponses: [
    reconnu(objet({ nom: "Lot de 6 coupelles à tulipes", categorie: "vaisselle", marque: "", modele: "", piste: "Pyrex", taille: "9 cm", quantite: 6, fiche: null, confiance: 72, photo_utile: "le dessous d'une coupelle, pour lire la marque", estimation: { bas: 40, juste: 60, haut: 90 } })),
    marche([[15, "vendu"], [20, "vendu"], [70, "vendu"], [95, "vendu"], [120, "vendu"]]),
    { text: JSON.stringify({ comparables: [{ titre: "6 ramequins tulipes", prix: 100, devise: "USD", pays: "US", statut: "vendu", etat: "bon", ressemblance: 0.9, site: "ebay.com", url: "https://www.ebay.com/itm/9", date: "2026-10" }], a_ecarter: [1, 2], demande: "faible", precision: "", remarque: "", requetes: [], recherche: "faite" }), sources: [{ url: "https://www.ebay.com/itm/9" }] },
  ] }, async (p) => {
    await p.setInputFiles("#photo-objet", image);
    await voir(p, "Tous les contrôles passent, je m'arrête là.");
    const affiche = await texte(p, ".affiche");
    assert.match(affiche, /Peut-être Pyrex, à confirmer sur l'objet/);
    assert.match(affiche, /Prix pour les 6 pièces ensemble/);
    assert.match(await texte(p, ".journal"), /Ce qui change le prix.*1 nouveau prix, 2 écartés/);
    assert.match(await texte(p, ".doute"), /Pour affiner le prix[\s\S]*le dessous d'une coupelle, pour lire la marque\./);
    assert.match(await texte(p, ".preuves"), /États-Unis, affiché 100 USD, Bon état, oct\. 2026/);
    await p.getByText("2 prix écartés").click();
    assert.deepEqual(await p.locator(".preuves details .prix").allInnerTexts(), ["15\u00a0€", "20\u00a0€"]);
    assert.match(await texte(p, ".vendre"), /Peu demandé, compte plus d'un mois/);
    await p.getByRole("button", { name: "Écrire l'annonce" }).click();
    await p.waitForFunction(() => window.__temoin.appels.length === 4);
    assert.doesNotMatch((await appels(p)).at(-1).consigne, /Pyrex/, "une piste non prouvée ne devient pas une marque dans l'annonce");
  });

  parcours("l'étiquette du vendeur est lue : la décision arrive sans rien taper, et se corrige", { web: false, reponses: [reconnu(objet({ prix_affiche: 5 }))] }, async (p) => {
    await p.setInputFiles("#photo-objet", image);
    await p.locator(".prix.geant").waitFor();
    assert.equal(await p.inputValue("#prix-demande"), "5");
    assert.equal(await texte(p, ".verdict strong"), "Fonce");
    assert.match(await texte(p, ".champs"), /lu sur l'étiquette/);
    await p.fill("#prix-demande", "200");
    assert.equal(await texte(p, ".verdict strong"), "Laisse");
    assert.doesNotMatch(await texte(p, ".champs"), /étiquette/, "c'est maintenant le prix tapé par l'utilisateur");
  });

  parcours("plusieurs exemplaires : la cote donne le prix d'une pièce, l'appli celui du lot", { web: false, reponses: [reconnu(objet({ nom: "Lot de 5 boîtes Banania", categorie: "collection", quantite: 5, envoi: "petit", confiance: 90, fiche: nomFiche("boite-banania"), estimation: null }))] }, async (p) => {
    await p.setInputFiles("#photo-objet", image);
    await p.locator(".prix.geant").waitFor();
    const [, piece] = /prix juste (\d+)\s€ la pièce/.exec(await texte(p, ".cote"));
    const lot = Number((await texte(p, ".prix.geant")).replace(/\D/g, ""));
    assert.ok(Math.abs(lot - 5 * piece) <= 5, `${lot} € pour 5 pièces à ${piece} €`);
  });

  parcours("une table entière : objets triés, décision pour chacun, alerte visible, puis un objet de près", { reponses: [
    reconnu(objet({ nom: "Petit lot de verres", categorie: "vaisselle", fiche: null, estimation: { bas: 2, juste: 4, haut: 8 }, cadre: [10, 10, 100, 100] }), objet({ prix_affiche: 5, cadre: [500, 200, 630, 300] }), objet({ nom: "Lampe à pétrole", categorie: "deco", fiche: null, estimation: { bas: 18, juste: 30, haut: 45 }, cadre: [60, 180, 160, 300] }), objet({ nom: "Statuette en ivoire", categorie: "art", fiche: null, estimation: { bas: 20, juste: 50, haut: 90 }, alerte: { niveau: "interdit", texte: "Vente d'ivoire interdite sans certificat." }, cadre: [200, 100, 300, 300] })),
    reconnu(objet({ nom: "Cocotte Le Creuset 24 cm volcanique" })), ventes,
  ] }, async (p) => {
    await p.setInputFiles("#photo-table", image);
    await voir(p, "4 objets repérés");
    assert.deepEqual(await p.locator(".reperes-table .nom > b").allInnerTexts(), ["Cocotte Le Creuset ronde 24 cm", "Statuette en ivoire", "Lampe à pétrole", "Petit lot de verres"]);
    const lignes = await p.locator(".reperes-table .nom").allInnerTexts();
    assert.match(lignes[0], /Demandé 5\s€\s: fonce/);
    assert.match(lignes[1], /Vente d'ivoire interdite sans certificat\./);
    assert.match(lignes[2], /Paie \d+\s€ au plus/);
    assert.match(lignes[3], /À laisser/);
    for (const endroit of [".reperes-table", ".reperage"]) {
      const couleurs = await p.locator(`${endroit} .prix`).evaluateAll((prix) => prix.map((e) => ["vert", "orange", "rose", "jaune"].find((c) => e.classList.contains(c))));
      assert.deepEqual(couleurs, ["vert", "rose", "jaune", "rose"], "la couleur de l'étiquette dit la même chose que le conseil");
    }
    assert.equal(await p.locator(".reperage").count(), 4);
    assert.ok((await debordement(p)) <= 0);
    await p.locator(".reperes-table button").first().click();
    await voir(p, "Tous les contrôles passent, je m'arrête là.");
    assert.equal(await p.inputValue("#prix-demande"), "5", "le prix de l'étiquette suit l'objet");
    await p.locator(".retour").click();
    await voir(p, "4 objets repérés");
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

  parcours("un couteau de marque : gare aux copies, mais achetable, et jamais Vinted, qui le refuse", { web: false, reponses: [reconnu(objet({ nom: "Couteau Laguiole en corne", fiche: nomFiche("carafe-cristal"), envoi: "petit", refus: ["vinted"], alerte: { niveau: "copie", texte: "Souvent copié : cherche la signature sur la lame." } }))] }, async (p) => {
    await p.setInputFiles("#photo-objet", image);
    await voir(p, "Gare aux copies");
    assert.equal(await p.locator(".alertes .alerte").count(), 2, "l'alerte de la photo et celle de la cote, qui ne disent pas la même chose");
    assert.match(await texte(p, ".verdict"), /maximum/);
    assert.doesNotMatch((await p.locator(".vendre .canaux").allTextContents()).join(), /Vinted/);
    await voir(p, "Vinted n'accepte pas ce genre d'objet.");
    assert.match((await appels(p))[0].consigne, /vinted \(couteau tranchant/, "Claude connaît les règles de chaque site");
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

  parcours("préciser par écrit ou par une photo refait l'analyse avec tout ce qu'on sait", { reponses: [reconnu(objet({ confiance: 30, photo_utile: "le dessous" })), reconnu(objet({ confiance: 45 })), marche([]), marche([]), reconnu(objet({ prix_affiche: 15 })), ventes] }, async (p) => {
    await p.setInputFiles("#photo-objet", image);
    await voir(p, "La photo qui aiderait le plus : le dessous.");
    await bouton(p, "Écrire");
    await p.fill("#precision", "Marquée 24 dessous");
    assert.equal(await p.inputValue("#prix-demande"), "");
    await bouton(p, "Refaire l'analyse");
    await p.waitForFunction(() => window.__temoin.appels.length >= 3);
    assert.match((await appels(p))[1].consigne, /Marquée 24 dessous/);
    await p.locator("#photo-plus").waitFor({ state: "attached" });
    await p.setInputFiles("#photo-plus", image);
    await voir(p, "Tous les contrôles passent, je m'arrête là.");
    const derniers = (await appels(p)).filter((a) => a.images);
    assert.equal(derniers.at(-1).images, 2);
    assert.equal(await p.inputValue("#prix-demande"), "15", "la nouvelle photo montrait l'étiquette du vendeur");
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
