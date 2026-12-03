// The picture of "the field": a raised patchwork of 5 x 5 plots seen from above at an angle,
// hills and trees behind it, and four grain silos on the hill (one per year).
// One light direction everywhere: tops light, left faces mid, right faces dark.
// Pure drawing; the game model is in index.html.
const FieldScene = (() => {
  const NS = 'http://www.w3.org/2000/svg';
  const el = (name, attrs, text) => { const e = document.createElementNS(NS, name); for (const k in attrs) e.setAttribute(k, attrs[k]); if (text != null) e.textContent = text; return e; };
  const A = 34, B = 19.5, CX = 180, CY = 222, IN = 0.88, TOP = 260;  // plot half-sizes; IN leaves a grass path between plots; TOP = a full silo, in sacks
  const SILO = { xs: [237, 199, 161, 123], w: 26, y0: 42, h: 56 };
  const center = (i, j) => ({ x: CX + (i - j) * A, y: CY + (i + j - 4) * B });
  const diamond = (x, y, a, b) => `M${x} ${y - b} L${x + a} ${y} L${x} ${y + b} L${x - a} ${y}z`;

  // one plant, standing on the ground at (0, 0), about 30 units tall
  function sprite(kind) {
    const g = el('g', { class: 'plant' });
    const add = (name, attrs) => g.append(el(name, attrs));
    add('ellipse', { cx: 0, cy: 1, rx: 9, ry: 2.6, fill: '#000', opacity: .14 });
    if (kind === 0) {            // maize
      add('path', { d: 'M0 -8 q-12 -2 -14 -15 q10 0 14 9z', fill: '#2f8040' });
      add('rect', { x: -1.6, y: -29, width: 3.2, height: 29, rx: 1.6, fill: '#3d9a4b' });
      add('path', { d: 'M0 -4 q12 -3 14 -15 q-10 1 -14 8z', fill: '#4fb35a' });
      add('ellipse', { cx: 3.6, cy: -20, rx: 4.4, ry: 8.4, fill: '#f6c445', transform: 'rotate(14 3.6 -20)' });
      add('ellipse', { cx: 4.8, cy: -21, rx: 1.8, ry: 6, fill: '#ffe08a', transform: 'rotate(14 4.8 -21)' });
      add('path', { d: 'M1 -15 q-1 -8 4 -13', stroke: '#3d9a4b', 'stroke-width': 2.2, fill: 'none', 'stroke-linecap': 'round' });
      add('path', { d: 'M0 -29 l-4 -5 M0 -29 l4 -5 M0 -29 v-5', stroke: '#c9a227', 'stroke-width': 1.4, fill: 'none', 'stroke-linecap': 'round' });
    } else if (kind === 1) {     // potatoes: a low dark bush with white flowers
      add('circle', { cx: -7, cy: -6, r: 7, fill: '#2f7a3d' });
      add('circle', { cx: 6.5, cy: -6, r: 7.5, fill: '#2f7a3d' });
      add('circle', { cx: 0, cy: -12, r: 8, fill: '#3f8f4a' });
      add('circle', { cx: -3, cy: -15, r: 4, fill: '#55a65c' });
      for (const [x, y] of [[-6, -11], [4, -16], [7, -8]]) { add('circle', { cx: x, cy: y, r: 2.4, fill: '#fbf7ee' }); add('circle', { cx: x, cy: y, r: .9, fill: '#f2c230' }); }
    } else if (kind === 2) {     // tomatoes: a green bush with red fruit
      add('circle', { cx: -7, cy: -8, r: 7.5, fill: '#3f9a4b' });
      add('circle', { cx: 7, cy: -9, r: 7.5, fill: '#3f9a4b' });
      add('circle', { cx: 0, cy: -16, r: 8, fill: '#54b05c' });
      for (const [x, y, r] of [[-6, -7, 3.9], [5, -13, 3.9], [2, -4, 3.6], [-2, -17, 3.2]]) { add('circle', { cx: x, cy: y, r, fill: '#e5484d' }); add('circle', { cx: x - r * .35, cy: y - r * .35, r: r * .32, fill: '#ff9b8f' }); }
    } else {                     // carrots: feathery tops and an orange shoulder
      for (const [d, c] of [['M0 -3 q-11 -6 -11 -18', '#4f9e45'], ['M0 -3 q11 -6 11 -18', '#4f9e45'], ['M0 -3 q-4 -10 -4 -24', '#6dbb58'], ['M0 -3 q4 -10 4 -24', '#6dbb58'], ['M0 -3 q0 -12 0 -26', '#82c96a']]) add('path', { d, stroke: c, 'stroke-width': 3, fill: 'none', 'stroke-linecap': 'round' });
      add('path', { d: 'M-5.5 -4 q5.5 -3 11 0 l-5.5 10z', fill: '#f28b30' });
      add('path', { d: 'M-3.5 -3 q2 -1 4 0', stroke: '#ffb36b', 'stroke-width': 1.2, fill: 'none', 'stroke-linecap': 'round' });
    }
    return g;
  }

  function build(svg, mine) {
    svg.setAttribute('viewBox', '0 0 360 330'); svg.replaceChildren(); svg.classList.add('valley');
    const defs = el('defs', {});
    defs.innerHTML = `
      <linearGradient id="fsky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#9fd3f1"/><stop offset="1" stop-color="#e9f6f4"/></linearGradient>
      <radialGradient id="fsun"><stop offset=".45" stop-color="#fff2b8"/><stop offset=".55" stop-color="#ffe489" stop-opacity=".55"/><stop offset="1" stop-color="#ffe489" stop-opacity="0"/></radialGradient>
      <linearGradient id="fsilo" x1="0" x2="1"><stop offset="0" stop-color="#ffffff"/><stop offset=".45" stop-color="#eee9dd"/><stop offset="1" stop-color="#cbc3b1"/></linearGradient>
      <linearGradient id="fgrain" x1="0" x2="1"><stop offset="0" stop-color="#ffdd5c"/><stop offset=".5" stop-color="#f5c21b"/><stop offset="1" stop-color="#d9a414"/></linearGradient>
      <linearGradient id="flow" x1="0" x2="1"><stop offset="0" stop-color="#ef6a62"/><stop offset=".5" stop-color="#d94a45"/><stop offset="1" stop-color="#b8343a"/></linearGradient>
      <linearGradient id="froof" x1="0" x2="1"><stop offset="0" stop-color="#e7746b"/><stop offset="1" stop-color="#b6403a"/></linearGradient>`;
    svg.append(defs);

    // sky, sun, clouds
    svg.append(el('rect', { x: -400, width: 1160, height: 330, fill: 'url(#fsky)' }));
    svg.append(el('circle', { cx: 320, cy: 40, r: 34, fill: 'url(#fsun)' }), el('circle', { cx: 320, cy: 40, r: 15, fill: '#fff0a8' }));
    const cloud = (x, y, s, cls) => {
      const g = el('g', { class: 'cloud ' + cls, transform: `translate(${x} ${y}) scale(${s})` });
      g.append(el('path', { d: 'M-6 6 a9 9 0 0 1 4 -16 a12 12 0 0 1 22 -4 a10 10 0 0 1 16 8 a8 8 0 0 1 2 12z', fill: '#ffffff' }));
      g.append(el('path', { d: 'M-6 6 h44 a8 8 0 0 1 -3 3 h-38z', fill: '#d9ecf5' }));
      return g;
    };
    svg.append(cloud(22, 38, 1, 'c1'), cloud(268, 86, .7, 'c2'));

    // hills: far, middle, ground
    svg.append(el('path', { d: 'M-400 132 C-200 100 0 104 70 112 C140 120 170 96 250 98 C320 100 360 118 760 110 V330 H-400z', fill: '#cfe7bf' }));
    svg.append(el('path', { d: 'M-400 150 C-200 130 -40 128 40 132 C120 136 150 150 200 146 C260 141 300 122 380 126 C500 132 600 140 760 138 V330 H-400z', fill: '#b1d99b' }));
    svg.append(el('rect', { x: -400, y: 160, width: 1160, height: 170, fill: '#98cb82' }));
    // trees on the hill
    const barn = el('g', { transform: 'translate(64 146)' });
    barn.innerHTML = '<ellipse cx="4" cy="1" rx="26" ry="4" fill="#000" opacity=".12"/>' +
      '<rect x="-20" y="-24" width="40" height="24" fill="#d0534b"/><rect x="8" y="-24" width="12" height="24" fill="#b7433c"/>' +
      '<path d="M-23 -23 L0 -40 L23 -23z" fill="#8f3a35"/><path d="M-23 -23 L0 -40 L2 -38.5 L-20 -22z" fill="#a8463f"/>' +
      '<rect x="-7" y="-15" width="14" height="15" fill="#f4efe3"/><path d="M-7 -15 L7 0 M7 -15 L-7 0" stroke="#d0534b" stroke-width="1.6"/>' +
      '<rect x="-3.5" y="-31" width="7" height="6" fill="#f4efe3"/>';
    svg.append(barn);
    for (const [x, y, s] of [[22, 152, 1], [106, 144, .75], [8, 164, .85], [302, 144, .9], [326, 150, 1.05], [350, 158, .8]]) {
      const t = el('g', { transform: `translate(${x} ${y}) scale(${s})` });
      t.append(el('ellipse', { cx: 2, cy: 1, rx: 9, ry: 2.6, fill: '#000', opacity: .12 }));
      t.append(el('rect', { x: -1.6, y: -9, width: 3.2, height: 10, fill: '#8a5a33' }));
      t.append(el('circle', { cx: 0, cy: -16, r: 10, fill: '#3f8f4a' }));
      t.append(el('circle', { cx: -3, cy: -19, r: 6, fill: '#58a85a' }));
      svg.append(t);
    }

    // four silos, one per year; the dashed line is what the village needs for winter
    const silos = SILO.xs.map((x, y) => {
      const g = el('g', { class: 'silo' }), L = x - SILO.w / 2, bot = SILO.y0 + SILO.h;
      g.append(el('ellipse', { cx: x + 3, cy: bot + 1, rx: 17, ry: 3.5, fill: '#000', opacity: .12 }));
      g.append(el('rect', { x: L, y: SILO.y0, width: SILO.w, height: SILO.h, fill: 'url(#fsilo)' }));
      const fill = el('rect', { class: 'grain', x: L, y: bot, width: SILO.w, height: 0, fill: 'url(#fgrain)' });
      g.append(fill);
      for (const f of [.33, .66]) g.append(el('line', { x1: L, x2: L + SILO.w, y1: SILO.y0 + SILO.h * f, y2: SILO.y0 + SILO.h * f, stroke: '#000', 'stroke-opacity': .1, 'stroke-width': 1 }));
      g.append(el('rect', { x: L, y: SILO.y0, width: SILO.w, height: SILO.h, fill: 'none', stroke: '#8a826f', 'stroke-width': 1.2 }));
      g.append(el('path', { d: `M${L - 1.5} ${SILO.y0 + .5} Q${x} ${SILO.y0 - 17} ${L + SILO.w + 1.5} ${SILO.y0 + .5}z`, fill: 'url(#froof)' }));
      const val = el('text', { class: 'sval', x, y: SILO.y0 - 13, 'text-anchor': 'middle' }, '');
      g.append(val, el('text', { class: 'syear', x, y: bot + 12, 'text-anchor': 'middle' }, String(y + 1)));
      svg.append(g);
      return { fill, val, g };
    });
    const needY = SILO.y0 + SILO.h * (1 - 100 / TOP);
    svg.append(el('line', { class: 'winter', x1: 104, x2: 256, y1: needY, y2: needY }));
    svg.append(el('text', { class: 'wlabel', x: 100, y: needY + 4, 'text-anchor': 'end' }, 'חורף'));

    // the field: a raised block of grass, and the plots on it, back to front
    const W = 5 * A, H = 5 * B, D = 9;
    svg.append(el('ellipse', { cx: CX + 8, cy: CY + H + D + 2, rx: W * .9, ry: 10, fill: '#000', opacity: .1 }));
    svg.append(el('path', { d: `M${CX - W} ${CY} L${CX} ${CY + H} v${D} L${CX - W} ${CY + D}z`, fill: '#6fa85c' }));
    svg.append(el('path', { d: `M${CX} ${CY + H} L${CX + W} ${CY} v${D} L${CX} ${CY + H + D}z`, fill: '#5e9450' }));
    svg.append(el('path', { d: diamond(CX, CY, W, H), fill: '#b4dc98' }));
    const tiles = [];
    for (let s = 0; s <= 8; s++) for (let i = 0; i <= 4; i++) {
      const j = s - i; if (j < 0 || j > 4) continue;
      const c = center(i, j), n = i * 5 + j, a = A * IN, b = B * IN, g = el('g', { class: 'tile' + (n === mine ? ' mine' : '') });
      g.append(el('path', { class: 'lside', d: `M${c.x - a} ${c.y} L${c.x} ${c.y + b} v3.5 L${c.x - a} ${c.y + 3.5}z` }));
      g.append(el('path', { class: 'rside', d: `M${c.x} ${c.y + b} L${c.x + a} ${c.y} v3.5 L${c.x} ${c.y + b + 3.5}z` }));
      g.append(el('path', { class: 'soil', d: diamond(c.x, c.y, a, b) }));
      for (const k of [-1, 0, 1]) g.append(el('path', { class: 'furrow', d: `M${c.x - a / 2 + k * 8.5} ${c.y - b / 2 + k * 4.8} l${a * .7} ${b * .7}` }));
      if (n === mine) g.append(el('path', { class: 'ring', d: diamond(c.x, c.y, a, b) }));
      g.append(el('circle', { class: 'puff', cx: c.x, cy: c.y - 4, r: 6 }));
      const holder = el('g', {}); g.append(holder);
      svg.append(g);
      tiles[n] = { g, holder, c, n };
    }

    // a pin over the visitor's plot, shown while they choose
    const pin = el('g', { class: 'pin' });
    if (tiles[mine]) {
      const c = tiles[mine].c, wrap = el('g', { transform: `translate(${c.x} ${c.y - 26})` });
      pin.append(el('path', { d: 'M0 0 c-7 -9 -9 -12 -9 -16 a9 9 0 0 1 18 0 c0 4 -2 7 -9 16z', fill: '#f47230', stroke: '#ffffff', 'stroke-width': 1.5 }));
      pin.append(el('circle', { cx: 0, cy: -16, r: 3.4, fill: '#ffffff' }));
      wrap.append(pin); svg.append(wrap);
    }
    const over = el('g', {}); svg.append(over);      // speech bubbles and flying grain go on top
    return { tiles, silos, over, pin };
  }

  // plant a plot with four plants of one kind; they pop up after `delay` ms
  function sow(tile, kind, delay = 0) {
    tile.g.classList.remove('sick'); tile.g.dataset.crop = kind;
    tile.g.style.setProperty('--d', delay + 'ms');
    const spots = [[-.29, -.29], [.29, -.29], [-.29, .29], [.29, .29]].map(([u, v]) => ({ x: tile.c.x + (u - v) * A, y: tile.c.y + (u + v) * B + 2 })).sort((p, q) => p.y - q.y);
    tile.holder.replaceChildren(...spots.map((p, k) => {
      const at = el('g', { transform: `translate(${p.x.toFixed(1)} ${p.y.toFixed(1)}) scale(.56)` }), s = sprite(kind);
      s.style.animationDelay = (delay + k * 45) + 'ms'; at.append(s); return at;
    }));
  }
  function clear(tile) { tile.g.classList.remove('sick'); delete tile.g.dataset.crop; tile.holder.replaceChildren(); }
  // the disease reaches this plot after `delay` ms
  function blight(tile, delay = 0) { tile.g.style.setProperty('--d', delay + 'ms'); tile.g.classList.add('sick'); }

  return { build, sprite, sow, clear, blight, el, SILO, TOP, center };
})();
