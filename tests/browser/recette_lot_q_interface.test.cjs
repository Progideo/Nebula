'use strict';

// Lot Q, bloc F (Q41, NBL-D263) : le brouillon et le rappel avant envoi signalent les ordres qu'un budget du
// poids 1 réduit peut refuser ; le dépôt reste celui de `GameTurns.submit`.

const assert = require('node:assert/strict');
const { spawn } = require('node:child_process');
const { delimiter, resolve } = require('node:path');
const { createInterface } = require('node:readline');
const { setTimeout: delay } = require('node:timers/promises');
const { test } = require('node:test');
const { chromium } = require('playwright-core');

const ROOT = resolve(__dirname, '../..');
const ROLES = ['joueur-e', 'intrus'];
const NOTICE = 'Monde N : au pire 6 UP à la phase 1 pour 7 UP demandées (budget publié : 10 UP).';

function fixture(t) {
  const child = spawn(process.env.NEBULA_PYTHON || 'python3', ['-u', 'tests/browser/lot_q_interface_fixture.py'], {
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
  return {
    async addresses() {
      const urls = [];
      for (const role of ROLES) {
        const next = await Promise.race([lines.next(), delay(8000, null, { ref: false })]);
        assert.ok(next && !next.done, `Sortie du lanceur indisponible\n${logs}`);
        const [seen, href] = next.value.split(' ');
        assert.equal(seen, role);
        urls.push(new URL(href));
      }
      return urls;
    },
    async stop() {
      assert.deepEqual(await stop(), { code: 0, signal: null }, logs);
    },
  };
}

async function submit(page, button, status = 303) {
  const [post, result] = await Promise.all([
    page.waitForResponse(response => response.request().method() === 'POST'),
    page.waitForNavigation({ waitUntil: 'domcontentloaded' }),
    button.click(),
  ]);
  assert.equal(post.status(), status, post.url());
  assert.equal(result.status(), 200, result.url());
}

function orderForm(page, action) {
  return page.locator('form.order-form')
    .filter({ has: page.locator(`input[name="action"][value="${action}"]`) });
}

test('Q41 : refus possible au poids 1 signalé dans le brouillon et avant l’envoi', { timeout: 60000 }, async t => {
  const session = fixture(t);
  const [entry, intruder] = await session.addresses();
  const browser = await chromium.launch({ headless: true });
  t.after(() => browser.close());
  const context = await browser.newContext({ serviceWorkers: 'block' });
  const outside = new Set();
  await context.route('**/*', route => {
    const url = route.request().url();
    if (new URL(url).origin === entry.origin) return route.continue();
    outside.add(url);
    return route.abort();
  });
  const page = await context.newPage();
  page.setDefaultTimeout(6000);

  const other = await browser.newContext({ serviceWorkers: 'block' });
  const denied = await (await other.newPage()).goto(new URL('/ordres', intruder).href);
  assert.equal(denied.status(), 404, 'Un compte hors partie n’a pas de brouillon');
  await other.close();

  await page.goto(new URL('/ordres?rapport=3&monde=N', entry).href, { waitUntil: 'domcontentloaded' });
  for (const [action, amount] of [['rechercher_dep', 5], ['construire_vi', 2]]) {
    const form = orderForm(page, action);
    await form.locator('input[name="quantite"]').fill(String(amount));
    await submit(page, form.getByRole('button', { name: 'Ajouter au brouillon' }));
  }
  const rows = page.locator('section[aria-labelledby="brouillon"] .order-row');
  assert.equal(await rows.count(), 2);
  assert.doesNotMatch(await rows.nth(0).innerText(), /Refus possible/);
  const exposed = await rows.nth(1).innerText();
  assert.match(exposed, /Construire des VI sur N/);
  assert.match(exposed, /Refus possible à la phase 1/);
  assert.ok(exposed.includes(NOTICE), exposed);

  await submit(page, page.getByRole('button', { name: 'Envoyer mes ordres', exact: true }), 200);
  const dialog = page.getByRole('dialog', { name: 'Vérifier mes ordres' });
  const reminder = await dialog.innerText();
  assert.match(reminder, /2 ordres pour le tour 04/);
  assert.ok(reminder.includes(NOTICE), reminder);
  await submit(page, dialog.getByRole('button', { name: 'Confirmer l’envoi' }));
  assert.match(await page.locator('#recu').innerText(), /Nombre d’ordres\s+2/);

  assert.deepEqual([...outside], [], 'Aucune requête vers le réseau externe');
  await context.close();
  await session.stop();
});
