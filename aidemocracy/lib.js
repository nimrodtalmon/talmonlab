// Shared helpers for the aidemocracy exhibits. No dependencies.
const AID = (() => {
  const NS = 'http://www.w3.org/2000/svg';
  const reduce = typeof matchMedia === 'function' && matchMedia('(prefers-reduced-motion: reduce)').matches;

  function el(name, attrs, text) {
    const e = document.createElementNS(NS, name);
    for (const k in attrs) e.setAttribute(k, attrs[k]);
    if (text != null) e.textContent = text;
    return e;
  }

  // small seeded generator (mulberry32)
  function rng(seed) {
    let a = seed >>> 0;
    return () => { a = (a + 0x6D2B79F5) >>> 0; let t = a; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
  }
  function gauss(rand) { let u = 0; while (u === 0) u = rand(); return Math.sqrt(-2 * Math.log(u)) * Math.cos(2 * Math.PI * rand()); }

  // run step(t) with t going 0..1 (eased); with reduced motion, jump to the end
  function tween(ms, step, done) {
    if (reduce || typeof requestAnimationFrame !== 'function') { step(1); if (done) done(); return; }
    const t0 = performance.now();
    const frame = now => {
      const t = Math.min(1, (now - t0) / ms);
      step(t < 0.5 ? 2 * t * t : 1 - Math.pow(-2 * t + 2, 2) / 2);
      if (t < 1) requestAnimationFrame(frame); else if (done) done();
    };
    requestAnimationFrame(frame);
  }

  const BALLS = ['#257de0', '#f2a600', '#00b894', '#ee7fac'];

  // ---- a jar with `count` balls, drawn in a 300 x 300 box ----
  function halfWidth(y) {
    if (y < 30) return 45;
    if (y < 78) { const s = (y - 30) / 48; return 45 + 55 * s * s * (3 - 2 * s); }
    if (y <= 256) return 100;
    const d = y - 256; return 100 - (26 - Math.sqrt(Math.max(0, 26 * 26 - d * d)));
  }
  function jarSlots(r) {
    const slots = [], dy = r * 1.76, dx = r * 2.06;
    let row = 0;
    for (let y = 282 - 5 - r; y > 42; y -= dy, row++) {
      const hw = halfWidth(y) - 5 - r, rowSlots = [];
      for (let x = (row % 2 ? dx / 2 : 0); x <= hw; x += dx) { rowSlots.push(150 + x); if (x > 0) rowSlots.push(150 - x); }
      slots.push(rowSlots.map(x => ({ x, y })));
    }
    return slots;   // rows, from the bottom up
  }
  function drawJar(svg, count, rand, small) {
    const r = 4.4, rows = jarSlots(r);
    svg.setAttribute('viewBox', '0 0 300 300');
    svg.replaceChildren();
    const balls = [];
    let left = count;
    for (const row of rows) {
      if (left <= 0) break;
      const picks = row.slice();
      for (let i = picks.length - 1; i > 0; i--) { const j = Math.floor(rand() * (i + 1)); [picks[i], picks[j]] = [picks[j], picks[i]]; }
      for (const s of picks.slice(0, left)) balls.push(s);
      left -= Math.min(left, picks.length);
    }
    const g = el('g', {});
    for (const b of balls) g.append(el('circle', { cx: (b.x + (rand() - 0.5) * 1.6).toFixed(1), cy: (b.y + (rand() - 0.5) * 1.2).toFixed(1), r, fill: BALLS[Math.floor(rand() * BALLS.length)] }));
    svg.append(el('path', { class: 'glass', d: 'M105 16 H195 V30 C195 50 250 52 250 78 V256 Q250 282 224 282 H76 Q50 282 50 256 V78 C50 52 105 50 105 30 Z' }));
    svg.append(g);
    svg.append(el('rect', { class: 'lid', x: 98, y: 6, width: 104, height: 14, rx: 5 }));
    if (!small) svg.append(el('path', { class: 'shine', d: 'M66 96 V236' }));
    return balls.length;
  }
  function jarCapacity() { return jarSlots(4.4).reduce((a, r) => a + r.length, 0); }

  // ---- the four answer shapes of the audience game ----
  const SHAPES = [
    { key: 'circle', name: 'עיגול', color: '#257de0' },
    { key: 'triangle', name: 'משולש', color: '#f2a600' },
    { key: 'square', name: 'ריבוע', color: '#00b894' },
    { key: 'diamond', name: 'מעוין', color: '#ee7fac' },
  ];
  function shape(k, cx, cy, s) {
    const fill = SHAPES[k].color;
    if (k === 0) return el('circle', { cx, cy, r: s, fill });
    if (k === 1) return el('path', { d: `M${cx} ${cy - s * 1.15} L${cx + s * 1.1} ${cy + s * 0.85} L${cx - s * 1.1} ${cy + s * 0.85} Z`, fill });
    if (k === 2) return el('rect', { x: cx - s * 0.9, y: cy - s * 0.9, width: s * 1.8, height: s * 1.8, fill });
    return el('path', { d: `M${cx} ${cy - s * 1.25} L${cx + s * 1.05} ${cy} L${cx} ${cy + s * 1.25} L${cx - s * 1.05} ${cy} Z`, fill });
  }

  return { el, rng, gauss, tween, reduce, drawJar, jarCapacity, SHAPES, shape, BALLS };
})();
if (typeof module !== 'undefined') module.exports = AID;
