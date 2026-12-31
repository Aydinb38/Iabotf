import { after, describe } from "node:test";
import assert from "node:assert/strict";
import { aller, annonces, appels, bouton, debordement, fiche, marche, nomFiche, objet, ouvrirEcran, pannes, preparer, recherchesWeb, reconnu, texte, ventes, voir } from "./banc.mjs";

const { parcours, image, fermer } = await preparer();
after(fermer);

describe("analyser", { concurrency: 3 }, () => {
  parcours("une photo donne un premier prix, puis la boucle le vérifie et s'arrête", { reponses: [reconnu(objet()), { ...annonces, retenue: true }, ventes] }, async (p) => {
    await p.fill("#description", "couvercle ébréché");
    await p.setInputFiles("#photo-objet", image);
    await p.locator(".prix.geant").waitFor();
    assert.match(await texte(p, ".recherche"), /Je vérifie le prix sur le web/, "le premier prix s'affiche avant la fin des recherches");
    assert.match(await texte(p, ".confiance"), /je vérifie encore…/, "à côté du prix, on lit qu'il peut encore bouger");
    assert.match(await texte(p, ".verdict"), /Attends, je vérifie ce prix…$/, "et dans le verdict aussi : « Fonce » peut devenir « Laisse »");
    await p.fill("#prix-demande", "10");
    assert.match(await texte(p, ".verdict"), /^Bon signe\s+À 10\s€, il te restera/, "pas de feu vert avant la fin de la recherche");
    assert.equal(await p.locator(".affiche").getAttribute("data-couleur"), "jaune");
    await p.fill("#prix-demande", "0");
    assert.match(await texte(p, ".verdict"), /^Prends-le/, "donné : rien à perdre, même avant la fin");
    await p.fill("#prix-demande", "10");
    await p.getByText("Les autres sites").click();
    await pannes(p, { livrer: true });
    await voir(p, "Tous les contrôles passent, je m'arrête là.");
    assert.doesNotMatch(await texte(p, ".confiance"), /je vérifie encore/);
    assert.match(await texte(p, ".verdict"), /^Fonce[\s\S]*J'ai fini de chercher les prix\.$/);
    assert.equal(await p.locator(".affiche").getAttribute("data-couleur"), "vert");
    assert.equal(await p.locator(".vendre details").evaluate((d) => d.open), true, "la fin de la recherche ne referme pas ce qu'on lit");
    assert.equal(await p.locator(".journal li").count(), 2);
    assert.match(await texte(p, ".journal"), /Modèle précis.*4 nouveaux prix[\s\S]*Recherche de ventes conclues.*3 nouveaux prix/);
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
    await voir(p, "cote et mon avis");
    assert.match(await texte(p, ".cote"), /Mon avis à moi\s: 240\s€\. C'est loin de la cote/);
    const confiance = () => p.locator(".confiance meter").evaluate((m) => m.value);
    const conflit = await confiance();
    await aller(p, "analyser");
    await p.setInputFiles("#photo-objet", image);
    await voir(p, "cote et mon avis");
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
    assert.match(await texte(p, ".cote"), /il part d'habitude entre .* la pièce\./);
  });

  parcours("chaque montant dit pour quoi il vaut : la pièce, tout le lot, le poids, l'état", { web: false, reponses: [reconnu(objet({ nom: "Lot de 12 mangas", categorie: "livres", quantite: 12, envoi: "petit", confiance: 90, fiche: nomFiche("manga-unite"), estimation: { bas: 20, juste: 36, haut: 50 }, prix_affiche: 10 }))] }, async (p) => {
    await p.setInputFiles("#photo-objet", image);
    await p.locator(".prix.geant").waitFor();
    assert.match(await texte(p, ".cote"), /Mon avis à moi\s: 36\s€ pour les 12\./);
    assert.doesNotMatch(await texte(p, ".cote"), /en bon état/);
    assert.match(await texte(p, ".verdict"), /^Fonce\s+À 10\s€ pour les 12, il te restera/);
    await p.selectOption("#etat-objet", "abime");
    assert.match(await texte(p, ".cote"), /prix juste .* la pièce, en bon état\./);
    for (const [f, poids] of [[fiche((x) => x.auPoids && /100 g/.test(x.nom)), "100 g"], [fiche((x) => x.auPoids && !/100 g/.test(x.nom)), "un kilo"]]) {
      await aller(p, `fiche-${f.id}`);
      await p.locator(".affiche h1", { hasText: f.nom.slice(0, 12) }).waitFor();
      assert.match(await texte(p, ".legende-prix"), new RegExp(`pour ${poids}`));
      await p.getByLabel(`Prix demandé pour ${poids}`).fill(String(f.revente[2] * 3));
      assert.match(await texte(p, ".verdict"), new RegExp(`\\d\\s€ pour ${poids}\\.`));
      assert.match(await texte(p, ".cote"), new RegExp(`entre .* et .* pour ${poids}\\.`));
      await bouton(p, "Je l'achète");
      await p.getByLabel(`Prix payé pour ${poids}`).waitFor();
      await p.keyboard.press("Escape");
    }
  });

  const service = fiche((f) => f.pieces === 6 && !f.auPoids);
  parcours("un lot que la cote donne en entier : son prix n'est pas celui d'une pièce", { web: false, reponses: [reconnu(objet({ nom: service.nom, categorie: service.cat, quantite: 6, fiche: service.nom, estimation: null }))] }, async (p) => {
    await p.setInputFiles("#photo-objet", image);
    await p.locator(".prix.geant").waitFor();
    assert.match(await texte(p, ".cote"), /prix juste/);
    assert.doesNotMatch(await texte(p, ".cote"), /la pièce/);
  });

  parcours("tableau ou bijou de valeur : l'avis d'un professionnel passe avant le reste ; pas pour un petit prix, ni pour un autre objet cher", { web: false, reponses: [
    reconnu(objet({ nom: "Portrait à l'huile", categorie: "art", fiche: null, estimation: { bas: 1500, juste: 4000, haut: 9000 } })), reconnu(objet({ nom: "Bague fantaisie", categorie: "bijoux-montres", fiche: null, estimation: { bas: 5, juste: 9, haut: 15 } })),
    reconnu(objet({ nom: "Tondeuse autoportée", categorie: "outils", fiche: null, estimation: { bas: 300, juste: 500, haut: 800 } })),
  ] }, async (p) => {
    await p.setInputFiles("#photo-objet", image);
    await p.locator(".prix.geant").waitFor();
    assert.equal(await texte(p, ".verifier li"), "Avant de payer cher, demande l'avis d'un commissaire-priseur\u00a0: l'estimation est souvent gratuite.");
    for (const nom of ["Bague fantaisie", "Tondeuse autoportée"]) {
      await aller(p, "analyser");
      await p.setInputFiles("#photo-objet", image);
      await p.locator(".affiche h1", { hasText: nom }).waitFor();
      assert.doesNotMatch(await texte(p, ".verifier"), /commissaire-priseur/, nom);
    }
  });

  parcours("une table entière : objets triés, décision pour chacun, alerte visible, puis un objet de près", { reponses: [
    reconnu(objet({ nom: "Petit lot de verres", categorie: "vaisselle", fiche: null, estimation: { bas: 2, juste: 4, haut: 8 }, cadre: [10, 10, 100, 100] }), objet({ prix_affiche: 5, cadre: [500, 200, 630, 300] }), objet({ nom: "Lampe à pétrole", categorie: "deco", fiche: null, estimation: { bas: 18, juste: 30, haut: 45 }, cadre: [60, 180, 160, 300] }), objet({ nom: "Statuette en ivoire", categorie: "art", fiche: null, estimation: { bas: 20, juste: 50, haut: 90 }, alerte: { niveau: "interdit", texte: "Vente d'ivoire interdite sans certificat." }, cadre: [200, 100, 300, 300] })),
    reconnu(objet({ nom: "Cocotte Le Creuset 24 cm volcanique" })), ventes,
  ] }, async (p) => {
    await p.setInputFiles("#photo-table", image);
    await voir(p, "4 objets repérés");
    assert.deepEqual(await p.locator(".reperes-table .nom > b").allInnerTexts(), ["Cocotte Le Creuset ronde 24 cm", "Lampe à pétrole", "Petit lot de verres", "Statuette en ivoire"]);
    const lignes = await p.locator(".reperes-table .nom").allInnerTexts();
    assert.match(lignes[0], /Demandé 5\s€\s: fonce/);
    assert.match(lignes[1], /Paie \d+\s€ au plus/);
    assert.match(lignes[2], /À laisser/);
    assert.match(lignes[3], /Vente d'ivoire interdite sans certificat\./);
    assert.doesNotMatch(lignes[3], /€/, "pas de prix pour ce qu'on n'a pas le droit de vendre");
    const couleurs = await p.locator(".reperes-table .prix").evaluateAll((prix) => prix.map((e) => ["vert", "orange", "rose", "jaune"].find((c) => e.classList.contains(c))));
    assert.deepEqual(couleurs, ["vert", "jaune", "rose", "rose"], "la couleur de l'étiquette dit la même chose que le conseil");
    const fonds = (liste) => p.locator(liste).evaluateAll((l) => l.map((e) => getComputedStyle(e).backgroundColor));
    assert.deepEqual(await fonds(".reperage > b"), await fonds(".reperes-table .prix"), "sur la photo aussi, même sans la place d'écrire les prix");
    assert.equal(await p.locator(".reperage").count(), 4);
    assert.equal(await texte(p, ".reperes-table li:last-child .prix"), "Interdit");
    assert.ok((await debordement(p)) <= 0);
    await p.locator(".reperes-table button").first().dblclick();
    await voir(p, "Tous les contrôles passent, je m'arrête là.");
    const adresse = p.url();
    assert.equal(await p.inputValue("#prix-demande"), "5", "le prix de l'étiquette suit l'objet");
    await p.locator(".retour").click();
    await voir(p, "4 objets repérés");
    assert.equal(await texte(p, ".reperes-table .nom > b"), "Cocotte Le Creuset 24 cm volcanique", "la table suit ce qu'on a appris de près");
    await p.locator(".reperes-table button").first().click();
    await p.locator(".prix.geant").waitFor();
    assert.equal(p.url(), adresse, "la même analyse se rouvre");
    const faits = await appels(p);
    assert.equal(faits.length, 3, "un double appui ou un objet déjà regardé ne relance rien");
    assert.ok(faits[1].octets[0] < faits[0].octets[0] / 2, `on zoome sur l'objet : ${faits[1].octets} octets pour ${faits[0].octets}`);
  });

  parcours("sur la table aussi, pas de feu vert pendant qu'on vérifie le prix d'un objet", { reponses: [
    reconnu(objet({ prix_affiche: 5, cadre: [10, 10, 200, 200] })), reconnu(objet()), { ...ventes, retenue: true }, ventes,
  ] }, async (p) => {
    await p.setInputFiles("#photo-table", image);
    const conseil = p.locator(".conseil-court").first(), etiquette = p.locator(".reperes-table .prix").first();
    await conseil.waitFor();
    assert.match(await conseil.innerText(), /^Demandé 5\s€\s: fonce$/);
    await p.locator(".reperes-table button").first().click();
    await voir(p, "Je vérifie le prix sur le web…");
    await p.locator(".retour").click();
    assert.match(await conseil.innerText(), /^Demandé 5\s€\s: bon signe, je vérifie$/);
    assert.match(await etiquette.getAttribute("class"), /jaune/);
    await pannes(p, { livrer: true });
    await p.locator(".conseil-court", { hasText: "fonce" }).waitFor();
    assert.match(await etiquette.getAttribute("class"), /vert/);
  });

  parcours("la table donne le même conseil que l'objet vu de près : un lot, un objet mal reconnu, un sac copié donné", { web: false, reponses: [
    reconnu(objet({ nom: "Sac Vuitton Speedy", categorie: "vetements", fiche: null, alerte: { niveau: "copie", texte: "Marque très copiée." }, estimation: { bas: 200, juste: 300, haut: 420 }, cadre: [10, 10, 200, 200] }), objet({ nom: "Vase ancien", categorie: "deco", fiche: null, confiance: 50, prix_affiche: 5, estimation: { bas: 90, juste: 120, haut: 180 }, cadre: [300, 10, 500, 200] }), objet({ nom: "Lot de 6 verres", categorie: "vaisselle", fiche: null, quantite: 6, prix_affiche: 30, estimation: { bas: 60, juste: 80, haut: 100 }, cadre: [500, 200, 630, 300] })),
    reconnu(objet({ nom: "Sac Vuitton Speedy", categorie: "vetements", fiche: null, alerte: { niveau: "copie", texte: "Marque très copiée." }, estimation: { bas: 200, juste: 300, haut: 420 } })),
  ] }, async (p) => {
    await p.setInputFiles("#photo-table", image);
    await voir(p, "3 objets repérés");
    const conseils = () => p.locator(".conseil-court").allInnerTexts();
    const [sac, vase, verres] = await conseils();
    assert.match(sac, /^Paie \d+\s€ au plus, et seulement s'il est vrai$/);
    assert.equal(vase, "Demandé 5\u00a0€\u00a0: vérifie d'abord");
    assert.match(verres, /^Demandé 30\s€ pour les 6\s: /);
    assert.match(await texte(p, ".reperes-table li:nth-child(2)"), /de \d+ à \d+\s€, à vérifier/);
    await p.locator(".reperes-table button").first().click();
    await p.locator("#prix-demande").waitFor();
    await p.fill("#prix-demande", "0");
    assert.match(await texte(p, ".verdict"), /^Vérifie d'abord\s+S'il est vrai/);
    await p.locator(".retour").click();
    await voir(p, "3 objets repérés");
    assert.equal((await conseils())[0], "Donné\u00a0: seulement s'il est vrai");
  });

  const donne = fiche((f) => f.avis === "gratuit" && f.revente[1] >= 20);
  const eviter = fiche((f) => f.avis === "laisse" && f.revente[1] >= 5 && !f.alerte);
  parcours("sur la table, chaque conseil dit jusqu'où aller, et à quelle condition", { web: false, reponses: [reconnu(...[
    { nom: "Lot de 4 assiettes", categorie: "vaisselle", quantite: 4, estimation: { bas: 60, juste: 80, haut: 100 } },
    { nom: "Vase ancien", categorie: "deco", confiance: 50, estimation: { bas: 40, juste: 60, haut: 90 } },
    { nom: "Boîte sans marque", categorie: "divers", confiance: 35, estimation: { bas: 5, juste: 30, haut: 90 } },
    { nom: "Vieux meuble", categorie: donne.cat, fiche: donne.nom, estimation: null },
    { nom: "Vieil appareil", categorie: eviter.cat, fiche: eviter.nom, estimation: null },
  ].map((o, i) => objet({ fiche: null, cadre: [10 + 150 * i, 10, 130 + 150 * i, 90], ...o })))] }, async (p) => {
    await p.setInputFiles("#photo-table", image);
    await voir(p, "5 objets repérés");
    const conseils = Object.fromEntries(await p.locator(".reperes-table .nom").evaluateAll((l) => l.map((n) => [n.querySelector("b").textContent, n.querySelector(".conseil-court").textContent])));
    assert.match(conseils["Lot de 4 assiettes"], /^Paie \d+\s€ au plus pour les 4$/);
    assert.match(conseils["Vase ancien"], /^Paie \d+\s€ au plus, si c'est bien lui$/);
    assert.equal(conseils["Boîte sans marque"], "À laisser\u00a0: prix trop incertain");
    assert.equal(conseils["Vieux meuble"], "À prendre seulement s'il est donné");
    assert.equal(conseils["Vieil appareil"], "À laisser\u00a0: mauvais achat");
  });

  parcours("une table rouverte plus tard : sa photo n'est plus là, l'objet touché part directement en recherche de prix", { reponses: [reconnu(objet({ cadre: [500, 200, 630, 300] }), objet({ nom: "Lampe à pétrole", categorie: "deco", fiche: null, cadre: [60, 180, 160, 300] })), ventes] }, async (p) => {
    await p.setInputFiles("#photo-table", image);
    await voir(p, "2 objets repérés");
    await p.addInitScript(() => { window.__temoin.pannes.claudeMuet = true; });
    await p.reload();
    await voir(p, "2 objets repérés");
    assert.equal(await p.locator(".table-photo").count(), 0);
    await p.locator(".reperes-table button").first().click();
    await voir(p, "Attends, je vérifie ce prix…"); // dit dès maintenant, avant même que Claude réponde
    await pannes(p, { claudeMuet: false });
    await voir(p, "Tous les contrôles passent, je m'arrête là.");
    assert.deepEqual((await appels(p)).map((a) => [a.images, a.web]), [[0, true]], "sans photo, il n'y a rien à reconnaître de nouveau");
  });

  parcours("décrit par écrit, puis photographié : l'objet est revu avec la photo, qui le suit dans le carnet", { web: false, reponses: [reconnu(objet({ nom: "Cocotte en fonte", confiance: 45 })), reconnu(objet())] }, async (p) => {
    await p.fill("#description", "cocotte en fonte rouge");
    await bouton(p, "Estimer");
    await p.locator(".prix.geant").waitFor();
    assert.equal(await p.locator(".photo img").count(), 0);
    await p.setInputFiles("#photo-plus", image);
    await voir(p, "Cocotte Le Creuset ronde 24 cm");
    assert.equal(await p.locator(".photo img").count(), 1);
    const [, revu] = await appels(p);
    assert.equal(revu.images, 1);
    assert.match(revu.consigne, /cocotte en fonte rouge/, "ce qui a été écrit compte toujours");
    await bouton(p, "Garder");
    await p.waitForFunction(() => [...window.__temoin.magasin.values()][0]?.photo?.startsWith("data:image/jpeg"));
  });

  parcours("un objet interdit à la vente est refusé, même donné", { web: false, reponses: [reconnu(objet({ nom: "Statuette en ivoire", categorie: "art", fiche: null, estimation: { bas: 200, juste: 500, haut: 900 }, alerte: { niveau: "interdit", texte: "Vente d'ivoire interdite sans certificat." } }))] }, async (p) => {
    await p.setInputFiles("#photo-objet", image);
    await voir(p, "Vente d'ivoire interdite sans certificat.");
    assert.match(await texte(p, ".verdict"), /^Laisse\s+La vente de cet objet est interdite\.$/);
    assert.doesNotMatch(await texte(p, ".resultat"), /\d\s€|Je l'achète|Où le revendre|L'annonce de vente|Chercher les prix|commissaire-priseur|avant de payer/, "l'appli n'aide pas à vendre ce qui est interdit");
    assert.equal(await texte(p, ".verifier h2"), "Pour être sûr de ce que c'est");
    await aller(p, "cotes");
    await p.fill("#recherche", "ivoire");
    const ligne = p.locator(".fiches li", { hasText: "Vente interdite" }).first();
    assert.doesNotMatch(await ligne.innerText(), /€/);
    await ligne.locator("a").click();
    await voir(p, "La vente de cet objet est interdite.");
    const alerte = await texte(p, ".alertes"); // elle peut citer le montant de l'amende
    assert.doesNotMatch((await texte(p, ".resultat")).replace(alerte, ""), /\d\s€|Je l'achète|Où le revendre/);
    assert.match(await texte(p, ".cote summary"), /^D'où vient la règle\s: \d+ sources?$/, "les sources de la règle restent");
    await p.locator(".cote summary").click();
    for (const source of await p.locator(".cote details li").allInnerTexts()) assert.doesNotMatch(source, /\s:|€/, "sans les prix qu'elles citent");
    assert.equal(await p.locator("#prix-demande").isVisible(), false);
    assert.doesNotMatch(await texte(p, ".resultat"), /Les pièges|eBay|Leboncoin|Vinted/);
  });

  parcours("chaque fiche dit honnêtement d'où vient son prix", {}, async (p) => {
    for (const [critere, attendu] of [
      [(f) => f.fiab === "A" && f.sources.length > 2, /^Prix recoupés sur plusieurs sources\s: \d sources$/],
      [(f) => f.fiab === "B" && f.sources.length > 1, /^Prix recoupés en partie\s: \d sources$/],
      [(f) => f.sources.length === 1, /^Prix tiré d'une seule source$/],
    ]) {
      const { id } = fiche(critere);
      await ouvrirEcran(p, `fiche-${id}`);
      assert.match(await texte(p, ".cote summary"), attendu, id);
    }
    await ouvrirEcran(p, `fiche-${fiche((f) => !f.sources.length).id}`);
    assert.match(await texte(p, ".cote"), /Prix estimé, sans source à te montrer\./);
    assert.equal(await p.locator(".cote details").count(), 0, "rien à déplier");
  });

  parcours("un lot : le prix demandé est celui du tout, et on le dit", { web: false, reponses: [reconnu(objet({ nom: "Lot de 12 verres", categorie: "vaisselle", fiche: null, quantite: 12 })), reconnu(objet())] }, async (p) => {
    await p.setInputFiles("#photo-objet", image);
    await p.locator(".prix.geant").waitFor();
    await p.getByLabel("Prix demandé pour les 12").fill("24");
    await p.setInputFiles("#photo-plus", image);
    await p.getByLabel("Prix demandé", { exact: true }).waitFor();
  });

  parcours("le prix du neuf : il plafonne l'occasion quand il est crédible, sinon l'appli demande de vérifier", { reponses: [30, 4].flatMap((neuf) => [
    reconnu(objet({ nom: "Perceuse", categorie: "outils", fiche: null, ancien: false, estimation: { bas: 35, juste: 48, haut: 60 } })), marche([[60, "annonce"], [62, "annonce"], [58, "annonce"], [neuf, "neuf"]]), marche([]),
  ]) }, async (p) => {
    for (const [phrase, prix] of [[/On le trouve neuf à 30\s€\s: j'ai limité son prix d'occasion\./, 20], [/On le trouve neuf à 4\s€, bien moins que les annonces d'occasion\. Vérifie que c'est le même\./, 49]]) {
      await aller(p, "analyser");
      await p.setInputFiles("#photo-objet", image);
      await voir(p, "Plus rien de nouveau à trouver.");
      assert.match(await texte(p, ".affiche"), phrase);
      assert.ok(Math.abs(Number((await texte(p, ".prix.geant")).replace(/\D/g, "")) - prix) <= 2, await texte(p, ".prix.geant"));
      await p.locator(".preuves summary", { hasText: "1 prix du neuf, pour comparer" }).click();
      await p.locator(".preuves details li", { hasText: "neuf" }).waitFor();
    }
    await p.fill("#prix-demande", "5");
    assert.match(await texte(p, ".verdict"), /^Vérifie d'abord\s+On le trouve neuf à 4\s€\. Si c'est bien le même, laisse-le\. Sinon, il te restera environ \d+\s€\.\s+J'ai fini de chercher les prix\.$/);
    await p.fill("#prix-demande", "");
    assert.match(await texte(p, ".verdict"), /à ne pas dépasser, et seulement si ce n'est pas celui qu'on trouve neuf à 4\s€\./, "« 20 € maximum » pour ce qui se vend 4 € neuf : la phrase dit quoi vérifier");
  });

  parcours("trop peu sûr pour payer : l'appli le dit, au lieu d'annoncer un objet sans valeur", { web: false, reponses: [reconnu(objet({ confiance: 35, fiche: null, estimation: { bas: 5, juste: 30, haut: 90 } }))] }, async (p) => {
    await p.setInputFiles("#photo-objet", image);
    await p.locator(".prix.geant").waitFor();
    assert.match(await texte(p, ".verdict"), /^Laisse\s+Son prix est trop incertain pour payer\. Prends-le seulement s'il est donné\.$/);
  });

  parcours("rouvrir une fiche de la cote repart d'un objet neuf, au même prix que dans la liste", {}, async (p) => {
    await aller(p, "cotes");
    await p.fill("#recherche", "game boy");
    const ligne = p.locator(".fiches a").first();
    const annonce = await ligne.locator(".prix").innerText();
    await ligne.click();
    assert.equal(await texte(p, ".prix.geant"), annonce);
    await p.fill("#prix-demande", "33");
    await p.selectOption("#etat-objet", "abime");
    await aller(p, "reperes");
    await p.goBack();
    await p.locator("#prix-demande").waitFor();
    assert.equal(await p.inputValue("#prix-demande"), "33", "revenir en arrière ne perd rien");
    await p.locator(".retour").click();
    await p.locator(".fiches a").first().click();
    await p.locator("#prix-demande").waitFor();
    assert.deepEqual([await p.inputValue("#prix-demande"), await p.inputValue("#etat-objet"), await texte(p, ".prix.geant")], ["", "bon", annonce]);
    await aller(p, "cotes");
    await p.fill("#recherche", fiche((f) => (2 * f.revente[0]) % 1 !== 0).nom); // au centime près dans la cote, arrondi à l'écran
    assert.doesNotMatch(await texte(p, ".fiches a"), /,(?!50)\d\d/);
  });

  parcours("un couteau de marque : gare aux copies, mais achetable, et jamais Vinted, qui le refuse", { web: false, reponses: [reconnu(objet({ nom: "Couteau Laguiole en corne", fiche: nomFiche("carafe-cristal"), envoi: "petit", refus: ["vinted"], alerte: { niveau: "copie", texte: "Souvent copié : cherche la signature sur la lame." } }))] }, async (p) => {
    await p.setInputFiles("#photo-objet", image);
    await voir(p, "Gare aux copies");
    assert.equal(await p.locator(".alertes .alerte").count(), 2, "l'alerte de la photo et celle de la cote, qui ne disent pas la même chose");
    assert.match(await texte(p, ".verdict"), /maximum/);
    assert.doesNotMatch((await p.locator(".vendre .canaux").allTextContents()).join(), /Vinted/);
    await voir(p, "Vinted n'accepte pas ce genre d'objet.");
    assert.match((await appels(p))[0].consigne, /\n\s+vinted : couteau tranchant/, "Claude connaît les règles de chaque site");
  });

  parcours("bonne affaire sur une marque très copiée, ou sur un objet à contrôler : « Vérifie d'abord », pas « Fonce »", { web: false, reponses: [
    reconnu(objet({ nom: "Sac Vuitton Speedy", categorie: "vetements", fiche: null, prix_affiche: 5, alerte: { niveau: "copie", texte: "Marque très copiée." }, estimation: { bas: 200, juste: 300, haut: 420 } })),
    reconnu(objet({ nom: "Échelle", categorie: "outils", fiche: fiche((f) => f.avis === "verifie" && !f.alerte && f.revente[1] >= 40).nom, estimation: null, prix_affiche: 1 })),
  ] }, async (p) => {
    await p.setInputFiles("#photo-objet", image);
    await p.locator(".prix.geant").waitFor();
    assert.match(await texte(p, ".verdict"), /^Vérifie d'abord\s+S'il est vrai, il te restera environ \d+\s€\. À ce prix, c'est souvent une copie\.$/);
    assert.equal(await p.locator(".affiche").getAttribute("data-couleur"), "orange");
    await p.fill("#prix-demande", "");
    assert.match(await texte(p, ".verdict"), /maximum\s+C'est ton prix d'achat à ne pas dépasser, et seulement s'il est vrai\./);
    await p.fill("#prix-demande", "80");
    assert.match(await texte(p, ".verdict"), /^Vérifie d'abord\s[\s\S]*Cet objet est souvent copié\.$/, "80 € n'a rien d'un prix de copie : on n'accuse pas le prix");
    await p.fill("#prix-demande", "150");
    assert.match(await texte(p, ".verdict"), /^Négocie\s[\s\S]*et seulement s'il est vrai/);
    await aller(p, "analyser");
    assert.ok(await p.locator(".vus .prix.orange").count(), "la petite étiquette dit la même chose");
    await p.setInputFiles("#photo-objet", image);
    await p.locator(".prix.geant").waitFor();
    assert.match(await texte(p, ".verdict"), /^Vérifie d'abord\s+Si tout est bon, il te restera environ \d+\s€\. Commence par «\sÀ vérifier avant de payer\s»\.$/);
    const copie = fiche((f) => f.alerte?.niveau === "copie" && !f.avis && f.achat[0] >= 2 && f.achat[0] * 5 <= f.revente[1]);
    await aller(p, `fiche-${copie.id}`);
    await p.fill("#prix-demande", String(copie.achat[0]));
    assert.match(await texte(p, ".verdict"), /^Vérifie d'abord\s[\s\S]*Cet objet est souvent copié\.$/, "c'est son prix habituel : on n'accuse pas le prix");
    await p.fill("#prix-demande", String(copie.achat[0] / 2));
    assert.match(await texte(p, ".verdict"), /À ce prix, c'est souvent une copie\.$/);
  });

  parcours("une précision fait rater un contrôle : la conclusion d'avant ne dit pas le contraire", { reponses: [
    reconnu(objet({ fiche: null, estimation: { bas: 45, juste: 60, haut: 80 } })), marche([[130, "vendu"], [140, "vendu"], [150, "vendu"]]),
    reconnu(objet({ fiche: null, estimation: { bas: 25, juste: 35, haut: 50 } })), { ...ventes, delai: 20000 },
  ] }, async (p) => {
    await p.setInputFiles("#photo-objet", image);
    await voir(p, "Tous les contrôles passent, je m'arrête là.");
    await bouton(p, "Écrire");
    await p.fill("#precision", "il est un peu rayé");
    await bouton(p, "Refaire l'analyse");
    await voir(p, "Je vérifie le prix sur le web…");
    await bouton(p, "Arrêter");
    await p.locator(".controles .rate", { hasText: "Loin de notre repère" }).waitFor();
    assert.doesNotMatch(await texte(p, ".recherche"), /Tous les contrôles passent|se confirment/);
  });

  parcours("objet mal reconnu : le verdict le dit, même quand les prix se confirment", { reponses: [reconnu(objet({ confiance: 50 })), ventes] }, async (p) => {
    await p.setInputFiles("#photo-objet", image);
    await voir(p, "Les prix se confirment, mais je ne suis pas sûr de l'objet.");
    assert.match(await texte(p, ".doute"), /^Je ne suis pas sûr de l'objet/);
    await p.fill("#prix-demande", "5");
    assert.match(await texte(p, ".verdict"), /^Vérifie d'abord\s+Je ne suis pas sûr de l'objet\. Si c'est bien ça, il te restera environ \d+\s€\.\s/);
    assert.equal(await p.locator(".affiche").getAttribute("data-couleur"), "orange");
    await p.fill("#prix-demande", "");
    assert.match(await texte(p, ".verdict"), /ne pas dépasser, et seulement si c'est bien lui\./);
  });

  parcours("ce que la cote déconseille : l'appli le dit, au lieu de pousser à l'achat", { web: false, reponses: [reconnu(objet({ nom: "Piano droit", categorie: "musique", fiche: nomFiche("piano-droit-ancien"), envoi: "surplace", estimation: null })), reconnu(objet({ nom: "Vieux buffet", categorie: "mobilier", fiche: fiche((f) => f.avis === "gratuit" && f.revente[1] >= 20).nom, envoi: "surplace", estimation: null }))] }, async (p) => {
    await p.setInputFiles("#photo-objet", image);
    await p.locator(".prix.geant").waitFor();
    await p.fill("#prix-demande", "0");
    assert.match(await texte(p, ".verdict"), /^Laisse\s+D'habitude un mauvais achat, même donné\s: lis les pièges\.$/);
    await aller(p, "analyser");
    await p.setInputFiles("#photo-objet", image);
    await p.locator(".prix.geant").waitFor();
    assert.match(await texte(p, ".verdict"), /^Laisse\s+Ça ne vaut le coup que si c'est donné\s: lis les pièges\.$/);
    await p.fill("#prix-demande", "0");
    assert.equal(await texte(p, ".verdict strong"), "Prends-le");
  });

  parcours("sans prix de revente, le prix demandé n'est pas jugé, et l'appli le dit", { web: false, reponses: [reconnu(objet({ fiche: null, estimation: null, prix_affiche: 10 }))] }, async (p) => {
    await p.setInputFiles("#photo-objet", image);
    await voir(p, "Pas assez d'indices pour donner un prix");
    assert.equal(await p.inputValue("#prix-demande"), "10");
    assert.match(await texte(p, ".verdict"), /Je ne peux pas encore dire si 10\s€ est un bon prix\./);
  });

  const vases = (n) => Array.from({ length: n }, (_, i) => objet({ nom: `Vase ${i + 1}`, fiche: null, cadre: [10 + 70 * i, 10, 70 + 70 * i, 90] }));
  parcours("une table très remplie, ou une réponse coupée : l'appli dit qu'il peut manquer des objets", { reponses: [reconnu(...vases(2)), { text: reconnu(...vases(3)).text.slice(0, -60) }, reconnu(...vases(12))] }, async (p) => {
    const peutManquer = p.getByText("Il y a peut-être d'autres objets. Pour les voir, photographie la table en plusieurs fois.");
    await p.setInputFiles("#photo-table", image);
    await voir(p, "2 objets repérés");
    assert.equal(await peutManquer.count(), 0);
    await aller(p, "analyser");
    await p.setInputFiles("#photo-table", image);
    await voir(p, "2 objets repérés");
    await peutManquer.waitFor();
    await aller(p, "analyser");
    await p.setInputFiles("#photo-table", image);
    await voir(p, "12 objets repérés");
    await peutManquer.waitFor();
    // Un objet dont le prix baisse ne change ni de numéro ni de place : on le retrouve où on l'a laissé.
    await p.locator(".reperes-table button").first().click();
    await p.locator(".prix.geant").waitFor();
    await p.selectOption("#etat-objet", "abime");
    await p.locator(".retour").click();
    assert.equal(await texte(p, ".reperes-table .nom > b"), "Vase 1");
  });

  parcours("où vendre : seulement les sites conseillés pour cet objet, les autres sont repliés ; gros montant, l'impôt est signalé", { web: false, reponses: [reconnu(objet({ fiche: null, estimation: { bas: 4000, juste: 6000, haut: 9000 } }))] }, async (p) => {
    await aller(p, "fiche-cocotte-le-creuset");
    await p.locator(".vendre").waitFor();
    const conseilles = await p.evaluate(async () => (await (await fetch("data/cote.json")).json()).find((f) => f.id === "cocotte-le-creuset").canaux.length);
    assert.ok(await p.locator(".vendre > .canaux > li").count() <= conseilles);
    await p.getByText("Les autres sites").click();
    assert.ok(await p.locator(".vendre details li").count() > 0);
    assert.equal(await p.getByText("il peut être taxé").count(), 0);
    await aller(p, "analyser");
    await p.setInputFiles("#photo-objet", image);
    await voir(p, "Vendu plus de 5 000 €, il peut être taxé.");
  });

  parcours("pas de recherche automatique : on ne dit pas que c'est un petit prix quand ce n'en est pas un", { reglages: { coef: 2, beneficeMin: 5, rechercheAuto: false }, reponses: [reconnu(objet())] }, async (p) => {
    await p.waitForFunction(() => window.__temoin.reglagesLus);
    await p.setInputFiles("#photo-objet", image);
    await voir(p, "Je n'ai pas encore cherché de prix sur le web.");
    assert.equal(await recherchesWeb(p), 0);
  });

  const RIEN = { text: '{"objets": []}' };
  parcours("rien reconnu dans le texte : on le retrouve pour le compléter, avec le prix ; trop court, l'appli le demande", { web: false, reponses: [RIEN, RIEN, RIEN, reconnu(objet({ fiche: null }))] }, async (p) => {
    await p.fill("#description", "un");
    await bouton(p, "Estimer");
    await voir(p, "Écris au moins ce que c'est.");
    await p.fill("#description", "un truc trouvé chez ma grand-mère");
    await p.fill("#prix-vu", "12,50");
    await bouton(p, "Estimer");
    await voir(p, "Je ne vois pas de quel objet tu parles");
    for (const revenir of [() => p.getByRole("link", { name: "Modifier mon texte" }).click(), () => p.locator(".retour").click(), () => p.goBack()]) {
      await revenir();
      await p.locator("#description").waitFor();
      assert.deepEqual([await p.inputValue("#description"), await p.inputValue("#prix-vu")], ["un truc trouvé chez ma grand-mère", "12,50"]);
      assert.equal(await p.locator(".vus").isVisible(), false, "rien n'a été vu : rien à revoir");
      if (revenir.toString().includes("goBack")) break;
      await bouton(p, "Estimer");
      await voir(p, "Je ne vois pas de quel objet tu parles");
    }
    await p.fill("#description", "Cocotte en fonte rouge");
    await bouton(p, "Estimer");
    await p.locator(".prix.geant").waitFor();
    assert.equal(await p.inputValue("#prix-demande"), "12,50");
    assert.match((await p.locator(".vendre p").allInnerTexts())[0], /^[A-ZÀ-Ÿ]/, "la phrase commence par une majuscule, même sans demande connue");
  });

  parcours("rien reconnu, mais on est déjà passé à l'objet suivant : ce qu'on y écrit reste", { web: false, reponses: [{ ...RIEN, retenue: true }] }, async (p) => {
    await p.fill("#description", "un truc trouvé chez ma grand-mère");
    await bouton(p, "Estimer");
    await voir(p, "Je réfléchis…");
    await aller(p, "analyser");
    await p.fill("#description", "vase bleu");
    await pannes(p, { livrer: true });
    await p.waitForFunction(() => window.__temoin.appels[0].fini);
    await p.waitForTimeout(100);
    await aller(p, "cotes");
    await aller(p, "analyser");
    assert.equal(await p.inputValue("#description"), "vase bleu");
  });

  parcours("rien reconnu sur la photo : on peut la renvoyer avec le même texte, et la place est libre pour l'objet suivant", { web: false, reponses: [RIEN] }, async (p) => {
    await p.fill("#description", "un truc trouvé chez ma grand-mère");
    await p.setInputFiles("#photo-objet", image);
    await voir(p, "Je ne vois pas d'objet à vendre");
    await aller(p, "analyser");
    assert.equal(await p.inputValue("#description"), "");
    await p.goBack();
    await bouton(p, "Réessayer");
    await p.waitForFunction(() => window.__temoin.appels.length === 2);
    assert.match((await appels(p))[1].consigne, /un truc trouvé chez ma grand-mère/);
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
    assert.match(await texte(p, ".verdict"), /^Laisse\s+Il se revend trop peu pour que ça vaille le coup\.$/);
    assert.equal(await recherchesWeb(p), 0);
    await bouton(p, "Chercher les prix");
    await p.locator(".journal li").first().waitFor();
    assert.ok((await recherchesWeb(p)) >= 1);
  });

  parcours("une relance qui ne trouve rien le dit ; ce que la recherche apprend s'affiche, et une page introuvable compte moins", { reponses: [
    reconnu(objet()), { ...marche([[62, "vendu"], [70, "vendu"], [58, "vendu"], [64, "vendu"]], { precision: "Version des années 1990.", remarque: "Des copies circulent." }), sources: [62, 70, 58].map((prix, i) => ({ url: `https://www.ebay.fr/itm/${i}-${prix}` })) }, marche([]), marche([]), marche([]),
  ] }, async (p) => {
    await p.setInputFiles("#photo-objet", image);
    await voir(p, "Tous les contrôles passent, je m'arrête là.");
    assert.match(await texte(p, ".recherche"), /À savoir\s: Version des années 1990\.[\s\S]*Attention\s: Des copies circulent\./);
    assert.equal(await p.locator(".preuves li", { hasText: "Page non retrouvée, compte pour moitié" }).count(), 1);
    const prix = await texte(p, ".prix.geant");
    await bouton(p, "Relancer la recherche");
    await voir(p, "Rien de nouveau : le prix ne change pas.");
    assert.equal(await texte(p, ".prix.geant"), prix);
  });

  const lente = fiche((f) => f.demande === "faible" && f.delai >= 60 && (f.pieces ?? 1) === 1 && f.revente[1] >= 30 && !f.alerte && !f.avis);
  parcours("la demande du moment passe avant celle de la cote, et son délai avec", { reponses: [reconnu(objet({ nom: lente.nom, categorie: lente.cat, fiche: lente.nom, estimation: null })), { ...marche([[60, "vendu"], [62, "vendu"], [58, "vendu"]]), retenue: true }] }, async (p) => {
    await p.setInputFiles("#photo-objet", image);
    await p.locator(".prix.geant").waitFor();
    assert.match(await texte(p, ".vendre"), new RegExp(`Peu demandé, compte ${Math.round(lente.delai / 30)} mois,`));
    await pannes(p, { livrer: true });
    await voir(p, "Très demandé");
    assert.match(await texte(p, ".vendre"), /Très demandé, part souvent en moins d'une semaine,/);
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

  parcours("l'annonce s'écrit pour un site d'annonces, pas pour le commissaire-priseur conseillé en premier", { web: false, reponses: [
    reconnu(objet({ nom: "Tableau", categorie: "art", fiche: fiche((f) => f.canaux[0] === "encheres" && !f.alerte && !f.avis && f.revente[1] >= 150).nom, estimation: null })),
    { text: JSON.stringify({ titre: "Tableau", description: "Beau tableau.", mots_cles: [] }) },
  ] }, async (p) => {
    await p.setInputFiles("#photo-objet", image);
    await p.locator(".prix.geant").waitFor();
    assert.match(await p.locator(".vendre .canaux li").first().innerText(), /Commissaire-priseur/);
    await bouton(p, "Écrire l'annonce");
    await voir(p, "Beau tableau.");
    const { consigne } = (await appels(p)).at(-1);
    assert.doesNotMatch(consigne, /Commissaire-priseur|Dépôt-vente|momox/i);
    assert.match(consigne, /^Rédige l'annonce de revente d'un particulier pour \S/);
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
