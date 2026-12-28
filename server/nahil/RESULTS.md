# Nahil: results

Only what is solid enough to repeat. Every number comes with its sample size; an interval is
the 95% Wilson interval. Raw results are in `results/`.

## Tournament 1 (27 December 2026): 20 reading and 20 opinion tasks, seed 1

Six simulated phones (2 weak: Qwen3.5 0.8B; 3 mid: Gemma 4 E2B; 1 strong: Qwen3.5 4B), six
work constitutions, and one phone alone. 520 jobs. Status: PRELIMINARY. Forty tasks give wide
intervals (about plus or minus 15 points), and the wrong answers were read for only part of
the tasks. Nothing here is yet confirmed on a second seed.

| Row | Correct of 40 | Interval | Wait (s) | Work (phone-s) |
|---|---|---|---|---|
| one phone alone, no time limit | 23 | 42% to 71% | 29 | 29 |
| fast (take from the board, no check) | 21 | 37% to 67% | 10 | 27 |
| board (take, peer check, redo) | 20 | 35% to 65% | 14 | 33 |
| foreman (strongest plans and merges) | 23 | 42% to 71% | 16 | 35 |
| pairs (2 copies, must agree) | 24 | 45% to 74% | 32 | 71 |
| vote (3 copies, majority) | 27 | 52% to 80% | 26 | 87 |
| careful (2 copies, the owner is asked on a dispute) | 29 | 57% to 84% | 14 | 52 |

"careful" put 1.8 questions per job to its owner, answered by an oracle that knows the right
answer, so it is an upper mark for asking people, not a fair competitor.

What the numbers support so far:

1. Reading: the swarm's gain is time, not accuracy. Without checks the swarm is as accurate
   as one phone alone (10 of 20 against 12 of 20) and about four times faster (12 s against
   50 s of simulated waiting). In the same waiting time one phone alone reads only part of
   the pile and gets 1 to 3 of 20.
2. Opinion questions: several independent answers help. One answer: 11 of 20. Two or three
   answers with agreement: 14 or 15 of 20. Not yet significant at this size.
3. Who writes the final answer matters. With the strongest phone as lead, askers with a weak
   phone got 6 of 7 reading tasks instead of 3 of 7.
4. A check by a weaker phone can hurt. Under "board" and "foreman" askers with the strong phone
   fell from 4 of 4 to 2 of 4 on opinion questions (a tiny sample; the mechanism is to be
   confirmed on the boards).
5. Questions that need facts from two documents fail almost everywhere (0 to 3 of 8). Read on
   the boards for two tasks: a weak phone reading a document misses its fact, and with one
   copy the fact is then lost; and a single passage holding half of the answer is often
   judged "nothing".

## Experiment 1 (28 December 2026): how a passage is asked

One reading call per passage, three wordings, three models. The passages are those of the 20
reading tasks of seed 1: all 24 passages that hold a fact the answer needs, and 80 others
drawn at random. "Found" is the share of the 24 judged to hold a fact; "flagged" is the share
of the 80 others wrongly judged so. Status: a development measurement on the tasks the
wordings were tuned on; to be confirmed end to end by tournament 2 on fresh tasks.

| Wording | Weak (0.8B) | Mid (E2B) | Strong (4B) |
|---|---|---|---|
| A. "a fact that helps answer the question" (tournament 1) | found 13 of 24, flagged 24 of 80 | found 18, flagged 8 | found 12, flagged 0 |
| B. "any fact needed, even one part of it" | found 1 of 24, flagged 1 of 296 (all others) | found 21, flagged 16 | found 24, flagged 36 |
| C. the strong phone first lists the facts needed; "does the passage state one of them?" | found 17, flagged 23 | found 24, flagged 9 | found 24, flagged 28 |

What it supports:

1. Listing the needed facts first (C) raises what the mid model finds from 18 to 24 of 24 at
   the same rate of false alarms. C is now the reading prompt whenever the rules have a plan.
2. The weak model is a poor reader under every wording: it misses about a third to a half of
   the facts and flags about three passages in ten that hold nothing.
3. "Strong" is not one scale. The 4B model is the most careful under A (no false alarm, half
   of the facts missed) and careless under B and C (every fact found, a third or more of the
   empty passages flagged). The mid model is the best reader of the three.

## For Nimrod

Nothing yet.
