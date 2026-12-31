import { test } from "node:test";
import assert from "node:assert/strict";
import { Enquete, objetDepuisFiche } from "../app/js/coeur/enquete.js";
import { creerIndex } from "../app/js/coeur/cote.js";

const fiche = { id: "cocotte-fonte", nom: "Cocotte en fonte émaillée", cat: "cuisine", mots: ["cocotte", "fonte", "le creuset"], achat: [5, 15], revente: [35, 55, 110], envoi: "lourd", canaux: ["leboncoin"], fiab: "A", alerte: null, verifier: ["Regarde l'émail au fond"], pieges: [] };
const index = creerIndex([fiche]);
const reglages = { coef: 2, beneficeMin: 5, rechercheAuto: true };
const photo = (nom = "photo-1") => ({ blob: nom, largeur: 1200, hauteur: 900 });

const objetBrut = (o = {}) => ({ nom: "Cocotte Le Creuset 24 cm", categorie: "cuisine", marque: "Le Creuset", modele: "24", etat: "bon", confiance: 88, estimation: { bas: 40, juste: 60, haut: 100 }, envoi: "lourd", fiche: "Cocotte en fonte émaillée", cadre: [100, 100, 700, 800], ...o });
const reconnu = (...objets) => ({ texte: JSON.stringify({ objets }) });
const ventes = (prix, site = "ebay.fr") => ({
  texte: JSON.stringify({ comparables: prix.map((p, i) => ({ titre: `Cocotte ${p}`, prix: p, statut: "vendu", etat: "bon", ressemblance: 1, site, url: `https://${site}/${p}-${i}` })), demande: "forte", recherche: "faite", precision: "Diamètre 24", remarque: "" }),
  sources: prix.map((p, i) => ({ url: `https://${site}/${p}-${i}` })),
});

/** Faux Claude : rend les réponses dans l'ordre et note ce qu'on lui a demandé. */
function fauxClaude(...reponses) {
  const appels = [];
  const demander = async (consigne, options = {}) => {
    appels.push({ consigne, ...options });
    const r = reponses.shift();
    if (typeof r === "function") return r(options);
    if (r?.code) throw r;
    return r;
  };
  return { demander, appels };
}
const enquete = (depart, claude, plus = {}) => {
  let changements = 0;
  const e = new Enquete(depart, { demander: claude?.demander ?? null, web: true, index, reglages, surChangement: () => { changements++; }, ...plus });
  return { e, changements: () => changements };
};

test("une photo suit tout le chemin : reconnaissance, recherche, contrôles, prix", async () => {
  const claude = fauxClaude(reconnu(objetBrut()), ventes([55, 58, 60, 62, 65]));
  const { e, changements } = enquete({ photos: [photo()], prixDemande: 10 }, claude);
  await e.demarrer();
  assert.equal(e.etape, "fini");
  assert.equal(e.arret, "controles_ok");
  assert.equal(e.objet.nom, "Cocotte Le Creuset 24 cm");
  assert.equal(e.reference.id, "cocotte-fonte");
  assert.equal(e.bilan.prix.origine, "marche");
  assert.equal(e.comparables.length, 5);
  assert.deepEqual(e.infos, { demande: "forte", precision: "Diamètre 24", remarque: null });
  assert.deepEqual(e.journal, [{ tour: 1, strategie: "exacte", enCours: false, nouveaux: 5, ecartes: 0, illisible: false, confirme: false }]);
  assert.deepEqual(claude.appels[0].images, ["photo-1"]);
  assert.match(claude.appels[0].consigne, /^Cocotte en fonte émaillée$/m);
  assert.equal(claude.appels[1].web, true);
  assert.ok(changements() >= 4, "l'écran est prévenu à chaque étape");
});

test("le premier prix s'affiche avant la recherche", async () => {
  let pendant;
  const claude = fauxClaude(reconnu(objetBrut()), () => { pendant = { etape: e.etape, prix: e.bilan.prix, journal: structuredClone(e.journal) }; return ventes([60, 61, 62]); });
  const { e } = enquete({ photos: [photo()] }, claude);
  await e.demarrer();
  assert.equal(pendant.etape, "recherche");
  assert.equal(pendant.prix.juste, 60);
  assert.deepEqual(pendant.journal, [{ tour: 1, strategie: "exacte", enCours: true }]);
});

test("le prix lu sur l'étiquette du vendeur sert de prix demandé, sauf si on en a déjà écrit un", async () => {
  const lancer = async (prixDemande, prix_affiche) => {
    const { e } = enquete({ photos: [photo()], prixDemande }, fauxClaude(reconnu(objetBrut({ prix_affiche }))), { web: false });
    await e.demarrer();
    return e.prixDemande;
  };
  assert.equal(await lancer(undefined, 5), 5);
  assert.equal(await lancer(8, 5), 8);
  assert.equal(await lancer(0, 5), 0, "gratuit, c'est un prix");
  assert.equal(await lancer(undefined, null), undefined);
});

test("les noms apparaissent pendant que Claude écrit", async () => {
  const claude = fauxClaude(({ surTexte }) => { surTexte('{"objets":[{"nom":"Vase"},{"nom":"Lam'); vus = [...e.enVue]; return reconnu(objetBrut({ confiance: 95, estimation: { bas: 1, juste: 2, haut: 3 }, fiche: null })); });
  let vus;
  const { e } = enquete({ photos: [photo()] }, claude);
  await e.demarrer();
  assert.deepEqual(vus, ["Vase"]);
});

test("un objet courant qui ne vaut rien ne déclenche pas de recherche, sauf si on insiste", async () => {
  const claude = fauxClaude(reconnu(objetBrut({ nom: "Verre à moutarde", confiance: 90, fiche: null, estimation: { bas: 0.5, juste: 1, haut: 2 } })), ventes([1, 1, 2]));
  const { e } = enquete({ photos: [photo()] }, claude);
  await e.demarrer();
  assert.equal(e.etape, "fini");
  assert.equal(e.arret, null);
  assert.equal(claude.appels.length, 1);
  await e.chercher();
  assert.equal(claude.appels.length, 2);
  assert.equal(e.comparables.length, 3);
});

test("objet à peine deviné : on demande d'abord une photo utile, sans gaspiller de recherche", async () => {
  const claude = fauxClaude(reconnu(objetBrut({ confiance: 30, photo_utile: "le dessous, pour lire la marque" })));
  const { e } = enquete({ photos: [photo()] }, claude);
  await e.demarrer();
  assert.equal(claude.appels.length, 1);
  assert.equal(e.objet.photoUtile, "le dessous, pour lire la marque");
});

test("la recherche automatique se coupe dans les réglages, ou si le web manque", async () => {
  for (const plus of [{ reglages: { ...reglages, rechercheAuto: false } }, { web: false }]) {
    const claude = fauxClaude(reconnu(objetBrut()));
    const { e } = enquete({ photos: [photo()] }, claude, plus);
    await e.demarrer();
    assert.equal(e.etape, "fini");
    assert.equal(claude.appels.length, 1);
  }
});

test("aucun objet sur la photo", async () => {
  const { e } = enquete({ photos: [photo()] }, fauxClaude(reconnu()));
  await e.demarrer();
  assert.equal(e.etape, "vide");
});

test("une erreur de reconnaissance garde la photo et permet de réessayer", async () => {
  const claude = fauxClaude({ code: "rate_limited" }, { texte: "désolé, je ne sais pas" }, reconnu(objetBrut()), ventes([60, 61, 62]));
  const { e } = enquete({ photos: [photo()] }, claude);
  await e.demarrer();
  assert.equal(e.etape, "erreur");
  assert.equal(e.erreur.code, "rate_limited");
  await e.demarrer();
  assert.equal(e.erreur.code, "json_invalide");
  await e.demarrer();
  assert.equal(e.etape, "fini");
  assert.equal(e.erreur, null);
  assert.equal(claude.appels[0].neuf, false);
  assert.equal(claude.appels[1].neuf, true, "un nouvel essai ne doit pas relire la réponse en mémoire");
});

test("une erreur pendant la recherche garde le premier prix", async () => {
  const claude = fauxClaude(reconnu(objetBrut()), { code: "web_search_unavailable" }, ventes([60, 61, 62]));
  const { e } = enquete({ photos: [photo()] }, claude);
  await e.demarrer();
  assert.equal(e.etape, "fini");
  assert.equal(e.arret, "erreur");
  assert.equal(e.erreur.code, "web_search_unavailable");
  assert.equal(e.bilan.prix.juste, 60);
  assert.equal(e.journal.at(-1).enCours, false);
  await e.chercher();
  assert.equal(e.erreur, null);
  assert.equal(e.arret, "controles_ok");
  assert.equal(claude.appels[2].neuf, true);
});

test("relancer une recherche qui échoue ou qu'on arrête ne perd pas les prix déjà trouvés", async () => {
  const panne = { code: "rate_limited" };
  for (const suite of [[panne], [ventes([]), ventes([]), ventes([])], [jamais], [ventes([70]), panne], [ventes([70]), jamais]]) {
    const { e } = enquete({ photos: [photo()] }, fauxClaude(reconnu(objetBrut()), ventes([55, 58, 60, 62, 65]), ...suite));
    await e.demarrer();
    const avant = structuredClone({ prix: e.bilan.prix, comparables: e.comparables, infos: e.infos, journal: e.journal });
    const travail = e.chercher();
    if (suite.at(-1) === jamais) { while (e.journal.length < suite.length) await new Promise((ok) => setImmediate(ok)); e.arreter(); }
    await travail;
    assert.deepEqual({ prix: e.bilan.prix, comparables: e.comparables, infos: e.infos, journal: e.journal }, avant);
    assert.deepEqual([e.etape, e.arret], ["fini", "controles_ok"]);
    assert.equal(e.erreur?.code ?? null, suite.at(-1).code ?? null, "l'échec se dit quand même");
  }
});

test("pendant une relance, les prix déjà trouvés restent à l'écran et sauvés, avec leur journal", async () => {
  let lacher;
  const claude = fauxClaude(reconnu(objetBrut()), ventes([55, 58, 60, 62, 65]), ventes([]), () => new Promise((ok) => { lacher = () => ok(ventes([70, 71, 72])); }));
  const { e } = enquete({ photos: [photo()] }, claude);
  await e.demarrer();
  const avant = structuredClone({ prix: e.bilan.prix, comparables: e.comparables, copie: e.instantane() });
  const travail = e.chercher();
  while (!lacher) await new Promise((ok) => setImmediate(ok));
  assert.deepEqual([e.etape, e.journal.map((t) => t.enCours)], ["recherche", [false, true]], "l'avancement est celui de la nouvelle recherche");
  assert.deepEqual({ prix: e.bilan.prix, comparables: e.comparables, copie: e.instantane() }, { ...avant, copie: { ...avant.copie, arret: "coupee" } });
  lacher();
  await travail;
  assert.deepEqual([e.comparables.map((c) => c.prix), e.journal.length], [[70, 71, 72], 2]);
});

test("une panne imprévue pendant la recherche ne bloque pas l'écran", async () => {
  let panne = true;
  const { e } = enquete({ objet: objetDepuisFiche(fiche) }, fauxClaude(ventes([60, 61, 62])), { surChangement: () => { if (panne && e.journal.length) { panne = false; throw new TypeError("imprévu"); } } });
  await e.chercher();
  assert.deepEqual([e.etape, e.arret, e.erreur.message, e.bilan.prix.juste], ["fini", "erreur", "imprévu", 55]);
});

test("une recherche relancée qui aboutit remplace les anciens prix, même par moins de prix", async () => {
  const { e } = enquete({ photos: [photo()] }, fauxClaude(reconnu(objetBrut()), ventes([55, 58, 60, 62, 65]), ventes([70, 71, 72])));
  await e.demarrer();
  await e.chercher();
  assert.deepEqual(e.comparables.map((c) => c.prix), [70, 71, 72]);
});

test("une relance qui trouve moins bien ne remplace pas de vraies ventes, et le dit", async () => {
  const site = (prix, plus) => { const r = ventes(prix); const lu = JSON.parse(r.texte); return { ...r, texte: JSON.stringify({ ...lu, comparables: lu.comparables.map((c) => ({ ...c, ...plus })) }) }; };
  const introuvables = { ...ventes([20, 21, 22, 23]), sources: [{ url: "https://autre.fr/1" }] };
  const suite = async (...puis) => {
    const { e } = enquete({ photos: [photo()] }, fauxClaude(reconnu(objetBrut()), ventes([118, 119, 120, 121, 122, 123]), ...puis));
    await e.demarrer();
    const vaine = await e.chercher();
    return [e.comparables.length, e.bilan.prix.juste, vaine];
  };
  const rien = ventes([]);
  assert.deepEqual(await suite(ventes([14]), rien, rien), [6, 120, true], "une seule vente contre six");
  assert.deepEqual(await suite(site([19], { statut: "neuf" }), rien, rien), [6, 120, true], "un prix du neuf");
  assert.deepEqual(await suite(introuvables, rien, rien), [6, 120, true], "des pages introuvables");
  assert.deepEqual(await suite(introuvables, { code: "upstream_error" }), [6, 120, false], "coupée : l'erreur suffit à le dire");
  assert.deepEqual(await suite(rien, rien, rien), [6, 120, true]);
  assert.deepEqual((await suite(ventes([98, 100, 102]))).slice(0, 1), [3], "trois ventes fraîches suffisent");
  const { e } = enquete({ photos: [photo()] }, fauxClaude(reconnu(objetBrut()), ventes([58]), rien, ventes([62, 64]), rien, rien));
  await e.demarrer();
  assert.deepEqual([await e.chercher(), e.comparables.map((c) => c.prix)], [false, [62, 64]], "il n'y en avait qu'une : deux font mieux");
});

test("de simples annonces ne font pas oublier des ventes conclues, sauf si l'ensemble est plus fiable", async () => {
  const annonces = (...prix) => { const r = ventes(prix, "leboncoin.fr"); return { ...r, texte: r.texte.replaceAll('"vendu"', '"annonce"') }; };
  const rien = ventes([]);
  const relancer = async (avant, puis, geste = (e) => e.chercher()) => {
    const { e } = enquete({ photos: [photo("a")] }, fauxClaude(reconnu(objetBrut()), ...avant, ...puis));
    await e.demarrer();
    await geste(e);
    return [e.comparables.map((c) => c.prix), e.arret];
  };
  const trois = [ventes([58, 60, 62])];
  assert.deepEqual(await relancer(trois, [annonces(140, 150, 160), rien, rien]), [[58, 60, 62], "controles_ok"]);
  assert.deepEqual(await relancer(trois, [annonces(70, 72, 75, 78, 80, 82), rien, rien]), [[58, 60, 62], "controles_ok"], "même deux fois plus d'annonces");
  const uneAutrePhoto = (e) => e.completer({ photo: photo("b") });
  assert.deepEqual(await relancer(trois, [reconnu(objetBrut()), annonces(140, 150, 160), { code: "upstream_error" }], uneAutrePhoto), [[58, 60, 62], "controles_ok"], "après une photo du même objet");
  assert.deepEqual((await relancer([ventes([58, 60]), rien, rien], [annonces(70, 75, 80), rien, rien]))[0], [58, 60], "deux ventes suffisent");
  assert.deepEqual((await relancer([ventes([60]), rien, rien], [annonces(70, 75, 80), rien, rien]))[0], [70, 75, 80], "une seule vente pèse moins que trois annonces");
  assert.deepEqual((await relancer(trois, [annonces(70, 75, 80), ventes([64]), rien]))[0], [70, 75, 80, 64], "des annonces et une vente toute fraîche : la relance l'emporte");
  const cote = (...prix) => { const r = ventes(prix); return { ...r, texte: r.texte.replaceAll('"vendu"', '"cote"') }; };
  assert.deepEqual((await relancer([cote(58, 60, 62)], [annonces(140, 150, 160), rien, rien]))[0], [58, 60, 62], "la cote d'un guide compte comme une vente");
  assert.deepEqual((await relancer([annonces(70, 72, 75, 78, 80), rien, rien], [annonces(74, 76, 81), rien, rien]))[0], [74, 76, 81], "annonces contre annonces : les plus fraîches");
});

test("recherche coupée par une photo ou une précision de plus : les prix gardés ne passent pas pour vérifiés", async () => {
  const suites = { "réseau coupé": { code: "upstream_error" }, "rien reconnu": reconnu(), "nouvelle recherche en panne": [reconnu(objetBrut()), { code: "upstream_error" }] };
  for (const [cas, suite] of Object.entries(suites)) {
    const { e } = enquete({ photos: [photo("a")] }, fauxClaude(reconnu(objetBrut()), ventes([62]), jamais, ...[suite].flat()));
    const travail = e.demarrer();
    while (e.journal.length < 2) await new Promise((ok) => setImmediate(ok));
    await e.completer({ photo: photo("b") });
    await travail;
    assert.deepEqual([e.comparables.length, e.arret, e.instantane().arret], [1, "coupee", "coupee"], cas);
  }
});

test("une relance menée jusqu'au bout efface l'ancienne interruption, même sans rien trouver de mieux", async () => {
  const rien = ventes([]);
  const enDeuxieme = async (e) => { while (e.journal.length < 2) await new Promise((ok) => setImmediate(ok)); };
  const coupures = {
    erreur: [[{ code: "upstream_error" }]],
    annule: [[jamais], async (e) => { await enDeuxieme(e); e.arreter(); }],
    coupee: [[jamais, { code: "upstream_error" }], async (e) => { await enDeuxieme(e); await e.completer({ photo: photo("b") }); }],
  };
  for (const [arret, [suite, couper]] of Object.entries(coupures)) {
    const { e } = enquete({ photos: [photo()] }, fauxClaude(reconnu(objetBrut()), ventes([62, 70]), ...suite, rien, rien, rien));
    const travail = e.demarrer();
    await couper?.(e);
    await travail;
    assert.equal(e.arret, arret);
    assert.equal(await e.chercher(), true);
    assert.deepEqual([e.comparables.map((c) => c.prix), e.arret, e.erreur], [[62, 70], "rien_de_nouveau", null]);
  }
});

test("un objet interdit à la vente ne lance aucune recherche de prix", async () => {
  const interdite = creerIndex([{ ...fiche, alerte: { niveau: "interdit", texte: "Ivoire" } }]);
  for (const [objet, plus] of [[objetBrut({ alerte: { niveau: "interdit", texte: "Contrefaçon évidente." } }), {}], [objetBrut(), { index: interdite }]]) {
    const claude = fauxClaude(reconnu(objet));
    const { e } = enquete({ photos: [photo()] }, claude, plus);
    await e.demarrer();
    assert.equal(claude.appels.length, 1);
    assert.deepEqual([e.etape, e.peutChercher], ["fini", false]);
  }
});

test("table : une réponse coupée garde les objets complets, et le dit", async () => {
  const entier = JSON.stringify({ objets: [objetBrut(), objetBrut({ nom: "Verres" }), objetBrut({ nom: "Lampe" })] });
  const { e } = enquete({ photos: [photo()], mode: "table" }, fauxClaude({ texte: entier.slice(0, -40) }));
  await e.demarrer();
  assert.deepEqual([e.etape, e.objets.length, e.incomplet], ["table", 2, true]);
  assert.equal(Enquete.restaurer(JSON.parse(JSON.stringify(e.instantane())), { index, reglages }).incomplet, true);
});

test("table : plusieurs objets chiffrés, sans recherche web", async () => {
  const claude = fauxClaude(reconnu(objetBrut({ nom: "Verres", fiche: null, estimation: { bas: 2, juste: 4, haut: 6 } }), objetBrut(), objetBrut({ nom: "Mystère", fiche: null, estimation: null })));
  const { e } = enquete({ photos: [photo()], mode: "table" }, claude);
  await e.demarrer();
  assert.equal(e.etape, "table");
  assert.deepEqual(e.objets.map((o) => [o.objet.nom, o.bilan.prix?.juste]), [["Verres", 4], ["Cocotte Le Creuset 24 cm", 60], ["Mystère", undefined]]);
  assert.equal(e.incomplet, false);
  assert.equal(claude.appels.length, 1);
});

test("un objet choisi sur la table garde son premier prix pendant qu'on le regarde de près", async () => {
  let pendant;
  const claude = fauxClaude(() => { pendant = { etape: e.etape, prix: e.bilan.prix.juste }; return reconnu(objetBrut({ nom: "Cocotte ronde rouge" })); }, ventes([60, 61, 62]));
  const { e } = enquete({ photos: [photo("zoom")], objet: enqueteObjet() }, claude);
  await e.demarrer();
  assert.deepEqual(pendant, { etape: "reconnaissance", prix: 55 });
  assert.equal(e.objet.nom, "Cocotte ronde rouge");
});
function enqueteObjet() { return { ...objetDepuisFiche(fiche) }; }

test("si le gros plan n'aide pas, on garde ce qu'on savait déjà", async () => {
  for (const reponse of [reconnu(), { code: "upstream_error" }]) {
    const claude = fauxClaude(reponse);
    const { e } = enquete({ photos: [photo("zoom")], objet: enqueteObjet() }, claude);
    await e.demarrer();
    assert.equal(e.etape, "fini");
    assert.equal(e.objet.nom, "Cocotte en fonte émaillée");
    assert.equal(e.bilan.prix.juste, 55);
  }
});

test("arrêter pendant la reconnaissance, puis pendant la recherche", async () => {
  const jusquAuStop = ({ signal }) => new Promise((_, ko) => signal.addEventListener("abort", () => ko({ code: "cancelled" })));
  const un = enquete({ photos: [photo()] }, fauxClaude(jusquAuStop)).e;
  const attente = un.demarrer();
  un.arreter();
  await attente;
  assert.equal(un.etape, "arretee");
  assert.equal(un.erreur, null);

  const deux = enquete({ photos: [photo()] }, fauxClaude(reconnu(objetBrut()), jusquAuStop)).e;
  const suite = deux.demarrer();
  while (deux.etape !== "recherche") await new Promise((r) => setTimeout(r, 1));
  deux.arreter();
  await suite;
  assert.equal(deux.etape, "fini");
  assert.equal(deux.arret, "annule");
  assert.equal(deux.bilan.prix.juste, 60);
  assert.ok(deux.journal.every((t) => !t.enCours));
});

test("arrêter avant même que Claude soit joint", () => {
  const { e } = enquete({ photos: [photo()] }, fauxClaude());
  e.arreter();
  assert.equal(e.etape, "arretee");
  const dejaVu = enquete({ photos: [photo()], objet: enqueteObjet() }, fauxClaude()).e;
  dejaVu.arreter();
  assert.equal(dejaVu.etape, "fini", "un objet venu de la table garde son premier prix");
});

test("changer l'état corrige aussi la première estimation, sans rappeler Claude", async () => {
  const claude = fauxClaude(reconnu(objetBrut({ fiche: null, confiance: 95, estimation: { bas: 40, juste: 60, haut: 100 } })));
  const { e } = enquete({ photos: [photo()] }, claude, { web: false });
  await e.demarrer();
  assert.equal(e.bilan.prix.juste, 60);
  e.changerEtat("abime");
  assert.equal(e.objet.etat, "abime");
  assert.equal(e.bilan.prix.juste, 24);
  e.changerEtat("bon");
  assert.equal(e.bilan.prix.juste, 60);
  assert.equal(claude.appels.length, 1);
});

test("une photo de plus relance la reconnaissance et oublie les anciens prix", async () => {
  const claude = fauxClaude(reconnu(objetBrut({ confiance: 50 })), ventes([60, 61, 62]), reconnu(objetBrut({ nom: "Cocotte Staub 24 cm", confiance: 92, fiche: null })), ventes([90, 92, 95, 99]));
  const { e } = enquete({ photos: [photo("a")] }, claude);
  await e.demarrer();
  await e.completer({ photo: photo("b") });
  assert.deepEqual(claude.appels[2].images, ["a", "b"]);
  assert.equal(e.objet.nom, "Cocotte Staub 24 cm");
  assert.deepEqual(e.comparables.map((c) => c.prix), [90, 92, 95, 99]);
  assert.equal(e.journal.length, 1);
});

test("l'état choisi à la main reste après une photo de plus, et après un rechargement", async () => {
  const claude = fauxClaude(reconnu(objetBrut({ etat: "bon" })), reconnu(objetBrut({ etat: "tres_bon", estimation: { bas: 44, juste: 66, haut: 110 } })), reconnu(objetBrut({ etat: "bon" })));
  const { e } = enquete({ photos: [photo("a")] }, claude, { web: false });
  await e.demarrer();
  e.changerEtat("abime");
  const { juste } = e.bilan.prix;
  await e.completer({ photo: photo("b") });
  assert.equal(e.objet.etat, "abime", "celui qui tient l'objet en main sait mieux");
  assert.equal(e.bilan.prix.juste, juste, "66 € en très bon état, 60 € en bon état : le même prix une fois abîmé");
  const r = Enquete.restaurer(JSON.parse(JSON.stringify(e.instantane())), { demander: claude.demander, web: false, index, reglages, surChangement() {} });
  await r.completer({ photo: photo("c") });
  assert.equal(r.objet.etat, "abime");
});

test("une nouvelle photo relit l'étiquette, sans toucher au prix que tu as écrit", async () => {
  const suite = async (avant, apres, ecrit) => {
    const { e } = enquete({ photos: [photo("a")] }, fauxClaude(reconnu(objetBrut({ prix_affiche: avant })), reconnu(objetBrut({ prix_affiche: apres }))), { web: false });
    await e.demarrer();
    if (ecrit !== undefined) e.prixDemande = ecrit;
    await e.completer({ photo: photo("b") });
    return e.prixDemande;
  };
  assert.equal(await suite(1, 12), 12, "1 € pièce, douze pièces : la seconde photo corrige");
  assert.equal(await suite(null, 12), 12);
  assert.equal(await suite(5, null), 5, "la seconde photo ne montre plus l'étiquette");
  assert.equal(await suite(5, 12, 8), 8);
});

test("une précision qui ne change pas l'objet garde les prix trouvés, même si le réseau coupe ensuite", async () => {
  const suite = async (second, ...puis) => {
    const { e } = enquete({ photos: [photo("a")] }, fauxClaude(reconnu(objetBrut()), ventes([80, 82, 84]), reconnu(objetBrut(second)), ...puis));
    await e.demarrer();
    await e.completer({ description: "avec son couvercle" });
    return [e.etape, e.objet.nom, e.comparables.map((c) => c.prix), e.arret];
  };
  const coupe = { code: "upstream_error" };
  assert.deepEqual(await suite({}, coupe), ["fini", "Cocotte Le Creuset 24 cm", [80, 82, 84], "controles_ok"]);
  assert.deepEqual(await suite({ nom: "Cocotte ronde Le Creuset 24" }, coupe), ["fini", "Cocotte ronde Le Creuset 24", [80, 82, 84], "controles_ok"], "un mot du nom change, pas la marque ni le modèle");
  assert.deepEqual(await suite({ marque: "", modele: "" }, coupe), ["fini", "Cocotte Le Creuset 24 cm", [80, 82, 84], "controles_ok"], "le nom suffit quand la marque ne se lit plus");
  assert.deepEqual(await suite({ quantite: 2 }, coupe), ["fini", "Cocotte Le Creuset 24 cm", [], "erreur"], "les prix trouvés valaient pour une seule");
  assert.deepEqual(await suite({ nom: "Cocotte Staub", marque: "Staub" }, coupe), ["fini", "Cocotte Staub", [], "erreur"]);
  assert.deepEqual((await suite({}, ventes([90, 91, 92])))[2], [90, 91, 92], "sinon la nouvelle recherche l'emporte");
});

test("quelques mots du nom changent : même objet, mêmes prix ; une marque, un modèle, une taille ou une valeur qui change, non", async () => {
  const garde = async (premier, second) => {
    const vase = { nom: "Vase boule en verre bleu", categorie: "deco", marque: "", modele: "", taille: "", fiche: null };
    const { e } = enquete({ photos: [photo("a")] }, fauxClaude(reconnu(objetBrut({ ...vase, ...premier })), ventes([118, 120, 122]), reconnu(objetBrut({ ...vase, ...premier, ...second })), { code: "upstream_error" }));
    await e.demarrer();
    await e.completer({ description: "une précision" });
    return e.comparables.length === 3;
  };
  const praktica = { nom: "Appareil photo Praktica MTL 5 B", marque: "Praktica", modele: "MTL 5 B" };
  const cocotte = { nom: "Cocotte Le Creuset 24 cm", marque: "Le Creuset", modele: "24", taille: "24 cm" };
  for (const [premier, second] of [
    [{}, { nom: "Vase boule en verre bleu, 20 cm", taille: "20 cm" }],
    [{ taille: "environ 20 cm" }, { nom: "Vase en verre bleu soufflé", taille: "environ 25 cm" }],
    [praktica, { nom: "Reflex Praktica MTL 5 B avec objectif", modele: "MTL 5 B, objectif Pentacon 1.8/50" }],
    [{}, { estimation: { bas: 80, juste: 120, haut: 200 } }],
    [{}, { etat: "abime", estimation: { bas: 16, juste: 24, haut: 40 } }],
    [{ estimation: null }, {}],
  ]) assert.equal(await garde(premier, second), true, `${premier.nom ?? "vase"} puis ${JSON.stringify(second)}`);
  for (const [premier, second] of [
    [{}, { nom: "Vase boule Daum en verre bleu", marque: "Daum" }],
    [{}, { nom: "Carafe à vin" }],
    [cocotte, { nom: "Cocotte Le Creuset 28 cm", modele: "28", taille: "28 cm" }],
    [{ ...cocotte, nom: "Cocotte ronde", modele: "ronde" }, { taille: "28 cm" }],
    [{}, { nom: "Vase boule en verre bleu, réédition", estimation: { bas: 3, juste: 6, haut: 10 } }],
    [praktica, { estimation: { bas: 100, juste: 150, haut: 200 } }],
  ]) assert.equal(await garde(premier, second), false, `${premier.nom ?? "vase"} puis ${JSON.stringify(second)}`);
});

test("photo d'origine perdue après un rechargement : Claude sait quand même de quel objet on parle", async () => {
  const claude = fauxClaude(reconnu(objetBrut({ defauts: ["émail écaillé"], indices: ["marque lue dessous"] })), reconnu(objetBrut()), reconnu(objetBrut()));
  const { e } = enquete({ photos: [photo("a")] }, claude, { web: false });
  await e.demarrer();
  await e.completer({ description: "avec son couvercle" });
  assert.doesNotMatch(claude.appels[1].consigne, /déjà reconnu/, "la photo est là : un regard neuf vaut mieux");
  const r = Enquete.restaurer(JSON.parse(JSON.stringify(e.instantane())), { demander: claude.demander, web: false, index, reglages, surChangement() {} });
  await r.completer({ photo: photo("dessous") });
  const { consigne, images } = claude.appels[2];
  const variable = consigne.slice(consigne.indexOf("CETTE FOIS"));
  assert.deepEqual(images, ["dessous"]);
  for (const su of ["Cocotte Le Creuset 24 cm", "Marque : Le Creuset", "avec son couvercle"]) assert.ok(variable.includes(su), `${su} : ${variable}`);
});

test("table : deux voisins sur la même découpe sont demandés chacun par leur nom", async () => {
  const consigne = async (nom) => {
    const claude = fauxClaude(reconnu(objetBrut({ nom })));
    const { e } = enquete({ photos: [photo("zoom")], objet: { ...enqueteObjet(), nom, deLaCote: false } }, claude, { web: false });
    await e.demarrer();
    return claude.appels[0].consigne.split("CETTE FOIS")[1];
  };
  const [barbie, bratz] = [await consigne("Lot de 4 poupées Barbie"), await consigne("Lot de poupées Bratz")];
  assert.match(barbie, /Lot de 4 poupées Barbie/);
  assert.match(barbie, /pas ses voisins/);
  assert.match(bratz, /Lot de poupées Bratz/);
});

test("une photo ajoutée en pleine recherche, puis refusée : aucun tour ne reste « en cours »", async () => {
  const claude = fauxClaude(reconnu(objetBrut()), ventes([200, 210, 220]), jamais, { code: "upstream_error" });
  const { e } = enquete({ photos: [photo("a")] }, claude);
  const travail = e.demarrer();
  while (e.journal.length < 2) await new Promise((ok) => setImmediate(ok));
  await e.completer({ photo: photo("b") });
  await travail;
  assert.deepEqual([e.etape, e.journal.map((t) => [t.tour, t.enCours]), e.comparables.length], ["fini", [[1, false]], 3]);
});

test("une photo refusée pendant une relance : le journal et la conclusion des prix affichés reviennent", async () => {
  const claude = fauxClaude(reconnu(objetBrut()), ventes([55, 58, 60, 62, 65]), ventes([70]), jamais, { code: "upstream_error" });
  const { e } = enquete({ photos: [photo("a")] }, claude);
  await e.demarrer();
  const avant = structuredClone([e.comparables, e.journal, e.arret]);
  const relance = e.chercher();
  while (e.journal.length < 2) await new Promise((ok) => setImmediate(ok));
  await e.completer({ photo: photo("b") });
  await relance;
  assert.deepEqual([e.comparables, e.journal, e.arret], avant);
  assert.equal(e.erreur.code, "upstream_error");
});

test("un prix confirmé par un deuxième avis le reste : état corrigé, page rechargée, relance en cours", async () => {
  const claude = fauxClaude(reconnu(objetBrut()), ventes([300, 310, 320]), ventes([305, 315], "drouot.com"), jamais);
  const { e } = enquete({ photos: [photo()] }, claude);
  const confirme = (x) => /confirmé par un deuxième avis/.test(x.bilan.controles.find((c) => c.id === "coherence").texte);
  await e.demarrer();
  assert.ok(confirme(e));
  e.changerEtat("moyen");
  assert.ok(confirme(e), "état corrigé");
  assert.ok(confirme(Enquete.restaurer(JSON.parse(JSON.stringify(e.instantane())), { demander: null, web: false, index, reglages, surChangement() {} })), "page rechargée");
  const relance = e.chercher();
  e.changerEtat("bon");
  assert.ok(confirme(e), "relance en cours");
  e.arreter();
  await relance;
});

test("ce que Claude écrit encore après un arrêt n'apparaît plus", async () => {
  let ecrire;
  const { e } = enquete({ photos: [photo()] }, fauxClaude((options) => { ecrire = options.surTexte; return jamais(options); }));
  const travail = e.demarrer();
  e.arreter();
  await travail;
  ecrire('{"objets":[{"nom":"Vase"}');
  assert.deepEqual(e.enVue, []);
});

test("trois photos au plus : la première et les deux dernières", async () => {
  const claude = fauxClaude(...Array.from({ length: 4 }, () => reconnu(objetBrut())));
  const { e } = enquete({ photos: [photo("a")] }, claude, { web: false });
  await e.demarrer();
  for (const p of ["b", "c", "d"]) await e.completer({ photo: photo(p) });
  assert.deepEqual(claude.appels.at(-1).images, ["a", "c", "d"]);
});

test("une précision écrite est transmise à Claude", async () => {
  const claude = fauxClaude(reconnu(objetBrut()), reconnu(objetBrut({ nom: "Cocotte Cousances" })));
  const { e } = enquete({ photos: [photo()] }, claude, { web: false });
  await e.demarrer();
  await e.completer({ description: "C'est écrit Cousances dessous" });
  assert.match(claude.appels[1].consigne, /Cousances dessous/);
  assert.equal(e.objet.nom, "Cocotte Cousances");
});

test("une réponse en retard d'une analyse remplacée ne change plus rien", async () => {
  let lacher;
  const claude = fauxClaude(() => new Promise((ok) => { lacher = () => ok(reconnu(objetBrut({ nom: "Ancien" }))); }), reconnu(objetBrut({ nom: "Nouveau" })));
  const { e } = enquete({ photos: [photo("a")] }, claude, { web: false });
  const premiere = e.demarrer();
  await e.completer({ photo: photo("b") });
  lacher();
  await premiere;
  assert.equal(e.objet.nom, "Nouveau");
  assert.equal(e.etape, "fini");
});

/** Réponse qui n'arrive jamais : seul un arrêt la termine. */
const jamais = ({ signal }) => new Promise((_, ko) => signal.addEventListener("abort", () => ko({ code: "cancelled" })));

test("relancer pendant une reconnaissance : l'ancien travail s'efface sans toucher au nouveau", async () => {
  let lacher;
  const claude = fauxClaude(jamais, () => new Promise((ok) => { lacher = () => ok(reconnu(objetBrut())); }));
  const { e } = enquete({ photos: [photo()] }, claude, { web: false });
  const premiere = e.demarrer();
  const seconde = e.demarrer();
  await premiere;
  assert.equal(e.etape, "reconnaissance");
  lacher();
  await seconde;
  assert.equal(e.etape, "fini");
});

test("relancer pendant une recherche : même règle", async () => {
  let lacher;
  const claude = fauxClaude(jamais, () => new Promise((ok) => { lacher = () => ok(ventes([60, 61, 62])); }));
  const { e } = enquete({ objet: objetDepuisFiche(fiche) }, claude);
  const premiere = e.chercher();
  const seconde = e.chercher();
  await premiere;
  assert.deepEqual([e.etape, e.arret, e.journal.map((t) => t.enCours)], ["recherche", null, [true]]);
  lacher();
  await seconde;
  assert.deepEqual([e.etape, e.arret], ["fini", "controles_ok"]);
});

test("l'objet a changé et ne mérite plus de recherche : les prix de l'ancien disparaissent quand même", async () => {
  const claude = fauxClaude(reconnu(objetBrut()), ventes([60, 61, 62]), reconnu(objetBrut({ nom: "Vieille casserole", marque: "", modele: "", fiche: null, estimation: { bas: 1, juste: 2, haut: 4 } })));
  const { e } = enquete({ photos: [photo("a")] }, claude);
  await e.demarrer();
  await e.completer({ photo: photo("b") });
  assert.equal(claude.appels.length, 3);
  assert.deepEqual([e.comparables, e.journal, e.arret], [[], [], null]);
  assert.equal(e.bilan.prix.juste, 2);
});

test("analyse sauvée en pleine recherche : au retour, aucun tour ne reste « en cours »", async () => {
  const claude = fauxClaude(ventes([200, 210, 220]), jamais);
  const { e } = enquete({ objet: objetDepuisFiche(fiche) }, claude);
  const travail = e.chercher();
  await new Promise((ok) => setImmediate(ok));
  assert.deepEqual(e.journal.map((t) => t.enCours), [false, true]);
  assert.deepEqual(e.instantane().journal.map((t) => t.tour), [1]);
  e.arreter();
  await travail;
});

test("sans Claude, une fiche de la cote suffit à donner un prix", async () => {
  const { e } = enquete({ objet: objetDepuisFiche(fiche) }, null);
  await e.demarrer();
  assert.equal(e.etape, "fini");
  assert.equal(e.bilan.prix.origine, "cote");
  assert.equal(e.bilan.prix.juste, 55);
  assert.ok(e.bilan.confiance >= 45, String(e.bilan.confiance));
  assert.equal(e.peutChercher, false);
});

test("depuis une fiche, la recherche du moment part d'un clic", async () => {
  const claude = fauxClaude(ventes([60, 61, 62]));
  const { e } = enquete({ objet: objetDepuisFiche(fiche) }, claude);
  await e.demarrer();
  assert.equal(claude.appels.length, 0);
  assert.equal(e.peutChercher, true);
  await e.chercher();
  assert.equal(e.bilan.prix.origine, "marche");
});

test("une ligne « lot de 20 » ouverte depuis la cote cherche le prix de vingt pièces, pas d'une seule", async () => {
  const lot = { ...fiche, id: "lot", nom: "Lot de 20 petites voitures", pieces: 20 };
  const claude = fauxClaude(ventes([54, 55, 56]));
  const { e } = enquete({ objet: objetDepuisFiche(lot) }, claude, { index: creerIndex([lot]) });
  assert.equal(e.bilan.prix.juste, 55, "la ligne donne déjà le prix des vingt");
  await e.chercher();
  assert.match(claude.appels[0].consigne, /ramène chaque prix à 20 pièces/);
  for (const pieces of [undefined, 0, 1]) assert.equal(objetDepuisFiche({ ...fiche, pieces }).quantite, 1);
});

test("sauver puis restaurer une analyse rend le même prix, sans les photos", async () => {
  const claude = fauxClaude(reconnu(objetBrut()), ventes([55, 58, 60, 62, 65]));
  const { e } = enquete({ photos: [photo()], prixDemande: 12, miniature: "data:image/jpeg;base64,AA" }, claude);
  await e.demarrer();
  const copie = JSON.parse(JSON.stringify(e.instantane()));
  assert.ok(!JSON.stringify(copie).includes("photo-1"));
  const r = Enquete.restaurer(copie, { demander: null, web: false, index, reglages, surChangement() {} });
  assert.equal(r.id, e.id);
  assert.equal(r.prixDemande, 12);
  assert.equal(r.etape, "fini");
  assert.deepEqual(r.bilan.prix.juste, e.bilan.prix.juste);
  assert.equal(r.bilan.confiance, e.bilan.confiance);
  assert.equal(r.miniature, e.miniature);
});

test("sauvée en pleine recherche, puis page fermée : l'analyse dit qu'elle a été coupée, et sait qu'elle est au carnet", async () => {
  let copie;
  const claude = fauxClaude(reconnu(objetBrut()), ventes([55, 58, 60, 62, 65]), ventes([55]));
  const { e } = enquete({ photos: [photo()] }, claude, { surChangement: (x) => { if (x.etape === "recherche") { x.range = { nomLu: "Cocotte" }; copie = JSON.parse(JSON.stringify(x.instantane())); } } });
  await e.demarrer();
  const contexte = { demander: claude.demander, web: true, index, reglages, surChangement() {} };
  const r = Enquete.restaurer(copie, contexte);
  assert.deepEqual([r.etape, r.arret, r.range], ["fini", "coupee", { nomLu: "Cocotte" }]);
  assert.equal(Enquete.restaurer(JSON.parse(JSON.stringify(e.instantane())), contexte).arret, "controles_ok");
  e.chercher();
  assert.equal(e.instantane().arret, "coupee");
  assert.equal(e.instantane().comparables.length, 5, "les prix d'avant la relance sont dans la copie");
});

test("restaurer garde les prix mis de côté et le pays des ventes", async () => {
  const etranger = { texte: JSON.stringify({ comparables: [[20, "FR"], [22, "FR"], [90, "FR"], [100, "US"], [95, "FR"]].map(([prix, pays], i) => ({ titre: `c${i}`, prix, pays, statut: "vendu", etat: "bon", ressemblance: 1, url: `https://ebay.fr/${i}` })), recherche: "faite" }), sources: [0, 1, 2, 3, 4].map((i) => ({ url: `https://ebay.fr/${i}` })) };
  const claude = fauxClaude(ventes([]), etranger, { texte: JSON.stringify({ comparables: [], a_ecarter: [1, 2], recherche: "faite" }), sources: [] });
  const { e } = enquete({ objet: { ...objetDepuisFiche(fiche), fiche: null, estimation: { bas: 60, juste: 90, haut: 120 } } }, claude);
  await e.chercher();
  assert.deepEqual(e.bilan.prix.ecartes.map((c) => c.prix), [20, 22]);
  const r = Enquete.restaurer(JSON.parse(JSON.stringify(e.instantane())), { demander: null, web: false, index, reglages, surChangement() {} });
  assert.deepEqual(r.bilan.prix.ecartes.map((c) => c.prix), [20, 22]);
  assert.equal(r.bilan.prix.juste, e.bilan.prix.juste);
  assert.deepEqual(r.comparables.map((c) => c.pays), ["FR", "FR", "FR", "US", "FR"]);
});

test("une table retrouvée garde ses objets, leurs prix et le lien vers ceux déjà regardés de près", async () => {
  const claude = fauxClaude(reconnu(objetBrut({ nom: "Verres", fiche: null, estimation: { bas: 2, juste: 4, haut: 6 } }), objetBrut()));
  const { e } = enquete({ photos: [photo()], mode: "table", miniature: "data:image/jpeg;base64,AA" }, claude);
  await e.demarrer();
  e.objets[0].enquete = "zoom-1";
  const copie = JSON.parse(JSON.stringify(e.instantane()));
  copie.objets.push({ objet: { nom: "Abîmé" } }, null);
  const r = Enquete.restaurer(copie, { demander: null, web: false, index, reglages, surChangement() {} });
  assert.equal(r.etape, "table");
  assert.deepEqual(r.objets.map((o) => [o.objet.nom, o.bilan.prix.juste, o.enquete]), [["Verres", 4, "zoom-1"], ["Cocotte Le Creuset 24 cm", 60, undefined]]);
  assert.equal(r.miniature, e.miniature);
  assert.equal(Enquete.restaurer({ ...copie, objets: [null] }, { index }), null);
});

test("un objet venu d'une table s'en souvient après un rechargement", () => {
  const { e } = enquete({ objet: enqueteObjet(), origine: "table-1" });
  assert.equal(Enquete.restaurer(JSON.parse(JSON.stringify(e.instantane())), { demander: null, index, reglages, surChangement() {} }).origine, "table-1");
});

test("une analyse abîmée ou d'une ancienne version est ignorée au lieu de casser l'appli", () => {
  const contexte = { demander: null, web: false, index, reglages, surChangement() {} };
  for (const mauvais of [null, 4, {}, { id: "x" }, { id: "x", objet: null }, { id: "x", objet: { nom: "a", cat: "inconnue", etat: "??" } }]) assert.equal(Enquete.restaurer(mauvais, contexte), null);
});

test("une analyse interrompue avant d'avoir reconnu l'objet ne se sauve pas", () => {
  assert.equal(enquete({ photos: [photo()] }, fauxClaude()).e.instantane(), null);
});

test("annonce : rédigée, puis erreur affichée sans perdre le reste", async () => {
  const claude = fauxClaude(reconnu(objetBrut()), { texte: '{"titre":"Cocotte Le Creuset 24 cm","description":"Cocotte en fonte.\\nTrès bon état.","mots_cles":["cocotte"]}' }, { code: "refused" });
  const { e } = enquete({ photos: [photo()] }, claude, { web: false });
  await e.demarrer();
  await e.ecrireAnnonce({ canal: "Leboncoin", complement: "couvercle inclus" });
  assert.equal(e.annonce.texte.titre, "Cocotte Le Creuset 24 cm");
  assert.match(claude.appels[1].consigne, /Leboncoin/);
  assert.match(claude.appels[1].consigne, /couvercle inclus/);
  await e.ecrireAnnonce({ canal: "Vinted" });
  assert.equal(e.annonce.erreur.code, "refused");
  assert.equal(e.annonce.texte.titre, "Cocotte Le Creuset 24 cm", "l'ancienne annonce reste");
  assert.equal(e.etape, "fini");
});

test("annonce : écrite au prix conseillé à l'écran, un peu au-dessus du prix juste", async () => {
  const claude = fauxClaude(reconnu(objetBrut()), { texte: "illisible" }, { texte: "illisible" });
  const { e } = enquete({ photos: [photo()] }, claude, { web: false });
  assert.equal(e.prixAnnonce, null);
  await e.demarrer();
  assert.deepEqual([e.bilan.prix.juste, e.prixAnnonce], [60, 65]);
  await e.ecrireAnnonce({ canal: "Vinted" });
  await e.ecrireAnnonce({ canal: "Vinted" });
  assert.match(claude.appels[1].consigne, /au prix de 65 €/);
  assert.deepEqual([claude.appels[1].neuf, claude.appels[2].neuf], [false, true], "après une réponse illisible, on ne relit pas la même en mémoire");
});

test("annonce : une réponse en retard sur un objet remplacé ne s'affiche pas", async () => {
  let lacher;
  const claude = fauxClaude(reconnu(objetBrut()), () => new Promise((ok) => { lacher = () => ok({ texte: '{"titre":"Ancien","description":"x","mots_cles":[]}' }); }), reconnu(objetBrut({ nom: "Cocotte Staub", marque: "Staub" })));
  const { e } = enquete({ photos: [photo()] }, claude, { web: false });
  await e.demarrer();
  const annonce = e.ecrireAnnonce({ canal: "Vinted" });
  await e.completer({ photo: photo("b") });
  lacher();
  await annonce;
  assert.equal(e.annonce, null);
});
