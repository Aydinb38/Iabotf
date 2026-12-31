// Le résultat d'une analyse, ou une fiche de la cote : même écran, avec ce qu'on sait à ce moment-là.
import { ALERTES, ENVOIS, ETATS } from "../coeur/categories.js";
import { alertesDe } from "../coeur/analyse.js";
import { arrondir, STATUTS } from "../coeur/prix.js";
import { SEUILS } from "../coeur/controles.js";
import { STATUTS_CARNET } from "../coeur/carnet.js";
import { dialogue, euros, h, icone, lien, lireMontant, moisCourt, nomPays, nomSite, prevenir, saisieEuros } from "../dom.js";
import { estDefinitif, expliquer } from "../services/claude.js";
import { affiche, boutonPhoto, etiquette, zone } from "./composants.js";

const STRATEGIES = {
  exacte: ["Je cherche ce modèle précis", "Modèle précis"],
  elargir: ["Trop peu de prix : j'élargis aux modèles proches", "Modèles proches"],
  ventes: ["Que des annonces : je cherche des ventes conclues", "Ventes conclues"],
  preciser: ["Prix trop écartés : je cherche ce qui fait la différence", "Ce qui change le prix"],
  contredire: ["Prix surprenant : j'essaie de prouver qu'il est faux", "Deuxième avis"],
  sourcer: ["Prix mal sourcés : je reprends les pages une à une", "Pages vérifiées"],
};
const ARRETS = {
  controles_ok: "Tous les contrôles passent, je m'arrête là.",
  tours_max: "Trois recherches faites, je m'arrête là.",
  rien_de_nouveau: "Plus rien de nouveau à trouver.",
  plus_de_piste: "Plus de piste utile à explorer.",
  annule: "Recherche arrêtée.",
  erreur: "La recherche s'est interrompue avant la fin.",
};
const DEMANDE = { forte: "Très demandé", moyenne: "Demande normale", faible: "Peu demandé" };
const VITESSE = { forte: "part souvent en moins d'une semaine", moyenne: "compte une à quatre semaines", faible: "compte plus d'un mois" };
const FIABILITE = { A: "Prix recoupés sur plusieurs sources", B: "Prix recoupés en partie", C: "Prix à prendre avec prudence" };

const pluriel = (n, un, plusieurs = `${un}s`) => `${n} ${n > 1 ? plusieurs : un}`;
const apportDuTour = ({ illisible, nouveaux, ecartes }) => (illisible ? "réponse illisible" : nouveaux === undefined ? "interrompu" : [nouveaux && pluriel(nouveaux, "nouveau prix", "nouveaux prix"), ecartes && pluriel(ecartes, "écarté")].filter(Boolean).join(", ") || "rien de nouveau");
const puces = (liste) => h("ul", { class: "puces" }, liste.map((t) => h("li", null, t)));

/** Écran d'attente pendant que Claude regarde la photo, et ses suites quand ça ne marche pas. */
export function attenteReconnaissance(e, app) {
  const debut = Date.now();
  const duree = h("span", { class: "duree" });
  const horloge = setInterval(() => {
    if (!duree.isConnected && Date.now() - debut > 2000) { clearInterval(horloge); return; }
    duree.textContent = `${Math.round((Date.now() - debut) / 1000)} s`;
  }, 1000);
  return zone(h("section", { class: "attente-photo" }), () => (e.objet || e.etape === "table" ? null : { etape: e.etape, enVue: e.enVue, erreur: e.erreur && { message: expliquer(e.erreur), definitif: estDefinitif(e.erreur) }, sansClaude: app.claude?.mode === "aucun" }), ({ etape, enVue, erreur, sansClaude }) => {
    const image = e.photos[0] && h("img", { src: e.photos[0].url, alt: "Ta photo" });
    const reessayer = h("button", { type: "button", class: "bouton principal", onclick: () => e.demarrer() }, "Réessayer");
    const autre = h("a", { class: "bouton", href: "#analyser" }, "Autre photo");
    const message = (titre, texte, ...actions) => h("div", { class: "carte" }, h("h1", null, titre), h("p", null, texte), h("div", { class: "rangee" }, actions));
    if (sansClaude) return [image, message("Claude n'est pas disponible ici", "Cherche plutôt l'objet dans la cote : tu auras son prix et ta limite d'achat.", h("a", { class: "bouton principal", href: "#cotes" }, icone("chercher"), "Ouvrir la cote"))];
    if (etape === "erreur") return [image, message("L'analyse n'a pas abouti", erreur.message, !erreur.definitif && reessayer, autre)];
    if (etape === "vide") return [image, message("Je ne vois pas d'objet à vendre", "Rapproche-toi, évite le contre-jour et cadre l'objet en entier.", autre, reessayer)];
    if (etape === "arretee") return [image, message("Analyse arrêtée", "Ta photo est toujours là.", reessayer, autre)];
    return [image, h("div", { class: "carte", "aria-live": "polite" },
      h("h1", null, etape === "attente" ? "Connexion à Claude…" : e.photos.length ? "Je regarde la photo…" : "Je réfléchis…"),
      enVue.length > 0 && h("ul", { class: "en-vue" }, enVue.map((n) => h("li", null, icone("oui", 18), n))),
      h("div", { class: "avancement" }, h("i")),
      h("div", { class: "rangee" }, h("p", { class: "note" }, "D'habitude, moins d'une minute. ", duree), h("button", { type: "button", class: "bouton discret", onclick: () => { e.arreter(); if (e.etape === "attente") location.hash = "analyser"; } }, icone("arret", 20), "Arrêter")))];
  });
}

export function vueResultat(e, app) {
  const attente = attenteReconnaissance(e, app);
  const zones = [attente];
  const ajouter = (el, lire, dessiner) => { const z = zone(el, () => (e.objet ? lire() : null), dessiner); zones.push(z); return z.el; };
  const carte = (classe, lire, dessiner) => ajouter(h("section", { class: `carte ${classe}` }), lire, dessiner);

  const photo = ajouter(h("figure", { class: "photo" }), () => (e.photos.length ? e.photos.map((p) => p.url) : null), (images) => images.map((src, i) => h("img", { src, alt: i ? "" : e.objet.nom })));

  const place = h("div");
  let poster = null;

  const actions = ajouter(h("div", { class: "actions" }), () => ({ rang: app.carnet.objets.find((o) => o.id === e.id)?.statut ?? null, prix: e.prixDemande, pret: Boolean(app.stockage) }), ({ rang }) => {
    if (rang) return h("a", { class: "bouton", href: "#carnet" }, icone("carnet"), `Dans ton carnet : ${STATUTS_CARNET[rang].toLowerCase()}`);
    return [
      h("button", { type: "button", class: "bouton principal", onclick: acheter }, icone("oui"), "Je l'achète"),
      h("button", { type: "button", class: "bouton", onclick: async () => { await app.ranger(e, "vu"); if (e.deLaCote) prevenir("Ajouté à ton carnet."); } }, icone("carnet"), "Garder"),
    ];
  });
  async function acheter() {
    const paye = await dialogue("Tu l'achètes combien ?", h("p", null, h("label", { for: "prix-paye" }, "Prix payé"), h("span", { class: "avec-euro" }, h("input", { id: "prix-paye", name: "prix", inputmode: "decimal", autocomplete: "off", value: saisieEuros(e.prixDemande) }), "€")), {
      valider: "Ajouter au stock",
      lire: (f) => lireMontant(f.get("prix")) ?? "Écris un montant, par exemple 5 ou 2,50.",
    });
    if (paye === null) return;
    await app.ranger(e, "achete", paye);
    if (e.deLaCote) prevenir("Ajouté à ton stock.");
  }

  const alertes = ajouter(h("div", { class: "alertes" }), () => alertesDe(e.objet, e.reference), (liste) => liste.map((a) => h("section", { class: "alerte" }, icone("attention", 28), h("div", null, h("h2", null, ALERTES[a.niveau]), h("p", null, a.texte)))));

  const doute = carte("doute", () => (!e.enCours && !e.deLaCote && app.claude?.demander ? { faible: e.objet.confiance < 60, photoUtile: e.objet.photoUtile, photos: app.claude.photos > 0 } : null), ({ faible, photoUtile, photos }) => [
    h("h2", null, faible ? "Je ne suis pas sûr de l'objet" : photoUtile ? "Pour affiner le prix" : "Ce n'est pas ça ?"),
    h("p", null, photoUtile ? `La photo qui aiderait le plus : ${photoUtile.replace(/\.$/, "")}.` : "Ajoute une photo de près (dessous, étiquette, signature) ou écris ce que c'est."),
    h("div", { class: "rangee" },
      photos && boutonPhoto({ id: "photo-plus", texte: "Ajouter une photo", classe: faible ? "bouton principal" : "bouton discret", surFichier: (f) => app.ajouterPhoto(e, f) }),
      h("button", { type: "button", class: "bouton discret", onclick: preciser }, icone("crayon"), "Écrire")),
  ]);
  async function preciser() {
    const texte = await dialogue("C'est quoi exactement ?", h("p", null, h("label", { for: "precision" }, "Marque, modèle, inscription, taille…"), h("textarea", { id: "precision", name: "texte", rows: 3 })), {
      valider: "Refaire l'analyse", lire: (f) => ({ texte: f.get("texte").trim() }).texte.length < 3 ? "Écris au moins un mot." : { texte: f.get("texte").trim() },
    });
    if (texte) e.completer({ description: texte.texte });
  }

  const recherche = carte("recherche", () => ({ etape: e.etape, journal: e.journal, arret: e.arret, erreur: e.erreur && expliquer(e.erreur), controles: e.bilan.controles, peut: e.peutChercher, infos: e.infos, connexion: !app.claude }), ({ etape, journal, arret, erreur, controles, peut, infos, connexion }) => {
    if (etape === "reconnaissance") return [h("h2", null, "Je regarde l'objet de plus près…"), h("div", { class: "avancement" }, h("i"))];
    const enCours = etape === "recherche";
    if (!enCours && !journal.length && !peut && !erreur) return null;
    const faits = controles.filter((c) => c.ok !== null);
    return [
      h("h2", null, enCours ? "Je vérifie le prix sur le web…" : journal.length ? "Comment j'ai trouvé ce prix" : "Vérifier le prix sur le web"),
      !enCours && !journal.length && !connexion && h("p", null, e.deLaCote ? "Je peux chercher les ventes et les annonces du moment pour cet objet." : "C'est un petit prix, je n'ai pas lancé de recherche. Tu peux la demander."),
      journal.length > 0 && h("ol", { class: "journal", "aria-live": "polite" }, journal.map((t) => (t.enCours
        ? h("li", { class: "en-cours" }, h("b", null, `${STRATEGIES[t.strategie][0]}…`))
        : h("li", null, icone(t.nouveaux || t.ecartes ? "oui" : "non", 20), h("span", null, h("b", null, STRATEGIES[t.strategie][1]), ` : ${apportDuTour(t)}`))))),
      enCours && h("div", { class: "avancement" }, h("i")),
      enCours && h("div", { class: "rangee" }, h("p", { class: "note" }, "Le prix ci-dessus est déjà utilisable. Il s'affine tout seul."), h("button", { type: "button", class: "bouton discret", onclick: () => e.arreter() }, icone("arret", 20), "Arrêter")),
      !enCours && journal.length > 0 && [
        (ARRETS[arret] || erreur) && h("p", { class: "note" }, erreur ?? ARRETS[arret]),
        h("ul", { class: "controles" }, faits.map((c) => h("li", { class: c.ok ? "ok" : "rate" }, icone(c.ok ? "oui" : "attention", 20), c.texte))),
      ],
      !enCours && !journal.length && erreur && h("p", { class: "erreur" }, erreur),
      !enCours && infos.precision && h("p", null, h("b", null, "À savoir : "), infos.precision),
      !enCours && infos.remarque && h("p", null, h("b", null, "Attention : "), infos.remarque),
      !enCours && peut && h("button", { type: "button", class: journal.length ? "bouton discret" : "bouton principal", onclick: () => e.chercher() }, icone("chercher"), journal.length ? "Relancer la recherche" : "Chercher les prix"),
    ];
  });

  const preuves = carte("preuves", () => (e.comparables.length && e.bilan.prix ? { prix: e.bilan.prix } : null), ({ prix }) => {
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

  const verifier = carte("verifier", () => {
    const { reference, objet } = e;
    const gestes = [...new Set([...objet.aVerifier, ...(reference?.verifier ?? [])])].slice(0, 6);
    return { gestes, indices: objet.indices, defauts: objet.defauts, pieges: reference?.pieges ?? [] };
  }, ({ gestes, indices, defauts, pieges }) => (gestes.length + indices.length + defauts.length + pieges.length === 0 ? null : [
    gestes.length > 0 && [h("h2", null, "À vérifier avant de payer"), puces(gestes)],
    pieges.length > 0 && [h("h3", null, "Les pièges"), puces(pieges)],
    indices.length > 0 && [h("h3", null, "Ce que je vois"), puces(indices)],
    defauts.length > 0 && [h("h3", null, "Défauts repérés"), puces(defauts)],
  ]));

  const vendre = carte("vendre", () => {
    const { reference: f, infos } = e;
    const demande = infos.demande ?? f?.demande;
    // Le délai de la cote ne vaut plus si le marché du moment dit autre chose.
    const { canaux, refus } = app.conseil(e);
    return { canaux, refus, demande, delai: demande === f?.demande ? f?.delai : undefined, envoi: e.objet.envoi };
  }, ({ canaux, refus, demande, delai, envoi }) => {
    if (!canaux.length) return null;
    const ligne = (c) => h("li", null, h("span", { class: "nom" }, h("b", null, c.nom), h("small", null, c.conseil)), h("span", { class: "net" }, h("b", null, euros(Math.max(0, Math.round(c.net)))), h("small", null, "pour toi")));
    return [
      h("h2", null, "Où le revendre"),
      h("p", null, [DEMANDE[demande], delai ? `compte ${delai > 45 ? `${Math.round(delai / 30)} mois` : pluriel(delai, "jour")}` : VITESSE[demande], ENVOIS[envoi].toLowerCase()].filter(Boolean).join(", ") + "."),
      h("ul", { class: "liste canaux" }, canaux.slice(0, 3).map(ligne)),
      canaux.length > 3 && h("details", null, h("summary", null, "Les autres sites"), h("ul", { class: "liste canaux" }, canaux.slice(3).map(ligne))),
      refus.length > 0 && h("p", { class: "note" }, `${new Intl.ListFormat("fr").format(refus)} ${refus.length > 1 ? "n'acceptent" : "n'accepte"} pas ce genre d'objet.`),
    ];
  });

  const cote = carte("cote", () => (e.reference ? { f: e.reference, avis: e.objet.estimation?.juste ?? null, loin: e.bilan.prix.desaccord > SEUILS.desaccord, chacun: e.objet.quantite > 1 && (e.reference.pieces ?? 1) === 1 } : null), ({ f, avis, loin, chacun }) => [
    h("h2", null, "Ce que dit la cote"),
    !e.deLaCote && h("p", null, h("a", { href: `#fiche-${f.id}` }, f.nom), ` : de ${euros(f.revente[0])} à ${euros(f.revente[2])}, prix juste ${euros(f.revente[1])}${chacun ? " la pièce" : ""}.`),
    avis && h("p", null, `Mon avis à moi : ${euros(arrondir(avis))}.`, loin && " C'est loin de la cote, sans doute une version différente. Vérifie bien le modèle."),
    h("p", null, `En vide-grenier, il part d'habitude entre ${euros(f.achat[0])} et ${euros(f.achat[1])}.`),
    f.plus?.length > 0 && [h("h3", null, "Ça vaut plus si"), puces(f.plus)],
    f.moins?.length > 0 && [h("h3", null, "Ça vaut moins si"), puces(f.moins)],
    f.pepite && h("p", { class: "pepite" }, h("b", null, "La pépite : "), f.pepite.quoi, ` (${euros(f.pepite.prix[0])} à ${euros(f.pepite.prix[1])})`),
    h("details", null, h("summary", null, `${FIABILITE[f.fiab]} : ${pluriel(f.sources.length, "source")}`), h("ul", { class: "puces" }, f.sources.map((s) => h("li", null, lien(s.u, nomSite(s.u)), ` : ${s.p}`)))),
  ]);

  const complement = h("input", { id: "complement", autocomplete: "off", placeholder: "couvercle inclus, 24 cm" });
  const annonce = h("section", { class: "carte annonce" }, h("h2", null, "L'annonce de vente"));
  annonce.append(ajouter(h("div"), () => (e.bilan?.prix && app.claude?.demander ? { a: e.annonce, prix: e.bilan.prix.juste } : null), ({ a, prix }) => [
    a?.texte && [
      copiable("Titre", a.texte.titre), copiable("Description", a.texte.description), a.texte.motsCles.length > 0 && copiable("Mots-clés", a.texte.motsCles.join(", ")),
      h("p", { class: "note" }, `Mets-la à ${euros(Math.round(prix * 1.1))} : les acheteurs négocient. Remplis ce qui est entre crochets.`),
    ],
    a?.erreur && h("p", { class: "erreur" }, expliquer(a.erreur)),
    h("p", null, h("label", { for: "complement" }, "À préciser dans l'annonce (facultatif)"), complement),
    h("button", { type: "button", class: "bouton", disabled: Boolean(a?.enCours), onclick: () => e.ecrireAnnonce({ canal: app.conseil(e).canaux[0]?.nom, complement: complement.value.trim() }) }, icone("crayon"), a?.enCours ? "J'écris…" : a?.texte ? "Réécrire" : "Écrire l'annonce"),
  ]));

  const [vers, ou] = e.deLaCote ? ["cotes", "La cote"] : app.enquetes.has(e.origine) ? [`vu-${e.origine}`, "La table"] : ["analyser", "Retour"];
  const retour = h("div", { class: "rangee" }, h("a", { class: "retour", href: `#${vers}` }, icone("retour", 20), ou),
    !e.photos.length && e.miniature && h("img", { class: "miniature", src: e.miniature, alt: "" }));
  const el = h("article", { class: "resultat" }, retour, attente.el, h("div", { class: "deux-colonnes" }, h("div", { class: "gauche" }, photo, place, actions, alertes, doute), h("div", { class: "droite" }, recherche, preuves, verifier, vendre, cote, annonce)));

  return {
    el,
    maj() {
      if (e.objet && !poster) { poster = affiche(e, app); place.append(poster.el); }
      poster?.maj();
      for (const z of zones) z.maj();
      annonce.hidden = !e.objet || !e.bilan?.prix || !app.claude?.demander;
      el.classList.toggle("sans-objet", !e.objet);
    },
  };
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
