// The model behind "the majority decides".
//
// Two jars; one holds a few more balls. N people (N odd) each say which jar holds more, and
// the majority decides. Alone, each person is right with probability P, independently.
// A counting app is right with probability Q and tells everybody the same answer.
// With the app around, each person asks it with probability `share` and then votes as it
// says; the others vote by their own eyes.
const MajorityModel = (() => {
  const N = 101, P = 0.6, Q = 0.8;

  const logFact = [0];
  function lf(k) { while (logFact.length <= k) logFact.push(logFact[logFact.length - 1] + Math.log(logFact.length)); return logFact[k]; }
  // P(Binomial(n, x) >= m)
  function tail(n, x, m) {
    if (x <= 0) return m <= 0 ? 1 : 0;
    if (x >= 1) return 1;
    const lx = Math.log(x), l1 = Math.log(1 - x);
    let s = 0;
    for (let k = m; k <= n; k++) s += Math.exp(lf(n) - lf(k) - lf(n - k) + k * lx + (n - k) * l1);
    return Math.min(1, s);
  }
  // exact chances of being right, for one person and for the majority
  const person = share => share * Q + (1 - share) * P;
  function majority(share) {
    const m = (N + 1) / 2;
    return Q * tail(N, share + (1 - share) * P, m) + (1 - Q) * tail(N, (1 - share) * P, m);
  }

  // One question = fixed random draws, so that changing `share` moves people smoothly.
  function question(rand) {
    const side = rand() < 0.5 ? 0 : 1;                 // which jar holds more: 0 left, 1 right
    const big = 46 + Math.floor(rand() * 7), small = big - 4 - Math.floor(rand() * 3);
    const counts = side === 0 ? [big, small] : [small, big];
    const machine = rand(), ask = [], own = [], order = [];
    for (let i = 0; i < N; i++) { ask.push(rand()); own.push(rand()); order.push(i); }
    for (let i = N - 1; i > 0; i--) { const j = Math.floor(rand() * (i + 1)); [order[i], order[j]] = [order[j], order[i]]; }
    return { side, counts, machine, ask, own, order };
  }

  function outcome(qn, share) {       // share = 0 means there is no app
    const appRight = qn.machine < Q, appSide = appRight ? qn.side : 1 - qn.side;
    const asked = [], vote = [], tally = [0, 0];
    let askers = 0;
    for (let i = 0; i < N; i++) {
      asked[i] = qn.ask[i] < share;
      vote[i] = asked[i] ? appSide : (qn.own[i] < P ? qn.side : 1 - qn.side);
      tally[vote[i]]++; if (asked[i]) askers++;
    }
    const top = tally[1] > tally[0] ? 1 : 0;
    return { appRight, appSide, asked, vote, tally, askers, top, majorityRight: top === qn.side, personRight: i => vote[i] === qn.side };
  }

  return { N, P, Q, tail, person, majority, question, outcome };
})();
if (typeof module !== 'undefined') module.exports = MajorityModel;
