// Toute une table sur une photo : chaque objet repéré porte un numéro et son prix.
import { alertesDe, estInterdit } from "../coeur/analyse.js";
import { euros, h, icone } from "../dom.js";
import { couleurDe, etiquette, occupe, portee, pour, prixAffiche, zone } from "./composants.js";
import { attenteReconnaissance } from "./resultat.js";

const OBJETS_MAX = 12; // la consigne n'en demande pas plus par photo

/** Le conseil en quelques mots. Rien si l'objet n'a pas de prix, ou s'il est interdit : l'alerte le dit déjà. */
function conseilCourt({ objet, demande, decision, avis, neuf, cherche }) {
  const { verdict, raison, achatMax, prudence } = decision ?? {};
  const max = () => `${pour(`${euros(achatMax)} au plus`, portee({ objet }))}${{ copie: ", et seulement s'il est vrai", doute: ", si c'est bien lui", controle: ", après vérification", neuf: neuf && `, sauf s'il se vend neuf ${euros(neuf.prix)}` }[prudence] ?? ""}`;
  const aVerifier = prudence === "copie" ? "seulement s'il est vrai" : "vérifie d'abord";
  if (!decision || raison === "interdit") return "";
  if (raison === "gratuit") return `Donné : ${verdict === "verifie" ? aVerifier : "prends-le"}`;
  if (raison === "sans_valeur") return "À laisser : il se revend trop peu";
  if (raison === "incertain") return "À laisser : prix trop incertain";
  if (raison === "mauvais_achat") return avis === "gratuit" ? "À prendre seulement s'il est donné" : "À laisser : mauvais achat";
  if (verdict === "plafond") return `Paie ${max()}`;
  return `${pour(`Demandé ${euros(demande)}`, portee({ objet }))} : ${{ fonce: cherche ? "bon signe, je vérifie" : "fonce", verifie: aVerifier, negocie: max(), laisse: "laisse" }[verdict]}`;
}

export function vueTable(e, app) {
  const attente = attenteReconnaissance(e, app);
  const reference = (objet) => app.index.parId.get(objet.fiche);

  /** Le plus cher d'abord, l'interdit à la fin, d'après la photo de la table : un prix affiné ensuite ne change pas les numéros. */
  const ranges = () => {
    const rang = ({ objet, bilan }) => (estInterdit(objet, reference(objet)) ? -1 : bilan.prix?.juste ?? 0);
    return [...e.objets].sort((a, b) => rang(b) - rang(a));
  };

  /** Ce qu'on sait d'un objet de la table : mis à jour s'il a déjà été regardé de près, avec la décision qui va avec. */
  const regarder = (o) => {
    const suite = app.enquetes.get(o.enquete);
    const { objet, bilan, demande } = suite?.objet ? { objet: { ...suite.objet, cadre: o.objet.cadre }, bilan: suite.bilan, demande: suite.prixDemande } : { ...o, demande: o.objet.prixAffiche ?? undefined };
    const f = reference(objet);
    const { decision } = app.conseil({ objet, bilan, reference: f, prixDemande: demande });
    return { objet, bilan, demande, decision, alerte: alertesDe(objet, f)[0], avis: f?.avis, cherche: Boolean(suite && occupe(suite)) };
  };

  const contenu = zone(h("div"), () => (e.etape === "table" ? { objets: ranges().map(regarder), image: e.photos[0]?.url } : null), ({ objets, image }) => {
    const ouvrir = (i) => app.analyserDeLaTable(ranges()[i], e);
    const chiffres = objets.some((o) => typeof prixAffiche(o) === "number");
    const milieu = ({ x, y, l, h: haut }) => ({ gauche: x + l / 2, haut: y + haut / 2 });
    const reperer = ({ objet, bilan, decision, cherche }, i) => {
      const { gauche, haut } = milieu(objet.cadre);
      const prix = prixAffiche({ bilan, decision });
      return h("button", { type: "button", class: `reperage ${gauche > 0.6 ? "a-gauche" : ""}`, style: { left: `${100 * gauche}%`, top: `${100 * haut}%` }, "aria-label": `${i + 1}. ${objet.nom}`, onclick: () => ouvrir(i) },
        h("b", { class: couleurDe(decision, cherche) }, i + 1), prix !== undefined && etiquette(prix, couleurDe(decision, cherche)));
    };
    const decrire = ({ objet, bilan, demande, alerte, decision, avis, cherche }, i) => {
      const prix = prixAffiche({ bilan, decision });
      const fourchette = typeof prix === "number" ? `de ${bilan.prix.bas.toLocaleString("fr-FR")} à ${euros(bilan.prix.haut)}${objet.confiance < 60 ? ", à vérifier" : ""}` : prix ? "" : "prix inconnu";
      return h("li", null, h("button", { type: "button", onclick: () => ouvrir(i) },
        h("b", { class: "numero" }, i + 1),
        h("span", { class: "nom" }, h("b", null, objet.nom), h("small", null, fourchette), h("small", { class: "conseil-court" }, conseilCourt({ objet, demande, decision, avis, neuf: bilan.prix?.neuf, cherche })), alerte && h("small", { class: "alerte-courte" }, icone("attention", 16), alerte.texte)),
        etiquette(prix, couleurDe(decision, cherche))));
    };
    return [
      h("h1", null, objets.length > 1 ? `${objets.length} objets repérés` : "Un objet repéré"),
      h("p", { class: "sous-titre" }, `${chiffres ? "Prix de revente, du plus cher au moins cher. " : ""}Touche un objet pour chercher ses vrais prix.`),
      (e.incomplet || objets.length >= OBJETS_MAX) && h("p", { class: "sous-titre" }, "Il y a peut-être d'autres objets. Pour les voir, photographie la table en plusieurs fois."),
      h("div", { class: "deux-colonnes" },
        image && h("figure", { class: "table-photo" }, h("img", { src: image, alt: "La table photographiée" }), objets.map((o, i) => o.objet.cadre && reperer(o, i))),
        h("ol", { class: "liste reperes-table" }, objets.map(decrire))),
    ];
  });
  return { el: h("article", { class: "table" }, h("a", { class: "retour", href: "#analyser" }, icone("retour", 20), "Retour"), attente.el, contenu.el), maj() { attente.maj(); contenu.maj(); }, fermer: attente.fermer };
}
