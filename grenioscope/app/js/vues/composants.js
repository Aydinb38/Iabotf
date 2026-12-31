// Morceaux d'écran partagés.
import { ETATS } from "../coeur/categories.js";
import { niveauConfiance } from "../coeur/controles.js";
import { euros, h, icone, lireMontant, saisieEuros } from "../dom.js";

/** Zone redessinée seulement quand ce qu'elle montre a changé : la saisie en cours, le focus et le défilement des filtres restent. */
export function zone(el, lire, dessiner) {
  let avant;
  const touches = () => [...el.querySelectorAll("a[href], button, input, select, textarea, summary")];
  const filtres = () => el.querySelector(".puces-choix");
  const volets = () => [...el.querySelectorAll("details")].map((d) => ({ d, titre: d.querySelector("summary").textContent.replace(/\d+/g, "") }));
  return {
    el,
    maj() {
      const v = lire();
      const cle = JSON.stringify(v) ?? "";
      if (cle === avant) return;
      avant = cle;
      const contenu = v === null || v === undefined ? [] : [dessiner(v)].flat(Infinity).filter(Boolean);
      const rang = touches().indexOf(document.activeElement);
      const defile = filtres()?.scrollLeft;
      const ouverts = volets().filter(({ d }) => d.open).map(({ titre }) => titre);
      el.hidden = !contenu.length;
      el.replaceChildren(...contenu);
      for (const { d, titre } of ouverts.length ? volets() : []) d.open ||= ouverts.includes(titre); // ce qu'on lisait reste ouvert
      if (defile) filtres()?.scrollTo(defile, 0);
      if (rang >= 0) touches()[rang]?.focus({ preventScroll: true });
    },
  };
}

/** Bouton « photo » : ouvre l'appareil sur téléphone, le choix d'un fichier sur ordinateur. */
export function boutonPhoto({ id, texte, dessin = "photo", classe = "bouton", appareil = true, surFichier }) {
  return h("label", { class: classe },
    h("input", { type: "file", id, accept: "image/*", capture: appareil ? "environment" : null, onchange: (e) => {
      const [fichier] = e.target.files;
      e.target.value = "";
      if (fichier) surFichier(fichier);
    } }),
    dessin && icone(dessin), h("span", null, texte));
}

/** Champ d'un montant en euros. */
export const champEuros = (id, titre, valeur, aide) => h("p", null, h("label", { for: id }, titre), h("span", { class: "avec-euro" }, h("input", { id, name: id, inputmode: "decimal", autocomplete: "off", value: saisieEuros(valeur), placeholder: aide }), "€"));

/** Étiquette de prix, ou le mot qui remplace le prix. */
export const etiquette = (prix, classe = "") => h("span", { class: `prix ${classe}` }, typeof prix === "number" ? euros(prix) : prix ?? "?");

/** Ce qu'on écrit sur l'étiquette d'un objet : jamais de prix pour ce qu'on n'a pas le droit de vendre. */
export const prixAffiche = ({ bilan, decision }) => (decision?.raison === "interdit" ? "Interdit" : bilan?.prix?.juste);

/** Ce que couvre un montant : « les 12 » d'un lot, qui se paie en une fois, ou le poids auquel une fiche de la cote donne son prix. */
export function portee({ objet, reference, deLaCote }) {
  if (deLaCote && reference?.auPoids) return poidsDe(reference);
  return objet.quantite > 1 ? `les ${objet.quantite}` : "";
}
export const poidsDe = (fiche) => (/100 g/.test(fiche.nom) ? "100 g" : "un kilo");
export const pour = (texte, quoi) => (quoi ? `${texte} pour ${quoi}` : texte);

const ORIGINES = { cote: "d'après la cote", deux_avis: "cote et mon avis", estimation: "première estimation" };
const NOMS_CONFIANCE = { solide: "Prix solide", correcte: "Prix à peu près sûr", fragile: "Prix fragile" };

/** Le prix est bon, mais quelque chose reste à lever d'abord. */
function phrasePrudence({ prudence, gain, demande, reference, neuf, achatMax }) {
  const normal = reference?.achat[0] ?? achatMax / 4; // sans fiche, on ne connaît pas son prix de vide-grenier : bien en dessous du maximum, il est louche
  if (prudence === "copie") return `S'il est vrai, il te restera ${gain}. ${demande >= normal ? "Cet objet est souvent copié." : "À ce prix, c'est souvent une copie."}`;
  if (prudence === "doute") return `Je ne suis pas sûr de l'objet. Si c'est bien ça, il te restera ${gain}.`;
  if (prudence === "neuf") return `On le trouve neuf à ${euros(neuf.prix)}. Si c'est bien le même, laisse-le. Sinon, il te restera ${gain}.`;
  return `Si tout est bon, il te restera ${gain}. Commence par « À vérifier avant de payer ».`;
}

function phraseVerdict({ decision, net }, { demande, reference, quoi, neuf, cherche }) {
  const { verdict, raison, achatMax, benefice, prudence } = decision;
  const reste = (n) => (n >= 1 ? `environ ${euros(Math.round(n))}` : "presque rien");
  const si = { copie: ", et seulement s'il est vrai", controle: ", et seulement après vérification", doute: ", et seulement si c'est bien lui", neuf: neuf && `, et seulement si ce n'est pas celui qu'on trouve neuf à ${euros(neuf.prix)}` }[prudence] ?? "";
  if (raison === "interdit") return ["Laisse", "La vente de cet objet est interdite."];
  if (raison === "mauvais_achat") return ["Laisse", reference?.avis === "gratuit" ? "Ça ne vaut le coup que si c'est donné : lis les pièges." : "D'habitude un mauvais achat, même donné : lis les pièges."];
  if (raison === "sans_valeur") return ["Laisse", "Il se revend trop peu pour que ça vaille le coup."];
  if (raison === "incertain") return ["Laisse", "Son prix est trop incertain pour payer. Prends-le seulement s'il est donné."];
  if (verdict === "verifie") return ["Vérifie d'abord", phrasePrudence({ prudence, gain: reste(benefice), demande, reference, neuf, achatMax })];
  if (raison === "gratuit") return ["Prends-le", `C'est gratuit et ça se revend : ${reste(benefice)} pour toi.`];
  if (verdict === "plafond") return [`${euros(achatMax)} maximum`, `${pour("C'est ton prix d'achat à ne pas dépasser", quoi)}${si}. Il te restera ${reste(net - achatMax)} après la revente.`];
  if (verdict === "fonce") return [cherche ? "Bon signe" : "Fonce", `À ${pour(euros(demande), quoi)}, il te restera ${reste(benefice)} après la revente.`];
  if (verdict === "negocie") return ["Négocie", `Propose moins, et ne dépasse pas ${pour(euros(achatMax), quoi)}${si}. À ce prix, il te restera ${reste(net - achatMax)} après la revente.`];
  return ["Laisse", `Trop cher : il faudrait descendre à ${pour(euros(achatMax), quoi)}${si}.`];
}

const COULEURS = { fonce: "vert", verifie: "orange", negocie: "orange", laisse: "rose", plafond: "jaune" };
/** Pas de feu vert tant que la recherche, qui peut encore tout changer, n'est pas finie. Donné, on ne risque rien. */
export const couleurDe = (decision, cherche) => (cherche && decision?.verdict === "fonce" && decision.raison !== "gratuit" ? "jaune" : COULEURS[decision?.verdict] ?? "blanc");

/** Les prix trouvés, sur une échelle où doubler compte toujours autant (5 → 10 comme 50 → 100).
 *  @param attente ce qu'on écrit à la place de la légende tant qu'il n'y a aucun prix à montrer : l'écran ne saute pas quand ils arrivent */
function bande(prix, attente) {
  const points = prix.retenus.map((c) => ({ v: c.valeur, conclu: c.statut === "vendu" || c.statut === "cote", titre: `${c.titre} : ${euros(c.prix)}` }));
  const toutes = [prix.bas, prix.haut, ...points.map((p) => p.v)];
  const min = Math.min(...toutes) / 1.15;
  const max = Math.max(...toutes) * 1.15;
  const x = (v) => `${(100 * Math.log(v / min)) / Math.log(max / min)}%`;
  const conclus = points.filter((p) => p.conclu).length;
  return [
    h("div", { class: "bande", role: "img", "aria-label": `De ${euros(prix.bas)} à ${euros(prix.haut)}, prix juste ${euros(prix.juste)}.${points.length ? ` ${points.length} prix trouvés.` : ""}` },
      h("i", { class: "plage", style: { left: x(prix.bas), right: `calc(100% - ${x(prix.haut)})` } }),
      h("i", { class: "juste", style: { left: x(prix.juste) } }),
      points.map((p) => h("i", { class: p.conclu ? "point plein" : "point", style: { left: x(p.v) }, title: p.titre }))),
    points.length ? h("p", { class: "legende" }, conclus > 0 && [h("i", { class: "point plein" }), "vendu ou coté"], conclus < points.length && [h("i", { class: "point" }), "en annonce"])
      : attente && h("p", { class: "legende" }, attente),
  ];
}

const phraseNeuf = ({ neuf, retenus }) => (neuf.plafonne ? `On le trouve neuf à ${euros(neuf.prix)} : j'ai limité son prix d'occasion.` : `On le trouve neuf à ${euros(neuf.prix)}, bien moins que ${retenus.length ? "les annonces d'occasion" : "mon estimation"}. Vérifie que c'est le même.`);

export const occupe = (e) => e.enCours || e.etape === "attente";
/** Peut-on se fier au verdict, ou va-t-il encore bouger ? Toujours une ligne, pour que l'écran ne saute pas quand la recherche finit. */
function suiviDuPrix(e) {
  if (occupe(e)) return "Attends, je vérifie ce prix…";
  if (!e.journal.length) return null;
  return e.inachevee ? "Je n'ai pas fini de chercher les prix." : "J'ai fini de chercher les prix.";
}

/** Un « maximum » calculé avec d'autres règles que les siennes doit se savoir. */
export const REGLES_PERDUES = {
  copie: "Ton compte ne donne pas tes règles d'achat. Je compte avec les dernières gardées dans ce navigateur.",
  depart: "Ton compte ne donne pas tes règles d'achat. Je compte avec celles de départ : revendre deux fois plus cher, et gagner au moins 5 €.",
};

/** L'affichette fluo : le prix, puis la décision, puis le détail. Sa couleur dit le verdict. */
export function affiche(e, app) {
  const el = h("section", { class: "affiche" });
  const champ = h("input", { id: "prix-demande", inputmode: "decimal", autocomplete: "off", placeholder: "10", value: saisieEuros(e.prixDemande),
    oninput: (ev) => { e.prixDemande = lireMontant(ev.target.value); app.actualiser(e); } });
  const nomDuChamp = h("label", { for: "prix-demande" });
  const lu = zone(h("small"), () => (e.prixDemande !== undefined && e.prixDemande === e.objet.prixAffiche ? true : null), () => "lu sur l'étiquette");
  const etat = h("select", { id: "etat-objet", onchange: (ev) => e.changerEtat(ev.target.value) }, Object.entries(ETATS).map(([k, v]) => h("option", { value: k }, v)));
  const champs = h("div", { class: "champs" },
    h("p", null, nomDuChamp, h("span", { class: "avec-euro" }, champ, "€"), lu.el),
    h("p", null, h("label", { for: "etat-objet" }, "État"), etat));
  const interdit = () => app.conseil(e).decision?.raison === "interdit";

  const haut = zone(h("div"), () => ({ bilan: e.bilan, objet: e.objet, interdit: interdit(), occupe: occupe(e) }), ({ bilan: { prix, confiance }, objet, interdit: vain, occupe: cherche }) => {
    const traits = [objet.marque, objet.modele, objet.taille, objet.epoque, objet.matiere].filter((t) => t && !objet.nom.toLowerCase().includes(t.toLowerCase()));
    const niveau = niveauConfiance(confiance);
    const origine = !prix ? "" : cherche ? "je vérifie encore…" : prix.origine === "marche" ? `${prix.retenus.length} prix trouvé${prix.retenus.length > 1 ? "s" : ""}` : ORIGINES[prix.origine];
    return [
      h("h1", null, objet.nom),
      traits.length > 0 && h("p", { class: "traits" }, traits.join(", ")),
      objet.piste && h("p", { class: "traits" }, h("b", null, `Peut-être ${objet.piste}`), ", à confirmer sur l'objet"),
      !vain && (prix ? h("div", { class: "montant" },
        h("p", null, h("span", { class: "legende-prix" }, `Se revend environ${e.deLaCote && e.reference.auPoids ? `, pour ${portee(e)}` : ""} `), etiquette(prix.juste, "geant")),
        h("p", { class: `confiance ${niveau}` }, h("b", null, NOMS_CONFIANCE[niveau]), h("span", null, origine), h("meter", { min: 0, max: 100, value: confiance, "aria-label": "Confiance" }), h("span", null, `${confiance} sur 100`)))
        : h("p", { class: "sans-prix" }, cherche ? "Pas encore de prix : je cherche des ventes à comparer." : "Pas assez d'indices pour donner un prix. Ajoute une photo, ou précise ce que c'est.")),
    ];
  });
  const verdict = zone(h("div", { class: "verdict", role: "status" }), () => ({ bilan: e.bilan, objet: e.objet, demande: e.prixDemande, reglages: app.reglages, perdues: app.reglesPerdues, reference: e.reference?.id, sites: app.plateformes.length, suivi: suiviDuPrix(e) }), ({ perdues, suivi }) => {
    const conseil = app.conseil(e);
    el.dataset.couleur = couleurDe(conseil.decision, occupe(e));
    if (!conseil.decision) return e.prixDemande ? h("p", null, `Je ne peux pas encore dire si ${euros(e.prixDemande)} est un bon prix.`) : null;
    const [mot, phrase] = phraseVerdict(conseil, { demande: e.prixDemande, reference: e.reference, quoi: portee(e), neuf: e.bilan.prix?.neuf, cherche: occupe(e) });
    if (conseil.decision.raison === "interdit") return [h("strong", null, mot), h("p", null, phrase)];
    return [h("strong", null, mot), h("p", null, phrase), suivi && h("p", null, h("b", null, suivi)), perdues && h("p", { class: "note" }, REGLES_PERDUES[perdues])];
  });
  const detail = zone(h("div", { class: "detail" }), () => (e.bilan.prix && !interdit() ? { prix: e.bilan.prix, quantite: e.objet.quantite, attente: e.etape === "recherche" ? "Les prix trouvés se poseront ici." : e.journal.length > 0 && "Aucun prix comparable trouvé." } : null), ({ prix, quantite, attente }) => [
    bande(prix, attente),
    h("dl", { class: "fourchette" }, [["Vente rapide", prix.bas], ["Prix juste", prix.juste], ["En patientant", prix.haut]].map(([nom, v]) => h("div", null, h("dt", null, nom), h("dd", null, euros(v))))),
    quantite > 1 && h("p", null, `Prix pour les ${quantite} pièces ensemble.`),
    prix.neuf && h("p", null, phraseNeuf(prix)),
  ]);

  el.append(haut.el, h("div", { class: "decision" }, verdict.el, champs), detail.el);
  return {
    el,
    maj() {
      for (const z of [haut, verdict, detail, lu]) z.maj();
      champs.hidden = interdit();
      nomDuChamp.textContent = pour("Prix demandé", portee(e));
      if (etat.value !== e.objet.etat) etat.value = e.objet.etat;
      if (lireMontant(champ.value) !== e.prixDemande) champ.value = saisieEuros(e.prixDemande); // une nouvelle photo a pu montrer l'étiquette
    },
  };
}
