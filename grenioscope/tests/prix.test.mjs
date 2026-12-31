import { test } from "node:test";
import assert from "node:assert/strict";
import { calculerPrix, arrondir } from "../app/js/coeur/prix.js";

const vendu = (prix, plus = {}) => ({ prix, statut: "vendu", ressemblance: 1, recoupe: true, ...plus });
const annonce = (prix, plus = {}) => ({ prix, statut: "annonce", ressemblance: 1, recoupe: true, ...plus });

test("arrondir donne des prix de brocante, sans fausse précision", () => {
  assert.equal(arrondir(3.3), 3.5);
  assert.equal(arrondir(7.4), 7);
  assert.equal(arrondir(23.4), 23);
  assert.equal(arrondir(62), 60);
  assert.equal(arrondir(247), 250);
  assert.equal(arrondir(1234), 1250);
  assert.equal(arrondir(0.2), 0.5);
});

test("des ventes conclues concordantes donnent leur médiane", () => {
  const r = calculerPrix({ comparables: [55, 60, 58, 65, 62].map((p) => vendu(p)) });
  assert.equal(r.juste, 60);
  assert.ok(r.bas < r.juste && r.juste < r.haut);
  assert.equal(r.retenus.length, 5);
});

test("un prix demandé vaut moins qu'un prix obtenu", () => {
  const ventes = calculerPrix({ comparables: [100, 100, 100].map((p) => vendu(p)) });
  const annonces = calculerPrix({ comparables: [100, 100, 100].map((p) => annonce(p)) });
  assert.equal(ventes.juste, 100);
  assert.equal(annonces.juste, 80);
});

test("une valeur délirante est écartée", () => {
  const r = calculerPrix({ comparables: [vendu(40), vendu(45), vendu(42), vendu(38), annonce(900)] });
  assert.ok(r.juste >= 38 && r.juste <= 45, `juste = ${r.juste}`);
  assert.equal(r.ecartes.length, 1);
  assert.equal(r.ecartes[0].prix, 900);
  assert.deepEqual(r.retenus.map((c) => c.prix).sort(), [38, 40, 42, 45]);
});

test("le prix neuf plafonne les annonces, sans jamais servir de référence", () => {
  const neuf = { prix: 200, statut: "neuf", ressemblance: 1, recoupe: true };
  const r = calculerPrix({ comparables: [annonce(180), annonce(190), annonce(185), neuf] });
  assert.ok(r.juste <= 130, `juste = ${r.juste}`);
  assert.ok(!r.retenus.some((c) => c.statut === "neuf"));
  assert.equal(calculerPrix({ comparables: [neuf] }), null);
});

test("le prix neuf d'un autre modèle ne plafonne rien", () => {
  const avec = (ressemblance) => calculerPrix({ comparables: [annonce(60), annonce(62), annonce(58), { prix: 30, statut: "neuf", ressemblance }] }).juste;
  assert.equal(avec(0.9), 20);
  assert.ok(avec(0.5) >= 45, `${avec(0.5)}`);
});

test("un prix du neuf douteux n'écrase pas les vraies annonces : il est seulement signalé", () => {
  const occasions = [annonce(60), annonce(62), annonce(58)];
  const avec = (neuf, plus = {}) => calculerPrix({ comparables: [...occasions, { statut: "neuf", ressemblance: 1, ...neuf }], ...plus });
  const { juste } = calculerPrix({ comparables: occasions });
  const pieceDetachee = avec({ prix: 4, recoupe: true });
  assert.equal(pieceDetachee.juste, juste, "quinze fois moins cher que l'occasion : ce n'est pas le même objet");
  assert.deepEqual(pieceDetachee.neuf, { prix: 4, plafonne: false });
  const inconnue = avec({ prix: 30, recoupe: false });
  assert.deepEqual([inconnue.juste, inconnue.neuf], [juste, null], "page jamais consultée");
  const vrai = avec({ prix: 30, recoupe: true });
  assert.deepEqual([vrai.juste, vrai.neuf], [20, { prix: 30, plafonne: true }]);
  // Rien à dire quand le neuf ne change rien au prix.
  assert.equal(avec({ prix: 200, recoupe: true }).neuf, null);
  assert.equal(avec({ prix: 4, recoupe: true }, { ancien: true }).neuf, null);
});

test("aucune occasion trouvée, mais le prix du neuf : il limite aussi les premiers avis", () => {
  const estimation = { bas: 25, juste: 40, haut: 60 };
  const neuf = { prix: 21, statut: "neuf", ressemblance: 1, recoupe: true };
  const r = calculerPrix({ comparables: [neuf], estimation });
  assert.deepEqual([r.juste, r.neuf], [14, { prix: 21, plafonne: true }], "personne ne paie 40 € ce qui se trouve neuf à 21 €");
  assert.ok(r.haut <= 21, `${r.haut}`);
  assert.equal(r.origine, "estimation");
  assert.equal(calculerPrix({ comparables: [neuf], estimation, ancien: true }).juste, 40);
  assert.deepEqual(calculerPrix({ comparables: [{ ...neuf, prix: 3 }], estimation }).neuf, { prix: 3, plafonne: false });
});

test("limité par le neuf, un objet abîmé reste moins cher qu'un objet en bon état", () => {
  const comparables = [annonce(100), annonce(102), annonce(98), { prix: 30, statut: "neuf", ressemblance: 1, recoupe: true }];
  const justes = ["neuf", "tres_bon", "bon", "moyen", "abime"].map((etat) => calculerPrix({ comparables: comparables.map((c) => (c.statut === "neuf" ? { ...c, prix: 40 } : c)), etat }).juste);
  assert.deepEqual(justes, [33, 29, 26, 18, 10]);
});

test("plusieurs prix du neuf : le moins cher compte, mais un faux ne fait pas la loi", () => {
  const neuf = (prix) => ({ prix, statut: "neuf", ressemblance: 1, recoupe: true });
  const avec = (...neufs) => calculerPrix({ comparables: [annonce(68), annonce(70), annonce(75), ...neufs.map(neuf)] });
  const { juste } = avec();
  assert.deepEqual([avec(119, 30, 129).juste, avec(119, 30, 129).neuf], [juste, null], "le faux neuf à 30 € ne coupe plus le prix en trois");
  assert.deepEqual(avec(80, 40, 60).neuf, { prix: 40, plafonne: true }, "c'est celui que l'acheteur compare");
  assert.deepEqual(avec(4, 5, 60).neuf, { prix: 60, plafonne: true }, "les deux premiers sont trop bas pour être vrais");
  assert.deepEqual(avec(64, 60).neuf, { prix: 60, plafonne: true }, "deux seulement : le moins cher des deux");
});

test("en patientant, on ne vend pas plus cher que le neuf", () => {
  const neuf = { prix: 60, statut: "neuf", ressemblance: 1, recoupe: true };
  const r = calculerPrix({ comparables: [annonce(30), annonce(45), annonce(110), neuf] });
  assert.deepEqual([r.juste < 39, r.haut], [true, 60], `${r.bas} ${r.juste} ${r.haut}`);
  assert.ok(calculerPrix({ comparables: [annonce(30), annonce(45), annonce(110), neuf], ancien: true }).haut > 60);
});

test("de vraies ventes ou un objet ancien passent au-dessus du prix neuf", () => {
  const neuf = { prix: 140, statut: "neuf", ressemblance: 1, recoupe: true };
  // Un Levi's des années 60 vaut plus qu'un jean neuf : le marché a raison.
  assert.ok(calculerPrix({ comparables: [vendu(300), vendu(320), vendu(310), neuf] }).juste >= 300);
  assert.ok(calculerPrix({ comparables: [annonce(400), annonce(420), neuf], ancien: true }).juste >= 300);
});

test("l'état corrige les comparaisons", () => {
  const comparables = [50, 50, 50].map((p) => vendu(p, { etat: "bon" }));
  assert.equal(calculerPrix({ comparables, etat: "bon" }).juste, 50);
  assert.equal(calculerPrix({ comparables, etat: "abime" }).juste, 20);
  assert.ok(calculerPrix({ comparables, etat: "tres_bon" }).juste > 50);
});

test("sans preuve, la fiche de cote fait foi", () => {
  const reference = { revente: [35, 60, 110], fiab: "A" };
  const r = calculerPrix({ comparables: [], reference });
  assert.equal(r.juste, 60);
  assert.equal(r.bas, 35);
  assert.equal(r.haut, 110);
  assert.equal(r.origine, "cote");
});

test("sans preuve, la cote et l'avis de Claude comptent tous les deux", () => {
  const reference = { revente: [15, 40, 80], fiab: "A" };
  const estimation = { bas: 60, juste: 90, haut: 160 };
  const r = calculerPrix({ comparables: [], reference, estimation });
  assert.ok(r.juste > 60 && r.juste < 85, `entre les deux, plus près de Claude, qui a vu l'objet : ${r.juste}`);
  assert.ok(r.bas > 15 && r.haut < 160, `${r.bas} à ${r.haut}`);
  assert.equal(r.origine, "deux_avis");
  assert.equal(r.desaccord, 2.25);
  assert.equal(calculerPrix({ comparables: [], reference }).desaccord, null);
  assert.ok(calculerPrix({ comparables: [], reference: { ...reference, fiab: "C" }, estimation }).juste > r.juste, "une fiche peu sûre pèse moins");
});

test("la part de la cote suit sa fiabilité : 30, 20 puis 10 %", () => {
  const juste = (fiab) => calculerPrix({ reference: { revente: [100, 200, 400], fiab }, estimation: { bas: 200, juste: 400, haut: 800 } }).juste;
  assert.deepEqual([juste("A"), juste("B"), juste("C")], [320, 350, 370], "200 et 400 €, mélangés sur l'échelle des rapports");
});

test("plusieurs exemplaires : la cote compte chaque pièce, un lot de la cote reste un lot", () => {
  const juste = (quantite, pieces) => calculerPrix({ comparables: [], quantite, reference: { revente: [5, 10, 20], fiab: "A", pieces } }).juste;
  assert.equal(juste(1), 10);
  assert.equal(juste(5), 50, "cinq boîtes à 10 €");
  assert.equal(juste(6, 6), 10, "six verres pour une ligne « lot de 6 »");
  assert.equal(juste(12, 6), 20, "douze verres pour la même ligne");
  assert.equal(juste(1, 6), 10, "un service compté comme un seul objet");
  assert.equal(juste(30, 0), 10, "un lot en vrac, sans nombre précis");
  // L'estimation porte déjà sur toute la quantité.
  assert.equal(calculerPrix({ comparables: [], quantite: 5, estimation: { bas: 20, juste: 35, haut: 60 } }).juste, 35);
  const deux = calculerPrix({ comparables: [], quantite: 5, reference: { revente: [5, 10, 20], fiab: "A" }, estimation: { bas: 20, juste: 35, haut: 60 } });
  assert.ok(deux.juste > 35 && deux.juste < 50, `juste = ${deux.juste}`);
});

test("deux coffrets de six ne sont pas deux couteaux : l'estimation dit laquelle des deux lectures est la bonne", () => {
  const juste = (quantite, centre) => calculerPrix({ quantite, reference: { revente: [20, 45, 80], fiab: "A", pieces: 6 }, estimation: centre && { bas: centre / 2, juste: centre, haut: centre * 2 } }).juste;
  assert.equal(juste(2, 90), 90, "deux coffrets à 45 €");
  assert.equal(juste(2, 15), 15, "deux couteaux seuls");
  assert.equal(juste(2), 15, "sans autre avis, on compte les pièces");
  assert.equal(juste(6, 270), 160, "six pièces pour une ligne de six : une seule lecture, même si l'estimation est folle");
  // Une ligne vendue par paire : « 2 » peut vouloir dire une paire, ou deux paires.
  const paire = (centre) => calculerPrix({ quantite: 2, reference: { revente: [20, 40, 80], fiab: "A", pieces: 2 }, estimation: centre && { bas: centre / 2, juste: centre, haut: centre * 2 } }).juste;
  assert.deepEqual([paire(40), paire(80), paire()], [40, 80, 40]);
});

test("un seul avis ressort tel quel, sans un euro perdu dans les calculs", () => {
  for (const juste of [105, 215, 255]) assert.equal(calculerPrix({ reference: { revente: [juste / 2, juste, juste * 2], fiab: "A" } }).juste, arrondir(juste));
});

test("un prix au kilo ne vaut pas pour l'objet entier : l'estimation passe devant", () => {
  const reference = { revente: [8, 12, 18], fiab: "A", pieces: 0, auPoids: true };
  const r = calculerPrix({ reference, estimation: { bas: 40, juste: 60, haut: 90 } });
  assert.deepEqual([r.juste, r.origine, r.desaccord], [60, "estimation", null]);
  assert.equal(calculerPrix({ reference }).juste, 12, "ouverte depuis la cote, la ligne donne le prix du kilo");
  assert.equal(calculerPrix({ reference, quantite: 40 }).juste, 12);
});

test("les deux avis pèsent ensemble plus lourd qu'un seul face au marché", () => {
  const reference = { revente: [40, 60, 90], fiab: "A" };
  const estimation = { bas: 40, juste: 60, haut: 90 };
  const juste = (avis) => calculerPrix({ comparables: [vendu(100)], ...avis }).juste;
  assert.ok(juste({ reference, estimation }) < juste({ estimation }), `${juste({ reference, estimation })} et ${juste({ estimation })}`);
  assert.ok(juste({ reference }) < juste({}), "seule, la cote compte pleinement");
});

test("sans preuve ni fiche, on garde l'estimation de l'IA", () => {
  const r = calculerPrix({ comparables: [], estimation: { bas: 8, juste: 12, haut: 20 } });
  assert.deepEqual([r.bas, r.juste, r.haut], [8, 12, 20]);
  assert.equal(r.origine, "estimation");
});

test("sans rien du tout, pas de prix inventé", () => {
  assert.equal(calculerPrix({ comparables: [] }), null);
});

test("beaucoup de ventes réelles l'emportent sur une fiche générique", () => {
  const reference = { revente: [10, 20, 40], fiab: "B" };
  const r = calculerPrix({ comparables: [190, 200, 210, 205, 195, 200].map((p) => vendu(p)), reference });
  assert.ok(r.juste >= 185 && r.juste <= 210, `juste = ${r.juste}`);
  assert.equal(r.origine, "marche");
});

test("une seule preuve ne donne pas une fourchette trompeusement serrée", () => {
  const r = calculerPrix({ comparables: [vendu(100)] });
  assert.ok(r.bas <= 75 && r.haut >= 130, `${r.bas} à ${r.haut}`);
});

test("un comparable peu ressemblant pèse moins", () => {
  const r = calculerPrix({ comparables: [vendu(50), vendu(52), vendu(200, { ressemblance: 0.2 }), vendu(190, { ressemblance: 0.2 })] });
  assert.ok(r.juste < 70, `juste = ${r.juste}`);
});

test("une vente à l'étranger compte moins qu'une vente en France", () => {
  const prix = (pays) => calculerPrix({ comparables: [vendu(50), vendu(52), vendu(95, { pays }), vendu(98, { pays })] });
  assert.ok(prix("US").juste < prix("FR").juste, `${prix("US").juste} et ${prix("FR").juste}`);
  assert.equal(prix("BE").juste, prix("FR").juste, "la Belgique et le Luxembourg achètent sur les mêmes sites");
  assert.equal(prix("").juste, prix("FR").juste, "pays inconnu : on ne pénalise pas");
});

test("un prix mis de côté ne compte pas, mais reste visible", () => {
  const r = calculerPrix({ comparables: [vendu(50), vendu(52), vendu(51), vendu(20, { ecarte: true })] });
  assert.equal(r.juste, calculerPrix({ comparables: [vendu(50), vendu(52), vendu(51)] }).juste);
  assert.deepEqual(r.ecartes.map((c) => c.prix), [20]);
  const seul = calculerPrix({ comparables: [vendu(20, { ecarte: true })], estimation: { bas: 40, juste: 60, haut: 90 } });
  assert.equal(seul.juste, 60);
  assert.equal(seul.origine, "estimation");
  assert.deepEqual(seul.ecartes.map((c) => c.prix), [20]);
});

test("un prix illisible est ignoré au lieu de fausser tout le reste", () => {
  assert.equal(calculerPrix({ comparables: [null, vendu(NaN), vendu(-3), vendu("12")] }), null);
  assert.equal(calculerPrix({ comparables: [vendu(50), null, vendu(undefined), vendu(50)] }).juste, 50);
});

test("la médiane du marché se lit sans nos propres repères : c'est elle qu'un deuxième avis cherche à contredire", () => {
  const r = calculerPrix({ comparables: [vendu(100)], estimation: { bas: 45, juste: 60, haut: 90 } });
  assert.equal(r.mediane, 100);
  assert.ok(r.juste < 100, `${r.juste}`);
});

test("un prix non recoupé par une source pèse moins", () => {
  const sur = calculerPrix({ comparables: [vendu(50), vendu(50), vendu(80, { recoupe: false }), vendu(80, { recoupe: false })] });
  assert.ok(sur.juste <= 60, `juste = ${sur.juste}`);
});

test("deux prix très éloignés et aucun autre repère : on garde les deux, et l'écart se voit", () => {
  for (const paire of [[0.5, 30], [1, 40], [2, 100]]) {
    const r = calculerPrix({ comparables: paire.map((p) => vendu(p)) });
    assert.deepEqual([r.retenus.length, r.ecartes.length], [2, 0], paire.join(" et "));
    assert.ok(r.bas < r.juste && r.juste < r.haut && r.dispersion > 4);
  }
});

test("le résultat est toujours fini, positif et croissant", () => {
  let graine = 7;
  const hasard = () => (graine = (graine * 16807) % 2147483647) / 2147483647;
  const statuts = ["vendu", "annonce", "cote", "boutique", "neuf"];
  const etats = ["neuf", "tres_bon", "bon", "moyen", "abime", undefined];
  for (let i = 0; i < 400; i++) {
    const comparables = Array.from({ length: Math.floor(hasard() * 12) }, () => ({
      prix: Math.exp(hasard() * 8 - 0.5), statut: statuts[Math.floor(hasard() * 5)], etat: etats[Math.floor(hasard() * 6)],
      ressemblance: hasard(), recoupe: hasard() > 0.5,
    }));
    const juste = Math.exp(hasard() * 6);
    const r = calculerPrix({ comparables, etat: etats[Math.floor(hasard() * 5)], reference: hasard() > 0.5 ? { revente: [juste / 2, juste, juste * 2], fiab: "B" } : undefined, estimation: hasard() > 0.5 ? { bas: juste / 3, juste, haut: juste * 3 } : null });
    if (!r) { assert.ok(comparables.every((c) => c.statut === "neuf" || c.ressemblance < 0.1), "un prix utilisable donne toujours un résultat"); continue; }
    assert.ok([r.bas, r.juste, r.haut].every((v) => Number.isFinite(v) && v > 0), JSON.stringify(r));
    assert.ok(r.bas <= r.juste && r.juste <= r.haut, `${r.bas} ${r.juste} ${r.haut}`);
  }
});
