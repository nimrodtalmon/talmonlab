// The picture of "the field": a valley of 5 x 5 plots seen from above at an angle, four grain
// silos on the hill (one per year), sun and clouds. Pure drawing; the model is in index.html.
const FieldScene = (() => {
  const NS = 'http://www.w3.org/2000/svg';
  const el = (name, attrs, text) => { const e = document.createElementNS(NS, name); for (const k in attrs) e.setAttribute(k, attrs[k]); if (text != null) e.textContent = text; return e; };
  const A = 30, B = 17, CX = 180, CY = 208, TOP = 260;       // tile half-width and half-height; TOP = a full silo, in sacks
  const SILO = { xs: [237, 199, 161, 123], w: 26, y0: 40, h: 58 };
  const center = (i, j) => ({ x: CX + (i - j) * A, y: CY + (i + j - 4) * B });

  // a small plant, standing on the ground at (0, 0)
  function sprite(kind) {
    const g = el('g', { class: 'plant' });
    const add = (name, attrs) => g.append(el(name, attrs));
    if (kind === 0) {            // maize
      add('path', { d: 'M0 -9 q-11 -3 -12 -15 q9 1 12 9z', fill: '#3f9b4b' });
      add('path', { d: 'M0 -5 q11 -3 12 -14 q-9 1 -12 8z', fill: '#4cae58' });
      add('rect', { x: -1.5, y: -26, width: 3, height: 26, rx: 1.5, fill: '#3f9b4b' });
      add('ellipse', { cx: 3.5, cy: -19, rx: 4.2, ry: 8, fill: '#f5c21b', transform: 'rotate(14 3.5 -19)' });
      add('path', { d: 'M0 -26 q-2 -5 -5 -6 M0 -26 q2 -5 5 -6', stroke: '#c9a227', 'stroke-width': 1.4, fill: 'none', 'stroke-linecap': 'round' });
    } else if (kind === 1) {     // potatoes
      for (const [x, y, r] of [[-6, -6, 6.5], [5, -7, 7], [0, -12, 6.5]]) add('circle', { cx: x, cy: y, r, fill: '#3b8c4a' });
      add('ellipse', { cx: -6, cy: 1, rx: 5, ry: 3.6, fill: '#b98d5e' });
      add('ellipse', { cx: 5.5, cy: 2, rx: 4.4, ry: 3.2, fill: '#c69a69' });
    } else if (kind === 2) {     // tomatoes
      for (const [x, y, r] of [[-6, -8, 7.5], [6, -9, 7.5], [0, -16, 7.5]]) add('circle', { cx: x, cy: y, r, fill: '#4cae58' });
      for (const [x, y] of [[-6, -7], [4.5, -13], [2.5, -4]]) add('circle', { cx: x, cy: y, r: 3.6, fill: '#e5484d' });
    } else {                     // carrots
      add('path', { d: 'M0 -2 q-9 -6 -9 -17 M0 -2 q0 -9 0 -21 M0 -2 q9 -6 9 -17', stroke: '#3f9b4b', 'stroke-width': 3.2, fill: 'none', 'stroke-linecap': 'round' });
      add('path', { d: 'M-4.5 -3 h9 l-4.5 11z', fill: '#f28b30' });
    }
    return g;
  }

  function build(svg, mine) {
    svg.setAttribute('viewBox', '0 0 360 310'); svg.replaceChildren(); svg.classList.add('valley');
    const defs = el('defs', {});
    defs.innerHTML = '<linearGradient id="fsky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#bfe3f6"/><stop offset="1" stop-color="#eef8fb"/></linearGradient>';
    svg.append(defs);
    svg.append(el('rect', { x: -400, width: 1160, height: 310, fill: 'url(#fsky)' }));
    svg.append(el('circle', { cx: 318, cy: 42, r: 19, fill: '#ffe08a' }));
    const cloud = (x, y, s, cls) => { const g = el('g', { class: 'cloud ' + cls, transform: `translate(${x} ${y}) scale(${s})` }); for (const [cx, cy, r] of [[0, 0, 11], [13, -5, 13], [27, 0, 10], [13, 4, 12]]) g.append(el('circle', { cx, cy, r, fill: '#ffffff', opacity: .9 })); return g; };
    svg.append(cloud(30, 34, 1, 'c1'), cloud(262, 82, .7, 'c2'));
    svg.append(el('ellipse', { cx: 90, cy: 190, rx: 190, ry: 92, fill: '#a9d99a' }));
    svg.append(el('ellipse', { cx: 290, cy: 200, rx: 180, ry: 96, fill: '#97cf88' }));
    svg.append(el('ellipse', { cx: -160, cy: 215, rx: 200, ry: 80, fill: '#a9d99a' }));
    svg.append(el('ellipse', { cx: 540, cy: 205, rx: 210, ry: 86, fill: '#a9d99a' }));
    svg.append(el('rect', { x: -400, y: 150, width: 1160, height: 160, fill: '#8cc77c' }));

    // four silos, one per year; the dashed line is what the village needs for winter
    const silos = SILO.xs.map((x, y) => {
      const g = el('g', {});
      g.append(el('ellipse', { cx: x, cy: SILO.y0, rx: SILO.w / 2, ry: 7, fill: '#d94f4f' }));
      g.append(el('rect', { x: x - SILO.w / 2, y: SILO.y0, width: SILO.w, height: SILO.h, fill: '#f4f1ea' }));
      const fill = el('rect', { class: 'grain', x: x - SILO.w / 2, y: SILO.y0 + SILO.h, width: SILO.w, height: 0, fill: '#f5c21b' });
      g.append(fill);
      g.append(el('rect', { x: x - SILO.w / 2, y: SILO.y0, width: SILO.w, height: SILO.h, fill: 'none', stroke: '#7c7468', 'stroke-width': 1.5 }));
      const val = el('text', { class: 'sval', x, y: SILO.y0 - 12, 'text-anchor': 'middle' }, '');
      g.append(val, el('text', { class: 'syear', x, y: SILO.y0 + SILO.h + 13, 'text-anchor': 'middle' }, String(y + 1)));
      svg.append(g);
      return { fill, val, g };
    });
    const needY = SILO.y0 + SILO.h * (1 - 100 / TOP);
    svg.append(el('line', { class: 'winter', x1: 104, x2: 256, y1: needY, y2: needY }));
    svg.append(el('text', { class: 'wlabel', x: 100, y: needY + 4, 'text-anchor': 'end' }, 'חורף'));

    // the plots, back to front
    const tiles = [];
    for (let s = 0; s <= 8; s++) for (let i = 0; i <= 4; i++) {
      const j = s - i; if (j < 0 || j > 4) continue;
      const c = center(i, j), n = i * 5 + j, g = el('g', { class: 'tile' + (n === mine ? ' mine' : '') });
      g.append(el('path', { class: 'side', d: `M${c.x - A} ${c.y} L${c.x} ${c.y + B} L${c.x + A} ${c.y} v6 L${c.x} ${c.y + B + 6} L${c.x - A} ${c.y + 6}z` }));
      g.append(el('path', { class: 'soil', d: `M${c.x} ${c.y - B} L${c.x + A} ${c.y} L${c.x} ${c.y + B} L${c.x - A} ${c.y}z` }));
      for (const k of [-1, 0, 1]) g.append(el('path', { class: 'furrow', d: `M${c.x - A / 2 + k * 9} ${c.y - B / 2 + k * 5.1} l${A * 0.72} ${B * 0.72}` }));
      const holder = el('g', { transform: `translate(${c.x} ${c.y + 3})` });
      g.append(holder);
      if (n === mine) g.append(el('path', { class: 'ring', d: `M${c.x} ${c.y - B} L${c.x + A} ${c.y} L${c.x} ${c.y + B} L${c.x - A} ${c.y}z` }));
      svg.append(g);
      tiles[n] = { g, holder, c, n };
    }
    // a pin over the visitor's plot, shown while they choose
    const pin = el('g', { class: 'pin' });
    if (tiles[mine]) {
      const c = tiles[mine].c;
      pin.setAttribute('transform', `translate(${c.x} ${c.y - 30})`);
      pin.append(el('path', { d: 'M0 0 c-7 -9 -9 -12 -9 -16 a9 9 0 0 1 18 0 c0 4 -2 7 -9 16z', fill: '#f47230', stroke: '#ffffff', 'stroke-width': 1.5 }));
      pin.append(el('circle', { cx: 0, cy: -16, r: 3.4, fill: '#ffffff' }));
      const wrap = el('g', {}); wrap.append(pin); svg.append(wrap);
    }
    const over = el('g', {}); svg.append(over);      // speech bubbles and flying grain go on top
    return { tiles, silos, over, needY, pin };
  }

  return { build, sprite, el, SILO, TOP, center };
})();
