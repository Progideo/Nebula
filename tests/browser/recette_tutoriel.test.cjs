// Un nouveau joueur suit les six tours depuis le hall jusqu'à « Revoir », avec et sans script.
const assert = require("node:assert/strict");
const { spawn } = require("node:child_process");
const path = require("node:path");
const { createInterface } = require("node:readline");
const test = require("node:test");
const playwright = require("playwright-core");

const engine = process.env.NEBULA_NAVIGATEUR || "chromium";
const guide = "#entete #tutoriel";
const summary = guide + " > summary";
const objective = summary + " [aria-live]";
const phone = { width: 320, height: 800 };
const desktop = { width: 1440, height: 900 };

async function start(t) {
  const child = spawn(process.env.NEBULA_PYTHON || "python3", ["-u", path.join(__dirname, "tutoriel_fixture.py")], {
    cwd: path.resolve(__dirname, "../.."), env: { ...process.env, PYTHONPATH: "src" }, stdio: ["pipe", "pipe", "inherit"],
  });
  t.after(() => child.stdin.end());
  for await (const link of createInterface({ input: child.stdout })) return link;
  throw new Error("hall_fictif_non_servi");
}

async function menu(page, name) {
  const button = page.locator(".ouvrir-menu");
  if (await button.isVisible()) await button.click();
  await page.locator("#entete nav").getByRole("link", { name, exact: true }).click();
}

async function captureView(page, name) {
  if (!process.env.NEBULA_CAPTURES) return;
  assert.doesNotMatch(await page.locator("body").innerText(), /@exemple\.test/);
  const device = page.viewportSize().width === phone.width ? "telephone" : "ordinateur";
  await page.screenshot({
    path: path.join(process.env.NEBULA_CAPTURES, name + "-" + device + ".png"),
    fullPage: name !== "tutoriel",
  });
}

async function intro(page, stage, heading, capture) {
  await page.waitForURL("**/tutoriel/general/" + stage);
  await page.getByRole("heading", { name: heading, exact: true }).waitFor();
  await page.locator(guide + " .repere-guide").waitFor();
  assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), page.url());
  assert.equal(await page.locator("#dessin").count(), 0);
  if (capture) await captureView(page, stage);
}

async function enter(page, link, capture) {
  await page.goto(link);
  for (const label of ["Nouveau mot de passe", "Le même, une seconde fois"]) {
    await page.getByLabel(label).fill("sept lunes autour du monde");
  }
  await page.getByRole("button", { name: "Enregistrer et entrer" }).click();
  await page.getByRole("heading", { name: "Mes parties", exact: true }).waitFor();
  await menu(page, "Tutoriel");
  await intro(page, "introduction", "Bienvenue dans Nebula", capture);
  await page.getByRole("link", { name: "Découvrir les commandes" }).press("Enter");
  await intro(page, "reperes", "Prêt à jouer ?", capture);
  await page.getByRole("link", { name: "Pas maintenant" }).press("Enter");
  await page.getByRole("heading", { name: "Mes parties", exact: true }).waitFor();
  await menu(page, "Tutoriel");
  await page.getByRole("link", { name: "Découvrir les commandes" }).press("Enter");
  await page.getByRole("link", { name: "Oui, voir les conditions" }).press("Enter");
  await intro(page, "conditions", "Votre partie d’entraînement", capture);
  await page.getByRole("button", { name: "Démarrer ma partie" }).press("Enter");
  await page.waitForURL("**/tutoriel/general/carte");
}

async function fits(page) {
  await page.locator(summary).waitFor();
  assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), page.url());
}

async function checkGuide(page, capture) {
  await fits(page);
  const title = page.locator(summary);
  await page.locator(guide + " .repere-guide").waitFor();
  assert.notEqual(await page.locator(guide).evaluate(node => getComputedStyle(node).backgroundColor),
                  await page.locator("#entete").evaluate(node => getComputedStyle(node).backgroundColor));
  if (capture) await captureView(page, "tutoriel");
  await title.press("Enter");
  await page.locator(guide + " .repere-guide").waitFor();
  assert.equal(await page.locator(guide).getAttribute("open"), null);
  for (const selector of ["#dessin", "#panneau"]) {
    // La carte et la fiche ont chacune une surface visible, sans le guide par-dessus.
    assert.ok(await page.locator(selector).evaluate(node => {
      const r = node.getBoundingClientRect();
      return r.height > 0 && node.contains(document.elementFromPoint(r.x + r.width / 2, r.y + r.height / 2));
    }), selector);
  }
  await fits(page);
  await title.press("Space");
  await page.locator(guide + "[open]").waitFor();
}

async function visibleInGuide(control) {
  assert.ok(await control.evaluate(node => {
    const pane = node.closest(".lecon").getBoundingClientRect();
    const box = node.getBoundingClientRect();
    return box.top >= pane.top - 1 && box.bottom <= pane.bottom + 1
      && box.left >= pane.left - 1 && box.right <= pane.right + 1;
  }), "La commande du guide est visible sans défilement.");
}

async function nextReading(page, world, fleet = false) {
  const title = await page.locator(objective).innerText();
  const next = page.locator(guide).getByRole("link", { name: "Étape suivante", exact: true });
  await visibleInGuide(next);
  if (world === 2 && !fleet) await next.click();
  else await next.press("Enter");
  // Les deux lectures du tour 2 mènent au même monde. Seule la seconde ouvre la flotte.
  await page.waitForURL(url => url.pathname.endsWith("/carte") && url.searchParams.get("monde") === String(world)
    && url.searchParams.get("flotte") === (fleet ? "101" : null));
  assert.notEqual(await page.locator(objective).innerText(), title);
}

async function openSheet(page, world, fleet, reading = false) {
  if (reading) await nextReading(page, world, fleet);
  else await page.locator(guide + " a.vers-fiche").click();
  await page.locator('#dessin [aria-current=true][data-monde="' + world + '"]').waitFor({ state: "attached" });
  if (fleet) assert.ok(await page.locator("#p-f101").isChecked());
  await fits(page);
}

async function beginTurn(page, turn, [world, key]) {
  if (turn === 1) {
    // Ouvrir Industries ne fait aucune requête. La flèche reste accessible sans refermer la fiche.
    await piece(page, "industries", false);
    assert.ok(await page.locator("#p-industries").isChecked());
  }
  if (turn === 2) await nextReading(page, 2);
  await openSheet(page, world, key === "f101", [1, 2, 6].includes(turn));
}

async function clickInPanel(control) {
  // Le dernier ordre reste affiché au bas du panneau. Faire défiler la fiche avant le clic,
  // y compris sans le script de confort qui garde la position après un ajout au brouillon.
  await control.evaluate(node => {
    const panel = node.closest("#panneau");
    panel.scrollTop += node.getBoundingClientRect().top - panel.getBoundingClientRect().top - 16;
  });
  await control.click();
}

async function piece(page, key, fold = true) {
  // Sur le téléphone, la feuille en grand donne toute la place à la saisie, y compris sans script.
  if (page.viewportSize().width === phone.width) {
    if (fold && await page.locator(guide + "[open]").count()) await page.locator(summary).press("Enter");
    const expand = page.locator(".poignee .vers-haute");
    if (await expand.isVisible()) await expand.click();
  }
  const close = page.locator(".detail .fermer:visible");
  if (await close.count()) await clickInPanel(close);
  await clickInPanel(page.locator('label.tuile[for="p-' + key + '"]'));
}

async function prepare(page, key, action, quantity, target) {
  await piece(page, key);
  await clickInPanel(page.locator('label.geste[title="' + action + '"]:visible'));
  const form = page.locator(".saisie-ordre:visible");
  if (target) await form.locator("select[name=cible]").selectOption(String(target));
  if (quantity) await form.locator("input[name=quantite]").fill(String(quantity));
  await form.getByRole("button", { name: "Ajouter au brouillon" }).press("Enter");
}

async function move(page, origin, destination) {
  await piece(page, "f101");
  await clickInPanel(page.locator('.detail:visible a[title="Déplacer sur la carte"]'));
  await page.locator("select[name=vers]").selectOption(String(destination));
  await page.getByRole("button", { name: "Tracer", exact: true }).press("Enter");
  const steps = page.locator(".trajet-panneau .etapes li");
  await steps.first().waitFor();
  const route = (await steps.allTextContents()).map(text => Number(text.match(/^Monde (\d+)/)[1]));
  assert.deepEqual(route, destination === 4 ? [origin, 3, 4] : [origin, destination]);
  await page.getByRole("button", { name: "Enregistrer ce déplacement" }).press("Enter");
}

async function sendAndPlay(page, turn, count) {
  assert.match(await page.locator(objective).innerText(), /Relisez et envoyez/);
  await page.locator("#entete .envoyer").click();
  await page.waitForURL("**/tutoriel/general/envoi");
  await fits(page);
  const name = "Envoyer " + count + (count === 1 ? " ordre" : " ordres");
  await page.getByRole("button", { name, exact: true }).click();
  await page.locator("#recu p.ok").waitFor();
  assert.match(await page.locator(objective).innerText(), /Envoi reçu/);
  const playButton = page.locator(guide).getByRole("button", { name: "Jouer le tour", exact: true });
  await visibleInGuide(playButton);
  await playButton.press("Enter");
  const last = turn === 6;
  await page.waitForURL("**/tutoriel/general/" + (last ? "classement" : "bilan"));
  await fits(page);
  const heading = last ? "Classement final" : "Compte rendu du tour 0" + turn;
  await page.locator("h1", { hasText: heading }).waitFor();
}

async function play(page, script) {
  const fleet = "f101";
  // Chaque ordre commence par son monde d'origine. Un déplacement ne prend effet qu'à la clôture.
  const turns = [
    [[1, "population", "Émigrer des non-convertis", 1, 2], [1, "population", "Émigrer des non-convertis", 1, 3],
      [1, "population", "Émigrer des non-convertis", 1, 8], [1, "industries", "Construire des VC", 8, 101], [1, 2]],
    [[2, fleet, "Charger des matières premières", 6], [2, 1], [3, "industries", "Construire des VI", 1]],
    [[1, fleet, "Décharger des matières premières", 6], [2, "industries", "Construire des industries", 1],
      [3, "industries", "Construire des VP", 1]],
    [[2, "industries", "Construire des industries", 1], [1, fleet, "Mettre en paix"]],
    [[1, "industries", "Construire des industries", 1], [1, 4]],
    [[2, "recherche", "Rechercher l’attaque (ATT)", 5], [4, fleet, "Mettre en guerre"], [4, fleet, "Tir direct", null, 112]],
  ];
  for (const [index, orders] of turns.entries()) {
    const turn = index + 1;
    await beginTurn(page, turn, orders[0]);
    if (script) await page.evaluate(() => { window.temoin = "carte"; });
    for (const [rank, [world, key, ...fields]] of orders.entries()) {
      if (rank && orders[rank - 1][0] !== world) await openSheet(page, world, key === fleet);
      const title = await page.locator(objective).innerText();
      assert.equal(await page.locator(guide + " a.suivante").count(), 0);
      if (typeof key === "number") await move(page, world, key);
      else await prepare(page, key, ...fields);
      await page.locator('label[for="ong-ordres"]', { hasText: "Ordres (" + (rank + 1) + ")" }).waitFor();
      assert.notEqual(await page.locator(objective).innerText(), title, "tour " + turn + ", ordre " + (rank + 1));
    }
    // Avec le script de confort, le guide change dans l'en-tête sans recharger la carte.
    if (script) assert.equal(await page.evaluate(() => window.temoin), "carte");
    await sendAndPlay(page, turn, orders.length);
  }
  await page.locator("tr.moi", { hasText: "Astre" }).waitFor();
  await page.locator(guide).getByRole("link", { name: "Revoir la partie" }).click();
  await page.locator(".univers svg").waitFor();
  await fits(page);
  await page.locator(guide).getByRole("link", { name: "Voir les parties ouvertes" }).click();
  await page.getByRole("heading", { name: "Invitations et inscriptions" }).waitFor();
  assert.equal(await page.locator(guide).count(), 0);
}

for (const viewport of [desktop, phone]) for (const javaScriptEnabled of [true, false]) {
  test("Tutoriel à " + viewport.width + " px " + (javaScriptEnabled ? "avec" : "sans") + " script", async t => {
    const browser = await playwright[engine].launch({ channel: process.env.NEBULA_CANAL });
    t.after(() => browser.close());
    const page = await browser.newPage({ viewport, javaScriptEnabled, locale: "fr-FR" });
    page.setDefaultTimeout(8000);
    const errors = [];
    page.on("pageerror", error => errors.push(error.message));
    page.on("console", message => {
      if (message.type() === "error" && !message.text().includes("/favicon.ico")) errors.push(message.text());
    });
    await enter(page, await start(t), javaScriptEnabled);
    await checkGuide(page, javaScriptEnabled);
    await play(page, javaScriptEnabled);
    assert.deepEqual(errors, []);
  });
}
