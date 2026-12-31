// La boucle d'analyse : chercher, calculer, contrôler, ajuster, recommencer si c'est utile.
// Elle s'arrête quand les contrôles passent, au bout de 3 tours, ou dès qu'un tour n'apporte plus rien.
import { calculerPrix, valeurDe } from "./prix.js";
import { controler, calculerConfiance } from "./controles.js";
import { consigneMarche } from "./consignes.js";
import { extraireJson, lireMarche, cleUrl } from "./lecture.js";

// Contrôle raté → recherche qui y remédie, par ordre d'importance.
const REMEDES = [["preuves", "elargir"], ["ventes", "ventes"], ["accord", "preciser"], ["coherence", "contredire"], ["sources", "sourcer"]];

const identite = (c) => `${cleUrl(c.url) ?? c.titre.toLowerCase()}|${c.prix}`;

/** Un deuxième avis a cherché à contredire les prix et en a trouvé d'autres semblables. */
export const estConfirme = (tours) => tours.some((t) => t.confirme);

/** Au moins deux nouveaux prix du même ordre que ceux qu'on voulait contredire, et la majorité avec eux. Un prix dont la page est introuvable ne prouve rien. */
function confirment(nouveaux, mediane, objet, rabaisAnnonce) {
  const utiles = nouveaux.filter((c) => c.statut !== "neuf" && c.recoupe !== false).map((c) => valeurDe(c, { etat: objet.etat, rabaisAnnonce }));
  const proches = utiles.filter((v) => Math.max(v / mediane, mediane / v) <= 1.6).length;
  return proches >= 2 && proches > utiles.length / 2;
}

/** Chercher coûte du temps : inutile pour un objet à quelques euros, ou trop mal reconnu pour savoir quoi chercher. */
export const estPetitPrix = (prix) => prix?.haut < 12;

export function vautLaRecherche(objet, prix) {
  if (objet.confiance < 40) return false;
  if (!estPetitPrix(prix)) return true;
  return objet.confiance < (objet.ancien ? 85 : 70);
}

/**
 * @param demander     (consigne, { web, signal }) => Promise<{ texte, sources? }>
 * @param surEvenement reçoit { type: "recherche" | "bilan", tour, strategie, ... } pour l'affichage
 * @returns toujours un résultat, même après une erreur : ce qui a été trouvé n'est jamais perdu
 */
export async function analyserMarche({ objet, reference, demander, signal, surEvenement = () => {}, toursMax = 3, rabaisAnnonce, aujourdhui }) {
  const tours = [];
  const essayees = new Set();
  let comparables = [];
  let requetes = [];
  let infos = { demande: null, precision: null, remarque: null };
  let strategie = "exacte";
  let bilan = evaluer();

  function evaluer() {
    const prix = calculerPrix({ comparables, etat: objet.etat, quantite: objet.quantite, ancien: objet.ancien, reference, estimation: objet.estimation, rabaisAnnonce });
    const controles = controler({ identification: objet.confiance, prix, confirme: estConfirme(tours) });
    return { prix, controles, confiance: calculerConfiance({ identification: objet.confiance, prix, controles, reference }) };
  }
  const rendre = (arret, erreur = null) => ({ ...bilan, ...infos, comparables, tours, arret, erreur });

  for (;;) {
    if (signal?.aborted) return rendre("annule");
    const tour = tours.length + 1;
    essayees.add(strategie);
    surEvenement({ type: "recherche", tour, strategie });

    let releve = { comparables: [], aEcarter: [], requetes: [] };
    let illisible = false;
    try {
      const reponse = await demander(consigneMarche({ objet, strategie, prix: bilan.prix, releves: comparables, requetes, infos, aujourdhui }), { web: true, signal });
      releve = lireMarche(extraireJson(reponse.texte, "comparables"), reponse.sources);
    } catch (e) {
      if (signal?.aborted || e?.code === "cancelled") return rendre("annule");
      if (e?.code !== "json_invalide") return rendre("erreur", e);
      illisible = true;
    }

    // Recherche en panne : recommencer plus large ne servirait à rien.
    if (releve.enPanne) return rendre("erreur", { code: "recherche_en_panne" });

    const connus = new Set(comparables.filter((c) => c.recoupe !== false).map(identite));
    const douteux = new Set(comparables.filter((c) => c.recoupe === false).map(identite));
    const nouveaux = releve.comparables.filter((c) => !connus.has(identite(c)) && !(c.recoupe === false && douteux.has(identite(c))));
    // Un prix dont la page restait introuvable, redonné avec une page consultée : c'est le même, il prend sa place.
    const retrouve = (a) => a.recoupe === false && nouveaux.some((c) => c.recoupe !== false && (identite(c) === identite(a) || (c.prix === a.prix && c.statut === a.statut)));
    const aEcarter = new Set(releve.aEcarter.filter((n) => comparables[n - 1] && !comparables[n - 1].ecarte));
    comparables = [...comparables.map((c, i) => (aEcarter.has(i + 1) ? { ...c, ecarte: true } : c)).filter((c) => !retrouve(c)), ...nouveaux];
    requetes = [...new Set([...requetes, ...releve.requetes])];
    for (const cle of Object.keys(infos)) if (releve[cle]) infos = { ...infos, [cle]: releve[cle] };
    const confirme = strategie === "contredire" && confirment(nouveaux, bilan.prix.mediane, objet, rabaisAnnonce);
    const apport = { tour, strategie, nouveaux: nouveaux.length, ecartes: aEcarter.size, illisible, confirme };
    tours.push(apport);
    bilan = evaluer();
    surEvenement({ type: "bilan", ...apport, comparables, ...bilan, ...infos });

    // La reconnaissance de l'objet ne se corrige pas par une recherche : elle demande une autre photo.
    // Une dernière réponse illisible n'a rien vérifié : ça se dit, et ça se retente.
    const finir = (raison) => (illisible ? rendre("erreur", { code: "json_invalide" }) : rendre(raison));
    const rates = new Set(bilan.controles.filter((c) => c.ok === false && c.id !== "identification").map((c) => c.id));
    if (!rates.size) return rendre("controles_ok");
    if (tour >= toursMax) return finir("tours_max");
    if (tour > 1 && !nouveaux.length && !aEcarter.size && !illisible) return rendre("rien_de_nouveau");
    const remede = REMEDES.find(([id, s]) => rates.has(id) && !essayees.has(s));
    if (!remede) return finir("plus_de_piste");
    strategie = remede[1];
  }
}
