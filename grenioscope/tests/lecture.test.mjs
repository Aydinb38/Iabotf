import { test } from "node:test";
import assert from "node:assert/strict";
import { extraireJson, lireObjets, lireMarche, lireAnnonce, lirePrix, lireTexte, codeValide } from "../app/js/coeur/lecture.js";

test("extraireJson lit du JSON nu, entre balises de code ou entouré de phrases", () => {
  assert.deepEqual(extraireJson('{"a":1}'), { a: 1 });
  assert.deepEqual(extraireJson('Voici :\n```json\n{"a":1}\n```\nVoilà.'), { a: 1 });
  assert.deepEqual(extraireJson('Résultat {"a":[1,2]} terminé'), { a: [1, 2] });
  assert.throws(() => extraireJson("désolé, je ne sais pas"), { code: "json_invalide" });
  assert.throws(() => extraireJson('{"a":1,'), { code: "json_invalide" });
});

test("une réponse coupée en route garde les éléments déjà complets", () => {
  assert.deepEqual(extraireJson('{"objets":[{"nom":"Vase"},{"nom":"Lampe","estimation":{"juste":3}},{"nom":"Coc', "objets"), { objets: [{ nom: "Vase" }, { nom: "Lampe", estimation: { juste: 3 } }], coupee: true });
  assert.deepEqual(extraireJson('```json\n{"comparables": [{"prix":12},{"prix":1', "comparables"), { comparables: [{ prix: 12 }], coupee: true });
  assert.equal(extraireJson('{"objets":[]}', "objets").coupee, undefined);
  assert.throws(() => extraireJson('{"objets":[{"nom":"Coc', "objets"), { code: "json_invalide" });
});

const brut = {
  objets: [{
    nom: " Cocotte Le Creuset 24 ", categorie: "cuisine", marque: "Le Creuset", etat: "bon", confiance: 88, envoi: "lourd",
    indices: ["logo sur le couvercle"], a_verifier: ["Retourne-la", "Regarde l'émail"], recherche: ["cocotte le creuset 24 volcanique"],
    estimation: { bas: 40, juste: 65, haut: 100 }, cadre: [100, 50, 400, 380], fiche: "Cocotte Le Creuset en fonte", photo_utile: null, code: "", alerte: null,
  }],
};
const contexte = { largeur: 1000, hauteur: 800, ligne: (nom) => (nom === "Cocotte Le Creuset en fonte" ? { id: "cocotte-le-creuset", cat: "cuisine" } : undefined) };

test("lireObjets nettoie et garde l'essentiel", () => {
  const [o] = lireObjets(brut, contexte);
  assert.equal(o.nom, "Cocotte Le Creuset 24");
  assert.equal(o.cat, "cuisine");
  assert.equal(o.fiche, "cocotte-le-creuset");
  assert.deepEqual(o.cadre, { x: 0.1, y: 0.0625, l: 0.3, h: 0.4125 });
  assert.equal(o.confiance, 88);
});

test("lireObjets corrige les valeurs farfelues au lieu de les propager", () => {
  const [o] = lireObjets({ objets: [{ nom: "Truc", categorie: "n'importe quoi", etat: "???", confiance: 900, envoi: "fusée", estimation: { bas: 50, juste: 20, haut: 30 }, cadre: [900, 700, -5, 9999], fiche: "inventee", alerte: { niveau: "bizarre", texte: "x" } }] }, contexte);
  assert.equal(o.cat, "divers");
  assert.equal(o.etat, "bon");
  assert.equal(o.confiance, 100);
  assert.equal(o.envoi, "petit");
  assert.equal(o.fiche, null);
  assert.equal(o.alerte, null);
  assert.ok(o.estimation.bas <= o.estimation.juste && o.estimation.juste <= o.estimation.haut);
  assert.ok(o.cadre.x >= 0 && o.cadre.x + o.cadre.l <= 1 && o.cadre.y >= 0 && o.cadre.y + o.cadre.h <= 1);
});

test("« ancien » n'est vrai que s'il est dit clairement", () => {
  const ancien = (v) => lireObjets({ objets: [{ nom: "Vase", ancien: v }] })[0].ancien;
  assert.deepEqual([true, false, "non", "false", 1, undefined].map(ancien), [true, false, false, false, false, false]);
});

test("lireObjets lit la quantité, la taille et la piste non prouvée", () => {
  const lire = (o) => lireObjets({ objets: [{ nom: "Coupelles", ...o }] }, contexte)[0];
  assert.deepEqual([lire({ quantite: 6 }).quantite, lire({}).quantite, lire({ quantite: "4" }).quantite, lire({ quantite: 0 }).quantite, lire({ quantite: 2.4 }).quantite], [6, 1, 4, 1, 2]);
  const o = lire({ taille: "9 cm", piste: "Pyrex" });
  assert.deepEqual([o.taille, o.piste], ["9 cm", "Pyrex"]);
  assert.equal(lire({ marque: "Pyrex", piste: "pyrex" }).piste, "", "une marque prouvée n'est plus une piste");
});

test("lireObjets range l'objet dans la famille de sa fiche, plus sûre que celle devinée", () => {
  const lire = (o) => lireObjets({ objets: [{ nom: "Cocotte", ...o }] }, contexte)[0].cat;
  assert.equal(lire({ categorie: "deco", fiche: "Cocotte Le Creuset en fonte" }), "cuisine");
  assert.equal(lire({ categorie: "deco", fiche: null }), "deco");
});

test("lireObjets lit le prix écrit par le vendeur", () => {
  const lire = (prix_affiche) => lireObjets({ objets: [{ nom: "Vase", prix_affiche }] }, contexte)[0].prixAffiche;
  assert.deepEqual([lire(5), lire("3,50 €"), lire(null), lire(undefined), lire("à débattre"), lire(-2)], [5, 3.5, null, null, null, null]);
});

test("lireObjets lit les alertes connues et les sites qui refusent l'objet", () => {
  const lire = (o) => lireObjets({ objets: [{ nom: "Sac", ...o }] }, contexte)[0];
  for (const niveau of ["interdit", "copie", "regle", "securite"]) assert.deepEqual(lire({ alerte: { niveau, texte: "Attention." } }).alerte, { niveau, texte: "Attention." });
  assert.equal(lire({ alerte: { niveau: "toString", texte: "x" } }).alerte, null);
  assert.deepEqual(lire({ refus: ["Vinted", " ebay ", 3, null] }).refus, ["vinted", "ebay"]);
  assert.deepEqual([lire({}).refus, lire({ refus: "vinted" }).refus], [[], []]);
});

test("lireObjets ignore les objets sans nom et refuse une réponse sans liste", () => {
  assert.equal(lireObjets({ objets: [{ nom: "" }, null, { nom: "Vase" }] }, contexte).length, 1);
  assert.deepEqual(lireObjets({ objets: [] }, contexte), []);
  assert.throws(() => lireObjets({ autre: 1 }, contexte), { code: "json_invalide" });
});

test("lireObjets garde au plus 25 objets, même si la photo en montre plus", () => {
  assert.equal(lireObjets({ objets: Array.from({ length: 40 }, (_, i) => ({ nom: `Objet ${i}` })) }).length, 25);
});

test("une estimation absente ou nulle ne devient pas un prix", () => {
  assert.equal(lireObjets({ objets: [{ nom: "Vase", estimation: null }] }, contexte)[0].estimation, null);
  assert.equal(lireObjets({ objets: [{ nom: "Vase", estimation: { bas: 0, juste: 0, haut: 0 } }] }, contexte)[0].estimation, null);
});

test("un « bas » à zéro ou un nombre oublié ne fait pas perdre le prix juste", () => {
  const lire = (estimation) => lireObjets({ objets: [{ nom: "Carte postale", estimation }] }, contexte)[0].estimation;
  assert.deepEqual(lire({ bas: 0, juste: 1, haut: 3 }), { bas: 0.5, juste: 1, haut: 3 });
  assert.deepEqual(lire({ juste: 40 }), { bas: 20, juste: 40, haut: 60 });
  assert.equal(lire({ bas: 10, haut: 20 }), null);
});

test("lireMarche ne garde que des prix exploitables", () => {
  const m = lireMarche({
    comparables: [
      { titre: "Vendu", prix: 60, statut: "vendu", site: "ebay.fr", url: "https://www.ebay.fr/itm/1", ressemblance: 0.9, etat: "bon" },
      { titre: "Prix en texte", prix: "45,50 €", statut: "annonce", site: "leboncoin", url: "https://www.leboncoin.fr/2", ressemblance: 0.8 },
      { titre: "Négatif", prix: -3, statut: "vendu" },
      { titre: "Sans prix", statut: "vendu" },
      { titre: "Lien piégé", prix: 30, statut: "vendu", url: "javascript:alert(1)" },
      { titre: "Statut inconnu", prix: 30, statut: "peut-être", url: "https://x.fr/a" },
    ],
  }, [{ url: "https://www.ebay.fr/itm/1", title: "x" }]);
  assert.equal(m.comparables.length, 4);
  assert.equal(m.comparables[1].prix, 45.5);
  assert.equal(m.comparables[2].url, null);
  assert.equal(m.comparables[3].statut, "annonce");
});

test("lireMarche affiche le site où le lien mène vraiment, pas celui que la réponse annonce", () => {
  const { comparables } = lireMarche({ comparables: [
    { titre: "Piège", prix: 62, statut: "vendu", site: "leboncoin.fr", url: "https://www.leboncoin.fr.paiement-securise.example/ad/123" },
    { titre: "Sans lien", prix: 62, statut: "vendu", site: "Drouot" },
  ] });
  assert.deepEqual(comparables.map((c) => c.site), ["leboncoin.fr.paiement-securise.example", "Drouot"]);
});

test("lireMarche recoupe chaque prix avec les pages vraiment consultées", () => {
  const donnees = { comparables: [
    { titre: "a", prix: 60, statut: "vendu", url: "https://www.ebay.fr/itm/1?hash=abc" },
    { titre: "b", prix: 61, statut: "vendu", url: "https://www.ebay.fr/itm/2" },
    { titre: "c", prix: 62, statut: "vendu", url: "https://inventé.example/3" },
  ] };
  const m = lireMarche(donnees, [{ url: "https://ebay.fr/itm/1" }, { url: "https://www.ebay.fr/itm/9" }]);
  assert.deepEqual(m.comparables.map((c) => c.recoupe), [true, false, false]);
  // Sans liste de sources (version autonome ancienne, réponse en cache), on ne pénalise pas.
  assert.ok(lireMarche(donnees, undefined).comparables.every((c) => c.recoupe));
});

test("lirePrix comprend les écritures françaises et anglaises", () => {
  const attendus = { "45,50 €": 45.5, "12.50": 12.5, "1 250 €": 1250, "1.250 €": 1250, "1,250.00": 1250, "1 250,50 €": 1250.5, "≈ 30": 30, "0": null, "gratuit": null, "": null };
  for (const [texte, prix] of Object.entries(attendus)) assert.equal(lirePrix(texte), prix, texte);
  for (const [texte, prix] of Object.entries({ "2€50": 2.5, "env. 45 €": 45, "120.00 USD": 120, "12-15 €": null, "entre 40 et 60 €": null, "3 pour 10€": null, "10 € (au lieu de 15 €)": null, "40 60": null, "-3 €": null })) assert.equal(lirePrix(texte), prix, texte);
  assert.equal(lirePrix(19.9), 19.9);
  assert.equal(lirePrix(NaN), null);
  assert.equal(lirePrix("9782203001015"), null, "un code-barres n'est pas un prix");
});

test("les caractères invisibles ou qui retournent le texte ne passent pas", () => {
  assert.equal(lireTexte("Vase\u200b Gallé\u202egpj.exe\u0007 \n signé"), "Vase Gallé gpj.exe signé");
});

test("un texte trop long s'arrête à la fin d'une phrase, sinon à la fin d'un mot", () => {
  const phrases = "Poupée de 1976 : tête datée 1976, corps daté 1975. Sans boîte, elle se vend autour de 75 à 85 $ sur eBay ; avec sa boîte, bien plus. Diadème, lasso, bracelets et bottes d'origine font monter le prix, comme la tenue de ville.";
  assert.equal(lireTexte(phrases, 200), phrases.slice(0, phrases.indexOf(" Diadème")));
  const sansPoint = "Le calibre existe en de nombreuses versions et la référence complète change le prix ".repeat(4).trim();
  const coupe = lireTexte(sansPoint, 200);
  assert.ok(coupe.length <= 200 && coupe.endsWith("…"));
  assert.ok(sansPoint.startsWith(`${coupe.slice(0, -1)} `), `mot coupé : ${coupe}`);
  assert.equal(lireTexte("Lampe de bureau Jieldé réf. 1000 à quatre bras", 38), "Lampe de bureau Jieldé réf. 1000 à…");
  assert.equal(lireTexte("x".repeat(50), 20), `${"x".repeat(19)}…`);
  assert.equal(lireTexte(`Voir ${"x".repeat(50)}`, 20), `Voir ${"x".repeat(14)}…`, "un seul mot très long : on ne garde pas que le premier");
  const courte = `Attention. ${sansPoint}`;
  assert.ok(lireTexte(courte, 200).length > 150, "une première phrase très courte ne résume pas le reste");
});

test("lireMarche convertit les devises et garde le prix d'origine", () => {
  const lire = (c) => lireMarche({ comparables: [{ titre: "x", statut: "vendu", url: "https://a.fr/1", ...c }] }).comparables[0];
  const dollars = lire({ prix: 100, devise: "usd", pays: "us" });
  assert.equal(dollars.prix, 94.4);
  assert.equal(lire({ prix: 10000, devise: "JPY" }).prix, 58.1);
  assert.equal(dollars.origine, "100 USD");
  assert.equal(dollars.pays, "US");
  const euros = lire({ prix: 40, devise: "EUR", pays: "FR" });
  assert.deepEqual([euros.prix, euros.origine], [40, ""]);
  assert.deepEqual([lire({ prix: 40 }).prix, lire({ prix: 40, devise: "€" }).prix, lire({ prix: 40, pays: "la France" }).pays], [40, 40, ""]);
  assert.equal(lire({ prix: 4000, devise: "XYZ" }), undefined, "une monnaie inconnue ne devient pas des euros");
  assert.deepEqual(["euros", "Euro", "US $", "US$", "dollars"].map((devise) => lire({ prix: 100, devise })?.prix), [100, 100, dollars.prix, dollars.prix, undefined], "dollars de quel pays ?");
  for (const devise of ["SEK", "DKK", "PLN", "AUD", "NOK", "CZK"]) assert.ok(lire({ prix: 1000, devise }).prix > 0, devise);
});

test("lireMarche : une vitesse de vente inconnue reste inconnue", () => {
  assert.equal(lireMarche({ comparables: [], demande: "" }).demande, null);
  assert.equal(lireMarche({ comparables: [], demande: "forte" }).demande, "forte");
});

test("lireMarche distingue « rien trouvé » de « recherche en panne »", () => {
  assert.equal(lireMarche({ comparables: [], recherche: "faite" }).enPanne, false);
  assert.equal(lireMarche({ comparables: [], recherche: "en_panne" }).enPanne, true);
  const trouve = lireMarche({ comparables: [{ titre: "x", prix: 10, statut: "vendu", url: "https://a.fr/1" }], recherche: "en_panne" });
  assert.equal(trouve.enPanne, false, "des prix ont quand même été trouvés");
});

test("lireMarche lit les recherches faites et les prix à écarter", () => {
  const m = lireMarche({ comparables: [], requetes: ["cocotte 24 cm", 3, ""], a_ecarter: [1, "2", 0, -1, "x", 2.5] });
  assert.deepEqual(m.requetes, ["cocotte 24 cm"]);
  assert.deepEqual(m.aEcarter, [1, 2]);
  assert.deepEqual(lireMarche({ comparables: [] }).aEcarter, []);
});

test("lireMarche élimine les doublons", () => {
  const c = { titre: "a", prix: 60, statut: "vendu", url: "https://www.ebay.fr/itm/1" };
  assert.equal(lireMarche({ comparables: [c, { ...c }, { ...c, url: "https://www.ebay.fr/itm/1?x=2" }] }).comparables.length, 1);
  assert.equal(lireMarche({ comparables: [c, { ...c, titre: "b" }, { ...c, date: "2026-10" }] }).comparables.length, 3, "trois ventes au même prix sur une même page de résultats");
});

test("lireMarche ne croit pas des prix donnés sans avoir consulté une seule page", () => {
  const donnees = { comparables: [{ titre: "a", prix: 185, statut: "vendu", url: "https://www.ebay.fr/itm/1" }], recherche: "faite" };
  assert.deepEqual(lireMarche(donnees, []).comparables, []);
  assert.deepEqual(lireMarche({ ...donnees, coupee: true }, []).comparables.map((c) => c.recoupe), [false], "une réponse coupée a pu perdre sa liste de pages : ses prix comptent, pour moitié");
  assert.equal(lireMarche(donnees, [{ url: "https://autre.fr/2" }]).comparables[0].recoupe, false);
});

test("codeValide vérifie la clé des codes-barres et ISBN", () => {
  assert.equal(codeValide("978-2-203-00101-5"), "9782203001015");
  assert.equal(codeValide("9782203001016"), null);
  assert.equal(codeValide("2-203-00101-X"), null);
  assert.equal(codeValide("080442957X"), "080442957X");
  assert.equal(codeValide("5702015357197"), "5702015357197");
  assert.equal(codeValide("lego 75192"), null);
  assert.equal(codeValide(null), null);
});

test("lireAnnonce rend un titre et un texte utilisables", () => {
  const a = lireAnnonce({ titre: "x".repeat(200), description: "Bon état", mots_cles: ["a", 3, "b"] });
  assert.ok(a.titre.length <= 100);
  assert.deepEqual(a.motsCles, ["a", "b"]);
  assert.throws(() => lireAnnonce({ titre: "" }), { code: "json_invalide" });
});
