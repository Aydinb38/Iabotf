// Accès à Claude. Deux façons de tourner, une seule interface :
//  - page ouverte dans Claude : l'analyse utilise le compte de la personne, sans clé ;
//  - version autonome : le petit serveur local (serveur.mjs) parle à l'API.
// Sans l'une ni l'autre, l'appli reste utile avec la cote de référence.

const ABSENT = { mode: "aucun", photos: 0, web: false, demander: null };

// Codes après lesquels il ne sert à rien de reproposer l'analyse.
const DEFINITIFS = new Set(["not_granted", "sampling_disabled", "not_declared", "capability_disabled", "capability_removed", "cle_absente", "credit_epuise", "refuse", "demande_refusee"]);

const MESSAGES = {
  rate_limited: "Trop de demandes d'un coup. Attends une minute puis réessaie.",
  session_expired: "Ta session Claude a expiré. Reconnecte-toi puis réessaie.",
  image_rejected: "Cette photo n'a pas pu être lue. Essaie avec une autre.",
  images_unavailable: "Les photos ne sont pas acceptées ici. Décris plutôt l'objet par écrit.",
  web_search_unavailable: "La recherche web n'est pas disponible ici.",
  recherche_en_panne: "La recherche web ne répond pas en ce moment. Le prix affiché n'a pas pu être vérifié en ligne.",
  refused: "Claude n'a pas voulu analyser cette demande. Cadre seulement l'objet et réessaie.",
  empty_completion: "Claude n'a rien répondu. Réessaie.",
  json_invalide: "La réponse était illisible. Réessaie.",
  not_granted: "Claude n'est pas autorisé pour cette page. Recharge-la pour donner ton accord.",
  sampling_disabled: "Claude n'est pas disponible pour ce compte.",
  cle_absente: "Le serveur n'a pas accès à Claude. La raison et la marche à suivre sont écrites dans sa fenêtre.",
  demande_refusee: "Claude refuse cette demande, et réessayer n'y changera rien. La raison est écrite dans la fenêtre du serveur.",
  serveur_absent: "Le serveur de l'appli ne répond plus. Vérifie qu'il tourne toujours sur ton ordinateur, puis réessaie.",
  credit_epuise: "Ton accès à Claude n'a plus de crédit, ou a atteint son plafond de dépense. Vérifie la facturation dans ta Console Claude.",
  refuse: "Ouvre l'appli avec l'adresse affichée au lancement du serveur.",
  modele_indisponible: "Le modèle choisi n'est pas disponible avec cette clé.",
  hors_ligne: "Pas de réseau. La cote reste consultable.",
};

export function expliquer(erreur) {
  if (erreur?.code === "rate_limited" && erreur.reason === "usage_limit") return "Ta limite d'utilisation de Claude est atteinte. Réessaie plus tard.";
  if ([undefined, "upstream_error", "serveur_absent"].includes(erreur?.code) && navigator.onLine === false) return MESSAGES.hors_ligne;
  return MESSAGES[erreur?.code] ?? "L'analyse s'est interrompue. Réessaie.";
}

export const estDefinitif = (erreur) => DEFINITIFS.has(erreur?.code);

export async function ouvrirClaude() {
  if (window.claude?.use) return depuisLaPage();
  try {
    const r = await fetch("api/etat", { signal: AbortSignal.timeout(25_000) }); // un réseau de champ de foire peut être très lent
    if (r.ok) return depuisLeServeur(await r.json());
  } catch { /* pas de serveur : version consultation */ }
  return ABSENT;
}

async function depuisLaPage() {
  const sample = await window.claude.use("sample");
  if (!sample) return ABSENT;
  const limites = await sample.limits().catch(() => null);
  return {
    mode: "page",
    photos: Math.min(3, limites?.images?.maxCount ?? 0),
    web: Boolean(limites?.webSearch),
    async demander(consigne, { images, web = false, signal, surTexte, neuf = false } = {}) {
      const r = await sample(consigne, {
        signal,
        ...(images?.length ? { images } : {}),
        ...(web ? { webSearch: true } : {}),
        ...(surTexte ? { onText: ({ text }) => surTexte(text) } : {}),
        ...(neuf ? { cache: false } : {}),
      });
      return { texte: r.text, sources: web ? r.sources : undefined };
    },
  };
}

const enBase64 = (blob) => new Promise((ok, ko) => {
  const lecteur = new FileReader();
  lecteur.onload = () => ok(String(lecteur.result).split(",")[1]);
  lecteur.onerror = () => ko(lecteur.error);
  lecteur.readAsDataURL(blob);
});

function depuisLeServeur({ pret, web }) {
  if (!pret) return ABSENT;
  return {
    mode: "serveur",
    photos: 3,
    web,
    async demander(consigne, { images = [], web: chercher = false, signal, surTexte } = {}) {
      const corps = JSON.stringify({ consigne, web: chercher, images: await Promise.all(images.map(async (b) => ({ type: b.type, donnees: await enBase64(b) }))) });
      let reponse;
      try {
        reponse = await fetch("api/claude", { method: "POST", headers: { "content-type": "application/json" }, body: corps, signal });
      } catch (e) {
        throw signal?.aborted ? { code: "cancelled", message: "arrêt demandé" } : { code: "serveur_absent", message: String(e) };
      }
      if (!reponse.ok) throw await reponse.json().catch(() => ({ code: "upstream_error", message: `HTTP ${reponse.status}` }));

      // Une ligne JSON par événement : { texte } au fil de l'eau, puis { fin, sources } ou { erreur }.
      const lecteur = reponse.body.pipeThrough(new TextDecoderStream()).getReader();
      let tampon = "";
      let texte = "";
      try {
        for (;;) {
          const { done, value } = await lecteur.read();
          tampon += value ?? "";
          const lignes = tampon.split("\n");
          tampon = lignes.pop();
          for (const ligne of lignes.filter(Boolean)) {
            const e = JSON.parse(ligne);
            if (e.erreur) throw e.erreur;
            if (e.texte) surTexte?.(texte += e.texte);
            if (e.fin) return { texte: e.fin, sources: chercher ? e.sources : undefined };
          }
          if (done) throw { code: "upstream_error", message: "réponse interrompue" };
        }
      } catch (e) {
        throw signal?.aborted ? { code: "cancelled", message: "arrêt demandé" } : e?.code ? e : { code: "upstream_error", message: String(e) };
      }
    },
  };
}
