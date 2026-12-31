const assert = require('node:assert/strict');
const path = require('node:path');
const fs = require('node:fs');
const crypto = require('node:crypto');
const { execFileSync } = require('node:child_process');
const { loadFrontend } = require('./frontend_bundle.cjs');
(async () => {
  const root = path.resolve(__dirname, '..');
  const plans = JSON.parse(
    execFileSync(
      process.env.TB3_PYTHON || path.join(root, '.venv/bin/python'),
      [
        '-c',
        'import json; from pathlib import Path; from tb3_medical.explainers.stories import compile_story; r=Path.cwd(); print(json.dumps([compile_story(r,p) for p in r.glob("groups/*/presentation/stories/*.story.md")]))',
      ],
      // The complete catalogue exceeds Node's default 1 MiB output buffer.
      { cwd: root, encoding: 'utf8', maxBuffer: 4 * 1024 * 1024 },
    ),
  );
  const {
    sampleStory,
    landmarkSource,
    landmarkOutputs,
    landmarkReference,
    landmarkWorld,
    landmarkProjection,
    landmarkSelection,
    revisedSource,
    revisedViews,
    revisedRef,
    revisedIndex,
    revisedReference,
    revisedOutput,
    ctNativePoint,
    recoveredIdentities,
    sizeSummary,
    mriSource,
    mriP02,
    mriP03,
    mriRef,
    mriPhaseIndex,
    mriShowReference,
    mriShowOutput,
    percentChange,
    projectedMethodBox,
    airwayCases,
    airwayOutput,
    airwayReference,
    airwayReveal,
    airwayReturned,
    airwayCaseIndex,
    airwaySliceIndex,
    airwayAngleIndex,
    airwayRouteIndex,
    airwayDisplay,
    airwayBounds,
    airwayCPRRowEdges,
    resectCase,
    resectReference,
    resectProjection,
    resectReveal,
    resectSweepIndex,
    resectTeachingOutput,
    identityRows,
    respiratory,
    supportRows,
    objectiveSamples,
    analysisRevealed,
    respiratoryRows,
    q06Error,
    planePoint,
    planePixels,
    mixedTissueView,
    mixedTissue,
    storyPresentation,
    nativeFactory,
    isPlanarStory,
    Group,
    traceEdges,
    graph,
    residualM,
    level0Point,
  } = await loadFrontend('expansion_fixture.mjs');
  const {
    aneurysmSelection,
    aneurysmCases,
    aneurysmOutputs,
    aneurysmReference,
    aneurysmPixel,
    aneurysmDepths,
    calibrationSelection,
    calibrationSource,
    calibrationOutput,
    calibrationReference,
    dentalV3Selection,
    dentalV3Reference,
    dentalV3Outputs,
    dentalV3Stages,
    dentalV2Selection,
    dentalV2Reference,
    dentalV2Stages,
    dentalV2Outputs,
  } = await loadFrontend('expansion_fixture.mjs');
  const {
    localizedVisits,
    localizedSelection,
    localizedPixel,
    localizedReference,
    localizedOutput,
  } = await loadFrontend('expansion_fixture.mjs');
  const {
    contextInputs,
    contextOutput,
    contextReference,
    contextFields,
    contextSelection,
    contextPixel,
  } = await loadFrontend('expansion_fixture.mjs');
  const cp = plans.find((p) => p.recipe === 'ct-context-v1');
  assert.ok(cp);
  assert.deepEqual(JSON.parse(JSON.stringify(contextOutput.counts)), {
    observed: 0,
    inferred: 2,
    unknown: 7,
  });
  assert.deepEqual(
    Array.from(contextFields, (f) => f[0]),
    Object.keys(contextOutput.fields),
  );
  assert.equal(contextInputs.images.length, 4);
  for (const v of contextInputs.images) {
    assert.equal(v.width, v.bounds[1] - v.bounds[0]);
    assert.equal(v.height, v.bounds[3] - v.bounds[2]);
    if (v.point) {
      const [x, y] = contextPixel(v, v.point);
      assert.ok(x > 0 && x < v.width && y > 0 && y < v.height);
    }
  }
  assert.deepEqual(
    Array.from(contextReference.diagnostics, (d) => d.contract_valid),
    [true, true, false, false],
  );
  assert.ok(contextReference.diagnostics.every((d) => d.scientific_score === null));
  assert.deepEqual(
    Array.from(contextReference.rewards, (d) => d.reward),
    [1, 1, 0],
  );
  const contextFieldsBeat = cp.beats.find((b) => b.scene === 'fields'),
    seen = new Set();
  for (let f = contextFieldsBeat.startFrame; f < contextFieldsBeat.endFrame; f++)
    seen.add(contextSelection(sampleStory(cp, f)).field);
  assert.deepEqual([...seen], [0, 1, 2, 3, 4, 5, 6, 7, 8]);
  const contextRevealBeat = cp.beats.find((b) => b.scene === 'reference');
  for (let f = 0; f <= contextRevealBeat.startFrame; f++)
    assert.equal(contextSelection(sampleStory(cp, f)).reference, false);
  assert.equal(contextSelection(sampleStory(cp, contextRevealBeat.endFrame - 1)).reference, true);
  assert.equal(contextSelection(sampleStory(cp, 0)).output, false);
  const { mriInputs, mriOutput, mriSelection, mriSlot, mriPoint, mriCorners, mriGray } =
    await loadFrontend('expansion_fixture.mjs');
  const mrPlan = plans.find((p) => p.recipe === 'mri-importer-v1');
  assert.ok(mrPlan);
  assert.equal(mriSelection(sampleStory(mrPlan, 0)).reference, false);
  assert.equal(mriSelection(sampleStory(mrPlan, 0)).output, false);
  for (const [scene, key, count] of [
    ['association', 'frame', 12],
    ['geometry', 'corner', 8],
  ]) {
    const b = mrPlan.beats.find((b) => b.scene === scene),
      seen = new Set();
    for (let f = b.startFrame; f < b.endFrame; f++)
      seen.add(mriSelection(sampleStory(mrPlan, f))[key]);
    assert.deepEqual(
      [...seen],
      Array.from({ length: count }, (_, i) => i),
    );
  }
  const mrOutputBeat = mrPlan.beats.find((b) => b.scene === 'outputs');
  assert.deepEqual(
    Array.from(
      mriInputs.cases[1].rows[mriSelection(sampleStory(mrPlan, mrOutputBeat.endFrame - 1)).frame]
        .target,
    ),
    [0, 0, 0],
  );
  const mrReveal = mrPlan.beats.find((b) => b.scene === 'reference');
  assert.equal(mriSelection(sampleStory(mrPlan, mrReveal.startFrame)).reference, false);
  assert.equal(mriSelection(sampleStory(mrPlan, mrReveal.endFrame - 1)).reference, true);
  for (let ci = 0; ci < mriInputs.cases.length; ci++) {
    const c = mriInputs.cases[ci],
      answer = mriOutput.cases[ci];
    assert.equal(new Set(c.rows.map((f) => mriSlot(f, c.shape))).size, c.rows.length);
    for (const f of c.rows) {
      assert.deepEqual(f.pixels, answer.pixels[f.target[0]][f.target[1]][f.target[2]]);
      assert.equal(answer.temporal_indices[f.target[0]], f.time);
      assert.equal(answer.echo_ms[f.target[1]], f.echo_ms);
      assert.ok(
        mriPoint(answer.affine_lps, [0, 0, f.target[2]]).every(
          (v, i) => Math.abs(v - f.position_lps[i]) < 1e-10,
        ),
      );
    }
    assert.equal(mriCorners(c.shape).length, 8);
    assert.ok(
      mriCorners(c.shape).some((p) =>
        p.every((v, i) => v === [c.shape[4] - 1, c.shape[3] - 1, c.shape[2] - 1][i]),
      ),
    );
  }
  assert.equal(mriGray(-3000), 0);
  assert.equal(mriGray(3000), 255);
  assert.equal(mriGray(0), 128);
  const localizedPlan = plans.find((p) => p.recipe === 'localized-ct-v1');
  assert.ok(localizedPlan);
  assert.equal(localizedSelection(sampleStory(localizedPlan, 0)).reference, false);
  assert.equal(localizedSelection(sampleStory(localizedPlan, 0)).output, false);
  for (const [scene, key, expected] of [
    ['axial', 'axial', [0, 1, 2, 3]],
    ['orthogonal', 'orthogonal', ['i-0', 'i-1', 'i-2', 'j-0', 'j-1', 'j-2']],
    ['serial', 'serial', Array.from({ length: 12 }, (_, i) => i)],
  ]) {
    const b = localizedPlan.beats.find((b) => b.scene === scene),
      seen = new Set();
    for (let f = b.startFrame; f < b.endFrame; f++)
      seen.add(localizedSelection(sampleStory(localizedPlan, f))[key]);
    assert.deepEqual([...seen], expected);
  }
  const localizedReveal = localizedPlan.beats.find((b) => b.scene === 'reference');
  assert.equal(
    localizedSelection(sampleStory(localizedPlan, localizedReveal.startFrame)).reference,
    false,
  );
  assert.equal(
    localizedSelection(sampleStory(localizedPlan, localizedReveal.endFrame - 1)).reference,
    true,
  );
  for (const visit of Object.values(localizedVisits))
    for (const p of Object.values(visit.views)) {
      const pos = localizedPixel(p, visit.native_ijk, visit.spacing_mm);
      assert.ok(pos.x > 0 && pos.x < p.width && pos.y > 0 && pos.y < p.height);
      assert.equal(pos.x + p.bounds[2 * p.u_axis] - 0.5, visit.native_ijk[p.u_axis]);
      assert.equal(
        p.flip_v ? p.bounds[2 * p.v_axis + 1] - pos.y - 0.5 : pos.y + p.bounds[2 * p.v_axis] - 0.5,
        visit.native_ijk[p.v_axis],
      );
      assert.equal(pos.offset, (p.index - visit.native_ijk[p.axis]) * visit.spacing_mm[p.axis]);
      assert.equal(p.extent_mm[0], p.width * visit.spacing_mm[p.u_axis]);
      assert.equal(p.extent_mm[1], p.height * visit.spacing_mm[p.v_axis]);
    }
  assert.equal(localizedOutput.events.groups.length, 0);
  assert.ok(localizedOutput.judgments.candidates.every((r) => r.judgment === 'normal_or_benign'));
  assert.equal(localizedReference.controls['rejected-with-oracle-masks'].valid, true);
  assert.equal(localizedReference.controls['rejected-with-oracle-masks'].detected, 2);
  const aneurysmPlan = plans.find((p) => p.recipe === 'aneurysm-localization-v1');
  assert.ok(aneurysmPlan);
  assert.equal(aneurysmSelection(sampleStory(aneurysmPlan, 0)).output, false);
  assert.equal(aneurysmSelection(sampleStory(aneurysmPlan, 0)).reference, false);
  for (const [scene, field, expected] of [
    ['slabs', 'slab', Array.from({ length: 12 }, (_, i) => i)],
    ['depth', 'depth', Array.from(aneurysmDepths)],
  ]) {
    const beat = aneurysmPlan.beats.find((b) => b.scene === scene),
      seen = new Set();
    for (let f = beat.startFrame; f < beat.endFrame; f++)
      seen.add(aneurysmSelection(sampleStory(aneurysmPlan, f))[field]);
    assert.deepEqual([...seen], expected);
  }
  const aneurysmReveal = aneurysmPlan.beats.find((b) => b.scene === 'reference');
  assert.equal(
    aneurysmSelection(sampleStory(aneurysmPlan, aneurysmReveal.startFrame)).reference,
    false,
  );
  assert.equal(
    aneurysmSelection(sampleStory(aneurysmPlan, aneurysmReveal.endFrame - 1)).reference,
    true,
  );
  const aneurysmPoint = aneurysmOutputs.cases.n02.answer.aneurysms[0];
  for (const id of ['n01', 'n02', 'n03']) {
    assert.equal(aneurysmOutputs.cases[id].answer.aneurysms.length, id === 'n02' ? 1 : 0);
    assert.equal(aneurysmOutputs.cases[id].trace.annotation_inventory_exposed, id === 'n03');
  }
  for (let axis = 0; axis < 3; axis++) {
    const plane = aneurysmCases.n02.views[`point-${axis}`];
    const pixel = aneurysmPixel(plane, aneurysmPoint, aneurysmCases.n02.spacing_mm);
    assert.equal(pixel.offset_mm, 0);
    assert.ok(pixel.x > 0 && pixel.x < plane.width && pixel.y > 0 && pixel.y < plane.height);
    assert.equal(pixel.x + plane.bounds[plane.u_axis * 2] - 0.5, aneurysmPoint[plane.u_axis]);
    assert.equal(plane.bounds[plane.v_axis * 2 + 1] - pixel.y - 0.5, aneurysmPoint[plane.v_axis]);
  }
  const aneurysmDistance = Math.hypot(
    ...aneurysmPoint.map(
      (p, a) =>
        (p - aneurysmReference.cases.n02.regions[0].center_ijk[a]) *
        aneurysmCases.n02.spacing_mm[a],
    ),
  );
  assert.ok(Math.abs(aneurysmDistance - aneurysmReference.n02_point_to_centroid_mm) < 1e-12);
  assert.equal(aneurysmReference.n02_inside_source_region, true);
  const slabCoverage = Array(aneurysmCases.n02.shape[2]).fill(0);
  for (let i = 0; i < 12; i++) {
    const b = aneurysmCases.n02.views[`slab-${i}`].bounds;
    for (let k = b[4]; k < b[5]; k++) slabCoverage[k]++;
  }
  assert.ok(
    slabCoverage.every((n) => n === 1),
    'Every native axial slice belongs to one slab',
  );
  for (const [key, ref] of Object.entries(aneurysmReference.views)) {
    const [id, name] = key.split('/'),
      plane = aneurysmCases[id].views[name];
    assert.ok(ref.weak.pixels <= ref.accepted.pixels);
    for (const region of [ref.weak, ref.accepted])
      for (const path of region.paths)
        for (const [x, y] of path)
          assert.ok(
            x >= 0 && y >= 0 && x <= plane.width && y <= plane.height,
            key + ' contour bounds',
          );
  }
  const calPlan = plans.find((p) => p.recipe === 'segmentation-calibration-v1');
  assert.ok(calPlan);
  const calStart = calibrationSelection(sampleStory(calPlan, 0));
  assert.equal(calStart.output, false);
  assert.equal(calStart.reveal, false);
  assert.equal(calStart.box, false);
  for (const [scene, field, expected] of [
    ['sampling', 'sample', ['pancreas_q25', 'pancreas_q50', 'pancreas_q75']],
    [
      'sensitivity',
      'sample',
      ['liver', 'kidney_right', 'gallbladder', 'pancreas', 'adrenal_gland_right', 'duodenum'].map(
        (o) => o + '_q50',
      ),
    ],
    ['duodenum', 'condition', ['tight', 'loose']],
    ['backend', 'sample', ['adrenal_gland_right_q50', 'liver_q25']],
  ]) {
    const b = calPlan.beats.find((b) => b.scene === scene),
      seen = new Set();
    for (let frame = b.startFrame; frame < b.endFrame; frame++)
      seen.add(calibrationSelection(sampleStory(calPlan, frame))[field]);
    assert.deepEqual([...seen], expected);
  }
  for (const row of calibrationReference.replays) {
    const view = calibrationSource.views[row.id],
      [x0, y0, x1, y1] = view.detail_bounds_xyxy;
    const mask = calibrationOutput.views[row.id][row.tag][row.condition];
    assert.equal(mask.pixels, row.pred_pixels);
    for (const path of mask.paths)
      for (const [x, y] of path)
        assert.ok(x >= x0 && x <= x1 && y >= y0 && y <= y1, 'Crop clips retained mask');
    assert.ok(
      Math.abs((2 * row.intersection) / (row.pred_pixels + row.gt_pixels) - row.dice) < 1e-12,
    );
  }
  for (const tag of ['sam2-mps', 'lite-mps', 'sam2-cpu'])
    for (const condition of ['tight', 'loose']) {
      const rows = calibrationReference.replays.filter(
        (r) => r.tag === tag && r.condition === condition,
      );
      const mean = rows.reduce((n, r) => n + r.dice, 0) / rows.length;
      assert.ok(Math.abs(mean - calibrationReference.aggregates[tag][condition].mean_dice) < 1e-12);
    }
  const refBeat = calPlan.beats.find((b) => b.scene === 'reference');
  assert.equal(calibrationSelection(sampleStory(calPlan, refBeat.startFrame)).reveal, false);
  assert.equal(calibrationSelection(sampleStory(calPlan, refBeat.endFrame - 1)).reveal, true);
  const v3Plan = plans.find((p) => p.recipe === 'dental-v3-v1');
  assert.ok(v3Plan);
  const v3Start = dentalV3Selection(sampleStory(v3Plan, 0));
  assert.equal(v3Start.reveal, false);
  assert.equal(v3Start.helper, false);
  assert.equal(v3Start.output, false);
  for (const [scene, field, expected] of [
    ['pulp-reach', 'stage', Array.from(dentalV3Stages)],
    ['pulp-gain', 'gainView', ['pulp-122-j43', 'pulp-122-j50']],
    ['pulp-loss', 'lossView', ['pulp-127-j156', 'pulp-127-j160', 'pulp-127-j162']],
    ['canal-crop', 'canalView', ['canal-104-k201', 'canal-104-k204', 'canal-104-k207']],
    ['canal-extent', 'projection', ['canal-4-along-i', 'canal-4-along-j', 'canal-4-along-k']],
  ]) {
    const beat = v3Plan.beats.find((b) => b.scene === scene),
      seen = new Set();
    for (let frame = beat.startFrame; frame < beat.endFrame; frame++)
      seen.add(dentalV3Selection(sampleStory(v3Plan, frame))[field]);
    assert.deepEqual([...seen], expected);
  }
  const v3Transfer = v3Plan.beats.find((b) => b.scene === 'transfer');
  assert.equal(dentalV3Selection(sampleStory(v3Plan, v3Transfer.startFrame)).transfer, 0);
  assert.equal(dentalV3Selection(sampleStory(v3Plan, v3Transfer.endFrame - 1)).transfer, 1);
  assert.equal(dentalV3Selection(sampleStory(v3Plan, v3Transfer.endFrame - 1)).reveal, false);
  assert.equal(dentalV3Outputs.registration.atlas_plane_exactly_reproduced, true);
  assert.equal(dentalV3Outputs.registration.warped_ct_plane_exactly_reproduced, true);
  assert.equal(dentalV3Outputs.registration.optimization_rerun, false);
  const reach = dentalV3Reference.pulp_stages.find((r) => r.label === 127);
  assert.ok(
    reach.after_component_filter.intersection <= reach.retained_or_geometry_eligible.intersection,
  );
  assert.ok(reach.retained_or_geometry_eligible.intersection < reach.gt_voxels_full_volume);
  assert.equal(reach.gt_voxels_in_tooth_crop, reach.gt_voxels_full_volume);
  const crop = dentalV3Reference.canal_stages.find((r) => r.label === 104);
  assert.equal(crop.gt_voxels_in_search_crop, 0);
  assert.equal(crop.final.intersection, 0);
  assert.notEqual(crop.prior.prediction_voxels, crop.final.prediction_voxels);
  const four = dentalV3Reference.metrics.map((m) => ({
    dice: m.score.per_label.find((r) => r.id === 4).dice,
    hd95: m.score.canal_surface_metrics['4'].hd95_mm,
  }));
  assert.ok(four[1].dice > four[0].dice && four[1].hd95 > four[0].hd95);
  for (let i = 0; i < 2; i++) {
    const c = dentalV3Reference.conditions[i],
      m = dentalV3Reference.metrics[i].score;
    const active = m.per_label.filter((r) => r.dice !== null);
    assert.equal(active.length, c.active_labels);
    assert.ok(
      Math.abs(active.reduce((sum, r) => sum + r.dice, 0) / active.length - c.original_macro_dice) <
        1e-12,
    );
  }
  const v2Plan = plans.find((p) => p.recipe === 'dental-v2-v1');
  assert.ok(v2Plan);
  const v2Start = dentalV2Selection(sampleStory(v2Plan, 0));
  assert.equal(v2Start.reveal, false);
  assert.equal(v2Start.helper, false);
  assert.equal(v2Start.output, false);
  for (const [scene, field, expected] of [
    ['pulp-clip', 'stage', Array.from(dentalV2Stages)],
    ['pulp-contents', 'pulpId', [116, 131]],
    ['canals', 'canalView', ['canals-145', 'canals-205']],
    ['small-canals', 'canalId', [103, 104]],
  ]) {
    const beat = v2Plan.beats.find((b) => b.scene === scene),
      seen = new Set();
    for (let frame = beat.startFrame; frame < beat.endFrame; frame++)
      seen.add(dentalV2Selection(sampleStory(v2Plan, frame))[field]);
    assert.deepEqual([...seen], expected);
  }
  const transfer = v2Plan.beats.find((b) => b.scene === 'transfer');
  assert.equal(dentalV2Selection(sampleStory(v2Plan, transfer.startFrame)).transfer, 0);
  assert.equal(dentalV2Selection(sampleStory(v2Plan, transfer.endFrame - 1)).transfer, 1);
  assert.equal(dentalV2Selection(sampleStory(v2Plan, transfer.endFrame - 1)).reveal, false);
  assert.equal(dentalV2Outputs.registration.atlas_plane_exactly_reproduced, true);
  const {
    before_true_overlap: before,
    after_true_overlap: after,
    removed_true_pulp_voxels: removed,
  } = dentalV2Reference.clipping;
  assert.equal(
    before - removed,
    after,
    'Saved exclusion preserves exact reference-retention accounting',
  );
  for (let i = 0; i < 2; i++) {
    const c = dentalV2Reference.conditions[i],
      m = dentalV2Reference.metrics[i].score;
    const active = m.per_label.filter((r) => r.dice !== null);
    assert.equal(active.length, c.active_labels);
    assert.ok(
      Math.abs(active.reduce((sum, r) => sum + r.dice, 0) / active.length - c.original_macro_dice) <
        1e-12,
    );
    const common = c.common_label_set.map((id) => m.per_label.find((r) => r.id === id).dice || 0);
    assert.ok(
      Math.abs(
        common.reduce((a, b) => a + b, 0) / common.length - c.posthoc_common_label_macro_dice,
      ) < 1e-12,
    );
    const detected = c.tooth_matches.filter((r) => r.dice >= 0.5);
    assert.equal(detected.length, c.identity_counts.detected);
    assert.equal(
      detected.filter((r) => r.correct_fdi).length,
      c.identity_counts.correct_among_detected,
    );
  }
  const { ctOrganSelection, ctOrganSource, ctOrganOutputs, ctOrganReference } =
    await loadFrontend('expansion_fixture.mjs');
  const organPlan = plans.find((p) => p.recipe === 'ct-organ-v1');
  assert.ok(organPlan);
  assert.equal(ctOrganSelection(sampleStory(organPlan, 0)).output, false);
  assert.equal(ctOrganSelection(sampleStory(organPlan, 0)).reveal, false);
  for (const [scene, expected] of [
    ['polygon', [235, 236, 237, 238, 239, 240]],
    ['tool', [235, 236, 237, 238, 239, 240]],
    ['inventory', [1, 2, 3, 4, 5, 6, 7, 8, 9, 10]],
    ['regressions', [4, 7, 8]],
  ]) {
    const b = organPlan.beats.find((b) => b.scene === scene),
      seen = new Set();
    for (let frame = b.startFrame; frame < b.endFrame; frame++) {
      const v = ctOrganSelection(sampleStory(organPlan, frame));
      seen.add(['tool', 'polygon'].includes(scene) ? v.method.k : v.id);
    }
    assert.deepEqual([...seen], expected);
  }
  assert.deepEqual(
    Array.from(ctOrganOutputs.methods, (m) => m.polygon_explicit),
    [true, false, false, false, false, true],
  );
  assert.deepEqual(
    Array.from(ctOrganOutputs.methods, (m) => m.box_explicit),
    [true, false, false, false, false, true],
  );
  for (const m of ctOrganOutputs.methods) {
    const b = ctOrganSource.views[`method-${m.k}`].bounds_ij;
    assert.ok(Math.abs(m.box[0] + b[0][0] - 0.5 - m.native_image_box_xyxy[0]) < 1e-10);
    assert.ok(Math.abs(m.box[1] + 265 - b[1][1] - 0.5 - m.native_image_box_xyxy[1]) < 1e-10);
    assert.ok(m.tool_candidate.length && m.raw_polygon.length);
    const plane = ctOrganSource.views[`method-${m.k}`];
    for (const layer of [m.raw_polygon, m.tool_candidate, m.baseline_final, m.tool_final])
      for (const contour of layer)
        for (const [x, y] of contour)
          assert.ok(
            x > 0 && x < plane.width && y > 0 && y < plane.height,
            'method contour clipped by crop',
          );
    assert.ok(
      m.box[0] > 0 &&
        m.box[1] > 0 &&
        m.box[0] + m.box[2] < plane.width &&
        m.box[1] + m.box[3] < plane.height,
      'method prompt clipped by crop',
    );
  }
  const metrics = ctOrganReference.metrics;
  assert.equal(metrics.medium.per_label.length, 10);
  assert.equal(
    metrics.tool.per_label.filter((r, i) => r.dice > metrics.medium.per_label[i].dice).length,
    7,
  );
  assert.equal(ctOrganReference.overlap_voxels, 57);
  for (const m of Object.values(metrics))
    assert.ok(
      Math.abs(m.per_label.reduce((s, r) => s + r.dice, 0) / 10 - m.semantic_macro_dice) < 1e-12,
    );
  assert.equal(ctOrganReference.matched_macro.authored_polygon.n, 119);
  assert.equal(ctOrganReference.matched_macro.interpolated_shape.n, 372);
  const landmarkPlan = plans.find((p) => p.recipe === 'named-landmarks-v1');
  assert.ok(landmarkPlan);
  assert.equal(landmarkSelection(sampleStory(landmarkPlan, 0)).reveal, false);
  assert.equal(landmarkSelection(sampleStory(landmarkPlan, 0)).output, false);
  const partial = landmarkOutputs.partial;
  assert.equal(partial.sol.T5.status, 'out_of_fov');
  assert.equal(partial.sol.T5.ijk, null);
  assert.equal(landmarkReference.points.partial.T5.status, 'observed');
  assert.equal(landmarkReference.points.partial.T4.status, 'out_of_fov');
  const p = partial.terra.T4.ijk;
  const q = landmarkReference.points.partial.T5.ijk;
  const wp = landmarkWorld('partial', p),
    wq = landmarkWorld('partial', q);
  assert.ok(Math.abs(Math.hypot(...wp.map((v, i) => v - wq[i])) - 2.14) < 0.005);
  for (const plane of landmarkSource.views['partial-T5']) {
    const projected = landmarkProjection(plane, 'partial', p);
    const u = (projected.u - 0.5) * plane.step + plane.origin_uv[0];
    const v = (plane.height - projected.v - 0.5) * plane.step + plane.origin_uv[1];
    assert.ok(Math.abs(u - p[plane.u_axis]) < 1e-10);
    assert.ok(Math.abs(v - p[plane.v_axis]) < 1e-10);
    assert.equal(
      projected.offset,
      (p[plane.axis] - plane.index) * landmarkSource.cases.partial.spacing[plane.axis],
    );
  }
  const grade = landmarkReference.grades.partial.sol;
  assert.equal(grade.score.localized_visible, 12);
  assert.equal(grade.score.missed_visible, 1);
  assert.equal(grade.success_counts['5'], 4);
  const sweepBeat = landmarkPlan.beats.find((b) => b.scene === 'search');
  const visitedSlices = new Set();
  for (let frame = sweepBeat.startFrame; frame < sweepBeat.endFrame; frame++) {
    const state = landmarkSelection(sampleStory(landmarkPlan, frame));
    assert.equal(state.output, false);
    assert.equal(state.reveal, false);
    visitedSlices.add(state.planes[0].index);
  }
  assert.deepEqual(
    [...visitedSlices],
    Array.from(landmarkSource.views['partial-sweep'], (p) => p.index),
  );
  const baseline = JSON.parse(
    fs.readFileSync(path.join(__dirname, 'fixtures/story-baseline.json')),
  );
  for (const witness of baseline.stories)
    assert.ok(
      plans.some((plan) => plan.id === witness.id),
      'Missing original story: ' + witness.id,
    );
  let frames = 0,
    native = 0;
  for (const plan of plans) {
    const snapshots = Array.from({ length: plan.durationFrames }, (_, frame) =>
      JSON.stringify(sampleStory(plan, frame)),
    );
    const witness = baseline.stories.find((s) => s.id === plan.id);
    if (witness) {
      assert.equal(plan.source_sha256, witness.source_sha256);
      const oldStates = snapshots.map((value) => {
        const state = JSON.parse(value);
        delete state.operation;
        delete state.showDeformedTarget;
        return state;
      });
      assert.equal(
        crypto.createHash('sha256').update(JSON.stringify(oldStates)).digest('hex'),
        witness.state_sha256,
        plan.id + ' pre-refactor state witness',
      );
    }
    const renamed = structuredClone(plan);
    renamed.id = 'renamed-story';
    renamed.beats.forEach((beat, i) => {
      beat.id = `renamed-${i}`;
    });
    assert.equal(
      JSON.stringify(storyPresentation(plan)),
      JSON.stringify(storyPresentation(renamed)),
    );
    for (const beat of plan.beats) {
      const original = { ...sampleStory(plan, beat.endFrame - 1), beatId: null };
      const other = { ...sampleStory(renamed, beat.endFrame - 1), beatId: null };
      assert.equal(JSON.stringify(original), JSON.stringify(other), plan.id + ' rename semantics');
    }
    frames += snapshots.length;
    for (const frame of [plan.durationFrames - 1, 0, ...plan.beats.map((b) => b.startFrame), 17]) {
      const state = sampleStory(plan, frame);
      assert.equal(JSON.stringify(state), snapshots[frame]);
      assert.ok(Object.isFrozen(state));
      assert.equal(state.recipe, plan.recipe);
    }
    assert.throws(() => sampleStory(plan, 1.5));
    // Native trace geometry lives in the composed reader, whose lifecycle is exercised
    // by native_trace_matrix.mts. It is not a legacy nativeFactory prefab.
    if (isPlanarStory(plan) || plan.recipe === 'native-trace-v1') continue;
    native++;
    const parent = new Group(),
      content = nativeFactory(plan)(parent);
    assert.equal(parent.children.length, 1);
    for (const beat of plan.beats) content.update(sampleStory(plan, beat.endFrame - 1));
    const geometries = new Set(),
      materials = new Set(),
      textures = new Set();
    parent.traverse((o) => {
      if (o.geometry) geometries.add(o.geometry);
      if (o.material) materials.add(o.material);
      if (o.material?.map) textures.add(o.material.map);
    });
    let disposed = 0;
    for (const resource of [...geometries, ...materials, ...textures])
      resource.addEventListener('dispose', () => disposed++);
    content.dispose();
    content.dispose();
    assert.equal(parent.children.length, 0);
    assert.equal(disposed, geometries.size + materials.size + textures.size);
    assert.throws(() => content.update(sampleStory(plan, 0)));
  }
  const airwayPlan = plans.find((p) => p.recipe === 'airway-repair-v1');
  const airwayState = (scene, end = false) => {
    const b = airwayPlan.beats.find((b) => b.scene === scene);
    return sampleStory(airwayPlan, end ? b.endFrame - 1 : b.startFrame);
  };
  assert.equal(airwayReveal(airwayState('inputs')), false);
  assert.equal(airwayReturned(airwayState('inputs')), false);
  assert.equal(airwayReturned(airwayState('repair')), false);
  assert.equal(airwayReturned(airwayState('repair', true)), true);
  assert.equal(airwayReveal(airwayState('reference')), false);
  assert.equal(airwayReveal(airwayState('reference', true)), true);
  assert.equal(airwayReveal(airwayState('controls')), false);
  assert.equal(airwayCaseIndex(airwayState('controls')), 1);
  assert.equal(airwayCaseIndex(airwayState('controls', true)), 2);
  assert.equal(airwaySliceIndex(airwayState('inspect')), 0);
  assert.equal(airwaySliceIndex(airwayState('inspect', true)), 8);
  assert.equal(airwayAngleIndex(airwayState('cpr')), 0);
  assert.equal(airwayAngleIndex(airwayState('cpr', true)), 7);
  assert.equal(airwayRouteIndex(airwayState('route', true)), airwayOutput[0].route.length - 1);
  assert.deepEqual(airwayBounds(0), airwayBounds(2));
  for (let i = 0; i < 3; i++) {
    const c = airwayCases[i],
      out = airwayOutput[i];
    const distance = (a, b) => Math.hypot(...a.map((v, k) => v - b[k]));
    assert.ok(
      Math.abs(distance(...c.anchors) - distance(...c.anchors.map((p) => airwayDisplay(p, i)))) <
        1e-10,
      'Display rotation preserves physical distance',
    );
    for (const p of c.sections) {
      const a = Math.hypot(...p.dx_world_mm),
        b = Math.hypot(...p.dy_world_mm);
      assert.ok(a > 0 && b > 0);
      assert.ok(Math.abs(p.dx_world_mm.reduce((v, x, j) => v + x * p.dy_world_mm[j], 0)) < 1e-12);
      assert.equal(atob(p.gray_u8).length, p.width * p.height);
    }
    for (const angle of out.cpr) {
      assert.equal(angle.display_arc_mm.length, 2 * angle.arc_mm.length - 1);
      assert.equal(angle.display_arc_mm[0], angle.arc_mm[0]);
      assert.equal(angle.display_arc_mm.at(-1), angle.arc_mm.at(-1));
      const edges = airwayCPRRowEdges(angle.arc_mm);
      for (let j = 0; j < angle.arc_mm.length; j++) {
        assert.ok(edges[j] < angle.arc_mm[j] && edges[j + 1] > angle.arc_mm[j]);
        if (j) assert.equal(edges[j], (angle.arc_mm[j - 1] + angle.arc_mm[j]) / 2);
      }
      assert.equal(angle.offsets_mm[0], -8);
      assert.equal(angle.offsets_mm.at(-1), 8);
      assert.equal(angle.sampling_edges.length, out.route.length);
      for (let j = 0; j < out.route.length; j++) {
        const [a, b] = angle.sampling_edges[j];
        assert.ok(Math.abs(distance(a, b) - 16) < 1e-9, 'CPR ribbon spans actual physical offsets');
        assert.ok(
          distance(
            a.map((v, k) => (v + b[k]) / 2),
            out.route[j],
          ) < 1e-9,
          'CPR centre matches saved route',
        );
      }
    }
    if (i) {
      assert.equal(airwayReference[i].connectivity.added, 0);
      assert.equal(airwayReference[i].connectivity.after.anchors_connected, true);
      assert.deepEqual(
        Array.from(airwayReference[i].connectivity.after.anchors_in_largest_component),
        [false, false],
      );
    }
  }
  const analysisPlan = plans.find((p) => p.recipe === 'registration-analysis-v1');
  assert.equal(analysisRevealed(sampleStory(analysisPlan, 0)), false);
  assert.equal(
    analysisRevealed(sampleStory(analysisPlan, analysisPlan.beats[1].endFrame - 1)),
    true,
  );
  assert.ok(Math.abs(supportRows(0)[3].distance - 18.99374121165789) < 1e-10);
  assert.ok(supportRows(1).every((r) => r.distance === 0));
  assert.ok(supportRows(0.5).every((r, i) => r.distance <= supportRows(0)[i].distance));
  const fullCurve = objectiveSamples('q01', 1);
  assert.equal(fullCurve.length, 101);
  assert.equal(fullCurve[0].t, 0);
  assert.equal(fullCurve[100].t, 1);
  assert.ok(Math.abs(fullCurve[0].score - 0.2691879476) < 1e-9);
  assert.ok(Math.abs(fullCurve[100].score - 0.5876808912) < 1e-9);
  assert.equal(JSON.stringify(objectiveSamples('q01', 0)), JSON.stringify([fullCurve[0]]));
  const revisedPlan = plans.find((p) => p.recipe === 'longitudinal-ct-revised-v1');
  assert.ok(revisedPlan && isPlanarStory(revisedPlan));
  assert.equal(revisedReference(sampleStory(revisedPlan, 0)), false);
  assert.equal(revisedOutput(sampleStory(revisedPlan, 0)), false);
  assert.deepEqual(
    Array.from(revisedSource.overview, (v) => v.spacing_mm[2]),
    [3, 3, 2, 2.5],
  );
  assert.deepEqual(
    [0, 0.34, 0.67, 1].map((v) => revisedIndex(v)),
    [0, 1, 2, 2],
  );
  assert.deepEqual(
    Array.from(revisedViews[0].partition, (v) => v.k),
    [108, 116, 120],
  );
  assert.deepEqual(
    Array.from(revisedViews[3].new_focus, (v) => v.k),
    [527, 529, 531],
  );
  assert.equal(
    JSON.stringify(recoveredIdentities('case2-image')),
    JSON.stringify(recoveredIdentities('case2-context')),
  );
  assert.deepEqual(Array.from(recoveredIdentities('case2-image')), [
    'baseline:4',
    'followup:13',
    'followup:4',
  ]);
  for (const c of ['case2-image', 'case2-context']) {
    assert.deepEqual(
      Array.from(sizeSummary(c), (r) => [r.total, r.matched]),
      [
        [11, 0],
        [9, 1],
        [2, 2],
      ],
    );
    const m = revisedRef.results[c].metrics;
    assert.equal(m.association.events_conditional_on_detection.eligible_gt_groups, 2);
    assert.equal(m.association.events_conditional_on_detection.total_gt_groups, 15);
  }
  for (const [i, v] of revisedViews.entries()) {
    if (!v.excluded) continue;
    const p = ctNativePoint(v.excluded.reported_point_ijk, v.excluded);
    assert.ok(p.every((x) => x >= 0 && x < 256));
    assert.equal(
      v.excluded.fov_mm,
      v.excluded.width_pixels * revisedSource.overview[i].spacing_mm[0],
    );
    assert.deepEqual(Array.from(ctNativePoint(v.excluded.origin_ij, v.excluded)), [0, 0]);
  }
  for (const point of revisedRef.point_checks) {
    assert.equal(point.reference_id, 2);
    assert.equal(point.context_mask_at_point, 0);
  }
  const satellite = revisedRef.instances.find(
    (v) => v.case === 'case2' && v.visit === 'followup' && v.id === 13,
  );
  assert.deepEqual(
    Array.from(satellite.components_6).sort((a, b) => a - b),
    [1, 1207],
  );
  const decisionBeat = revisedPlan.beats.find((b) => b.scene === 'decisions');
  assert.equal(revisedReference(sampleStory(revisedPlan, decisionBeat.startFrame)), false);
  assert.equal(revisedOutput(sampleStory(revisedPlan, decisionBeat.startFrame)), true);
  assert.equal(revisedReference(sampleStory(revisedPlan, decisionBeat.endFrame - 1)), true);
  const mriPlan = plans.find((p) => p.recipe === 'longitudinal-mri-v1');
  assert.ok(mriPlan && isPlanarStory(mriPlan));
  assert.equal(mriShowReference(sampleStory(mriPlan, 0)), false);
  assert.equal(mriShowOutput(sampleStory(mriPlan, 0)), false);
  assert.deepEqual(
    Array.from(mriSource.cases, (c) => c.frames),
    [1288, 2936, 1930],
  );
  assert.deepEqual(Array.from(mriP02.citation.voxel), [386, 155, 84]);
  assert.deepEqual([0, 0.3, 0.6, 1].map(mriPhaseIndex), [0, 1, 2, 3]);
  assert.equal(percentChange(0, 1), null);
  assert.equal(mriRef.clinical_success_rate, null);
  assert.equal(
    mriRef.answers[1].assessment.comparison.size_measurements_mm[1].longest_diameter_mm,
    null,
  );
  for (const method of mriP03.methods) {
    const [first, second] = method.visits;
    assert.ok(
      Math.abs(percentChange(first.diameter_mm, second.diameter_mm) - method.change_percent) <
        1e-10,
    );
    for (const v of method.visits) {
      assert.equal(v.phase, 0, 'Separate P03 acquisition phases are 3D files');
      const box = projectedMethodBox(v),
        edge = v.method.bbox_convention === 'voxel edges' ? 1 : 0;
      assert.ok(box.x >= 0 && box.y >= 0 && box.x + box.width <= 120 && box.y + box.height <= 120);
      assert.equal(box.width, v.bbox_native_max[0] - v.bbox_native_min[0] + edge);
      assert.ok(Math.abs(Math.max(...v.bbox_mm) - v.diameter_mm) < 1e-10);
    }
  }
  for (const scene of ['phases', 'sequences', 'reference', 'forecast']) {
    const b = mriPlan.beats.find((b) => b.scene === scene);
    assert.ok(mriShowReference(sampleStory(mriPlan, b.endFrame - 1)));
  }
  assert.deepEqual(
    Array.from(mriRef.cases, (c) => Math.sign(c.ftv_change_percent)),
    [-1, -1, 1],
  );
  const resectPlan = plans.find((p) => p.recipe === 'resect-correspondence-v1');
  assert.ok(isPlanarStory(resectPlan));
  const resectStart = sampleStory(resectPlan, 0);
  assert.equal(resectReveal(resectStart), false);
  assert.equal(resectTeachingOutput(resectStart), null);
  const rb = resectPlan.beats.find((b) => b.scene === 'reference');
  assert.equal(resectReveal(sampleStory(resectPlan, rb.startFrame)), false);
  assert.equal(resectReveal(sampleStory(resectPlan, rb.endFrame - 1)), true);
  const outputControl = resectTeachingOutput(sampleStory(resectPlan, rb.endFrame - 1));
  const affine = resectCase.modalities.us.affine;
  const mapped = affine
    .slice(0, 3)
    .map(
      (row) =>
        row[3] + row.slice(0, 3).reduce((sum, v, i) => sum + v * outputControl.us_voxel_ijk[i], 0),
    );
  assert.ok(mapped.every((v, i) => Math.abs(v - resectCase.query_world_mm[i]) < 1e-10));
  assert.equal(outputControl.confidence, 0);
  for (const key of ['mri', 'us'])
    for (const plane of resectCase.modalities[key].ras) {
      const projected = resectProjection(plane, resectCase.query_world_mm);
      assert.ok(
        Math.abs(projected.u - 48) < 1e-10 &&
          Math.abs(projected.v - 48) < 1e-10 &&
          Math.abs(projected.normal_mm) < 1e-10,
      );
      const target = resectProjection(plane, resectReference[1].target_world_mm);
      const distance = Math.hypot((target.u - 48) * 0.5, (target.v - 48) * 0.5, target.normal_mm);
      assert.ok(Math.abs(distance - resectReference[1].initial_error_mm) < 1e-10);
    }
  const oblique = { origin_world_mm: [1, 2, 3], dx_world_mm: [1, 0, 0], dy_world_mm: [0.5, 1, 0] };
  const projected = resectProjection(oblique, [6, 6, 5]);
  assert.ok(
    Math.abs(projected.u - 3) < 1e-10 &&
      Math.abs(projected.v - 4) < 1e-10 &&
      Math.abs(projected.normal_mm - 2) < 1e-10,
  );
  assert.equal(resectSweepIndex(-1), 0);
  assert.equal(resectSweepIndex(0.5), 6);
  assert.equal(resectSweepIndex(2), 12);
  assert.equal(
    resectReveal(sampleStory(resectPlan, 0)),
    false,
    'Reverse seek hides manual references',
  );
  const respiratoryPlan = plans.find((p) => p.recipe === 'respiratory-v1');
  assert.ok(
    respiratoryRows(sampleStory(respiratoryPlan, 0)).every(
      (r) => r.point === null && r.reference === null,
    ),
  );
  const referenceBeat = respiratoryPlan.beats.find((b) => b.scene === 'reference');
  assert.ok(
    respiratoryRows(sampleStory(respiratoryPlan, referenceBeat.startFrame)).every(
      (r) => r.point && !r.reference,
    ),
  );
  assert.equal(
    respiratoryRows(sampleStory(respiratoryPlan, referenceBeat.endFrame - 1)).filter(
      (r) => r.error > 5,
    ).length,
    1,
  );
  assert.ok(Math.abs(q06Error - 6.411513081948768) < 1e-12);
  for (const view of Object.values(respiratory.views)) {
    for (const [i, uv] of view.pixels_uv.entries()) {
      const world = planePoint(view.plane, ...uv);
      assert.ok(world.every((v, j) => Math.abs(v - view.source_world_mm[i][j]) < 1e-10));
      assert.ok(planePixels(view.plane, world).every((v, j) => Math.abs(v - uv[j]) < 1e-10));
    }
  }
  const parentCT = new Group(),
    ct = nativeFactory(respiratoryPlan)(parentCT);
  ct.update(sampleStory(respiratoryPlan, referenceBeat.endFrame - 1));
  const revealedCT = [];
  parentCT.traverse((o) => {
    if (o.isLine && o.visible) revealedCT.push(o);
  });
  assert.equal(revealedCT.length, 4, 'Residual and three radius circles');
  ct.update(sampleStory(respiratoryPlan, 0));
  assert.ok(
    revealedCT.every((o) => !o.visible),
    'Reverse seek removes reference geometry',
  );
  ct.dispose();
  const full = traceEdges(1);
  const mixed = plans.find((plan) => plan.recipe === 'mixed-tissue-v1');
  assert.ok(mixed, 'Exercise the mixed-tissue reference boundary');
  const noReference = mixedTissueView(sampleStory(mixed, 0));
  assert.equal(noReference.referenceVisible, false);
  assert.equal(noReference.witnessVisible, false);
  const planeSweep = mixed.beats.find(
    (b) => b.channels.plane[0] === 0 && b.channels.plane[1] === 1,
  );
  const planeFrames = new Map();
  for (let frame = planeSweep.startFrame; frame < planeSweep.endFrame; frame++) {
    const plane = mixedTissueView(sampleStory(mixed, frame)).slice.plane;
    planeFrames.set(plane, (planeFrames.get(plane) ?? 0) + 1);
  }
  assert.equal(planeFrames.size, 3);
  assert.ok(
    [...planeFrames.values()].every((count) => count >= 24),
    'Every inspection plane must hold for at least one second',
  );
  for (const beat of mixed.beats) {
    const view = mixedTissueView(sampleStory(mixed, beat.endFrame - 1));
    assert.equal(view.referenceVisible, beat.channels.reference[1] > 0);
    assert.equal(view.witnessVisible, beat.channels.witness[1] > 0);
  }
  for (const slice of mixedTissue.slices) {
    const [x, y] = slice.witness_pixel.map((v) => v - 0.5);
    const lps = slice.pixel_center_origin_lps_mm.map(
      (v, j) => v + x * slice.pixel_dx_lps_mm[j] + y * slice.pixel_dy_lps_mm[j],
    );
    assert.ok(Math.hypot(...lps.map((v, j) => v - mixedTissue.witness_lps_mm[j])) < 1e-8);
    assert.ok(
      slice.region_cells.includes('M74,74h1v1h-1z'),
      'Witness must lie in displayed reference',
    );
  }
  const identity = plans.find((plan) => plan.recipe === 'anatomy-identity-v1');
  assert.ok(identity, 'Exercise supplied-object identity semantics');
  for (const beat of identity.beats.filter((beat) => beat.channels.reveal[1] === 0)) {
    const rows = identityRows(sampleStory(identity, beat.endFrame - 1));
    assert.ok(
      rows.every((row) => row.label === null),
      'No names before the reveal',
    );
    assert.equal(rows.filter((row) => row.selected).length, 1);
  }
  const identityEnd = identityRows(sampleStory(identity, identity.durationFrames - 1));
  assert.equal(new Set(identityEnd.map((row) => row.objectId)).size, 7);
  assert.equal(new Set(identityEnd.map((row) => row.label)).size, 7);
  assert.ok(identityEnd.every((row) => row.label && /^T\d\d$/.test(row.objectId)));
  assert.equal(full.length, 3);
  for (const { edge, points } of full) assert.equal(points.length, edge.points.length);
  assert.equal(new Set(graph.edges.map((e) => e.id)).size, 7);
  assert.ok(residualM(3) < 1e-12 && residualM(4) < 1e-12);
  assert.equal(JSON.stringify(level0Point([70, 110])), JSON.stringify([2680, 2040]));
  assert.equal(JSON.stringify(level0Point([0, 0])), JSON.stringify([2400, 1600]));
  console.log(
    `PASS: ${plans.length} stories / ${frames} deterministic frames / ${native} native lifetimes; connected trace and held-out rigid witnesses`,
  );
})().catch((error) => {
  console.error(error);
  process.exitCode = 1;
});
