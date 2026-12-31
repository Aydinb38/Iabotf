import { after, describe } from "node:test";
import assert from "node:assert/strict";
import { aller, annonces, bouton, carnet, debordement, immobile, marche, objet, ouvrirEcran, pannes, preparer, reconnu, texte, ventes, voir } from "./banc.mjs";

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
        await ouvrirEcran(p, ecran);
        assert.ok((await debordement(p)) <= 0, `${ecran} déborde`);
        const petits = await p.evaluate(() => [...document.querySelectorAll("#ecran button, #ecran .bouton, #ecran select, #ecran input:not([type=file], [type=checkbox]), #ecran summary, .barre a")]
          .filter((e) => e.checkVisibility()).map((e) => [e.id || e.className || e.textContent, Math.round(e.getBoundingClientRect().height)]).filter(([, h]) => h < 43));
        assert.deepEqual(petits, [], `${ecran} : cibles trop petites`);
        assert.equal(await p.locator("svg:empty").count(), 0, `${ecran} : icône vide`);
      }
    }, { largeur });
  }

  for (const [largeur, hauteur] of [[360, 640], [390, 664], [1280, 800], [1366, 657]]) {
    parcours(`${largeur} × ${hauteur} : le prix, le verdict et le prix demandé se lisent sans faire défiler`, { reponses: [reconnu(objet()), annonces, ventes] }, async (p) => {
      await p.setInputFiles("#photo-objet", image);
      await voir(p, "Tous les contrôles passent, je m'arrête là.");
      await immobile(p);
      const m = await p.evaluate(() => {
        const barre = document.querySelector(".barre");
        const bas = (s) => Math.round(document.querySelector(s).getBoundingClientRect().bottom);
        return { visible: Math.round(barre.checkVisibility() ? barre.getBoundingClientRect().top : innerHeight), prix: bas(".prix.geant"), verdict: bas(".verdict p"), demande: bas("#prix-demande") };
      });
      assert.ok(Math.max(m.prix, m.verdict, m.demande) <= m.visible, JSON.stringify(m));
      assert.match(await texte(p, ".affiche"), /Se revend environ\s+\d/, "on sait de quel prix il s'agit");
    }, { largeur, hauteur });
  }

  for (const [nom, fin] of Object.entries({ "ventes et annonces": [marche([[62, "vendu"], [70, "vendu"], [58, "vendu"], [90, "annonce"]])], "rien trouvé": [marche([]), marche([]), marche([])] })) {
    parcours(`fin de la recherche (${nom}) : rien ne bouge sous le doigt`, { reponses: [reconnu(objet()), { ...fin[0], retenue: true }, ...fin.slice(1)] }, async (p) => {
      const places = () => p.evaluate(() => ["#prix-demande", ".actions .bouton", ".verifier h2"].map((s) => Math.round(document.querySelector(s).getBoundingClientRect().top + scrollY)));
      await p.setInputFiles("#photo-objet", image);
      await voir(p, "Je vérifie le prix sur le web…");
      await immobile(p);
      const avant = await places();
      await pannes(p, { livrer: true });
      await voir(p, /je m'arrête là|Plus rien de nouveau|Plus de piste/);
      await immobile(p);
      assert.deepEqual(await places(), avant);
    }, { largeur: 360, hauteur: 700 });
  }

  for (const [largeur, hauteur, agrandi] of [[640, 360, 1], [360, 640, 1.3]]) {
    parcours(`« Modifier » au clavier, ${largeur} × ${hauteur}, texte à ${100 * agrandi} % : le champ où l'on écrit se voit`, { carnet }, async (p) => {
      await aller(p, "carnet");
      await p.locator(".fiche-carnet", { hasText: "Game Boy" }).click();
      const vus = new Set();
      for (let i = 0; i < 16; i++) { // une date compte pour quatre arrêts
        await p.keyboard.press("Tab");
        const [nom, part] = await p.evaluate(() => {
          const e = document.activeElement;
          const boutons = document.querySelector("dialog form > .rangee");
          if (boutons.contains(e)) return ["", 1];
          const [a, b, d] = [e, boutons, e.closest("dialog")].map((x) => x.getBoundingClientRect());
          return [e.id, (Math.min(a.bottom, b.top) - Math.max(a.top, d.top)) / a.height];
        });
        vus.add(nom);
        assert.ok(part > 0.9, `${nom} : visible à ${Math.round(100 * part)} %`);
      }
      for (const champ of ["paye", "acheteLe", "frais", "canal"]) assert.ok(vus.has(champ), `${champ} : jamais atteint`);
    }, { largeur, hauteur, agrandi });
  }

  parcours("texte à 200 % : boutons, message, numéros de la table et cote restent lisibles", { carnet, reponses: [reconnu(...Array.from({ length: 11 }, (_, i) => objet({ nom: `Objet ${i + 1}`, cadre: [80 * i, 10, 80 * i + 70, 300] })))] }, async (p) => {
    const debordent = (selecteur) => p.evaluate((s) => [...document.querySelectorAll(s)].filter((e) => {
      const g = document.createRange();
      g.selectNodeContents(e);
      const [t, b] = [g.getBoundingClientRect(), e.getBoundingClientRect()];
      return t.width > b.width + 1 || t.height > b.height + 1 || b.left < -1 || b.right > innerWidth + 1;
    }).map((e) => e.textContent), selecteur);
    await aller(p, "carnet");
    await p.locator(".fiche-carnet", { hasText: "Game Boy" }).click();
    assert.deepEqual(await debordent("dialog .bouton"), []);
    await bouton(p, "Retirer");
    await voir(p, "Objet retiré du carnet.");
    assert.deepEqual(await debordent("#message button"), []);
    await aller(p, "cotes");
    await p.locator(".fiches a").first().waitFor();
    assert.ok((await debordement(p)) <= 0, "la cote déborde");
    await aller(p, "analyser");
    await p.setInputFiles("#photo-table", image);
    await voir(p, "11 objets repérés");
    assert.deepEqual(await debordent(".numero, .reperage > b"), []);
  }, { largeur: 360, hauteur: 640, agrandi: 2 });

  const gros = { a: { nom: "Commode", cat: "mobilier", statut: "vendu", vuLe: "2026-01-02", paye: 0, vendu: 1500.5, canal: "Main propre", venduLe: "2026-02-02" }, b: { nom: "Montre", cat: "bijoux-montres", statut: "achete", vuLe: "2026-01-02", paye: 1500.5, juste: 3001 } };
  for (const agrandi of [1, 1.3, 2]) {
    parcours(`texte à ${100 * agrandi} % : les chiffres du carnet et le menu du bas restent lisibles`, { carnet: gros }, async (p) => {
      await aller(p, "carnet");
      await p.locator(".chiffres dd").first().waitFor();
      const genes = await p.evaluate(() => {
        const boite = (e) => { const g = document.createRange(); g.selectNodeContents(e); return g.getBoundingClientRect(); };
        const dd = [...document.querySelectorAll(".chiffres dd, .chiffres dt")].map((e) => [e.textContent, boite(e)]);
        const r = [];
        for (const [nom, a] of dd) {
          if (a.right > innerWidth + 1) r.push(`${nom} sort de l'écran`);
          for (const [autre, b] of dd) if (nom !== autre && a.left < b.right - 1 && b.left < a.right - 1 && a.top < b.bottom - 1 && b.top < a.bottom - 1) r.push(`${nom} recouvre ${autre}`);
        }
        for (const a of document.querySelectorAll(".barre a")) if (boite(a).width > a.getBoundingClientRect().width + 1) r.push(`${a.textContent} dépasse de sa case`);
        for (const n of document.querySelectorAll(".nom")) if (n.getBoundingClientRect().width < 5 * parseFloat(getComputedStyle(n).fontSize)) r.push(`${n.textContent} est écrasé`);
        return r;
      });
      assert.deepEqual(genes, []);
    }, { largeur: 360, agrandi });
  }

  parcours("au clavier : filtrer le carnet garde la main sur le filtre, et la rangée ne revient pas au début", { carnet }, async (p) => {
    await aller(p, "carnet");
    const filtre = p.getByRole("button", { name: /^Revendu/ });
    await filtre.focus();
    await p.evaluate(() => { document.querySelector(".puces-choix").scrollLeft = 60; });
    const avant = await p.evaluate(() => document.querySelector(".puces-choix").scrollLeft);
    await p.keyboard.press("Enter");
    await p.locator('.puces-choix [aria-pressed="true"]', { hasText: "Revendu" }).waitFor();
    assert.match(await p.evaluate(() => document.activeElement.textContent), /^Revendu/);
    assert.equal(await p.evaluate(() => document.querySelector(".puces-choix").scrollLeft), avant);
  }, { largeur: 320 });

  parcours("une famille oubliée dans la cote ne cache plus les résultats sans le dire", {}, async (p) => {
    await aller(p, "cotes");
    await bouton(p, "Outils et jardin");
    await p.fill("#recherche", "game boy");
    await voir(p, "Rien pour « game boy » dans « Outils et jardin »");
    await bouton(p, "Chercher dans toute la cote");
    await p.locator(".fiches a").first().waitFor();
    assert.equal(await p.locator('.puces-choix [aria-pressed="true"]').count(), 0);
    await p.press("#recherche", "Enter");
    assert.notEqual(await p.evaluate(() => document.activeElement.id), "recherche", "Entrée range le clavier du téléphone");
    await p.fill("#recherche", "");
    await bouton(p, "Outils et jardin");
    await voir(p, /^\d+\sobjets dans «\sOutils et jardin\s»$/);
    const total = parseInt(await texte(p, ".entete-liste p"), 10);
    await p.selectOption("#tri", "prix");
    const prix = (await p.locator(".fiches .prix").allInnerTexts()).map((t) => Number(t.replace(/[^\d,]/g, "").replace(",", ".")));
    assert.ok(prix[0] > prix.at(-1) && prix.every((v, i) => !i || v <= prix[i - 1]), `du plus cher au moins cher : ${prix.join(", ")}`);
    await bouton(p, /^Voir la suite/);
    assert.equal(await p.locator(".fiches li").count(), Math.min(total, 120));
  });

  parcours("revenir à la liste la retrouve où on l'avait laissée ; un écran neuf s'ouvre en haut", {}, async (p) => {
    await ouvrirEcran(p, "cotes");
    await p.evaluate(() => window.scrollTo(0, 1500));
    await ouvrirEcran(p, "fiche-game-boy-classique");
    assert.equal(await p.evaluate(() => scrollY), 0);
    await p.goBack();
    await p.locator(".fiches a").first().waitFor();
    assert.equal(await p.evaluate(() => scrollY), 1500);
  });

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
    // Le bord d'un champ, ou d'un bouton de la même couleur que sa carte : c'est ce qui dit où toucher. 3 pour 1.
    for (const e of document.querySelectorAll("#ecran input:not([type=file], [type=checkbox]), #ecran select, #ecran textarea, #ecran .bouton")) {
      if (!e.checkVisibility()) continue;
      const st = getComputedStyle(e);
      const bord = st.borderTopWidth === "0px" ? /(?:rgb|color|oklch|lab)[^)]*\)/.exec(st.boxShadow)?.[0] : st.borderTopColor;
      const f = fond(e.parentElement);
      if (e.matches(".bouton") && fond(e).join() !== f.join()) continue; // un bouton plein se reconnaît à sa couleur
      const b = lum(f);
      const rapport = Math.max(...[poser(lire(bord), f), fond(e)].map(lum).map((a) => (Math.max(a, b) + 0.05) / (Math.min(a, b) + 0.05)));
      if (rapport < 3) rates.add(`bord de ${e.id || e.textContent.trim().slice(0, 20)} ${rapport.toFixed(2)}`);
    }
    return [...rates];
  };
  for (const [nom, options] of Object.entries({ clair: {}, sombre: { sombre: true }, "sombre forcé": { theme: "dark" }, "clair forcé": { sombre: true, theme: "light" } })) {
    parcours(`contrastes, thème ${nom}`, { carnet, reponses: [reconnu(objet({ alerte: { niveau: "regle", texte: "Test." } })), annonces, ventes] }, async (p) => {
      for (const ecran of ECRANS) {
        await ouvrirEcran(p, ecran);
        assert.deepEqual(await p.evaluate(contrastes), [], ecran);
      }
      await aller(p, "analyser");
      await p.setInputFiles("#photo-objet", image);
      await voir(p, "Tous les contrôles passent, je m'arrête là.");
      for (const montant of ["10", "30", "45", "500"]) {
        await p.fill("#prix-demande", montant);
        await immobile(p);
        assert.deepEqual(await p.evaluate(contrastes), [], `résultat à ${montant} €`);
      }
    }, options);
  }
});
