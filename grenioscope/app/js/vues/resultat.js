// Le résultat d'une analyse, ou une fiche de la cote : même écran, avec ce qu'on sait à ce moment-là.
import { ALERTES, ENVOIS, ETATS } from "../coeur/categories.js";
import { alertesDe, estInterdit } from "../coeur/analyse.js";
import { arrondir, STATUTS } from "../coeur/prix.js";
import { SEUILS } from "../coeur/controles.js";
import { estPetitPrix } from "../coeur/boucle.js";
import { STATUTS_CARNET } from "../coeur/carnet.js";
import { dialogue, euros, h, icone, lien, lireMontant, moisCourt, nomPays, nomSite, prevenir } from "../dom.js";
import { estDefinitif, expliquer } from "../services/claude.js";
import { affiche, boutonPhoto, champEuros, etiquette, poidsDe, portee, pour, zone } from "./composants.js";

const EN_COURS = { attente: "Connexion à Claude…", reconnaissance: "Je regarde l'objet de plus près…", recherche: "Je vérifie le prix sur le web…" };
const STRATEGIES = {
  exacte: ["Je cherche ce modèle précis", "Modèle précis"],
  elargir: ["Trop peu de prix : j'élargis aux modèles proches", "Modèles proches"],
  ventes: ["Que des annonces : je cherche des ventes conclues", "Recherche de ventes conclues"],
  preciser: ["Prix trop écartés : je cherche ce qui fait la différence", "Ce qui change le prix"],
  contredire: ["Prix surprenant : j'essaie de prouver qu'il est faux", "Deuxième avis"],
  sourcer: ["Prix mal sourcés : je reprends les pages une à une", "Nouvelle recherche des pages"],
};
const ARRETS = {
  controles_ok: "Tous les contrôles passent, je m'arrête là.",
  tours_max: "Trois recherches faites, je m'arrête là.",
  rien_de_nouveau: "Plus rien de nouveau à trouver.",
  plus_de_piste: "Plus de piste utile à explorer.",
  annule: "Recherche arrêtée.",
  erreur: "La recherche s'est interrompue avant la fin.",
  coupee: "La recherche a été coupée. Tu peux la relancer.",
};
const IMPOT = 5000;
const AVIS_EXPERT = { des: 100, familles: ["art", "bijoux-montres"] }; // là où se tromper coûte cher, et où l'œil d'un professionnel change tout
const DEMANDE = { forte: "Très demandé", moyenne: "Demande normale", faible: "Peu demandé" };
const VITESSE = { forte: "part souvent en moins d'une semaine", moyenne: "compte une à quatre semaines", faible: "compte plus d'un mois" };
const FIABILITE = { A: "Prix recoupés sur plusieurs sources", B: "Prix recoupés en partie", C: "Prix à prendre avec prudence" };

const pluriel = (n, un, plusieurs = `${un}s`) => `${n} ${n > 1 ? plusieurs : un}`;
/** D'où vient le prix d'une fiche. Avec une seule source, on ne parle pas de recoupement. */
const origineDuPrix = ({ fiab, sources: { length: n } }) => (n === 1 ? "Prix tiré d'une seule source" : `${FIABILITE[fiab]} : ${pluriel(n, "source")}`);
const apportDuTour = ({ illisible, nouveaux, ecartes }) => (illisible ? "réponse illisible" : nouveaux === undefined ? "interrompu" : [nouveaux && pluriel(nouveaux, "nouveau prix", "nouveaux prix"), ecartes && pluriel(ecartes, "écarté")].filter(Boolean).join(", ") || "rien de nouveau");
const majuscule = (t) => t.charAt(0).toUpperCase() + t.slice(1);
/** Les pages de résultats des sites où l'on compare le plus vite, avec les mots de l'objet. */
function pagesAVoir({ recherche: [mots], nom }) {
  const q = encodeURIComponent((mots ?? nom).split(/[,(:/]/)[0].trim());
  return [["eBay (ventes réussies)", `https://www.ebay.fr/sch/i.html?_nkw=${q}&LH_Sold=1&LH_Complete=1`], ["Leboncoin", `https://www.leboncoin.fr/recherche?text=${q}`], ["Vinted", `https://www.vinted.fr/catalog?search_text=${q}`]];
}
const puces = (liste) => h("ul", { class: "puces" }, liste.map((t) => h("li", null, t)));
const pause = (ms) => new Promise((ok) => { setTimeout(ok, ms); });
const avancement = () => h("div", { class: "avancement" }, h("i"));
const boutonArreter = (e) => h("button", { type: "button", class: "bouton discret", onclick: () => e.arreter() }, icone("arret", 20), "Arrêter");

/** Écran d'attente pendant que Claude regarde la photo, et ses suites quand ça ne marche pas. */
export function attenteReconnaissance(e, app) {
  const duree = h("span", { "aria-hidden": "true" }); // lu à voix haute chaque seconde, ce serait pénible
  const horloge = setInterval(() => { duree.textContent = `${Math.round((Date.now() - e.debut) / 1000)} s`; }, 1000);
  const { el, maj } = zone(h("section", { class: "attente-photo" }), () => (e.objet || e.etape === "table" ? null : { etape: e.etape, enVue: e.enVue, erreur: e.erreur && { message: expliquer(e.erreur), definitif: estDefinitif(e.erreur) }, sansClaude: app.claude?.mode === "aucun" }), ({ etape, enVue, erreur, sansClaude }) => {
    const enPhoto = e.photos.length > 0;
    const image = enPhoto && h("img", { src: e.photos[0].url, alt: "Ta photo" });
    const reessayer = h("button", { type: "button", class: "bouton principal", onclick: () => app.reprendre(e) }, "Réessayer");
    const autre = h("a", { class: "bouton", href: "#analyser" }, enPhoto ? "Autre photo" : "Autre objet");
    const versLaCote = h("a", { class: "bouton principal", href: "#cotes" }, icone("chercher"), "Ouvrir la cote");
    const completer = h("a", { class: "bouton principal", href: "#analyser" }, icone("crayon"), "Modifier mon texte");
    const message = (titre, texte, ...actions) => h("div", { class: "carte" }, h("h1", null, titre), h("p", null, texte), h("div", { class: "rangee" }, actions));
    if (sansClaude) return [image, message("Claude n'est pas disponible ici", "Cherche plutôt l'objet dans la cote : tu auras son prix et ta limite d'achat.", versLaCote)];
    if (etape === "erreur") return [image, message("L'analyse n'a pas abouti", erreur.message, erreur.definitif ? versLaCote : reessayer, autre)];
    if (etape === "vide") return [image, enPhoto ? message("Je ne vois pas d'objet à vendre", "Rapproche-toi, évite le contre-jour et cadre l'objet en entier.", autre, reessayer) : message("Je ne vois pas de quel objet tu parles", "Écris ce que c'est, sa marque, sa matière ou sa taille.", completer)];
    if (etape === "arretee") return [image, message("Analyse arrêtée", enPhoto ? "Ta photo est toujours là." : "Ce que tu as écrit est toujours là.", reessayer, autre)];
    return [image, h("div", { class: "carte", "aria-live": "polite" },
      h("h1", null, etape === "attente" ? EN_COURS.attente : enPhoto ? "Je regarde la photo…" : "Je réfléchis…"),
      enVue.length > 0 && h("ul", { class: "en-vue" }, enVue.map((n) => h("li", null, icone("oui", 18), n))),
      avancement(),
      h("div", { class: "rangee" }, h("p", { class: "note" }, "D'habitude, moins d'une minute. ", duree), boutonArreter(e)))];
  });
  return { el, maj, fermer: () => clearInterval(horloge) };
}

export function vueResultat(e, app) {
  const attente = attenteReconnaissance(e, app);
  const zones = [attente];
  const ajouter = (el, lire, dessiner) => { const z = zone(el, () => (e.objet ? lire() : null), dessiner); zones.push(z); return z.el; };
  const carte = (classe, lire, dessiner) => ajouter(h("section", { class: `carte ${classe}` }), lire, dessiner);
  const interdit = () => estInterdit(e.objet, e.reference);
  const siPermis = (lire) => () => (interdit() ? null : lire()); // rien de ce qui aide à acheter ou à vendre ce qui est interdit

  const photo = ajouter(h("figure", { class: "photo" }), () => (e.photos.length ? e.photos.map((p) => p.url) : null), (images) => images.map((src, i) => h("img", { src, alt: i ? "" : e.objet.nom })));

  const place = h("div");
  let poster = null;

  // --- Le carnet
  let enNote = false; // le temps de voir que l'appui a compté, sans qu'un second tombe sur le lien qui prend la place du bouton
  const actions = ajouter(h("div", { class: "actions" }), () => {
    // Sans la liste du carnet, on se fie à ce qu'on y a noté d'ici.
    const rang = app.ligneDe(e.range?.cle ?? e.id)?.statut ?? (app.carnet.etat !== "pret" && e.range?.etape || null);
    return rang || !interdit() ? { rang, enNote, vain: interdit() } : null;
  }, ({ rang, vain }) => {
    const voir = () => h("a", { class: "bouton", href: "#carnet" }, icone("carnet"), `Dans ton carnet : ${STATUTS_CARNET[rang].toLowerCase()}`);
    if (vain || (rang && rang !== "vu")) return voir();
    return [
      h("button", { type: "button", class: "bouton principal", onclick: acheter }, icone("oui"), "Je l'achète"),
      rang && !enNote ? voir() : h("button", { type: "button", class: "bouton", disabled: enNote, onclick: garder }, icone("carnet"), enNote ? "Je note…" : "Garder"),
    ];
  });
  async function garder() {
    enNote = true;
    app.ranger(e, "vu");
    maj();
    await pause(600);
    enNote = false;
    maj();
  }
  async function acheter() {
    const paye = await dialogue("Tu l'achètes combien ?", champEuros("prix-paye", pour("Prix payé", portee(e)), e.prixDemande, "5"), {
      valider: "Ajouter au stock",
      lire: (f) => lireMontant(f.get("prix-paye")) ?? "Écris un montant, par exemple 5 ou 2,50.",
    });
    if (paye !== null) app.ranger(e, "achete", paye);
  }

  const alertes = ajouter(h("div", { class: "alertes" }), () => alertesDe(e.objet, e.reference), (liste) => liste.map((a) => h("section", { class: "alerte" }, icone("attention", 28), h("div", null, h("h2", null, ALERTES[a.niveau]), h("p", null, a.texte)))));

  const doute = carte("doute", () => (e.etape !== "attente" && e.etape !== "reconnaissance" && !e.deLaCote && app.claude?.demander ? { faible: e.objet.confiance < SEUILS.identification, photoUtile: e.objet.photoUtile, photos: app.claude.photos > 0 } : null), ({ faible, photoUtile, photos }) => [
    h("h2", null, faible ? "Je ne suis pas sûr de l'objet" : photoUtile ? "Pour affiner le prix" : "Ce n'est pas ça ?"),
    h("p", null, photoUtile ? `La photo qui aiderait le plus : ${photoUtile.replace(/\.$/, "")}.` : photos ? "Ajoute une photo de près (dessous, étiquette, signature) ou écris ce que c'est." : "Écris ce que c'est : marque, modèle, inscription."),
    h("div", { class: "rangee" },
      photos && boutonPhoto({ id: "photo-plus", texte: "Ajouter une photo", classe: faible ? "bouton principal" : "bouton discret", surFichier: (f) => app.ajouterPhoto(e, f) }),
      h("button", { type: "button", class: "bouton discret", onclick: preciser }, icone("crayon"), "Écrire")),
  ]);
  async function preciser() {
    const description = await dialogue("C'est quoi exactement ?", h("p", null, h("label", { for: "precision" }, "Marque, modèle, inscription, taille…"), h("textarea", { id: "precision", name: "texte", rows: 3 })), {
      valider: "Refaire l'analyse",
      lire: (f) => { const texte = f.get("texte").trim(); return texte.length < 3 ? "Écris au moins un mot." : { texte }; },
    });
    if (description) app.completer(e, { description: description.texte });
  }

  // --- Avant de payer, puis d'où vient le prix
  const verifier = carte("verifier", () => {
    const { reference, objet } = e;
    const aFaireVoir = !interdit() && AVIS_EXPERT.familles.includes(objet.cat) && e.bilan.prix?.juste >= AVIS_EXPERT.des;
    const gestes = [aFaireVoir && "Avant de payer cher, demande l'avis d'un commissaire-priseur : l'estimation est souvent gratuite.", ...new Set([...objet.aVerifier, ...(reference?.verifier ?? [])])].filter(Boolean).slice(0, 6);
    const pieges = interdit() ? [] : reference?.pieges ?? [];
    return gestes.length + objet.indices.length + objet.defauts.length + pieges.length ? { gestes, pieges, indices: objet.indices, defauts: objet.defauts, vain: interdit() } : null;
  }, ({ gestes, indices, defauts, pieges, vain }) => [
    gestes.length > 0 && [h("h2", null, vain ? "Pour être sûr de ce que c'est" : "À vérifier avant de payer"), puces(gestes)],
    pieges.length > 0 && [h("h3", null, "Les pièges"), puces(pieges)],
    indices.length > 0 && [h("h3", null, "Ce que je vois"), puces(indices)],
    defauts.length > 0 && [h("h3", null, "Défauts repérés"), puces(defauts)],
  ]);

  const recherche = carte("recherche", siPermis(() => {
    const { etape, journal, arret, erreur, infos, bilan: { prix, controles } } = e;
    return { etape, journal, arret, infos, controles, erreur: erreur && expliquer(erreur), peut: e.peutChercher && !estDefinitif(erreur), web: Boolean(app.claude?.web), chiffre: Boolean(prix), petit: estPetitPrix(prix), pages: pagesAVoir(e.objet) };
  }), ({ etape, journal, arret, infos, controles, erreur, peut, web, chiffre, petit, pages }) => {
    const aVoir = h("p", { class: "note" }, "Va voir toi-même : ", pages.map(([nom, url], i) => [i ? ", " : "", lien(url, nom)]), ".");
    const suivi = journal.length > 0 && h("ol", { class: "journal", "aria-live": "polite" }, journal.map((t) => (t.enCours
      ? h("li", { class: "en-cours" }, h("b", null, `${STRATEGIES[t.strategie][0]}…`))
      : h("li", null, icone(t.nouveaux || t.ecartes ? "oui" : "non", 20), h("span", null, h("b", null, STRATEGIES[t.strategie][1]), ` : ${apportDuTour(t)}`)))));
    if (EN_COURS[etape]) return [
      h("h2", null, EN_COURS[etape]), suivi, avancement(),
      h("div", { class: "rangee" }, h("p", { class: "note" }, chiffre ? "Le premier prix est déjà utilisable. Il s'affine tout seul." : "Pas encore de prix : il me faut des ventes à comparer."), boutonArreter(e)),
    ];
    const sansRecherche = e.deLaCote ? "Je peux chercher les ventes et les annonces du moment pour cet objet." : petit ? "C'est un petit prix, je n'ai pas lancé de recherche. Tu peux la demander." : "Je n'ai pas encore cherché de prix sur le web.";
    if (!web && !journal.length) return [
      h("h2", null, "Compare les prix toi-même"),
      h("p", null, "La recherche automatique n'est pas disponible ici. Regarde surtout les ventes réussies : ce sont de vrais prix."),
      erreur && h("p", { class: "erreur" }, erreur),
      h("div", { class: "rangee" }, pages.map(([nom, url]) => h("a", { class: "bouton discret", href: url, target: "_blank", rel: "noopener noreferrer" }, nom))),
    ];
    const rates = arret === "controles_ok" ? controles.filter((c) => c.ok === false) : [];
    const bilan = rates.some((c) => c.id !== "identification") ? null // une précision a fait rater un contrôle depuis : ne pas dire le contraire juste au-dessus
      : rates.length ? "Les prix se confirment, mais je ne suis pas sûr de l'objet."
        : ARRETS[arret] ?? (journal.length ? null : sansRecherche);
    return [
      h("h2", null, journal.length ? "Comment j'ai trouvé ce prix" : "Vérifier le prix sur le web"),
      suivi,
      erreur ? h("p", { class: "erreur" }, erreur) : bilan && h("p", { class: journal.length ? "note" : null }, bilan),
      journal.length > 0 && h("ul", { class: "controles" }, controles.filter((c) => c.ok !== null).map((c) => h("li", { class: c.ok ? "ok" : "rate" }, icone(c.ok ? "oui" : "attention", 20), c.texte))),
      infos.precision && h("p", null, h("b", null, "À savoir : "), infos.precision),
      infos.remarque && h("p", null, h("b", null, "Attention : "), infos.remarque),
      peut && h("button", { type: "button", class: journal.length ? "bouton discret" : "bouton principal", onclick: chercher }, icone("chercher"), journal.length ? "Relancer la recherche" : "Chercher les prix"),
      aVoir,
    ];
  });

  async function chercher() {
    if (await e.chercher()) prevenir("Rien de nouveau : le prix ne change pas.");
  }

  const preuves = carte("preuves", siPermis(() => (e.comparables.length && e.bilan.prix ? { prix: e.bilan.prix } : null)), ({ prix }) => {
    const ligne = (c) => h("li", null, etiquette(c.prix, c.statut === "vendu" || c.statut === "cote" ? "jaune" : ""),
      h("span", { class: "nom" }, h("b", null, lien(c.url, c.titre)), h("small", null, [STATUTS[c.statut].libelle, c.site, nomPays(c.pays), c.origine && `affiché ${c.origine}`, c.etat && ETATS[c.etat], moisCourt(c.date)].filter(Boolean).join(", ") + (c.recoupe === false ? ". Page non retrouvée, compte pour moitié" : ""))));
    const replier = (liste, titre) => liste.length > 0 && h("details", null, h("summary", null, titre), h("ul", { class: "liste" }, liste.map(ligne)));
    const retenus = [...prix.retenus].sort((a, b) => b.poids - a.poids);
    return [
      h("h2", null, prix.retenus.length ? pluriel(prix.retenus.length, "prix trouvé", "prix trouvés") : "Prix trouvés"),
      h("ul", { class: "liste" }, retenus.slice(0, 5).map(ligne)),
      replier(retenus.slice(5), `${pluriel(retenus.length - 5, "autre prix", "autres prix")}`),
      replier(prix.ecartes, `${pluriel(prix.ecartes.length, "prix écarté", "prix écartés")} : trop loin des autres, ou pas le même objet`),
      replier(prix.neufs, `${pluriel(prix.neufs.length, "prix du neuf", "prix du neuf")}, pour comparer`),
      h("p", { class: "note" }, "Un prix en annonce est un prix demandé, pas obtenu : je le compte moins et je le baisse."),
    ];
  });

  // --- Revendre
  const vendre = carte("vendre", siPermis(() => {
    const { reference: f, infos } = e;
    const { canaux, refus } = app.conseil(e);
    const demande = infos.demande ?? f?.demande;
    // Le délai de la cote ne vaut plus si le marché du moment dit autre chose.
    return canaux.length ? { canaux, refus, demande, delai: demande === f?.demande ? f?.delai : undefined, envoi: e.objet.envoi, impot: e.bilan.prix.haut > IMPOT } : null;
  }), ({ canaux, refus, demande, delai, envoi, impot }) => {
    const ligne = (c) => h("li", null, h("span", { class: "nom" }, h("b", null, c.nom), h("small", null, c.conseil)), h("span", { class: "net" }, h("b", null, euros(Math.max(0, Math.round(c.net)))), h("small", null, "pour toi")));
    const conseilles = canaux.filter((c) => c.conseille);
    const premiers = conseilles.length ? conseilles : canaux.slice(0, 3);
    const autres = canaux.filter((c) => !premiers.includes(c));
    return [
      h("h2", null, "Où le revendre"),
      h("p", null, majuscule([DEMANDE[demande], delai ? `compte ${delai > 45 ? `${Math.round(delai / 30)} mois` : pluriel(delai, "jour")}` : VITESSE[demande], ENVOIS[envoi].toLowerCase()].filter(Boolean).join(", ")), "."),
      h("ul", { class: "liste canaux" }, premiers.map(ligne)),
      autres.length > 0 && h("details", null, h("summary", null, "Les autres sites"), h("ul", { class: "liste canaux" }, autres.map(ligne))),
      refus.length > 0 && h("p", { class: "note" }, `${new Intl.ListFormat("fr").format(refus)} ${refus.length > 1 ? "n'acceptent" : "n'accepte"} pas ce genre d'objet.`),
      impot && h("p", { class: "note" }, "Vendu plus de 5 000 €, il peut être taxé. ", h("a", { href: "#reperes" }, "Ce que dit la loi")),
    ];
  });

  const cote = carte("cote", () => (e.reference ? { f: e.reference, avis: e.objet.estimation?.juste ?? null, loin: e.bilan.prix?.desaccord > SEUILS.desaccord, etat: e.objet.etat, quantite: e.objet.quantite, vain: interdit() } : null), ({ f, avis, loin, etat, quantite, vain }) => {
    // La cote parle d'une pièce, ou d'un poids, en bon état ; l'avis et l'affiche parlent de l'objet entier, tel qu'il est.
    const unite = f.auPoids ? ` pour ${poidsDe(f)}` : quantite > 1 && (f.pieces ?? 1) === 1 ? " la pièce" : "";
    const enBonEtat = etat === "bon" ? "" : ", en bon état";
    const [bas, juste, haut] = f.revente.map((v) => euros(arrondir(v)));
    const nom = !e.deLaCote && h("a", { href: `#fiche-${f.id}` }, f.nom);
    const sources = f.sources.length
      ? h("details", null, h("summary", null, vain ? `D'où vient la règle : ${pluriel(f.sources.length, "source")}` : origineDuPrix(f)), h("ul", { class: "puces" }, f.sources.map((s) => h("li", null, lien(s.u, nomSite(s.u)), !vain && ` : ${s.p}`))))
      : h("p", null, "Prix estimé, sans source à te montrer.");
    if (vain) return [h("h2", null, "Ce que dit la cote"), nom && h("p", null, nom), sources];
    return [
      h("h2", null, "Ce que dit la cote"),
      nom ? h("p", null, nom, ` : de ${bas} à ${haut}, prix juste ${juste}${unite}${enBonEtat}.`) : enBonEtat && h("p", null, `De ${bas} à ${haut}, prix juste ${juste}${unite}${enBonEtat}.`),
      avis && h("p", null, `Mon avis à moi : ${pour(euros(arrondir(avis)), portee(e))}.`, loin && " C'est loin de la cote, sans doute une version différente. Vérifie bien le modèle."),
      h("p", null, `En vide-grenier, il part d'habitude entre ${euros(f.achat[0])} et ${euros(f.achat[1])}${unite}.`),
      f.plus?.length > 0 && [h("h3", null, "Ça vaut plus si"), puces(f.plus)],
      f.moins?.length > 0 && [h("h3", null, "Ça vaut moins si"), puces(f.moins)],
      f.pepite && h("p", { class: "pepite" }, h("b", null, "La pépite : "), f.pepite.quoi, ` (${euros(f.pepite.prix[0])} à ${euros(f.pepite.prix[1])})`),
      sources,
    ];
  });

  const complement = h("input", { id: "complement", autocomplete: "off", placeholder: "couvercle inclus, 24 cm" });
  const annonce = h("section", { class: "carte annonce" }, h("h2", null, "L'annonce de vente"));
  annonce.append(ajouter(h("div"), siPermis(() => (e.bilan.prix && app.claude?.demander ? { a: e.annonce, prix: e.prixAnnonce } : null)), ({ a, prix }) => [
    a?.texte && [
      copiable("Titre", a.texte.titre), copiable("Description", a.texte.description), a.texte.motsCles.length > 0 && copiable("Mots-clés", a.texte.motsCles.join(", ")),
      h("p", { class: "note" }, `Mets-la à ${euros(prix)} : les acheteurs négocient. Remplis ce qui est entre crochets.`),
    ],
    a?.erreur && h("p", { class: "erreur" }, expliquer(a.erreur)),
    h("p", null, h("label", { for: "complement" }, "À préciser dans l'annonce (facultatif)"), complement),
    h("button", { type: "button", class: "bouton", disabled: Boolean(a?.enCours), onclick: () => e.ecrireAnnonce({ canal: app.conseil(e).canaux.find((c) => c.annonce !== false)?.nom, complement: complement.value.trim() }) }, icone("crayon"), a?.enCours ? "J'écris…" : a?.texte ? "Réécrire" : "Écrire l'annonce"),
  ]));

  const [vers, ou] = app.precedente === "carnet" ? ["carnet", "Mon carnet"] : e.deLaCote ? ["cotes", "La cote"] : app.enquetes.has(e.origine) ? [`vu-${e.origine}`, "La table"] : ["analyser", "Retour"];
  const retour = h("div", { class: "rangee" }, h("a", { class: "retour", href: `#${vers}` }, icone("retour", 20), ou),
    !e.photos.length && e.miniature && h("img", { class: "miniature", src: e.miniature, alt: "" }));
  const el = h("article", { class: "resultat" }, retour, attente.el, h("div", { class: "deux-colonnes" },
    h("div", { class: "gauche" }, photo, place, actions, alertes, doute), h("div", { class: "droite" }, verifier, recherche, preuves, vendre, cote, annonce)));

  function maj() {
    if (e.objet && !poster) { poster = affiche(e, app); place.append(poster.el); }
    poster?.maj();
    for (const z of zones) z.maj();
    annonce.hidden = annonce.lastChild.hidden;
  }
  return { el, maj, fermer: attente.fermer };
}

function copiable(titre, texte) {
  const zoneTexte = h("p", { class: "texte" }, texte);
  return h("div", { class: "copiable" }, h("h3", null, titre), zoneTexte,
    h("button", { type: "button", class: "bouton discret", onclick: async () => {
      try {
        await navigator.clipboard.writeText(texte);
        prevenir(`${titre} : copié.`);
      } catch {
        getSelection().selectAllChildren(zoneTexte);
        prevenir("Copie refusée ici. Le texte est sélectionné : copie-le à la main.");
      }
    } }, icone("copier", 20), "Copier"));
}
