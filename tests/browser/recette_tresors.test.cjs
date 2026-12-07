'use strict';

const assert = require('node:assert/strict');
const { spawn } = require('node:child_process');
const { delimiter, resolve } = require('node:path');
const { createInterface } = require('node:readline');
const { setTimeout: delay } = require('node:timers/promises');
const { test } = require('node:test');
const { chromium } = require('playwright-core');

const ROOT = resolve(__dirname, '../..');
const ROLES = ['joueur-a', 'joueur-b'];
const CURRENT = '/rapport?monde=N';
const HISTORIC = '/rapport?tour=3&monde=N';
const NEXT = '/rapport?tour=4&monde=N';
const HIDDEN_B = /secret-adverse|secret-neutre|Baguette brillant(?:e)?|Flûte perdu(?:e)?/;
const HIDDEN_A = /secret-neutre|diamant-propre|diamant-fd|Flûte perdu(?:e)?|Petit diamant|Grand diamant/;
const PRIVATE_ACCOUNTS = /compte-[ABC]\b/;

function fixture(t) {
  const child = spawn(process.env.NEBULA_PYTHON || 'python3', ['-u', 'tests/browser/treasure_fixture.py'], {
    cwd: ROOT,
    env: {
      ...process.env, PYTHONDONTWRITEBYTECODE: '1',
      PYTHONPATH: ['src', 'tests'].join(delimiter),
    },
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
        assert.equal(url.hostname, '127.0.0.1');
        assert.equal(url.protocol, 'http:');
        assert.equal(url.pathname, '/rapport');
        urls.push(url);
      }
      assert.notEqual(urls[0].origin, urls[1].origin);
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

async function player(browser, entry, viewport, outside) {
  const context = await browser.newContext({ viewport, serviceWorkers: 'block' });
  const local = url => new URL(url).origin === entry.origin;
  // Écouter aussi les redirections, que le seul routage ne voit pas toutes.
  context.on('request', request => {
    if (!local(request.url())) outside.add(request.url());
  });
  await context.route('**/*', route => {
    const url = route.request().url();
    if (local(url)) return route.continue();
    outside.add(url);
    return route.abort();
  });
  const page = await context.newPage();
  page.setDefaultTimeout(6000);
  page.setDefaultNavigationTimeout(6000);
  return { entry, page, context };
}

function inventory(page) {
  return page.locator('section[aria-labelledby="tresors-publies"]');
}

function ground(page) {
  return inventory(page).getByRole('heading', { name: 'Au sol', exact: true })
    .locator('xpath=following-sibling::ul[1]/li');
}

function aboard(page, fleet) {
  return inventory(page).getByRole('heading', { name: `Flotte ${fleet}`, exact: true })
    .locator('xpath=following-sibling::ul[1]/li');
}

function orderForm(page, action, subject) {
  return page.locator('form.order-form')
    .filter({ has: page.locator(`input[name="action"][value="${action}"]`) })
    .filter({ has: page.locator(`input[name="sujet"][value="${subject}"]`) });
}

async function go(role, path, expected = 200, page = role.page) {
  const response = await page.goto(new URL(path, role.entry).href, { waitUntil: 'domcontentloaded' });
  assert.equal(response.status(), expected, path);
  assert.doesNotMatch(await page.content(), PRIVATE_ACCOUNTS);
}

async function submit(page, button, status = 303) {
  const [post, result] = await Promise.all([
    page.waitForResponse(response => response.request().method() === 'POST'),
    page.waitForNavigation({ waitUntil: 'domcontentloaded' }),
    button.click(),
  ]);
  assert.equal(post.status(), status, post.url());
  assert.equal(result.status(), 200, result.url());
  assert.doesNotMatch(await page.content(), PRIVATE_ACCOUNTS);
}

async function noSend(page) {
  assert.equal(await page.getByRole('button', { name: 'Envoyer mes ordres', exact: true }).count(), 0);
  assert.equal(await page.getByRole('dialog', { name: 'Vérifier mes ordres' }).count(), 0);
  assert.equal(await page.locator('input[name="vue_integrale"]').count(), 0);
}

async function fitsNarrowPage(page) {
  assert.deepEqual(await page.evaluate(() => {
    const width = window.innerWidth;
    return [width, document.documentElement.scrollWidth <= width];
  }), [390, true], 'Page de 390 px sans débordement horizontal');
}

async function fitsViewport(locator) {
  await locator.scrollIntoViewIfNeeded();
  assert.ok(await locator.evaluate(element => {
    const box = element.getBoundingClientRect();
    return box.left >= 0 && box.right <= innerWidth && box.top >= 0 && box.bottom <= innerHeight;
  }), 'Élément atteignable et visible en entier après défilement');
}

test('Trésors privés du monde au reçu puis au rapport du nouveau détenteur', { timeout: 50000 }, async t => {
  const session = fixture(t);
  const [entryA, entryB] = await session.addresses();
  const browser = await chromium.launch({ headless: true });
  t.after(() => browser.close());
  const outside = new Set();
  const a = await player(browser, entryA, { width: 1280, height: 900 }, outside);
  const b = await player(browser, entryB, { width: 390, height: 844 }, outside);
  const page = b.page;

  await go(a, CURRENT);
  assert.doesNotMatch(await a.page.content(), /Statue ancienne|sol-00/);
  assert.doesNotMatch(await a.page.content(), HIDDEN_A);
  const aInitialCargo = (await aboard(a.page, 'FA').allTextContents()).map(label => label.split(' · ')[0]);
  assert.equal(aInitialCargo.length, 1);
  await go(b, '/arbitrage', 404);
  await go(b, '/rapport');
  await page.locator('.map svg a').filter({ hasText: /^N$/ }).click();
  assert.equal(new URL(page.url()).hash, '#fiche');
  assert.equal(new URL(page.url()).searchParams.get('monde'), 'N');
  assert.equal(await page.getByRole('heading', { level: 1 }).innerText(), 'Rapport du tour 03');
  const namesAtStart = await ground(page).allTextContents();
  assert.equal(namesAtStart.length, 12);
  for (const name of [
    'Arche ancienne', 'Coupe', 'Couronne ancienne', 'Croix ancienne', 'Épée ancienne', 'Flûte ancienne',
    'Graine ancienne', 'Machine ancienne', 'Monnaie ancienne', 'Potion ancienne', 'Serpe ancienne', 'Statue ancienne',
  ]) assert.equal(namesAtStart.filter(label => label.startsWith(name)).length, 1, name);
  assert.equal(await aboard(page, 'FB').count(), 1);
  assert.match(await aboard(page, 'FB').innerText(), /Petit diamant/);
  assert.match(await inventory(page).innerText(), /Musée/);
  assert.doesNotMatch(await page.content(), HIDDEN_B);
  await noSend(page);
  await fitsNarrowPage(page);
  const last = ground(page).last().getByRole('link', { name: 'Charger sur une flotte' });
  assert.ok((await last.boundingBox()).y >= 844, 'La dernière pièce n’est pas dans le premier écran');
  await fitsViewport(last);

  await aboard(page, 'FB').getByRole('link', { name: 'Décharger sur le monde' }).click();
  assert.equal(new URL(page.url()).searchParams.get('tresor'), 'diamant-propre');
  assert.equal(await page.locator('select[name="tresor"]').inputValue(), 'diamant-propre');
  const unload = orderForm(page, 'decharger_tresor', 'diamant-propre');
  assert.match(await unload.innerText(), /Petit diamant · depuis la flotte FB/);
  assert.match(await unload.innerText(), /Poids 10/);
  assert.equal(await unload.locator('select[name="cible"]').count(), 0);
  await noSend(page);

  await page.getByRole('link', { name: 'Rapport et carte' }).click();
  await ground(page).filter({ hasText: /^Statue ancienne/ }).getByRole('link', { name: 'Charger sur une flotte' }).click();
  assert.equal(new URL(page.url()).searchParams.get('tresor'), 'sol-00');
  const load = orderForm(page, 'charger_tresor', 'sol-00');
  assert.equal(await load.count(), 1);
  assert.match(await load.innerText(), /Statue ancienne · depuis le sol/);
  assert.match(await load.innerText(), /Même orbite · Poids 12/);
  const targets = load.getByLabel('Flotte destinataire');
  assert.deepEqual(await targets.locator('option').evaluateAll(items => items.map(item => item.value)), ['FA', 'FB']);
  assert.doesNotMatch(await page.content(), HIDDEN_B);
  await noSend(page);
  await fitsNarrowPage(page);
  await targets.selectOption('FA');
  await submit(page, load.getByRole('button', { name: 'Ajouter au brouillon' }));
  assert.equal(new URL(page.url()).searchParams.has('monde'), false);

  // Un second ordre dans une autre orbite garantit que la liste vérifiée est la liste entière.
  await go(b, '/rapport?tour=3&monde=H');
  assert.match(await aboard(page, 'FD').innerText(), /Grand diamant/);
  assert.equal(await aboard(page, 'FB').count(), 0);
  await go(b, '/ordres?rapport=3&monde=H');
  assert.equal(await page.locator('.order-row').count(), 0);
  await noSend(page);
  const move = orderForm(page, 'deplacer', 'FD');
  await move.locator('select[name="cible"]').selectOption('N');
  await submit(page, move.getByRole('button', { name: 'Ajouter au brouillon' }));
  assert.equal(await page.locator('.order-row').count(), 1);
  await noSend(page);
  await page.getByRole('link', { name: 'Voir tous mes ordres' }).click();
  await page.locator('select[name="tresor"]').selectOption('sol-00');
  await page.getByRole('button', { name: 'Choisir ce trésor' }).click();
  assert.equal(new URL(page.url()).searchParams.has('monde'), false);
  assert.equal(await page.locator('form.order-form').filter({
    has: page.locator('input[name="action"][value="charger_tresor"]'),
  }).count(), 1);

  const listing = page.locator('section[aria-labelledby="brouillon"]');
  const grouped = listing.locator('.order-group');
  assert.deepEqual(await grouped.evaluateAll(groups => groups.map(group => group.dataset.monde)), ['H', 'N']);
  assert.equal(await listing.locator('.order-row').count(), 2);
  assert.match(await grouped.last().innerText(), /Charger Statue ancienne sur la flotte FA/);
  const send = page.getByRole('button', { name: 'Envoyer mes ordres', exact: true });
  assert.equal(await send.count(), 1);
  const boxes = await Promise.all([
    load.boundingBox(), listing.boundingBox(), listing.locator('.order-row').last().boundingBox(), send.boundingBox(),
  ]);
  const [creation, list, lastOrder, button] = boxes;
  assert.ok(creation.y + creation.height <= list.y && lastOrder.y + lastOrder.height <= button.y,
    'Ordres en dessous des formulaires, envoi en dessous de la dernière ligne');
  await fitsNarrowPage(page);
  await fitsViewport(send);
  await submit(page, send, 200);
  const dialog = page.getByRole('dialog', { name: 'Vérifier mes ordres' });
  assert.match(await dialog.innerText(), /2 ordres pour le tour 04/);
  assert.match(await dialog.innerText(), /Aucun nouvel envoi pour l’instant/);
  const confirm = dialog.getByRole('button', { name: 'Confirmer l’envoi' });
  await fitsViewport(confirm);
  const receiptBefore = await b.context.newPage();
  await go(b, '/depot', 200, receiptBefore);
  assert.match(await receiptBefore.locator('#recu').innerText(), /Aucun reçu pour ce tour/);
  await receiptBefore.close();
  await submit(page, confirm);
  assert.match(await page.locator('#recu').innerText(), /Nombre d’ordres\s+2/);
  assert.match(await page.locator('#recu').innerText(), /Ce reçu est la référence/);

  await go(b, CURRENT);
  assert.equal(await ground(page).count(), 12);
  assert.match(await inventory(page).innerText(), /Musée/);
  await go(a, NEXT, 404);
  await session.command('resoudre');
  await go(a, NEXT, 404);
  await go(b, NEXT, 404);
  await go(a, CURRENT);
  assert.doesNotMatch(await a.page.content(), /Statue ancienne|sol-00/);
  await go(b, CURRENT);
  assert.equal(await ground(page).count(), 12);
  assert.match(await inventory(page).innerText(), /Musée/);
  assert.equal(await inventory(page).getByRole('link').count(), 0);
  await noSend(page);

  await session.command('publier');
  await go(a, NEXT);
  assert.deepEqual((await aboard(a.page, 'FA').allTextContents()).sort(),
    [...aInitialCargo, 'Statue ancienne'].sort());
  assert.doesNotMatch(await a.page.content(), HIDDEN_A);
  assert.equal(await a.page.getByRole('heading', { name: 'Résultats de vos ordres' }).count(), 0);
  await go(b, NEXT);
  assert.equal(await ground(page).count(), 11);
  assert.doesNotMatch(await inventory(page).innerText(), /Statue ancienne|Musée/);
  assert.match(await aboard(page, 'FB').innerText(), /Petit diamant/);
  assert.doesNotMatch(await page.content(), HIDDEN_B);
  assert.match(await aboard(page, 'FD').innerText(), /Grand diamant/);
  assert.doesNotMatch(await aboard(page, 'FB').innerText(), /Grand diamant/);

  await go(b, HISTORIC);
  assert.deepEqual(await ground(page).allTextContents(), namesAtStart.map(label => label.split(' · ')[0]));
  assert.doesNotMatch(await page.content(), HIDDEN_B);
  assert.match(await inventory(page).innerText(), /Statue ancienne/);
  assert.match(await inventory(page).innerText(), /Musée/);
  assert.equal(await inventory(page).getByRole('link').count(), 0);
  await noSend(page);
  await go(b, '/ordres?rapport=3', 404);

  assert.deepEqual([...outside], []);
  await session.stop();
});
