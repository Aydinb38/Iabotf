// Construction de la page. Les textes passent toujours par des nœuds texte : rien de ce que renvoie Claude
// ou le web n'est interprété comme du HTML.

const ATTRIBUTS_DIRECTS = new Set(["value", "checked", "disabled", "hidden", "open", "selected"]);

/** « 5 000 € », « 15 % », « Combien ? » : ces espaces ne doivent pas se couper en fin de ligne. */
export const insecable = (t) => t.replace(/ (?=[:;?!%€»])|(?<=«) |(?<=\d) (?=\d{3}(?!\d))/g, "\u00a0");

export function h(balise, props, ...enfants) {
  const el = document.createElement(balise);
  for (const [cle, v] of Object.entries(props ?? {})) {
    if (v === null || v === undefined || v === false) continue;
    if (cle.startsWith("on")) el.addEventListener(cle.slice(2).toLowerCase(), v);
    else if (cle === "class") el.className = v;
    else if (cle === "style") for (const [k, x] of Object.entries(v)) el.style.setProperty(k, x);
    else if (ATTRIBUTS_DIRECTS.has(cle)) el[cle] = v;
    else el.setAttribute(cle, v === true ? "" : v);
  }
  const contenu = enfants.flat(Infinity).filter((x) => x !== null && x !== undefined && x !== false && x !== "");
  el.append(...contenu.map((x) => (typeof x === "string" && balise !== "textarea" ? insecable(x) : x)));
  return el;
}

const TRACES = {
  photo: '<path d="M3 8.5A1.5 1.5 0 0 1 4.5 7h2.6l1.4-2.2h7L16.9 7h2.6A1.5 1.5 0 0 1 21 8.5v9a1.5 1.5 0 0 1-1.5 1.5h-15A1.5 1.5 0 0 1 3 17.5z"/><circle cx="12" cy="12.8" r="3.6"/>',
  table: '<path d="M2.5 9.5h19M5 9.5 3.5 20M19 9.5 20.5 20M8 9.5V5h4v4.5M14.5 9.5V6.5h3v3"/>',
  chercher: '<circle cx="10.5" cy="10.5" r="6.5"/><path d="m15.5 15.5 5 5"/>',
  carnet: '<path d="M6 3.5h11.5A1.5 1.5 0 0 1 19 5v14a1.5 1.5 0 0 1-1.5 1.5H6zM6 3.5v17M9.5 8.5h6M9.5 12h6"/><path d="M4 7h3M4 12h3M4 17h3"/>',
  reperes: '<circle cx="12" cy="12" r="8.5"/><path d="M12 11v5.5M12 7.6v.2"/>',
  oui: '<path d="m4.5 12.5 5 5 10-11"/>',
  non: '<path d="m6 6 12 12M18 6 6 18"/>',
  attention: '<path d="M12 4 2.8 19.5h18.4zM12 10v4.5M12 17v.2"/>',
  retour: '<path d="M14.5 5 7.5 12l7 7"/>',
  suite: '<path d="m9.5 5 7 7-7 7"/>',
  plus: '<path d="M12 5v14M5 12h14"/>',
  copier: '<rect x="8.5" y="8.5" width="11" height="12" rx="1.5"/><path d="M15.5 8.5v-3A1.5 1.5 0 0 0 14 4H6a1.5 1.5 0 0 0-1.5 1.5V15A1.5 1.5 0 0 0 6 16.5h2.5"/>',
  poubelle: '<path d="M4.5 6.5h15M9.5 6.5V4h5v2.5M6.5 6.5l.9 13.5h9.2l.9-13.5M10.2 10v6.5M13.8 10v6.5"/>',
  crayon: '<path d="m4 20 1-4.5L16.5 4 20 7.5 8.5 19z"/>',
  fichier: '<path d="M12 4v10.5m-4-4 4 4 4-4M4.5 19.5h15"/>',
  arret: '<rect x="6.5" y="6.5" width="11" height="11" rx="1.5"/>',
};

export function icone(nom, taille = 24) {
  const s = document.createElementNS("http://www.w3.org/2000/svg", "svg");
  for (const [k, v] of Object.entries({ viewBox: "0 0 24 24", width: taille, height: taille, fill: "none", stroke: "currentColor", "stroke-width": 2, "stroke-linecap": "round", "stroke-linejoin": "round", "aria-hidden": "true", class: "icone" })) s.setAttribute(k, v);
  s.innerHTML = TRACES[nom];
  return s;
}

export function s(balise, props, ...enfants) {
  const el = document.createElementNS("http://www.w3.org/2000/svg", balise);
  for (const [k, v] of Object.entries(props ?? {})) if (v !== null && v !== undefined && v !== false) el.setAttribute(k, v);
  el.append(...enfants.flat(Infinity).filter((x) => x !== null && x !== undefined && x !== false));
  return el;
}

/** 12 → « 12 € », 2.5 → « 2,50 € », 1250 → « 1 250 € » (espaces insécables). */
export function euros(v) {
  const entier = Math.abs(v - Math.round(v)) < 0.005;
  return `${v.toLocaleString("fr-FR", { minimumFractionDigits: entier ? 0 : 2, maximumFractionDigits: entier ? 0 : 2 })}\u00a0€`;
}

/** Montant tel qu'on le tape dans un champ : 12.5 → « 12,50 ». */
export const saisieEuros = (v) => (v === undefined || v === null ? "" : (Number.isInteger(v) ? String(v) : v.toFixed(2)).replace(".", ","));

export function dateCourte(iso) {
  const [a, m, j] = String(iso ?? "").split("-").map(Number);
  return a && m && j ? new Date(a, m - 1, j).toLocaleDateString("fr-FR", { day: "numeric", month: "short", year: "numeric" }) : "";
}

/** « 2026-11 » → « nov. 2026 ». Tout autre texte reste tel quel. */
export function moisCourt(texte) {
  const [, a, m] = /^(\d{4})-(\d{2})(?:-\d{2})?$/.exec(texte ?? "") ?? [];
  return a && m >= 1 && m <= 12 ? new Date(a, m - 1).toLocaleDateString("fr-FR", { month: "short", year: "numeric" }) : texte ?? "";
}

/** « US » → « États-Unis ». Rien pour la France, ni pour un pays inconnu. */
export const nomPays = (code) => (code && code !== "FR" ? new Intl.DisplayNames("fr", { type: "region" }).of(code) : "");

/** Date du jour au format AAAA-MM-JJ, dans le fuseau de l'utilisateur. */
export function aujourdhui() {
  const d = new Date();
  return [d.getFullYear(), String(d.getMonth() + 1).padStart(2, "0"), String(d.getDate()).padStart(2, "0")].join("-");
}

/** Montant tapé à la main : « 2,50 », « 2€50 », « 1 250 € », « 12 euros ». undefined si on ne peut pas en être sûr. */
export function lireMontant(texte) {
  const t = String(texte ?? "").toLowerCase().replace(/\s/g, "").replace(/euros?$/, "€");
  const [lu, entier, centimes] = /^€?(\d{1,3}(?:\.\d{3})+|\d*)(?:[,.€](\d{1,2}))?€?$/.exec(t) ?? [];
  if (!lu || !(entier || centimes)) return undefined;
  const n = Number(`${entier.replaceAll(".", "") || 0}.${centimes ?? 0}`);
  return n < 1e6 ? n : undefined;
}

/** Lien externe sûr : seulement http(s), sinon simple texte. */
export function lien(url, ...enfants) {
  return /^https?:\/\//i.test(url ?? "") ? h("a", { href: url, target: "_blank", rel: "noopener noreferrer" }, ...enfants) : h("span", null, ...enfants);
}

export function nomSite(url) {
  try { return new URL(url).hostname.replace(/^www\./, ""); } catch { return String(url ?? ""); }
}

/** Liens vers les sites cités, chacun nommé une seule fois. */
export function liensSources(urls) {
  const parSite = new Map(urls.map((u) => [nomSite(u), u]).reverse());
  return [...parSite].reverse().map(([nom, u], i) => [i ? ", " : "", lien(u, nom)]);
}

let minuteur;
/** Petit message en bas d'écran, avec une action facultative (« Annuler »). Un message vide efface le précédent. */
export function prevenir(message, action) {
  const zone = document.getElementById("message");
  clearTimeout(minuteur);
  zone.replaceChildren(...(message ? [h("span", null, message)] : []), ...(action ? [h("button", { type: "button", onclick: () => { zone.replaceChildren(); action.faire(); } }, action.texte)] : []));
  minuteur = setTimeout(() => zone.replaceChildren(), Math.max(action ? 7000 : 4000, 80 * message.length)); // le temps de le lire
}

/** Fenêtre de saisie. Rend la valeur choisie, ou null si l'utilisateur ferme. */
export function dialogue(titre, corps, { valider = "Enregistrer", lire }) {
  return new Promise((resoudre) => {
    let valeur = null;
    const erreur = h("p", { class: "erreur", role: "alert" });
    const d = h("dialog", { "aria-label": titre, onclose: () => { d.remove(); resoudre(valeur); } },
      h("form", { method: "dialog", novalidate: true, onsubmit: (e) => {
        e.preventDefault();
        const r = lire(new FormData(e.target));
        if (typeof r === "string") { erreur.textContent = r; return; }
        valeur = r;
        d.close();
      } },
      h("h2", null, titre), corps, erreur,
      h("div", { class: "rangee" }, h("button", { type: "button", class: "bouton discret", onclick: () => d.close() }, "Annuler"), h("button", { class: "bouton principal" }, valider))));
    document.body.append(d);
    d.showModal();
  });
}
