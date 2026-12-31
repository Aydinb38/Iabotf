// La version autonome, de bout en bout : vrai navigateur, vrai serveur, seul Claude est joué.
import { after, test } from "node:test";
import assert from "node:assert/strict";
import Anthropic from "@anthropic-ai/sdk";
import { creerServeur } from "../serveur.mjs";
import { annonces, bouton, objet, ouvrir, ouvrirNavigateur, reconnu, texte, ventes, voir } from "./banc.mjs";

const demandes = [];
let reponses = [];
const client = {
  models: { list: async function* liste() { yield { id: "claude-opus-essai" }; } },
  beta: { messages: { stream(demande) {
    demandes.push(demande);
    const { text, sources = [], erreur } = reponses.shift();
    if (erreur) throw erreur;
    const ecouteurs = [];
    return {
      on: (_, f) => ecouteurs.push(f),
      async finalMessage() {
        for (const morceau of text.match(/[\s\S]{1,80}/g)) { for (const f of ecouteurs) f(morceau); await new Promise((ok) => setTimeout(ok, 2)); }
        return { stop_reason: "end_turn", content: [{ type: "web_search_tool_result", content: sources }, { type: "text", text }] };
      },
    };
  } } },
};

const allumer = async () => {
  const s = creerServeur({ client, journal: () => {} });
  await new Promise((ok) => s.listen(0, "127.0.0.1", ok));
  return s;
};
const eteindre = (s) => { s.closeAllConnections(); s.close(); };
const serveur = await allumer();
const url = `http://127.0.0.1:${serveur.address().port}/`;
const navigateur = await ouvrirNavigateur();
after(async () => { await navigateur.close(); eteindre(serveur); });

test("photo, premier prix, recherche, achat, puis tout est retrouvé après un rechargement", async () => {
  reponses = [reconnu(objet()), annonces, ventes];
  const p = await ouvrir(navigateur, url, null, { largeur: 1280 });
  p.setDefaultTimeout(6000);
  const image = { name: "photo.jpg", mimeType: "image/jpeg", buffer: await p.locator(".etal").screenshot({ type: "jpeg" }) };
  await p.setInputFiles("#photo-objet", image);
  await voir(p, "Tous les contrôles passent, je m'arrête là.");
  assert.equal(await p.locator(".controles .rate").count(), 0, "les pages consultées sont bien transmises");
  const [commun, photo, propre] = demandes[0].messages[0].content;
  assert.equal(commun.cache_control?.ttl, "1h", "la vraie consigne contient le repère qui sépare la partie commune");
  assert.equal(photo.source.media_type, "image/jpeg");
  assert.ok(commun.text.length > 5 * propre.text.length, "l'essentiel de la consigne est dans la partie commune");
  assert.deepEqual(demandes.map((d) => Boolean(d.tools)), [false, true, true]);
  await bouton(p, "Je l'achète");
  await p.fill("#prix-paye", "12");
  await bouton(p, "Ajouter au stock");
  await voir(p, "Dans ton carnet : en stock");
  await p.reload();
  await voir(p, "Dans ton carnet : en stock");
  assert.match(await texte(p, ".affiche h1"), /Le Creuset/);
  await p.goto(`${url}#carnet`);
  const vignette = p.locator(".carnet img");
  await vignette.waitFor();
  assert.ok(await vignette.evaluate((i) => i.decode().then(() => i.naturalWidth > 0)), "la photo est gardée sur l'appareil");
  const telechargement = p.waitForEvent("download");
  await bouton(p, "Exporter pour un tableur");
  assert.match((await telechargement).suggestedFilename(), /^carnet-.*\.csv$/);
  assert.deepEqual(p.erreurs, []); // la politique de sécurité du serveur ne bloque rien d'utile
});

test("réseau coupé : on le dit, au lieu de faire réessayer pour rien", async () => {
  const p = await ouvrir(navigateur, url, null);
  p.setDefaultTimeout(6000);
  await p.locator("#description").waitFor();
  await p.context().setOffline(true);
  await p.fill("#description", "Cocotte Le Creuset rouge 24 cm");
  await bouton(p, "Estimer");
  await voir(p, "Pas de réseau. La cote reste consultable.");
});

test("serveur éteint : on dit où regarder ; demande refusée pour de bon : on ne fait pas réessayer", async (t) => {
  const autre = await allumer();
  t.after(() => eteindre(autre));
  const p = await ouvrir(navigateur, `http://127.0.0.1:${autre.address().port}/`, null);
  p.setDefaultTimeout(6000);
  const estimer = async () => {
    await p.fill("#description", "Cocotte Le Creuset rouge 24 cm");
    await bouton(p, "Estimer");
  };
  reponses = [{ text: "", erreur: Anthropic.APIError.generate(400, { type: "error", error: { type: "invalid_request_error", message: "non" } }, undefined, new Headers()) }];
  await estimer();
  await voir(p, "Claude refuse cette demande, et réessayer n'y changera rien. La raison est écrite dans la fenêtre du serveur.");
  assert.equal(await p.getByRole("button", { name: "Réessayer" }).count(), 0);
  await p.locator(".resultat .retour").click();
  eteindre(autre);
  await estimer();
  await voir(p, "Le serveur de l'appli ne répond plus. Vérifie qu'il tourne toujours sur ton ordinateur, puis réessaie.");
  assert.equal(await p.getByRole("button", { name: "Réessayer" }).count(), 1);
});
