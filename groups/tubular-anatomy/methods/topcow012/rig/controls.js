function pathsFor(k) {
  let list = [];
  for (let m of ['mr', 'ct']) {
    if (k === 3)
      DATA[m].arms.forEach((points, z) =>
        list.push({ m, i: 100 + z, arm: true, points, label: name[m] + ' · P1 path ' + (z + 1) }),
      );
    (DATA[m].paths[k] || []).forEach((points, i) =>
      list.push({
        m,
        i,
        points,
        label:
          name[m] +
          ' · ' +
          (i === 0 ? 'main track' : 'piece ' + (i + 1)) +
          ' · ' +
          Math.round(points.slice(1).reduce((n, p, j) => n + dist(p, points[j]), 0)) +
          ' mm',
      }),
    );
  }
  return list;
}
function choose(k, opt = {}) {
  if (!hasData) return;
  active = k;
  slot = opt.slot || '';
  site = opt.site || null;
  story = opt.story || 'browse';
  $('vessels').value = k;
  paths = pathsFor(k);
  const noPath = !paths.length;
  if (noPath) {
    paths = [{ m: 'ct', i: -1, points: [], label: 'No guide' }];
  }
  $('pathSelect').innerHTML = paths
    .map((p, i) => '<option value="' + i + '">' + p.label + '</option>')
    .join('');
  let target = opt.at || null,
    m = opt.m || paths[0].m;
  let p =
    paths.find((q) => q.m === m && q.i === (opt.i ?? 0)) || paths.find((q) => q.m === m) || paths[0];
  if (opt.closest && target && !noPath) {
    let best = Infinity;
    for (let q of paths)
      if (q.m === m && !q.arm) {
        let dd = Math.min(...q.points.map((z) => dist(shift(z, m), target)));
        if (dd < best) {
          best = dd;
          p = q;
        }
      }
  }
  if (noPath) {
    let where = k === 8 ? [112, 151, 111] : k === 31 ? [112, 138, 121] : [139, 128, 120];
    target = scene('ct', where);
    paths[0].points = [target];
  }
  setTrack(p.m, p.i, target, !!opt.exact);
  document.querySelector('.track').hidden = noPath;
  if (!opt.preserve) {
    mode = !DATA.ct.objs[k] && DATA.mr.objs[k] ? 2 : 0;
    press('sources', mode);
    $('scope').value = opt.scope || 'local';
    $('fov').value = opt.field || (k === 3 || k === 9 || k === 10 ? '28' : '46');
    orient = opt.orientation || 0;
    press('orient', orient);
    cameraReset();
  } else queueModel();
  if (!noPath) makeChart();
  else cachePlot = null;
  sync();
}
function jump(key) {
  if (key === 'gap')
    choose(1, { slot: key, story: 'gap', at: scene('ct', [137, 168, 94]), m: 'mr', field: '46' });
  if (key === 'cta') jumpSite(sites[2]);
  if (key === 'mra') jumpSite(sites[5]);
  if (key === 'p1') choose(3, { i: 101, m: 'mr', slot: key, story: 'p1', field: '16', orientation: 2 });
  if (key === 'r') choose(8, { slot: key, story: 'empty', field: '46' });
  if (key === 'all')
    choose(1, {
      slot: key,
      scope: 'whole',
      story: 'whole',
      at: scene('ct', [137, 168, 94]),
      m: 'mr',
      field: '85',
    });
}
function jumpSite(t) {
  choose(t.id, {
    m: t.m,
    slot: t.n === 3 ? 'cta' : t.n === 6 ? 'mra' : '',
    site: t,
    story: 'site',
    at: scene(t.m, t.location),
    exact: true,
    closest: true,
    field: '28',
  });
}
function sync() {
  if (!hasData) return;
  for (let m of mods) paintSection(m);
  if (!document.querySelector('.track').hidden) paintChart();
  queueModel();
  let ct = ijk('ct', focus),
    mr = ijk('mr', focus),
    idC = maskAt('ct', ...ct),
    idM = maskAt('mr', ...mr),
    F = drift(focus),
    gap = active === 1 && ct[2] >= 86.5 && ct[2] < 100.5;
  let present = [idC === active, idM === active],
    missing = [idC, idM].some((x) => x < 0);
  let status = missing
    ? 'Outside common field'
    : present[0] && present[1]
      ? 'Both masks here'
      : present[0]
        ? 'CTA mask only'
        : present[1]
          ? 'MRA mask only'
          : 'Neither mask here';
  let head = longName(active),
    text =
      'The cursor samples the same physical location. Follow the guide or click either scan to move off it.';
  if (missing && !site) {
    text = 'One volume ends here. No cross-scan absence can be inferred.';
  } else if (site) {
    status =
      name[site.m] + ' · ' + (site.grade === 'severe' ? 'Severe ' + site.percent + '%' : 'Occlusion');
    text =
      'Site ' +
      site.n +
      ' · ' +
      name[site.m] +
      ' voxel (' +
      site.location.join(', ') +
      '). ' +
      (site.grade === 'severe'
        ? site.d_normal + ' → ' + site.d_stenosis + ' mm in the reference.'
        : site.offset
          ? 'Nearest matching voxel center is ' + site.offset + ' mm away.'
          : 'Published point inside the mask.') +
      (site.n === 5 ? ' At scan boundary.' : '') +
      (missing ? ' Outside the other scan.' : '');
  } else if (active === 1) {
    if (gap) {
      status = present[1] ? 'CTA gap · MRA labeled' : 'CTA gap';
      text =
        'CTA slices 87–100 lack a basilar label. The MRA guide follows the trunk through this interval.';
    } else
      text =
        'Two separate CTA pieces and one continuous MRA label. Choose the MRA main track to cross the gap.';
  } else if (active === 24) {
    text =
      'Severe stenosis is marked at different positions. The same grade does not establish a matching lesion.';
  } else if (active === 3) {
    text =
      'Both companion graphs flag a split and rejoining left P1. Select a P1 path to inspect its course.';
  } else if (active === 8) {
    status = 'Unlabeled in both';
    text =
      'No right Pcom in either reference. This is a review region only. No centerline or diameter is assumed.';
  } else if (path.i === -1) {
    status = 'No guide available';
    text =
      'No navigable mask on this scan pair. The cursor is a review location in the corresponding region.';
  } else if (!DATA.ct.objs[active] && DATA.mr.objs[active]) {
    text =
      'Only MRA carries this named label. The mapped CTA region is available for review without adding a CTA connection.';
  }
  if (!missing && !site && gap && path.m === 'ct')
    text = 'CTA slices 87–100 lack a basilar label. The two components have separate guides.';
  if (!missing && story === 'whole')
    text = 'Select any rendered artery to inspect the nearest point on its guide in both scans.';
  $('headline').textContent = head;
  $('story').textContent = text;
  $('badge').textContent = status;
  $('badge').className = 'flag' + (!site && !gap && !missing ? ' neutral' : '');
  $('drift').textContent = F.toFixed(2) + ' mm';
  $('fitBox').title =
    'Distance between alternative registrations at this MRA coordinate. Not an error bound.';
  const sym =
    mode === 0
      ? legend(col.ct, 'CTA') + legend(col.mr, 'MRA overlay')
      : legend(col[mainSource()], name[mainSource()]);
  $('modelLegend').innerHTML =
    sym +
    legend('#8ba4c5', mode === 2 ? 'MRA context' : 'CTA context') +
    ($('pins').checked
      ? '<span><i class="pin"></i>Occlusion</span><span><i class="pin sev"></i>Severe</span>'
      : '') +
    (path.arm
      ? '<span>White line · ' + name[path.m] + ' P1 path</span>'
      : path.i !== -1 && $('ghostGuide').checked
        ? '<span>White dashes · ' + name[path.m] + ' guide</span>'
        : '');
  $('scanHint').textContent =
    (orient === 3
      ? 'Guide-normal plane · u/v local axes'
      : 'Shared ' + ['axial', 'coronal', 'sagittal'][orient] + ' plane') +
    ' · ' +
    ($('mask').checked ? 'Solid outlines = selected mask. ' : '') +
    (displaced ? 'Cursor off guide. ' : '') +
    'Click either scan to reposition.';
  $('snap').disabled = path.i === -1;
  $('scope').options[2].disabled = path.i === -1;
  $('ghostGuide').disabled = path.i === -1 || !!path.arm;
  $('orient').children[3].disabled = path.i === -1;
  [...document.querySelectorAll('[data-go]')].forEach((el) => tag(el, slot === el.dataset.go));
  [...$('gradeList').children].forEach((e, i) => tag(e, i + 1 === site?.n));
  $('readTitle').textContent =
    active === 1
      ? 'The lower trunk and the tip answer different questions'
      : active === 24
        ? 'Alignment matters most away from the fitted landmarks'
        : active === 3
          ? 'Branch identity needs its own evidence'
          : 'One name can have different coverage';
  $('readText').textContent =
    active === 1
      ? 'The extended CTA mask stops at k 86 and resumes at k 101. The CTA grade points are at k 86 and k 104. They do not establish two separate clots. A continuous MRA guide is useful for sampling this interval without joining the two CTA pieces.'
      : active === 24
        ? 'The two severe points lie about 29 mm apart under both fits. The distance from the severe MRA point to the CTA k 0 marker changes from 3.09 to 15.80 mm. Switch registration to inspect this dependence.'
        : active === 3
          ? 'The three graph paths share anatomy. Select a P1 path to show it in white alongside the other two muted paths. Path numbers are local identifiers. A second scan can support the variant without resolving every tiny limb.'
          : 'A class label can be missing because of anatomy, visibility, field of view or annotation scope. A shared name alone cannot establish correspondence.';
}
function setupControls() {
  $('expand').onclick = () => {
    expanded = !expanded;
    tag($('expand'), expanded);
    $('expand').textContent = expanded ? 'Compact strips' : 'Expand strips';
    makeChart();
  };
  $('pinRef').onclick = () => {
    marked = at;
    paintChart();
    queueModel();
  };
  $('allSites').onclick = () => $('gradeList').scrollIntoView({ block: 'center' });

  $('pair').innerHTML = mods
    .map(
      (m) =>
        '<div class="scan"><div class="scanbox"><canvas id="' +
        m +
        'View" aria-label="' +
        name[m] +
        ' registered section" tabindex="0"></canvas><div class="scanTop"><span class="' +
        m +
        '">' +
        name[m] +
        '</span><span class="tag" id="' +
        m +
        'Status"></span></div></div><div class="measure"><div class="between"><span><small>Signal</small><b id="' +
        m +
        'Value" class="number"></b></span><span><small>Mask width</small><b class="number" id="' +
        m +
        'Width"></b></span></div><small>i, j, k &nbsp; <span id="' +
        m +
        'Coord"></span></small></div></div>',
    )
    .join('');
  $('vessels').innerHTML = allIds
    .map(
      (i) =>
        '<option value="' +
        i +
        '">' +
        i +
        ' · ' +
        DATA.ct.name[i] +
        ' · ' +
        longName(i) +
        (!DATA.ct.objs[i] && !DATA.mr.objs[i]
          ? ' (unlabeled)'
          : !DATA.ct.objs[i]
            ? ' (MRA only)'
            : '') +
        '</option>',
    )
    .join('');
  $('vessels').onchange = () => choose(+$('vessels').value);
  document.querySelectorAll('[data-go]').forEach((e) => (e.onclick = () => jump(e.dataset.go)));
  $('gradeList').innerHTML = sites
    .map(
      (t) =>
        '<button><span class="row"><i class="pin ' +
        (t.grade === 'severe' ? 'sev' : '') +
        '"></i><strong>' +
        t.n +
        ' · ' +
        name[t.m] +
        ' ' +
        t.vessel +
        ' · ' +
        (t.percent ? 'Severe ' + t.percent + '%' : 'Occlusion') +
        '</strong></span><small>i, j, k &nbsp; ' +
        t.location.join(', ') +
        ' &nbsp; · &nbsp; ' +
        (t.offset ? t.offset + ' mm from mask' : 'On mask') +
        '</small></button>',
    )
    .join('');
  [...$('gradeList').children].forEach(
    (b, i) =>
      (b.onclick = () => {
        jumpSite(sites[i]);
        document.querySelector('nav').scrollIntoView();
      }),
  );
  bind('sources', (i) => {
    mode = i;
    renderKey = '';
    sync();
  });
  bind('orient', (i) => {
    orient = i;
    sync();
  });
  bind('metrics', (i) => {
    metric = i;
    makeChart();
  });
  press('metrics', 0);
  $('fit').onchange = () => {
    let old = unshift(focus, site?.m || path.m);
    alternate = $('fit').value === 'ant';
    let p = shift(old, site?.m || path.m);
    const pin = marked;
    setTrack(path.m, path.i, p, !!site || displaced);
    marked = pin;
    makeChart();
    sync();
  };
  $('pathSelect').onchange = () => {
    let p = paths[+$('pathSelect').value];
    site = null;
    slot = '';
    story = 'browse';
    setTrack(p.m, p.i);
    if (p.m !== mainSource()) {
      mode = 0;
      press('sources', 0);
    }
    cameraReset();
    makeChart();
    sync();
  };
  $('scope').onchange = () => {
    slot = '';
    cameraReset();
    sync();
  };
  $('pins').onchange =
    $('plane').onchange =
    $('ghostGuide').onchange =
    $('mask').onchange =
    $('fov').onchange =
      sync;
  $('slider').oninput = () => setStation(+$('slider').value);
  $('prev').onclick = () => setStation(at - 1);
  $('next').onclick = () => setStation(at + 1);
  $('prevSlice').onclick = () => sectionMove(-0.5);
  $('nextSlice').onclick = () => sectionMove(0.5);
  $('snap').onclick = () => setStation(at);
  $('reset').onclick = cameraReset;
  function zoom(f) {
    span = clamp(span * f, 12, 350);
    queueModel();
  }
  $('zoomIn').onclick = () => zoom(0.77);
  $('zoomOut').onclick = () => zoom(1.3);
  for (let id of ['ctline', 'mrline', 'plot']) {
    let el = $(id);
    const seek = (e) => {
      let r = el.getBoundingClientRect();
      setStation(atLength(((e.clientX - r.left) / r.width) * profile.at(-1).d));
    };
    el.onpointerdown = (e) => {
      el.setPointerCapture(e.pointerId);
      seek(e);
    };
    el.onpointermove = (e) => {
      if (el.hasPointerCapture(e.pointerId)) seek(e);
    };
  }
  for (let m of mods) {
    let el = $(m + 'View');
    el.onclick = (e) => {
      let r = el.getBoundingClientRect(),
        s = +$('fov').value / r.width;
      sectionMove([(e.clientX - r.left - r.width / 2) * s, (e.clientY - r.top - r.height / 2) * s]);
    };
    el.onwheel = (e) => {
      e.preventDefault();
      sectionMove(e.deltaY > 0 ? -0.5 : 0.5);
    };
    el.onkeydown = (e) => {
      if (e.key.startsWith('Arrow')) {
        e.preventDefault();
        if (e.key === 'ArrowLeft' || e.key === 'ArrowRight')
          setStation(at + (e.key === 'ArrowLeft' ? -1 : 1));
        else sectionMove(e.key === 'ArrowUp' ? 0.5 : -0.5);
      }
    };
  }
  let canvas = $('model'),
    drag = null,
    tip = $('mapTip');
  canvas.onpointerdown = (e) => {
    drag = { x: e.clientX, y: e.clientY, moved: false };
    canvas.setPointerCapture(e.pointerId);
    tip.style.display = 'none';
  };
  canvas.onpointermove = (e) => {
    if (drag) {
      let x = e.clientX - drag.x,
        y = e.clientY - drag.y;
      if (!drag.moved && Math.hypot(x, y) < 3) return;
      drag.moved = true;
      drag.x = e.clientX;
      drag.y = e.clientY;
      if (e.shiftKey || e.buttons === 2) {
        pan[0] += x;
        pan[1] += y;
      } else {
        yaw += x * 0.009;
        pitch += y * 0.009;
      }
      queueModel();
    } else {
      let hit = pick(e);
      tip.style.display = hit ? 'block' : 'none';
      if (hit) {
        tip.textContent = hit.site
          ? 'Site ' + hit.site.n + ' · ' + name[hit.site.m] + ' ' + hit.site.grade
          : longName(hit.k) + ' · ' + name[hit.m];
        let r = canvas.getBoundingClientRect();
        tip.style.left = clamp(e.clientX - r.left + 10, 0, r.width - tip.offsetWidth - 5) + 'px';
        tip.style.top = clamp(e.clientY - r.top + 10, 0, r.height - tip.offsetHeight - 5) + 'px';
      }
    }
  };
  canvas.onpointerup = (e) => {
    if (drag && !drag.moved) {
      let hit = pick(e);
      if (hit?.site) jumpSite(hit.site);
      else if (hit) {
        let p = hit.p;
        if (
          hit.k === active &&
          dist(
            profile[
              nearest(
                profile.map((s) => s.p),
                p,
              )
            ].p,
            p,
          ) < 2.6
        ) {
          setStation(
            nearest(
              profile.map((s) => s.p),
              p,
            ),
          );
        } else choose(hit.k, { at: p, m: hit.m, closest: true, preserve: true });
      }
    }
    drag = null;
  };
  canvas.onlostpointercapture = () => (drag = null);
  canvas.onpointerleave = () => (tip.style.display = 'none');
  canvas.oncontextmenu = (e) => e.preventDefault();
  canvas.onwheel = (e) => {
    e.preventDefault();
    zoom(Math.exp(clamp(e.deltaY, -120, 120) * 0.002));
  };
  canvas.onkeydown = (e) => {
    if (e.key.startsWith('Arrow')) {
      e.preventDefault();
      yaw += 0.13 * ((e.key === 'ArrowRight') - (e.key === 'ArrowLeft'));
      pitch += 0.13 * ((e.key === 'ArrowDown') - (e.key === 'ArrowUp'));
      queueModel();
    }
  };
  new ResizeObserver(() => queueModel()).observe($('model').parentElement);
  let rt;
  window.addEventListener('resize', () => {
    clearTimeout(rt);
    rt = setTimeout(() => {
      if (hasData) {
        makeChart();
        sync();
      }
    }, 100);
  });
}
async function decompress(m) {
  let src = $('data' + m),
    str = src.textContent,
    d = DATA[m],
    parts = [];
  for (let i = 0; i < str.length; i += 1024 * 1024)
    parts.push(b64(str.slice(i, i + 1024 * 1024), Uint8Array));
  let buf = await new Response(
    new Blob(parts).stream().pipeThrough(new DecompressionStream('gzip')),
  ).arrayBuffer();
  let size = d.shape.reduce((x, y) => x * y, 1);
  if (buf.byteLength !== 352 + size * 2) throw Error('Unexpected volume length');
  d.vol = new Int16Array(buf, 352);
  d.mask = new Uint8Array(size);
  let r = b64(d.rle, Uint32Array);
  for (let i = 0; i < r.length; i += 2) d.mask.fill(r[i + 1] >>> 16, r[i], r[i] + (r[i + 1] & 65535));
  d.rle = null;
  src.remove();
}
async function initialize() {
  try {
    document.querySelector('main').inert = true;
    createScene();
    setupControls();
    for (let m of mods) {
      $('busy').textContent = 'Opening ' + name[m] + '…';
      await decompress(m);
    }
    hasData = true;
    document.querySelector('main').inert = false;
    $('busy').hidden = true;
    jump('gap');
  } catch (e) {
    hasData = false;
    document.querySelector('main').hidden = true;
    $('fallback').hidden = false;
    console.error(e);
  }
}
