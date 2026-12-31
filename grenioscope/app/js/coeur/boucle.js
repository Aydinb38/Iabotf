// La boucle d'analyse : chercher, calculer, contrôler, ajuster, recommencer si c'est utile.
// Elle s'arrête quand les contrôles passent, au bout de 3 tours, ou dès qu'un tour n'apporte plus rien.
import { calculerPrix } from "./prix.js";
import { controler, calculerConfiance } from "./controles.js";
import { consigneMarche } from "./consignes.js";
import { extraireJson, lireMarche, cleUrl } from "./lecture.js";

// Contrôle raté → recherche qui y remédie, par ordre d'importance.
const REMEDES = [["preuves", "elargir"], ["ventes", "ventes"], ["accord", "preciser"], ["coherence", "contredire"], ["sources", "sourcer"]];

const identite = (c) => `${cleUrl(c.url) ?? c.titre.toLowerCase()}|${c.prix}`;

/** Un deuxième avis a cherché à contredire les prix et en a trouvé d'autres semblables. */
export const estConfirme = (tours) => tours.some((t) => t.strategie === "contredire" && t.nouveaux >= 2);

/** Chercher coûte du temps : inutile pour un objet à quelques euros, ou trop mal reconnu pour savoir quoi chercher. */
export function vautLaRecherche(objet, prix) {
  if (objet.confiance < 40) return false;
  if (!prix || prix.haut >= 12) return true;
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
  let infos = { demande: null, delai: null, precision: null, remarque: null };
  let strategie = "exacte";
  let bilan = evaluer();

  function evaluer() {
    const prix = calculerPrix({ comparables, etat: objet.etat, ancien: objet.ancien, reference, estimation: objet.estimation, rabaisAnnonce });
    const controles = controler({ identification: objet.confiance, prix, confirme: estConfirme(tours) });
    return { prix, controles, confiance: calculerConfiance({ identification: objet.confiance, prix, controles, reference }) };
  }
  const rendre = (arret, erreur = null) => ({ ...bilan, ...infos, comparables, tours, arret, erreur });

  for (;;) {
    if (signal?.aborted) return rendre("annule");
    const tour = tours.length + 1;
    essayees.add(strategie);
    surEvenement({ type: "recherche", tour, strategie });

    let releve = { comparables: [] };
    let illisible = false;
    try {
      const dejaVus = comparables.map((c) => c.url).filter(Boolean);
      const reponse = await demander(consigneMarche({ objet, strategie, prix: bilan.prix, dejaVus, aujourdhui }), { web: true, signal });
      releve = lireMarche(extraireJson(reponse.texte, "comparables"), reponse.sources);
    } catch (e) {
      if (signal?.aborted || e?.code === "cancelled") return rendre("annule");
      if (e?.code !== "json_invalide") return rendre("erreur", e);
      illisible = true;
    }

    const connus = new Set(comparables.map(identite));
    const nouveaux = releve.comparables.filter((c) => !connus.has(identite(c)));
    comparables = [...comparables, ...nouveaux];
    for (const cle of Object.keys(infos)) if (releve[cle]) infos = { ...infos, [cle]: releve[cle] };
    tours.push({ tour, strategie, nouveaux: nouveaux.length, illisible });
    bilan = evaluer();
    surEvenement({ type: "bilan", tour, strategie, nouveaux: nouveaux.length, illisible, comparables, ...bilan, ...infos });

    // La reconnaissance de l'objet ne se corrige pas par une recherche : elle demande une autre photo.
    const rates = new Set(bilan.controles.filter((c) => c.ok === false && c.id !== "identification").map((c) => c.id));
    if (!rates.size) return rendre("controles_ok");
    if (tour >= toursMax) return rendre("tours_max");
    if (tour > 1 && !nouveaux.length && !illisible) return rendre("rien_de_nouveau");
    const remede = REMEDES.find(([id, s]) => rates.has(id) && !essayees.has(s));
    if (!remede) return rendre("plus_de_piste");
    strategie = remede[1];
  }
}
