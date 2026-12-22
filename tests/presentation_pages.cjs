/* Browser checks against a hosted GitHub Pages build (--profile pages). */
const assert = require('node:assert/strict');
const fs = require('node:fs/promises');
const path = require('node:path');
const { serveDirectory, withBrowser } = require('../presentation/tooling/browser.mts');

const root = path.resolve(process.argv[2] || '.artifacts/presentation-check/pages');

async function verifyLoadedImages(page, label) {
  const broken = await page.evaluate(async () => {
    const imgs = [...document.querySelectorAll('img')].filter((img) => {
      const style = getComputedStyle(img);
      return style.display !== 'none' && style.visibility !== 'hidden' && img.offsetParent !== null;
    });
    for (const img of imgs) {
      if (img.loading === 'lazy') img.loading = 'eager';
    }
    await Promise.all(
      imgs.map((img) =>
        img.complete
          ? Promise.resolve()
          : new Promise((resolve) => {
              const timer = setTimeout(resolve, 10000);
              const done = () => {
                clearTimeout(timer);
                resolve();
              };
              img.addEventListener('load', done, { once: true });
              img.addEventListener('error', done, { once: true });
            }),
      ),
    );
    return imgs
      .filter((img) => !img.complete || img.naturalWidth === 0)
      .map((img) => img.getAttribute('src') || img.alt);
  });
  assert.deepEqual(broken, [], `${label}: broken images`);
}

withBrowser(async (browser) => {
  const server = await serveDirectory(root);
  const base = server.url;
  const context = await browser.newContext({ viewport: { width: 1280, height: 900 } });
  const errors = [];
  const httpErrors = [];
  const remoteRequests = [];
  const requestedUrls = [];
  try {
    const page = await context.newPage();
    page.on('pageerror', (error) => errors.push(error.message));
    page.on('request', (request) => {
      const url = request.url();
      requestedUrls.push(url);
      if (/^https?:/.test(url) && !url.startsWith(base)) remoteRequests.push(url);
    });
    page.on('response', (response) => {
      if (response.url().startsWith(base) && response.status() >= 400) {
        httpErrors.push(`${response.status()} ${response.url()}`);
      }
    });

    // 1. Overview page: 7 research areas, no 1,042-row Record Browser.
    const overview = JSON.parse(await fs.readFile(path.join(root, 'records.json'), 'utf8'));
    assert.equal(overview.include_record_browser, false);
    assert.equal(overview.records.length, 7);
    assert.ok(overview.records.every((row) => row.kind === 'group'));

    await page.goto(base);
    await page.waitForSelector('.group-card');
    assert.equal(await page.locator('.group-card').count(), 7);
    assert.equal(await page.locator('#research-record').count(), 0);
    const countsText = await page.locator('.group-card .counts').allTextContents();
    assert.ok(
      countsText.some((text) => /[1-9]\d*\s+experiments/.test(text)),
      'Research area cards retain experiment counts',
    );

    // 2. All 7 bilingual stories load cleanly with working images and no dead #research-record links.
    for (const group of overview.records) {
      await page.goto(base + group.story_url);
      assert.equal(await page.locator('a[href*="#research-record"]').count(), 0);
      await verifyLoadedImages(page, group.story_url);
      await page.locator('#story-language').selectOption('zh-CN');
      assert.equal(await page.locator('[data-story-locale="zh-CN"]').isVisible(), true);
    }

    // 3. Task Explorer: TB3-only entries, GitHub source links, lazy native trace readers.
    await page.goto(base + 'task-explorer/index.html');
    await page.waitForSelector('.task-detail');
    const data = await page.evaluate(() => JSON.parse(document.querySelector('#data').textContent));
    assert.ok(data.entries.length > 0 && data.entries.length < 100);
    assert.ok(
      data.entries.every((entry) => entry.repository_id === 'tb3'),
      'Pages Task Explorer includes TB3 entries only',
    );
    assert.equal(
      Object.values(data.local_sources).filter((source) => source.sha256).length,
      0,
      'Pages build does not embed local_sources text',
    );
    assert.match(data.presentation_context?.source_base_url || '', /^https:\/\/github\.com\//);

    // Verify GitHub source links render on the Sources tab.
    await page.locator('#tab-sources').click();
    await page.waitForSelector('.source a[href^="https://github.com/"]');

    // Verify all 5 native trace readers load cleanly without pulling legacy visual chunks.
    const traceEntries = data.entries.filter((entry) =>
      String(entry.illustration?.story_id || '').endsWith('-native-trace'),
    );
    assert.equal(traceEntries.length, 5, 'All 5 native trace entries remain present');
    const beforeTraces = requestedUrls.length;
    for (const entry of traceEntries) {
      await page.evaluate((id) => {
        location.hash = `${id}/0/overview`;
      }, entry.id);
      await page.waitForFunction(
        (id) =>
          document.querySelector('.task-detail')?.dataset.brief === id &&
          !document.querySelector('[role="status"]')?.textContent?.includes('Loading walkthrough'),
        entry.id,
      );
      await verifyLoadedImages(page, `native-trace:${entry.id}`);
    }
    const traceRequests = requestedUrls.slice(beforeTraces);
    assert.equal(
      traceRequests.some((url) => /TaskVisual-|story-recipes-/.test(url)),
      false,
      'Native trace readers must not load legacy visual chunks',
    );

    // 4. Datasets tab: all 32 datasets retained, used vs documented-only clearly distinguished.
    await page.evaluate(() => {
      location.hash = '#datasets';
    });
    await page.waitForSelector('.dataset-cards > a');
    const totalCards = await page.locator('.dataset-cards > a').count();
    const usedCards = await page.locator('.dataset-cards > a[data-dataset-usage="used"]').count();
    const docCards = await page
      .locator('.dataset-cards > a[data-dataset-usage="documented"]')
      .count();
    assert.equal(totalCards, data.datasets.records.length);
    assert.ok(usedCards > 0 && docCards > 0, 'Both used and documented-only datasets are visible');

    await page.locator('[data-dataset-filter="used"]').click();
    assert.equal(await page.locator('.dataset-cards > a:not([hidden])').count(), usedCards);
    await page.locator('[data-dataset-filter="documented"]').click();
    assert.equal(await page.locator('.dataset-cards > a:not([hidden])').count(), docCards);
    await page.locator('[data-dataset-filter="all"]').click();
    assert.equal(await page.locator('.dataset-cards > a:not([hidden])').count(), totalCards);

    // Open one used dataset and verify its snapshot renders.
    await page.locator('.dataset-cards > a[data-dataset-usage="used"]').first().click();
    await page.waitForSelector('.dataset-detail[data-dataset]');
    await verifyLoadedImages(page, 'dataset-detail');

    // 5. Open a TB3 legacy visual task to verify JS-extracted images load properly.
    const legacyEntry = data.entries.find(
      (entry) =>
        entry.illustration?.story_id && !entry.illustration.story_id.endsWith('-native-trace'),
    );
    assert.ok(legacyEntry, 'At least one non-native TB3 visual entry exists');
    await page.evaluate((id) => {
      location.hash = `${id}/0/overview`;
    }, legacyEntry.id);
    await page.waitForFunction(
      (id) =>
        document.querySelector('.task-detail')?.dataset.brief === id &&
        !document.querySelector('[role="status"]')?.textContent?.includes('Loading walkthrough'),
      legacyEntry.id,
    );
    await verifyLoadedImages(page, `legacy-visual:${legacyEntry.id}`);

    assert.deepEqual(errors, [], 'No page errors');
    assert.deepEqual(httpErrors, [], 'No 4xx/5xx local asset errors');
    assert.deepEqual(remoteRequests, [], 'No unexpected external network fetches');
    console.log(
      `Pages smoke passed: 7 stories, ${data.entries.length} TB3 tasks, ${traceEntries.length} native traces, ${totalCards} datasets (${usedCards} used / ${docCards} documented-only).`,
    );
  } finally {
    await context.close();
    await server.close();
  }
}).catch((error) => {
  console.error(error);
  process.exitCode = 1;
});
