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
all('.context a,.series-link').forEach(
  (a) =>
    (a.onclick = () => {
      get(a.hash).open = true;
    }),
);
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
    const frames = (tile) => adjacent()[tile.dataset.index];
    let offsets;
    function draw() {
      const offset = offsets[Number(slider.value)];
      if (offset !== 0 && document.activeElement === marks) slider.focus();
      marks.disabled = offset !== 0;
      get('output', dialog).textContent =
        offset === 0 ? 'Center' : (offset > 0 ? '+' : '') + offset;
      for (const select of all('select', pair)) {
        const tile = selectTile(select);
        const image = get('.image', tile).cloneNode(true);
        const caption = tile.nextElementSibling.cloneNode(true);
        if (offset !== 0) {
          const [url, source] = frames(tile)[offset];
          get('img', image).src = url;
          get('img', image).alt = tile.dataset.label + ' · ' + source;
          get('svg', image)?.remove();
          caption.textContent = source;
        }
        const holder = get('.holder', select.parentElement);
        holder.replaceChildren(image);
        const metric = get('strong', tile);
        if (metric && offset === 0) holder.append(metric.cloneNode(true));
        holder.append(caption);
      }
    }
    function reset() {
      const views = selected();
      offsets = [
        0,
        ...Object.keys(frames(views[0]))
          .map(Number)
          .filter((n) => views.every((t) => Object.hasOwn(frames(t), n))),
      ].sort((a, b) => a - b);
      slider.min = 0;
      slider.max = offsets.length - 1;
      slider.value = offsets.indexOf(0);
      slider.parentElement.hidden = offsets.length === 1;
      marks.parentElement.hidden = !views.some((t) => get('svg', t));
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
    slider.oninput = draw;
    marks.checked = !panel.classList.contains('unmarked');
    marks.onchange = () => setMarks(panel, marks.checked);
    reset();
    dialog.showModal();
    dialog.scrollTop = 0;
  };
}
