// The model behind "ask the audience".
//
// A question has four answers; one is right and one is a tempting wrong answer (the decoy).
// 100 virtual people vote. Alone, a person picks the right answer with probability 0.45,
// the decoy with 0.25, and each of the other two with 0.15: nobody is good, but mistakes
// scatter. The assistant is right with probability MACHINE and otherwise falls for the
// decoy; it gives everybody the same answer. With the assistant around, each person uses it
// with probability USE and votes for whatever it says.
const AudienceModel = (() => {
  const N = 100, ALONE = [0.45, 0.25, 0.15, 0.15], USE = 0.7, MACHINE = 0.75;
  const COUNTS = [30, 28, 25, 23];   // how often each shape appears in the picture: right, decoy, other, other

  function round(rand, ai, forceMachineRight) {
    const order = [0, 1, 2, 3];
    for (let i = 3; i > 0; i--) { const j = Math.floor(rand() * (i + 1)); [order[i], order[j]] = [order[j], order[i]]; }
    const correct = order[0], decoy = order[1];
    const counts = [0, 0, 0, 0];
    order.forEach((k, i) => { counts[k] = COUNTS[i]; });
    const machineRight = ai ? (forceMachineRight == null ? rand() < MACHINE : forceMachineRight) : null;
    const machineAnswer = ai ? (machineRight ? correct : decoy) : null;
    const people = [], tally = [0, 0, 0, 0];
    let phones = 0;
    for (let i = 0; i < N; i++) {
      const u = rand();
      const own = order[u < ALONE[0] ? 0 : u < ALONE[0] + ALONE[1] ? 1 : u < ALONE[0] + ALONE[1] + ALONE[2] ? 2 : 3];
      const phone = ai && rand() < USE;
      const vote = phone ? machineAnswer : own;
      people.push({ own, phone, vote });
      tally[vote]++;
      if (phone) phones++;
    }
    let top = 0;
    for (let k = 1; k < 4; k++) if (tally[k] > tally[top]) top = k;
    const tied = tally.filter(v => v === tally[top]).length > 1;
    return { ai, correct, decoy, counts, machineRight, machineAnswer, people, tally, top, phones, crowdRight: top === correct && !tied };
  }

  // how often the audience's top answer is right, over many questions
  function longRun(rand, ai, questions) {
    let right = 0;
    for (let i = 0; i < questions; i++) if (round(rand, ai).crowdRight) right++;
    return right / questions;
  }

  const personAlone = ALONE[0];
  const personAi = USE * MACHINE + (1 - USE) * ALONE[0];
  return { N, ALONE, USE, MACHINE, round, longRun, personAlone, personAi };
})();
if (typeof module !== 'undefined') module.exports = AudienceModel;
