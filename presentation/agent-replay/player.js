const model = JSON.parse(document.getElementById('case').textContent);
const $ = (id) => document.getElementById(id);
const svgNS = 'http://www.w3.org/2000/svg';
const pad = (value) => String(value).padStart(2, '0');
const node = (tag, value) => {
  const el = document.createElement(tag);
  el.textContent = value;
  return el;
};
function options(id, entries, selected) {
  $(id).replaceChildren(...entries.map(([value, label]) => new Option(label, value)));
  $(id).value = selected;
}
let index = 0;
let mode = 'recorded';
let frame;
let timer;
const chapter = () => model.chapters[index];
const review = () => chapter().images.length === 0;
const pause = () => {
  clearInterval(timer);
  timer = undefined;
  $('play').textContent = index === model.chapters.length - 1 ? '↺ Replay tour' : '▶ Play tour';
};
function setRegion(key) {
  const region = model.regions[key];
  $('region').value = key;
  [$('z').min, $('z').max] = region.limits;
  $('z').value = region.center;
}
function svgElement(tag, attrs) {
  const el = document.createElementNS(svgNS, tag);
  for (const [key, value] of Object.entries(attrs)) el.setAttribute(key, value);
  return el;
}
// Clip each 3D segment against the displayed voxel slab before projecting it.
function projectedPath(points, low, high) {
  const commands = [];
  let last;
  for (let i = 1; i < points.length; i++) {
    const a = points[i - 1],
      b = points[i],
      dz = b[2] - a[2];
    let from = 0,
      to = 1;
    if (dz === 0) {
      if (a[2] < low || a[2] > high) continue;
    } else {
      const s = (low - a[2]) / dz,
        t = (high - a[2]) / dz;
      from = Math.max(0, Math.min(s, t));
      to = Math.min(1, Math.max(s, t));
      if (from > to) continue;
    }
    const at = (t) =>
      [a[0] + (b[0] - a[0]) * t, -(a[1] + (b[1] - a[1]) * t)].map((n) => n.toFixed(3)).join(' ');
    const start = at(from),
      end = at(to);
    if (start !== last) commands.push('M' + start);
    commands.push('L' + end);
    last = end;
  }
  return commands.join(' ');
}
function drawMap() {
  const key = $('region').value,
    r = model.regions[key],
    z = Number($('z').value);
  const slice = $('plane').value === 'slice';
  const [x0, x1, y0, y1] = r.box,
    [z0, z1] = r.limits;
  const bounds = [x0 - 0.5, -y1 + 0.5, x1 - x0, y1 - y0];
  const [x, y, width, height] = bounds;
  const map = $('map');
  map.setAttribute('viewBox', bounds.join(' '));
  map.replaceChildren(
    svgElement('image', { href: slice ? r.slices[z - z0] : r.projection, x, y, width, height }),
  );
  const [low, high] = slice ? [z - 0.5, z + 0.5] : [z0 - 0.5, z1 + 0.5];
  // The SVG viewport can include letterboxing outside the native crop.
  const clip = svgElement('clipPath', { id: 'native-crop' });
  clip.append(svgElement('rect', { x, y, width, height }));
  const overlays = svgElement('g', { 'clip-path': 'url(#native-crop)' });
  map.append(clip, overlays);
  const overlay = chapter().overlay;
  $('passcontrol').hidden = overlay !== 'passes';
  let guide = '';
  if (overlay === 'passes' || overlay === 'tip') {
    const points =
      overlay === 'tip' ? [model.paths.submission.at(-1)] : model.passes[$('pass').value];
    for (const [i, j, k] of points) {
      if (k >= low && k <= high)
        overlays.append(
          svgElement('circle', {
            cx: i,
            cy: -j,
            r: width / 145,
            fill: '#61e0df',
            stroke: '#18332c',
            'stroke-width': width / 650,
          }),
        );
    }
    guide =
      overlay === 'tip'
        ? ' The cyan dot marks the submitted distal seed.'
        : ' Cyan dots show every fifth path voxel printed by the agent in the selected pass.';
  }
  if (overlay === 'saved')
    guide = ' The solid cyan curve shows the saved centerline. Circles mark its endpoints.';
  if (review() || overlay === 'saved') {
    for (const [path, toggle, color] of [
      ['submission', 'pred', '#61e0df'],
      ['reference', 'gt', '#ffc476'],
    ]) {
      if ((!review() && path === 'reference') || !$(toggle).checked) continue;
      const points = model.paths[path],
        scale = Math.max(width, height) / 160;
      const attrs = {
        d: projectedPath(points, low, high),
        fill: 'none',
        stroke: color,
        'stroke-width': 1.15 * scale,
      };
      if (path === 'reference') attrs['stroke-dasharray'] = 3.4 * scale + ' ' + 2.4 * scale;
      overlays.append(svgElement('path', attrs));
      for (const [i, j, k] of [points[0], points.at(-1)]) {
        if (k < low || k > high) continue;
        const s = 1.8 * scale;
        const mark =
          path === 'submission'
            ? svgElement('circle', { cx: i, cy: -j, r: s })
            : svgElement('path', {
                d: `M${i},${-j - s * 1.4} l${s * 1.4},${s * 1.4} l${-s * 1.4},${s * 1.4} l${-s * 1.4},${-s * 1.4} Z`,
              });
        mark.setAttribute('fill', color);
        mark.setAttribute('stroke', '#142522');
        mark.setAttribute('stroke-width', 0.4 * scale);
        overlays.append(mark);
        if (review() && key === chapter().map && !slice && i === points.at(-1)[0]) {
          const label = svgElement('text', {
            x: i + (path === 'submission' ? 0 : 3),
            y: -j + (path === 'submission' ? -4 : 5),
            'text-anchor': path === 'submission' ? 'end' : 'start',
            'font-size': 3.7 * scale,
            'font-weight': 650,
            fill: color,
            stroke: '#0d1814',
            'stroke-width': 0.9 * scale,
            'paint-order': 'stroke',
          });
          label.textContent = path === 'submission' ? 'Submitted tip' : 'Reference tip';
          overlays.append(label);
        }
      }
    }
  }
  $('frame-name').textContent = r.label + (slice ? ' · axial slice' : ' · axial projection');
  $('frame-meta').textContent =
    `Native XYZ · x ${x0}–${x1 - 1} · y ${y0}–${y1 - 1} · z ${slice ? z : z0 + '–' + z1}`;
  $('slicecontrol').hidden = !slice;
  $('zvalue').value = z;
  $('caption').textContent =
    `Reader-selected crop of the input CTA. Patient left is screen right. Anterior is up. Window ${r.window[0]} to ${r.window[1]} HU. ` +
    (slice
      ? 'Showing one native slice.'
      : 'Each pixel shows the brightest voxel through this slab.') +
    guide +
    (review()
      ? ' Circles mark submitted endpoints. Diamonds mark reference endpoints. Distances are measured in 3D.'
      : '');
}
function renderView() {
  const native = mode === 'native';
  $('recorded').disabled = review();
  $('native').textContent = review() ? 'Evaluator view' : 'Source CTA';
  for (const [id, selected] of [
    ['native', native],
    ['recorded', !native],
  ])
    $(id).setAttribute('aria-pressed', selected);
  $('photo').hidden = native;
  $('map').toggleAttribute('hidden', !native);
  $('sheets').hidden = native || chapter().images.length < 2;
  $('maptools').hidden = !native;
  $('layers').hidden = !review();
  $('expand').hidden = native;
  if (native) {
    drawMap();
    return;
  }
  const item = model.frames[frame];
  const detail = frame === chapter().featured && chapter().detail;
  $('photo').src = detail || item.url;
  $('photo').alt =
    chapter().heading +
    '. Recorded ' +
    frame +
    (detail ? ', selected panel.' : ', complete sheet.');
  $('frame-name').textContent = frame;
  $('frame-meta').textContent =
    `Trace step ${item.step} · ${item.time} · ${detail ? 'Selected panel of recorded sheet' : 'Original recorded sheet'}`;
  $('caption').textContent =
    frame === chapter().featured
      ? chapter().legend
      : 'Original image returned by the agent’s viewing tool. Open Full image to read its embedded scales and panel labels.';
}
function renderChapter(n) {
  index = Math.max(0, Math.min(n, model.chapters.length - 1));
  const c = chapter();
  frame = c.featured;
  mode = review() ? 'native' : 'recorded';
  $('phase').textContent = review()
    ? 'After submission · evaluator'
    : 'Step ' + pad(index + 1) + ' · Commentary';
  $('heading').textContent = c.heading;
  $('commentary').textContent = c.body;
  $('code').replaceChildren(...c.code.map((value) => node('li', value)));
  $('result').textContent = c.result;
  $('trace').open = false;
  $('result-label').textContent = review() ? 'Verifier result' : 'What changed';
  $('scores').replaceChildren();
  if (review())
    for (const [key, value] of model.scoreRows) {
      const row = node('div', '');
      row.className = 'score';
      row.append(node('span', key), node('b', value));
      $('scores').append(row);
    }
  $('trace-ref').textContent = review()
    ? model.reviewSource
    : 'Selected trajectory steps ' +
      c.sources.join(', ') +
      '. Pseudocode and commentary summarize these recorded actions.';
  $('command-control').hidden = $('source-code').hidden = review();
  if (!review()) {
    options(
      'command',
      c.sources.map((id) => [id, 'Step ' + id]),
      c.sources[0],
    );
    $('source-code').textContent = model.commands[c.sources[0]];
    options(
      'sheet',
      c.images.map((name, i) => [name, i + 1 + ' / ' + c.images.length + ' · ' + name]),
      frame,
    );
  }
  const regions = review() ? Object.entries(model.regions) : [[c.map, model.regions[c.map]]];
  options(
    'region',
    regions.map(([key, r]) => [key, r.label]),
    c.map,
  );
  $('region').parentElement.hidden = regions.length === 1;
  $('pass').value = 'revised';
  setRegion(c.map);
  $('plane').value = 'slab';
  $('pred').checked = $('gt').checked = true;
  $('count').textContent = `${pad(index + 1)} / ${pad(model.chapters.length)}`;
  [...$('chapters').children].forEach((b, i) => {
    if (i === index) b.setAttribute('aria-current', 'step');
    else b.removeAttribute('aria-current');
  });
  const focused = document.activeElement;
  $('prev').disabled = index === 0;
  $('next').disabled = index === model.chapters.length - 1;
  if (focused === $('next') && $('next').disabled) $('prev').focus();
  if (focused === $('prev') && $('prev').disabled) $('next').focus();
  if (!timer || review()) pause();
  history.replaceState(null, '', '#step-' + (index + 1));
  renderView();
}
function go(n) {
  pause();
  renderChapter(n);
}
$('case-title').textContent = model.title;
$('case-label').textContent = model.caseLabel;
$('task').textContent = model.task;
$('run-label').textContent = model.runLabel;
model.chapters.forEach((c, i) => {
  const b = node('button', '');
  b.append(node('span', pad(i + 1)), node('b', c.title), node('small', c.time));
  b.addEventListener('click', () => go(i));
  $('chapters').append(b);
});
$('recorded').onclick = () => {
  pause();
  mode = 'recorded';
  renderView();
};
$('native').onclick = () => {
  pause();
  mode = 'native';
  renderView();
};
$('sheet').onchange = () => {
  pause();
  frame = $('sheet').value;
  renderView();
};
$('region').onchange = () => {
  pause();
  setRegion($('region').value);
  drawMap();
};
for (const id of ['plane', 'z', 'pred', 'gt', 'pass'])
  $(id).oninput = () => {
    pause();
    drawMap();
  };
$('command').onchange = () => {
  $('source-code').textContent = model.commands[$('command').value];
};
$('trace').ontoggle = () => {
  if ($('trace').open) pause();
};
$('prev').onclick = () => go(index - 1);
$('next').onclick = () => go(index + 1);
$('play').onclick = () => {
  if (timer) {
    pause();
    return;
  }
  if (review()) renderChapter(0);
  timer = setInterval(() => renderChapter(index + 1), 14000);
  $('play').textContent = 'Ⅱ Pause tour';
};
$('expand').onclick = () => {
  pause();
  $('original').src = model.frames[frame].url;
  $('original').alt = frame + ', full recorded image.';
  $('zoom-title').textContent = frame + ' · original pixels';
  $('zoom').showModal();
};
$('show-sources').onclick = () => {
  pause();
  $('provenance').showModal();
};
for (const b of document.querySelectorAll('[data-close]'))
  b.onclick = () => b.closest('dialog').close();
const source = $('provenance-text');
source.append(node('p', model.provenance), node('h3', 'Attempt'), node('code', model.attempt));
for (const [role, pin] of Object.entries(model.pins))
  source.append(
    node('h3', role),
    node('code', pin.path),
    node('br', ''),
    node('code', 'SHA-256 ' + pin.sha256),
  );
source.append(node('h3', 'Image and annotation credits'), node('p', model.credit));
document.addEventListener('visibilitychange', () => {
  if (document.hidden) pause();
});
document.addEventListener('keydown', (event) => {
  if (
    event.defaultPrevented ||
    event.altKey ||
    event.ctrlKey ||
    event.metaKey ||
    document.querySelector('dialog[open]') ||
    event.target.closest('input,select,textarea,summary,button,a,pre')
  )
    return;
  if (event.key === 'ArrowRight' || event.key === 'ArrowLeft') {
    event.preventDefault();
    go(index + (event.key === 'ArrowRight' ? 1 : -1));
  }
});
const fromHash = Number(location.hash.match(/^#step-(\d+)$/)?.[1]);
$('app').hidden = false;
renderChapter(fromHash ? fromHash - 1 : 0);
