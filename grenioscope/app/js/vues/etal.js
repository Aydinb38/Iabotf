// L'étal de l'accueil : de vrais objets de la cote, avec leur vrai prix. Toucher un objet ouvre sa fiche.
import { arrondir } from "../coeur/prix.js";
import { euros, s } from "../dom.js";

// Lumière en haut à gauche : chaque objet a sa couleur, un pan d'ombre à droite et une arête claire à gauche.
const OBJETS = [
  { id: "lampe-champignon", nom: "Lampe champignon", prix: [61, 112], dessin: `
    <path d="M45 158h30l-3-9H48z" fill="#8d98a5"/><path d="M53 96h14v54H53z" fill="#c9d2dc"/><path d="M61 96h6v54h-6z" fill="#98a4b2"/>
    <path d="M16 98C16 66 36 50 60 50s44 16 44 48c-14 5-74 5-88 0z" fill="#fff6df"/><path d="M60 50c24 0 44 16 44 48-6 2-14 3-22 3.6C88 78 78 58 60 50z" fill="#e3d2a6"/>
    <path d="M24 90c1-16 9-26 19-31" fill="none" stroke="#fff" stroke-width="4" stroke-linecap="round"/>` },
  { id: "vinyle-rock-recherche", nom: "Vinyle rock", prix: [134, 131], dessin: `
    <circle cx="180" cy="122" r="35" fill="#16181d"/><circle cx="180" cy="122" r="27" fill="none" stroke="#343944"/><circle cx="180" cy="122" r="20" fill="none" stroke="#343944"/>
    <path d="M110 82l74-3 3 77-74 3z" fill="#e0293b"/><path d="M160 80l24-1 3 77-22 1z" fill="#b51b2c"/><circle cx="144" cy="117" r="22" fill="#ffd23c"/><path d="M144 95a22 22 0 0 1 0 44z" fill="#f0a91f"/>
    <path d="M118 90l34-1.5" stroke="#fff" stroke-width="5" stroke-linecap="round"/>` },
  { id: "vase-fat-lava", nom: "Vase Fat Lava", prix: [245, 119], dessin: `
    <path d="M232 62h26v10c0 10 18 20 18 46 0 24-12 40-18 41h-26c-6-1-18-17-18-41 0-26 18-36 18-46z" fill="#7c3414"/>
    <path d="M250 62h8v10c0 10 18 20 18 46 0 24-12 40-18 41h-10c8-10 14-24 14-42 0-24-12-32-12-45z" fill="#55210b"/>
    <path d="M230 62h30v8c0 7 6 12 11 20 3 8-2 15-6 10-3-4-6 3-7 10s-7 7-8-1c-1-7-5-8-7-1-2 9-9 9-10 0-1-7-6-6-10-3-4 2-6-6-2-13 5-9 9-15 9-22z" fill="#ff9d2e"/>
    <path d="M225 92c3-7 9-12 10-20" fill="none" stroke="#ffd59a" stroke-width="3" stroke-linecap="round"/>` },
  { id: "siphon-seltz", nom: "Siphon à eau de Seltz", prix: [310, 126], dessin: `
    <path d="M294 92c0-8 5-12 5-18h14c0 6 5 10 5 18v61c0 3-2 5-5 5h-14c-3 0-5-2-5-5z" fill="#63c79b"/><path d="M308 74h5c0 6 5 10 5 18v61c0 3-2 5-5 5h-6c3-1 4-3 4-6V93c0-8-3-13-3-19z" fill="#37966d"/>
    <path d="M299 97v38" stroke="#d6ffe9" stroke-width="3.5" stroke-linecap="round"/><path d="M297 58h18v16h-18z" fill="#c9d2dc"/><path d="M308 58h7v16h-7z" fill="#98a4b2"/>
    <path d="M315 60h13c4 0 6 3 6 7v9h-6v-7c0-1-1-2-2-2h-11z" fill="#c9d2dc"/><path d="M288 50h22v8h-13c-5 0-9-3-9-8z" fill="#e3e9ef"/>` },
  { id: "moulin-cafe-peugeot", nom: "Moulin à café Peugeot", prix: [367, 143], dessin: `
    <path d="M340 110h50v48h-50z" fill="#a8622c"/><path d="M374 110h16v48h-16z" fill="#7d4419"/><path d="M335 154h60v7h-60zM337 104h56v7h-56z" fill="#c67c3e"/><path d="M349 134h24v15h-24z" fill="#8c4f20"/><circle cx="361" cy="141.5" r="2.8" fill="#ffe2a8"/>
    <path d="M346 104c2-12 8-18 19-18s17 6 19 18z" fill="#c9d2dc"/><path d="M370 87c8 2 12 8 14 17h-11c0-7-1-12-3-17z" fill="#98a4b2"/><path d="M365 88V76h-26" fill="none" stroke="#3b414c" stroke-width="4.5" stroke-linejoin="round" stroke-linecap="round"/><circle cx="338" cy="69" r="6.5" fill="#3b414c"/>` },
  { id: "cocotte-le-creuset", nom: "Cocotte Le Creuset", prix: [62, 196], dessin: `
    <path d="M10 166h14v9H14a4 4 0 0 1-4-4zM114 166H98v9h12a4 4 0 0 0 4-4z" fill="#b8360d"/>
    <path d="M20 160h84v30a15 15 0 0 1-15 15H35a15 15 0 0 1-15-15z" fill="#f2581f"/><path d="M82 160h22v30a15 15 0 0 1-15 15H72c7-4 10-12 10-22z" fill="#c23d10"/>
    <path d="M15 153h94v8H15z" fill="#ff7a3d"/><path d="M22 153c3-13 18-20 40-20s37 7 40 20z" fill="#f2581f"/><path d="M78 135c14 3 22 9 24 18H84c0-7-2-13-6-18z" fill="#c23d10"/>
    <path d="M52 124h20v5c0 2-2 4-4 4H56c-2 0-4-2-4-4z" fill="#2a2d34"/><path d="M29 170v14" stroke="#ffb48e" stroke-width="4" stroke-linecap="round"/>` },
  { id: "canon-ae1", nom: "Appareil photo Canon AE-1", prix: [178, 198], dessin: `
    <path d="M160 152l5-9h26l5 9z" fill="#dbe1e8"/><path d="M182 143h9l5 9h-10z" fill="#a4afbc"/><path d="M142 146h14v7h-14zM202 147h9v6h-9z" fill="#8d98a5"/>
    <path d="M134 152h88a5 5 0 0 1 5 5v43a5 5 0 0 1-5 5h-88a5 5 0 0 1-5-5v-43a5 5 0 0 1 5-5z" fill="#dbe1e8"/><path d="M129 164h98v31h-98z" fill="#1d2026"/><path d="M212 152h10a5 5 0 0 1 5 5v43a5 5 0 0 1-5 5h-10z" fill="#000" opacity=".22"/>
    <circle cx="178" cy="178" r="25" fill="#3a3f49"/><circle cx="178" cy="178" r="18.5" fill="#14161a"/><circle cx="178" cy="178" r="12" fill="#2b4d86"/><path d="M178 166a12 12 0 0 1 0 24c5-7 5-17 0-24z" fill="#16294c"/><circle cx="173" cy="173" r="3.5" fill="#e4efff"/>` },
  { id: "game-boy-classique", nom: "Game Boy", prix: [266, 200], dessin: `
    <path d="M244 134h42a3 3 0 0 1 3 3v58a10 10 0 0 1-10 10h-35a3 3 0 0 1-3-3v-65a3 3 0 0 1 3-3z" fill="#d9d8cf"/><path d="M280 134h6a3 3 0 0 1 3 3v58a10 10 0 0 1-10 10h-3c3-2 4-5 4-9z" fill="#aeada2"/>
    <path d="M246 140h36v27a5 5 0 0 1-5 5h-31z" fill="#6d7081"/><path d="M252 144h23v22h-23z" fill="#a9b32a"/><path d="M252 144h23l-23 22z" fill="#bcc741"/>
    <path d="M249 181h5v-5h5v5h5v5h-5v5h-5v-5h-5z" fill="#2a2d34"/><circle cx="279" cy="180" r="3.9" fill="#a3164f"/><circle cx="270" cy="184" r="3.9" fill="#a3164f"/><path d="M258 197l5-2M266 197l5-2" stroke="#8b8a80" stroke-width="2.5" stroke-linecap="round"/>` },
  { id: "dinky-toys", nom: "Voiture Dinky Toys", prix: [346, 202], dessin: `
    <path d="M306 193c0-9 4-13 14-14l7-1c6-13 12-17 27-17 13 0 20 5 25 17 8 1 11 5 11 15z" fill="#ffd23c"/><path d="M368 165c5 3 8 7 11 13 8 1 11 5 11 15h-24c5-7 6-18 2-28z" fill="#e2a114"/>
    <path d="M334 178c4-9 8-11 15-11v11zM353 167c8 0 12 3 15 11h-15z" fill="#bfe3ff"/><path d="M306 190h84v5h-84z" fill="#c4860a"/>
    <circle cx="324" cy="196" r="9" fill="#1d2026"/><circle cx="324" cy="196" r="3.8" fill="#e3e9ef"/><circle cx="374" cy="196" r="9" fill="#1d2026"/><circle cx="374" cy="196" r="3.8" fill="#e3e9ef"/>` },
];

const FOND = `
  <path d="M0 146h400v62H0z" fill="#eec793"/><path d="M0 146h400v3H0z" fill="#f9dfb7"/><path d="M0 164h400M0 185h400" stroke="#d8a868" stroke-width="1.5"/>
  <path d="M0 208h400v13H0z" fill="#a9703a"/><path d="M0 221h400v5H0z" fill="#000" opacity=".22"/>
  <path d="M44 221h13L38 268H24zM76 221h13l20 47H95zM312 221h13l-19 47h-14zM344 221h13l20 47h-14z" fill="#c98f52"/><path d="M34 246h66v7H31zM302 246h66l3 7h-72z" fill="#a9703a"/>
  <g fill="#7b4a1c" opacity=".3"><path d="M48 158h52l22 5H60zM118 159h72l26 5h-84zM224 159h38l24 5h-50zM296 158h20l22 5h-30zM338 161h56l6 4h-50z"/><path d="M24 205h72l28 3H40zM134 205h92l24 3H150zM246 205h36l18 3h-42zM314 204h72l14 4h-72z"/></g>`;

const svg = (balise, props, contenu) => { const el = s(balise, props); el.innerHTML = contenu; return el; };

export function etal(app) {
  const etiquettes = new Map();
  const dessin = s("svg", { viewBox: "0 40 400 228", class: "etal", role: "group", "aria-label": "Un étal de vide-grenier. Chaque objet mène à sa cote." },
    svg("g", { "aria-hidden": "true" }, FOND),
    OBJETS.map(({ id, nom, prix: [x, y], dessin: contenu }, i) => {
      const texte = s("text", { x: 0, y: 6, "text-anchor": "middle" });
      const etiquette = s("g", { class: "etiquette", transform: `translate(${x} ${y}) rotate(${i % 2 ? 4 : -5})`, visibility: "hidden" },
        s("rect", { x: -23, y: -12, width: 46, height: 24, rx: 1.5 }), texte);
      const a = s("a", { href: `#fiche-${id}`, "aria-label": nom }, svg("g", {}, contenu), etiquette);
      etiquettes.set(id, { texte, etiquette, a, nom });
      return a;
    }));
  return {
    el: dessin,
    maj() {
      for (const [id, { texte, etiquette, a, nom }] of etiquettes) {
        const fiche = app.index.parId.get(id);
        a.toggleAttribute("hidden", app.donnees === "pretes" && !fiche);
        if (app.donnees === "erreur") a.removeAttribute("href"); // sans la cote, l'étal n'est plus qu'un dessin
        if (!fiche || texte.textContent) continue;
        const prix = euros(arrondir(fiche.revente[1]));
        texte.textContent = prix;
        etiquette.removeAttribute("visibility");
        a.setAttribute("aria-label", `${nom}, environ ${prix}`);
      }
    },
  };
}
