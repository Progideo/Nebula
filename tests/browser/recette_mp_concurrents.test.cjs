'use strict';

const assert = require('node:assert/strict');
const { spawn } = require('node:child_process');
const { delimiter, resolve } = require('node:path');
const { createInterface } = require('node:readline');
const { setTimeout: delay } = require('node:timers/promises');
const { test } = require('node:test');
const { chromium } = require('playwright-core');

const ROOT = resolve(__dirname, '../..');
const ROLES = ['joueur-a', 'joueur-b', 'tiers'];
const PRIOR = '/rapport?tour=3&monde=B0';
const NEXT = '/rapport?tour=4&monde=B0';
const RECEIPT = '/depot?rapport=3&tour=4';
const PRIVATE = /compte-(?:A|B|C|intrus)\b|prorata-plus-forts-restes|chargements_mp_joueurs|chargements_mp_flottes/;

function fixture(t) {
  const child = spawn(process.env.NEBULA_PYTHON || 'python3', ['-u', 'tests/browser/mp_contention_fixture.py'], {
    cwd: ROOT,
    env: { ...process.env, PYTHONDONTWRITEBYTECODE: '1', PYTHONPATH: ['src', 'tests'].join(delimiter) },
    stdio: ['pipe', 'pipe', 'pipe'],
  });
  const output = createInterface({ input: child.stdout });
  const lines = output[Symbol.asyncIterator]();
  let logs = '';
  child.stderr.setEncoding('utf8').on('data', text => { logs = (logs + text).slice(-4096); });
  child.stdin.on('error', error => { logs += `\n${error.message}`; });
  child.on('error', error => { logs += `\n${error.message}`; });
  const finished = new Promise(done => child.once('close', (code, signal) => done({ code, signal })));
  async function stop() {
    if (!child.stdin.writableEnded) child.stdin.end('quitter\n');
    if (await Promise.race([finished, delay(3000, null, { ref: false })]) === null) child.kill('SIGKILL');
    output.close();
    return finished;
  }
  t.after(stop);

  async function line() {
    const next = await Promise.race([lines.next(), delay(8000, null, { ref: false })]);
    assert.ok(next && !next.done, `Sortie du lanceur indisponible\n${logs}`);
    return next.value;
  }

  return {
    async addresses() {
      const urls = [];
      for (const role of ROLES) {
        const [seen, href] = (await line()).split(' ');
        assert.equal(seen, role);
        const url = new URL(href);
        assert.equal(url.protocol, 'http:');
        assert.equal(url.hostname, '127.0.0.1');
        assert.equal(url.pathname, '/rapport');
        urls.push(url);
      }
      assert.equal(new Set(urls.map(url => url.origin)).size, ROLES.length);
      return urls;
    },
    async command(command) {
      child.stdin.write(`${command}\n`);
      assert.equal(await line(), `OK ${command} tour=4`);
    },
    async stop() {
      assert.deepEqual(await stop(), { code: 0, signal: null }, logs);
    },
  };
}

async function player(browser, entry, outside) {
  const context = await browser.newContext({ serviceWorkers: 'block' });
  const local = url => new URL(url).origin === entry.origin;
  context.on('request', request => {
    if (!local(request.url())) outside.add(request.url());
  });
  await context.route('**/*', route => {
    const url = route.request().url();
    if (local(url)) return route.continue();
    outside.add(url);
    return route.abort();
  });
  context.on('page', page => {
    page.setDefaultTimeout(6000);
    page.setDefaultNavigationTimeout(6000);
  });
  return { entry, page: await context.newPage(), context };
}

async function go(role, path, expected = 200, page = role.page) {
  const response = await page.goto(new URL(path, role.entry).href, { waitUntil: 'domcontentloaded' });
  assert.equal(response.status(), expected, path);
  assert.doesNotMatch(await page.content(), PRIVATE);
}

async function submit(page, button, status = 303) {
  const [post, result] = await Promise.all([
    page.waitForResponse(response => response.request().method() === 'POST'),
    page.waitForNavigation({ waitUntil: 'domcontentloaded' }),
    button.click(),
  ]);
  assert.equal(post.status(), status, post.url());
  assert.equal(result.status(), 200, result.url());
  assert.doesNotMatch(await page.content(), PRIVATE);
}

function fleetLine(page, fleet) {
  return page.locator('#fiche li').filter({ hasText: new RegExp(`^${fleet} · `, 'u') });
}

async function checkFiche(role, fleet, cargo, stock, turn) {
  const { page } = role;
  assert.equal(await page.getByRole('heading', { level: 1 }).innerText(), `Rapport du tour 0${turn}`);
  const mp = page.locator('#fiche dt').filter({ hasText: /^Matières premières$/u })
    .locator('xpath=following-sibling::dd[1]');
  assert.equal(await mp.innerText(), String(stock));
  assert.match(await fleetLine(page, fleet).innerText(), new RegExp(` · ${cargo} MP en cargaison(?: · |$)`, 'u'));
}

async function prepare(role, fleet, requested, hiddenFleet, hiddenAmount) {
  await go(role, PRIOR);
  await role.page.getByRole('link', { name: 'Préparer un ordre ici' }).click();
  assert.equal(new URL(role.page.url()).searchParams.get('monde'), 'B0');
  const form = role.page.locator('form.order-form')
    .filter({ has: role.page.locator('input[name="action"][value="charger_mp"]') })
    .filter({ has: role.page.locator(`input[name="sujet"][value="${fleet}"]`) });
  await form.getByLabel('Quantité de MP (facultative)').fill(String(requested));
  await submit(role.page, form.getByRole('button', { name: 'Ajouter au brouillon' }));
  assert.equal(await role.page.getByRole('button', { name: 'Envoyer mes ordres', exact: true }).count(), 0);
  await role.page.getByRole('link', { name: 'Voir tous mes ordres' }).click();
  const orders = role.page.locator('section[aria-labelledby="brouillon"] .order-row');
  assert.equal(await orders.count(), 1);
  const text = await orders.innerText();
  assert.match(text, new RegExp(`flotte ${fleet} · Quantité ${requested}`, 'u'));
  assert.doesNotMatch(text, new RegExp(`${hiddenFleet}|Quantité ${hiddenAmount}`, 'u'));
}

async function deposit(role) {
  await go(role, '/ordres?rapport=3');
  const button = role.page.getByRole('button', { name: 'Envoyer mes ordres', exact: true });
  assert.equal(await button.count(), 1);
  await submit(role.page, button, 200);
  const dialog = role.page.getByRole('dialog', { name: 'Vérifier mes ordres' });
  assert.match(await dialog.innerText(), /1 ordre pour le tour 04/);
  const otherTab = await role.context.newPage();
  await go(role, RECEIPT, 200, otherTab);
  assert.match(await otherTab.locator('#recu').innerText(), /Aucun reçu pour ce tour/);
  await otherTab.close();
  await submit(role.page, dialog.getByRole('button', { name: 'Confirmer l’envoi' }));
  assert.match(await role.page.locator('#recu').innerText(), /Nombre d’ordres\s+1/);
}

async function checkPending(a, b) {
  for (const [role, fleet] of [[a, 'A-charge-1'], [b, 'B-orbite']]) {
    await go(role, NEXT, 404);
    await go(role, '/rapport?monde=B0');
    await checkFiche(role, fleet, 0, 5, 3);
    assert.equal(await role.page.getByRole('heading', { name: 'Résultats de vos ordres' }).count(), 0);
  }
}

test('Chargements concurrents : deux dépôts privés, puis 3 et 2 MP après publication',
  { timeout: 60000 }, async t => {
    const session = fixture(t);
    const addresses = await session.addresses();
    const browser = await chromium.launch({ headless: true });
    t.after(() => browser.close());
    const outside = new Set();
    const [a, b, third] = await Promise.all(addresses.map(entry => player(browser, entry, outside)));

    await go(third, PRIOR, 404);
    await go(third, '/ordres', 404);
    await go(third, RECEIPT, 404);
    await go(b, '/resoudre', 404);
    await checkPending(a, b);

    await prepare(b, 'B-orbite', 6, 'A-charge-1', 4);
    await prepare(a, 'A-charge-1', 4, 'B-orbite', 6);
    // B dépose le premier. Ni ce dépôt ni son reçu ne sont visibles chez A.
    await deposit(b);
    await go(a, RECEIPT);
    assert.match(await a.page.locator('#recu').innerText(), /Aucun reçu pour ce tour/);
    await deposit(a);
    await checkPending(a, b);

    await session.command('resoudre');
    await checkPending(a, b);
    await session.command('reprendre');
    await checkPending(a, b);
    for (const role of [a, b]) {
      await go(role, RECEIPT);
      assert.match(await role.page.locator('#recu').innerText(), /Nombre d’ordres\s+1/);
      assert.equal(await role.page.getByRole('button', { name: 'Confirmer l’envoi' }).count(), 0);
    }

    await session.command('publier');
    for (const [role, fleet, otherFleet, loaded] of [
      [a, 'A-charge-1', 'B-orbite', 2],
      [b, 'B-orbite', 'A-charge-1', 3],
    ]) {
      await go(role, NEXT);
      await checkFiche(role, fleet, loaded, 0, 4);
      // La flotte adverse est observable, mais jamais sa soute ni son ordre.
      assert.equal(await fleetLine(role.page, otherFleet).count(), 1);
      assert.doesNotMatch(await fleetLine(role.page, otherFleet).innerText(), /MP en cargaison/);
      const results = role.page.getByRole('heading', { name: 'Résultats de vos ordres' })
        .locator('xpath=following-sibling::ul[1]/li');
      assert.equal(await results.count(), 1);
      assert.match(await results.innerText(), /phase 13 · appliqué/);
      assert.doesNotMatch(await results.innerText(), new RegExp(otherFleet, 'u'));

      await role.page.getByRole('link', { name: 'Rapport précédent · tour 03', exact: true }).click();
      await role.page.locator('.map svg a').filter({ hasText: /^B0$/ }).click();
      await checkFiche(role, fleet, 0, 5, 3);
      assert.equal(await role.page.getByRole('heading', { name: 'Résultats de vos ordres' }).count(), 0);
    }
    await go(a, NEXT + '&joueur=B', 404);
    await go(third, NEXT, 404);
    await go(third, RECEIPT, 404);

    assert.deepEqual([...outside], [], 'Aucune requête vers un autre rôle ni vers le réseau externe');
    await session.stop();
  });
