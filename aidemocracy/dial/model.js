// The model behind "the dial".
//
// n people (n odd) answer a yes/no question; the majority decides.
// Alone, each person is right with probability p, independently of the others.
// The machine is right with probability q and gives everybody the same answer.
// Each person, independently, copies the machine's answer with probability r
// (the dial), and otherwise answers alone.
//
// The curves on the page are exact (binomial sums), not estimates from the animation.
const DialModel = (() => {
  const logFact = [0];
  function lf(k) { while (logFact.length <= k) logFact.push(logFact[logFact.length - 1] + Math.log(logFact.length)); return logFact[k]; }

  // P(Binomial(n, x) >= m)
  function tail(n, x, m) {
    if (m <= 0) return 1;
    if (m > n) return 0;
    if (x <= 0) return 0;
    if (x >= 1) return 1;
    const lx = Math.log(x), l1 = Math.log(1 - x);
    let s = 0;
    for (let k = m; k <= n; k++) s += Math.exp(lf(n) - lf(k) - lf(n - k) + k * lx + (n - k) * l1);
    return Math.min(1, s);
  }

  // probability that one person answers correctly
  function person(p, q, r) { return r * q + (1 - r) * p; }

  // probability that the majority answers correctly
  function majority(n, p, q, r) {
    const m = (n + 1) / 2;
    const whenMachineRight = tail(n, r + (1 - r) * p, m);
    const whenMachineWrong = tail(n, (1 - r) * p, m);
    return q * whenMachineRight + (1 - q) * whenMachineWrong;
  }

  // small seeded generator, so every visitor sees the same sequence of questions
  function rng(seed) {
    let a = seed >>> 0;
    return () => { a = (a + 0x6D2B79F5) >>> 0; let t = a; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
  }

  // One question = fixed random draws. The outcome for any (p, q, r) is read off the same
  // draws, so moving the dial changes the picture smoothly instead of reshuffling it.
  function question(rand, maxN) {
    const copy = new Float64Array(maxN), own = new Float64Array(maxN);
    const machine = rand();
    for (let i = 0; i < maxN; i++) { copy[i] = rand(); own[i] = rand(); }
    return { machine, copy, own };
  }

  function outcome(qn, n, p, q, r) {
    const machineRight = qn.machine < q;
    const copied = new Array(n), right = new Array(n);
    let count = 0;
    for (let i = 0; i < n; i++) {
      copied[i] = qn.copy[i] < r;
      right[i] = copied[i] ? machineRight : qn.own[i] < p;
      if (right[i]) count++;
    }
    return { machineRight, copied, right, count, majorityRight: count >= (n + 1) / 2 };
  }

  return { tail, person, majority, rng, question, outcome };
})();
if (typeof module !== 'undefined') module.exports = DialModel;
