// The model behind "a copy of a copy".
//
// A drawing is a grid of ink values between 0 and 1. Each "machine" learns the picture it is
// shown and draws it again, a little less sharply: the picture is smoothed (BLUR), disturbed
// by a little noise (NOISE), and every cell is pushed back towards ink or paper (CONTRAST
// around THRESHOLD). Thin details fall under the threshold and disappear; thick parts swell.
// With `keep` > 0, every machine also sees that share of the original human drawing.
//
// This is a parable, not a language model: what it shares with real "model collapse" is that
// what is rare or fine is lost first when machines learn from machines.
const CopyModel = (() => {
  const G = 56, BLUR = 1.25, NOISE = 0.1, CONTRAST = 7, THRESHOLD = 0.4;
  const R = 3, kernel = [];
  for (let d = -R; d <= R; d++) kernel.push(Math.exp(-d * d / (2 * BLUR * BLUR)));
  const ksum = kernel.reduce((a, b) => a + b, 0);

  function blur(src) {
    const tmp = new Float32Array(G * G), out = new Float32Array(G * G);
    for (let y = 0; y < G; y++) for (let x = 0; x < G; x++) {
      let s = 0;
      for (let d = -R; d <= R; d++) { const xx = x + d; if (xx >= 0 && xx < G) s += src[y * G + xx] * kernel[d + R]; }
      tmp[y * G + x] = s / ksum;
    }
    for (let y = 0; y < G; y++) for (let x = 0; x < G; x++) {
      let s = 0;
      for (let d = -R; d <= R; d++) { const yy = y + d; if (yy >= 0 && yy < G) s += tmp[yy * G + x] * kernel[d + R]; }
      out[y * G + x] = s / ksum;
    }
    return out;
  }

  function noises(rand, generations) {
    const list = [];
    for (let g = 0; g < generations; g++) { const n = new Float32Array(G * G); for (let i = 0; i < n.length; i++) n[i] = rand() * 2 - 1; list.push(blur(n)); }
    return list;
  }

  function step(prev, original, noise, keep) {
    const b = blur(prev), out = new Float32Array(G * G);
    for (let i = 0; i < out.length; i++) {
      const seen = (1 - keep) * b[i] + keep * original[i];
      out[i] = 1 / (1 + Math.exp(-CONTRAST * (seen + NOISE * 4 * noise[i] - THRESHOLD) * 2));
    }
    return out;
  }

  function run(original, noiseList, keep) {
    const out = []; let cur = original;
    for (const n of noiseList) { cur = step(cur, original, n, keep); out.push(cur); }
    return out;
  }
  // how much of the picture is still where the original had it (1 = identical, 0 = unrelated)
  function likeness(a, b) {
    let ab = 0, aa = 0, bb = 0;
    for (let i = 0; i < a.length; i++) { ab += a[i] * b[i]; aa += a[i] * a[i]; bb += b[i] * b[i]; }
    return aa && bb ? ab / Math.sqrt(aa * bb) : 0;
  }

  return { G, blur, noises, step, run, likeness };
})();
if (typeof module !== 'undefined') module.exports = CopyModel;
