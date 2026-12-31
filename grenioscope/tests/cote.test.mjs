import { test } from "node:test";
import assert from "node:assert/strict";
import { normaliser, creerIndex, chercher, resumePourConsigne } from "../app/js/coeur/cote.js";

const fiche = (id, nom, cat, mots, revente = [5, 10, 20]) => ({ id, nom, cat, mots, revente, achat: [1, 5] });
const index = creerIndex([
  fiche("cocotte-le-creuset", "Cocotte en fonte émaillée Le Creuset", "cuisine", ["le creuset", "fonte émaillée", "volcanique"], [35, 60, 110]),
  fiche("cocotte-minute-seb", "Cocotte-minute SEB", "cuisine", ["seb", "autocuiseur", "clipso"]),
  fiche("voitures-majorette", "Petites voitures Majorette", "jouets", ["majorette", "miniature", "voiture"]),
  fiche("lampe-jielde", "Lampe d'atelier Jieldé", "deco", ["jieldé", "lampe industrielle", "atelier"], [120, 200, 350]),
  fiche("bol-breton", "Bol breton à prénom", "vaisselle", ["bol", "faïence", "prénom"]),
  fiche("vase-courant", "Vase courant sans marque", "deco", ["vase", "verre", "céramique"], [2, 5, 10]),
]);
const ids = (r) => r.map((f) => f.id);

test("normaliser ignore accents, casse et ponctuation", () => {
  assert.equal(normaliser("  Jieldé — l'Œuvre D’ATELIER! "), "jielde l oeuvre d atelier");
});

test("chercher trouve sans accent, au pluriel, au début d'un mot et avec une faute", () => {
  assert.equal(ids(chercher(index, "jielde"))[0], "lampe-jielde");
  assert.equal(ids(chercher(index, "lampes atelier"))[0], "lampe-jielde");
  assert.equal(ids(chercher(index, "major"))[0], "voitures-majorette");
  assert.equal(ids(chercher(index, "bols"))[0], "bol-breton");
  assert.equal(ids(chercher(index, "majorete"))[0], "voitures-majorette");
  assert.equal(ids(chercher(index, "cocotte creuset"))[0], "cocotte-le-creuset");
});

test("une faute de frappe n'est supposée que pour un mot inconnu de la cote", () => {
  const deux = creerIndex([{ id: "pyrex", nom: "Plat Pyrex", cat: "cuisine", mots: ["pyrex"] }, { id: "castor", nom: "Album du Père Castor", cat: "livres", mots: ["pyre"] }]);
  assert.deepEqual(ids(chercher(deux, "pyrex")), ["pyrex"]);
  assert.deepEqual(ids(chercher(deux, "pyrax")), ["pyrex"]);
});

test("une faute de frappe garde la première lettre, h muet mis à part", () => {
  const deux = creerIndex([fiche("blouson", "Blouson aviateur en cuir", "vetements", ["pilote"]), fiche("horloge", "Horloge comtoise", "mobilier", ["comtoise"])]);
  assert.deepEqual(chercher(deux, "radiateur"), [], "un radiateur n'est pas un blouson d'aviateur");
  assert.deepEqual(ids(chercher(deux, "aviatteur")), ["blouson"]);
  assert.deepEqual(ids(chercher(deux, "orloge")), ["horloge"]);
});

test("le mot exact passe avant les mots qui commencent pareil, même plus rares", () => {
  const cave = creerIndex([
    fiche("vinyles", "Lot de 20 vinyles 33 tours", "musique", ["vinyle", "disque"]),
    fiche("vinaigrier", "Vinaigrier en grès", "cuisine", ["pot", "grès"]),
    fiche("carafe", "Carafe en cristal", "vaisselle", ["cristal", "vin"]),
    fiche("caisse", "Caisse en bois de grand cru", "deco", ["vin", "bordeaux"]),
    fiche("tire-bouchon", "Tire-bouchon ancien", "cuisine", ["vin", "bistrot"]),
  ]);
  assert.deepEqual(new Set(ids(chercher(cave, "vin")).slice(0, 3)), new Set(["carafe", "caisse", "tire-bouchon"]));
  assert.equal(chercher(cave, "vin").length, 5, "les autres restent proposés, plus bas");
  assert.equal(ids(chercher(cave, "viny"))[0], "vinyles");
});

test("un objet dont le nom commence par le mot cherché passe devant ses accessoires", () => {
  const velos = creerIndex([
    fiche("siege-velo", "Siège vélo pour enfant", "enfant", ["vélo", "siège"]),
    fiche("remorque", "Remorque vélo pour enfant", "enfant", ["vélo", "remorque"]),
    fiche("velo-enfant", "Vélo enfant courant", "enfant", ["vélo", "bicyclette"]),
  ]);
  assert.equal(ids(chercher(velos, "velo"))[0], "velo-enfant");
  assert.equal(ids(chercher(velos, "velo enfant"))[0], "velo-enfant");
  assert.equal(ids(chercher(velos, "siege velo"))[0], "siege-velo");
});

test("avec plusieurs mots, seules restent les fiches qui en contiennent le plus, le mot rare d'abord", () => {
  assert.deepEqual(ids(chercher(index, "cocotte creuset")), ["cocotte-le-creuset"]);
  const lampes = creerIndex([
    ...["de bureau", "de chevet", "à pétrole", "champignon"].map((n, i) => fiche(`lampe-${i}`, `Lampe ${n}`, "deco", ["lampe"])),
    fiche("applique", "Applique Jieldé", "deco", ["jieldé"]),
  ]);
  assert.equal(ids(chercher(lampes, "lampe jieldé"))[0], "applique", "aucune fiche n'a les deux mots : le mot rare en dit plus");
});

test("ancien, petit, rouge, homme… : ces mots départagent deux fiches, ils n'en écartent aucune", () => {
  const cote = creerIndex([
    fiche("enclume", "Enclume de forgeron ancienne", "outils", ["forge", "horloge de marine"]),
    fiche("comtoise", "Horloge comtoise", "mobilier", ["horloge", "pendule"]),
    fiche("coucou", "Horloge coucou ancienne", "deco", ["coucou"]),
    fiche("livres", "Lot de livres reliés", "livres", ["livre"]),
    fiche("action", "Action ou vieux papier", "livres", ["titre", "emprunt"]),
    fiche("montre-homme", "Montre à quartz", "bijoux-montres", ["montre homme"]),
    fiche("montre", "Montre mécanique Lip", "bijoux-montres", ["lip"]),
  ]);
  assert.deepEqual(ids(chercher(cote, "horloge ancienne")), ["coucou", "comtoise", "enclume"]);
  assert.deepEqual(ids(chercher(cote, "Grandes horloges rouges années 70")).slice(0, 2).sort(), ["comtoise", "coucou"]);
  assert.equal(ids(chercher(cote, "vieux livres"))[0], "livres");
  assert.deepEqual(ids(chercher(cote, "montre homme")), ["montre-homme", "montre"]);
  assert.deepEqual(ids(chercher(cote, "ancien")).sort(), ["coucou", "enclume"], "tapé seul, il cherche comme un autre mot");
  assert.deepEqual(chercher(cote, "vieux zzzzqq"), [], "l'objet n'est pas dans la cote : rien vaut mieux que n'importe quoi");
});

test("le nom de la famille aide à trouver, mais ne vaut pas le mot de l'objet", () => {
  const cote = creerIndex([
    fiche("tsf", "Poste de radio TSF", "hifi-photo", ["radio", "transistor"]),
    fiche("kodak", "Kodak Brownie en bakélite", "hifi-photo", ["kodak", "bakélite"]),
  ]);
  assert.deepEqual(ids(chercher(cote, "radio")), ["tsf", "kodak"]);
  assert.equal(ids(chercher(cote, "radio bakélite"))[0], "tsf");
  assert.deepEqual(ids(chercher(cote, "photo bakélite")), ["kodak"], "aucune fiche ne dit « photo » : la famille suffit");
});

test("une famille qui ne nomme qu'une sorte d'objet compte comme un mot de la fiche : « jeux vidéo », « meuble en pin »", () => {
  const cote = creerIndex([
    fiche("borne", "Borne d'arcade", "jeux-video", ["jeu vidéo", "arcade"]),
    fiche("game-boy", "Game Boy classique", "jeux-video", ["nintendo", "console"]),
    fiche("mado", "Buffet Mado", "mobilier", ["buffet de cuisine", "formica"]),
    fiche("chaussures", "Meuble à chaussures", "mobilier", ["meuble", "entrée"]),
    fiche("balance", "Balance Terraillon", "cuisine", ["balance"]),
    fiche("plateau", "Plateau en formica", "cuisine", ["plateau"]),
  ]);
  assert.deepEqual(ids(chercher(cote, "jeux video")), ["borne", "game-boy"]);
  assert.deepEqual(ids(chercher(cote, "console de jeux")), ["game-boy"]);
  assert.deepEqual(ids(chercher(cote, "meuble de cuisine")), ["mado"]);
  assert.deepEqual(ids(chercher(cote, "meuble formica")), ["mado"]);
  assert.deepEqual(ids(chercher(cote, "balance de cuisine")), ["balance"]);
});

test("« la pièce » dans un nom dit la quantité, pas l'objet", () => {
  const cote = creerIndex([fiche("figurine", "Figurine en or des Chevaliers du Zodiaque (la pièce)", "cartes-figurines", ["bandai"]), fiche("monnaies", "Pièces en francs", "collection", ["monnaie"])]);
  assert.deepEqual(ids(chercher(cote, "pièces")), ["monnaies"]);
});

test("les fautes les plus courantes, même sur un mot au pluriel dans la cote", () => {
  const cote = creerIndex([
    fiche("disques", "Lot de disques", "musique", ["vinyles"]),
    fiche("cd", "Lot de CD", "musique", ["cd"]),
    fiche("marche", "Chaussures de marche", "sport", ["randonnée"]),
    fiche("landau", "Poussettes et landaus", "enfant", ["landau"]),
    fiche("ps1", "PlayStation 1", "jeux-video", ["playstation", "sony"]),
    fiche("meteo", "Station météo", "tech", ["station"]),
  ]);
  for (const [requete, id] of [["vynile", "disques"], ["vynil", "disques"], ["lot de vynils", "disques"], ["vinyl", "disques"], ["cds", "cd"], ["chausure", "marche"], ["poucette", "landau"], ["play station", "ps1"]]) {
    assert.equal(ids(chercher(cote, requete))[0], id, requete);
  }
});

test("plusieurs façons d'écrire la même chose", () => {
  const cote = creerIndex([
    fiche("tee", "T-shirt de concert", "vetements", ["tee shirt"]),
    fiche("porte-cles", "Porte-clés publicitaires", "collection", ["porte clé"]),
    fiche("vinyles", "Disque 33 tours", "musique", ["vinyle"]),
    fiche("45", "Disques 45 tours", "musique", ["45t"]),
    fiche("the", "Boîte à thé", "cuisine", ["thé"]),
  ]);
  for (const [requete, id] of [["tshirt", "tee"], ["t shirt", "tee"], ["tee-shirts", "tee"], ["porte-clefs", "porte-cles"], ["33t", "vinyles"], ["45 t", "45"], ["45 tours", "45"], ["thé", "the"]]) assert.equal(ids(chercher(cote, requete))[0], id, requete);
});

test("chercher filtre par famille et rend tout quand la recherche est vide", () => {
  assert.deepEqual(new Set(ids(chercher(index, "", { cat: "cuisine" }))), new Set(["cocotte-le-creuset", "cocotte-minute-seb"]));
  assert.equal(chercher(index, "").length, 6);
  assert.deepEqual(chercher(index, "zzzzqq"), []);
  assert.deepEqual(chercher(index, "cocotte", { cat: "jouets" }), []);
});

test("les petits mots ne faussent pas la recherche", () => {
  assert.deepEqual(chercher(index, "de la"), []);
  assert.deepEqual(ids(chercher(index, "le vase")), ["vase-courant"]);
});

test("le résumé donné à Claude nomme chaque ligne, sans prix ni identifiant", () => {
  const r = resumePourConsigne(index.fiches);
  assert.ok(r.split("\n").includes("Cocotte en fonte émaillée Le Creuset"));
  assert.doesNotMatch(r, /35|60|110|cocotte-le-creuset/);
  assert.equal(r.split("\n").length, 6 + 4, "une ligne par objet et une par famille");
});

test("une ligne recopiée par Claude est retrouvée malgré la casse, l'accent ou la ponctuation, et rien d'autre", () => {
  assert.equal(index.parNom("Cocotte en fonte émaillée Le Creuset")?.id, "cocotte-le-creuset");
  assert.equal(index.parNom("cocotte en fonte emaillee le creuset.")?.id, "cocotte-le-creuset");
  for (const autre of ["Cocotte en fonte", "", null, undefined, 4]) assert.equal(index.parNom(autre), undefined);
});
