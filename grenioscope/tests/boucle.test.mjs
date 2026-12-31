import { test } from "node:test";
import assert from "node:assert/strict";
import { analyserMarche, vautLaRecherche } from "../app/js/coeur/boucle.js";
import { controler, calculerConfiance, niveauConfiance } from "../app/js/coeur/controles.js";
import { calculerPrix } from "../app/js/coeur/prix.js";

const objet = { nom: "Cocotte Le Creuset 24 cm", cat: "cuisine", marque: "Le Creuset", etat: "bon", confiance: 85, recherche: ["cocotte le creuset 24"], estimation: { bas: 40, juste: 60, haut: 90 }, defauts: [] };
let numero = 0;
const c = (prix, statut = "vendu", plus = {}) => ({ titre: `lot ${++numero}`, prix, statut, ressemblance: 0.95, etat: "bon", site: "ebay.fr", url: `https://www.ebay.fr/itm/${numero}`, ...plus });
const avec = (plus, ...comparables) => ({ texte: JSON.stringify({ comparables, demande: "forte", recherche: "faite", ...plus }), sources: comparables.map((x) => ({ url: x.url })) });
const reponse = (...comparables) => avec({}, ...comparables);

/** Faux Claude : rend les réponses prévues dans l'ordre et note ce qu'on lui demande. */
function scenario(...reponses) {
  const appels = [];
  const demander = async (consigne, options) => {
    appels.push({ consigne, options });
    const r = reponses[Math.min(appels.length, reponses.length) - 1];
    if (r instanceof Error) throw r;
    return typeof r === "function" ? r() : r;
  };
  return { appels, demander };
}
const erreur = (code) => Object.assign(new Error(code), { code });

test("tout est bon du premier coup : un seul tour", async () => {
  const s = scenario(reponse(c(58), c(60), c(65), c(80, "annonce")));
  const r = await analyserMarche({ objet, demander: s.demander });
  assert.equal(s.appels.length, 1);
  assert.equal(r.arret, "controles_ok");
  assert.ok(r.prix.juste >= 55 && r.prix.juste <= 65);
  assert.ok(r.confiance >= 70, `confiance = ${r.confiance}`);
  assert.equal(s.appels[0].options.web, true);
});

test("trop peu de prix : la recherche s'élargit, et on ne redemande pas ce qu'on a déjà", async () => {
  const premier = c(58);
  const s = scenario(reponse(premier), reponse(c(60), c(62), c(66)));
  const r = await analyserMarche({ objet, demander: s.demander });
  assert.equal(r.tours[1].strategie, "elargir");
  assert.ok(s.appels[1].consigne.includes(premier.url), "le deuxième tour doit citer les pages déjà vues");
  assert.equal(r.comparables.length, 4);
  assert.equal(r.arret, "controles_ok");
});

test("prix très dispersés : la recherche se précise", async () => {
  const s = scenario(reponse(c(15), c(20), c(70), c(95), c(120)), reponse(c(60), c(62), c(64), c(61), c(63)));
  const r = await analyserMarche({ objet, demander: s.demander });
  assert.equal(r.tours[1].strategie, "preciser");
});

test("deux versions du même objet : des ventes mises de côté en nombre empêchent de dire « les prix se tiennent »", async () => {
  const vase = { ...objet, estimation: { bas: 200, juste: 260, haut: 320 } };
  const [rares, courants] = [[219, 260, 275, 289, 209], [20, 24, 19, 20, 20]].map((liste) => liste.map((p) => c(p)));
  const s = scenario(reponse(...rares, ...courants), avec({ a_ecarter: [1, 2, 3, 4, 5], precision: "La version signée vaut dix fois plus." }));
  const bilans = [];
  const r = await analyserMarche({ objet: vase, demander: s.demander, surEvenement: (e) => e.type === "bilan" && bilans.push(e) });
  const [premier] = bilans;
  const accord = premier.controles.find((x) => x.id === "accord");
  assert.deepEqual([premier.prix.juste, accord.ok, accord.texte, niveauConfiance(premier.confiance)], [260, false, "Prix très écartés, de 19 € à 289 €", "fragile"]);
  assert.equal(r.tours[1].strategie, "preciser");
  assert.match(s.appels[1].consigne, /vont de 19 € à 289 €/);
  assert.ok(r.prix.juste < 25, `le chineur n'avait pas la version signée : ${r.prix.juste} €`);
});

test("un intrus isolé parmi des ventes ordinaires ne change rien", async () => {
  const s = scenario(reponse(c(58), c(60), c(62), c(61), c(900)));
  const r = await analyserMarche({ objet, demander: s.demander });
  assert.deepEqual([s.appels.length, r.arret, niveauConfiance(r.confiance), r.prix.ecartes.length], [1, "controles_ok", "solide", 1]);
});

test("seulement des annonces : on cherche des ventes conclues", async () => {
  const s = scenario(reponse(c(80, "annonce"), c(75, "annonce"), c(82, "annonce")), reponse(c(60), c(62)));
  const r = await analyserMarche({ objet, demander: s.demander });
  assert.equal(r.tours[1].strategie, "ventes");
  assert.equal(r.arret, "controles_ok");
});

test("marché loin de la cote : on demande un deuxième avis", async () => {
  const s = scenario(reponse(c(300), c(310), c(320)), reponse(c(305), c(315)));
  const r = await analyserMarche({ objet, reference: { revente: [35, 60, 110], fiab: "A" }, demander: s.demander });
  assert.equal(r.tours[1].strategie, "contredire");
  assert.ok(r.prix.juste >= 280, "des ventes répétées finissent par l'emporter");
  assert.equal(r.arret, "controles_ok");
  assert.match(r.controles.find((x) => x.id === "coherence").texte, /confirmé/);
});

test("deuxième avis qui ne trouve rien : la contradiction reste signalée", async () => {
  const s = scenario(reponse(c(300), c(310), c(320)), reponse());
  const r = await analyserMarche({ objet, reference: { revente: [35, 60, 110], fiab: "A" }, demander: s.demander });
  assert.equal(r.controles.find((x) => x.id === "coherence").ok, false);
});

test("deuxième avis qui trouve l'inverse : ce n'est pas une confirmation", async () => {
  const s = scenario(reponse(c(200), c(205), c(210), c(198)), reponse(c(58), c(62)));
  const r = await analyserMarche({ objet, demander: s.demander });
  assert.equal(r.tours[1].strategie, "contredire");
  assert.equal(r.tours[1].confirme, false);
  const coherence = r.controles.find((x) => x.id === "coherence");
  assert.doesNotMatch(coherence.texte, /confirmé/);
});

test("deuxième avis : des prix du neuf, une seule vente ou des ventes à moitié d'accord ne confirment rien", async () => {
  const confirme = async (...second) => (await analyserMarche({ objet, demander: scenario(reponse(c(300), c(310), c(320)), reponse(...second)).demander })).tours[1].confirme;
  assert.equal(await confirme(c(300, "neuf"), c(310, "neuf"), c(305)), false);
  assert.equal(await confirme(c(305), c(300), c(60), c(62)), false);
  assert.equal(await confirme(c(305), c(300), c(60)), true);
  assert.equal(await confirme(c(520, "annonce"), c(530, "annonce")), true, "un prix demandé se compare une fois baissé");
  assert.equal(await confirme(c(305), c(300), c(400, "neuf"), c(410, "neuf")), true, "les prix du neuf n'entrent pas dans le compte");
  const sansPage = { ...reponse(c(305), c(300)), sources: [{ url: "https://autre.fr/1" }] };
  const r = await analyserMarche({ objet, demander: scenario(reponse(c(300), c(310), c(320)), sansPage).demander });
  assert.equal(r.tours[1].confirme, false, "des prix dont la page est introuvable ne prouvent rien");
});

test("objet mal reconnu : on ne gaspille pas de recherches, seule une photo peut aider", async () => {
  const s = scenario(reponse(c(58), c(60), c(65)));
  const r = await analyserMarche({ objet: { ...objet, confiance: 40 }, demander: s.demander });
  assert.equal(s.appels.length, 1);
  assert.equal(r.controles.find((x) => x.id === "identification").ok, false);
  assert.equal(r.arret, "controles_ok", "le marché, lui, est bien établi");
  assert.ok(r.confiance <= 55);
});

test("prix introuvables dans les pages lues : on redemande des sources", async () => {
  const s = scenario({ ...reponse(c(58), c(60), c(62), c(61)), sources: [{ url: "https://autre.fr/1" }] }, reponse(c(59), c(63), c(60), c(64)));
  const r = await analyserMarche({ objet, demander: s.demander });
  assert.equal(r.tours[1].strategie, "sourcer");
  assert.equal(r.arret, "controles_ok");
});

test("aucune page consultée : ces prix de mémoire ne comptent pas, et la recherche recommence", async () => {
  const s = scenario({ ...reponse(c(185), c(186), c(187), c(184)), sources: [] }, { ...reponse(c(185), c(183)), sources: [] });
  const r = await analyserMarche({ objet, demander: s.demander });
  assert.equal(s.appels.length, 2);
  assert.deepEqual([r.prix.juste, r.prix.origine, r.arret], [60, "estimation", "rien_de_nouveau"]);
});

test("un prix redonné avec sa vraie page remplace l'ancien : il ne compte pas deux fois", async () => {
  const pages = (...urls) => ({ sources: urls.map((url) => ({ url })) });
  const [a, b, d] = [c(58), c(60), c(62)];
  const bonne = { ...a, titre: "le même, retrouvé", url: "https://www.ebay.fr/itm/retrouve" };
  const s = scenario({ ...reponse(a, b, d), ...pages("https://autre.fr/1") }, { ...reponse(bonne, b, c(61, "annonce")), ...pages(bonne.url, b.url) });
  const r = await analyserMarche({ objet, demander: s.demander });
  assert.equal(r.tours[1].strategie, "sourcer");
  assert.match(s.appels[1].consigne, /58 €, vendu, ressemblance 0,95, page non retrouvée/);
  assert.deepEqual(r.comparables.map((x) => [x.prix, x.recoupe]), [[62, false], [58, true], [60, true], [61, false]]);
});

test("un prix redonné toujours sans sa page ne compte pas deux fois", async () => {
  const sansPage = { ...reponse(c(58)), sources: [{ url: "https://autre.fr/1" }] };
  const r = await analyserMarche({ objet, demander: scenario(sansPage, sansPage).demander });
  assert.deepEqual([r.comparables.length, r.tours[1].nouveaux, r.arret], [1, 0, "rien_de_nouveau"]);
});

test("ce qu'un tour a appris reste, même si le suivant n'en dit rien", async () => {
  const s = scenario(avec({ precision: "Version de 1995" }, c(58)), avec({ demande: "", precision: "", remarque: "Copies fréquentes" }, c(60), c(62), c(61)));
  const { demande, precision, remarque } = await analyserMarche({ objet, demander: s.demander });
  assert.deepEqual([demande, precision, remarque], ["forte", "Version de 1995", "Copies fréquentes"]);
  assert.match(s.appels[1].consigne, /« precision » : Version de 1995/, "la suite de la recherche sait ce qui est déjà noté");
});

test("jamais plus de trois tours, quoi qu'il arrive", async () => {
  const s = scenario(() => reponse(c(5 + numero * 40, "annonce", { url: `https://inconnu.fr/${numero + 1}` })));
  const r = await analyserMarche({ objet, demander: s.demander });
  assert.equal(s.appels.length, 3);
  assert.equal(new Set(r.tours.map((t) => t.strategie)).size, 3, "la même recherche n'est jamais refaite");
  assert.deepEqual([r.arret, r.erreur], ["tours_max", null]);
  assert.ok(r.prix);
});

test("que des annonces, même après avoir cherché des ventes : plus de piste, on le dit", async () => {
  const annonces = (...prix) => reponse(...prix.map((p) => c(p, "annonce")));
  const r = await analyserMarche({ objet, demander: scenario(annonces(70, 72, 75, 78, 80), annonces(74, 76)).demander });
  assert.deepEqual([r.arret, r.erreur, r.tours.map((t) => t.strategie)], ["plus_de_piste", null, ["exacte", "ventes"]]);
});

test("un tour qui n'apporte rien de nouveau arrête la boucle", async () => {
  const unique = c(58);
  const s = scenario(reponse(unique), reponse(unique), reponse(c(60)));
  const r = await analyserMarche({ objet, demander: s.demander });
  assert.equal(s.appels.length, 2);
  assert.equal(r.arret, "rien_de_nouveau");
});

test("première recherche vide : on tente encore une fois plus large, pas davantage", async () => {
  const s = scenario(reponse(), reponse(), reponse(c(60)));
  const r = await analyserMarche({ objet, demander: s.demander });
  assert.equal(s.appels.length, 2);
  assert.equal(r.arret, "rien_de_nouveau");
  assert.equal(r.prix.origine, "estimation");
  assert.ok(r.confiance <= 45);
});

test("recherche en panne : on ne relance pas pour rien, on le dit, et le premier prix reste", async () => {
  const s = scenario(avec({ recherche: "en_panne" }), reponse(c(60)));
  const r = await analyserMarche({ objet, demander: s.demander });
  assert.equal(s.appels.length, 1);
  assert.equal(r.arret, "erreur");
  assert.equal(r.erreur.code, "recherche_en_panne");
  assert.equal(r.prix.juste, 60);
});

test("recherche en panne au deuxième tour : les prix du premier restent", async () => {
  const s = scenario(reponse(c(58)), avec({ recherche: "en_panne" }));
  const r = await analyserMarche({ objet, demander: s.demander });
  assert.equal(s.appels.length, 2);
  assert.equal(r.erreur.code, "recherche_en_panne");
  assert.equal(r.comparables.length, 1);
  assert.equal(r.prix.origine, "marche");
});

test("le tour suivant reçoit les prix relevés et les recherches déjà faites", async () => {
  const premier = c(78, "annonce", { titre: "Cocotte rouge" });
  const s = scenario(avec({ requetes: ["cocotte creuset 24 prix"] }, premier), avec({ requetes: ["le creuset dutch oven sold"] }, c(75, "annonce"), c(80, "annonce")), reponse(c(61), c(62)));
  await analyserMarche({ objet, demander: s.demander });
  assert.match(s.appels[1].consigne, /1\. Cocotte rouge, 78 €, en annonce/);
  assert.match(s.appels[1].consigne, /cocotte creuset 24 prix/);
  assert.match(s.appels[2].consigne, /cocotte creuset 24 prix ; le creuset dutch oven sold/, "le troisième tour sait tout ce que les deux premiers ont cherché");
});

test("un prix reconnu comme étranger à l'objet est mis de côté, pas compté", async () => {
  const s = scenario(reponse(c(15), c(20), c(70), c(95), c(120)), avec({ a_ecarter: [1, 2, 99] }, c(92), c(97)));
  const r = await analyserMarche({ objet, demander: s.demander });
  assert.equal(r.tours[1].strategie, "preciser");
  assert.deepEqual(r.prix.ecartes.map((x) => x.prix), [15, 20]);
  assert.equal(r.tours[1].ecartes, 2, "le numéro 99 n'existe pas : il ne compte pas");
  assert.ok(r.prix.juste >= 75 && r.prix.juste <= 100, `juste = ${r.prix.juste}`);
  assert.equal(r.comparables.length, 7, "rien n'est effacé, l'utilisateur peut vérifier");
  assert.equal(r.arret, "controles_ok");
});

test("écarter des prix compte comme un progrès, même sans nouveau prix", async () => {
  const s = scenario(reponse(c(15), c(20), c(70), c(95), c(120)), avec({ a_ecarter: [1, 2] }));
  const r = await analyserMarche({ objet, demander: s.demander });
  assert.equal(r.arret, "controles_ok");
  assert.equal(r.tours[1].ecartes, 2);
});

test("après des prix écartés, la recherche continue tant qu'un contrôle rate, et ne les redemande pas", async () => {
  const s = scenario(reponse(c(15, "annonce"), c(60, "annonce"), c(300, "annonce")), avec({ a_ecarter: [1, 3] }), avec({ a_ecarter: [1, 3] }, c(62), c(58)));
  const r = await analyserMarche({ objet, demander: s.demander });
  assert.equal(s.appels.length, 3, "écarter est un progrès : on ne s'arrête pas là");
  assert.match(s.appels[2].consigne, /15 €, en annonce, ressemblance 0,95, déjà écarté/);
  assert.deepEqual(r.tours.map((t) => t.ecartes), [0, 2, 0], "un prix déjà écarté ne compte pas deux fois");
});

test("plusieurs exemplaires : la boucle compte le prix du lot entier", async () => {
  const s = scenario(reponse());
  const r = await analyserMarche({ objet: { ...objet, quantite: 6, estimation: null }, reference: { revente: [1, 2, 4], fiab: "A" }, demander: s.demander });
  assert.equal(r.prix.juste, 12);
});

test("arrêt demandé : on rend ce qu'on a déjà trouvé", async () => {
  const s = scenario(reponse(c(58)), erreur("cancelled"));
  const r = await analyserMarche({ objet, demander: s.demander });
  assert.equal(r.arret, "annule");
  assert.equal(r.erreur, null);
  assert.equal(r.comparables.length, 1);
  assert.ok(r.prix.juste > 0);
});

test("signal déjà coupé : aucun appel n'est fait", async () => {
  const s = scenario(reponse(c(58)));
  const r = await analyserMarche({ objet, demander: s.demander, signal: AbortSignal.abort() });
  assert.equal(s.appels.length, 0);
  assert.equal(r.arret, "annule");
});

test("quota épuisé : erreur signalée, prix de secours conservé, pas de nouvel essai", async () => {
  const s = scenario(erreur("rate_limited"));
  const r = await analyserMarche({ objet, demander: s.demander });
  assert.equal(s.appels.length, 1);
  assert.equal(r.arret, "erreur");
  assert.equal(r.erreur.code, "rate_limited");
  assert.equal(r.prix.juste, 60);
});

test("réponse illisible : le tour est perdu mais la boucle continue, sans dépasser la limite", async () => {
  const s = scenario({ texte: "Je n'ai rien trouvé, désolé." }, reponse(c(58), c(60), c(62)));
  const r = await analyserMarche({ objet, demander: s.demander });
  assert.equal(s.appels.length, 2);
  assert.equal(r.arret, "controles_ok");
});

test("une dernière réponse illisible se dit, au lieu de passer pour une recherche finie", async () => {
  const jamaisLisible = scenario({ texte: "non" });
  const r = await analyserMarche({ objet, demander: jamaisLisible.demander });
  assert.ok(jamaisLisible.appels.length <= 3);
  assert.deepEqual([r.arret, r.erreur.code, r.prix.juste], ["erreur", "json_invalide", 60]);
  const auDebut = scenario(reponse(c(58), c(62)), { texte: "non" }, { texte: "non" });
  const s = await analyserMarche({ objet, demander: auDebut.demander });
  assert.deepEqual([s.arret, s.erreur.code, s.comparables.length], ["erreur", "json_invalide", 2], "les prix trouvés avant restent");
  const auTroisieme = await analyserMarche({ objet, demander: scenario(reponse(c(15, "annonce")), reponse(c(300, "annonce")), { texte: "non" }).demander });
  assert.deepEqual([auTroisieme.tours.length, auTroisieme.arret, auTroisieme.erreur.code], [3, "erreur", "json_invalide"]);
});

test("chaque étape est annoncée à l'interface", async () => {
  const s = scenario(reponse(c(58)), reponse(c(60), c(62), c(66)));
  const vus = [];
  await analyserMarche({ objet, demander: s.demander, surEvenement: (e) => vus.push(e.type) });
  assert.deepEqual(vus, ["recherche", "bilan", "recherche", "bilan"]);
});

test("les contrôles non évaluables ne sont ni bons ni mauvais", () => {
  const prix = calculerPrix({ comparables: [], estimation: objet.estimation });
  const bilan = Object.fromEntries(controler({ identification: 85, prix }).map((x) => [x.id, x.ok]));
  assert.deepEqual(bilan, { identification: true, preuves: false, accord: null, ventes: null, coherence: null, sources: null });
});

test("la confiance dépend des preuves et ne dépasse jamais la reconnaissance de l'objet", () => {
  const ventes = [58, 60, 62, 61, 59].map((p) => ({ prix: p, statut: "vendu", ressemblance: 1, recoupe: true }));
  const note = (identification, comparables, plus = {}) => {
    const prix = calculerPrix({ comparables, estimation: objet.estimation, ...plus });
    return calculerConfiance({ identification, prix, controles: controler({ identification, prix }), reference: plus.reference });
  };
  assert.ok(note(95, ventes) >= 85);
  assert.ok(note(30, ventes) <= 45);
  assert.ok(note(95, []) <= 45);
  assert.ok(note(95, [], { reference: { revente: [35, 60, 110], fiab: "A" } }) > note(95, []));
  assert.ok(note(95, ventes) > note(95, ventes.map((v) => ({ ...v, recoupe: false }))));
});

test("des prix trop peu ressemblants ne suffisent pas", () => {
  const vagues = [58, 60, 62].map((p) => ({ prix: p, statut: "annonce", ressemblance: 0.5, recoupe: true }));
  const prix = calculerPrix({ comparables: vagues, estimation: objet.estimation });
  assert.equal(controler({ identification: 90, prix }).find((x) => x.id === "preuves").ok, false);
});

test("une contradiction avec notre repère fait baisser la confiance", () => {
  const note = (ventes, confirme) => {
    const prix = calculerPrix({ comparables: ventes.map((p) => ({ prix: p, statut: "vendu", ressemblance: 1, recoupe: true })), estimation: objet.estimation });
    return calculerConfiance({ identification: 90, prix, controles: controler({ identification: 90, prix, confirme }) });
  };
  assert.ok(note([300, 305, 310], false) < note([300, 305, 310], true));
  assert.ok(note([300], false) < note([300], true), "même quand il n'y a qu'une vente");
});

test("une cote de site spécialisé vaut une vente conclue", () => {
  const prix = calculerPrix({ comparables: [58, 60, 62].map((p) => ({ prix: p, statut: "cote", ressemblance: 1, recoupe: true })) });
  assert.equal(controler({ identification: 90, prix }).find((x) => x.id === "ventes").ok, true);
});

test("un contrôle raté empêche un prix d'être dit « solide » ; sans page retrouvée, il reste « fragile »", () => {
  const niveau = (identification, prix, estimation = { bas: 50, juste: 60, haut: 70 }, recoupe = true) => {
    const p = calculerPrix({ comparables: Array.from({ length: 8 }, (_, i) => ({ prix: prix + i / 10, statut: "vendu", ressemblance: 1, recoupe })), estimation });
    return niveauConfiance(calculerConfiance({ identification, prix: p, controles: controler({ identification, prix: p }) }));
  };
  assert.equal(niveau(95, 60), "solide");
  assert.equal(niveau(59, 60), "correcte", "objet pas reconnu avec certitude");
  assert.equal(niveau(95, 300), "correcte", "loin de notre repère");
  assert.equal(niveau(95, 60, undefined, false), "fragile");
});

test("des prix qui vont au moins du simple au quintuple ne donnent qu'un prix fragile", () => {
  const niveau = (...montants) => {
    const prix = calculerPrix({ comparables: montants.map((p) => ({ prix: p, statut: "vendu", ressemblance: 1, recoupe: true })), estimation: objet.estimation });
    return niveauConfiance(calculerConfiance({ identification: 95, prix, controles: controler({ identification: 95, prix }) }));
  };
  assert.deepEqual([niveau(8, 9, 10, 348, 515, 624), niveau(8, 30, 110), niveau(30, 60, 110), niveau(58, 60, 62)], ["fragile", "fragile", "correcte", "solide"]);
});

test("on n'use pas de recherche pour un objet à trois sous, sauf doute ou objet ancien", () => {
  assert.equal(vautLaRecherche({ ...objet, confiance: 90 }, { bas: 1, juste: 3, haut: 5 }), false);
  assert.equal(vautLaRecherche({ ...objet, confiance: 90 }, { bas: 20, juste: 40, haut: 60 }), true);
  assert.equal(vautLaRecherche({ ...objet, ancien: true, confiance: 80 }, { bas: 1, juste: 3, haut: 5 }), true);
  assert.equal(vautLaRecherche({ ...objet, confiance: 80 }, { bas: 1, juste: 3, haut: 5 }), false);
  assert.equal(vautLaRecherche(objet, null), true);
});
