// Version autonome : sert l'appli et relaie ses demandes à l'API Claude.
// L'accès à l'API reste ici ; le navigateur n'en voit rien.
import { createServer } from "node:http";
import { readFile } from "node:fs/promises";
import { isIP } from "node:net";
import { hostname, networkInterfaces } from "node:os";
import { extname, join, sep } from "node:path";
import { fileURLToPath } from "node:url";
import Anthropic, { CredentialsError } from "@anthropic-ai/sdk";
import { DEBUT_VARIABLE } from "./app/js/coeur/consignes.js";

const APP = fileURLToPath(new URL("app", import.meta.url));
const TYPES = { ".html": "text/html; charset=utf-8", ".js": "text/javascript; charset=utf-8", ".css": "text/css; charset=utf-8", ".json": "application/json; charset=utf-8", ".woff2": "font/woff2", ".txt": "text/plain; charset=utf-8" };
const ENTETES = {
  "content-security-policy": "default-src 'self'; img-src 'self' blob: data:; object-src 'none'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'",
  "x-content-type-options": "nosniff",
  "referrer-policy": "no-referrer",
  "cache-control": "no-cache",
};
const CORPS_MAX = 12e6; // trois photos, large
const CONSIGNE_MAX = 262144;
const PHOTOS_MAX = 3;
const REPRISES_MAX = 5;
const CLE_ILLISIBLE = /invalid character/; // ce que dit le kit quand la clé ne peut même pas partir
const RECHERCHE = { type: "web_search_20260318", name: "web_search", max_uses: 8, user_location: { type: "approximate", country: "FR", timezone: "Europe/Paris" } };

const ATTENTE_MAX = 10; // en secondes

const erreur = (code, message = code) => Object.assign(new Error(message), { code });

/** L'API peut demander d'attendre longtemps. Debout devant un stand, mieux vaut le savoir tout de suite que patienter en silence. */
async function sansLongueAttente(...demande) {
  const r = await fetch(...demande);
  if (r.ok || !(Number(r.headers.get("retry-after")) > ATTENTE_MAX)) return r;
  const headers = new Headers(r.headers);
  headers.set("x-should-retry", "false"); // compris par le kit Anthropic
  return new Response(r.body, { status: r.status, headers });
}
export const ouvrirClient = (reglages) => new Anthropic({ ...reglages, fetch: sansLongueAttente });

/** Le long début de la consigne est le même à chaque photo : l'API le garde une heure et le relit pour dix fois moins cher. */
function composer(consigne, images) {
  const photos = images.map(({ type, donnees }) => ({ type: "image", source: { type: "base64", media_type: type, data: donnees } }));
  const coupe = consigne.indexOf(DEBUT_VARIABLE);
  if (coupe < 0) return [...photos, { type: "text", text: consigne }];
  return [{ type: "text", text: consigne.slice(0, coupe), cache_control: { type: "ephemeral", ttl: "1h" } }, ...photos, { type: "text", text: consigne.slice(coupe + 1) }];
}

/** Pose une question à Claude et rend { texte, sources }. Le texte arrive aussi au fil de l'eau par surTexte. */
export async function interroger(client, { modele, consigne, images = [], web = false, signal, surTexte = () => {} }) {
  const messages = [{ role: "user", content: composer(consigne, images) }];
  const sources = new Map();
  const textes = [];
  let recherchesRatees = 0;
  let conteneur;
  for (let reprise = 0; ; reprise++) {
    const flux = client.beta.messages.stream({
      model: modele,
      max_tokens: 32000,
      output_config: { effort: "medium" },
      // Si le modèle décline à tort une photo banale, l'API réessaie seule avec un autre modèle.
      betas: ["server-side-fallback-2026-07-01"],
      fallbacks: "default",
      messages,
      ...(web ? { tools: [RECHERCHE] } : {}),
      ...(conteneur ? { container: conteneur } : {}),
    }, { signal });
    flux.on("text", surTexte);
    const { content, stop_reason: arret, container } = await flux.finalMessage();
    conteneur = container?.id ?? conteneur;
    for (const bloc of content) {
      if (bloc.type === "fallback") textes.length = 0; // ce qui précède vient du modèle qui a décliné
      if (bloc.type === "text") {
        textes.push(bloc.text);
        for (const c of bloc.citations ?? []) if (c.url) sources.set(c.url, { url: c.url, title: c.title ?? "" });
      }
      if (bloc.type === "web_search_tool_result") {
        if (Array.isArray(bloc.content)) for (const r of bloc.content) sources.set(r.url, { url: r.url, title: r.title });
        else recherchesRatees++;
      }
    }
    if (arret === "refusal") throw erreur("refused");
    // Une longue recherche peut se mettre en pause : on renvoie la réponse telle quelle pour qu'elle continue.
    if (arret === "pause_turn" && reprise < REPRISES_MAX) { messages.push({ role: "assistant", content }); continue; }
    if (recherchesRatees && !sources.size) throw erreur("recherche_en_panne");
    const texte = textes.join("");
    if (!texte.trim()) throw erreur("empty_completion");
    return { texte, sources: [...sources.values()] };
  }
}

/** Pourquoi Claude refuse l'accès, et quoi faire. Une clé passe avant une connexion : tant qu'elle est là, se connecter ne sert à rien. */
function raisonAcces(e) {
  const quoi = CLE_ILLISIBLE.test(e?.message) ? "La clé ANTHROPIC_API_KEY contient un guillemet ou un caractère invisible. Recopie-la, puis relance le serveur"
    : e?.status === 401 && process.env.ANTHROPIC_API_KEY ? "La clé ANTHROPIC_API_KEY est refusée. Remplace-la, ou enlève-la pour passer par « ant auth login », puis relance le serveur"
      : "Pas d'accès à Claude. Lance « ant auth login » et recharge la page, ou renseigne ANTHROPIC_API_KEY et relance le serveur";
  return `${quoi} (voir README.md). La cote et le carnet marchent quand même.${e?.status ? `\nRéponse de l'API : ${e.message}` : ""}`;
}

function traduire(e) {
  if (e instanceof Anthropic.PaymentRequiredError || e instanceof Anthropic.EnforcedSpendLimitReachedError || e instanceof Anthropic.ContractSpendLimitReachedError || /credit balance/i.test(e?.message)) return "credit_epuise";
  if (e instanceof Anthropic.AuthenticationError || e instanceof Anthropic.PermissionDeniedError || e instanceof CredentialsError || CLE_ILLISIBLE.test(e?.message)) return "cle_absente";
  if (e?.constructor?.name === "WorkloadIdentityError" && !(e.statusCode >= 500)) return "cle_absente";
  if (e instanceof Anthropic.BadRequestError) return "demande_refusee";
  if (e instanceof Anthropic.NotFoundError) return "modele_indisponible";
  if (e instanceof Anthropic.RateLimitError) return "rate_limited";
  return e instanceof Anthropic.APIError ? "upstream_error" : e?.code ?? "upstream_error";
}

/** Modèle demandé, ou à défaut l'Opus le plus récent (l'API liste les plus récents d'abord). Vérifie l'accès au passage.
 *  @param timeout au-delà, la demande est perdue : on la refait au lieu de bloquer toutes les analyses derrière elle */
export async function choisirModele(client, voulu, timeout = 8000) {
  if (voulu) return (await client.models.retrieve(voulu, {}, { timeout })).id;
  let premier;
  for await (const { id } of client.models.list({}, { timeout })) {
    if (id.startsWith("claude-opus-")) return id;
    premier ??= id;
  }
  return premier;
}

/** Une page d'un autre site ne doit pas pouvoir faire dépenser cet accès, même en visant l'adresse locale. */
export function origineSure({ host = "", origin }) {
  const nom = host.replace(/:\d+$/, "").replace(/^\[|\]$/g, "");
  const local = nom === "localhost" || nom === `${hostname().toLowerCase().replace(/\.local$/, "")}.local` || isIP(nom) > 0;
  return local && (origin === undefined || origin === `http://${host}`);
}

async function lireCorps(req) {
  const morceaux = [];
  let taille = 0;
  for await (const m of req) {
    taille += m.length;
    if (taille <= CORPS_MAX) morceaux.push(m); // au-delà, on lit sans garder : le refus peut ainsi être reçu
  }
  if (taille > CORPS_MAX) throw erreur("trop_gros");
  return JSON.parse(Buffer.concat(morceaux).toString("utf8"));
}

function lireDemande({ consigne, web, images = [] }) {
  const photosValides = Array.isArray(images) && images.length <= PHOTOS_MAX && images.every((i) => /^image\/(jpeg|png|webp|gif)$/.test(i?.type) && typeof i.donnees === "string");
  if (typeof consigne !== "string" || !consigne.trim() || consigne.length > CONSIGNE_MAX || !photosValides) throw erreur("demande_invalide");
  return { consigne, web: web === true, images };
}

/** « ouvrir » rend un client de l'API. Il est rappelé après un accès refusé : se reconnecter suffit, sans relancer le serveur. */
export function creerServeur({ client, ouvrir = () => client, voulu, journal = console.error, patience = 3000, delaiModeles }) {
  let acces = null;
  let modele = null;
  const oublier = () => { acces = null; modele = null; };
  const trouverModele = () => (modele ??= (async () => choisirModele(acces = ouvrir(), voulu, delaiModeles))().catch((e) => { oublier(); throw e; }));
  const signaler = (debut, e) => {
    const code = traduire(e);
    journal(code === "cle_absente" ? raisonAcces(e) : `${debut} : ${e?.message ?? e}`);
    if (code === "cle_absente") oublier();
    return code;
  };

  /** Faux seulement si l'accès manque à coup sûr : une API lente ou surchargée ne doit pas faire disparaître la photo. */
  function verifierAcces() {
    let minuteur;
    const attente = new Promise((ok) => { minuteur = setTimeout(ok, patience, true); });
    const essai = trouverModele().then(Boolean, (e) => signaler("Claude injoignable", e) !== "cle_absente");
    return Promise.race([essai, attente]).finally(() => clearTimeout(minuteur));
  }

  async function relayer(req, res) {
    const demande = lireDemande(await lireCorps(req));
    const arret = new AbortController();
    res.on("close", () => arret.abort());
    res.writeHead(200, { ...ENTETES, "content-type": "application/x-ndjson; charset=utf-8" }).flushHeaders();
    const ecrire = (ligne) => { if (!res.destroyed) res.write(`${JSON.stringify(ligne)}\n`); };
    try {
      const choisi = await trouverModele();
      const { texte, sources } = await interroger(acces, { ...demande, modele: choisi, signal: arret.signal, surTexte: (t) => ecrire({ texte: t }) });
      ecrire({ fin: texte, sources });
    } catch (e) {
      if (!arret.signal.aborted) ecrire({ erreur: { code: signaler("Analyse interrompue", e), message: "analyse interrompue" } });
    }
    res.end();
  }

  async function servir(chemin, res) {
    const fichier = join(APP, decodeURIComponent(chemin === "/" ? "/index.html" : chemin));
    if (!fichier.startsWith(APP + sep)) throw erreur("introuvable");
    const contenu = await readFile(fichier);
    res.writeHead(200, { ...ENTETES, "content-type": TYPES[extname(fichier)] ?? "application/octet-stream" }).end(contenu);
  }

  const repondre = (res, statut, corps) => { if (!res.headersSent) res.writeHead(statut, { ...ENTETES, "content-type": TYPES[".json"] }); res.end(JSON.stringify(corps)); };

  const serveur = createServer(async (req, res) => {
    const chemin = req.url.split("?")[0];
    try {
      if (chemin === "/api/etat" && req.method === "GET") {
        repondre(res, 200, { pret: await verifierAcces(), web: true });
      } else if (chemin === "/api/claude" && req.method === "POST") {
        if (!origineSure(req.headers) || !/^application\/json\b/.test(req.headers["content-type"] ?? "")) repondre(res, 403, { code: "refuse", message: "Demande venue d'ailleurs." });
        else await relayer(req, res);
      } else if (req.method === "GET" || req.method === "HEAD") await servir(chemin, res);
      else repondre(res, 405, { code: "methode", message: "Méthode non permise." });
    } catch (e) {
      const statut = { trop_gros: 413, demande_invalide: 400, introuvable: 404, ENOENT: 404, EISDIR: 404 }[e?.code] ?? (e instanceof SyntaxError || e instanceof URIError ? 400 : 500);
      repondre(res, statut, { code: statut === 500 ? "upstream_error" : String(e.code ?? "demande_invalide"), message: statut === 404 ? "Introuvable." : "Demande refusée." });
    }
  });
  return Object.assign(serveur, { verifierAcces });
}

const PARTOUT = ["0.0.0.0", "::"]; // le serveur répond à toutes les adresses de l'ordinateur

/** L'adresse à ouvrir dans le navigateur, d'après celle où le serveur écoute vraiment. */
export function adresseAOuvrir({ address, port }) {
  const nom = [...PARTOUT, "127.0.0.1", "::1"].includes(address) ? "localhost" : isIP(address) === 6 ? `[${address}]` : address;
  return `http://${nom}:${port}`;
}

if (process.argv[1] === fileURLToPath(import.meta.url)) {
  const { PORT, HOTE, GRENIOSCOPE_MODELE } = process.env; // un réglage vide vaut le réglage par défaut
  const port = Number(PORT || 3000);
  const abandonner = (raison) => { console.error(raison); process.exit(1); };
  if (!Number.isInteger(port) || port < 1 || port > 65535) abandonner("Le réglage PORT doit être un nombre entre 1 et 65535.");
  const serveur = creerServeur({ ouvrir: ouvrirClient, voulu: GRENIOSCOPE_MODELE });
  serveur.on("error", (e) => abandonner(e.code === "EADDRINUSE"
    ? `Le port ${port} est déjà pris : Grenioscope tourne sans doute déjà, ouvre http://localhost:${port}. Sinon, choisis un autre port avec le réglage PORT.`
    : `Le serveur n'a pas pu démarrer : ${e.message}`));
  serveur.listen(port, HOTE || "127.0.0.1", () => {
    console.log(`Grenioscope est ouvert sur ${adresseAOuvrir(serveur.address())}`);
    if (PARTOUT.includes(serveur.address().address)) for (const { address } of Object.values(networkInterfaces()).flat().filter((r) => r.family === "IPv4" && !r.internal)) console.log(`Sur ton téléphone, même Wi-Fi : ${adresseAOuvrir({ address, port })}`);
    serveur.verifierAcces(); // prévient tout de suite si l'accès manque
  });
}
