// The model behind "the jar".
//
// A jar holds `truth` balls. 100 virtual people each guess alone: unbiased, with a typical
// error of about a third of the truth (SIGMA). A counting app gives everybody the same
// number; it is more accurate than a person (APP) but not exact. After seeing the app, each
// person moves part of the way from their own guess towards the app's number. `level`
// (0..1) says how far; people differ a little in how far they move (`lean`).
const JarModel = (() => {
  const SIGMA = 0.35, APP = 0.15, N = 100;

  function world(rand, gauss, fixed) {
    const truth = fixed ? fixed.truth : 240 + Math.floor(rand() * 290);
    const app = fixed ? fixed.app : Math.max(20, Math.round(truth * (1 + APP * gauss(rand))));
    const own = [], lean = [];
    for (let i = 0; i < N; i++) {
      own.push(Math.max(Math.round(truth * 0.15), Math.round(truth * (1 + SIGMA * gauss(rand)))));
      lean.push(Math.exp(0.5 * gauss(rand)));
    }
    return { truth, app, own, lean };
  }

  // everybody's guess after seeing the app, at a given level of listening
  function after(w, level) {
    return w.own.map((g, i) => Math.round(g + Math.pow(level, w.lean[i]) * (w.app - g)));
  }

  const mean = a => a.reduce((s, v) => s + v, 0) / a.length;

  // typical errors (mean absolute error, as a share of the truth) over many virtual jars
  function makeStats(rand, gauss, jars) {
    const worlds = [];
    for (let j = 0; j < jars; j++) worlds.push(world(rand, gauss));
    return level => {
      let pa = 0, pb = 0, ca = 0, cb = 0;
      for (const w of worlds) {
        const b = after(w, level), t = w.truth;
        pa += mean(w.own.map(g => Math.abs(g - t))) / t;
        pb += mean(b.map(g => Math.abs(g - t))) / t;
        ca += Math.abs(mean(w.own) - t) / t;
        cb += Math.abs(mean(b) - t) / t;
      }
      return { personAlone: pa / jars, personApp: pb / jars, crowdAlone: ca / jars, crowdApp: cb / jars };
    };
  }

  return { SIGMA, APP, N, world, after, mean, makeStats };
})();
if (typeof module !== 'undefined') module.exports = JarModel;
