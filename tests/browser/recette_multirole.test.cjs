'use strict';

const assert = require('node:assert/strict');
const { spawn } = require('node:child_process');
const { mkdtemp, rm, unlink, writeFile } = require('node:fs/promises');
const { tmpdir } = require('node:os');
const { join, resolve } = require('node:path');
const { createInterface } = require('node:readline');
const { setTimeout: delay } = require('node:timers/promises');
const { test } = require('node:test');
const { chromium } = require('playwright-core');

const ROOT = resolve(__dirname, '../..');
const ROLES = ['joueur-a', 'joueur-b', 'admin', 'arbitre'];
const AUBE = 'Aube locale';
const BRAISE = 'Braise locale';
const PRIVATE_PLAN_MARKERS = new WeakMap();

function hasPlanMarker(text, markers) {
  return markers.some(marker => text.includes(marker));
}

function assertNoPlanMarker(text, markers) {
  assert.ok(!hasPlanMarker(text, markers), 'La graine et le chemin du plan restent privés');
}

function fixture(testCase, profile, plan) {
  const args = ['-u', 'examples/recette_multirole.py'];
  if (profile) args.push('--profil', profile);
  if (plan) args.push('--plan-tresors', plan.path);
  const markers = plan?.markers || [];
  const child = spawn(process.env.NEBULA_PYTHON || 'python3', args, {
    cwd: ROOT,
    env: { ...process.env, PYTHONPATH: 'src' },
    stdio: ['pipe', 'pipe', 'pipe'],
  });
  const output = createInterface({ input: child.stdout });
  const lines = output[Symbol.asyncIterator]();
  let logs = '';
  child.stderr.setEncoding('utf8').on('data', chunk => { logs = (logs + chunk).slice(-4096); });
  child.on('error', error => { logs += `\n${error.message}`; });
  child.stdin.on('error', error => { logs += `\n${error.message}`; });
  const finished = new Promise(done => child.once('close', (code, signal) => done({ code, signal })));
  async function stop() {
    if (!child.stdin.writableEnded) child.stdin.end('quitter\n');
    if (await Promise.race([finished, delay(3000, null, { ref: false })]) === null) child.kill('SIGKILL');
    output.close();
    const result = await finished;
    assertNoPlanMarker(logs, markers);
    return result;
  }
  testCase.after(stop);

  async function line() {
    const result = await Promise.race([lines.next(), delay(8000, null, { ref: false })]);
    assertNoPlanMarker(logs, markers);
    assert.ok(result && !result.done, `Sortie du lanceur indisponible\n${logs}`);
    assertNoPlanMarker(result.value, markers);
    return result.value;
  }

  return {
    async addresses() {
      const urls = {};
      for (const role of ROLES) {
        const [actualRole, href] = (await line()).split(' ');
        assert.equal(actualRole, role);
        const url = new URL(href);
        assert.equal(url.hostname, '127.0.0.1');
        assert.equal(url.protocol, 'http:');
        assert.equal(url.pathname, role.startsWith('joueur-') ? '/inscription' : '/preparation');
        urls[role] = url;
      }
      assert.equal(new Set(Object.values(urls).map(url => url.origin)).size, ROLES.length);
      assert.match(await line(), /^Commandes locales /);
      return urls;
    },
    async command(command, reply) {
      child.stdin.write(`${command}\n`);
      assert.equal(await line(), reply);
    },
    async stop() {
      assert.deepEqual(await stop(), { code: 0, signal: null }, logs);
    },
  };
}

async function assertNoPrivateAccount(page) {
  const html = await page.content();
  assert.doesNotMatch(html, /recette-compte-/);
  assertNoPlanMarker(html, PRIVATE_PLAN_MARKERS.get(page) || []);
}

async function go(role, path, expected = 200) {
  const response = await role.page.goto(new URL(path, role.entry).href);
  assert.equal(response.status(), expected, `${role.name} ${path}`);
  await assertNoPrivateAccount(role.page);
}

async function submit(page, button, status = 303) {
  // Les formulaires graphiques redirigent parfois vers la même URL.
  const [post, result] = await Promise.all([
    page.waitForResponse(response => response.request().method() === 'POST'),
    page.waitForNavigation({ waitUntil: 'domcontentloaded' }),
    button.click(),
  ]);
  assert.equal(post.status(), status, post.url());
  assert.equal(result.status(), 200, result.url());
  await assertNoPrivateAccount(page);
}

async function enroll(role, name, job) {
  await go(role, role.entry.pathname);
  const page = role.page;
  assert.equal(await page.getByRole('group', { name: /^Préférence [123]$/ }).count(), 3);
  for (let rank = 1; rank <= 3; rank++) {
    const choice = page.getByRole('group', { name: `Préférence ${rank}`, exact: true });
    await choice.getByLabel('Classe').selectOption(job);
    await choice.getByLabel('Pseudonyme').fill(`${name} ${rank}`);
    await choice.getByLabel('Tour final souhaité').fill('2');
  }
  await submit(page, page.getByRole('button', { name: 'Enregistrer mes préférences' }));
  assert.match(await page.getByRole('status').innerText(), /Dernier enregistrement/);
  assert.equal(await page.locator('input[name="pseudonyme1"]').inputValue(), `${name} 1`);
}

async function prepare(admin, referee) {
  await go(admin, '/preparation');
  const app = admin.page;
  for (const [key, value] of Object.entries({
    largeur: 10, hauteur: 1, mondes: 10, departs: 2, trous: 0, densite: 0, graine: 1229,
  })) await app.locator(`input[name="${key}"]`).fill(String(value));
  await submit(app, app.getByRole('button', { name: 'Générer la carte' }));
  await submit(app, app.getByRole('button', { name: 'Vérifier la carte' }));
  assert.match(await app.locator('main').innerText(), /Carte vérifiée/);
  assert.equal(await app.getByRole('button', { name: 'Valider les affectations' }).count(), 0);

  await go(referee, '/preparation');
  const page = referee.page;
  assert.equal(await page.getByRole('button', { name: 'Recréer la carte' }).count(), 0);
  const starts = await page.locator('select[name="depart1"] option:not([value=""])').evaluateAll(
    options => options.map(item => item.value),
  );
  assert.equal(starts.length, 2);
  for (const rank of [1, 2]) {
    await page.locator(`select[name="choix${rank}"]`).selectOption('1');
    await page.locator(`select[name="depart${rank}"]`).selectOption(starts[rank - 1]);
  }
  await submit(page, page.getByRole('button', { name: 'Valider les affectations' }));
  await submit(page, page.getByRole('button', { name: 'Geler la configuration' }));
  assert.match(await page.locator('main').innerText(), /Configuration gelée/);
  return starts[0];
}

async function checkMap(page, home) {
  const zone = page.getByRole('region', { name: 'Zone de carte' });
  const detail = page.getByRole('complementary', { name: 'Fiche latérale' });
  const svg = zone.getByRole('group', { name: 'Carte des mondes connus' });
  const geometry = await svg.evaluate(map => {
    const links = [...map.querySelectorAll('a')];
    const lines = [...map.querySelectorAll('line')];
    const boxes = links.map(link => link.querySelector('rect').getBBox());
    const epsilon = 0.15;
    const onBorder = (x, y) => boxes.some(box => {
      const right = box.x + box.width;
      const bottom = box.y + box.height;
      return ((Math.abs(x - box.x) <= epsilon || Math.abs(x - right) <= epsilon) && y >= box.y && y <= bottom)
        || ((Math.abs(y - box.y) <= epsilon || Math.abs(y - bottom) <= epsilon) && x >= box.x && x <= right);
    });
    return {
      worlds: links.length,
      edges: lines.length,
      labels: [...map.querySelectorAll('text')].length,
      contained: links.every((link, index) => {
        const box = boxes[index];
        const label = link.querySelector('text').getBBox();
        return box.width === box.height && label.x >= box.x && label.y >= box.y
          && label.x + label.width <= box.x + box.width && label.y + label.height <= box.y + box.height;
      }),
      joined: lines.every(line => getComputedStyle(line).stroke !== 'none'
        && onBorder(line.x1.baseVal.value, line.y1.baseVal.value)
        && onBorder(line.x2.baseVal.value, line.y2.baseVal.value)),
    };
  });
  assert.ok(geometry.worlds >= 2 && geometry.edges >= 1, JSON.stringify(geometry));
  assert.equal(geometry.labels, geometry.worlds);
  assert.ok(geometry.contained && geometry.joined, JSON.stringify(geometry));
  const wide = await zone.boundingBox();
  assert.ok((await detail.boundingBox()).x > wide.x + wide.width, 'Fiche à droite de la carte');

  await page.setViewportSize({ width: 390, height: 844 });
  const narrow = await zone.boundingBox();
  assert.ok((await detail.boundingBox()).y >= narrow.y + narrow.height, 'Fiche sous la carte');
  assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth),
    'Pas de débordement horizontal global');

  const worldLink = svg.locator('a').filter({ hasText: new RegExp(`^${home}$`) });
  assert.equal(await worldLink.count(), 1);
  const maxTabs = await page.locator('a[href], [tabindex], button').count() + 4;
  for (let i = 0; i < maxTabs; i++) {
    await page.keyboard.press('Tab');
    if (await worldLink.evaluate(link => link === document.activeElement)) break;
  }
  assert.ok(await worldLink.evaluate(link => link === document.activeElement && link.matches(':focus-visible')),
    'La case est atteignable au clavier');
  await Promise.all([
    page.waitForURL(url => url.pathname === '/rapport' && url.searchParams.get('tour') === '0'
      && url.searchParams.get('monde') === home && url.hash === '#fiche'),
    page.keyboard.press('Enter'),
  ]);
  assert.equal(await detail.getByRole('heading', { level: 2 }).innerText(), `Monde ${home}`);
  assert.equal(await worldLink.getAttribute('aria-current'), 'true');
}

async function prepareDraft(session, a, b, home) {
  const { page } = a;
  await page.getByRole('link', { name: 'Préparer un ordre ici' }).click();
  assert.equal(await page.getByRole('heading', { level: 1 }).innerText(), 'Ordres du tour 01');
  assert.equal(new URL(page.url()).searchParams.get('monde'), home);
  const order = page.getByRole('group', { name: 'Émigrer des non-convertis', exact: true });
  await order.getByLabel('Population', { exact: true }).fill('1');
  await submit(page, order.getByRole('button', { name: 'Ajouter au brouillon' }));
  assert.equal(await page.locator('.order-group').count(), 1);
  assert.equal(await page.locator('.order-group').getAttribute('data-monde'), home);
  assert.match(await page.locator('.order-row').innerText(), /Émigrer/);
  const send = page.getByRole('button', { name: 'Envoyer mes ordres' });
  assert.equal(await page.getByRole('button', { name: /aperçu/i }).count(), 0);
  assert.ok(await send.evaluate(button => document.querySelector('.order-row').compareDocumentPosition(button)
    & Node.DOCUMENT_POSITION_FOLLOWING));
  await submit(page, send, 200);
  const dialog = page.getByRole('dialog', { name: 'Vérifier mes ordres' });
  assert.match(await dialog.innerText(), /Flotte .+ sans ordre/);
  assert.match(await dialog.innerText(), /Aucun nouvel envoi pour l’instant/);
  await Promise.all([page.waitForNavigation(), dialog.getByRole('button', { name: 'Annuler' }).click()]);
  assert.equal(await page.getByRole('dialog').count(), 0);
  assert.match(await page.locator('.order-row').innerText(), /Émigrer/);
  await page.getByRole('link', { name: 'Dépôt et reçu' }).click();
  assert.match(await page.locator('#recu').innerText(), /Aucun reçu pour ce tour/);
  await session.command('reprendre', 'OK reprendre tour=1');
  assert.equal((await page.reload()).status(), 200);
  assert.match(await page.locator('#recu').innerText(), /Aucun reçu pour ce tour/);
  await go(b, '/ordres');
  assert.equal(await b.page.locator('.order-row').count(), 0);
  await page.getByRole('link', { name: 'Brouillon', exact: true }).click();
  assert.equal(await page.locator('.order-group').getAttribute('data-monde'), home);
  assert.match(await page.locator('.order-row').innerText(), /Émigrer/);
  assert.equal(await page.locator('.order-row').count(), 1);
  await submit(page, page.getByRole('button', { name: 'Enlever' }));
  assert.match(await page.locator('main').innerText(), /Aucun ordre préparé/);
}

async function prepareProbe(session, a, b, home) {
  const path = `/ordres?monde=${encodeURIComponent(home)}`;
  await go(a, path);
  const probe = a.page.getByRole('group', { name: 'Sonder un monde avec un VI', exact: true });
  assert.match(await probe.innerText(), /Phase 2 · Consomme un VI/);
  const target = probe.getByLabel('Monde à sonder');
  const candidates = await target.locator('option').evaluateAll(options => options.map(option => option.value));
  assert.ok(candidates.length >= 1 && candidates.every(candidate => candidate && candidate !== home));
  assert.equal(await probe.locator('input[name="quantite"]').count(), 0);
  await target.selectOption(candidates[0]);
  await submit(a.page, probe.getByRole('button', { name: 'Ajouter au brouillon' }));
  assert.equal(await a.page.locator('.order-group').getAttribute('data-monde'), home);
  await session.command('reprendre', 'OK reprendre tour=1');
  await go(b, '/ordres');
  assert.equal(await b.page.locator('.order-row').count(), 0);
  await go(a, path);
  assert.match(await a.page.locator('.order-row').innerText(), /avec un VI/);
}

async function playTurn(session, a, b, admin, referee, number, hasProbe = false, hasUnload = false) {
  const depositor = hasUnload ? b : a;
  const absent = hasUnload ? a : b;
  const hasOrder = hasProbe || hasUnload;
  const suffix = String(number).padStart(2, '0');
  const arbitration = `/arbitrage?tour=${number}`;
  await go(a, arbitration, 404);
  await go(b, arbitration, 404);
  await go(admin, arbitration, 404);
  await go(a, '/archive', 404);
  await go(depositor, '/depot');
  assert.match(await depositor.page.locator('#recu').innerText(), /Aucun reçu pour ce tour/);
  const draftLink = hasUnload ? 'Voir mon brouillon complet' : 'Vérifier et envoyer mes ordres';
  await depositor.page.getByRole('link', { name: draftLink }).click();
  await submit(depositor.page, depositor.page.getByRole('button', { name: 'Envoyer mes ordres' }), 200);
  const dialog = depositor.page.getByRole('dialog', { name: 'Vérifier mes ordres' });
  const checkbox = dialog.getByRole('checkbox', { name: /Je confirme que je dépose zéro ordre/ });
  const confirm = dialog.getByRole('button', { name: 'Confirmer l’envoi' });
  if (hasOrder) {
    assert.equal(await checkbox.count(), 0);
  } else {
    await confirm.click();
    assert.ok(await checkbox.evaluate(field => field.validity.valueMissing && field === document.activeElement));
    assert.match(await dialog.innerText(), /Aucun nouvel envoi pour l’instant/);
    await checkbox.check();
  }
  if (hasUnload) {
    assert.match(await dialog.innerText(), /1 ordre pour le tour 01/);
    assert.match(await dialog.innerText(), /Aucun nouvel envoi pour l’instant/);
    const receiptTab = await depositor.page.context().newPage();
    await go({ ...depositor, page: receiptTab }, '/depot');
    assert.match(await receiptTab.locator('#recu').innerText(), /Aucun reçu pour ce tour/);
    await receiptTab.close();
  }
  await submit(depositor.page, confirm);
  assert.match(await depositor.page.locator('#recu').innerText(),
    hasOrder ? /Nombre d’ordres\s+1/ : /Nombre d’ordres\s+0/);
  await go(absent, '/depot');
  assert.match(await absent.page.locator('#recu').innerText(), /Aucun reçu pour ce tour/);

  await session.command('clore', `OK clore lot_gele=${number}`);
  await session.command('publier', 'OK publier attente_accord');
  await go(referee, arbitration);
  const page = referee.page;
  const rows = page.getByRole('row');
  const submitted = hasUnload ? BRAISE : AUBE;
  const missing = hasUnload ? AUBE : BRAISE;
  assert.match(await rows.filter({ hasText: `${submitted} 1` }).innerText(),
    hasOrder ? /1 ordre.*Accepté/s : /Vide explicite/);
  assert.match(await rows.filter({ hasText: `${missing} 1` }).innerText(), /\bONR\b/);
  const steps = await page.locator('.milestones strong').allTextContents();
  assert.deepEqual(steps, ['Dépôts', 'Gel', 'Résolution', 'Publication']);
  await page.getByLabel('Motif de la décision · journal privé').fill('Recette navigateur fictive');
  await submit(page, page.getByRole('button', { name: 'Autoriser la résolution' }));
  assert.match(await page.locator('#resolution').innerText(), /Accord enregistré · résultat en attente/);
  assert.deepEqual(await page.locator('.milestones strong').allTextContents(), steps);
  assert.equal(await page.getByRole('button', { name: 'Autoriser la résolution' }).count(), 0);
  await go(a, `/rapport?tour=${number}`, 404);
  await go(b, `/rapport?tour=${number}`, 404);
  await go(a, '/rapport');
  assert.equal(await a.page.getByRole('heading', { level: 1 }).innerText(),
    `Rapport du tour ${String(number - 1).padStart(2, '0')}`);
  await session.command('publier', 'OK publier publie');
  await session.command('publier', 'OK publier publie');
  for (const role of [a, b]) {
    await go(role, '/rapport');
    assert.equal(await role.page.getByRole('heading', { level: 1 }).innerText(), `Rapport du tour ${suffix}`);
    const report = await role.page.locator('main').innerText();
    assert.doesNotMatch(report, /ONR|Recette navigateur fictive/);
    if (hasProbe && role === a) assert.match(report, /phase 2 · appliqué/);
    else if (hasUnload && role === b) assert.match(report, /phase 10 · appliqué/);
    else assert.doesNotMatch(report, /Résultats de vos ordres/);
  }
}

async function localPlayers(t, address, markers = []) {
  const browser = await chromium.launch({ headless: true });
  t.after(() => browser.close());
  const outsideRequests = new Set();
  const consoleLeaks = new Set();
  const players = await Promise.all(ROLES.map(async name => {
    const entry = address[name];
    const context = await browser.newContext({ viewport: { width: 1280, height: 900 }, serviceWorkers: 'block' });
    const outside = url => new URL(url).origin !== entry.origin;
    // Le routage seul n'observe pas tous les sauts d'une redirection.
    context.on('request', request => {
      const url = request.url();
      if (outside(url)) outsideRequests.add(url);
    });
    await context.route('**/*', async route => {
      const url = route.request().url();
      if (!outside(url)) return route.continue();
      outsideRequests.add(url);
      return route.abort();
    });
    context.on('page', page => {
      PRIVATE_PLAN_MARKERS.set(page, markers);
      page.on('console', message => {
        if (hasPlanMarker(message.text(), markers)) consoleLeaks.add(name);
      });
      page.setDefaultTimeout(7000);
      page.setDefaultNavigationTimeout(7000);
    });
    const page = await context.newPage();
    return { name, page, entry };
  }));
  return {
    players,
    assertPrivateNetwork() {
      assert.deepEqual([...outsideRequests], [], 'Aucune requête de page vers un autre rôle ou un service externe');
      assert.equal(consoleLeaks.size, 0, 'Aucune donnée du plan dans la console des pages');
    },
  };
}

async function playRecipe(t, profile) {
  const session = fixture(t, profile);
  const local = await localPlayers(t, await session.addresses());
  const [a, b, admin, referee] = local.players;

  await session.command('etat', 'OK etat tour=0');
  await enroll(a, AUBE, profile ? 'marchand' : 'empereur');
  await enroll(b, BRAISE, 'antiquaire');
  await go(a, '/inscription');
  assert.doesNotMatch(await a.page.content(), new RegExp(BRAISE));
  assert.doesNotMatch(await b.page.content(), new RegExp(AUBE));
  await go(a, '/preparation', 404);
  await go(b, '/lancer', 404);
  const home = await prepare(admin, referee);
  await go(a, '/rapport', 404);
  await session.command('lancer', 'OK lancer tour=1');

  await go(a, '/rapport');
  await checkMap(a.page, home);
  await go(a, `/ordres?monde=${encodeURIComponent(home)}`);
  assert.equal(await a.page.getByRole('group', { name: 'Nommer le monde', exact: true }).count(),
    profile ? 1 : 0);
  const hasProbe = profile === 'v7';
  assert.equal(await a.page.getByRole('group', { name: 'Sonder un monde avec un VI', exact: true }).count(),
    hasProbe ? 1 : 0);
  await go(a, `/rapport?tour=0&monde=${encodeURIComponent(home)}#fiche`);
  await prepareDraft(session, a, b, home);
  if (hasProbe) await prepareProbe(session, a, b, home);
  await playTurn(session, a, b, admin, referee, 1, hasProbe);
  await session.command('suivant', 'OK suivant tour=2');
  await playTurn(session, a, b, admin, referee, 2);

  for (const [role, own, other] of [[a, AUBE, BRAISE], [b, BRAISE, AUBE]]) {
    await go(role, '/archive');
    assert.equal(await role.page.getByRole('heading', { level: 1 }).innerText(), 'Partie terminée');
    const text = await role.page.locator('main').innerText();
    assert.match(text, new RegExp(`${own} 1`));
    assert.doesNotMatch(text, new RegExp(other));
    await role.page.getByRole('link', { name: 'Tour 01', exact: true }).click();
    assert.equal(await role.page.getByRole('heading', { level: 1 }).innerText(), 'Rapport du tour 01');
    assert.equal(await role.page.getByRole('link', { name: 'Ordres', exact: true }).count(), 0);
    await go(role, '/ordres', 404);
    await go(role, '/depot', 404);
  }
  await go(referee, '/archive', 404);
  await go(admin, '/archive', 404);
  local.assertPrivateNetwork();
  await session.stop();
}

test('Chromium, profil par défaut : quatre rôles, deux tours et archives privées',
  { timeout: 120_000 }, t => playRecipe(t));
test('Chromium, pilote v6 : marchand, deux tours et archives privées',
  { timeout: 120_000 }, t => playRecipe(t, 'v6'));
test('Chromium, pilote v7 : sondage VI, résultat privé et archives',
  { timeout: 120_000 }, t => playRecipe(t, 'v7'));

const TREASURE_PLAN = {
  version: 'placement-tresors/1',
  graine: 'b1'.repeat(32),
  catalogue: [
    { type: 'ordinaire', id: 'statue-test', nom: 'statue', adjectif: 'ancien' },
    { type: 'special', id: 'diamant-test', special: 'petit_diamant' },
    { type: 'ordinaire', id: 'piece-0', nom: 'couronne', adjectif: 'adjectif-0' },
    { type: 'ordinaire', id: 'piece-1', nom: 'couronne', adjectif: 'adjectif-1' },
    { type: 'ordinaire', id: 'neutre-10', nom: 'anneau', adjectif: 'adjectif-10' },
  ],
};
const NEUTRAL_TREASURES = /statue-test|diamant-test|neutre-10|Statue ancienne|Petit diamant|Anneau adjectif-10/;
const A_TREASURE = /piece-1|Couronne adjectif-1/;
const B_TREASURE = /piece-0|Couronne adjectif-0/;

function worldTreasures(page) {
  return page.locator('section[aria-labelledby="tresors-publies"]');
}

async function treasureReportFiche(role, path) {
  await go(role, path);
  const content = await role.page.content();
  assert.doesNotMatch(content, NEUTRAL_TREASURES);
  assert.equal(await role.page.getByRole('button', { name: 'Envoyer mes ordres' }).count(), 0);
  return content;
}

function treasureRecipe(profile) {
  return async t => {
    const planFolder = await mkdtemp(join(tmpdir(), 'nebula-plan-chromium-'));
    t.after(() => rm(planFolder, { recursive: true, force: true }));
    const filename = 'catalogue-fictif-exclusivement-local.json';
    const path = join(planFolder, filename);
    const markers = [filename, path, TREASURE_PLAN.graine];
    await writeFile(path, JSON.stringify(TREASURE_PLAN), { encoding: 'utf8', flag: 'wx', mode: 0o600 });
    const session = fixture(t, profile, { path, markers });
    const addresses = await session.addresses();
    await unlink(path); // Le lanceur a lu le plan, aucune réouverture ne doit désormais réussir.
    const local = await localPlayers(t, addresses, markers);
    const [a, b, admin, referee] = local.players;

    await session.command('etat', 'OK etat tour=0');
    await session.command('lancer', 'REFUS lancer preparation_non_gelee');
    for (const role of local.players) await go(role, '/plan-tresors', 404);
    await enroll(a, AUBE, 'empereur');
    await enroll(b, BRAISE, 'antiquaire');
    assert.equal(await prepare(admin, referee), '10');
    await go(a, '/rapport', 404);
    await go(referee, '/lancer', 404);
    await session.command('lancer', 'OK lancer tour=1');
    await session.command('lancer', 'REFUS lancer partie_deja_initialisee');

    const homeA = '/rapport?tour=0&monde=10';
    const homeB = '/rapport?tour=0&monde=9';
    const reportA = await treasureReportFiche(a, homeA);
    const reportB = await treasureReportFiche(b, homeB);
    assert.doesNotMatch(reportA, B_TREASURE);
    assert.doesNotMatch(reportB, A_TREASURE);
    const aStock = worldTreasures(a.page);
    const bStock = worldTreasures(b.page);
    assert.equal(await aStock.locator('h4 + ul > li').count(), 1);
    assert.match(await aStock.locator('h4 + ul > li').innerText(), /^Couronne adjectif-1\b/);
    assert.match(await aStock.innerText(), /Aucun de vos trésors à bord/);
    assert.match(await bStock.innerText(), /Aucun de vos trésors au sol/);
    const onBoard = bStock.getByRole('heading', { name: 'Flotte 9-1', exact: true }).locator('xpath=following-sibling::ul[1]/li');
    assert.equal(await onBoard.count(), 1);
    assert.match(await onBoard.innerText(), /^Couronne adjectif-0\b/);

    // La pièce neutre « anneau » est au monde 5, voisin affiché et accessible à B.
    await treasureReportFiche(b, '/rapport?tour=0&monde=5');
    assert.equal(await b.page.locator('#fiche h2').textContent(), 'Monde 5');
    assert.equal(await worldTreasures(b.page).locator('li').count(), 0);

    await go(b, homeB);
    await onBoard.getByRole('link', { name: 'Décharger sur le monde' }).click();
    assert.equal(new URL(b.page.url()).searchParams.get('tresor'), 'piece-0');
    const unload = b.page.locator('form.order-form')
      .filter({ has: b.page.locator('input[name="action"][value="decharger_tresor"]') })
      .filter({ has: b.page.locator('input[name="sujet"][value="piece-0"]') });
    assert.match(await unload.innerText(), /Couronne adjectif-0 · depuis la flotte 9-1/);
    assert.equal(await b.page.getByRole('button', { name: 'Envoyer mes ordres' }).count(), 0);
    await submit(b.page, unload.getByRole('button', { name: 'Ajouter au brouillon' }));
    const draftRows = b.page.locator('section[aria-labelledby="brouillon"] .order-row');
    assert.equal(await draftRows.count(), 1);
    const draft = await draftRows.innerText();
    assert.match(draft, /Décharger Couronne adjectif-0 sur le monde 9/);
    await go(b, '/depot');
    assert.match(await b.page.locator('#recu').innerText(), /Aucun reçu pour ce tour/);
    await session.command('reprendre', 'OK reprendre tour=1');
    assert.equal(await treasureReportFiche(a, homeA), reportA);
    assert.equal(await treasureReportFiche(b, homeB), reportB);
    await go(a, '/ordres');
    assert.equal(await a.page.locator('.order-row').count(), 0);
    await go(b, '/ordres');
    const recoveredOrders = await b.page.content();
    assert.doesNotMatch(recoveredOrders, NEUTRAL_TREASURES);
    assert.doesNotMatch(recoveredOrders, A_TREASURE);
    assert.equal(await draftRows.innerText(), draft);
    assert.equal(await b.page.getByRole('button', { name: 'Envoyer mes ordres' }).count(), 1);

    await playTurn(session, a, b, admin, referee, 1, false, true);
    assert.doesNotMatch(await treasureReportFiche(a, '/rapport?tour=1&monde=10'), B_TREASURE);
    await treasureReportFiche(b, '/rapport?tour=1&monde=9');
    assert.equal(await bStock.locator('h4 + ul > li').count(), 1);
    assert.match(await bStock.locator('h4 + ul > li').innerText(), /^Couronne adjectif-0\b/);
    assert.match(await bStock.innerText(), /Aucun de vos trésors à bord/);
    await treasureReportFiche(b, homeB);
    assert.match(await onBoard.innerText(), /^Couronne adjectif-0\b/);
    assert.equal(await bStock.getByRole('link', { name: /Décharger|Charger/ }).count(), 0);
    local.assertPrivateNetwork();
    await session.stop();
  };
}

test('Chromium, plan de trésors : gel, lancement et reprise des inventaires privés',
  { timeout: 120_000 }, treasureRecipe('tresors'));
test('Chromium, profil trésors et trous noirs : lancement avec plan privé et premier dépôt',
  { timeout: 120_000 }, treasureRecipe('tresors-trou-noir'));
