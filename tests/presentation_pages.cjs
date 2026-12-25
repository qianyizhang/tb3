/* Browser checks against the standalone public showcase (--profile pages). */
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

    // 1. Validate built payload structure & overview landing page.
    const data = JSON.parse(await fs.readFile(path.join(root, 'data/showcase.json'), 'utf8'));
    assert.equal(data.ladders.length, data.frontier.length);
    assert.equal(data.traces.length, 5);
    assert.equal(data.datasets.length, 22);

    await page.goto(base);
    await page.waitForSelector('.sc-frontier-cell');
    assert.equal(await page.locator('.sc-takeaway').count(), 4);
    assert.equal(await page.locator('.sc-trace-card').count(), 5);
    assert.equal(await page.locator('.sc-frontier-cell').count(), data.ladders.length * 3);
    await verifyLoadedImages(page, 'overview');

    // Verify EN -> zh-CN switch renders full Chinese showcase copy, metadata, and localized labels.
    await page.locator('.sc-lang-btn').click();
    assert.equal(await page.locator('html').getAttribute('lang'), 'zh-CN');
    assert.equal(await page.title(), 'TB3 医学影像研究展示');
    assert.match(
      (await page.locator('meta[name="description"]').getAttribute('content')) || '',
      /医学影像能力阶梯/,
    );
    assert.equal(await page.locator('.sc-back-link').textContent(), '← 项目索引');
    assert.equal(await page.locator('.sc-lang-btn').textContent(), 'EN');
    const zhHero = await page.locator('#hero-title').textContent();
    assert.match(zhHero || '', /医学影像/);
    await page.setViewportSize({ width: 390, height: 844 });
    assert.ok(
      await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth),
      'zh overview mobile overflow',
    );
    await page.setViewportSize({ width: 1280, height: 900 });
    await page.locator('.sc-lang-btn').click();
    assert.equal(await page.locator('html').getAttribute('lang'), 'en');
    assert.equal(await page.title(), 'TB3 Medical Showcase');
    assert.match(
      (await page.locator('meta[name="description"]').getAttribute('content')) || '',
      /medical imaging benchmark task/,
    );

    await page.locator('.sc-feature').click();
    const featured = page.locator(`[data-task="${data.hero.featured_task}"]`);
    await featured.waitFor();
    await page.reload();
    await page.waitForFunction(() => document.activeElement?.hasAttribute('data-task'));
    assert.equal(await featured.evaluate((el) => el === document.activeElement), true);
    const stage = featured.locator('.sc-stage-grid');
    await stage.press('ArrowRight');
    assert.equal(
      await featured.locator('.sc-rail-node').nth(1).getAttribute('aria-pressed'),
      'true',
    );
    await featured.locator('.sc-stage-media').click();
    await page.locator('dialog[open]').waitFor();
    await page.keyboard.press('Escape');
    await page.locator('dialog[open]').waitFor({ state: 'hidden' });
    await featured.locator('.sc-traj-tab').last().click();
    assert.equal(
      await featured.locator('.sc-rail-node').first().getAttribute('aria-pressed'),
      'true',
    );
    await page.locator('.sc-nav a[href="#/ladders"]').click();
    await page.waitForSelector('[data-ladder-card]');
    assert.equal(await page.locator('[data-ladder-card]').count(), data.ladders.length);
    for (const ladder of data.ladders) {
      await page.goto(base + '#/ladders/' + ladder.id);
      const article = page.locator(`article[data-ladder="${ladder.id}"]`);
      await article.waitFor();
      assert.equal(await article.locator('[data-task]').count(), ladder.tasks.length);
      for (const task of ladder.tasks) {
        const card = article.locator(`[data-task="${task.id}"]`);
        const ref = card.locator('.sc-reveal');
        assert.equal(await ref.locator('img').isVisible(), false);
        await ref.locator('summary').click();
        await ref.locator('img').waitFor();
        for (const [idx, traj] of task.trajectories.entries()) {
          if (task.trajectories.length > 1) await card.locator('.sc-traj-tab').nth(idx).click();
          const board = card.locator(`[data-storyboard="${traj.id}"]`);
          await board.waitFor();
          for (const [index, frame] of traj.frames.entries()) {
            await board.locator('.sc-rail-node').nth(index).click();
            assert.equal(
              await board.locator('.sc-signal-callout p').textContent(),
              frame.signal.en,
            );
            if (frame.image_url) {
              assert.equal(
                await board.locator('.sc-stage-media img').getAttribute('src'),
                frame.image_url,
              );
              await board.locator('.sc-stage-media img').evaluate((el) => el.decode());
            } else assert.equal(await board.locator('.sc-stage-media').count(), 0);
          }
        }
      }
      if (ladder.trace_ids.length)
        await article.locator('[data-story-step], [data-storyboard]').first().waitFor();
      await verifyLoadedImages(page, ladder.id);
      await page.setViewportSize({ width: 390, height: 844 });
      assert.ok(
        await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth),
        ladder.id,
      );
      await page.setViewportSize({ width: 1280, height: 900 });
    }

    // 3. Visit Interactive Traces gallery and verify all 5 traces load cleanly.
    await page.evaluate(() => {
      location.hash = '#/traces';
    });
    await page.waitForSelector('[data-trace-pick]');
    for (const trace of data.traces) {
      await page.locator(`[data-trace-pick="${trace.id}"]`).click();
      await page.waitForSelector(`[data-active-trace="${trace.id}"]`);
      if (!trace.resource_url) {
        const board = page.locator(`[data-storyboard="${trace.id}"]`);
        for (const [i, frame] of trace.replay.frames.entries()) {
          await board.locator('.sc-rail-node').nth(i).click();
          assert.equal(
            await board.locator('.sc-stage-media img').getAttribute('src'),
            frame.image_url,
          );
          await board.locator('.sc-stage-media img').evaluate((el) => el.decode());
        }
        await verifyLoadedImages(page, trace.id);
        continue;
      }
      await page.waitForSelector('[data-story-step]', { timeout: 10000 });
      await page.locator('[data-story-step="1"]').click();
      await page.locator('[data-chapter-note="search"]').waitFor();
      assert.equal(await page.locator('[data-chapter-note]').textContent(), trace.notes.search.en);
      await verifyLoadedImages(page, `trace:${trace.id}`);
    }

    // Verify no legacy 3D/TaskVisual chunks were fetched by the public showcase.
    assert.equal(
      requestedUrls.some((url) => /TaskVisual-|story-recipes-/.test(url)),
      false,
      'Public showcase must not load legacy visual chunks',
    );

    // 4. Visit Active Datasets gallery, filter by modality, and open a dataset detail page.
    await page.evaluate(() => {
      location.hash = '#/datasets';
    });
    await page.waitForSelector('.sc-dataset-card');
    assert.equal(await page.locator('.sc-dataset-card').count(), 22);
    await page.locator('[data-modality-filter="pathology"]').click();
    assert.equal(await page.locator('.sc-dataset-card').count(), 4);
    await page.locator('[data-modality-filter="all"]').click();
    assert.equal(await page.locator('.sc-dataset-card').count(), 22);

    await page.locator('.sc-dataset-card').first().click();
    await page.waitForSelector('.sc-dataset-detail[data-dataset]');
    await verifyLoadedImages(page, 'dataset-detail');

    // 5. Verify ?lang=zh query normalization and Chinese views across ladders, traces, and datasets.
    await page.goto(base + '?lang=zh#/ladders/cardiac-physics');
    await page.waitForSelector('article[data-ladder="cardiac-physics"]');
    assert.equal(await page.locator('html').getAttribute('lang'), 'zh-CN');
    assert.match(await page.title(), /心脏运动 · TB3 医学影像研究展示/);
    const ladder5Pills = await page.locator('.sc-ladder-header .sc-pill').allTextContents();
    assert.deepEqual(ladder5Pills, ['4D 超声', '三维网格']);

    await page.goto(base + '?lang=zh#/ladders/spatial-registration?task=task-1b-deform-lung');
    await page.waitForSelector('[data-task="task-1b-deform-lung"] .sc-model-pill');
    const lungModelText = await page
      .locator('[data-task="task-1b-deform-lung"] .sc-model-pill')
      .first()
      .textContent();
    assert.match(lungModelText || '', /77 步/);
    assert.doesNotMatch(lungModelText || '', /\bsteps\b/);

    await page.goto(base + '?lang=zh#/traces/br019-native-trace');
    await page.waitForSelector('[data-active-trace="br019-native-trace"]');
    assert.match(await page.title(), /BR-019 · 恢复斜切面 · TB3 医学影像研究展示/);

    await page.goto(base + '?lang=zh#/datasets/dataset-verse');
    await page.waitForSelector('.sc-dataset-detail[data-dataset="dataset-verse"]');
    assert.match(await page.title(), /VerSe 椎骨 CT · TB3 医学影像研究展示/);
    const verseLinks = await page.locator('.sc-dataset-detail .sc-link-chip').allTextContents();
    assert.ok(
      verseLinks.some((text) => text.includes('原始权威来源')),
      'dataset link labels should be translated in zh-CN',
    );
    await page.setViewportSize({ width: 390, height: 844 });
    assert.ok(
      await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth),
      'zh dataset detail mobile overflow',
    );
    await page.setViewportSize({ width: 1280, height: 900 });

    await page.goto(base + '?lang=en#/');
    await page.waitForSelector('#hero-title');
    assert.equal(await page.locator('html').getAttribute('lang'), 'en');

    const retry = await context.newPage();
    if (data.traces[0].resource_url) {
      await retry.route(
        '**/' + path.basename(data.traces[0].resource_url),
        (route) => route.abort(),
        { times: 1 },
      );
      await retry.goto(base + '#/traces');
      await retry
        .locator('.sc-trace-error [data-storyboard] img')
        .first()
        .evaluate((el) => el.decode());
      await retry.getByRole('button', { name: 'Retry', exact: true }).click();
      await retry.locator('[data-chapter-note="input"]').waitFor();
    } else {
      await retry.route(
        '**/data/showcase.json',
        (route) => route.fulfill({ json: { schema_version: 1 } }),
        { times: 1 },
      );
      await retry.goto(base);
      await retry.locator('main [role=alert]').waitFor();
      await retry.reload();
      await retry.locator('.sc-feature').waitFor();
    }
    await retry.close();
    assert.deepEqual(errors, [], 'No page errors');
    assert.deepEqual(httpErrors, [], 'No 4xx/5xx local asset errors');
    assert.deepEqual(remoteRequests, [], 'No unexpected external network fetches');
    console.log(
      `Public showcase passed: ${data.ladders.length} ladders, ${data.traces.length} traces, ${data.datasets.length} active datasets (EN & zh-CN).`,
    );
  } finally {
    await context.close();
    await server.close();
  }
}).catch((error) => {
  console.error(error);
  process.exitCode = 1;
});
