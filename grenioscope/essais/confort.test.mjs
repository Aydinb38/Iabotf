import { after, describe } from "node:test";
import assert from "node:assert/strict";
import { aller, annonces, carnet, debordement, objet, preparer, reconnu, texte, ventes, voir } from "./banc.mjs";

const { parcours, image, fermer } = await preparer();
after(fermer);

describe("confort", { concurrency: 3 }, () => {
  const ECRANS = ["analyser", "cotes", "carnet", "reperes", "fiche-game-boy-classique"];

  parcours("au clavier : tout s'atteint, le focus suit la navigation, Échap ferme", { carnet }, async (p) => {
    const vus = new Set();
    for (let i = 0; i < 20; i++) {
      await p.keyboard.press("Tab");
      const [nom, anneau] = await p.evaluate(() => {
        const e = document.activeElement;
        const s = getComputedStyle(e.type === "file" ? e.closest("label") : e);
        return [e.id || e.textContent.trim(), s.outlineStyle === "none" ? 0 : parseFloat(s.outlineWidth)];
      });
      vus.add(nom);
      assert.ok(anneau >= 2, `${nom} : on ne voit pas qu'il est sélectionné`);
    }
    for (const cible of ["photo-objet", "photo-table", "description"]) assert.ok(vus.has(cible), `${cible} : hors d'atteinte (${[...vus].join(", ")})`);
    await aller(p, "carnet");
    await voir(p, "Mon carnet");
    assert.equal(await p.evaluate(() => document.activeElement.tagName), "H1");
    await p.locator(".fiche-carnet").first().press("Enter");
    await p.locator("dialog").waitFor();
    await p.keyboard.press("Escape");
    await p.locator("dialog").waitFor({ state: "detached" });
  }, { largeur: 1280 });

  for (const largeur of [320, 390, 768, 1280]) {
    parcours(`${largeur} px : rien ne déborde, tout se touche du doigt`, { carnet }, async (p) => {
      for (const ecran of ECRANS) {
        await aller(p, ecran);
        await p.locator("#ecran h1").waitFor();
        await p.waitForTimeout(120);
        assert.ok((await debordement(p)) <= 0, `${ecran} déborde`);
        const petits = await p.evaluate(() => [...document.querySelectorAll("#ecran button, #ecran .bouton, #ecran select, #ecran input:not([type=file], [type=checkbox]), #ecran summary, .barre a")]
          .filter((e) => e.checkVisibility()).map((e) => [e.id || e.className || e.textContent, Math.round(e.getBoundingClientRect().height)]).filter(([, h]) => h < 43));
        assert.deepEqual(petits, [], `${ecran} : cibles trop petites`);
        assert.equal(await p.locator("svg:empty").count(), 0, `${ecran} : icône vide`);
      }
    }, { largeur });
  }

  // Contraste de chaque texte visible avec le fond sur lequel il est posé (WCAG AA).
  const contrastes = () => {
    const lire = (c) => { const t = document.createElement("canvas").getContext("2d", { willReadFrequently: true }); t.fillStyle = c; t.fillRect(0, 0, 1, 1); const [r, v, b, a] = t.getImageData(0, 0, 1, 1).data; return [r, v, b, a / 255]; };
    const lum = ([r, v, b]) => [r, v, b].map((x) => x / 255).map((x) => (x <= 0.04045 ? x / 12.92 : ((x + 0.055) / 1.055) ** 2.4)).reduce((s, x, i) => s + x * [0.2126, 0.7152, 0.0722][i], 0);
    const poser = (dessus, dessous) => [0, 1, 2].map((i) => dessus[i] * dessus[3] + dessous[i] * (1 - dessus[3])).concat(1);
    const fond = (e) => { const couches = []; for (let n = e; n; n = n.parentElement) { const c = lire(getComputedStyle(n).backgroundColor); if (c[3]) couches.push(c); if (c[3] === 1) break; } return couches.reduceRight((dessous, c) => poser(c, dessous), [255, 255, 255, 1]); };
    const rates = new Set();
    const marcheur = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
    while (marcheur.nextNode()) {
      const e = marcheur.currentNode.parentElement;
      if (!marcheur.currentNode.data.trim() || !e.checkVisibility() || e.closest("svg, script, option, .sr")) continue;
      const st = getComputedStyle(e);
      const f = fond(e);
      const a = lum(poser(lire(st.color), f));
      const b = lum(f);
      const rapport = (Math.max(a, b) + 0.05) / (Math.min(a, b) + 0.05);
      const taille = parseFloat(st.fontSize);
      const mini = taille >= 24 || (taille >= 18.66 && Number(st.fontWeight) >= 700) ? 3 : 4.5;
      if (rapport < mini) rates.add(`${marcheur.currentNode.data.trim().slice(0, 30)} (${e.className || e.tagName}) ${rapport.toFixed(2)}`);
    }
    return [...rates];
  };
  for (const [nom, options] of Object.entries({ clair: {}, sombre: { sombre: true }, "sombre forcé": { theme: "dark" }, "clair forcé": { sombre: true, theme: "light" } })) {
    parcours(`contrastes, thème ${nom}`, { carnet, reponses: [reconnu(objet({ alerte: { niveau: "regle", texte: "Test." } })), annonces, ventes] }, async (p) => {
      for (const ecran of ECRANS) {
        await aller(p, ecran);
        await p.locator("#ecran h1").waitFor();
        await p.waitForTimeout(120);
        assert.deepEqual(await p.evaluate(contrastes), [], ecran);
      }
      await aller(p, "analyser");
      await p.setInputFiles("#photo-objet", image);
      await voir(p, "Tous les contrôles passent, je m'arrête là.");
      for (const montant of ["10", "30", "45", "500"]) {
        await p.fill("#prix-demande", montant);
        await p.waitForTimeout(350);
        assert.deepEqual(await p.evaluate(contrastes), [], `résultat à ${montant} €`);
      }
    }, options);
  }
});
