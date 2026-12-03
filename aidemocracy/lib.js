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

  const ease = t => t < 0.5 ? 2 * t * t : 1 - Math.pow(-2 * t + 2, 2) / 2;
  const clamp01 = t => Math.min(1, Math.max(0, t));

  // run step(t) with t going 0..1 (eased); with reduced motion, jump to the end
  function tween(ms, step, done) {
    if (reduce || typeof requestAnimationFrame !== 'function') { step(1); if (done) done(); return; }
    const t0 = performance.now();
    const frame = now => {
      const t = Math.min(1, (now - t0) / ms);
      step(ease(t));
      if (t < 1) requestAnimationFrame(frame); else if (done) done();
    };
    requestAnimationFrame(frame);
  }

  // run step(elapsedMs) until `ms` have passed; with reduced motion, jump to the end
  function timeline(ms, step, done) {
    if (reduce || typeof requestAnimationFrame !== 'function') { step(ms); if (done) done(); return; }
    const t0 = performance.now();
    const frame = now => {
      const e = Math.min(ms, now - t0);
      step(e);
      if (e < ms) requestAnimationFrame(frame); else if (done) done();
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
    if (!small) svg.append(el('ellipse', { class: 'jshadow', cx: 150, cy: 284, rx: 104, ry: 8 }));
    svg.append(el('path', { class: 'glass', d: 'M105 16 H195 V30 C195 50 250 52 250 78 V256 Q250 282 224 282 H76 Q50 282 50 256 V78 C50 52 105 50 105 30 Z' }));
    svg.append(g);
    svg.append(el('rect', { class: 'lid', x: 98, y: 6, width: 104, height: 14, rx: 5 }));
    if (!small) svg.append(el('path', { class: 'shine', d: 'M66 96 V236' }));
    return balls.length;
  }
  function jarCapacity() { return jarSlots(4.4).reduce((a, r) => a + r.length, 0); }

  // ---- the page frame every exhibit shares: a heading, a line under it, buttons, progress ----
  const $ = id => document.getElementById(id);
  function html(tag, cls, inner) { const e = document.createElement(tag); if (cls) e.className = cls; if (inner != null) e.innerHTML = inner; return e; }
  // short sentences in a heading stay whole, so a line never ends with one stray word
  function say(h, s) {
    const parts = h.split(/(?<=[.!?:]) /);
    $('h').replaceChildren(...parts.flatMap((t, n) => { const e = document.createElement('span'); e.textContent = t; if (t.length <= 30) e.className = 'keep'; return n ? [' ', e] : [e]; }));
    $('s').innerHTML = s || '';
  }
  function buttons(list) {
    const act = $('act'); act.replaceChildren();
    for (const b of list) {
      const e = b.href ? html('a', 'btn' + (b.alt ? ' alt' : ''), b.label) : html('button', 'btn' + (b.alt ? ' alt' : ''), b.label);
      if (b.href) e.href = b.href; else { e.type = 'button'; e.addEventListener('click', b.on); if (b.off) e.disabled = true; }
      if (b.id) e.id = b.id;
      act.append(e);
    }
  }
  function progress(steps, step) {
    const s = $('steps'); if (!s) return; s.replaceChildren();
    steps.forEach((k, i) => { const d = document.createElement('i'); if (i <= steps.indexOf(step)) d.className = 'on'; s.append(d); });
  }
  function slider(min, max, value, knob, label) {
    const wrap = html('div', 'slide'), input = document.createElement('input');
    input.type = 'range'; input.min = min; input.max = max; input.step = 1; input.value = value;
    if (knob) input.style.setProperty('--knob', knob);
    if (label) input.setAttribute('aria-label', label);
    wrap.append(input);
    return { wrap, input };
  }

  // three stacks of gold coins; frac = how full the treasury is (0..1)
  const STACKS = [{ x: 16, n: 7 }, { x: 44, n: 10 }, { x: 72, n: 8 }];
  function drawCoins(svg, frac) {
    if (!svg.dataset.ready) { svg.setAttribute('viewBox', '0 0 88 64'); svg.dataset.ready = 1; }
    svg.replaceChildren(el('ellipse', { cx: 44, cy: 58, rx: 42, ry: 4.5, class: 'cshadow' }));
    for (const st of STACKS) {
      const k = Math.round(st.n * Math.max(0, Math.min(1, frac)));
      for (let c = 0; c < k; c++) {
        const y = 55 - c * 4.6, x = st.x + ((c * 7) % 3 - 1) * .7;
        svg.append(el('path', { d: `M${x - 12} ${y - 3} v3 a12 3.6 0 0 0 24 0 v-3z`, class: 'cside' }));
        svg.append(el('ellipse', { cx: x, cy: y - 3, rx: 12, ry: 3.6, class: 'ctop' }));
      }
    }
  }

  return { el, rng, gauss, tween, timeline, ease, clamp01, reduce, drawJar, drawCoins, jarCapacity, BALLS, $, html, say, buttons, progress, slider };
})();
if (typeof module !== 'undefined') module.exports = AID;
