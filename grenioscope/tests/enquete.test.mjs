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
  assert.deepEqual(e.journal, [{ tour: 1, strategie: "exacte", enCours: false, nouveaux: 5, ecartes: 0, illisible: false }]);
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

test("table : plusieurs objets chiffrés, du plus cher au moins cher, sans recherche web", async () => {
  const claude = fauxClaude(reconnu(objetBrut({ nom: "Verres", fiche: null, estimation: { bas: 2, juste: 4, haut: 6 } }), objetBrut(), objetBrut({ nom: "Mystère", fiche: null, estimation: null })));
  const { e } = enquete({ photos: [photo()], mode: "table" }, claude);
  await e.demarrer();
  assert.equal(e.etape, "table");
  assert.deepEqual(e.objets.map((o) => o.objet.nom), ["Cocotte Le Creuset 24 cm", "Verres", "Mystère"]);
  assert.equal(e.objets[0].bilan.prix.juste, 60);
  assert.equal(e.objets[2].bilan.prix, null);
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
  const claude = fauxClaude(reconnu(objetBrut()), ventes([60, 61, 62]), reconnu(objetBrut({ nom: "Vieille casserole", fiche: null, estimation: { bas: 1, juste: 2, haut: 4 } })));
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
  assert.deepEqual(r.objets.map((o) => [o.objet.nom, o.bilan.prix.juste, o.enquete]), [["Cocotte Le Creuset 24 cm", 60, "zoom-1"], ["Verres", 4, undefined]]);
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
