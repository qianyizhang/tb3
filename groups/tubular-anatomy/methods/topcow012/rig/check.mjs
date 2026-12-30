import { withBrowser } from '../../../../../presentation/tooling/browser.mts';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { pathToFileURL } from 'node:url';
const output = path.resolve(process.argv[2]);
const url = pathToFileURL(path.join(output, 'index.html')).href;
await withBrowser(async (b) => {
  let p = await b.newPage({ viewport: { width: 1440, height: 1110 } });
  p.setDefaultTimeout(7000);
  let errors = [];
  p.on('request', (r) => {
    if (r.url().startsWith('http')) errors.push(r.url());
  });
  p.on('console', (m) => {
    if (m.type() === 'error') errors.push(m.text().slice(0, 150));
  });
  p.on('pageerror', (e) => errors.push(e.message));
  await p.goto(url);
  await p.locator('#busy').waitFor({ state: 'hidden', timeout: 18000 });
  const tick = () =>
    p.evaluate(() => new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r))));
  const q = (id) => p.locator('#' + id);
  const click = async (id) => {
    await q(id).click();
    await tick();
  };
  const choose = async (id, i) => {
    await q(id).locator('button').nth(i).click();
    await tick();
  };
  const nav = async (t) => {
    await p.locator('[data-go=' + t + ']').click();
    await tick();
  };
  const save = async (n) => {
    await tick();
    await p.screenshot({ path: path.join(output, n + '.png') });
  };
  const dimensions = async () =>
    assert.equal(
      await p.evaluate(() => document.documentElement.scrollWidth > window.innerWidth),
      false,
    );
  const sample = () =>
    p.evaluate(() => ({
      active,
      at,
      focus,
      slot,
      site: site?.n,
      displaced,
      mode,
      orient,
      shift: drift(focus),
      u: currentFrame.u,
      v: currentFrame.v,
      alternate,
      ref: path.m,
      ct: ijk('ct', focus),
      mr: ijk('mr', focus),
      readouts: mods.map((m) => [$(m + 'Value').textContent, $(m + 'Width').textContent]),
      center: mods.map((m) => {
        let c = $(m + 'View');
        return c.getContext('2d').getImageData(c.width / 2 + 2, c.height / 2 + 3, 1, 1).data[0];
      }),
    }));
  const rows = [await sample()];
  assert.equal(rows[0].active, 1);
  assert.equal(rows[0].readouts[0][1], '—');
  assert.equal(rows[0].readouts[1][1], '4.33 mm');
  await save('start');
  await choose('orient', 1);
  await click('mask');
  await save('coronal');
  await choose('orient', 2);
  await choose('orient', 3);
  await save('cross');
  await click('mask');
  for (let i = 0; i < 6; i++) {
    await choose('gradeList', i);
    const s = await sample();
    rows.push(s);
    assert.equal(s.site, i + 1);
    if (i === 4) await save('edge');
    await q('fit').selectOption('ant');
    await tick();
    const other = await sample();
    rows.push(other);
    assert(
      Math.hypot(...s[i === 5 ? 'mr' : 'ct'].map((v, j) => v - other[i === 5 ? 'mr' : 'ct'][j])) <
        0.001,
    );
    await q('fit').selectOption('full');
  }
  await nav('gap');
  const rect = await q('ctline').boundingBox();
  await p.mouse.click(rect.x + rect.width * 0.34, rect.y + rect.height * 0.5);
  await tick();
  let before = await sample();
  assert.notEqual(before.at, rows[0].at);
  rows.push(before);
  await click('pinRef');
  await q('slider').press('ArrowRight');
  await tick();
  assert(await q('pinRead').isVisible());
  await q('fit').selectOption('ant');
  await tick();
  assert(await q('pinRead').isVisible());
  await q('fit').selectOption('full');
  await tick();
  await click('clearRef');
  await click('expand');
  await q('track').scrollIntoViewIfNeeded();
  await save('strips');
  await click('expand');
  for (let i = 1; i >= 0; i--) await choose('sources', i);
  await choose('sources', 2);
  await choose('sources', 0);
  for (let i of [2, 1, 0]) await choose('metrics', i);
  await q('mrView').click({ position: { x: 112, y: 103 } });
  await tick();
  assert.equal((await sample()).displaced, true);
  await click('snap');
  assert.equal((await sample()).displaced, false);
  await click('prevSlice');
  await click('nextSlice');
  await click('snap');
  await click('zoomIn');
  await click('zoomOut');
  await click('reset');
  await q('model').press('ArrowLeft');
  await tick();
  await nav('all');
  await save('whole');
  const clickPoint = async (k) => {
    let pos = await p.evaluate((k) => {
      let st = modelState,
        el = $('model'),
        r = el.getBoundingClientRect();
      for (let i = 0; i < st.id.length; i += 10)
        if (st.id[i] === k) {
          let x = i % st.w,
            y = Math.floor(i / st.w);
          if (
            x > 10 &&
            y > 10 &&
            x < st.w - 10 &&
            y < st.h - 10 &&
            st.id[i + 2] === k &&
            st.id[i + st.w] === k &&
            st.id[i - st.w] === k
          )
            return [r.left + (x * r.width) / st.w, r.top + (y * r.height) / st.h];
        }
    }, k);
    assert(pos);
    await p.mouse.click(...pos);
    await tick();
    assert.equal((await sample()).active, k);
  };
  await clickPoint(7);
  rows.push(await sample());
  await nav('gap');
  let pin = await p.evaluate(() => {
    let h = hotspots.find((h) => h.t.n === 2),
      b = $('model').getBoundingClientRect();
    return [b.left + (h.x * b.width) / modelState.w, b.top + (h.y * b.height) / modelState.h];
  });
  await p.mouse.click(...pin);
  await tick();
  assert.equal((await sample()).site, 2);
  await nav('mra');
  await save('leftva');
  await nav('p1');
  await save('p1');
  for (let j of [0, 1, 2, 5, 6, 7]) {
    await q('pathSelect').selectOption(String(j));
    await tick();
    rows.push(await sample());
  }
  await nav('r');
  assert(!(await q('track').isVisible()));
  assert(await q('orient').locator('button').last().isDisabled());
  assert(await q('snap').isDisabled());
  assert.equal(await q('ctWidth').textContent(), '—');
  await save('unlabeled');
  for (let i = 1; i <= 36; i++) {
    await q('vessels').selectOption(String(i));
    await tick();
    const s = await sample();
    assert(s.focus.every(Number.isFinite));
    assert.equal(s.active, i);
    rows.push(s);
  }
  fs.writeFileSync(path.join(output, 'samples.json'), JSON.stringify(rows));
  await nav('gap');
  await choose('sources', 1);
  await choose('orient', 1);
  await click('mask');
  await save('comparison');
  for (let width of [1280, 1024, 790, 485]) {
    await p.setViewportSize({ width, height: 820 });
    await nav('gap');
    await dimensions();
    if (width === 1280) await save('laptop');
    if (width === 790) await save('narrow');
  }
  await p.getByText('All six sites').click();
  await p.locator('summary').click();
  await dimensions();
  assert.deepEqual(errors, []);
  const link = await p.locator('a[href="start.png"]').first().getAttribute('href');
  assert(fs.statSync(path.join(output, link)).size > 10000);
  const failure = await b.newPage();
  await failure.addInitScript(() => {
    window.DecompressionStream = undefined;
  });
  await failure.goto(url);
  await failure.locator('#fallback a').first().click({ timeout: 6000 });
  assert(failure.url().endsWith('/start.png'));
  await failure.close();
  console.log(
    'PASS',
    rows.length,
    'locations including all 6 sites, 36 vessel slots, 2 fits, all planes, pin / reslice / 3D picking / widths / four sizes',
  );
});
