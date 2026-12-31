// Le réseau d'un vide-grenier : lent, coupé, ou de retour plus tard. Rien de ce qui est noté ne doit se perdre.
import { after, describe } from "node:test";
import assert from "node:assert/strict";
import { aller, appels, autreOnglet, bouton, carnet, nomFiche, objet, pannes, preparer, reconnu, texte, ventes, voir } from "./banc.mjs";

const { parcours, image, fermer } = await preparer();
after(fermer);

const lignes = (p) => p.evaluate(() => [...window.__temoin.magasin.values()]);
async function analyser(p, nom) {
  await p.setInputFiles("#photo-objet", image);
  if (nom) await p.locator(".affiche h1", { hasText: nom }).waitFor();
  await p.locator(".prix.geant").waitFor();
}
async function acheter(p, prix) {
  await bouton(p, "Je l'achète");
  await p.fill("#prix-paye", prix);
  await bouton(p, "Ajouter au stock");
}
const ICI = "Noté sur cet appareil, pas encore dans ton compte.";

describe("réseau faible", { concurrency: 3 }, () => {
  parcours("page fermée pendant la recherche : l'objet, son prix et les prix déjà trouvés reviennent, et on peut relancer", { reponses: [reconnu(objet()), { ...ventes, delai: 20000 }, ventes, { ...ventes, delai: 20000 }] }, async (p) => {
    await analyser(p);
    await voir(p, "Je vérifie le prix sur le web…");
    const prix = await texte(p, ".prix.geant");
    await p.reload();
    await voir(p, "La recherche a été coupée. Tu peux la relancer.");
    assert.equal(await texte(p, ".prix.geant"), prix);
    await p.locator(".miniature").waitFor(); // la photo elle-même est perdue, sa vignette non
    assert.doesNotMatch(await texte(p, ".recherche"), /petit prix/);
    await bouton(p, /Chercher les prix|Relancer la recherche/);
    await voir(p, "Tous les contrôles passent, je m'arrête là.");
    await bouton(p, "Relancer la recherche");
    await voir(p, "Je vérifie le prix sur le web…");
    await p.reload();
    await voir(p, "La recherche a été coupée. Tu peux la relancer.");
    assert.equal(await p.locator(".preuves .liste li").count(), 3);
  });

  parcours("la cote traîne : l'analyse part quand même, et les analyses d'avant ne sont pas effacées", { web: false, reponses: [reconnu(objet({ nom: "Vase", fiche: null })), reconnu(objet())] }, async (p) => {
    await analyser(p);
    let arriver;
    const attente = new Promise((ok) => { arriver = ok; });
    await p.route("**/data/cote.json", async (r) => { await attente; await r.continue(); });
    await aller(p, "analyser");
    await p.reload();
    await p.setInputFiles("#photo-objet", image);
    await voir(p, "Je regarde la photo…").catch(() => {});
    await p.clock.fastForward(6000);
    await p.locator(".prix.geant").waitFor();
    await p.reload(); // la cote n'est toujours pas là
    await voir(p, "Je retrouve ton analyse…");
    await p.clock.fastForward(6000);
    await p.locator(".prix.geant").waitFor(); // on n'attend pas plus longtemps
    arriver();
    await aller(p, "analyser");
    await p.locator(".vus li").nth(1).waitFor();
    assert.deepEqual(await p.locator(".vus b").allInnerTexts(), ["Cocotte Le Creuset ronde 24 cm", "Vase"]);
  }, { horloge: true });

  parcours("l'appli est mise à jour pendant que la cote arrive : les analyses d'avant suivent", { chaud: {}, web: false, reponses: [reconnu(objet())] }, async (p) => {
    await analyser(p);
    await p.waitForFunction(() => localStorage.getItem("grenioscope.vus"));
    await p.route("**/data/cote.json", () => {}); // elle n'arrivera pas
    await p.reload();
    await voir(p, "Je retrouve ton analyse…");
    assert.equal(await p.evaluate(() => window.__temoin.copier().vus[0].objet.nom), "Cocotte Le Creuset ronde 24 cm");
  });

  parcours("« Arrêter » pendant la connexion : aucun appel ne part ; « Réessayer » reprend, même avant la réponse", { claudeMuet: true, web: false, reponses: [reconnu(objet())] }, async (p) => {
    await p.setInputFiles("#photo-objet", image);
    await voir(p, "Connexion à Claude…");
    await bouton(p, "Arrêter");
    await voir(p, "Analyse arrêtée");
    await pannes(p, { claudeMuet: false });
    await p.waitForTimeout(200);
    assert.equal((await appels(p)).length, 0);
    await p.reload();
    await p.setInputFiles("#photo-objet", image);
    await bouton(p, "Arrêter");
    await bouton(p, "Réessayer");
    await voir(p, "Connexion à Claude…");
    await pannes(p, { claudeMuet: false });
    await p.locator(".prix.geant").waitFor();
    assert.equal((await appels(p)).length, 1);
  });

  parcours("oublier une analyse en cours l'arrête, et « Annuler » la fait revenir", { reponses: [reconnu(objet()), { ...ventes, retenue: true }, ventes] }, async (p) => {
    await analyser(p);
    await aller(p, "analyser");
    await bouton(p, /^Oublier/);
    await voir(p, "Analyse oubliée.");
    assert.equal(await p.locator(".vus").isVisible(), false);
    await bouton(p, "Annuler");
    await p.locator(".vus li a").click();
    await voir(p, "Recherche arrêtée.");
    await p.locator(".prix.geant").waitFor();
    assert.deepEqual((await appels(p)).map((a) => a.arrete), [false, true], "aucune recherche ne continue en cachette");
  });

  parcours("deux appuis sur « Garder », puis un achat pendant que ça s'écrit : une seule ligne, avec le prix payé et la photo", { web: false, ecritureDelai: 900, reponses: [reconnu(objet())] }, async (p) => {
    await analyser(p);
    await p.getByRole("button", { name: "Garder" }).dblclick();
    await acheter(p, "15");
    await voir(p, "Dans ton carnet : en stock");
    await p.waitForFunction(() => [...window.__temoin.magasin.values()][0]?.paye);
    assert.deepEqual((await lignes(p)).map((o) => [o.statut, o.paye, o.photo.slice(0, 23)]), [["achete", 15, "data:image/jpeg;base64,"]]);
    assert.match(p.url(), /#vu-/, "le second appui n'ouvre pas autre chose");
  });

  parcours("le réseau ne répond plus : c'est noté ici, on le dit, et tout part à son retour", { web: false, reponses: [reconnu(objet())] }, async (p) => {
    await analyser(p);
    await pannes(p, { muet: true });
    await acheter(p, "15");
    await voir(p, "Dans ton carnet : en stock");
    await p.clock.fastForward(5000);
    await voir(p, ICI);
    await aller(p, "carnet");
    await p.locator(".carnet li", { hasText: "pas encore dans ton compte" }).waitFor();
    await voir(p, "Un changement n'est pas encore dans ton compte.");
    assert.equal((await lignes(p)).length, 0);
    await bouton(p, "Réessayer");
    await voir(p, "J'essaie…");
    await p.clock.fastForward(5000);
    await voir(p, "Toujours pas dans ton compte. C'est noté ici, rien n'est perdu.");
    await pannes(p, { muet: false });
    await p.waitForFunction(() => window.__temoin.magasin.size === 1);
    await p.locator(".carnet li", { hasText: "pas encore dans ton compte" }).waitFor({ state: "detached" });
    assert.equal((await lignes(p))[0].paye, 15);
  }, { horloge: true });

  parcours("page fermée avant la réponse du compte : l'achat part à la visite suivante", { web: false, reponses: [reconnu(objet())] }, async (p) => {
    await analyser(p);
    await pannes(p, { muet: true });
    await acheter(p, "15");
    await voir(p, "Dans ton carnet : en stock");
    await p.reload();
    await p.waitForFunction(() => [...window.__temoin.magasin.values()][0]?.paye === 15);
    await voir(p, "Dans ton carnet : en stock");
  });

  parcours("carnet en retard : un objet déjà vendu n'est ni proposé à l'achat, ni effacé", { web: false, carnetDelai: 700, reponses: [reconnu(objet())] }, async (p) => {
    await analyser(p);
    await acheter(p, "12");
    await p.waitForFunction(() => window.__temoin.magasin.size === 1);
    await p.evaluate(() => { const [id] = window.__temoin.magasin.keys(); window.__temoin.ailleurs(id, { statut: "vendu", vendu: 90 }); });
    await p.reload();
    await p.locator(".prix.geant").waitFor();
    assert.equal(await p.getByRole("button", { name: /Je l'achète|Garder/ }).count(), 0);
    await voir(p, "Dans ton carnet");
    await voir(p, "Dans ton carnet : revendu");
    await p.selectOption("#etat-objet", "abime");
    await p.waitForTimeout(200);
    const [{ statut, paye, vendu, etat }] = await lignes(p);
    assert.deepEqual([statut, paye, vendu, etat], ["vendu", 12, 90, "bon"], "une vente passée ne bouge plus");
    await p.addInitScript(() => { window.__temoin.pannes.muet = true; });
    await p.reload(); // cette fois, la liste n'arrive pas du tout
    await voir(p, "Dans ton carnet : revendu");
  });

  parcours("vieille copie du carnet : une simple note n'efface pas une vente faite ailleurs", { copie: { a2: carnet.a2 }, carnet: { a2: { ...carnet.a2, statut: "vendu", vendu: 210 } }, muet: true }, async (p) => {
    await aller(p, "carnet");
    await p.locator(".fiche-carnet", { hasText: "Jieldé" }).click();
    await p.fill("#notes", "Ampoule à changer");
    await bouton(p, "Enregistrer");
    await pannes(p, { muet: false });
    await p.waitForFunction(() => window.__temoin.magasin.get("a2").notes);
    const [{ statut, vendu, notes }] = await lignes(p);
    assert.deepEqual([statut, vendu, notes], ["vendu", 210, "Ampoule à changer"]);
  });

  parcours("le compte ne répond pas : le carnet montre sa dernière copie et prévient qu'elle date", { muet: true, copie: carnet, carnet }, async (p) => {
    await aller(p, "carnet");
    await voir(p, "Lampe d'atelier Jieldé");
    assert.equal(await p.getByText("ce que tu vois peut dater").count(), 0, "pas d'inquiétude tout de suite");
    await p.clock.fastForward(10_000);
    await voir(p, "Connexion difficile : ce que tu vois peut dater un peu.");
    await pannes(p, { muet: false });
    await bouton(p, "Je l'ai acheté");
    await p.fill("#paye", "20");
    await bouton(p, "Enregistrer");
    await p.getByText("ce que tu vois peut dater").waitFor({ state: "detached" });
  }, { horloge: true });

  parcours("acheté sur un autre appareil pendant qu'on tape le prix ici : le premier achat reste", { web: false, reponses: [reconnu(objet())] }, async (p) => {
    await analyser(p);
    const enNote = await p.evaluate(() => { [...document.querySelectorAll(".actions button")].find((b) => b.textContent === "Garder").click(); return document.querySelector(".actions button:disabled")?.textContent; });
    assert.equal(enNote, "Je note…", "un second appui ne compte pas");
    await p.waitForFunction(() => window.__temoin.magasin.size === 1);
    await bouton(p, "Je l'achète");
    await p.fill("#prix-paye", "15");
    await p.evaluate(() => { const [id] = window.__temoin.magasin.keys(); window.__temoin.ailleurs(id, { statut: "achete", paye: 3 }); });
    await bouton(p, "Ajouter au stock");
    await voir(p, "Cet objet est déjà dans ton carnet.");
    assert.equal((await lignes(p))[0].paye, 3);
  });

  parcours("une copie vide n'est pas un carnet vide ; une copie qui arrive après coup prévient qu'elle peut dater", { muet: true, carnet }, async (p) => {
    await aller(p, "carnet");
    await p.waitForFunction(() => window.__temoin.copie);
    await p.evaluate(() => window.__temoin.copie({}));
    await voir(p, "J'ouvre ton carnet…");
    await p.clock.fastForward(10_000);
    await voir(p, "La connexion est lente");
    assert.equal(await p.getByText("Ton carnet est vide").count(), 0);
    await pannes(p, { muet: false });
    await p.evaluate(() => window.__temoin.ailleurs("a1", { juste: 63 })); // la vraie liste arrive
    await voir(p, "Lampe d'atelier Jieldé");
    assert.equal(await p.getByText("ce que tu vois peut dater").count(), 0);
    await p.evaluate((c) => window.__temoin.copie(c), carnet);
    await voir(p, "Connexion difficile : ce que tu vois peut dater un peu.");
  }, { horloge: true });

  parcours("page rechargée avant l'envoi : ce qu'on avait écrit sur l'objet est toujours là", {}, async (p) => {
    await p.fill("#description", "lampe grise");
    await p.fill("#prix-vu", "12");
    await p.reload();
    assert.deepEqual([await p.inputValue("#description"), await p.inputValue("#prix-vu")], ["lampe grise", "12"]);
  });

  parcours("page fermée pendant que Claude regarde : le texte et le prix sont toujours là, pour recommencer", { web: false, reponses: Array(4).fill({ ...reconnu(objet()), retenue: true }) }, async (p) => {
    const ecrit = async () => [await p.inputValue("#description"), await p.inputValue("#prix-vu")];
    await p.fill("#description", "lampe grise à deux bras");
    await p.fill("#prix-vu", "12");
    await bouton(p, "Estimer");
    await voir(p, "Je réfléchis…");
    await p.reload();
    await p.locator("#description").waitFor();
    assert.deepEqual(await ecrit(), ["lampe grise à deux bras", "12"]);
    await p.setInputFiles("#photo-objet", image); // avec une photo aussi : elle est perdue, pas ce qu'on avait écrit
    await voir(p, "Je regarde la photo…");
    await p.reload();
    await p.locator("#description").waitFor();
    assert.deepEqual(await ecrit(), ["lampe grise à deux bras", "12"]);
    await bouton(p, "Estimer");
    await voir(p, "Je réfléchis…");
    await aller(p, "analyser");
    await p.fill("#description", "vase bleu"); // l'objet suivant, écrit sans attendre
    await p.reload();
    assert.deepEqual(await ecrit(), ["vase bleu", ""], "ce qu'on écrit maintenant passe avant ce qui était en cours");
    await bouton(p, "Estimer");
    await voir(p, "Je réfléchis…");
    await pannes(p, { livrer: true });
    await p.locator(".prix.geant").waitFor();
    await aller(p, "analyser");
    await p.reload();
    assert.deepEqual(await ecrit(), ["", ""], "objet reconnu : la place est libre pour le suivant");
  });

  parcours("deux onglets : chacun garde ses analyses, sans effacer celles de l'autre", { web: false, reponses: [reconnu(objet({ nom: "Vase", fiche: null }))] }, async (p) => {
    const vus = async (q) => { await aller(q, "analyser"); await q.locator(".vus li").first().waitFor(); return q.locator(".vus b").allInnerTexts(); };
    await analyser(p, "Vase");
    await p.waitForFunction(() => localStorage.getItem("grenioscope.vus")?.includes("Vase"));
    const q = await autreOnglet(p, { web: false, reponses: [reconnu(objet({ nom: "Lampe", fiche: null }))] });
    assert.deepEqual(await vus(q), ["Vase"]);
    await analyser(q, "Lampe");
    await q.waitForFunction(() => localStorage.getItem("grenioscope.vus")?.includes("Lampe"));
    await p.fill("#prix-demande", "7");
    await p.waitForFunction(() => localStorage.getItem("grenioscope.vus")?.includes('"prixDemande":7'));
    await q.reload();
    assert.deepEqual(await vus(q), ["Lampe", "Vase"]);
    await q.locator(".vus a", { hasText: "Vase" }).click();
    await q.locator("#prix-demande").waitFor();
    assert.equal(await q.inputValue("#prix-demande"), "7", "et ce que l'autre y a changé");
    assert.deepEqual(await vus(p), ["Vase"], "cet onglet-ci n'a pas été rechargé");
    await bouton(p, "Oublier Vase");
    await p.waitForFunction(() => !localStorage.getItem("grenioscope.vus").includes("Vase"));
    await q.reload();
    assert.deepEqual(await vus(q), ["Lampe"]);
  });

  parcours("la cote ou mes règles manquent à la visite suivante : le prix gardé au carnet ne bouge pas", { reglagesMuets: true, web: false, reponses: [reconnu(objet({ fiche: nomFiche("cocotte-le-creuset"), estimation: { bas: 90, juste: 140, haut: 200 } }))] }, async (p) => {
    const prix = async () => { const [{ juste, achatMax }] = await lignes(p); return [juste, achatMax]; };
    await analyser(p);
    await bouton(p, "Garder");
    await p.waitForFunction(() => window.__temoin.magasin.size === 1);
    const garde = await prix();
    await p.evaluate(() => localStorage.setItem("grenioscope.regles", '{"coef":4,"beneficeMin":5,"rechercheAuto":true}')); // d'anciennes règles, que le compte ne confirme pas
    await p.reload();
    await voir(p, "Dans ton carnet : à voir");
    await p.waitForTimeout(200);
    assert.ok(parseFloat(await texte(p, ".verdict strong")) < garde[1], "à l'écran, le maximum suit ces règles");
    assert.deepEqual(await prix(), garde);
    await p.evaluate(() => localStorage.setItem("grenioscope.regles", '{"coef":2,"beneficeMin":5,"rechercheAuto":true}'));
    await p.route("**/data/cote.json", (r) => r.abort());
    await p.reload();
    await voir(p, "Dans ton carnet : à voir");
    await p.waitForTimeout(200);
    assert.notEqual(parseFloat(await texte(p, ".prix.geant")), garde[0], "sans la cote, le prix à l'écran est un autre");
    assert.deepEqual(await prix(), garde);
    await pannes(p, { reglagesMuets: false }); // mes règles arrivent, toujours pas la cote
    await p.waitForFunction(() => window.__temoin.reglagesLus);
    await p.waitForTimeout(200);
    assert.deepEqual(await prix(), garde);
    await p.selectOption("#etat-objet", "abime"); // la personne reprend l'analyse : le carnet la suit de nouveau
    await p.waitForFunction((avant) => [...window.__temoin.magasin.values()][0].juste < avant, garde[0]);
  });

  parcours("la liste du carnet n'arrive pas : un objet gardé « à voir » s'achète quand même, sans rien perdre", { carnetDelai: 60_000, web: false, reponses: [reconnu(objet())] }, async (p) => {
    await analyser(p);
    await bouton(p, "Garder");
    await p.waitForFunction(() => window.__temoin.magasin.size === 1);
    const [avant] = await lignes(p);
    await p.evaluate(() => { const [id] = window.__temoin.magasin.keys(); window.__temoin.ailleurs(id, { notes: "fêlure au dos" }); });
    await p.reload();
    await voir(p, "Dans ton carnet : à voir");
    await acheter(p, "15");
    await voir(p, "Dans ton carnet : en stock");
    await p.waitForFunction(() => [...window.__temoin.magasin.values()][0].paye === 15);
    const [{ statut, photo, vuLe, juste, notes }] = await lignes(p);
    assert.deepEqual([statut, photo, vuLe, juste, notes], ["achete", avant.photo, avant.vuLe, avant.juste, "fêlure au dos"]);
  });

  parcours("le prix refait sur un autre appareil reste, même si cette page garde une analyse plus vieille", { web: false, reponses: [reconnu(objet())] }, async (p) => {
    await analyser(p);
    await bouton(p, "Garder");
    await p.waitForFunction(() => window.__temoin.magasin.size === 1);
    await p.evaluate(() => { const [id] = window.__temoin.magasin.keys(); window.__temoin.ailleurs(id, { juste: 99 }); });
    await aller(p, "carnet");
    await voir(p, "99 €");
    await p.waitForTimeout(200);
    assert.equal((await lignes(p))[0].juste, 99);
  });

  parcours("navigateur qui ne garde rien, et compte muet : on demande de laisser la page ouverte, et tout part au retour du réseau", { web: false, reponses: [reconnu(objet())] }, async (p) => {
    await analyser(p);
    await p.evaluate(() => {
      const { setItem } = Storage.prototype;
      Storage.prototype.setItem = function garder(...a) { if (this === localStorage) throw new DOMException("plein", "QuotaExceededError"); return setItem.apply(this, a); };
    });
    await pannes(p, { muet: true });
    await acheter(p, "15");
    await p.clock.fastForward(5000);
    await voir(p, "Ce navigateur ne garde rien, et ton compte n'a pas reçu ce que tu viens de noter.");
    await aller(p, "carnet");
    await voir(p, "Ne ferme pas cette page.");
    await p.locator(".carnet li", { hasText: "Le Creuset" }).waitFor();
    await p.locator("#message").getByRole("button", { name: "Réessayer" }).click();
    await voir(p, "J'essaie…");
    await p.clock.fastForward(5000);
    await voir(p, "Toujours pas dans ton compte. Garde cette page ouverte.");
    await pannes(p, { muet: false });
    await p.getByText("Ne ferme pas cette page.").waitFor({ state: "detached" });
    assert.equal((await lignes(p))[0].paye, 15);
  }, { horloge: true });

  // Le lien partagé avec quelqu'un qui ne peut que lire : le compte le dit d'avance, ou on le comprend à son refus.
  for (const [comment, visiteur] of [["le compte le dit", { permis: false }], ["le compte refuse", { refuserEcriture: "invalid_argument" }]]) {
    parcours(`visiteur qui ne peut rien écrire (${comment}) : son carnet reste dans ce navigateur, et l'appli ne promet pas d'envoi`, { ...visiteur, web: false, reponses: [reconnu(objet())] }, async (p) => {
      await analyser(p);
      await acheter(p, "8");
      await voir(p, "Noté dans ce navigateur.");
      await p.reload();
      await voir(p, "Dans ton carnet : en stock");
      await aller(p, "carnet");
      await voir(p, "Ici, ton carnet reste dans ce navigateur.");
      await p.locator(".carnet li", { hasText: "Le Creuset" }).waitFor();
      assert.doesNotMatch(await texte(p, ".carnet"), /pas encore dans ton compte|Réessayer/);
      assert.equal((await lignes(p)).length, 0);
      await aller(p, "reperes");
      await voir(p, "Ici, ton compte ne peut rien garder");
      assert.doesNotMatch(await texte(p, "#ecran"), /tous tes appareils/);
    });
  }

  parcours("compte injoignable : on le dit, et ce qu'on note reste dans ce navigateur", { compte: false, web: false, reponses: [reconnu(objet())] }, async (p) => {
    await aller(p, "carnet");
    await voir(p, "Le carnet de ton compte est injoignable.");
    assert.equal(await p.getByText("Ton carnet est vide").count(), 0);
    await aller(p, "analyser");
    await analyser(p);
    await acheter(p, "8");
    await voir(p, ICI);
    await p.reload();
    await voir(p, "Dans ton carnet : en stock");
    await aller(p, "carnet");
    await p.locator(".carnet li", { hasText: "pas encore dans ton compte" }).waitFor();
    await voir(p, "Le carnet de ton compte est injoignable.");
  });

  parcours("retiré sur un autre appareil entre-temps : l'acheter ici le remet en entier", { web: false, reponses: [reconnu(objet())] }, async (p) => {
    await analyser(p);
    await bouton(p, "Garder");
    await voir(p, "Dans ton carnet : à voir");
    await p.waitForFunction(() => window.__temoin.magasin.size === 1);
    await p.evaluate(() => window.__temoin.magasin.clear()); // et la nouvelle n'est pas encore arrivée ici
    await acheter(p, "15");
    await p.waitForFunction(() => window.__temoin.magasin.size === 1);
    const [{ statut, paye, nom, cat, vuLe }] = await lignes(p);
    assert.deepEqual([statut, paye, nom, cat, /^\d{4}-\d\d-\d\d$/.test(vuLe)], ["achete", 15, "Cocotte Le Creuset ronde 24 cm", "cuisine", true]);
  });

  parcours("règles d'achat illisibles : on dit avec quoi on compte, un changement se garde ici, et rejoint le compte sans toucher aux autres règles", { reglages: { coef: 3, beneficeMin: 12, rechercheAuto: false }, refuserReglages: "unavailable", web: false, reponses: [reconnu(objet()), reconnu(objet({ nom: "Statuette en ivoire", categorie: "art", fiche: null, alerte: { niveau: "interdit", texte: "Vente d'ivoire interdite sans certificat." } }))] }, async (p) => {
    await p.clock.fastForward(5000);
    await voir(p, "Je compte avec celles de départ");
    await p.selectOption("#coef", "4");
    await p.clock.fastForward(3000);
    await voir(p, ICI);
    await voir(p, "Je compte avec les dernières gardées dans ce navigateur.");
    await aller(p, "analyser");
    await analyser(p);
    assert.match(await texte(p, ".verdict"), /Ton compte ne donne pas tes règles d'achat/, "le maximum ne passe pas pour celui de la personne");
    const max = parseFloat(await texte(p, ".verdict strong"));
    await pannes(p, { refuserReglages: null });
    await p.clock.fastForward(25_000);
    await p.waitForFunction(() => window.__temoin.reglages);
    assert.deepEqual(await p.evaluate(() => window.__temoin.reglages), { coef: 4, beneficeMin: 12, rechercheAuto: false });
    await p.getByText("Ton compte ne donne pas tes règles d'achat").waitFor({ state: "detached" });
    assert.ok(parseFloat(await texte(p, ".verdict strong")) <= max);
    await aller(p, "reperes");
    await p.reload(); // et le compte ne les donne de nouveau plus
    await p.clock.fastForward(5000);
    await voir(p, "Je compte avec les dernières gardées dans ce navigateur.");
    assert.deepEqual([await p.inputValue("#coef"), await p.inputValue("#benefice")], ["4", "12"]);
    await p.selectOption("#coef", "2");
    await p.clock.fastForward(3000);
    await voir(p, ICI);
    assert.deepEqual([await p.inputValue("#coef"), await p.inputValue("#benefice")], ["2", "12"], "en changer une n'oublie pas l'autre");
    await aller(p, "analyser");
    await p.setInputFiles("#photo-objet", image);
    await voir(p, "La vente de cet objet est interdite.");
    assert.match(await texte(p, ".verdict"), /^Laisse\s+La vente de cet objet est interdite\.$/, "rien à calculer : peu importent les règles");
  }, { ancre: "#reperes", horloge: true });
});
