import { after, describe } from "node:test";
import assert from "node:assert/strict";
import { aller, bouton, carnet, fiche, objet, pannes, preparer, recherchesWeb, reconnu, texte, ventes, voir } from "./banc.mjs";

const { parcours, image, fermer } = await preparer();
after(fermer);

describe("selon ce que Claude permet", { concurrency: 3 }, () => {
  parcours("sans Claude : la cote donne le prix, la limite d'achat, et le carnet reste sur l'appareil", null, async (p) => {
    await voir(p, "L'analyse par photo n'est pas disponible ici");
    assert.equal(await p.locator("#photo-objet").isVisible(), false);
    await p.getByRole("link", { name: "Chercher dans la cote" }).click();
    await p.fill("#recherche", "game boy");
    await p.locator(".fiches a").first().click();
    await p.fill("#prix-demande", "1");
    assert.equal(await texte(p, ".verdict strong"), "Fonce");
    assert.equal(await p.getByRole("button", { name: /Chercher les prix|Écrire/ }).count(), 0);
    await bouton(p, "Je l'achète");
    await p.fill("#prix-paye", "1");
    await bouton(p, "Ajouter au stock");
    await voir(p, "Ajouté à ton stock.");
    assert.equal(await texte(p, "#message"), "Ajouté à ton stock.");
    await p.evaluate(() => { document.getElementById("message").textContent = ""; });
    await bouton(p, "Je l'achète");
    await p.fill("#prix-paye", "2");
    await bouton(p, "Ajouter au stock");
    await voir(p, "Ajouté à ton stock.");
    await p.reload();
    await aller(p, "carnet");
    await voir(p, "2 objets en stock"); // le même modèle acheté deux fois fait deux lignes
    await p.locator(".fiche-carnet").first().click();
    await p.fill("#nom", "Console de Paul");
    await bouton(p, "Enregistrer");
    await voir(p, "Console de Paul");
    await p.reload();
    await voir(p, "2 objets en stock"); // corriger un nom n'efface pas le reste
    await aller(p, "reperes");
    await voir(p, "Ton carnet est gardé dans ce navigateur");
    assert.match(await texte(p, ".frais"), /Refuse\s: \S/);
  });

  parcours("sans Claude, objet retiré dans un autre onglet : un prix mis à jour ne le fait pas revenir, le modifier si", null, async (p) => {
    const [suivi, refus, apres, remis] = await p.evaluate(async () => {
      const { ouvrirStockage } = await import("./js/services/stockage.js");
      const [ici, ailleurs] = [await ouvrirStockage(), await ouvrirStockage()];
      let liste;
      ici.ecouter((l) => { liste = l; }, () => {});
      await ici.enregistrer({ id: "a", nom: "Vase", juste: 30 });
      await ici.suivre("a", { juste: 40 });
      const suivi = liste;
      await ailleurs.supprimer("a");
      const refus = await ici.suivre("a", { juste: 50 }).then(() => "reçu", (e) => e.code);
      await ailleurs.enregistrer({ id: "b", nom: "Pichet" });
      await ici.suivre("b", {});
      const apres = liste;
      await ici.completer("a", { paye: 5 }, suivi[0]);
      return [suivi, refus, apres, liste];
    });
    assert.deepEqual(suivi, [{ nom: "Vase", juste: 40, id: "a" }]);
    assert.deepEqual([refus, apres], ["invalid_argument", [{ nom: "Pichet", id: "b" }]]);
    assert.deepEqual(remis[0], { nom: "Vase", juste: 40, paye: 5, id: "a" });
  });

  parcours("ni Claude, ni place pour écrire : le carnet prévient qu'il disparaîtra", null, async (p) => {
    await p.addInitScript(() => Object.defineProperty(window, "indexedDB", { value: undefined }));
    await p.reload();
    await voir(p, "Ce navigateur refuse de garder ton carnet : il disparaîtra à la fermeture.");
  }, { ancre: "#carnet" });

  parcours("le navigateur ouvre sa base mais refuse d'y écrire : on ne dit pas que l'objet est au carnet", null, async (p) => {
    await p.addInitScript(() => { IDBDatabase.prototype.transaction = () => { throw new DOMException("non", "UnknownError"); }; });
    await aller(p, `fiche-${fiche((f) => !f.alerte && f.revente[1] >= 20).id}`);
    await p.reload();
    await bouton(p, "Garder");
    await voir(p, "Pas enregistré. Réessaie.");
    await p.getByRole("button", { name: "Garder" }).waitFor();
    assert.equal(await p.getByText("Dans ton carnet").count(), 0);
  });

  parcours("capacité « sample » refusée : même repli", { claude: false }, (p) => voir(p, "L'analyse par photo n'est pas disponible ici"));

  parcours("sans photos : la description reste", { photos: false, reponses: [reconnu(objet()), ventes] }, async (p) => {
    await p.locator(".photos").waitFor({ state: "hidden" });
    await p.fill("#description", "cocotte le creuset");
    await bouton(p, "Estimer");
    await voir(p, "Tous les contrôles passent, je m'arrête là.");
    assert.equal(await p.locator("#photo-plus").count(), 0);
  });

  parcours("sans recherche web : premier prix, et des liens pour comparer soi-même", { web: false, reponses: [reconnu(objet({ recherche: ["cocotte le creuset 24 cm, rouge"] }))] }, async (p) => {
    await p.setInputFiles("#photo-objet", image);
    await p.locator(".prix.geant").waitFor();
    assert.equal(await recherchesWeb(p), 0);
    assert.match(await texte(p, ".recherche"), /^Compare les prix toi-même\s+La recherche automatique n'est pas disponible ici/);
    assert.equal(await p.getByRole("button", { name: "Chercher les prix" }).count(), 0);
    assert.deepEqual(await p.locator(".recherche a").evaluateAll((l) => l.map((a) => [a.href, a.target, a.rel])), ["https://www.ebay.fr/sch/i.html?_nkw=QUOI&LH_Sold=1&LH_Complete=1", "https://www.leboncoin.fr/recherche?text=QUOI", "https://www.vinted.fr/catalog?search_text=QUOI"].map((u) => [u.replace("QUOI", "cocotte%20le%20creuset%2024%20cm"), "_blank", "noopener noreferrer"]));
  });

  parcours("avec la recherche web aussi, on peut aller voir soi-même", { reponses: [reconnu(objet()), ventes] }, async (p) => {
    await p.setInputFiles("#photo-objet", image);
    await voir(p, "Tous les contrôles passent, je m'arrête là.");
    assert.deepEqual(await p.locator(".recherche a").allInnerTexts(), ["eBay (ventes réussies)", "Leboncoin", "Vinted"]);
  });

  parcours("Claude finalement absent : l'analyse déjà demandée renvoie vers la cote", { claude: false, claudeMuet: true }, async (p) => {
    await p.fill("#description", "Game Boy grise");
    await bouton(p, "Estimer");
    await voir(p, "Connexion à Claude…");
    await pannes(p, { claudeMuet: false });
    await voir(p, "Claude n'est pas disponible ici");
    await p.getByRole("link", { name: "Ouvrir la cote" }).click();
    await p.locator(".fiches a").first().waitFor();
  });

  parcours("rechargement à chaud : le brouillon et les analyses suivent", { chaud: { brouillon: { description: "Vase Vallauris", prix: "8" } } }, async (p) => {
    assert.equal(await p.inputValue("#description"), "Vase Vallauris");
    await p.fill("#prix-vu", "9");
    assert.deepEqual(await p.evaluate(() => window.__temoin.copier().brouillon), { description: "Vase Vallauris", prix: "9" });
  });
});
