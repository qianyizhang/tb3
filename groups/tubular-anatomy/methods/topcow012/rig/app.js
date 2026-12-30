'use strict';
const $ = (id) => document.getElementById(id),
  mods = ['ct', 'mr'],
  name = { ct: 'CTA', mr: 'MRA' },
  col = { ct: '#46e3d1', mr: '#ffc06b', fit: '#c5abff' };
const plus = (x, y) => x.map((v, i) => v + y[i]),
  minus = (x, y) => x.map((v, i) => v - y[i]),
  mul = (x, n) => x.map((v) => v * n),
  dot = (x, y) => x[0] * y[0] + x[1] * y[1] + x[2] * y[2],
  len = (x) => Math.hypot(...x),
  unit = (x) => mul(x, 1 / (len(x) || 1)),
  dist = (x, y) => len(minus(x, y)),
  cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]],
  clamp = (x, l, h) => Math.min(h, Math.max(l, x));
const tp = (a, p) => [dot(a[0], p) + a[0][3], dot(a[1], p) + a[1][3], dot(a[2], p) + a[2][3]];
const vec = (a, p) => [dot(a[0], p), dot(a[1], p), dot(a[2], p)];
const invRigid = (a) =>
  [0, 1, 2].map((i) => {
    const r = [a[0][i], a[1][i], a[2][i]];
    return [
      ...r,
      -dot(
        r,
        a.map((t) => t[3]),
      ),
    ];
  });
const altInv = invRigid(DATA.alt);
const shift = (p, m) => (m === 'mr' && alternate ? tp(DATA.alt, p) : p);
const unshift = (p, m) => (m === 'mr' && alternate ? tp(altInv, p) : p);
const ijk = (m, p) =>
  tp(DATA[m].inv, unshift(p, m)).map((v) => (Math.abs(v - Math.round(v)) < 1e-7 ? Math.round(v) : v));
const scene = (m, p) => shift(tp(DATA[m].mat, p), m);
const drift = (p) => dist(p, tp(altInv, p));
const tag = (x, on) => x.setAttribute('aria-pressed', String(on));
const format = (p) => p.map((v) => v.toFixed(1)).join(' · ');
const b64 = (s, Type) => {
  let st = atob(s),
    raw = new Uint8Array(st.length);
  for (let i = 0; i < st.length; i++) raw[i] = st.charCodeAt(i);
  return new Type(raw.buffer);
};
const legend = (color, text) =>
  '<span style="color:' + color + '"><i class="key"></i>' + text + '</span>';
function bind(id, f) {
  [...$(id).children].forEach(
    (b, i) =>
      (b.onclick = () => {
        press(id, i);
        f(i);
      }),
  );
}
function press(id, n) {
  [...$(id).children].forEach((e, i) => tag(e, i === n));
}
let marked = null;
let alternate = false,
  active = 1,
  orient = 0,
  mode = 0,
  metric = 0,
  hasData = false,
  path = null,
  at = 0,
  focus,
  site = null,
  story = '',
  slot = '',
  profile = [],
  paths = [],
  currentFrame,
  displaced = false;
const sites = [
  ['ct', 3],
  ['ct', 4],
  ['ct', 0],
  ['ct', 2],
  ['ct', 1],
  ['mr', 0],
].map(([m, i], j) => ({ m, ...DATA[m].grades[i], n: j + 1, id: j < 2 ? 1 : 24 }));
const full = {
  BA: 'Basilar artery',
  VA: 'vertebral artery',
  M1: 'middle cerebral · M1',
  M2: 'middle cerebral · M2',
  M3: 'middle cerebral · M3',
  P1P2: 'posterior cerebral · P1/P2',
  P3P4: 'posterior cerebral · P3/P4',
  A1A2: 'anterior cerebral · A1/A2',
  A3: 'anterior cerebral · A3',
  Pcom: 'posterior communicating',
  Acom: 'Anterior communicating',
  SCA: 'superior cerebellar',
  AICA: 'anterior inferior cerebellar',
  PICA: 'posterior inferior cerebellar',
  AChA: 'anterior choroidal',
  OA: 'ophthalmic',
  'ICA-C6-C7': 'internal carotid · C6–7',
  'ICA-C1-C5': 'internal carotid · C1–5',
  '3rd-A2': 'Third A2',
  '3rd-A3': 'Third A3',
};
function longName(k) {
  let t = DATA.ct.name[k];
  return (
    (t.startsWith('L-') ? 'Left ' : t.startsWith('R-') ? 'Right ' : '') +
    (full[t.replace(/^[LR]-/, '')] || t)
  );
}
function interp(m, x, y, z) {
  const d = DATA[m],
    w = d.shape[0],
    h = d.shape[1],
    s = w * h,
    a = d.vol;
  if (x < 0 || y < 0 || z < 0 || x > w - 1 || y > h - 1 || z > d.shape[2] - 1) return NaN;
  let i = Math.min(w - 2, x | 0),
    j = Math.min(h - 2, y | 0),
    k = Math.min(d.shape[2] - 2, z | 0),
    p = k * s + j * w + i,
    q = p + s;
  x -= i;
  y -= j;
  z -= k;
  return (
    (((a[p] * (1 - x) + a[p + 1] * x) * (1 - y) + (a[p + w] * (1 - x) + a[p + w + 1] * x) * y) *
      (1 - z) +
      ((a[q] * (1 - x) + a[q + 1] * x) * (1 - y) + (a[q + w] * (1 - x) + a[q + w + 1] * x) * y) * z) *
      d.slope +
    d.inter
  );
}
function maskAt(m, x, y, z) {
  const d = DATA[m],
    w = d.shape[0],
    h = d.shape[1];
  if (x < 0 || y < 0 || z < 0 || x > w - 1 || y > h - 1 || z > d.shape[2] - 1) return -1;
  return d.mask[(Math.round(z) * h + Math.round(y)) * w + Math.round(x)];
}
const bright = (m, s) => clamp(m === 'ct' ? ((s + 8) * 255) / 425 : ((s - 26) * 255) / 680, 0, 255);
function frame(m, p, u, v) {
  const a = DATA[m].inv,
    dir = (r) => vec(a, m === 'mr' && alternate ? vec(altInv, r) : r);
  return [ijk(m, p), dir(u), dir(v)];
}
function area(m, o, u, v) {
  // Sample the local component in a square of 12 mm. Withhold a clipped section.
  if (maskAt(m, ...o) !== active) return null;
  const n = 81,
    h = 40,
    N = n * n,
    seen = new Uint8Array(N),
    stack = new Int32Array(N);
  let count = 0,
    j = 0;
  stack[j++] = h * n + h;
  seen[stack[0]] = 1;
  while (j > 0) {
    let k = stack[--j],
      x = k % n,
      y = (k / n) | 0,
      a = (x - h) * 0.15,
      b = (y - h) * 0.15;
    let label = maskAt(
      m,
      o[0] + a * u[0] + b * v[0],
      o[1] + a * u[1] + b * v[1],
      o[2] + a * u[2] + b * v[2],
    );
    if (label === -1) return null;
    if (label !== active) continue;
    if (x === 0 || x === n - 1 || y === 0 || y === n - 1) return null;
    count++;
    for (let t of [k - 1, k + 1, k - n, k + n])
      if (!seen[t]) {
        seen[t] = 1;
        stack[j++] = t;
      }
  }
  return count ? 2 * Math.sqrt((count * 0.0225) / Math.PI) : null;
}
function axes() {
  if (orient === 0) return [[1, 0, 0], [0, 1, 0], 'R', 'L', 'A', 'P'];
  if (orient === 1) return [[1, 0, 0], [0, 0, -1], 'R', 'L', 'S', 'I'];
  if (orient === 2) return [[0, 1, 0], [0, 0, -1], 'A', 'P', 'S', 'I'];
  return [currentFrame.u, currentFrame.v, '−u', '+u', '−v', '+v'];
}
function stationFrames(points) {
  let out = [],
    last = null,
    total = 0;
  for (let i = 0; i < points.length; i++) {
    if (i) total += dist(points[i], points[i - 1]);
    let normal = unit(minus(points[Math.min(points.length - 1, i + 4)], points[Math.max(0, i - 4)]));
    if (len(normal) < 0.5) normal = out[i - 1]?.normal || [0, 0, 1];
    if (!last || Math.abs(dot(last, normal)) > 0.98)
      last = Math.abs(normal[0]) < 0.85 ? [1, 0, 0] : [0, 1, 0];
    let u = unit(minus(last, mul(normal, dot(normal, last)))),
      v = unit(cross(normal, u));
    last = u;
    out.push({ p: points[i], u, v, normal, d: total });
  }
  return out;
}
function metricsAt(st, m) {
  const [o, u, v] = frame(m, st.p, st.u, st.v);
  return { o, u, v, label: maskAt(m, ...o), signal: interp(m, ...o), width: area(m, o, u, v) };
}
function fitCanvas(c, max = 2) {
  let r = c.getBoundingClientRect(),
    d = Math.min(max, Math.max(1.4, devicePixelRatio || 1));
  if (r.width < 1 || r.height < 1) return;
  let w = Math.round(r.width * d),
    h = Math.round(r.height * d);
  if (c.width !== w) c.width = w;
  if (c.height !== h) c.height = h;
  return { c: c.getContext('2d'), w, h, d };
}
function paintSection(m) {
  const el = $(m + 'View'),
    box = fitCanvas(el, 1.65);
  if (!box) return;
  const { c, w, h, d } = box,
    sz = +$('fov').value / w;
  const [u, v, left, right, up, down] = axes(),
    [o, dx, dy] = frame(m, focus, u, v);
  const im = c.createImageData(w, h),
    a = im.data,
    contour = $('mask').checked,
    labels = contour ? new Uint8Array(w * h) : null;
  for (let j = 0; j < h; j++) {
    let b = (j - h / 2) * sz;
    let x = o[0] + dy[0] * b - (dx[0] * sz * w) / 2,
      y = o[1] + dy[1] * b - (dx[1] * sz * w) / 2,
      z = o[2] + dy[2] * b - (dx[2] * sz * w) / 2;
    for (let i = 0; i < w; i++, x += sz * dx[0], y += sz * dx[1], z += sz * dx[2]) {
      let n = j * w + i,
        s = interp(m, x, y, z),
        t = Number.isNaN(s) ? ((i + j) % 18 < 3 ? 39 : 19) : bright(m, s);
      a[4 * n] = a[4 * n + 1] = a[4 * n + 2] = t;
      a[4 * n + 3] = 255;
      if (contour) labels[n] = maskAt(m, x, y, z) === active;
    }
  }
  if (contour)
    for (let n = w; n < labels.length - w; n++) {
      if (labels[n] && (!labels[n + 1] || !labels[n - 1] || !labels[n - w] || !labels[n + w])) {
        for (let k of [n, n + 1, n + w]) {
          a[k * 4] = m === 'ct' ? 70 : 255;
          a[k * 4 + 1] = m === 'ct' ? 227 : 192;
          a[k * 4 + 2] = m === 'ct' ? 209 : 107;
        }
      }
    }
  c.putImageData(im, 0, 0);
  c.save();
  c.strokeStyle = col[m];
  c.fillStyle = '#fff';
  c.shadowColor = '#000';
  c.shadowBlur = 4;
  c.lineWidth = 1.3 * d;
  c.beginPath();
  for (let x of [-1, 1]) {
    c.moveTo(w / 2 + x * 7 * d, h / 2);
    c.lineTo(w / 2 + x * 22 * d, h / 2);
    c.moveTo(w / 2, h / 2 + x * 7 * d);
    c.lineTo(w / 2, h / 2 + x * 22 * d);
  }
  c.stroke();
  c.beginPath();
  c.arc(w / 2, h / 2, 1.5 * d, 0, Math.PI * 2);
  c.fillStyle = col[m];
  c.fill();
  let scale = sz * w > 75 ? 10 : sz * w > 32 ? 5 : 2;
  c.fillStyle = '#fff';
  c.font = '600 ' + 11 * d + 'px Arial';
  c.fillRect(12 * d, h - 12 * d, scale / sz, 1.6 * d);
  c.fillText(scale + ' mm', 12 * d, h - 18 * d);
  c.textAlign = 'center';
  c.fillText(left, 11 * d, h / 2 + 4 * d);
  c.fillText(right, w - 11 * d, h / 2 + 4 * d);
  c.fillText(up, w / 2, 40 * d);
  c.fillText(down, w / 2, h - 10 * d);
  c.restore();
  const s = interp(m, ...o),
    k = maskAt(m, ...o),
    matched = k === active;
  const u1 = matched
    ? 'On mask'
    : k === -1
      ? 'Outside FOV'
      : k === 0
        ? 'No mask here'
        : DATA[m].name[k] || 'Other label';
  $(m + 'Status').textContent = u1;
  $(m + 'Status').style.color = matched ? col[m] : k === -1 ? '#ffb2b2' : '#d3deed';
  $(m + 'Value').textContent = Number.isNaN(s) ? '—' : Math.round(s);
  $(m + 'Coord').textContent = format(o);
  const width = matched ? area(m, o, currentFrame[m].u, currentFrame[m].v) : null;
  $(m + 'Width').textContent = width ? width.toFixed(2) + ' mm' : '—';
}
function sectionMove(mode) {
  let [x, y] = axes();
  if (typeof mode === 'number')
    focus = plus(focus, mul(orient === 3 ? currentFrame.normal : cross(x, y), mode));
  else focus = plus(focus, plus(mul(x, mode[0]), mul(y, mode[1])));
  at = nearest(
    profile.map((st) => st.p),
    focus,
  );
  currentFrame = profile[at];
  slot = '';
  displaced = path.i !== -1;
  site = null;
  story = 'free';
  sync();
}
function nearest(p, q) {
  let b = 0,
    low = Infinity;
  for (let j = 0; j < p.length; j++) {
    let d = dist(p[j], q);
    if (d < low) {
      low = d;
      b = j;
    }
  }
  return b;
}
function setTrack(m, idx, target = null, exact = false) {
  marked = null;
  path = paths.find((q) => q.m === m && q.i === idx) || paths[0];
  $('pathSelect').value = paths.indexOf(path);
  let pts = path.points.map((p) => shift(p, path.m));
  profile = stationFrames(pts);
  for (let st of profile) {
    st.ct = metricsAt(st, 'ct');
    st.mr = metricsAt(st, 'mr');
    st.drift = drift(st.p);
  }
  $('slider').max = profile.length - 1;
  at = target ? nearest(pts, target) : Math.floor(profile.length * 0.5);
  focus = target && exact ? target : pts[at];
  displaced = !!(target && exact && dist(focus, pts[at]) > 0.02);
  currentFrame = profile[at];
}
function setStation(i) {
  if (!profile.length || path.i === -1) return;
  slot = '';
  at = clamp(Math.round(i), 0, profile.length - 1);
  focus = profile[at].p;
  currentFrame = profile[at];
  displaced = false;
  site = null;
  if (story === 'site' || story === 'free' || story === 'gap') story = 'browse';
  sync();
}
function atLength(d) {
  let b = 0;
  for (let i = 1; i < profile.length; i++)
    if (Math.abs(profile[i].d - d) < Math.abs(profile[b].d - d)) b = i;
  return b;
}
