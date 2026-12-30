// Orthographic triangle rasterizer. World coordinates in millimeters.
let yaw = 0.1,
  pitch = 0.16,
  origin = [0, 0, 0],
  span = 87,
  pan = [0, 0],
  modelState,
  hotspots = [],
  renderKey = '',
  pending = false;
const allIds = Array.from({ length: 36 }, (_, i) => i + 1);
const post = [1, 2, 3, 8, 9, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30];
function normals(v, f) {
  const n = new Float32Array(v.length);
  for (let i = 0; i < f.length; i += 3) {
    let a = f[i] * 3,
      b = f[i + 1] * 3,
      c = f[i + 2] * 3;
    let u = v[b] - v[a],
      w = v[b + 1] - v[a + 1],
      r = v[b + 2] - v[a + 2],
      j = v[c] - v[a],
      k = v[c + 1] - v[a + 1],
      l = v[c + 2] - v[a + 2];
    for (let t = i; t < i + 3; t++) {
      let o = f[t] * 3;
      n[o] += w * l - r * k;
      n[o + 1] += r * j - u * l;
      n[o + 2] += u * k - w * j;
    }
  }
  for (let i = 0; i < n.length; i += 3) {
    let r = Math.hypot(n[i], n[i + 1], n[i + 2]) || 1;
    n[i] /= r;
    n[i + 1] /= r;
    n[i + 2] /= r;
  }
  return n;
}
function createScene() {
  for (let m of mods) {
    let o = DATA[m];
    o.objs = {};
    for (let [id, [vv, ff]] of Object.entries(o.mesh)) {
      let v = Float32Array.from(b64(vv, Int16Array), (x) => x * 0.01),
        f = b64(ff, Uint16Array),
        n = normals(v, f);
      o.objs[id] = { v, f, n, pts: new Float32Array(v.length), shade: new Float32Array(v.length / 3) };
    }
    o.mesh = null;
  }
}
function cameraReset() {
  yaw = -0.09;
  pitch = 0.12;
  pan = [0, 0];
  const sc = $('scope').value;
  if (sc === 'whole') {
    span = 245;
    pitch = 0.57;
    origin = [0, 5, 5];
  } else if (sc === 'solo' || (!post.includes(active) && active !== 10 && active !== 8)) {
    let p = profile.map((o) => o.p),
      mn = [0, 1, 2].map((i) => Math.min(...p.map((q) => q[i]))),
      mx = [0, 1, 2].map((i) => Math.max(...p.map((q) => q[i])));
    origin = mul(plus(mn, mx), 0.5);
    span = clamp(2.3 * len(minus(mx, mn)) + (sc === 'solo' ? 6 : 25), 22, 240);
    pitch = 0.72;
    if (active === 1) {
      origin = [2, 10, -11];
      span = 72;
      pitch = 0.08;
    }
  } else if (active === 23 || active === 24) {
    span = 121;
    origin = [3, 25, -30];
    pitch = 0.05;
    yaw = -0.36;
  } else if (active === 3 && path?.arm) {
    origin = [3, 5, 1];
    span = 39;
    pitch = 0.99;
  } else if ([8, 9, 10].includes(active)) {
    origin = [0, -3, 3];
    span = 70;
    pitch = 1.34;
  } else if (active === 1) {
    origin = [1, 6, -8];
    span = 88;
  } else {
    origin = focus.slice();
    span = 105;
    pitch = 0.81;
  }
  renderKey = '';
  queueModel();
}
function queueModel() {
  if (pending) return;
  pending = true;
  requestAnimationFrame(() => {
    pending = false;
    if (hasData) drawModel();
  });
}
function newFrame(w, h, d) {
  let scale = Math.min(w, h * 1.88) / span;
  let co = Math.cos(yaw),
    si = Math.sin(yaw),
    a = Math.cos(pitch),
    b = Math.sin(pitch);
  let R = [co, -si, 0],
    B = [si * b, co * b, -a],
    Z = [-si * a, -co * a, -b],
    cx = w * 0.5 + pan[0] * d,
    cy = h * 0.5 + pan[1] * d;
  let proj = (p) => {
    let q = minus(p, origin);
    return [cx + dot(R, q) * scale, cy + dot(B, q) * scale, dot(Z, q)];
  };
  const lift = (x, y, z) =>
    plus(origin, plus(mul(R, (x - cx) / scale), plus(mul(B, (y - cy) / scale), mul(Z, z))));
  return { scale, R, B, Z, cx, cy, proj, lift, w, h, d };
}
function surface(st) {
  let { scale, R, B, Z, cx, cy, w, h } = st;
  let depth = new Float32Array(w * h).fill(-999),
    label = new Uint8Array(w * h),
    light = new Float32Array(w * h);
  let scope = $('scope').value;
  function raster(m, id) {
    let ob = DATA[m].objs[id];
    if (!ob) return;
    const { v, n, f, pts: p, shade: ss } = ob;
    let alt = m === 'mr' && alternate,
      mat = DATA.alt;
    for (let j = 0; j < v.length; j += 3) {
      let x = v[j],
        y = v[j + 1],
        z = v[j + 2];
      if (alt) {
        let u = x,
          t = y;
        x = u * mat[0][0] + t * mat[0][1] + z * mat[0][2] + mat[0][3];
        y = u * mat[1][0] + t * mat[1][1] + z * mat[1][2] + mat[1][3];
        z = u * mat[2][0] + t * mat[2][1] + z * mat[2][2] + mat[2][3];
      }
      x -= origin[0];
      y -= origin[1];
      z -= origin[2];
      p[j] = cx + scale * (R[0] * x + R[1] * y);
      p[j + 1] = cy + scale * (B[0] * x + B[1] * y + B[2] * z);
      p[j + 2] = Z[0] * x + Z[1] * y + Z[2] * z;
      let u = n[j],
        t = n[j + 1],
        s = n[j + 2];
      let nx = R[0] * u + R[1] * t,
        ny = B[0] * u + B[1] * t + B[2] * s,
        nz = Z[0] * u + Z[1] * t + Z[2] * s;
      let lum = Math.max(0, (-0.42 * nx - 0.55 * ny + 0.72 * nz) * Math.sign(nz));
      ss[j / 3] = 0.32 + 0.62 * lum + 0.16 * Math.abs(nz) + 0.17 * lum ** 14;
    }
    let code = id + (m === 'mr' ? 64 : 0);
    for (let i = 0; i < f.length; i += 3) {
      let fa = f[i],
        fb = f[i + 1],
        fc = f[i + 2],
        u = fa * 3,
        t = fb * 3,
        s = fc * 3;
      let ax = p[u],
        ay = p[u + 1],
        bx = p[t],
        by = p[t + 1],
        tx = p[s],
        ty = p[s + 1];
      let x1 = Math.min(w - 1, Math.max(ax, bx, tx)),
        y1 = Math.min(h - 1, Math.max(ay, by, ty)),
        x0 = Math.max(0, Math.ceil(Math.min(ax, bx, tx))),
        y0 = Math.max(0, Math.ceil(Math.min(ay, by, ty)));
      if (x0 > x1 || y0 > y1) continue;
      let denom = (by - ty) * (ax - tx) + (tx - bx) * (ay - ty);
      if (Math.abs(denom) < 1e-6) continue;
      let l1 = (by - ty) / denom,
        l2 = (tx - bx) / denom,
        m1 = (ty - ay) / denom,
        m2 = (ax - tx) / denom;
      for (let y = y0; y <= y1; y++)
        for (let x = x0; x <= x1; x++) {
          let l = l1 * (x - tx) + l2 * (y - ty),
            b = m1 * (x - tx) + m2 * (y - ty),
            c = 1 - l - b;
          if (l < -0.00001 || b < -0.00001 || c < -0.00001) continue;
          let k = y * w + x,
            z = p[u + 2] * l + p[t + 2] * b + p[s + 2] * c;
          if (z <= depth[k]) continue;
          depth[k] = z;
          label[k] = code;
          light[k] = ss[fa] * l + ss[fb] * b + ss[fc] * c;
        }
    }
  }
  let main = mode === 2 ? 'mr' : 'ct';
  let show =
    scope === 'solo'
      ? [active]
      : scope === 'whole'
        ? allIds
        : active === 1 || active === 23 || active === 24 || (active === 3 && path?.arm)
          ? post
          : allIds;
  for (let i of show) raster(main, i);
  // Keep the two masks distinct. In paired mode the second surface is a translucent comparison.
  let im = new ImageData(w, h),
    pix = im.data;
  function paint(isSecond) {
    for (let i = 0; i < depth.length; i++) {
      let code = label[i];
      if (!code) continue;
      let k = code % 64,
        hot = k === active;
      let depthFade = clamp(0.91 + depth[i] / span, 0.48, 1.1);
      let l = light[i] * depthFade;
      let a = hot ? 1 : 0.91;
      let rgb = hot ? (code > 63 ? [255, 188, 94] : [58, 232, 212]) : [139, 164, 197];
      if (isSecond) {
        let alpha = pix[4 * i + 3] === 0 ? 0.94 : 0.16;
        if (pix[4 * i + 3] === 0) l = 0.38 + 0.76 * l;
        if (!label[i - 1] || !label[i + 1] || !label[i + w] || !label[i - w]) {
          alpha = 0.95;
          l = 1.05;
        }
        for (let j = 0; j < 3; j++) pix[4 * i + j] = pix[4 * i + j] * (1 - alpha) + rgb[j] * l * alpha;
        pix[4 * i + 3] = Math.max(pix[4 * i + 3], 230);
      } else {
        for (let j = 0; j < 3; j++) pix[4 * i + j] = rgb[j] * l + Math.max(0, light[i] - 1) * 42;
        pix[4 * i + 3] = 255 * a;
      }
    }
  }
  paint(false);
  let primary = label,
    firstZ = depth;
  if (mode === 0 && DATA.mr.objs[active]) {
    label = new Uint8Array(w * h);
    depth = new Float32Array(w * h).fill(-999);
    raster('mr', active);
    paint(true);
    for (let i = 0; i < label.length; i++)
      if (label[i] && primary[i] !== active) {
        primary[i] = label[i];
        firstZ[i] = depth[i];
      }
  }
  st.im = im;
  st.depth = firstZ;
  st.id = primary;
}
function drawModel() {
  const el = $('model'),
    dims = fitCanvas(el, 1.65);
  if (!dims) return;
  const { w, h, c, d } = dims;
  const key = [
    w,
    h,
    span,
    yaw,
    pitch,
    ...pan,
    ...origin,
    mode,
    active,
    alternate,
    $('scope').value,
    !!path?.arm,
  ].join('_');
  if (key !== renderKey) {
    modelState = newFrame(w, h, d);
    surface(modelState);
    renderKey = key;
  }
  let st = modelState,
    { proj, scale } = st;
  c.putImageData(st.im, 0, 0);
  hotspots = [];
  function line(pts, stroke, width, dash = []) {
    c.beginPath();
    c.setLineDash(dash.map((x) => x * d));
    c.strokeStyle = stroke;
    c.lineWidth = width * d;
    for (let p of pts) c.lineTo(p[0], p[1]);
    c.stroke();
    c.setLineDash([]);
  }
  function label(pos, txt, color, offset) {
    c.font = '600 ' + 12 * d + 'px -apple-system,Arial';
    c.textBaseline = 'middle';
    c.textAlign = 'center';
    let ww = c.measureText(txt).width + 15 * d,
      x = clamp(pos[0] + offset[0] * d, ww / 2 + 5 * d, w - ww / 2 - 5 * d),
      y = clamp(pos[1] + offset[1] * d, 14 * d, h - 15 * d);
    line([pos, [x, y]], color, 1);
    c.fillStyle = '#07111ef2';
    c.beginPath();
    c.roundRect(x - ww / 2, y - 11 * d, ww, 22 * d, 5 * d);
    c.fill();
    c.fillStyle = color;
    c.fillText(txt, x, y + 1 * d);
    return [x, y, ww];
  }
  if (marked !== null) {
    let ref = proj(profile[marked].p);
    c.strokeStyle = '#c3adff';
    c.lineWidth = 2 * d;
    c.beginPath();
    c.arc(ref[0], ref[1], 7 * d, 0, Math.PI * 2);
    c.stroke();
  }
  if (path?.arm) {
    DATA[path.m].arms.forEach((p, i) =>
      line(
        p.map((pt) => proj(shift(pt, path.m))),
        path.i === i + 100 ? 'white' : '#aec2db99',
        path.i === i + 100 ? 2.1 : 1.3,
      ),
    );
  } else if (path && path.i !== -1 && $('ghostGuide').checked) {
    line(
      profile.map((z) => proj(z.p)),
      '#fff9',
      1.25,
      [3, 4],
    );
  }
  if ($('pins').checked) {
    for (let t of sites) {
      if ((mode && t.m !== mainSource()) || ($('scope').value !== 'whole' && active !== t.id)) continue;
      let p = proj(scene(t.m, t.location)),
        [x, y] = p;
      if (x < 0 || x > w || y < 0 || y > h) continue;
      let sev = t.grade === 'severe',
        color = sev ? '#d4baff' : '#ff93a7',
        r = (site === t ? 10 : 7) * d;
      c.beginPath();
      if (sev) c.rect(x - r, y - r, r * 2, r * 2);
      else c.arc(x, y, r, 0, Math.PI * 2);
      c.lineWidth = 2 * d;
      c.strokeStyle = color;
      c.stroke();
      hotspots.push({ x, y, t, r: 13 * d });
      if ($('scope').value !== 'whole' && active === t.id) {
        let text = name[t.m] + ' ' + (sev ? t.percent + '%' : 'occl.') + ' · k ' + t.location[2];
        let [u, v, ww] = label(p, text, color, [
          t.n === 1 || t.n === 3 || t.n === 5 ? -109 : 109,
          t.n === 2 ? -25 : t.n === 5 ? 15 : t.n === 4 ? 20 : t.n === 6 ? -32 : 23,
        ]);
        hotspots.push({ x: u, y: v, r: 13 * d, width: ww / 2, t });
      }
    }
  }
  let pos = proj(focus);
  if ($('plane').checked) {
    let [u, v] = axes(),
      r = Math.min(+$('fov').value * 0.27, span * 0.097);
    let points = [
      [-1, -1],
      [1, -1],
      [1, 1],
      [-1, 1],
    ].map(([x, y]) => proj(plus(focus, plus(mul(u, r * x), mul(v, r * y)))));
    line([...points, points[0]], '#ebf7ff99', 0.9);
    c.fillStyle = '#c6e8ff21';
    c.fill();
  }
  c.save();
  c.shadowBlur = 4 * d;
  c.shadowColor = '#02060c';
  c.strokeStyle = 'white';
  c.lineWidth = 1.8 * d;
  c.fillStyle = 'white';
  c.beginPath();
  c.arc(pos[0], pos[1], 5 * d, 0, Math.PI * 2);
  c.stroke();
  c.beginPath();
  c.arc(pos[0], pos[1], 1.5 * d, 0, Math.PI * 2);
  c.fill();
  c.font = '500 ' + 11 * d + 'px Arial';
  c.textAlign = 'left';
  c.textBaseline = 'bottom';
  let mm = span > 125 ? 20 : span > 50 ? 10 : span < 20 ? 2 : 5;
  c.fillRect(16 * d, h - 15 * d, scale * mm, 1.6 * d);
  c.fillText(mm + ' mm', 16 * d, h - 18 * d);
  c.restore();
  for (let [letter, axis] of [
    ['L', [1, 0, 0]],
    ['P', [0, 1, 0]],
    ['S', [0, 0, 1]],
  ]) {
    let x = w - 38 * d,
      y = h - 36 * d,
      a = dot(st.R, axis),
      b = dot(st.B, axis);
    if (a * a + b * b < 0.07) continue;
    line(
      [
        [x, y],
        [x + 17 * d * a, y + 17 * d * b],
      ],
      '#a2b6cb',
      1,
    );
    c.fillStyle = '#d5e6f2';
    c.font = 'bold ' + 11 * d + 'px Arial';
    c.textBaseline = 'middle';
    c.textAlign = 'center';
    c.fillText(letter, x + 25 * d * a, y + 25 * d * b);
  }
}
function mainSource() {
  return mode === 2 ? 'mr' : 'ct';
}
function pick(e) {
  let rect = $('model').getBoundingClientRect(),
    st = modelState;
  if (!st) return;
  let x = Math.round(((e.clientX - rect.left) * st.w) / rect.width),
    y = Math.round(((e.clientY - rect.top) * st.h) / rect.height);
  for (let { x: u, y: v, r, t, width } of hotspots)
    if (Math.abs(x - u) < (width || r) && Math.abs(y - v) < r) return { site: t };
  let near = Infinity,
    idx = -1;
  for (let dy = -7; dy <= 7; dy++)
    for (let dx = -7; dx <= 7; dx++) {
      if (x + dx < 0 || x + dx >= st.w || y + dy < 0 || y + dy >= st.h) continue;
      let i = (y + dy) * st.w + x + dx,
        r = dx * dx + dy * dy;
      if (st.id[i] && r < near) {
        near = r;
        idx = i;
      }
    }
  if (idx === -1) return;
  let code = st.id[idx],
    q = st.lift(idx % st.w, Math.floor(idx / st.w), st.depth[idx]);
  return { k: code % 64, m: code > 63 ? 'mr' : 'ct', p: q };
}
