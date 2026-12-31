// Le serveur autonome, avec le vrai kit Anthropic branché sur une fausse API locale.
import { after, before, beforeEach, test } from "node:test";
import assert from "node:assert/strict";
import { createServer, request } from "node:http";
import { hostname, networkInterfaces } from "node:os";
import { spawn } from "node:child_process";
import { fileURLToPath } from "node:url";
import Anthropic, { CredentialsError } from "@anthropic-ai/sdk";
import { adresseAOuvrir, choisirModele, creerServeur, origineSure, ouvrirClient } from "../serveur.mjs";

const ecouter = (s) => new Promise((ok) => s.listen(0, "127.0.0.1", () => ok(s.address().port)));
let recues; // demandes reçues par la fausse API
let reponses; // ce qu'elle répond, dans l'ordre
let modeles; // null : accès refusé ; "lent" : pas de réponse ; "surcharge" : panne passagère
let coupee;

const evenements = ({ blocs, arret = "end_turn", conteneur }) => {
  const base = { id: "msg_1", type: "message", role: "assistant", model: "m", content: [], stop_reason: null, stop_sequence: null, usage: { input_tokens: 1, output_tokens: 1 } };
  const suite = [["message_start", { message: base }]];
  blocs.forEach((b, index) => {
    if (b.type === "text") {
      suite.push(["content_block_start", { index, content_block: { type: "text", text: "", citations: null } }]);
      for (const m of b.text.match(/[\s\S]{1,12}/g) ?? []) suite.push(["content_block_delta", { index, delta: { type: "text_delta", text: m } }]);
      for (const citation of b.citations ?? []) suite.push(["content_block_delta", { index, delta: { type: "citations_delta", citation } }]);
    } else suite.push(["content_block_start", { index, content_block: b }]);
    suite.push(["content_block_stop", { index }]);
  });
  suite.push(["message_delta", { delta: { stop_reason: arret, stop_sequence: null, ...(conteneur ? { container: { id: conteneur, expires_at: "2099-01-01T00:00:00Z" } } : {}) }, usage: { output_tokens: 5 } }], ["message_stop", {}]);
  return suite.map(([type, d]) => `event: ${type}\ndata: ${JSON.stringify({ type, ...d })}\n\n`).join("");
};

const api = createServer(async (req, res) => {
  let corps = "";
  for await (const m of req) corps += m;
  const url = new URL(req.url, "http://x");
  if (url.pathname.startsWith("/v1/models")) {
    if (modeles === "lent") return undefined;
    if (modeles === "surcharge") return res.writeHead(529, { "content-type": "application/json" }).end('{"type":"error","error":{"type":"overloaded_error","message":"non"}}');
    if (!modeles) return res.writeHead(401, { "content-type": "application/json" }).end('{"type":"error","error":{"type":"authentication_error","message":"non"}}');
    const [, , , id] = url.pathname.split("/");
    if (id) return res.writeHead(200, { "content-type": "application/json" }).end(JSON.stringify({ id, type: "model" }));
    return res.writeHead(200, { "content-type": "application/json" }).end(JSON.stringify({ data: modeles.map((m) => ({ id: m, type: "model" })), has_more: false, first_id: null, last_id: null }));
  }
  recues.push({ beta: req.headers["anthropic-beta"], ...JSON.parse(corps) });
  const r = reponses.shift();
  if (r.attendre) { req.socket.on("close", () => { coupee = true; }); return undefined; }
  if (r.statut) return res.writeHead(r.statut, { "content-type": "application/json", ...r.entetes }).end(JSON.stringify({ type: "error", error: { type: r.genre, message: r.message ?? "non", ...(r.details ? { details: r.details } : {}) } }));
  return res.writeHead(200, { "content-type": "text/event-stream" }).end(evenements(r));
});

let serveur;
let adresse;
before(async () => {
  const portApi = await ecouter(api);
  serveur = creerServeur({ client: new Anthropic({ apiKey: "essai", baseURL: `http://127.0.0.1:${portApi}`, maxRetries: 0 }), journal: () => {} });
  adresse = `http://127.0.0.1:${await ecouter(serveur)}`;
});
after(() => { for (const s of [api, serveur]) { s.closeAllConnections(); s.close(); } });
beforeEach(() => { recues = []; reponses = []; modeles = ["claude-sonnet-9", "claude-opus-9", "claude-opus-8"]; coupee = false; });

const demander = (corps, entetes = {}, signal = undefined) => fetch(`${adresse}/api/claude`, { method: "POST", headers: { "content-type": "application/json", ...entetes }, body: JSON.stringify(corps), signal });
const lignes = async (r) => (await r.text()).trim().split("\n").map((l) => JSON.parse(l));

/** Un serveur à part, avec ses propres réglages, refermé à la fin de l'essai. */
async function avecServeur(reglages, essai) {
  const journal = [];
  const s = creerServeur({ client: new Anthropic({ apiKey: "essai", baseURL: `http://127.0.0.1:${api.address().port}`, maxRetries: 0 }), journal: (l) => journal.push(l), ...reglages });
  const base = `http://127.0.0.1:${await ecouter(s)}`;
  const etat = async () => (await fetch(`${base}/api/etat`)).json();
  const analyser = async () => (await lignes(await fetch(`${base}/api/claude`, { method: "POST", headers: { "content-type": "application/json" }, body: '{"consigne":"Regarde"}' }))).at(-1);
  try { await essai({ etat, analyser, dit: () => journal.join("\n") }); } finally { s.closeAllConnections(); s.close(); }
}

test("sans accès à l'API, l'appli est prévenue ; dès qu'il revient, elle repart", async () => {
  modeles = null;
  assert.deepEqual(await (await fetch(`${adresse}/api/etat`)).json(), { pret: false, web: true });
  modeles = ["claude-opus-9"];
  assert.deepEqual(await (await fetch(`${adresse}/api/etat`)).json(), { pret: true, web: true });
});

test("une panne passagère de l'API ne retire pas l'analyse par photo, qui repart dès que l'API répond", async () => {
  for (const panne of ["surcharge", "lent"]) {
    const s = creerServeur({ client: new Anthropic({ apiKey: "essai", baseURL: `http://127.0.0.1:${api.address().port}`, maxRetries: 0 }), journal: () => {}, patience: 60 });
    modeles = panne;
    const base = `http://127.0.0.1:${await ecouter(s)}`;
    assert.deepEqual(await (await fetch(`${base}/api/etat`)).json(), { pret: true, web: true }, panne);
    if (panne === "surcharge") {
      modeles = ["claude-opus-9"];
      reponses = [{ blocs: [{ type: "text", text: "{}" }] }];
      assert.equal((await lignes(await fetch(`${base}/api/claude`, { method: "POST", headers: { "content-type": "application/json" }, body: '{"consigne":"Regarde"}' }))).at(-1).fin, "{}");
    }
    s.closeAllConnections();
    s.close();
  }
});

for (const voulu of [undefined, "claude-opus-9"]) test(`une première demande perdue est abandonnée puis refaite, sans relancer le serveur (modèle ${voulu ? "choisi" : "au choix de l'appli"})`, async () => {
  modeles = "lent";
  await avecServeur({ patience: 40, delaiModeles: 150, voulu }, async ({ etat, analyser }) => {
    assert.equal((await etat()).pret, true);
    modeles = ["claude-opus-9"];
    await new Promise((ok) => setTimeout(ok, 250));
    reponses = [{ blocs: [{ type: "text", text: "{}" }] }];
    assert.equal((await Promise.race([analyser(), new Promise((ok) => setTimeout(ok, 3000, null))]))?.fin, "{}");
  });
});

test("quand l'accès manque, la console dit quoi faire et ce que l'API a répondu", async (t) => {
  const cle = process.env.ANTHROPIC_API_KEY;
  t.after(() => { if (cle === undefined) delete process.env.ANTHROPIC_API_KEY; else process.env.ANTHROPIC_API_KEY = cle; });
  modeles = null;
  delete process.env.ANTHROPIC_API_KEY;
  await avecServeur({}, async ({ etat, dit }) => {
    await etat();
    assert.match(dit(), /« ant auth login » et recharge la page, ou renseigne ANTHROPIC_API_KEY et relance le serveur/);
    assert.match(dit(), /Réponse de l'API : 401\b.*non/);
  });
  process.env.ANTHROPIC_API_KEY = "vieille";
  await avecServeur({}, async ({ etat, dit }) => {
    await etat();
    assert.match(dit(), /ANTHROPIC_API_KEY est refusée.*[Rr]emplace-la.*enlève-la.*relance le serveur/s, "se connecter ne servirait à rien : la clé passe avant");
  });
  for (const mauvaise of ["“essai”", "essai\u200b", "essai\ncle"]) {
    const client = new Anthropic({ apiKey: mauvaise, baseURL: `http://127.0.0.1:${api.address().port}`, maxRetries: 0 });
    await avecServeur({ client }, async ({ etat, analyser, dit }) => {
      assert.equal((await etat()).pret, false, "l'analyse n'est pas proposée pour rien");
      assert.equal((await analyser()).erreur.code, "cle_absente");
      assert.match(dit(), /guillemet ou un caractère invisible/);
      assert.doesNotMatch(dit(), /essai/, "la clé ne s'écrit jamais");
    });
  }
});

test("une panne passagère du service de connexion ne passe pas pour un accès perdu", async () => {
  class WorkloadIdentityError extends Error {}
  for (const [statusCode, pret, code] of [[503, true, "upstream_error"], [400, false, "cle_absente"]]) {
    await avecServeur({ ouvrir: () => { throw Object.assign(new WorkloadIdentityError("non"), { statusCode }); } }, async ({ etat, analyser }) => {
      assert.equal((await etat()).pret, pret, String(statusCode));
      assert.equal((await analyser()).erreur.code, code);
    });
  }
});

test("un accès perdu en cours de route est reconnu, et une nouvelle connexion suffit à repartir", async () => {
  let perdu = true;
  const journal = [];
  const bon = new Anthropic({ apiKey: "essai", baseURL: `http://127.0.0.1:${api.address().port}`, maxRetries: 0 });
  const refuser = () => { throw new CredentialsError("jeton expiré"); };
  const expire = { models: bon.models, beta: { messages: { stream: () => ({ on() {}, finalMessage: async () => refuser() }) } } };
  const s = creerServeur({ ouvrir: () => (perdu ? expire : bon), journal: (l) => journal.push(l) });
  const base = `http://127.0.0.1:${await ecouter(s)}`;
  const analyser = async () => (await lignes(await fetch(`${base}/api/claude`, { method: "POST", headers: { "content-type": "application/json" }, body: '{"consigne":"Regarde"}' }))).at(-1);
  assert.equal((await analyser()).erreur?.code, "cle_absente");
  assert.match(journal.join("\n"), /Pas d'accès à Claude.*ant auth login/);
  perdu = false;
  reponses = [{ blocs: [{ type: "text", text: "{}" }] }];
  assert.equal((await analyser()).fin, "{}");
  s.closeAllConnections();
  s.close();
});

test("une photo part à Claude avec le modèle le plus récent, le texte revient au fil de l'eau", async () => {
  reponses = [{ blocs: [{ type: "text", text: '{"objets": [{"nom": "Vase"}]}' }] }];
  const recu = await lignes(await demander({ consigne: "Regarde", images: [{ type: "image/jpeg", donnees: "aGk=" }] }));
  assert.ok(recu.length > 2, "plusieurs morceaux");
  assert.equal(recu.slice(0, -1).map((l) => l.texte).join(""), recu.at(-1).fin);
  const [d] = recues;
  assert.equal(d.model, "claude-opus-9");
  assert.deepEqual(d.messages[0].content.map((c) => c.type), ["image", "text"]);
  assert.equal(d.tools, undefined);
  assert.equal(d.fallbacks, "default");
  assert.match(d.beta, /server-side-fallback-2026-07-01/);
});

test("la partie commune à toutes les photos passe en premier et reste une heure dans la mémoire de l'API", async () => {
  reponses = [{ blocs: [{ type: "text", text: '{"objets": []}' }] }, { blocs: [{ type: "text", text: '{"comparables": []}' }] }];
  await lignes(await demander({ consigne: "Règles et cote.\n\nCETTE FOIS\nUn vase bleu.", images: [{ type: "image/jpeg", donnees: "aGk=" }] }));
  await lignes(await demander({ consigne: "Cherche le prix de ce vase.", web: true }));
  const [photo, marche] = recues.map((r) => r.messages[0].content);
  assert.deepEqual(photo.map((c) => c.type), ["text", "image", "text"]);
  assert.deepEqual(photo[0], { type: "text", text: "Règles et cote.\n", cache_control: { type: "ephemeral", ttl: "1h" } });
  assert.equal(photo[2].text, "CETTE FOIS\nUn vase bleu.");
  assert.deepEqual(marche, [{ type: "text", text: "Cherche le prix de ce vase." }], "rien à garder : la recherche est propre à l'objet");
});

test("une recherche en pause reprend, garde son conteneur et réunit les pages consultées", async () => {
  const page = (n) => ({ type: "web_search_result", url: `https://exemple.fr/${n}`, title: `Page ${n}`, encrypted_content: "x", page_age: null });
  reponses = [
    { blocs: [{ type: "server_tool_use", id: "s1", name: "web_search", input: {} }, { type: "web_search_tool_result", tool_use_id: "s1", content: [page(1), page(2)] }], arret: "pause_turn", conteneur: "c1" },
    { blocs: [{ type: "text", text: '{"comparables": [', citations: [{ type: "web_search_result_location", url: "https://exemple.fr/3", title: "Page 3", cited_text: "", encrypted_index: "" }] }, { type: "text", text: "]}" }] },
  ];
  const fin = (await lignes(await demander({ consigne: "Cherche", web: true }))).at(-1);
  assert.equal(fin.fin, '{"comparables": []}', "une réponse coupée par des citations est recollée");
  assert.deepEqual(fin.sources.map((s) => s.url), ["https://exemple.fr/1", "https://exemple.fr/2", "https://exemple.fr/3"]);
  assert.equal(recues[0].tools[0].type, "web_search_20260318");
  assert.equal(recues[0].tools[0].user_location.country, "FR");
  assert.deepEqual(recues[1].messages.map((m) => m.role), ["user", "assistant"]);
  assert.equal(recues[1].container, "c1");
});

test("une recherche web refusée est signalée, sauf si d'autres ont abouti", async () => {
  const rate = (id) => ({ type: "web_search_tool_result", tool_use_id: id, content: { type: "web_search_tool_result_error", error_code: "unavailable" } });
  const reussi = { type: "web_search_tool_result", tool_use_id: "s2", content: [{ type: "web_search_result", url: "https://exemple.fr/1", title: "Page 1", encrypted_content: "x", page_age: null }] };
  const vide = { type: "text", text: '{"comparables": []}' };
  reponses = [{ blocs: [rate("s1"), vide] }];
  assert.equal((await lignes(await demander({ consigne: "Cherche", web: true }))).at(-1).erreur?.code, "recherche_en_panne");
  reponses = [{ blocs: [rate("s1"), reussi, vide] }];
  assert.equal((await lignes(await demander({ consigne: "Cherche", web: true }))).at(-1).fin, '{"comparables": []}');
});

test("après un changement de modèle en cours de route, seul le second texte compte", async () => {
  reponses = [{ blocs: [{ type: "text", text: "début abandonné" }, { type: "fallback", from: { model: "a" }, to: { model: "b" } }, { type: "text", text: '{"objets": []}' }] }];
  assert.equal((await lignes(await demander({ consigne: "Regarde" }))).at(-1).fin, '{"objets": []}');
});

test("chaque panne de l'API devient un code que l'appli sait expliquer", async () => {
  await fetch(`${adresse}/api/etat`);
  for (const [reponse, code] of [
    [{ statut: 429, genre: "rate_limit_error" }, "rate_limited"], [{ statut: 401, genre: "authentication_error" }, "cle_absente"], [{ statut: 404, genre: "not_found_error" }, "modele_indisponible"],
    [{ statut: 400, genre: "invalid_request_error", message: "Your credit balance is too low to access the Anthropic API." }, "credit_epuise"], [{ statut: 402, genre: "billing_error" }, "credit_epuise"],
    [{ statut: 429, genre: "rate_limit_error", details: { error_code: "enforced_spend_limit_reached" } }, "credit_epuise"],
    [{ statut: 400, genre: "invalid_request_error", message: "This model does not support the effort parameter." }, "demande_refusee"],
    [{ statut: 529, genre: "overloaded_error" }, "upstream_error"], [{ blocs: [], arret: "refusal" }, "refused"], [{ blocs: [] }, "empty_completion"],
  ]) {
    reponses = [reponse];
    assert.equal((await lignes(await demander({ consigne: "Regarde" }))).at(-1).erreur?.code, code);
  }
});

test("une courte attente demandée par l'API est respectée ; une longue est annoncée tout de suite", async () => {
  const s = creerServeur({ client: ouvrirClient({ apiKey: "essai", baseURL: `http://127.0.0.1:${api.address().port}` }), journal: () => {} });
  const adresseDe = `http://127.0.0.1:${await ecouter(s)}`;
  const essayer = async () => lignes(await fetch(`${adresseDe}/api/claude`, { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify({ consigne: "Salut" }) }));
  const trop = (attente) => ({ statut: 429, genre: "rate_limit_error", entetes: { "retry-after": attente } });
  reponses = [trop("0.05"), { blocs: [{ type: "text", text: "Bonjour" }] }];
  assert.equal((await essayer()).at(-1).fin, "Bonjour");
  recues = [];
  reponses = [trop("40"), { blocs: [{ type: "text", text: "trop tard" }] }];
  const debut = Date.now();
  assert.equal((await essayer()).at(-1).erreur.code, "rate_limited");
  assert.ok(Date.now() - debut < 3000);
  assert.equal(recues.length, 1);
  s.closeAllConnections();
  s.close();
});

test("fermer la page arrête l'analyse, donc la dépense", async () => {
  reponses = [{ attendre: true }];
  const arret = new AbortController();
  await demander({ consigne: "Regarde" }, {}, arret.signal);
  const attendre = async (vrai) => { for (let i = 0; i < 80 && !vrai(); i++) await new Promise((ok) => setTimeout(ok, 25)); };
  await attendre(() => recues.length);
  assert.equal(coupee, false);
  arret.abort();
  await attendre(() => coupee);
  assert.ok(coupee, "la demande à l'API est coupée");
});

test("les demandes mal faites ou trop grosses sont refusées sans rien dépenser", async () => {
  for (const corps of [{}, { consigne: "" }, { consigne: "x".repeat(262145) }, { consigne: "ok", images: [{ type: "image/svg+xml", donnees: "x" }] }, { consigne: "ok", images: Array(4).fill({ type: "image/png", donnees: "x" }) }]) assert.equal((await demander(corps)).status, 400);
  assert.equal((await fetch(`${adresse}/api/claude`, { method: "POST", headers: { "content-type": "application/json" }, body: "{" })).status, 400);
  assert.equal((await fetch(`${adresse}/api/claude`, { method: "DELETE" })).status, 405);
  assert.equal((await demander({ consigne: "ok", images: [{ type: "image/png", donnees: "x".repeat(13e6) }] })).status, 413);
  assert.equal(recues.length, 0);
});

test("un autre site ne peut pas utiliser l'accès, même en visant l'adresse locale", async () => {
  for (const entetes of [{ origin: "https://pirate.example" }, { "content-type": "text/plain" }]) assert.equal((await demander({ consigne: "Regarde" }, entetes)).status, 403);
  assert.equal(origineSure({ host: "pirate.example:3000", origin: "http://pirate.example:3000" }), false, "nom de domaine détourné vers l'adresse locale");
  for (const host of ["localhost:3000", "127.0.0.1:3000", "192.168.1.20:3000", "[::1]:3000", `${hostname().toLowerCase().replace(/\.local$/, "")}.local:3000`]) assert.equal(origineSure({ host, origin: `http://${host}` }), true, host);
  assert.equal(origineSure({ host: "pirate.local:3000", origin: "http://pirate.local:3000" }), false, "le nom d'une autre machine du réseau");
  assert.equal(recues.length, 0);
});

test("les fichiers de l'appli sont servis, et rien d'autre", async () => {
  const accueil = await fetch(`${adresse}/`);
  assert.match(await accueil.text(), /Grenioscope/);
  assert.match(accueil.headers.get("content-security-policy"), /default-src 'self'/);
  assert.equal((await fetch(`${adresse}/js/main.js`)).headers.get("content-type"), "text/javascript; charset=utf-8");
  // fetch simplifie les « .. » : on parle au serveur directement.
  const brut = (path) => new Promise((ok) => request(`${adresse}`, { path }, (r) => { r.resume(); ok(r.statusCode); }).end());
  for (const chemin of ["/../package.json", "/..%2fpackage.json", "/%2e%2e/serveur.mjs", "/js", "/absent.html"]) assert.equal(await brut(chemin), 404, chemin);
  assert.equal(await brut("/%E0%A4%A"), 400);
});

test("le modèle voulu est respecté ; sinon l'Opus le plus récent, sinon le premier", async () => {
  const client = (ids) => ({ models: { list: async function* liste() { for (const id of ids) yield { id }; }, retrieve: async (id) => ({ id }) } });
  assert.equal(await choisirModele(client([]), "mon-modele"), "mon-modele");
  assert.equal(await choisirModele(client(["claude-haiku-9", "claude-opus-9", "claude-opus-8"])), "claude-opus-9");
  assert.equal(await choisirModele(client(["claude-sonnet-9"])), "claude-sonnet-9");
});

test("un port déjà pris ou mal écrit est expliqué en clair", async () => {
  const pris = String(serveur.address().port);
  await Promise.all([[pris, new RegExp(`^Le port ${pris} est déjà pris : Grenioscope tourne sans doute déjà, ouvre http://localhost:${pris}\\. .*PORT.*\\n$`)], ["abc", /^Le réglage PORT doit être un nombre entre 1 et 65535\.\n$/], ["99999", /entre 1 et 65535/], ["80.5", /entre 1 et 65535/], ["0", /entre 1 et 65535/], ["-5", /entre 1 et 65535/]].map(async ([PORT, attendu]) => {
    const p = spawn(process.execPath, [fileURLToPath(new URL("../serveur.mjs", import.meta.url))], { env: { ...process.env, PORT, ANTHROPIC_API_KEY: "essai" } });
    let dit = "";
    p.stderr.on("data", (m) => { dit += m; });
    const code = await new Promise((ok) => p.on("close", ok));
    assert.equal(code, 1, PORT);
    assert.match(dit, attendu);
  }));
});

test("un réglage PORT vide vaut 3000", async () => {
  const p = spawn(process.execPath, [fileURLToPath(new URL("../serveur.mjs", import.meta.url))], { env: { ...process.env, PORT: "", ANTHROPIC_API_KEY: "essai", ANTHROPIC_BASE_URL: `http://127.0.0.1:${api.address().port}` } });
  try {
    const dit = await new Promise((ok) => { for (const flux of [p.stdout, p.stderr]) flux.once("data", (m) => ok(String(m))); });
    assert.match(dit, /http:\/\/localhost:3000\b/); // ouvert, ou déjà pris par un autre
  } finally { p.kill(); }
});

test("un réglage HOTE vide n'ouvre pas l'appli au réseau, et l'adresse affichée est celle qui marche", async () => {
  const libre = await new Promise((ok) => { const s = createServer(); s.listen(0, "127.0.0.1", () => { const { port } = s.address(); s.close(() => ok(port)); }); });
  const p = spawn(process.execPath, [fileURLToPath(new URL("../serveur.mjs", import.meta.url))], { env: { ...process.env, HOTE: "", PORT: String(libre), ANTHROPIC_API_KEY: "essai", ANTHROPIC_BASE_URL: `http://127.0.0.1:${api.address().port}` } });
  try {
    let dit = "";
    await new Promise((ok) => p.stdout.on("data", (m) => { dit += m; ok(); }));
    assert.equal((await fetch(`http://127.0.0.1:${libre}/`)).status, 200);
    const ailleurs = Object.values(networkInterfaces()).flat().find((r) => r.family === "IPv4" && !r.internal)?.address;
    if (ailleurs) await assert.rejects(fetch(`http://${ailleurs}:${libre}/`, { signal: AbortSignal.timeout(2000) }));
    assert.equal(dit, `Grenioscope est ouvert sur http://localhost:${libre}\n`, "aucune adresse pour le téléphone : il n'y a pas accès");
  } finally { p.kill(); }
  for (const [address, attendue] of [["127.0.0.1", "localhost"], ["0.0.0.0", "localhost"], ["::", "localhost"], ["::1", "localhost"], ["192.0.2.2", "192.0.2.2"], ["2001:db8::2", "[2001:db8::2]"]])
    assert.equal(adresseAOuvrir({ address, port: 3000 }), `http://${attendue}:3000`);
});
