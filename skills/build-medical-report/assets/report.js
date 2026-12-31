const all = (s, root = document) => [...root.querySelectorAll(s)];
const get = (s, root = document) => root.querySelector(s);
const filters = get('.filters');
filters.style.display = 'flex';
for (const b of all('button', filters))
  b.onclick = () => {
    for (const item of all('button', filters))
      item.setAttribute('aria-pressed', String(item === b));
    const rows = all('[data-status]');
    for (const row of rows) row.hidden = !!b.value && row.dataset.status !== b.value;
    get('[role=status]', filters).textContent =
      rows.filter((e) => !e.hidden).length + ' comparisons shown';
  };
const nav = all('nav a');
function highlight() {
  const active = nav.findLast((link) => get(link.hash).getBoundingClientRect().top <= 90) || nav[0];
  for (const link of nav) {
    if (link === active) link.setAttribute('aria-current', 'location');
    else link.removeAttribute('aria-current');
  }
}
function reveal() {
  const item = document.getElementById(location.hash.slice(1));
  if (item?.matches('details')) {
    item.open = true;
    item.scrollIntoView();
  }
  requestAnimationFrame(highlight);
}
window.addEventListener('hashchange', reveal);
window.addEventListener('load', reveal);
document.addEventListener('scroll', highlight, { passive: true });
all('.context a,.series-link,.matrix th a').forEach(
  (a) =>
    (a.onclick = () => {
      get(a.hash).open = true;
    }),
);
for (const box of all('.scroll,.cost-grid')) {
  const tip = document.createElement('span');
  tip.className = 'scrolltip';
  box.before(tip);
  function update() {
    const left = box.scrollLeft > 2,
      right = box.scrollWidth - box.clientWidth - box.scrollLeft > 2;
    tip.hidden = !left && !right;
    tip.textContent = (left ? '← ' : '') + 'Scroll sideways for more' + (right ? ' →' : '');
  }
  new ResizeObserver(update).observe(box);
  box.addEventListener('scroll', update, { passive: true });
  update();
}
for (const dialog of all('dialog')) {
  get('.close', dialog).onclick = () => dialog.close();
  dialog.onclick = (e) => {
    const r = dialog.getBoundingClientRect();
    if (
      e.target === dialog &&
      (e.clientX < r.left || e.clientX > r.right || e.clientY < r.top || e.clientY > r.bottom)
    )
      dialog.close();
  };
}
for (const a of all('.term'))
  a.onclick = (e) => {
    e.preventDefault();
    const entry = get(a.hash),
      dialog = get('#definition');
    get('h2', dialog).textContent = entry.textContent;
    get('p', dialog).textContent = entry.nextElementSibling.textContent;
    dialog.showModal();
  };
function setMarks(panel, on) {
  panel.classList.toggle('unmarked', !on);
  const toggle = get('.toggle', panel);
  if (!toggle) return;
  toggle.setAttribute('aria-pressed', String(on));
  toggle.textContent = on ? 'Hide marks' : 'Show marks';
}
for (const toggle of all('.toggle')) {
  toggle.hidden = false;
  toggle.onclick = () =>
    setMarks(toggle.closest('article'), toggle.getAttribute('aria-pressed') !== 'true');
}
const dialog = get('#compare'),
  pair = get('.pair', dialog),
  slider = get('[type=range]', dialog),
  marks = get('[type=checkbox]', dialog);
const overview = get('#overview'),
  center = get('#center');
function showOverview(image, caption, locator) {
  const { url, alt, source, w, h, box } = locator;
  const img = get('img', image);
  img.src = url;
  img.alt = alt;
  img.width = w;
  img.height = h;
  get('svg', image)?.remove();
  const svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
  svg.setAttribute('viewBox', '0 0 ' + w + ' ' + h);
  svg.setAttribute('aria-hidden', 'true');
  const rect = document.createElementNS(svg.namespaceURI, 'rect');
  ['x', 'y', 'width', 'height'].forEach((key, i) => rect.setAttribute(key, box[i]));
  rect.setAttribute('fill', 'none');
  rect.setAttribute('stroke', '#ffcf55');
  rect.setAttribute('stroke-width', Math.min(w, h) * 0.007);
  rect.setAttribute('stroke-dasharray', Math.min(w, h) * 0.02);
  svg.append(rect);
  image.append(svg);
  caption.textContent = source + ' · Dashed amber box · Central crop';
}
let stacks;
function adjacent() {
  if (!stacks) stacks = JSON.parse(get('#slice-data').textContent);
  return stacks;
}
dialog.addEventListener('keydown', (e) => {
  if (
    slider.parentElement.hidden ||
    e.target.matches('select,[type=range]') ||
    !['ArrowLeft', 'ArrowRight'].includes(e.key)
  )
    return;
  e.preventDefault();
  slider.value = Number(slider.value) + (e.key === 'ArrowLeft' ? -1 : 1);
  slider.oninput();
});
for (const button of all('.zoom')) {
  button.disabled = false;
  button.onclick = () => {
    const panel = button.closest('article');
    const tiles = all('.zoom', panel),
      idx = tiles.indexOf(button);
    get('h2', dialog).textContent = get('h3', panel).innerText;
    get('p.limit', dialog).textContent = get('.limit', panel).innerText;
    pair.replaceChildren();
    const selectTile = (select) => tiles[select.selectedIndex];
    const selected = () => all('select', pair).map(selectTile);
    const frames = (tile) => tile.dataset.offsets.split(',').filter(Boolean).map(Number);
    const headFor = (tile) => get('thead tr', panel).cells[tile.parentElement.cellIndex];
    let whole = false;
    let offsets;
    function draw() {
      const offset = offsets[Number(slider.value)];
      slider.parentElement.hidden = center.hidden = whole || offsets.length === 1;
      marks.parentElement.hidden = !whole && !selected().some((t) => get('svg', t));
      overview.setAttribute('aria-pressed', String(whole));
      overview.textContent = whole ? 'Show crop' : 'Whole view';
      center.disabled = offset === 0;
      if (offset !== 0 && document.activeElement === marks) slider.focus();
      marks.disabled = offset !== 0;
      get('output', dialog).textContent =
        offset === 0 ? 'Center' : (offset > 0 ? '+' : '') + offset;
      for (const select of all('select', pair)) {
        const tile = selectTile(select);
        const image = get('.image', tile).cloneNode(true);
        const caption = tile.nextElementSibling.cloneNode(true);
        if (whole) showOverview(image, caption, adjacent()[tile.dataset.index].locator);
        else if (offset !== 0) {
          const [url, source] = adjacent()[tile.dataset.index].slices[offset];
          get('img', image).src = url;
          get('img', image).alt = tile.dataset.label + ' · ' + source;
          get('svg', image)?.remove();
          caption.textContent = source;
        }
        const holder = get('.holder', select.parentElement);
        holder.replaceChildren(image);
        const metric = get('strong', tile);
        if (metric && offset === 0 && !whole) holder.append(metric.cloneNode(true));
        const link = get('a', headFor(tile)).cloneNode(true);
        link.textContent = 'Read ' + tile.dataset.label + ' ↗';
        link.onclick = () => {
          dialog.close();
          get(link.hash).open = true;
        };
        holder.append(caption, link);
      }
    }
    function reset() {
      const views = selected();
      overview.hidden = views.some((t) => t.dataset.locator !== '1');
      if (overview.hidden) whole = false;
      const days = views.map((t) => Date.parse(headFor(t).dataset.date));
      const gap = (days[1] - days[0]) / 86400000;
      get('.gap-days', dialog).textContent =
        views.length === 1
          ? ''
          : views[0] === views[1]
            ? 'Same exam'
            : Number.isFinite(gap)
              ? views[1].dataset.label +
                ' vs ' +
                views[0].dataset.label +
                ' · ' +
                (gap > 0 ? '+' : '') +
                gap +
                (Math.abs(gap) === 1 ? ' day' : ' days')
              : '';
      offsets = [
        0,
        ...frames(views[0]).filter((n) => views.every((t) => frames(t).includes(n))),
      ].sort((a, b) => a - b);
      slider.min = 0;
      slider.max = offsets.length - 1;
      slider.value = offsets.indexOf(0);

      draw();
    }
    for (const pos of tiles.length === 1 ? [0] : idx ? [idx - 1, idx] : [0, 1]) {
      const fig = document.createElement('figure'),
        select = document.createElement('select'),
        holder = document.createElement('div');
      holder.className = 'holder';
      select.setAttribute('aria-label', 'Exam ' + (pair.children.length + 1));
      tiles.forEach((b, i) => select.add(new Option(b.dataset.label, i)));
      select.selectedIndex = pos;
      select.onchange = reset;
      fig.append(select, holder);
      pair.append(fig);
    }
    center.onclick = reset;
    overview.onclick = () => {
      whole = !whole;
      reset();
    };
    slider.oninput = draw;
    marks.checked = !panel.classList.contains('unmarked');
    marks.onchange = () => setMarks(panel, marks.checked);
    reset();
    dialog.showModal();
    dialog.scrollTop = 0;
  };
}
