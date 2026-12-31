import { after, describe } from "node:test";
import assert from "node:assert/strict";
import { aller, appels, bouton, marche, objet, pannes, preparer, reconnu, texte, ventes, voir } from "./banc.mjs";

const { parcours, image, fermer } = await preparer();
after(fermer);

describe("quand ça se passe mal", { concurrency: 3 }, () => {
  const PANNES = [
    ["rate_limited", "Trop de demandes d'un coup.", true], ["session_expired", "Ta session Claude a expiré.", true], ["image_rejected", "Cette photo n'a pas pu être lue.", true],
    ["refused", "Claude n'a pas voulu analyser cette demande.", true], ["empty_completion", "Claude n'a rien répondu.", true], ["upstream_error", "L'analyse s'est interrompue.", true],
    ["images_unavailable", "Les photos ne sont pas acceptées ici.", true], ["un_code_inconnu", "L'analyse s'est interrompue.", true],
    ["not_granted", "Claude n'est pas autorisé pour cette page.", false], ["sampling_disabled", "Claude n'est pas disponible pour ce compte.", false],
    ["credit_epuise", "Ton accès à Claude n'a plus de crédit", false], ["refuse", "Ouvre l'appli avec l'adresse affichée au lancement du serveur.", false],
  ];
  for (const [code, message, reessayer] of PANNES) {
    parcours(`panne « ${code} » : expliquée${reessayer ? ", et on peut réessayer" : ""}`, { reponses: [{ code }, reconnu(objet()), ventes] }, async (p) => {
      await p.setInputFiles("#photo-objet", image);
      await voir(p, message);
      assert.equal(await p.getByRole("button", { name: "Réessayer" }).count(), reessayer ? 1 : 0);
      assert.equal(await p.getByRole("link", { name: "Ouvrir la cote" }).count(), reessayer ? 0 : 1, "quand réessayer ne sert à rien, la cote reste utile");
      if (!reessayer) return;
      await bouton(p, "Réessayer");
      await p.locator(".prix.geant").waitFor();
    });
  }

  parcours("limite d'utilisation atteinte", { reponses: [{ code: "rate_limited", reason: "usage_limit" }] }, async (p) => {
    await p.setInputFiles("#photo-objet", image);
    await voir(p, "Ta limite d'utilisation de Claude est atteinte.");
  });

  parcours("réponse illisible, puis photo sans objet", { reponses: [{ text: "Désolé, je ne sais pas." }, { text: '{"objets": []}' }] }, async (p) => {
    await p.setInputFiles("#photo-objet", image);
    await voir(p, "La réponse était illisible.");
    await bouton(p, "Réessayer");
    await voir(p, "Je ne vois pas d'objet à vendre");
  });

  parcours("arrêter pendant la reconnaissance, puis reprendre", { reponses: [{ ...reconnu(objet()), delai: 20000 }, reconnu(objet()), ventes] }, async (p) => {
    await p.evaluate(() => { // on compte les minuteurs qui tournent
      const [poser, oter] = [setInterval, clearInterval];
      window.__minuteurs = new Set();
      window.setInterval = (...a) => { const id = poser(...a); window.__minuteurs.add(id); return id; };
      window.clearInterval = (id) => { window.__minuteurs.delete(id); oter(id); };
    });
    await p.setInputFiles("#photo-objet", image);
    await voir(p, "Je regarde la photo…");
    await p.locator(".attente-photo .note", { hasText: /minute\.\s\d+\ss$/ }).waitFor(); // le temps passé s'affiche
    await bouton(p, "Arrêter");
    await voir(p, "Analyse arrêtée");
    // Oubliée puis reprise : elle revient dans la liste, prête à repartir.
    await aller(p, "analyser");
    await bouton(p, /^Oublier/);
    await voir(p, "Analyse oubliée.");
    assert.equal(await p.locator(".vus").isVisible(), false);
    await bouton(p, "Annuler");
    assert.equal(await texte(p, ".vus small"), "À réessayer");
    await p.locator(".vus li a").click();
    await bouton(p, "Réessayer");
    await p.locator(".prix.geant").waitFor();
    await aller(p, "carnet");
    assert.equal(await p.evaluate(() => window.__minuteurs.size), 0, "aucun écran quitté ne travaille encore");
  });

  parcours("une photo collée ou déposée part à l'analyse, mais seulement depuis l'accueil", { web: false, reponses: [reconnu(objet()), reconnu(objet({ nom: "Vase" }))] }, async (p) => {
    const donner = (type) => p.evaluate(async ([t, octets]) => {
      const sac = new DataTransfer();
      sac.items.add(new File([new Uint8Array(octets)], "photo.jpg", { type: "image/jpeg" }));
      document.dispatchEvent(t === "paste" ? new ClipboardEvent(t, { clipboardData: sac, cancelable: true }) : new DragEvent(t, { dataTransfer: sac, cancelable: true }));
    }, [type, [...image.buffer]]);
    await donner("paste");
    await voir(p, "Cocotte Le Creuset ronde 24 cm");
    await aller(p, "carnet");
    await donner("paste");
    await p.waitForTimeout(150);
    assert.equal(await p.locator("#message").textContent(), "");
    await aller(p, "analyser");
    await donner("drop");
    await p.locator(".affiche h1", { hasText: "Vase" }).waitFor();
    assert.equal((await appels(p)).length, 2);
  });

  parcours("photo ou précision ajoutée, puis panne : on le dit tout de suite, et « Réessayer » la renvoie", { web: false, reponses: [reconnu(objet({ confiance: 50 })), { code: "rate_limited" }, { text: '{"objets": []}' }, reconnu(objet({ nom: "Cocotte signée" })), { ...reconnu(objet()), retenue: true }, { code: "credit_epuise" }] }, async (p) => {
    await p.setInputFiles("#photo-objet", image);
    await p.locator(".prix.geant").waitFor();
    await p.setInputFiles("#photo-plus", image);
    await voir(p, "Trop de demandes d'un coup.");
    await p.locator("#message").getByRole("button", { name: "Réessayer" }).click();
    await voir(p, "Je n'en ai rien tiré de plus.");
    await p.locator("#message").getByRole("button", { name: "Réessayer" }).click();
    await voir(p, "Cocotte signée");
    assert.deepEqual((await appels(p)).map((a) => a.images), [1, 2, 2, 2]);
    await bouton(p, "Écrire");
    await p.fill("#precision", "marquée 24");
    await bouton(p, "Refaire l'analyse");
    await voir(p, "Je regarde de plus près. Le prix peut bouger.");
    await p.locator(".verdict", { hasText: "Attends, je vérifie ce prix…" }).waitFor();
    await p.locator(".doute").waitFor({ state: "hidden" }); // une seule chose à la fois
    await bouton(p, "Arrêter");
    await p.locator(".doute").waitFor();
    assert.doesNotMatch(await texte(p, "#message"), /rien tiré/, "arrêtée exprès : rien à redire");
    await p.setInputFiles("#photo-plus", image);
    await voir(p, "Ton accès à Claude n'a plus de crédit");
    assert.equal(await p.locator("#message").getByRole("button").count(), 0, "réessayer n'y changerait rien");
  });

  parcours("arrêter pendant la recherche garde le premier prix", { reponses: [reconnu(objet()), { ...ventes, delai: 20000 }, ventes] }, async (p) => {
    await p.setInputFiles("#photo-objet", image);
    await voir(p, "Je vérifie le prix sur le web…");
    await bouton(p, "Arrêter");
    await p.getByRole("button", { name: "Relancer la recherche" }).or(p.getByRole("button", { name: "Chercher les prix" })).waitFor();
    assert.match(await texte(p, ".recherche"), /Recherche arrêtée/);
    assert.match(await texte(p, ".verdict"), /Je n'ai pas fini de chercher les prix\.$/);
    await p.locator(".prix.geant").waitFor();
  });

  parcours("la recherche web elle-même est en panne : on le dit, sans insister pour rien", { reponses: [reconnu(objet()), marche([], { recherche: "en_panne" }), ventes] }, async (p) => {
    await p.setInputFiles("#photo-objet", image);
    await voir(p, "La recherche web ne répond pas en ce moment. Réessaie plus tard.");
    assert.equal((await appels(p)).length, 2);
    assert.match(await texte(p, ".verdict"), /Je n'ai pas fini de chercher les prix\.$/);
    assert.match(await texte(p, ".journal"), /Modèle précis\s: interrompu/);
    await p.locator(".prix.geant").waitFor();
    await bouton(p, "Relancer la recherche");
    await voir(p, "3 prix trouvés");
  });

  parcours("une panne pendant la recherche garde le premier prix", { reponses: [reconnu(objet()), { code: "upstream_error" }, ventes] }, async (p) => {
    await p.setInputFiles("#photo-objet", image);
    await voir(p, "L'analyse s'est interrompue. Réessaie.");
    await p.locator(".prix.geant").waitFor();
    await bouton(p, /Relancer la recherche|Chercher les prix/);
    await voir(p, "Tous les contrôles passent, je m'arrête là.");
  });

  parcours("un refus définitif pendant la recherche : le premier prix reste, et on ne propose pas de relancer pour rien", { reponses: [reconnu(objet()), { code: "credit_epuise" }] }, async (p) => {
    await p.setInputFiles("#photo-objet", image);
    await p.locator(".recherche .erreur", { hasText: "Ton accès à Claude n'a plus de crédit" }).waitFor();
    await p.locator(".prix.geant").waitFor();
    assert.equal(await p.getByRole("button", { name: /Relancer la recherche|Chercher les prix/ }).count(), 0);
  });

  parcours("rien pour donner un prix, puis seulement des prix du neuf : on le dit et l'écran tient", { reponses: [reconnu(objet({ fiche: null, estimation: null, ancien: false })), { ...marche([[40, "neuf"], [45, "neuf"]]), retenue: true }, marche([]), marche([])] }, async (p) => {
    await p.setInputFiles("#photo-objet", image);
    await voir(p, "Pas encore de prix : je cherche des ventes à comparer.");
    await pannes(p, { livrer: true });
    await voir(p, "Pas assez d'indices pour donner un prix");
    await voir(p, /je m'arrête là|Plus rien de nouveau|Plus de piste/);
    assert.match(await texte(p, ".recherche"), /Aucun prix comparable trouvé/);
  });

  parcours("un fichier qui n'est pas une photo", {}, async (p) => {
    await p.setInputFiles("#photo-objet", { name: "note.jpg", mimeType: "image/jpeg", buffer: Buffer.from("pas une image") });
    await voir(p, "Cette photo ne s'ouvre pas. Essaie avec une autre.");
    assert.equal((await appels(p)).length, 0);
  });

  parcours("la cote ne se charge pas : on le dit, et l'analyse par photo marche encore", { reponses: [reconnu(objet({ fiche: null })), ventes] }, async (p) => {
    await aller(p, "cotes");
    await voir(p, "La cote n'a pas pu se charger");
    await aller(p, "analyser");
    await voir(p, "La cote n'a pas pu se charger, mais l'analyse marche quand même.");
    await p.setInputFiles("#photo-objet", image);
    await p.locator(".prix.geant").waitFor();
  }, { bloquer: "**/data/cote.json" });

  const piege = marche([[62, "vendu", "<b onmouseover=alert(1)>x</b>"], [60, "vendu", "[clic](javascript:alert(1))"], [65, "vendu"]]);
  parcours("une réponse piégée reste du texte", { reponses: [reconnu(objet({ nom: "<img src=x onerror=alert(1)>", indices: ["<script>window.pirate=1</script>"] })), { ...piege, text: piege.text.replace("https://www.ebay.fr/itm/2-65", "javascript:window.pirate=2") }] }, async (p) => {
    await p.setInputFiles("#photo-objet", image);
    await p.locator(".preuves li").first().waitFor();
    assert.equal(await texte(p, ".affiche h1"), "<img src=x onerror=alert(1)>");
    assert.equal(await p.evaluate(() => window.pirate), undefined);
    assert.equal(await p.locator("#ecran img[src=x], #ecran a[href^=javascript]").count(), 0);
    assert.deepEqual([await p.locator(".preuves .nom").count(), await p.locator(".preuves .nom a").count()], [3, 2], "un prix sans vraie page n'a pas de lien");
  });

  parcours("adresse inconnue : retour à l'accueil", {}, (p) => voir(p, "Combien ça se revend ?"), { ancre: "#vu-inconnu" });
});
