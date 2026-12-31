/* Optional browser regression check for a built offline Task Explorer.
 * PLAYWRIGHT_MODULE may point to an existing Playwright installation.
 * Usage: node tests/task_explorer_ui.cjs runs/task-explorer/index.html [report.json]
 * Does not install dependencies, fetch resources, or run external benchmarks.
 */
const { withBrowser } = require('../presentation/tooling/browser.mts');
const { resolve, dirname } = require('path');
const { pathToFileURL } = require('url');
const fs = require('fs');
const assert = require('assert/strict');
const { checkNativeReader } = require('./native_reader_ui.cjs');
const { createHash } = require('crypto');
async function checkExplorer(browser, input, report) {
  const file = resolve(input);
  const context = await browser.newContext({
    viewport: { width: 1010, height: 1324 },
    reducedMotion: 'reduce',
  });
  const errors = [],
    requests = [];
  try {
    const page = await context.newPage();
    page.on('pageerror', (e) => errors.push(e.message));
    page.on('request', (r) => {
      if (/^https?:/.test(r.url())) requests.push(r.url());
    });
    await page.goto(pathToFileURL(file).href);
    const data = await page.evaluate(() => JSON.parse(document.querySelector('#data').textContent));
    assert.equal(
      await page.locator('#workbench-home').count(),
      data.presentation_context?.home_url ? 1 : 0,
      'Only integrated builds offer a workbench backlink',
    );
    if (process.env.TASK_EXPLORER_REQUIRE_ALL_MEDIA)
      assert.deepEqual(
        data.entries.flatMap((e) => e.missing_media),
        [],
      );
    const go = async (hash, id, section = 'overview') => {
      await page.evaluate((hash) => {
        location.hash = hash + (hash.includes('?') ? '' : '?view=repository');
      }, hash);
      await page.waitForFunction(
        ({ id, section }) =>
          document.querySelector('.task-detail')?.dataset.brief === id &&
          document.querySelector(`[data-tab="${section}"][aria-selected="true"]`),
        { id, section },
      );
    };
    let conditions = 0,
      images = 0,
      drawings = 0,
      sourcePreviews = 0,
      fallbackDrawings = 0,
      staticDrawings = 0,
      spatialDrawings = 0,
      nativeTraces = 0,
      scriptedPlanarDrawings = 0;
    const diagramTypes = new Set();
    for (const e of data.entries) {
      for (let n = 0; n < e.variants.length; n++) {
        await go(`${e.id}/${n}/brief`, e.id);
        if (
          e.task_family &&
          data.entries.filter((x) => x.task_family === e.task_family).length > 1
        ) {
          assert.equal(
            await page.locator('#task-variant').inputValue(),
            e.id,
            'Deep links select the exact dataset/target variant',
          );
          assert.equal(
            await page.locator('.detail-heading h2').innerText(),
            data.task_families[e.task_family].title,
          );
        }
        if (e.variants.length > 1) {
          await page.waitForFunction(
            (n) =>
              document.querySelector('[data-condition][aria-pressed=true]')?.dataset.condition ===
              String(n),
            n,
          );
        }
        if (data.require_overview_visuals)
          assert.equal(
            await page.locator('.task-picture').count(),
            Number(/<img\b/.test(e.visuals.input)) + Number(Boolean(e.illustration)),
            `${e.id}/${n}: overview visual`,
          );
        conditions++;
      }
      if (e.illustration) {
        await page.locator('.task-picture.conceptual').waitFor();
        if (e.illustration.static_only) {
          assert.equal(await page.locator('.scene-static').count(), 1, e.id);
          assert.equal(e.illustration.story_id, undefined);
        }
        if (await page.locator('.scene-static').count()) {
          assert.equal(
            await page.locator('.scene-static').getAttribute('data-scene'),
            e.illustration.kind,
          );
          assert.equal(await page.locator('.scene-static .picture-pair svg').count(), 2);
          assert.equal(await page.locator('.scene-canvas').count(), 0);
          staticDrawings++;
        } else if (data.explainer_views?.[e.illustration.story_id]?.family === 'native-trace') {
          await checkNativeReader(page, e, data);
          nativeTraces++;
        } else {
          await page
            .locator('.scene-player[data-rendered="true"]')
            .waitFor({ timeout: 30000 })
            .catch((error) => {
              throw Error(`${e.id}: ${error.message}; page errors: ${errors.join(' | ')}`);
            });
          const familyView = data.explainer_views?.[e.illustration.story_id];
          assert.equal(
            await page.locator('.scene-canvas').count(),
            familyView ? 0 : 1,
            `${e.id}: declared rendering surface`,
          );
          const storyPlan = data.explanation_stories?.[e.illustration.story_id];
          assert.equal(
            await page.locator('[data-scene-step]').count(),
            storyPlan?.beats.length || 3,
            'One complete stage selector',
          );
          if (storyPlan) {
            const chapterLabels = await page.locator('[data-scene-step] strong').allTextContents();
            if (familyView)
              assert.ok(chapterLabels.every((label) => label.trim() && !/[-_]/.test(label)));
            else
              assert.deepEqual(
                chapterLabels,
                storyPlan.beats.map((beat) => beat.id.replace(/[-_]+/g, ' ')),
                'Chapter labels are readable without changing source IDs',
              );
            assert.deepEqual(
              await page
                .locator('[data-scene-step]')
                .evaluateAll((buttons) =>
                  buttons.map((button) => button.getAttribute('aria-label')),
                ),
              storyPlan.beats.map((beat, i) => `${i + 1}. ${beat.caption}`),
              'Chapter controls expose complete authored captions to assistive technology',
            );
          }
          assert.equal(
            await page.locator('.scene-storyboard svg').count(),
            0,
            'The spatial stage is not duplicated as SVG thumbnails',
          );
          assert.equal(
            await page.locator('.scene-notes, [data-reader-evidence]').getAttribute('open'),
            null,
            'Derivation is available on demand',
          );

          assert.equal(await page.locator('.scene-fallback svg').count(), 0);
          assert.equal(
            await page.locator('.scene-player').getAttribute('data-scene'),
            e.illustration.kind,
          );
          assert.equal(await page.locator('.scene-player').getAttribute('data-playing'), 'false');
          for (const stage of Array.from({ length: storyPlan?.beats.length || 3 }, (_, i) => i)) {
            await page.locator(`[data-scene-step="${stage}"]`).click();
            assert.equal(
              await page
                .locator('.scene-player')
                .getAttribute(storyPlan ? 'data-beat' : 'data-stage'),
              storyPlan ? storyPlan.beats[stage].id : String(stage),
            );
            assert.equal(
              await page.locator(`[data-scene-step="${stage}"]`).getAttribute('aria-pressed'),
              'true',
            );
          }
          assert.equal(
            await page.locator('[data-scene-title]').innerText(),
            storyPlan ? storyPlan.beats.at(-1).caption : e.illustration.output,
          );
          if (e.illustration.labels?.length) {
            const names = await page.locator('.scene-label-space span').allTextContents();
            assert.deepEqual(
              names,
              e.illustration.labels,
              'The full label space remains readable outside the canvas',
            );
          }
          if (await page.locator('.scene-player[data-surface-renderer="planar"]').count())
            scriptedPlanarDrawings++;
          else spatialDrawings++;
        }
        assert.ok(
          (await page.locator('.task-picture.conceptual > figcaption').innerText()).includes(
            e.illustration.story_id ? 'see stated scope' : 'not case-specific',
          ),
          `${e.id}: distinguish a scoped walkthrough from a generic illustration`,
        );
        drawings++;
        diagramTypes.add(e.illustration.kind);
      }
      if (/<img\b/.test(e.visuals.input)) {
        assert.equal(await page.locator('.native-preview img').count(), 1);
        if (e.illustration)
          assert.ok(
            await page.evaluate(() => {
              const input = document.querySelector('.native-preview');
              const teaching = document.querySelector('.task-picture.conceptual');
              return (
                input &&
                teaching &&
                Boolean(input.compareDocumentPosition(teaching) & Node.DOCUMENT_POSITION_FOLLOWING)
              );
            }),
            'Source input precedes the teaching scene in the reading order',
          );
        await page.locator('.native-preview img').evaluate((e) => e.decode());
        assert.equal(
          await page.locator('.native-input').evaluate((element, authored) => {
            // Compare both after HTML parsing (for example, &#x27; becomes an apostrophe).
            const expected = document.createElement('template');
            expected.innerHTML = authored;
            return element.innerHTML === expected.innerHTML;
          }, e.visuals.input),
          true,
          `${e.id}: source preview preserves its authored image and selection caption`,
        );
        sourcePreviews++;
      } else if (e.missing_media.length) {
        assert.equal(await page.locator('.preview-unavailable').count(), 1);
        assert.ok((await page.locator('.preview-unavailable').innerText()).includes('unavailable'));
      }
      if (Object.values(e.visuals).some((x) => /<img\b/.test(x))) {
        await page.locator('[data-tab="examples"]').click();
        assert.equal(
          await page.locator('[data-visible-role]').getAttribute('data-visible-role'),
          'input',
        );
        for (const role of ['input', 'helpers', 'answer']) {
          await page.locator(`[data-visual="${role}"]`).click();
          for (const image of await page.locator('.visual-content img').all()) {
            await image.evaluate((e) => e.decode());
            assert.ok(await image.evaluate((e) => e.naturalWidth > 0));
            images++;
          }
        }
      } else {
        assert.equal(
          await page.locator('[data-tab="examples"]').count(),
          0,
          'No repeated text pretending to be an image',
        );
      }
    }
    // Optional native images can be absent in a portable build. Every native entry
    // must still explain its task, without disguising the missing source example.
    const missingData = structuredClone(data);
    for (const entry of missingData.entries.filter((entry) => /<img\b/.test(entry.visuals.input))) {
      entry.visuals.input = '<p>Source example unavailable in this build.</p>';
      entry.missing_media = ['optional-example.png'];
    }
    const missingFile = resolve(dirname(report), 'missing-media.html');
    fs.mkdirSync(dirname(missingFile), { recursive: true });
    fs.writeFileSync(
      missingFile,
      fs
        .readFileSync(file, 'utf8')
        .replace(
          /(<script id="data" type="application\/json">)[\s\S]*?(<\/script>)/,
          (_, opening, closing) =>
            opening + JSON.stringify(missingData).replaceAll('<', '\\u003c') + closing,
        ),
    );
    await page.goto(pathToFileURL(missingFile).href);
    for (const e of data.entries.filter((e) => /<img\b/.test(e.visuals.input))) {
      await go(`${e.id}/0/overview`, e.id);
      if (e.illustration) {
        const family = data.explainer_views?.[e.illustration.story_id]?.family;
        const fallback = family
          ? page.locator(`.scene-player[data-family="${family}"]`)
          : page.locator('.scene-canvas, .scene-static');
        await fallback.waitFor({ state: 'attached' });
        assert.equal(await fallback.count(), 1);
        fallbackDrawings++;
      }
      assert.ok((await page.locator('.preview-unavailable').innerText()).includes('unavailable'));
    }
    // Test the generic moving mesh separately from the static study summaries.
    // Exercise the retained legacy player in an explicit derived fixture, without
    // requiring production content to remain unmigrated or weakening these checks.
    const legacyData = structuredClone(data);
    const moving = legacyData.entries.find(
      (e) =>
        ['dynamic_mesh', 'cardiac_material'].includes(e.illustration?.kind) &&
        e.illustration.input_form !== 'masks',
    );
    assert.ok(moving, 'A cardiac illustration is available for the legacy motion fixture');
    delete moving.illustration.story_id;
    delete moving.illustration.static_only;
    delete legacyData.entries.find((e) => e.id === 'tb3-dental-v3').illustration.story_id;
    const legacyFile = resolve(dirname(report), 'legacy-scenes.html');
    fs.writeFileSync(
      legacyFile,
      fs
        .readFileSync(file, 'utf8')
        .replace(
          /(<script id="data" type="application\/json">)[\s\S]*?(<\/script>)/,
          (_, opening, closing) =>
            opening + JSON.stringify(legacyData).replaceAll('<', '\\u003c') + closing,
        ),
    );
    await page.goto(pathToFileURL(legacyFile).href);
    // Motion is real, opt-out is respected, and camera controls work without a mouse.
    await go(`${moving.id}/0/overview`, moving.id);
    await page.locator('.scene-canvas').scrollIntoViewIfNeeded();
    const pixels = async () =>
      createHash('sha256')
        .update(await page.locator('.scene-canvas').evaluate((c) => c.toDataURL()))
        .digest('hex');
    await page.locator('.scene-player[data-rendered="true"]').waitFor();
    const still = await pixels();
    const initialRebuilds = Number(
      await page.locator('.scene-player').getAttribute('data-geometry-rebuilds'),
    );
    await page.waitForTimeout(180);
    assert.equal(await pixels(), still, 'Reduced motion starts at a static input');
    await page.locator('.scene-play').click();
    await page.waitForTimeout(250);
    assert.notEqual(
      await pixels(),
      still,
      'Play animates task geometry while the camera stays fixed',
    );
    assert.ok(
      Number(await page.locator('.scene-player').getAttribute('data-geometry-updates')) > 0,
      'Animation reuses scene geometry buffers',
    );
    assert.equal(
      Number(await page.locator('.scene-player').getAttribute('data-geometry-rebuilds')),
      initialRebuilds,
      'Stable animation topology keeps its GPU meshes',
    );
    await page.locator('.scene-play').click();
    const paused = await pixels();
    await page.waitForTimeout(180);
    assert.equal(await pixels(), paused, 'Pause stops animation');
    await page.locator('.scene-canvas').focus();
    await page.keyboard.press('ArrowRight');
    assert.notEqual(await pixels(), paused, 'Keyboard rotates the 3D camera');
    const keyboardView = await pixels();
    const bounds = await page.locator('.scene-canvas').boundingBox();
    await page.mouse.move(bounds.x + bounds.width / 2, bounds.y + bounds.height / 2);
    await page.mouse.down();
    await page.mouse.move(bounds.x + bounds.width / 2 + 70, bounds.y + bounds.height / 2 + 20);
    await page.mouse.up();
    assert.notEqual(await pixels(), keyboardView, 'Pointer drag rotates the camera');
    await page.locator('.scene-reset').click();
    assert.equal(await pixels(), still, 'Reset restores the initial pose and stage');
    await page.emulateMedia({ reducedMotion: 'no-preference' });
    await page.reload();
    await page.locator('.scene-canvas').scrollIntoViewIfNeeded();
    assert.equal(await page.locator('.scene-player').getAttribute('data-playing'), 'false');
    await page.locator('.scene-play').click();
    assert.equal(await page.locator('.scene-player').getAttribute('data-playing'), 'true');
    await page.waitForFunction(() => document.querySelector('.scene-player').dataset.stage === '1');
    await page.waitForFunction(
      () => document.querySelector('.scene-player').dataset.playing === 'false',
      null,
      { timeout: 18000 },
    );
    assert.equal(await page.locator('.scene-player').getAttribute('data-stage'), '2');
    assert.equal(await page.locator('.scene-play').innerText(), 'Replay');
    const settled = await pixels();
    await page.waitForTimeout(180);
    assert.equal(await pixels(), settled, 'The demonstration finishes on a still output');
    await page.locator('.scene-play').click();
    assert.equal(await page.locator('.scene-player').getAttribute('data-stage'), '0');
    assert.equal(await page.locator('.scene-player').getAttribute('data-playing'), 'true');
    await page.emulateMedia({ reducedMotion: 'reduce' });
    await page.waitForFunction(
      () => document.querySelector('.scene-player').dataset.playing === 'false',
    );
    assert.equal(await page.locator('.scene-player').getAttribute('data-playing'), 'false');
    // Manual stage changes settle immediately into a readable still.
    await page.emulateMedia({ reducedMotion: 'no-preference' });
    await page.locator('[data-scene-step="2"]').click();
    const changing = await pixels();
    await page.waitForTimeout(450);
    const finalPose = await pixels();
    assert.equal(finalPose, changing, 'Manual stage changes render a deterministic still');
    await page.waitForTimeout(180);
    assert.equal(
      await pixels(),
      finalPose,
      'A manual transition settles without starting playback',
    );
    await page.locator('.scene-reset').click();
    assert.equal(await page.locator('.scene-play').innerText(), 'Play');
    await page.emulateMedia({ reducedMotion: 'reduce' });
    await page.locator('[data-scene-step="2"]').click();
    const reducedPose = await pixels();
    await page.waitForTimeout(180);
    assert.equal(await pixels(), reducedPose, 'Reduced motion skips the crossfade');
    // GPU failure preserves an inspectable, accessible static explanation.
    for (const failure of ['unavailable', 'lost']) {
      const software = await context.newPage();
      software.on('pageerror', (e) => errors.push(e.message));
      await software.addInitScript((failure) => {
        const getContext = HTMLCanvasElement.prototype.getContext;
        HTMLCanvasElement.prototype.getContext = function (type, ...options) {
          if (failure === 'unavailable' && type === 'webgl2') return null;
          const context = getContext.call(this, type, ...options);
          if (type === 'webgl2') window.surfaceContext = context;
          return context;
        };
      }, failure);
      await software.goto(pathToFileURL(legacyFile).href + '#tb3-dental-v3/0/overview');
      await software.locator('.scene-player[data-rendered="true"]').waitFor();
      if (failure === 'lost') {
        assert.equal(
          await software.locator('.scene-player').getAttribute('data-surface-renderer'),
          'webgl',
        );
        await software.evaluate(() => {
          window.surfaceContext.getExtension('WEBGL_lose_context').loseContext();
        });
        await software.waitForFunction(() => window.surfaceContext.isContextLost());
      }
      await software.locator('.scene-fallback svg').first().waitFor();
      assert.equal(
        await software.locator('.scene-player').getAttribute('data-surface-renderer'),
        'svg',
        `GPU ${failure}: static SVG explanation remains available`,
      );
      await software.close();
    }
    // Off-screen scenes stop changing and navigation releases the old canvas.
    await page.bringToFront();
    await page.locator('[data-scene-step="1"]').click();
    await page.locator('.scene-play').click();
    await page.setViewportSize({ width: 1010, height: 600 });
    await page.evaluate(() => window.scrollTo(0, document.body.scrollHeight));
    assert.ok(
      await page.locator('.scene-canvas').evaluate((c) => c.getBoundingClientRect().bottom < 0),
      'The canvas must leave the viewport before checking suspension',
    );
    await page.waitForTimeout(120);
    const offscreen = await pixels();
    await page.waitForTimeout(180);
    assert.equal(await pixels(), offscreen, 'Off-screen geometry stops updating');
    const offscreenImage = await page.locator('.scene-canvas').evaluate((c) => c.toDataURL());
    await page.locator('.scene-canvas').scrollIntoViewIfNeeded();
    await page.waitForFunction(
      (image) => document.querySelector('.scene-canvas').toDataURL() !== image,
      offscreenImage,
      { timeout: 5000 },
    );
    assert.notEqual(await pixels(), offscreen, 'Returning to the scene resumes playback');
    await page.evaluate(() => {
      window.detachedScene = document.querySelector('.scene-canvas');
    });
    await page.locator('#tab-requirements').click();
    const detached = await page.evaluate(() => window.detachedScene.toDataURL());
    await page.waitForTimeout(180);
    assert.equal(
      await page.evaluate(() => window.detachedScene.toDataURL()),
      detached,
      'Navigation disposes the old player',
    );
    await page.evaluate(() => {
      delete window.detachedScene;
    });
    await page.setViewportSize({ width: 1010, height: 1324 });
    // Playback must not spin an otherwise static anatomical input.
    await go('tb3-dental-v3/0/overview', 'tb3-dental-v3');
    await page.locator('.scene-canvas').scrollIntoViewIfNeeded();
    await page.locator('.scene-player[data-rendered="true"]').waitFor();
    const fixedInput = await pixels();
    await page.locator('.scene-play').click();
    await page.waitForTimeout(250);
    assert.equal(await pixels(), fixedInput, 'The camera stays fixed during stage playback');
    await page.locator('.scene-play').click();
    // The postmortem must display its complete retained source CT, even without WebGL.
    await go('tb3-registration-analysis/0/overview', 'tb3-registration-analysis');
    const analysisPlayer = page.locator(
      '.scene-player[data-recipe="registration-analysis-v1"][data-surface-renderer="planar"]',
    );
    await analysisPlayer.waitFor();
    assert.equal(await analysisPlayer.getAttribute('data-surface-renderer'), 'planar');
    const sourceImage = analysisPlayer.locator('svg image').first();
    const imageBox = await sourceImage.boundingBox();
    assert.ok(
      imageBox && imageBox.width > 200 && imageBox.height > 150,
      'Source CT is visibly sized',
    );
    const imagePixels = await sourceImage.evaluate(async (element) => {
      const image = new Image();
      image.src = element.href.baseVal;
      await image.decode();
      const copy = document.createElement('canvas');
      copy.width = image.naturalWidth;
      copy.height = image.naturalHeight;
      const context = copy.getContext('2d');
      context.drawImage(image, 0, 0);
      const rgba = context.getImageData(0, 0, copy.width, copy.height).data;
      let dark = 0;
      for (let i = 0; i < rgba.length; i += 4)
        if (rgba[i + 3] > 128 && rgba[i] + rgba[i + 1] + rgba[i + 2] < 510) dark++;
      return {
        width: copy.width,
        height: copy.height,
        darkFraction: dark / (copy.width * copy.height),
      };
    });
    assert.equal(imagePixels.width, 171);
    assert.equal(imagePixels.height, 118);
    assert.ok(
      imagePixels.darkFraction > 0.05 && imagePixels.darkFraction < 0.95,
      'Actual source pixels have visible CT contrast',
    );
    // Canvas-unavailable environments retain the authored, accessible SVG explanation.
    const fallback = await context.newPage();
    await fallback.addInitScript(() => {
      HTMLCanvasElement.prototype.getContext = () => null;
    });
    await fallback.goto(pathToFileURL(legacyFile).href + '#tb3-dental-v3/0/overview');
    await fallback.locator('.scene-fallback').waitFor({ state: 'visible' });
    assert.equal(await fallback.locator('.scene-fallback').isVisible(), true);
    assert.equal(await fallback.locator('.scene-fallback svg').count(), 2);
    assert.equal(await fallback.locator('.scene-controls').isVisible(), false);
    await fallback.close();
    await page.bringToFront();
    await page.goto(pathToFileURL(file).href);
    // Local sources remain inspectable from this single HTML file with exact downloads.
    let localSources = 0;
    const seenSources = new Set();
    for (const e of data.entries)
      for (const [, path] of e.sources) {
        const source = data.local_sources?.[path];
        if (!source || seenSources.has(path)) continue;
        seenSources.add(path);
        await go(`${e.id}/0/sources`, e.id, 'sources');
        if (source.unavailable) {
          assert.ok((await page.locator('#task-panel').innerText()).includes(source.unavailable));
          continue;
        }
        const button = page.locator(`[data-source="${source.sha256}"]`).first();
        await button.focus();
        await page.keyboard.press('Enter');
        assert.equal(await page.evaluate(() => document.activeElement.id), 'source-heading');
        assert.equal(new URLSearchParams(page.url().split('?')[1]).get('source'), source.sha256);
        assert.equal(await page.locator('.source-reader pre').textContent(), source.content);
        const download = await page.locator('#source-download').getAttribute('href');
        const raw = Buffer.from(download.split(',')[1], 'base64');
        assert.equal(raw.length, source.bytes);
        assert.equal(createHash('sha256').update(raw).digest('hex'), source.sha256);
        // Reload exercises the shared URL/payload loader once. Every source still
        // gets exact content/download hashes and Back/close focus checks below;
        // re-parsing the entire offline catalogue for each text file adds no
        // distinct loader coverage and can stress large-catalogue browser sessions.
        if (localSources === 0) {
          await page.reload();
          assert.equal(await page.locator('.source-reader pre').textContent(), source.content);
        }
        await page.goBack();
        await page.waitForFunction(() => !document.querySelector('.source-reader'));
        assert.equal(
          await page.evaluate(() => document.activeElement.dataset.source),
          source.sha256,
        );
        await button.click();
        await page.locator('#source-close').click();
        assert.equal(
          await page.evaluate(() => document.activeElement.dataset.source),
          source.sha256,
        );
        localSources++;
      }
    // Image notices return to their original control when Back restores the preview.
    const noticed = data.entries.find(
      (entry) =>
        /<img\b/.test(entry.visuals.input) &&
        entry.sources.some(
          ([label, path]) => label === 'Preview image notices' && data.local_sources[path]?.sha256,
        ),
    );
    assert.ok(noticed, 'Catalogue retains a native preview with image notices');
    await go(`${noticed.id}/0/overview`, noticed.id);
    const noticeHash = await page.locator('[data-notice]').getAttribute('data-notice');
    await page.locator('[data-notice]').focus();
    await page.keyboard.press('Enter');
    assert.equal(await page.evaluate(() => document.activeElement.id), 'source-heading');
    await page.goBack();
    await page.waitForFunction(
      () => document.querySelector('#tab-overview')?.getAttribute('aria-selected') === 'true',
    );
    assert.equal(
      await page.evaluate(() => document.activeElement.dataset.notice),
      noticeHash,
      'Back from image notices restores preview focus',
    );
    const revealEntry = data.entries.find(
      (entry) => entry.variants.length > 1 && /<img\b/.test(entry.visuals.input),
    );
    assert.ok(revealEntry, 'A native example with multiple conditions is available');
    await go(`${revealEntry.id}/1/overview`, revealEntry.id);
    await page.locator('[data-tab="examples"]').click();
    await page.locator('[data-visual="answer"]').click();
    await page.locator('[data-tab="overview"]').click();
    await page.locator('[data-condition="0"]').click();
    await page.locator('[data-tab="examples"]').click();
    assert.equal(
      await page.locator('[data-visible-role]').getAttribute('data-visible-role'),
      'input',
    );
    await page.setViewportSize({ width: 1440, height: 1100 });
    await go('tb3-ct-organ-segmentation/0/overview?view=capability', 'tb3-ct-organ-segmentation');
    assert.equal(await page.locator('#browse').inputValue(), 'capability');
    assert.equal(await page.locator('.repository-heading h1').innerText(), 'Segment images');
    assert.equal(await page.locator('[data-experiment]').count(), 4);
    assert.equal(await page.locator('[data-definition="tb3-segmentation-calibration"]').count(), 0);
    await page.locator('#agent-work').selectOption('direct');
    await page.reload();
    assert.equal(await page.locator('#agent-work').inputValue(), 'direct');
    await page.locator('#lane').selectOption('supporting');
    assert.equal(await page.locator('#agent-work').inputValue(), '');
    assert.equal(
      await page.locator('.task-detail').getAttribute('data-brief'),
      'tb3-segmentation-calibration',
    );
    assert.ok(
      (await page.locator('.task-provenance').innerText()).includes('No general-agent task'),
    );
    await page.locator('#browse').selectOption('repository');
    await page.reload();
    assert.equal(await page.locator('#lane').inputValue(), 'supporting');
    const supportIds = new Set(
      data.entries.filter((e) => e.role && e.role !== 'task').map((e) => e.id),
    );
    for (const id of await page
      .locator('[data-definition]')
      .evaluateAll((nodes) => nodes.map((n) => n.dataset.definition)))
      assert.ok(supportIds.has(id));
    // Every internal experiment stays reachable, including the two scopes of BR-033.
    const internalExperiments = new Set();
    for (const entry of data.entries.filter((e) => e.studies?.length)) {
      await go(`${entry.id}/0/overview?view=capability`, entry.id);
      assert.equal(await page.locator('[data-experiment]').count(), entry.studies.length);
      for (const study of entry.studies) internalExperiments.add(study.id);
    }
    assert.equal(internalExperiments.size, data.experiment_count);
    await go('tb3-dental-v2/1/overview?view=capability', 'tb3-dental-v2');
    await page.locator('#task-variant').selectOption('tb3-dental-v3');
    assert.equal(await page.locator('[data-condition="1"]').getAttribute('aria-pressed'), 'true');
    assert.ok(
      (await page.locator('.condition').innerText()).includes(
        data.entries.find((entry) => entry.id === 'tb3-dental-v3').variants[1].helper,
      ),
      'Switching datasets displays the selected task condition exactly',
    );
    await go('tb3-ct-organ-segmentation/0/overview?view=capability', 'tb3-ct-organ-segmentation');
    const study = page.locator('[data-experiment="ct-organ-segmentation-astra-medium-litemedsam"]');
    await study.locator('summary').click();
    await study.locator('[data-source]').click();
    assert.ok(
      (await page.locator('#source-content').innerText()).includes(
        'Fixed task and changed capability',
      ),
    );
    await page.goBack();
    await page.waitForFunction(
      () => document.querySelector('#tab-overview')?.getAttribute('aria-selected') === 'true',
    );
    for (const width of [1440, 390]) {
      await page.setViewportSize({ width, height: width === 390 ? 844 : 1100 });
      assert.equal(
        await page.evaluate(() => document.documentElement.scrollWidth > innerWidth),
        false,
      );
      await page.evaluate(() => scrollTo(0, 0));
      if (process.env.TASK_EXPLORER_SCREENSHOTS)
        await page.screenshot({
          path: resolve(process.env.TASK_EXPLORER_SCREENSHOTS, `taxonomy-${width}.png`),
          fullPage: true,
        });
    }
    // The React player shares the app language; authored recipe text remains marked.
    await page.goto(pathToFileURL(file).href + '?lang=zh-CN#tb3-label-audit/0/overview');
    await page.locator('.scene-player[data-rendered="true"]').waitFor();
    assert.equal(await page.locator('html').getAttribute('lang'), 'zh-Hans');
    assert.deepEqual(await page.locator('.scene-steps strong').allTextContents(), [
      'context',
      'inspect',
      'witness',
      'control',
    ]);
    assert.equal(await page.locator('.scene-play').getAttribute('aria-label'), '播放动画');
    assert.ok((await page.locator('.scene-language-note').innerText()).includes('英文原文'));
    assert.equal(
      await page.evaluate(() => document.documentElement.scrollWidth > innerWidth),
      false,
    );
    assert.deepEqual(errors, []);
    assert.deepEqual(requests, []);
    const result = {
      briefs: data.entries.length,
      taskFamilies: new Set(data.entries.map((e) => e.task_family || e.id)).size,
      conditions,
      nativeImagesDecoded: images,
      conceptualIllustrations: drawings,
      staticDrawings,
      spatialDrawings,
      scriptedPlanarDrawings,
      nativeTraces,
      diagramTypes: diagramTypes.size,
      sourcePreviews,
      portableFallbacks: fallbackDrawings,
      illustratedOverviews: drawings,
      animated3DScenes: spatialDrawings,
      motionPauseReducedMotionAndCamera: 'pass',
      singlePassReplayAndStillStages: 'pass',
      webglUnavailableAndLostFallback: 'pass',
      canvasUnavailableFallback: 'pass',
      offscreenAndNavigationCleanup: 'pass',
      localSources,
      sourceReader: 'pass',
      keyboardFocus: 'pass',
      groupedTaskList: 'pass',
      referenceReveal: 'pass',
      capabilityNavigation: 'pass',
      internalExperiments: internalExperiments.size,
      mobile: 'pass',
      chinesePlayer: 'pass',
      pageErrors: errors,
      remoteRequests: requests,
    };
    if (report) {
      const p = resolve(report);
      fs.mkdirSync(dirname(p), { recursive: true });
      fs.writeFileSync(p, JSON.stringify(result, null, 2) + '\n');
    }
    console.log(JSON.stringify(result));
  } finally {
    await context.close();
  }
}

module.exports = { checkExplorer };
if (require.main === module) {
  withBrowser((browser) =>
    checkExplorer(browser, process.argv[2] || 'runs/task-explorer/index.html', process.argv[3]),
  ).catch((error) => {
    console.error(error);
    process.exitCode = 1;
  });
}
