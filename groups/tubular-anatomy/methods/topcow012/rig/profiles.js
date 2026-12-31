let cachePlot = null,
  expanded = false;
function makeChart() {
  let total = profile.at(-1).d;
  if (!total || path.i === -1) return;
  const track = $('track');
  track.classList.toggle('expanded', expanded);
  if (expanded) {
    const label = $('timeline').children[0].getBoundingClientRect().width;
    track.style.setProperty('--wide', label + total * 22 + 'px');
    track.style.setProperty('--strip', ($('ctline').getBoundingClientRect().width * 12) / total + 'px');
  }
  cachePlot = {};
  for (let id of ['ctline', 'mrline', 'plot', 'axis']) {
    let dims = fitCanvas($(id), 1.5);
    if (!dims) continue;
    const { w, h, d } = dims;
    let canvas = document.createElement('canvas');
    canvas.width = w;
    canvas.height = h;
    let c = canvas.getContext('2d');
    const xx = (st) => (st.d * w) / total;
    if (id === 'plot') {
      c.fillStyle = '#0d1724';
      c.fillRect(0, 0, w, h);
      let values = profile.map((st) =>
        metric === 0
          ? [st.ct.width, st.mr.width]
          : metric === 1
            ? [st.ct.signal, st.mr.signal]
            : [st.drift],
      );
      let cap = Math.max(1, Math.ceil(Math.max(...values.flat().filter((v) => Number.isFinite(v)))));
      for (let i = 1; i <= 3; i++) {
        c.fillStyle = '#2a394a';
        c.fillRect(0, (i * (h - 7 * d)) / 3, w, 1);
      }
      for (let n = 0; n < (metric === 2 ? 1 : 2); n++) {
        c.strokeStyle = metric === 2 ? col.fit : col[mods[n]];
        c.lineWidth = 2 * d;
        c.setLineDash(n ? [6 * d, 3 * d] : []);
        c.beginPath();
        let prev = false;
        for (let i = 0; i < profile.length; i++) {
          let x = xx(profile[i]),
            v = values[i][n];
          if (v === null || !Number.isFinite(v)) {
            prev = false;
            continue;
          }
          let y = h - 6 * d - ((h - 14 * d) * Math.max(0, v)) / cap;
          if (prev) c.lineTo(x, y);
          else c.moveTo(x, y);
          prev = true;
        }
        c.stroke();
      }
      c.setLineDash([]);
      $('unit').innerHTML =
        ['Width', 'Signal', 'Shift'][metric] +
        '<small>0–' +
        cap +
        [' mm', ' · raw', ' mm'][metric] +
        '</small>';
    } else if (id === 'axis') {
      let ticks = total > 80 ? 20 : total > 45 ? 10 : total > 18 ? 5 : total > 9 ? 2 : 1;
      c.font = 11 * d + 'px Arial';
      c.fillStyle = '#9fb5ce';
      let last = -200;
      for (let t = 0; t < total; t += ticks) {
        let x = (w * t) / total;
        if (x - last < 32 * d || w - x < 56 * d) continue;
        c.fillText(t, x, 14 * d);
        last = x;
      }
      c.textAlign = 'right';
      c.fillText(total.toFixed(1) + ' mm', w - 2, 14 * d);
    } else {
      const m = id.slice(0, 2),
        im = c.createImageData(w, h),
        a = im.data;
      let ix = 0;
      for (let i = 0; i < w; i++) {
        let x = (i / w) * total;
        while (ix + 2 < profile.length && profile[ix + 1].d < x) ix++;
        let t = (x - profile[ix].d) / (profile[ix + 1].d - profile[ix].d || 1);
        let u = profile[ix][m],
          v = profile[ix + 1][m];
        const o = plus(mul(u.o, 1 - t), mul(v.o, t)),
          r = plus(mul(u.u, 1 - t), mul(v.u, t));
        for (let j = 0; j < h; j++) {
          let y = (j / h - 0.5) * 12,
            s = interp(m, o[0] + r[0] * y, o[1] + r[1] * y, o[2] + r[2] * y),
            k = 4 * (j * w + i);
          let b = Number.isNaN(s) ? ((i + j) % 15 < 3 ? 52 : 19) : bright(m, s);
          a[k] = a[k + 1] = a[k + 2] = b;
          a[k + 3] = 255;
        }
      }
      c.putImageData(im, 0, 0);
      c.fillStyle = col[m];
      for (let i = 0; i < profile.length; i++) {
        if (profile[i][m].label === active)
          c.fillRect(
            xx(profile[i]),
            h - 3 * d,
            Math.ceil(xx(profile[i + 1] || profile[i]) - xx(profile[i])),
            3 * d,
          );
      }
      c.fillStyle = '#ffffff90';
      for (let j = 0; j < w; j += 10 * d) c.fillRect(j, h / 2, d, d);
    }
    cachePlot[id] = canvas;
  }
  paintChart();
}
function paintChart() {
  if (!cachePlot) return;
  for (let [id, canvas] of Object.entries(cachePlot)) {
    let { width: w, height: h } = canvas,
      c = $(id).getContext('2d');
    c.clearRect(0, 0, w, h);
    c.drawImage(canvas, 0, 0);
    if ((id === 'ctline' || id === 'mrline') && $('pins').checked) {
      for (let t of sites.filter((t) => t.m === id.slice(0, 2) && t.id === active)) {
        let pt = scene(t.m, t.location),
          a =
            profile[
              nearest(
                profile.map((st) => st.p),
                pt,
              )
            ];
        if (dist(a.p, pt) > 1.5) continue;
        let x = clamp((w * a.d) / profile.at(-1).d, 6, w - 6);
        c.fillStyle = t.grade === 'severe' ? '#c3adff' : '#ff869c';
        c.beginPath();
        c.moveTo(x - 6, 0);
        c.lineTo(x, 11);
        c.lineTo(x + 6, 0);
        c.fill();
      }
    }
    if (marked !== null) {
      let x = clamp((w * profile[marked].d) / profile.at(-1).d, 1, w - 1);
      c.fillStyle = '#c3adff';
      c.fillRect(x - 1.5, 0, 3, h);
    }
    if (id === 'axis') continue;
    let x = clamp((w * currentFrame.d) / profile.at(-1).d, 1, w - 1);
    c.fillStyle = '#08111c';
    c.fillRect(x - 2, 0, 4, h);
    c.fillStyle = '#fff';
    c.fillRect(x - 1, 0, 2, h);
    if (id === 'ctline') {
      c.beginPath();
      c.moveTo(x - 8, 0);
      c.lineTo(x, 10);
      c.lineTo(x + 8, 0);
      c.fill();
    }
  }
  $('pinRef').disabled = displaced || (!currentFrame.ct.width && !currentFrame.mr.width);
  $('pinRef').textContent = marked === null ? 'Set reference' : 'Move reference';
  $('pinRead').hidden = marked === null;
  if (marked !== null) {
    const b = profile[marked];
    $('pinRead').innerHTML =
      '<span class="refD">Reference · ' +
      b.d.toFixed(1) +
      ' mm</span>' +
      mods
        .map((m) => {
          let w = currentFrame[m].width,
            r = b[m].width;
          return (
            '<span class="' +
            m +
            '">' +
            name[m] +
            ' ' +
            (w && r && !displaced
              ? r.toFixed(2) + ' → ' + w.toFixed(2) + ' mm · ' + ((w / r - 1) * 100).toFixed(1) + '%'
              : 'comparison unavailable') +
            '</span>'
          );
        })
        .join('') +
      '<small>Mask change only · no clinical grade</small><button class="sm" id="clearRef">Clear</button>';
    $('clearRef').onclick = () => {
      marked = null;
      paintChart();
      queueModel();
    };
  }
  $('cv').textContent =
    currentFrame.ct.label === -1
      ? 'Out of field'
      : currentFrame.ct.label === active
        ? 'Labeled'
        : 'No label';
  $('mv').textContent =
    currentFrame.mr.label === -1
      ? 'Out of field'
      : currentFrame.mr.label === active
        ? 'Labeled'
        : 'No label';
  $('pos').textContent =
    currentFrame.d.toFixed(1) + ' mm · s ' + (currentFrame.d / profile.at(-1).d).toFixed(2);
  $('slider').value = at;
  $('prev').disabled = at === 0;
  $('next').disabled = at === profile.length - 1;
  $('chartLegend').innerHTML =
    metric === 2
      ? legend(col.fit, 'Fit displacement · mm')
      : '<span class="ct"><i class="key"></i>CTA</span><span class="mr"><i class="dashes"></i>MRA</span><span>' +
        (metric === 1
          ? 'Raw units differ by scan · negatives clipped'
          : 'Area-equivalent mask diameter · no line where unmeasured') +
        '</span>';
  $('trackHint').textContent = displaced
    ? 'Cursor ' + dist(focus, currentFrame.p).toFixed(1) + ' mm off guide · chart shows nearest station'
    : 'Scrub strips · bar = mask · triangles = nearby sites';
}
