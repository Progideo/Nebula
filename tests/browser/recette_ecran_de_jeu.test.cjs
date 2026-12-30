// Écran de jeu (NBL-D370) : carte, déplacement tracé, ordre visé d'un clic, texte des ordres et envoi, avec puis sans script.
const assert = require("node:assert/strict");
const { spawn } = require("node:child_process");
const path = require("node:path");
const { createInterface } = require("node:readline");
const test = require("node:test");
const playwright = require("playwright-core");

const root = path.join(__dirname, "..", "..");
const engine = process.env.NEBULA_NAVIGATEUR || "chromium";  // Ou firefox, ou webkit, le moteur de Safari.

async function start(t) {
  const child = spawn(process.env.NEBULA_PYTHON || "python3", ["-u", path.join(__dirname, "ecran_de_jeu_fixture.py")], {
    cwd: root, env: { ...process.env, PYTHONPATH: ["src", "."].join(path.delimiter) }, stdio: ["pipe", "pipe", "inherit"],
  });
  t.after(() => child.stdin.end());
  const links = [];
  for await (const line of createInterface({ input: child.stdout })) {
    links.push(line);
    if (links.length === 2) return [{ link: links[0] }, { link: new URL("/connexion", links[0]).href, address: links[1] }];
  }
  throw new Error("partie_fictive_non_servie");
}

async function enter(browser, { link, address }, options, problems) {
  // Le lien sert une fois, pour choisir le mot de passe ; ensuite, l'adresse et ce mot de passe suffisent (NBL-D424).
  const password = "trois chats sur le toit";
  const context = await browser.newContext({ locale: "fr-FR", ...options });
  const page = await context.newPage();
  page.setDefaultTimeout(8000);
  page.on("pageerror", error => problems.push(error.message));
  page.on("console", message => {
    // Le site n'a pas d'icône d'onglet : Firefox signale qu'il ne la demande pas, sans effet sur le jeu.
    if (message.type() === "error" && !/blocked .*\(img-src\) at \S+\/favicon\.ico /.test(message.text())) problems.push(message.text());
  });
  await page.goto(link);
  if (address) {
    await page.getByLabel("Adresse de courriel").fill(address);
    await page.getByLabel("Mot de passe", { exact: true }).fill(password);
    await page.getByRole("button", { name: "Entrer", exact: true }).click();
  } else {
    for (const label of ["Nouveau mot de passe", "Le même, une seconde fois"]) await page.getByLabel(label).fill(password);
    await page.getByRole("button", { name: "Enregistrer et entrer" }).click();
  }
  await page.waitForURL("**/carte");
  return page;
}

// Le nom du monde et l'avis sont-ils tous deux à l'écran, sans rien devant ?
const seen = () => [".monde-tete h2", ".pied-panneau .avis[role=status]"].map(choice => {
  const node = document.querySelector(choice), r = node.getBoundingClientRect();
  const top = document.elementFromPoint(r.x + Math.min(20, r.width / 2), r.y + r.height / 2);
  return !!top && node.contains(top);
});

test("jouer un tour depuis la carte, avec puis sans script", async t => {
  const links = await start(t);
  const browser = await playwright[engine].launch();
  t.after(() => browser.close());
  const problems = [];

  const page = await enter(browser, links[0], { viewport: { width: 1440, height: 900 } }, problems);
  await page.evaluate(() => { window.temoin = "même page"; });
  const width = () => page.locator("#dessin svg").evaluate(svg => svg.getBoundingClientRect().width);
  const before = await width();
  await page.getByRole("button", { name: "Agrandir" }).click();
  const zoomed = await width();
  assert.ok(zoomed > before);
  // Aux flèches, le menu reste ouvert d'un mode à l'autre ; à la souris, il se referme sur le choix.
  await page.locator(".menu-carte.modes summary").click();
  await page.locator("#mode-general").focus();
  for (const key of ["ArrowDown", "ArrowDown", "ArrowUp"]) await page.keyboard.press(key);
  assert.equal(await page.locator(".menu-carte.modes").evaluate(menu => menu.open), true);
  await page.locator("label", { hasText: "Militaire" }).click();
  assert.equal(await page.locator(".menu-carte.modes").evaluate(menu => menu.open), false);

  // Au tour 0 les flottes sont vides : l'écran le dit, et des VC s'y construisent avant le départ.
  // Une tuile ouvre son détail à la place des autres, un ordre sa saisie ; la flèche y revient (NBL-D414, D502).
  const tile = name => page.locator("label.tuile", { hasText: name }).first(), back = page.locator(".detail .fermer:visible");
  const piece = async name => { if (await back.count()) await back.click(); await tile(name).click(); };
  const gesture = name => page.locator(`label.geste[title="${name}"]:visible`).first();
  const entry = () => page.locator(".saisie-ordre:visible");
  assert.equal(await page.locator(".detail:visible").count(), 0);
  // Au clavier, les flèches passent par toutes les tuiles, celles des flottes en orbite comprises.
  const ways = await page.locator("input[name=piece]").evaluateAll(nodes => nodes.map(node => node.id)), met = new Set();
  await page.locator("#p-aucune").focus();
  for (let i = 0; i < ways.length; i++) { await page.keyboard.press("ArrowRight"); met.add(await page.evaluate(() => document.activeElement.id)); }
  assert.deepEqual([...met].sort(), [...ways].sort());
  await page.keyboard.press("Escape");
  await piece("Industries");
  assert.equal(await page.locator(".detail:visible").count(), 1);
  assert.equal(await tile("Population").isVisible(), false);
  await back.click();
  assert.equal(await page.locator(".detail:visible").count(), 0);
  await piece("Industries");
  await gesture("Construire des VC").click();
  const build = entry();
  await build.getByRole("button", { name: "Un de plus" }).click();
  assert.equal(await build.locator("input[name=quantite]").inputValue(), "1");
  await build.locator("select[name=cible]").selectOption({ index: 0 });
  await build.locator("input[name=quantite]").fill("3");
  await build.getByRole("button", { name: "Ajouter" }).click();
  await page.locator("label", { hasText: "Ordres (1)" }).waitFor();

  // Déplacer une flotte : la destination se choisit sur la carte, sans quitter la page.
  await back.click();
  await page.locator("label.t-mienne").first().click();
  await page.getByRole("link", { name: "Déplacer sur la carte" }).first().click();
  await page.getByRole("heading", { name: /Déplacer la flotte/ }).waitFor();
  await page.getByText("Flotte vide : construisez-y").waitFor();
  const first = await page.locator("a.monde").first().getAttribute("data-monde");
  await page.locator("a.monde").first().click();
  await page.getByRole("button", { name: "Enregistrer ce déplacement" }).click();
  await page.getByText("Ordre ajouté au brouillon.").waitFor();
  assert.equal(await page.locator("#dessin .prevu").count() > 0, true);
  assert.equal(await page.evaluate(() => window.temoin), "même page");
  assert.equal(await width(), zoomed);
  assert.equal(await page.locator("#mode-mil").isChecked(), true);

  // Un ordre qui vise un monde reçoit sa cible d'un clic sur la carte.
  await piece("Population");
  await gesture("Émigrer des non-convertis").click();
  const aimed = page.locator("a.monde.cible").last();
  const target = await aimed.getAttribute("data-monde");
  await aimed.click();
  assert.equal(await entry().locator("select[name=cible]").inputValue(), target);
  await entry().locator("input[name=quantite]").fill("1");
  await entry().getByRole("button", { name: "Ajouter" }).click();
  await page.locator("label", { hasText: "Ordres (3)" }).waitFor();

  // Un double clic n'ajoute qu'un ordre et n'annonce pas d'échec.
  await piece("Industries");
  await gesture("Construire des VP").click();
  const buildVp = entry();
  await buildVp.locator("input[name=quantite]").fill("1");
  await buildVp.getByRole("button", { name: "Ajouter" }).dblclick();
  await page.locator("label", { hasText: "Ordres (4)" }).waitFor();
  assert.equal(await page.getByText("Le brouillon a changé").count(), 0);

  // Fiche défilée : l'avis reste visible sans cacher le nom du monde. L'icône est restée ouverte.
  await gesture("Construire des VI").click();
  await entry().locator("input[name=quantite]").fill("1");
  await page.evaluate(() => {
    const panel = document.querySelector("#panneau");
    panel.scrollTop += document.querySelector(".monde-tete h2").getBoundingClientRect().top - panel.getBoundingClientRect().top - 12;
  });
  await entry().getByRole("button", { name: "Ajouter" }).click();
  await page.locator("label", { hasText: "Ordres (5)" }).waitFor();
  assert.deepEqual(await page.evaluate(seen), [true, true]);
  await page.goBack();
  await page.goForward();

  // Les mondes ne se déplacent que dans leur mode : ailleurs, glisser fait défiler la carte.
  const box = locator => locator.evaluate(node => { const r = node.getBoundingClientRect(); return { x: r.x + r.width / 2, y: r.y + r.height / 2 }; });
  const drag = async (from, to) => {
    await page.mouse.move(from.x, from.y); await page.mouse.down();
    await page.mouse.move((from.x + to.x) / 2, (from.y + to.y) / 2); await page.mouse.move(to.x, to.y); await page.mouse.up();
  };
  const order = () => page.locator(".monde").evaluateAll(nodes => nodes.map(n => [n.dataset.monde, n.querySelector("rect").getAttribute("x"), n.querySelector("rect").getAttribute("y")]).sort().join());
  const moved = page.locator(`.monde[data-monde="${first}"]`), initial = await order();
  let here = await box(moved);
  await drag(here, { x: here.x, y: here.y + 90 });
  assert.equal(await order(), initial);
  await page.locator(".menu-carte.options summary").click();
  await page.getByRole("link", { name: "Déplacer les mondes" }).click();
  await page.locator(".case").first().waitFor();
  assert.equal(await page.locator("#dessin polyline").count(), 0);  // Ni trajet prévu, ni trajet passé dans ce mode.
  await page.getByRole("button", { name: "Tout voir" }).click();
  here = await box(moved);
  const spots = () => page.locator(".case").evaluateAll(nodes => nodes.map(node => { const r = node.getBoundingClientRect(); return { x: r.x + r.width / 2, y: r.y + r.height / 2 }; }));
  const below = (await spots()).find(c => Math.abs(c.x - here.x) < 2 && c.y > here.y);
  // Pendant le glissement, chaque trait attaché garde ses deux bouts sur ses mondes ; hors d'une case, tout revient.
  const loose = () => page.evaluate(ident => {
    const middle = n => { const r = n.querySelector("rect").getBoundingClientRect(); return [r.x + r.width / 2, r.y + r.height / 2]; };
    const world = id => document.querySelector(`.monde[data-monde="${id}"]`), lines = [...document.querySelectorAll(".liens line[data-b]")];
    const mine = lines.filter(n => n.dataset.a === ident || n.dataset.b === ident);
    return [mine.length, mine.filter(n => {
      const at = k => { const p = new DOMPoint(n.getAttribute("x" + k), n.getAttribute("y" + k)).matrixTransform(n.getScreenCTM()); return [p.x, p.y]; };
      return [["a", 1], ["b", 2]].some(([end, k]) => { const [x, y] = middle(world(n.dataset[end])), [u, v] = at(k); return Math.hypot(x - u, y - v) > 2; });
    }).length];
  }, first);
  const quiet = await order();
  await page.mouse.move(here.x, here.y); await page.mouse.down();
  await page.mouse.move(here.x + 15, here.y + 10); await page.mouse.move(here.x + 45, here.y + 33);
  const [tied, astray] = await loose();
  assert.ok(tied > 0); assert.equal(astray, 0);
  assert.ok(Math.abs((await box(moved)).x - here.x - 45) < 2);
  await page.mouse.move(here.x + 3, here.y + 3); await page.mouse.up();
  assert.deepEqual([await order(), (await loose())[1], Math.round((await box(moved)).x)], [quiet, 0, Math.round(here.x)]);
  const anchor = page.locator(`.monde:not([data-monde="${first}"])`).first(), fixed = await box(anchor);
  await drag(here, below);
  await page.getByText("Carte enregistrée").waitFor();
  const dropped = await box(moved), still = await box(anchor);  // Par rapport à un monde qui n'a pas bougé.
  assert.ok(Math.abs(dropped.x - still.x - below.x + fixed.x) < 3 && Math.abs(dropped.y - still.y - below.y + fixed.y) < 3);

  // Au doigt aussi : le monde suit, la carte ne défile pas. Seul Chromium sait simuler ce geste ; ailleurs, la souris le remplace.
  const touch = engine === "chromium" && await page.context().newCDPSession(page);
  const finger = (type, at) => touch.send("Input.dispatchTouchEvent", { type, touchPoints: at ? [at] : [] });
  const from = await box(moved), step = (await spots()).find(c => Math.abs(c.y - from.y) < 2 && c.x !== from.x), mouse = await order();
  const placed = page.waitForResponse(answer => answer.url().endsWith("/carte/placer"));
  if (touch) {
    await finger("touchStart", from);
    for (const part of [.2, .5, .8, 1]) await finger("touchMove", { x: from.x + (step.x - from.x) * part, y: from.y + (step.y - from.y) * part });
    await finger("touchEnd");
  } else await drag(from, step);
  await placed;

  // Ou en entrant ses coordonnées, si la case est libre.
  const spotOf = async world => (await world.locator(".place").textContent()).split(" ; ");
  const enterSpot = async ([column, line]) => {
    await page.locator("input[name=x][type=number]").fill(column); await page.locator("input[name=y][type=number]").fill(line);
    await page.getByRole("button", { name: "Placer" }).click();
  };
  while (await order() === mouse) await page.waitForTimeout(50);  // La page n'est remplacée qu'après la réponse.
  await enterSpot(await spotOf(anchor));
  await page.getByText("déjà occupée par un autre monde").waitFor();
  await enterSpot(["6", "4"]);
  await page.getByText("Carte enregistrée").waitFor();
  assert.deepEqual(await spotOf(moved), ["6", "4"]);

  // Placement automatique : une proposition, annulée puis gardée.
  const chosen = await order();
  await page.getByRole("link", { name: "Placement automatique" }).click();
  await page.getByRole("heading", { name: "Placement automatique" }).waitFor();
  await page.getByRole("link", { name: "Annuler" }).click();
  await page.locator(".case").first().waitFor();
  assert.equal(await order(), chosen);
  await page.getByRole("link", { name: "Placement automatique" }).click();
  await page.getByRole("button", { name: "Garder cette proposition" }).click();
  await page.getByText("Carte enregistrée").waitFor();
  assert.notDeepEqual(await spotOf(moved), ["6", "4"]);
  await page.getByRole("link", { name: "Terminer le déplacement" }).click();
  await page.locator("a", { hasText: "Déplacer les mondes" }).waitFor({ state: "attached" });
  assert.ok(await page.locator("#dessin .prevu").count() > 0);
  const kept = await order();
  assert.notEqual(mouse, initial);
  assert.notEqual(kept, mouse);
  await page.reload();
  assert.equal(await order(), kept);
  await page.locator("label", { hasText: "Ordres (5)" }).waitFor();

  await page.locator("#entete .envoyer").click();
  assert.deepEqual(await page.locator(".order-row .blocking").allInnerTexts(), []);
  await page.getByRole("button", { name: "Envoyer 5 ordres" }).click();
  await page.getByText("Ordres envoyés.").waitFor();

  const plain = await enter(browser, links[1], { javaScriptEnabled: false, viewport: { width: 390, height: 844 } }, problems);
  await plain.locator("label.t-mienne").first().click();
  await plain.getByRole("link", { name: "Changer le déplacement" }).first().click();
  const other = plain.locator("select[name=vers] option:not([value=\"" + first + "\"])").first();
  await plain.locator("select[name=vers]").selectOption(await other.getAttribute("value"));
  await plain.getByRole("button", { name: "Tracer" }).click();
  await plain.getByRole("button", { name: "Modifier le déplacement" }).click();
  await plain.getByText("Ordre modifié.").waitFor();
  assert.match(await plain.locator("#entete .envoyer").innerText(), /Modifiés depuis l’envoi/);
  for (const screen of ["carte", "bilan", "envoi", "simulation", "joueurs", "equipe", "messages", "simulateur", "fichiers",
    "aide", "regles", "histoire"]) {
    await page.setViewportSize({ width: 390, height: 844 });
    await page.goto(new URL(`/${screen}`, page.url()).href);
    // Lettres élargies : l'écran doit tenir dans un téléphone, quelle que soit la police installée.
    assert.ok(await page.evaluate(() => {
      for (const item of document.querySelectorAll("*")) item.style.letterSpacing = ".08em";
      return document.documentElement.scrollWidth <= innerWidth;
    }), screen);
  }
  assert.deepEqual(problems, []);
});

test("préparer et envoyer un ordre au doigt, sur un téléphone", async t => {
  const links = await start(t);
  const browser = await playwright[engine].launch();
  t.after(() => browser.close());
  const problems = [];
  const phone = { viewport: { width: 390, height: 664 }, hasTouch: true, deviceScaleFactor: 3, ...(engine === "firefox" ? {} : { isMobile: true }) };
  const page = await enter(browser, links[0], phone, problems);
  const fits = () => page.evaluate(() => document.documentElement.scrollWidth <= innerWidth);
  assert.ok(await fits());
  // Le bas de la fiche tient en une ligne : « Monde suivant », assez haut pour le doigt (NBL-D517).
  const board = new URL("/carte", page.url()).href, foot = page.locator(".pied-panneau");
  const elsewhere = await page.locator("a.monde:not([aria-current])").first().getAttribute("href");
  await page.goto(new URL(elsewhere, board).href);
  assert.match(await foot.innerText(), /^\s*Monde suivant à traiter \(\d+\)\s*$/);
  assert.ok((await foot.boundingBox()).height <= 56);
  assert.ok((await foot.getByRole("link").boundingBox()).height >= 40);
  await page.setViewportSize({ width: 664, height: 390 });  // Téléphone couché.
  assert.ok((await foot.boundingBox()).height <= 56);
  await page.setViewportSize(phone.viewport);
  await page.goto(board);
  await page.locator('a.monde[aria-current="true"]').tap();
  await page.locator(".monde-tete h2").waitFor();
  await page.locator("label.tuile", { hasText: "Industries" }).first().tap();
  await page.locator('label.geste[title="Construire des VI"]:visible').first().tap();
  const entry = page.locator(".saisie-ordre:visible");
  await entry.getByRole("button", { name: "Un de plus" }).tap();
  // Le doigt doit pouvoir viser ce petit bouton : au moins 40 pixels.
  assert.ok((await entry.getByRole("button", { name: "Un de plus" }).boundingBox()).height >= 40);
  // La fiche défile dans sa feuille, sous la carte (NBL-D492).
  const rise = () => page.evaluate(() => {
    const panel = document.querySelector("#panneau");
    panel.scrollTop += document.querySelector(".monde-tete h2").getBoundingClientRect().top - panel.getBoundingClientRect().top - 12;
  });
  await rise();
  await entry.getByRole("button", { name: "Ajouter" }).tap();
  await page.locator("label", { hasText: "Ordres (1)" }).waitFor();
  await rise();
  assert.deepEqual(await page.evaluate(seen), [true, true]);
  assert.ok(await fits());
  // L'avis lu, plus aucun monde n'attend : le bas de la fiche disparaît. L'ordre non envoyé se lit en haut.
  await page.goto(board);
  assert.equal(await foot.isVisible(), false);
  assert.match(await page.locator("#entete .envoyer").innerText(), /Mes ordres · 1\s+Rien d’envoyé/);
  if (process.env.NEBULA_CAPTURES) await page.screenshot({ path: path.join(process.env.NEBULA_CAPTURES, `telephone-${engine}.png`) });
  // Repliée, la feuille laisse la carte ; choisir un monde la rouvre. En grand, elle prend la place de la carte.
  const height = choice => page.locator(choice).evaluate(node => node.getBoundingClientRect().height);
  const shared = await height("#dessin");
  await page.locator(".poignee .vers-basse").tap();
  assert.equal(await page.locator("#panneau").isVisible(), false);
  assert.ok(await height("#dessin") > shared);
  await page.locator('a.monde[aria-current="true"]').tap();
  await page.locator("#panneau").waitFor();
  await page.locator(".poignee .vers-haute").tap();
  assert.equal(await page.locator("#dessin").isVisible(), false);
  await page.locator(".poignee .vers-mi").tap();
  // Le nom de la partie reste à l'écran, le joueur est en tête du menu.
  assert.ok(await page.locator(".partie-etroite").isVisible());
  // Le menu replié mène aux autres écrans, sans dépasser.
  await page.locator(".ouvrir-menu").tap();
  assert.ok(await page.getByRole("link", { name: "Joueurs" }).isVisible());
  assert.ok(await fits());
  assert.ok(await page.locator("nav .qui").isVisible());
  assert.ok(await page.getByRole("button", { name: "Se déconnecter" }).isVisible());
  await page.keyboard.press("Escape");
  // Un nom de partie long se réduit, jamais l'écran ne s'élargit, quelle que soit la largeur.
  await page.evaluate(() => { document.querySelector(".partie-etroite strong").textContent = "Une partie au nom vraiment très long";
    for (const item of document.querySelectorAll("#entete *")) item.style.letterSpacing = ".08em";  // Comme une police plus large.
  });
  for (const width of [320, 390, 500, 600, 800, 960]) {
    await page.setViewportSize({ width, height: 664 });
    assert.ok(await fits(), `${width} pixels`);
  }
  await page.setViewportSize(phone.viewport);
  assert.equal(await page.getByRole("link", { name: "Joueurs" }).isVisible(), false);
  await page.locator("#entete .envoyer").tap();
  await page.getByRole("button", { name: "Envoyer 1 ordre" }).tap();
  await page.getByText("Ordres envoyés.").waitFor();
  assert.ok(await fits());
  assert.deepEqual(problems, []);
});

test("écrire ses ordres dans le texte du mode Legacy, l'exporter et l'importer, avec puis sans script", async t => {
  const links = await start(t);
  const browser = await playwright[engine].launch();
  t.after(() => browser.close());
  const problems = [];
  const page = await enter(browser, links[0], { viewport: { width: 1440, height: 900 } }, problems);
  page.on("dialog", dialog => { problems.push(dialog.type()); dialog.accept(); });
  const text = page.locator("#texte");
  await page.locator("label", { hasText: "Ordres (0)" }).click();
  await page.getByRole("button", { name: "Legacy (texte)" }).click();
  await text.waitFor();
  const proposed = await text.inputValue();
  const [, world] = proposed.match(/\(@M_(\d+)@\)/);
  // Un texte pas encore enregistré survit au clic sur un autre monde.
  await text.fill(`${proposed}\nM_${world} C 3 VI\nincompris`);
  await page.locator('#dessin a.monde:not([aria-current="true"])').first().click();
  await page.waitForURL("**monde=**");
  assert.ok((await text.inputValue()).endsWith("incompris"));
  const [file] = await Promise.all([page.waitForEvent("download"), page.getByRole("button", { name: "Exporter" }).click()]);
  assert.match(file.suggestedFilename(), /^ordres-.*-T01\.txt$/);
  await page.getByRole("button", { name: "Enregistrer", exact: true }).click();
  await page.getByText("1 ligne n’est pas dans vos ordres").waitFor();
  await page.locator("[data-ligne]").first().click();
  assert.equal(await text.evaluate(area => area.value.slice(area.selectionStart)), "incompris");
  await page.locator("summary", { hasText: "Importer" }).click();
  await page.locator("input[type=file]").setInputFiles(
    { name: "ordres.txt", mimeType: "text/plain", buffer: Buffer.from(`; \xe9t\xe9\r\nm${world}c4vi\r\n`, "latin1") });
  await page.getByRole("button", { name: "Importer ce fichier" }).click();
  await page.getByText("Fichier importé").waitFor();
  assert.equal(await text.inputValue(), `; été\nm${world}c4vi\n`);
  await page.getByRole("button", { name: "Enregistrer et relire pour envoyer" }).click();
  await page.getByRole("button", { name: "Envoyer 1 ordre" }).click();
  await page.getByText("Ordres envoyés.").waitFor();
  assert.deepEqual(problems, []);

  const plain = await enter(browser, links[1], { javaScriptEnabled: false, viewport: { width: 390, height: 844 } }, problems);
  await plain.goto(new URL("/carte?voir=ordres", plain.url()).href);
  assert.equal(await plain.locator("#texte").inputValue(), `; été\nm${world}c4vi\n`);  // Le même joueur retrouve son mode et son texte.
  await plain.locator("#texte").fill("incompris");
  await plain.getByRole("button", { name: "Enregistrer", exact: true }).click();
  await plain.getByText("1 ligne n’est pas dans vos ordres").waitFor();
  await plain.getByRole("button", { name: "Formulaires" }).click();
  assert.equal(await plain.locator("#texte").count(), 0);
  await plain.goto(new URL("/carte?voir=ordres", plain.url()).href);
  await plain.getByRole("button", { name: "Legacy (texte)" }).click();
  await plain.locator("#texte").waitFor();
  assert.deepEqual(problems, []);
});

test("un texte Legacy refusé ou dépassé par un autre onglet n'est jamais perdu", async t => {
  const links = await start(t);
  const browser = await playwright[engine].launch();
  t.after(() => browser.close());
  const problems = [];
  const page = await enter(browser, links[0], { viewport: { width: 1440, height: 900 } }, problems);
  await page.locator("label", { hasText: "Ordres (0)" }).click();
  await page.getByRole("button", { name: "Legacy (texte)" }).click();
  const text = page.locator("#texte");
  await text.waitFor();
  const other = await page.context().newPage();
  const elsewhere = async (content) => {
    await other.goto(new URL("/carte?voir=ordres", page.url()).href);
    await other.locator("#texte").fill(content);
    await other.getByRole("button", { name: "Enregistrer", exact: true }).click();
    await other.getByText("Texte enregistré").waitFor();
  };
  const visit = async () => {
    const world = page.locator('#dessin a.monde:not([aria-current="true"])').first();
    const ident = await world.getAttribute("data-monde");
    await world.click();
    await page.locator(`#dessin a.monde[aria-current="true"][data-monde="${ident}"]`).waitFor();
  };
  const save = () => page.getByRole("button", { name: "Enregistrer", exact: true }).click();
  await text.fill("; ici");
  await elsewhere("; ailleurs\nZ");
  await visit();  // Changer de monde ne fait pas passer ce texte pour la suite de l'autre.
  await save();
  await page.getByText("Vos ordres ont changé entre-temps").waitFor();
  assert.equal(await text.inputValue(), "; ici");
  assert.equal(await page.locator("#texte-modifie").textContent(), "Modifié, pas encore enregistré");
  await visit();
  assert.equal(await text.inputValue(), "; ici");
  await save();  // Prévenu, le joueur peut remplacer.
  await page.getByText("Texte enregistré").waitFor();
  assert.equal(await text.inputValue(), "; ici");
  assert.deepEqual(problems, []);

  // Une panne ou une session expirée pendant l'enregistrement laisse le texte à l'écran, et le dit.
  await text.fill("; panne");
  const failures = [route => route.fulfill({ status: 503, body: "panne" }), route => route.abort()];
  for (const fail of failures) {
    await page.route("**/carte/texte", fail);
    await save();
    await page.getByText("Non enregistré").waitFor();
    assert.equal(await text.inputValue(), "; panne");
    await page.unroute("**/carte/texte");
    await text.press("End");
    await text.pressSequentially("!");
    await text.press("Backspace");
    await page.getByText("Modifié, pas encore enregistré").waitFor();
  }
  // Tant que la réponse n'est pas revenue, ni la frappe ni un clic sur un monde ne font perdre le texte.
  let answer;
  const held = new Promise(resolve => { answer = resolve; });
  await page.route("**/carte/texte", async route => { await held; await route.fulfill({ status: 503, body: "panne" }); });
  await save();
  await text.pressSequentially("perdu");
  await page.locator('#dessin a.monde:not([aria-current="true"])').first().click();
  answer();
  await page.getByText("Non enregistré").waitFor();
  assert.equal(await text.inputValue(), "; panne");
  assert.equal(await text.evaluate(t => t.readOnly), false);
  await page.unroute("**/carte/texte");
  const cookies = await page.context().cookies();
  await page.context().clearCookies();
  await save();
  await page.getByText("Non enregistré").waitFor();
  assert.equal(await text.inputValue(), "; panne");
  await page.context().addCookies(cookies);
  await save();
  await page.getByText("Texte enregistré").waitFor();
  assert.equal(await text.inputValue(), "; panne");
});
