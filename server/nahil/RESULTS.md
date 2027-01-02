# Nahil: results

Only what is solid enough to repeat. Every number comes with its sample size; an interval is
the 95% Wilson interval. Raw results are in `results/`; `python3 results/verify.py` recomputes the headline numbers of this file from them (33 checks, all as stated on 2 January).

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

**Correction, 28 December.** Findings 2 and 4 are withdrawn. They rest on the opinion tasks,
and Experiment 2 below shows that the reply limit of 256 tokens cut most replies of the mid
model before their final line. The "Correct of 40" column mixes in the same flaw; the reading
half is not affected. Findings 1, 3, and 5 are about reading and are taken up again in
tournament 2.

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

## Tournament 2 (28 December 2026): 40 reading tasks, seed 2

Fresh tasks, the reading prompts of Experiment 1 (wording C), and three new work
constitutions: plan (the strongest phone first lists the facts needed), roles (plan, and weak
phones do not read), roles2 (roles, two copies of every piece, majority). 1,200 jobs with 40
opinion tasks as well; the opinion half is not reported, see Experiment 2. Status: every wrong
reading answer of roles2 was read. Seed 3 confirmed points 1 to 6 for the rules with a plan as
a group, but not the order among them (roles2 led here and roles led there), and seed 4 showed
that a plan with everyone reading is not enough. "The result to quote" further down replaces
the findings listed here.

| Row | Correct of 40 | One fact (16) | Two documents (16) | Not there (8) | Wait (s) | Work (phone-s) | One phone alone in the same wait |
|---|---|---|---|---|---|---|---|
| one phone alone, no time limit | 21 | 15 | 4 | 2 | 54 | 54 | |
| fast (no plan, no check) | 22 | 14 | 5 | 3 | 13 | 49 | 5 |
| board (no plan, peer check) | 21 | 13 | 5 | 3 | 16 | 60 | 6 |
| vote (no plan, 3 copies) | 22 | 14 | 5 | 3 | 42 | 153 | 17 |
| plan | 28 | 11 | 10 | 7 | 21 | 57 | 9 |
| foreman (plan, peer check) | 29 | 12 | 11 | 6 | 23 | 66 | 11 |
| roles | 29 | 14 | 9 | 6 | 20 | 48 | 7 |
| roles2 | 32 | 15 | 9 | 8 | 30 | 89 | 14 |

What it supports:

1. With a plan the swarm is more accurate than one phone alone, not only faster. roles2 against
   one phone alone, task by task: right where the lone phone is wrong on 12 tasks, the reverse
   on 1 (exact sign test, p = 0.003). The other three rules with a plan point the same way
   (13 against 6, 12 against 4, 11 against 3) but are not significant alone at this size.
2. The gain comes from the plan, not from copies or checks. Without a plan no rule beats the
   lone phone (21 or 22 of 40 against 21), whatever it spends: "vote" pays three times the
   work for nothing in reading.
3. Where the gain is: questions that need facts from two documents (4 of 16 alone, 9 to 11
   with a plan) and questions whose answer is not in the documents (2 of 8 alone, 6 to 8).
4. A caution on point 3: rules with a plan answer "not found" more often (13 to 17 of 40
   answers against 7 for the lone phone). That is right by construction on the 8 "not there"
   tasks, and it is the form of all 8 wrong reading answers of roles2 (7 on two-document
   questions, 1 on a one-fact question). So the remaining failures are missed facts, not
   wrong facts, and part of the "not there" gain is caution. "plan" also lost four one-fact
   questions (11 of 16 against 15).
5. Who asks: askers with a weak phone go from 4 of 13 alone to 11 or 12 of 13 under the four
   rules with a plan, where the strongest phone writes the final answer. Askers with a mid
   phone: 11 of 20 to 15 of 20 under roles2. Askers with the strong phone: 6 of 7 both ways.
6. Time: under roles2 the asker waits 30 s against 54 s alone, and the swarm works 89
   phone-seconds against 54. One phone alone, stopped after roles2's waiting time, gets 14
   of 40.

## Experiment 2 (28 December 2026): the reply limit on opinion tasks

Found while reading the answers of tournament 2: one phone alone returned no final answer on
15 of 40 opinion tasks, 12 of them from the mid model. One answer call per task on the 40
opinion tasks of seed 2, scored by the tournament's scorer:

| Model | Limit 256 tokens (both tournaments) | Limit 1024 tokens |
|---|---|---|
| Mid (E2B) | 17 right; 23 replies cut before the final line | 36 right; 4 cut |
| Strong (4B) | 30 right; 9 cut | 35 right; 3 cut |
| Weak (0.8B) | 17 right; 4 cut | 17 right; 4 cut |

What it supports: the opinion results of tournaments 1 and 2 mostly measured which phone
finished inside 256 tokens, not which rule reasons better. They are withdrawn. The limit is
now 1024 tokens (the phone's time is counted per token, so the longer reply is paid for in
waiting time), and the opinion tasks are rerun from scratch. A second point for the rerun:
with room to finish, the mid and the strong model alone are right on 36 and 35 of 40 and the
weak model on 17, so on these opinion tasks a swarm can add much for the owner of a weak
phone and little for anyone else. Harder opinion tasks are needed to say more.

## Tournament 3 (28 December 2026): 40 reading and 40 opinion tasks, seed 3

Fresh tasks again, same seven constitutions, answer limit 1024 tokens. 1,200 jobs, no errors.
Status: the wrong reading answers of roles and roles2 and the wrong opinion answers of
foreman, roles, and vote were read.

The tables of this tournament are pooled with the others in "The result to quote" below.

### Opinion, seed 3 (40 tasks, the first valid run)

| Row | Correct of 40 | Weak-phone askers (14) | Mid (20) | Strong (6) | Wait (s) |
|---|---|---|---|---|---|
| one phone alone (fast and plan are the same call) | 29 | 4 | 19 | 6 | 12 |
| board (peer check, redo) | 34 | 9 | 19 | 6 | 18 |
| foreman (the strongest phone merges) | 38 | 13 | 19 | 6 | 17 |
| roles (weak phones do not answer) | 38 | 13 | 19 | 6 | 13 |
| vote (3 copies, majority) | 36 | 13 | 18 | 5 | 24 |
| roles2 (2 copies, majority) | 35 | 12 | 18 | 5 | 20 |

What it supports:

1. On these opinion tasks the whole gain is that the owner of a weak phone gets the answer of
   a better phone: 4 of 14 alone, 13 of 14 when a stronger phone answers or merges (foreman
   and roles against one phone alone: 9 to 0 task by task, p = 0.004). Owners of mid and
   strong phones gain nothing; they were already at 25 of 26.
2. Copies with a majority did not help and may hurt: vote and roles2 lost three "dates" tasks
   that foreman and roles got right. Too few tasks to say more.
3. So these tasks cannot show whether several small models reason better than one. Harder
   tasks are needed for that question.

## The result to quote (28 December 2026): seeds 2, 3, and 4 together

Three sets of fresh tasks, each seen once, none used to tune anything: 120 reading tasks and
120 opinion tasks. Six phones (two weak, three mid, one strong), the asker is one of them.
Tournament 4 (seed 4, 1,040 jobs, no errors) added the third set; raw results are in
`results/`. "board" was not run on seed 4 and is left out of the tables.

### Reading (120 tasks)

| Row | Correct of 120 | One fact (48) | Two documents (48) | Not there (24) | Wait (s) | Work (phone-s) | One phone alone in the same wait | Against one phone alone, task by task |
|---|---|---|---|---|---|---|---|---|
| one phone alone, no time limit | 65 | 42 | 15 | 8 | 54 | 54 | | |
| fast (no plan, no check) | 66 | 42 | 14 | 10 | 13 | 49 | 14 | 9 to 8 |
| vote (no plan, 3 copies) | 75 | 44 | 21 | 10 | 42 | 152 | 52 | 21 to 11, p = 0.11 |
| plan (everyone reads) | 77 | 37 | 23 | 17 | 21 | 57 | 26 | 32 to 20, p = 0.13 |
| foreman (plan, peer check) | 84 | 41 | 23 | 20 | 24 | 66 | 31 | 31 to 12, p = 0.005 |
| roles (plan, weak phones do not read) | 90 | 44 | 28 | 18 | 20 | 49 | 22 | 33 to 8, p = 0.0001 |
| roles2 (roles, 2 copies) | 90 | 44 | 24 | 22 | 31 | 90 | 44 | 32 to 7, p < 0.0001 |

The last column counts the tasks where only the swarm was right against those where only the
lone phone was right, with the exact sign test. Six rules were compared; roles and roles2
stay significant after correcting for that.

What it supports:

1. Under "roles" the swarm reads more accurately than one phone alone (90 of 120 against 65),
   the asker waits less than half as long (20 s against 54 s), and the phones together work
   no more (49 phone-seconds against 54). Seed by seed: 29, 32, 29 against 21, 21, 23.
2. Corrected on 28 December, evening. This item said that the gain needs a plan together with
   keeping the weak phones off reading. The plan part was wrong: every rule without a plan in
   this table also let the asker's own phone write the final answer, so the two were mixed up.
   The run in "What matters in the rule" below separates them: what matters is which phone
   writes the final answer and which phones read; the plan adds nothing measurable in total.
3. Copies with a majority are a poor way to buy accuracy in reading. Three copies with no plan
   cost three times the work for 75, and roles2 equals roles (90 and 90; 11 tasks each way) at
   nearly twice the work. A second reader whose finding is added, not voted on, is another
   matter; see below.
4. Where the gain is: questions that need two documents (15 of 48 alone, 28 under roles) and
   questions whose answer is not in the documents (8 of 24 alone, 18 under roles). On one-fact
   questions nothing changes (42 and 44 of 48).
5. Who gains under roles: askers with a weak phone, 13 of 39 alone and 29 of 39; askers with a
   mid phone, 36 of 60 and 45 of 60; askers with the strong phone, 16 of 21 both ways.
6. What still fails: 30 wrong answers under roles, 20 of them on two-document questions, and
   18 of the 30 are "not found" (a missed fact). The swarm says "not found" 36 times in 120
   against 22 for the lone phone, so part of the "not there" gain is caution.

### What matters in the rule (the same 120 reading tasks, one run, 28 December evening)

Found through the amendment search: on the development tasks the search's single changes
showed that roles without a plan did as well as roles. So one run on seeds 2, 3, and 4 with
rules that differ in one thing at a time (raw: `results/2026-12-28-ingredients-seeds234.json`).
The askers are dealt differently from the runs above (no opinion tasks in between), so one
phone alone and roles are measured again here: 65 and 93, against 65 and 90 above.

| Row | Who writes the final answer | Weak phones read | Plan | Correct of 120 | One fact (48) | Two documents (48) | Not there (24) | Wait (s) | Work (phone-s) |
|---|---|---|---|---|---|---|---|---|---|
| one phone alone | | | | 65 | 42 | 17 | 6 | 54 | 54 |
| fast | the asker's phone | yes | no | 66 | 41 | 15 | 10 | 13 | 48 |
| lead | the strongest | yes | no | 82 | 41 | 20 | 21 | 17 | 52 |
| plan | the strongest | yes | yes | 74 | 39 | 21 | 14 | 21 | 57 |
| noplan | the strongest | no | no | 91 | 43 | 24 | 24 | 16 | 42 |
| roles | the strongest | no | yes | 93 | 44 | 30 | 19 | 20 | 49 |
| rolesc2 (roles, two readers a piece) | the strongest | no | yes | 101 | 45 | 36 | 20 | 31 | 89 |

What it supports:

1. Who writes the final answer matters most. Same reading, same work, the strongest phone
   instead of the asker's own: 82 against 66 (20 tasks to 4, p = 0.002).
2. Keeping the weak phones off reading matters next: 91 against 82 without a plan (15 to 6,
   p = 0.08), 93 against 74 with one (23 to 4, p < 0.001). It also makes the swarm faster and
   cheaper, since the weak phones are the slow ones.
3. The plan makes no difference in total: 93 with it, 91 without (12 tasks to 10). It moves
   answers: more two-document questions right (30 against 24), fewer "not there" right (19
   against 24). With the weak phones reading it does not help either (74 against 82, 14 to 22,
   not significant). The simplest good rule is therefore "noplan": the pile is cut by the
   program, mid and strong phones read, the strongest writes the answer. It is right on 91 of
   120 against 65 for one phone alone (31 to 5), the asker waits 16 s against 54, and the
   phones work 42 phone-seconds against 54.
4. The amendment search's winner on the development tasks (roles with two readers on every
   piece, both findings given to the strongest phone, no vote) scored 101 on these fresh tasks,
   against 93 for roles: 14 tasks to 6, p = 0.12, ahead on each of the three seeds, at 1.8 times
   the work and 1.5 times the wait. Its gain is on two-document questions (36 against 30),
   where the usual failure is a missed fact. Promising, not established; a majority over the two
   readers (roles2 above) showed no such gain.
5. Under every rule here where the strongest phone writes the answer, askers with a weak phone
   reach 29 to 36 of 40 (15 alone), and askers with the strong phone stay at 11 to 14 of 20
   (14 alone). Askers with a mid phone gain only when the weak phones do not read: 43 to 51 of
   60 against 36 alone, and 34 to 38 when the weak phones read.

### Confirmation on tasks never used (seeds 5 and 6), and all five seeds together

What was expected was written in LOG.md before the run: lead above fast, noplan above lead,
roles about equal to noplan, two readers above one. Raw: `results/2026-12-29-confirmation-seeds56.json`.

| Row | Seeds 5 and 6, correct of 80 | All five seeds, correct of 200 | One fact (80) | Two documents (80) | Not there (40) | Wait (s) | Work (phone-s) |
|---|---|---|---|---|---|---|---|
| one phone alone | 45 | 110 | 69 | 26 | 15 | 54 | 54 |
| fast (the asker's phone writes the answer) | 49 | 115 | 71 | 26 | 18 | 13 | 49 |
| lead (the strongest writes it) | 59 | 141 | 72 | 34 | 35 | 17 | 52 |
| noplan (and weak phones do not read) | 62 | 153 | 75 | 39 | 39 | 16 | 42 |
| roles (and a plan) | 65 | 158 | 73 | 51 | 34 | 20 | 49 |
| rolesc2 (and two readers a piece) | 67 | 168 | 75 | 59 | 34 | 31 | 89 |
| noplanc2 (noplan, two readers) | 64 | | | | | | |

Task by task over the 200 tasks (only the first right, only the second right, exact sign test):
lead against fast 33 to 7 (p < 0.001); noplan against lead 22 to 10 (p = 0.05); roles against
noplan 20 to 15 (p = 0.5); rolesc2 against roles 18 to 8 (p = 0.08); rolesc2 against noplan 26
to 11 (p = 0.02). Against one phone alone: noplan 52 to 9, roles 64 to 16, rolesc2 66 to 8.

What it supports, on 200 fresh tasks:

1. Held: the strongest phone writing the answer is the large step (115 to 141), in both runs.
2. Held, weaker than first seen: keeping the weak phones off reading adds 12 of 200 (p = 0.05);
   on seeds 5 and 6 alone the step was 3 of 80.
3. Held: a plan does not change the total reliably (158 against 153). It changes which
   questions are answered: 51 against 39 of the 80 two-document questions, and 34 against 39 of
   the 40 whose answer is not there.
4. Not settled: two readers a piece were ahead of roles on four seeds and level on one, 168
   against 158 in total, at 1.8 times the work; on seeds 5 and 6 alone the difference was 2
   tasks. It is the most accurate rule measured (84% against 55% for one phone alone), and the
   evidence that the second reader is what does it is still short of the usual bar.
5. The numbers to quote: one phone alone 110 of 200 (55%), wait 54 s. noplan 153 (76.5%), wait
   16 s, work 42 phone-seconds. roles 158 (79%), 20 s, 49. rolesc2 168 (84%), 31 s, 89.

### Opinion (120 tasks, answer limit 1024 tokens; seed 2 was rerun)

| Row | Correct of 120 | Weak-phone askers (41) | Mid (60) | Strong (19) | Wait (s) | Work (phone-s) | Against one phone alone, task by task |
|---|---|---|---|---|---|---|---|
| one phone alone | 92 | 17 | 57 | 18 | 12 | 12 | |
| foreman (the strongest phone merges) | 114 | 37 | 58 | 19 | 17 | 17 | 22 to 0 |
| roles (weak phones do not answer) | 112 | 37 | 57 | 18 | 13 | 13 | 20 to 0 |
| vote (3 copies, majority) | 106 | 34 | 55 | 17 | 23 | 45 | 20 to 6, p = 0.009 |
| roles2 (2 copies, majority) | 105 | 35 | 53 | 17 | 20 | 32 | 20 to 7, p = 0.02 |

What it supports:

1. The whole gain is that the owner of a weak phone gets the answer of a better phone: 17 of
   41 alone, 37 of 41 when a stronger phone answers or merges. Owners of mid and strong phones
   were at 75 of 79 alone and stay there.
2. Routing to a stronger phone never lost a task the lone phone had right (22 to 0, 20 to 0)
   and costs the asker one to five seconds. A majority of copies costs about three to four
   times the work (32 and 45 phone-seconds against 12) and lost six or seven such tasks.
3. These tasks are too easy for the mid and strong models to show whether several small models
   reason better than one. That question needs harder tasks.

## Size and mix (29 December 2026): one seed, 30 reading tasks per setting

The pile was made larger by adding other communities' documents (16 documents each) beside the
asker's own; the question names the asker's community. Phones keep the mix of the main runs (a
third weak, half mid, a sixth strong) unless said. Seed 7, 30 tasks, the same 30 in every
setting, so the settings are not independent samples. Correct of 30, and the asker's mean wait
in simulated seconds in brackets. Raw: `results/2026-12-29-size-seed7.json`.

| documents | phones | alone | no-plan | roles | two readers |
|---|---|---|---|---|---|
| 16 | 6 | 17 (55) | 21 (16) | 23 (20) | 25 (31) |
| 32 | 6 | 16 (107) | 21 (25) | 23 (30) | 23 (51) |
| 64 | 6 | 16 (206) | 20 (43) | 24 (50) | 24 (89) |
| 64 | 24 | 16 (206) | 21 (16) | 26 (20) | 25 (32) |
| 128 | 24 | 15 (406) | 19 (26) | 24 (31) | 25 (52) |
| 128 | 96 | 15 (406) | 19 (12) | 24 (15) | 26 (22) |
| 16 | 6, none weak (3 mid, 3 strong) | 20 (58) | 20 (16) | 22 (20) | 25 (28) |

What it shows, on this one seed:
1. Accuracy holds as the pile grows eightfold with other communities' documents mixed in: the
   swarm's rules lose at most two tasks of 30, the lone phone two.
2. The lone phone's wait grows with the pile (55 s to 406 s). The swarm's wait depends on
   documents per reading phone: with 6 phones it grows (16 s to 43 s at 64 documents), with
   phones added in step it does not (12 s to 26 s at 128 documents).
3. The total work is the same whatever the number of phones (for example 321 phone-seconds for
   roles at 128 documents with 24 or 96 phones): more phones share the work, they do not add to it.
4. Without weak phones (the last row) one mid or strong phone alone already gets 20 of 30,
   and the gain in wait stays (58 s to 16 through 28 s). The accuracy gain there did not
   repeat on the second seed; see below.
5. A hint to test, not a finding: roles is ahead of no-plan in all seven settings (by 2 to 5
   tasks), more than over the 200 tasks of the main runs (158 against 153). The settings share
   their tasks, so this is one observation, not seven.

Second seed (8), four of the settings, 30 other tasks. Raw: `results/2026-12-29-size-seed8.json`.

| documents | phones | alone | no-plan | roles | two readers |
|---|---|---|---|---|---|
| 16 | 6 | 16 (55) | 22 (15) | 23 (20) | 23 (31) |
| 64 | 24 | 15 (208) | 21 (16) | 23 (21) | 22 (31) |
| 128 | 24 | 16 (408) | 22 (25) | 22 (31) | 22 (53) |
| 16 | 6, none weak | 19 (58) | 20 (15) | 22 (20) | 20 (29) |

Both seeds together (60 tasks a setting):
1. 64 documents and 24 phones against 16 documents and 6 phones: no-plan 42 and 43, roles 49
   and 46, two readers 47 and 48, alone 31 and 33. Points 1 to 3 above hold on both seeds.
2. Without weak phones: alone 39, no-plan 40, roles 44, two readers 45, of 60. So with
   stronger phones the swarm's benefit is speed (58 s to 15 through 29 s) and a small gain in
   accuracy; the clear gain of the second reader on seed 7 (25 against 20) was not there on
   seed 8 (20 against 19).
3. 128 documents and 24 phones: alone 31, no-plan 41, roles 46, two readers 47, of 60; the
   asker waits 25 to 53 s against 407 s alone. The largest pile holds on both seeds.
4. Roles is at or ahead of no-plan in all eleven settings of the two seeds (equal in one);
   still a hint.

## Governance, first results (29 December 2026): who gives, who gains, and three rules

Asked for by Nimrod: how the swarm should be governed, and what happens when members are
altruists, cooperative, or self-interested. A season is the 120 reading tasks of seeds 2, 3,
and 4 in order, each asked by the next of six members (20 questions each), work rule no-plan
(the strongest phone that came merges, weak phones do not read). The model of a season, the
three attitudes, and the three rules of governance are in `nahil/society.py`. With everybody
coming, a season is job for job the tournament's run (checked: 120 of 120 the same). Records:
`results/governance/`. One population and 20 questions a member: differences of one to three
tasks are noise.

### Who gives and who gains (everybody an altruist, no rule of governance)

Per question a member asks, in phone-seconds, and her own questions alone against in the swarm:

| member's phone | gives to others | receives | correct alone | correct in the swarm | wait alone | wait in the swarm |
|---|---|---|---|---|---|---|
| weak (2 members, 40 questions) | 0 | 42 | 15 of 40 | 35 of 40 | 71 s | 16 s |
| mid (3 members, 60 questions) | 45 | 33 | 36 of 60 | 43 of 60 | 33 s | 16 s |
| strong (1 member, 20 questions) | 77 | 27 | 14 of 20 | 13 of 20 | 81 s | 16 s |

Giving follows ability and gaining follows need. The weak phones give nothing (the rule that
works best gives them no work) and gain the most. The strong phone gives the most and gains
no accuracy, only speed. Under roles and under two readers the picture is the same with larger
numbers (the strong phone gives 98 and 154 phone-seconds per question she asks).

### Seasons (correct of 120)

| members | governance | correct | what happened |
|---|---|---|---|
| all altruists | none | 91 | the tournament's result |
| all self-interested | none | 65 | nobody comes: every phone alone |
| one weak member self-interested, the rest altruists | none | 91 | no difference: her phone was given no work anyway |
| one mid member self-interested, the rest altruists | none | 89 | |
| the same, the rest cooperative | none | 86 | she is refused and falls from 13 to 10 of 20; the others lose nothing |
| the strong member self-interested, the rest altruists | none | 84 | a mid phone merges instead |
| the same, the rest cooperative | none | 85 | she is refused: same accuracy (14 against 13 of 20), wait 81 s against 16 s |
| all altruists | credit, allowance 0 | 70 | the weak are shut out almost at once (served 1 question of 20) |
| all altruists | credit, allowance 200 phone-seconds | 77 | the weak are served 5 or 6 questions of 20 |
| the strong member self-interested, the rest altruists | credit, allowance 200 | 74 | she comes to a third of the calls; the weak are still shut out |
| the strong member self-interested, the rest altruists | duty, half the calls | 87 | she comes to exactly half the calls |

Credit: a member may ask the group while what she received exceeds what she gave by at most
the allowance. Duty: a member may ask the group while her phone came to at least half the calls
made to it, whether or not it was then given work.

What this says, to be tested further before it is a finding:
1. The swarm does not hang on its strongest phone: without it the group still gets 84 of 120
   against 65 alone.
2. A rule that ties help to work given (credit) hurts exactly the members the swarm helps
   most, because their phones are not given work. It costs a group of altruists 14 to 21
   tasks of 120. A rule that counts willingness (duty) costs them nothing.
3. Refusing a member who does not come (what cooperative members do) bites a mid or weak
   member, who loses accuracy, but hardly the strong one, who loses only speed. So the member
   whose work is worth most is the one whom refusal moves least; a duty rule moved her halfway.
4. Whether a weak member is an altruist or self-interested makes no difference under this
   work rule. What a weak phone could give in return is an open question.

### What each member pays and gets under each work rule (29 December, 13:30)

Everybody an altruist, no rule of governance, the same 120 questions. For each class of phone:
her own questions correct, her wait in seconds, and the work of her phone per question she
asks, for others and for herself together, in phone-seconds.

| work rule | all, of 120 | weak: correct of 40, wait, phone work | mid: of 60, wait, phone work | strong: of 20, wait, phone work |
|---|---|---|---|---|
| alone | 65 | 15, 71, 71 | 36, 33, 33 | 14, 81, 81 |
| fast (everybody reads, the asker merges) | 66 | 17, 12, 52 | 37, 12, 42 | 12, 17, 62 |
| lead (everybody reads, the strongest merges) | 82 | 32, 17, 49 | 38, 17, 39 | 12, 17, 99 |
| no-plan (weak phones do not read) | 91 | 35, 16, 0 | 43, 16, 54 | 13, 16, 92 |
| roles | 93 | 35, 20, 0 | 45, 20, 58 | 13, 20, 118 |
| two readers | 101 | 36, 31, 0 | 51, 31, 117 | 14, 31, 185 |
| merger-only (new: as no-plan, and the strong phone does not read) | 87 | 33, 17, 0 | 42, 17, 61 | 12, 16, 35 |
| merger-only with two readers (the mid phones read every passage twice) | 93 | 35, 28, 0 | 46, 27, 123 | 12, 28, 39 |

1. A weak member gets 33 to 36 of 40 against 15 alone under every rule in which weak phones do
   not read, and her phone does no work at all, not even on her own questions.
2. A mid member gains accuracy (36 to 42 through 45 of 60) and halves her wait, and her phone
   works 1.6 to 1.9 times what it works alone. The second reader is where the mid members gain
   most (51 of 60), at 3.5 times the work.
3. The strong member's accuracy is the same under every rule (12 to 14 of 20). Under no-plan
   her phone works about what it works alone (92 against 81) and she waits a fifth of the
   time. Under two readers it works 2.3 times as much. Under merger-only it works less than
   half of what it works alone (35 against 81), and the group loses 4 tasks of 120, which is
   within noise. With a second reader on top, the mid phones doing all the reading, the group
   gets 93 and her phone still works half of what it works alone (39), against 185 under two
   readers where she reads too; that rule got 101.
4. Making everybody read, so that everybody gives (lead), costs 9 tasks of 120 against no-plan.
Against her phone alone, then: a weak member is better off on all three measures under every
rule. The strong member gains only wait, and her phone works less than alone only under the
merger-only rules. A mid member gains accuracy and wait, and her phone works more than alone
under every rule (21 phone-seconds more per question under no-plan, 90 more with two readers
under merger-only). The mid phones are half the group and carry the reading; what the swarm
asks of them is the thing to watch.

So the members' interests over the work rule differ by class: for a weak member the fastest of
the good rules, for a mid member the second reader if accuracy is what she wants, for the
strong member merger-only. The second reader is paid mostly by the strong phone and gained
mostly by the mid members.

### A member who comes and does not work

One mid member's phone comes to every call, takes passages, and reports "nothing" for each
(its merging, when it merges, is honest). Of 120:

| work rule | everybody honest | one mid phone lazy | the same member staying away instead |
|---|---|---|---|
| no-plan (one reader) | 91 | 61 | 89 |
| two readers | 101 | 92 | |
| no-plan with two readers | not yet run on these tasks | 89 | |

Every phone alone gets 65. So under one reader a single lazy phone of six takes the swarm
below phones alone, while the same member staying away costs 2 tasks. Coming without working
is far worse for the group than not coming. The second reader is worth 10 tasks when all are
honest and 31 when one phone is lazy: it is first of all insurance. For governance: a duty
rule counts coming, so by itself it would pay a self-interested member to come and not work;
it needs the second reader, or a check that finds the lazy phone, beside it.

### Duty without a check of the work, and finding the lazy phone (29 December, 16:30)

One mid member is self-interested; the others are altruists; one reader (no-plan). A lazy phone
is from here on lazy on others' questions only and honest on its owner's own. Of 120:

| what the member does | governance | correct |
|---|---|---|
| everybody honest | none | 91 |
| stays away | none | 89 |
| comes to half the calls and works | duty, half the calls | 89 |
| comes to half the calls and reports nothing | duty, half the calls | 76 |
| comes to every call and reports nothing | none | 64 |

With one reader, a duty rule gains nothing when the member answers it honestly (89 either way:
the others cover for her) and loses 13 tasks when she answers it by coming and not working.
So a rule that makes members come, with no check of the work, is worse than no rule.

Finding the lazy phone needs no extra work where passages are read twice. Count, for each
phone, the passages in which the other reader found something, and in how many of them the
phone itself reported nothing. Over the 120 jobs under two readers:

| phone | passages where the other reader found something | of them reported as nothing |
|---|---|---|
| honest mid phones (three) | 148 to 164 each | 10% to 12% |
| honest strong phone | 76 | 61% |
| lazy mid phone | 176 | 100% |

The strong phone reports far less than the mid phones (it finds something in 6% of passages,
they in 15%), so against a mid partner it looks half lazy; a limit has to leave room for it.
With the limit "at least 10 such passages and 90% of them reported as nothing" the lazy phone
is found after 8 jobs and no honest phone is flagged in 120. This is now a rule of governance
in `nahil/society.py` ("audit": duty, and a phone over the limit is set aside and its owner may
not ask the group). Only work on others' questions is counted: a phone that is lazy for
others and honest for its owner reported nothing in 83% of all such passages, under the limit,
and in 100% of those of others' questions. A phone that makes findings up, or that is lazy
only some of the time, is not caught by this count and is next.

Seasons with two readers and one self-interested mid member, the others altruists. Under each
of the two work rules with two readers, in this order: the two readers rule (the strong phone
reads too), then merger-only with two readers.

| what the member does | governance | the others, correct of 100 | the others' wait | the other mid phones give | she, correct of 20 |
|---|---|---|---|---|---|
| everybody honest | none | 83, 76 | 31 s, 28 s | 98, 103 | 18, 17 |
| stays away | none | 78, 75 | 40 s, 37 s | 130, 144 | 18, 17 |
| comes to half the calls and works | audit | 85, 75 | 36 s, 33 s | 114, 123 | 18, 17 |
| comes to half the calls, reports nothing | duty | 83, 73 | 35 s, 31 s | 112, 121 | 18, 17 |
| the same | audit | 79, 75 | 39 s, 37 s | 111, 123 | 13, 13 (set aside after 23 and 16 rounds) |
| comes to every call, reports nothing | none | 78, 72 | 30 s, 26 s | 93, 98 | 18, 17 |
| the same | audit | 78, 75 | 39 s, 37 s | 108, 121 | 11, 11 (set aside after 13 and 7 rounds) |

(Giving is in phone-seconds per question the member asks. A lazy phone's own work is not
measured rightly here: it is charged for taking a passage in, which a phone that does not read
would not spend.)

1. With two readers, what one self-interested member does hardly moves the others' accuracy:
   78 to 85 of 100 under one rule and 72 to 76 under the other, with no order in it beyond
   noise. The second reader covers for her.
2. What she costs the others is time and work: when she is away or set aside they wait about
   a quarter to a third longer and the other mid phones give 10% to 40% more.
3. The audit finds her (after 7 to 23 rounds, sooner the more she comes) and no honest phone
   is flagged in any season. Being set aside costs her 4 to 7 of her 20 questions. The group
   is not more accurate for it; the audit's use is that, under it, coming and working is the
   only way for her to keep the swarm's answers, and then the load is shared.
So with one reader governance is about accuracy (a lazy phone ruins the answers), and with two
readers it is about a fair share of the load.


### A phone that changes the figures (29 December, 19:30)

One mid member's phone comes to every call and reads honestly, and then raises the first digit
of every figure in what it found for others (14,200 becomes 24,200; years are left alone). On
its owner's own questions it is honest. The others' 100 questions, correct:

| work rule | everybody honest | one phone changes figures | task by task |
|---|---|---|---|
| one reader (no-plan) | 78 | 69 | 1 gained, 10 lost, p = 0.01 |
| two readers, the strongest phone merges both findings | 77 | 54 | 0 gained, 23 lost, p < 0.001 |
| one reader, each finding checked by another phone against the passage; the strongest phone redoes a rejected passage | 76 | 71 | 1 gained, 6 lost, p = 0.13 |
| the same, another phone redoes a rejected passage | 77 | 72 | |
| two readers, each finding checked, another phone redoes a rejected passage | 81 | 73 | 0 gained, 8 lost, p = 0.01 |

1. The second reader, which insures against a lazy phone, makes a phone that changes figures
   worse: under two readers it reaches twice as many passages, and the merging phone, given two
   different figures for one fact, has no way to tell which is true. Against one reader with
   the same bad phone: 10 tasks gained, 22 lost (p = 0.05).
2. A check of each finding against its passage by another small phone catches about two
   thirds of the changed figures (6 of 9 in a sample; 1 of 23 honest findings was rejected),
   costs about a tenth more work, and brings back at most part of the loss (71 and 72 against
   69; not a reliable difference).
3. The same check does nothing against a lazy phone (56 of 100 against 51 without it): a
   report of "nothing" is not checked.
4. Two readers with a check of each finding is the best of the five rules under the phone
   that changes figures (73 of 100) and with everybody honest (81; all 120 questions: 97).
   Against two readers without the check, with the same bad phone: 20 tasks gained, 1 lost
   (p < 0.001). It still loses 8 tasks to the bad phone, and it costs 2.1 times the work of one
   reader (90 phone-seconds a question against 42) and a wait of 29 s against 16 s.
The whole table, the others' 100 questions correct, one mid phone at fault on others'
questions only:

| work rule | everybody honest | one phone lazy | one phone changes figures | work, phone-seconds a question |
|---|---|---|---|---|
| one reader | 78 | 51 | 69 | 42 |
| two readers, the strongest merges both findings | 77 | 73 | 54 | 80 |
| one reader, each finding checked | 76 | 56 | 71 | 47 |
| two readers, each finding checked | 81 | 75 | 73 | 90 |

A second reader alone is insurance against a lazy phone (73 against 51; 31 tasks gained, 6
lost) and an opening for a phone that changes figures (54 against 69). The check alone helps
against neither reliably. The two together hold against both (75 and 73, with 81 when all are
honest), at about twice the work of one reader and a wait of 29 s against 16 s. For the
contract this is its clause of two takers for a piece together with its clause of support and
rejection: the experiments say the two belong together.

### Who checks the merging phone (29 December, 22:30)

The strong phone reads honestly and, on others' questions, raises the first digit of every
figure in the final answer it writes. New option of the work rule, `merge_check`: a second
phone (the strongest other one) writes a final answer from the same findings; if the two
differ a third phone does too, and the answer two of the three agree on stands. One reader,
the others' 100 questions (here the others are the five members without the strong phone):

| work rule | everybody honest | the merging phone changes figures |
|---|---|---|
| one reader | 78 | 38 |
| one reader, the merge checked | 73 | 73 |

1. Unchecked, a merging phone that changes figures ruins the swarm (38 of 100; 0 tasks gained,
   40 lost). With the check its changed answer never stood: the season is task for task the
   same as the honest one.
2. The check costs little work (one more call a question, about 7% more phone-seconds) and,
   with everybody honest, 5 tasks of 100 (5 gained, 11 lost over all 120, p = 0.21; not a
   reliable difference).
3. Why it may cost: the second and the third phone are both mid phones with the same model,
   and at the same findings they write the same answer. So whenever the strong phone and a
   mid phone differ, the mid answer stands; two of three is in fact the mid model against the
   strong one. Phones that run the same model are not independent checkers. For the group
   this argues for a mix of models among its members, and for the rule it means a third
   phone of another model should be preferred where there is one.

### One faulty phone of six, under each work rule: the summary so far

The others' 100 questions correct, on the 120 reading tasks of seeds 2 to 4. One phone at
fault on others' questions only: a mid phone lazy, a mid phone changing figures in its
findings, or the strong phone changing figures in the final answer.

| work rule | all honest | lazy reader | reader changes figures | merger changes figures | work, phone-seconds | wait |
|---|---|---|---|---|---|---|
| one reader | 78 | 51 | 69 | 38 | 42 | 16 s |
| two readers | 77 | 73 | 54 | not run | 80 | 26 s |
| one reader, findings checked | 76 | 56 | 71 | not run | 47 | 18 s |
| one reader, merge checked | 73 | not run | not run | 73 | 45 | 18 s |
| two readers, findings checked | 81 | 75 | 73 | 40 | 90 | 29 s |
| two readers, findings checked, merge checked | 79 | 76 | 73 | 78 | 92 | 32 s |

(The honest column moves by a task or two with which member's questions are left out; the
figures are for the member at fault in the nearest column.)

Shares of the reading, measured on the honest seasons: under one reader a mid phone reads 29%
of the passages and the strong phone 13%; with two readers a mid phone reads 59% and the
strong phone 25%, and two given mid phones are the two readers of 23% to 27% of the passages.
These shares are the reach of a faulty mid phone under each rule.

Only the rule with all three protections (a second reader, a check of each finding against its
passage, a second answer at the merge) holds against each of the three faults: 73 to 78 of
100 against 79 with everybody honest. Each protection alone leaves a fault that ruins the
answers. All three cost 2.2 times the work of one reader and twice the wait. Not yet tested:
two faulty phones at once, a phone faulty part of the time, a faulty phone among the weak,
and the same on other tasks (the repeat on seeds 5 and 6 is running).

### The repeat on other tasks (seeds 5 and 6, 80 reading tasks)

The same community and the same seasons on 80 tasks not used above. Records:
`results/governance56/`. The others' questions are 66 when a mid member is at fault and 67 when
the strong one is; the honest column is given for both.

| work rule | all honest (of 66; of 67) | a mid phone lazy | a mid phone changes figures | the merger changes figures |
|---|---|---|---|---|
| every phone alone | 37 | | | |
| one reader | 52; 50 | 39 | 43 | 26 |
| two readers | 54; 52 | 52 | 41 | not run |
| one reader, findings checked | 51; 49 | 41 | 47 | not run |
| one reader, merge checked | 48; 46 | not run | not run | 46 |
| two readers, findings checked | 55; 54 | 53 | 55 | 25 |
| two readers, findings checked, merge checked | 53; 52 | 50 | 53 | 52 |

1. The summary repeats: each protection alone leaves a fault that ruins the answers, and only
   the rule with all three holds against each fault (50 to 53 against 52 or 53 when all are
   honest).
2. A lazy phone under one reader takes the swarm down to about phones alone (39 against 37),
   and the second reader insures against it (52). A check of findings alone does not (41).
3. The phone that changes figures costs more under two readers (54 to 41) than under one (52
   to 43), as on the first tasks, where the gap was larger. With findings checked as well it
   did no harm here (55); on the first tasks it still cost 8 of 100.
4. The checked merge repeats in both ways: the bad merger's answer never stood (46 either
   way, against 26 unchecked), and with everybody honest the check cost 4 tasks of 66 (5 of
   100 on the first tasks).
5. Who gives and who gains repeats: the weak members' phones do no work and their answers
   rise from 8 to 18 of 27; the mid phones work 54 phone-seconds a question against 33 alone
   for 32 against 28 of 40; the strong phone works 93 against 79. Here the strong member also
   gains accuracy (12 against 9 of 13); on the first tasks she did not (13 against 14 of 20);
   with so few questions neither says much.
6. Merger-only repeats: 63 of 80 against 62 under no-plan, and the strong phone works 35
   phone-seconds a question against 93; with two readers 62 and 39, against 67 and 188 where
   the strong phone reads too.
7. Credit repeats: with everybody an altruist, 62 of 80 falls to 51 with no allowance and to
   55 with an allowance of 200 phone-seconds.
8. Staying away and duty repeat in direction: a mid member staying away 60 of 80, the strong
   one 58, against 62; a mid member who comes to half the calls and works 60, and one who
   comes to half the calls and reports nothing 56.
9. The table of members staying away repeats (of 80; weak members' 27, mid members' 40):
   nobody 62 (18, 32); one mid 60; the strong 58 (18, 28); two mid 58; one mid and the strong
   57 (18, 28); two mid and the strong 56 (18, 28); all mid and the strong 45 (8, 28), which
   is phones alone. As before, accuracy holds while one able phone comes, the mid members
   fall back to their number alone (28) whenever the strong phone is away, and the wait of
   those who come grows from 15 s to 29 and 33 s. All three mid members away: 55 (15, 31), with
   a wait of 81 s, as on the first tasks.
10. The audit repeats (two readers, both rules): the lazy phone is set aside after 7 to 25
    rounds and no honest phone is flagged in any season; the others' accuracy hardly moves
    whatever the member does (52 to 57 of 66 under one rule, 51 to 52 under the other); when
    she is away or set aside they wait 4 to 9 s longer and the other mid phones give 10% to
    40% more. One thing differs: being set aside costs this member only 1 or 2 of her 14
    questions here, against 4 to 7 of 20 on the first tasks. How much the audit deters depends
    on how much the member needs the swarm, and a member with a mid phone needs it less than
    a member with a weak one.

### How many members may stay away (30 December, 04:30)

One reader (no-plan), the 120 tasks of seeds 2 to 4. Some members are self-interested and
stay away from every call; the others are altruists and also serve those who stay away.

| who stays away | correct of 120 | weak members' 40 | mid members' 60 | strong member's 20 | wait of those who come |
|---|---|---|---|---|---|
| nobody | 91 | 35 | 43 | 13 | 16 s |
| one weak member | 91 | 35 | 43 | 13 | 16 s |
| one mid member | 89 | 34 | 42 | 13 | 20 s |
| the strong member | 84 | 35 | 36 | 13 | 13 s |
| two mid members | 87 | 32 | 40 | 15 | 29 s |
| one mid member and the strong | 84 | 35 | 36 | 13 | 18 s |
| all three mid members | 83 | 30 | 39 | 14 | 81 s |
| two mid members and the strong | 86 | 35 | 36 | 15 | 33 s |
| all mid members and the strong (only weak phones come) | 65 | 15 | 36 | 14 | 39 s |
| everybody (each phone alone) | 65 | 15 | 36 | 14 | |

1. As long as one able phone comes, mid or strong, accuracy stays at 83 to 89 of 120. With
   none it is at once that of phones alone (65).
2. The weak members' gain (15 to 30 through 35 of 40) needs any one able phone. The mid
   members' gain (36 to 39 through 43 of 60) needs the strong phone to merge: whenever it stays
   away they are back at 36, their number alone.
3. What the others lose when able members stay away is time: 16 s with all four able phones,
   29 to 33 s with two or one mid phone left, 81 s when only the strong phone is left to read.
So one reader with honest phones degrades gently in accuracy and steeply in wait; the swarm's
accuracy rests on at least one willing able member, and half of the mid members' gain on one
particular phone.

### Two faulty phones of six, under the rule with all three protections (30 December, 07:30)

First tasks (seeds 2 to 4). The other four members' 80 questions correct, beside the honest
season on the same questions:

| the two phones at fault | correct of 80 | all honest |
|---|---|---|
| a lazy mid phone and a mid phone that changes figures | 57 | 63 |
| a mid phone that changes figures and the merging phone that changes figures | 60 | 66 |
| a lazy mid phone and the merging phone that changes figures | 65 | 66 |
| two lazy mid phones | 44 | 63 |
| two mid phones that change figures | 52 | 63 |

Two faults of different kinds are held (57 to 65 against 63 and 66). Two mid phones that
change figures cost 11 of 80. Two lazy phones of the three mid phones are not held (44): a second reader covers one lazy reader, and where both readers
of a passage are lazy the fact is lost. So the rule's protection is against one fault of each
kind; against two of a kind it needs a third reader or the audit, which sets a lazy phone aside
within some rounds.

The audit with two lazy phones at once (merger-only with two readers, first tasks; the other
four members' 80 questions): with everybody honest 61; with two of the three mid phones lazy
and no audit 30; with the audit 51. Both lazy phones are set aside, after 12 and 13 rounds
(later than a single lazy phone, since only passages shared with the one honest reader
count), no honest phone is flagged, and the one honest mid phone then reads everything (the
others wait 36 s against 28 s). So where two readers no longer cover, the audit is what
brings the answers back.

### A community of twelve (30 December, 16:30)

Twelve members with the same mix (4 weak, 6 mid, 2 strong phones), the 120 tasks of seeds 2 to
4, each member asking 10. Records: `results/governance12/`. One reader (no-plan):

| | correct | the others' questions | wait |
|---|---|---|---|
| every phone alone | 65 of 120 | | 54 s |
| everybody honest | 90 of 120 | | 11 s |
| one mid phone lazy (1 of 12) | 71 of 120 | 64 of 110, against 83 honest | 11 s |
| two mid phones lazy (2 of 12) | 61 of 120 | 47 of 100, against 74 honest | 10 s |

1. With twice the phones the honest swarm is as accurate as with six (90 against 91) and
   faster (11 s against 16 s).
2. One lazy phone of twelve costs the others 23% of their correct answers; one of six cost
   35%. Two lazy of twelve, the same share as one of six, cost 36%. So what counts is the share
   of the reading that lazy phones hold, not their number, and a larger group dilutes a single
   lazy phone only in proportion.
3. With a second reader (everybody honest: 96 of 120), two lazy mid phones of twelve cost the
   others 18% (65 of 100 against 79). In the community of six, one lazy phone, the same share,
   cost 5% under a second reader (73 against 77). Two readers cover one lazy reader of a
   passage; with two lazy phones in the group some passages get both. So at a fixed share of
   lazy members a larger community is less protected by a fixed number of readers, and it
   needs the audit, or more readers, more than a small one.
4. The audit in the community of twelve, second reader, two lazy mid phones: both are set
   aside, after 22 and 25 rounds, no honest phone is (the highest honest rate is the strong
   phones', 0.46 to 0.57 against the limit of 0.9), and the others are back at 79 of 100, which
   is the honest number, with a wait of 20 s against 17 s. In the community of six the audit
   brought 30 back to 51 of 61, because one honest mid phone was left to read; with twelve
   there are enough honest readers left and the recovery is full.

### Twenty-four members, and who reads together (30 December, 22:30)

The community of twelve twice over: 8 weak, 12 mid, 4 strong. First set (120 tasks, seeds 2 to
4), each member asks five. The faulty members are four mid phones (m2, m4, m14, m16), lazy on
others' questions: a sixth of the community, as before. Records in `results/governance24/`.

| Community of 24 | Others' correct of 100 | Wait (s) |
|---|---|---|
| one reader, all honest | 75 | 11 |
| one reader, four lazy | 61 | 10 |
| second reader, all honest | 77 | 13 |
| second reader, four lazy | 61 | 11 |

1. With a sixth of the phones lazy, the second reader protects less as the community grows:
   it lost 5% of the others' answers in the community of six, 18% in twelve, and 21% in
   twenty-four, where it is no better than one reader (61 and 61).
2. Why. Under these rules a free phone takes the oldest open piece. A lazy phone answers at
   once, so it is free sooner. Two things follow, counted over the 1,600 passages of the
   others' jobs: the lazy phones take more of the reading (35% of all readings in twenty-four
   and 32% in twelve; the same phones take 29% when they are honest), and they become free at
   the same moments and take the two copies of the same passage. Both readers are lazy in 16%
   of the passages in twenty-four and 14% in twelve; when the same phones are honest they read
   a passage together in 4% and 3%. In six there is one lazy phone and it has no such partner.
   So laziness is not spread evenly by this way of handing out work: it gathers.
3. Dealing by lot. A new option of the work constitution (`assign: lot`): every able phone gets
   the same number of readings, and which phone reads which passage is drawn by lot for each
   job. With it the lazy phones read 25% (their number among the able phones) and both readers
   are lazy in 5% of the passages in twenty-four and 4% in twelve.

| Second reader, others' correct of 100 | Free phone takes | By lot |
|---|---|---|
| 24 members, all honest | 77 (wait 13 s) | 79 (17 s) |
| 24 members, four lazy | 61 | 76 |
| 12 members, all honest | 79 (17 s) | 79 (27 s) |
| 12 members, two lazy | 65 | 68 |

   Task by task, with lazy phones, the lot gains 21 and loses 6 in twenty-four (p = 0.006) and
   gains 14 and loses 11 in twelve; together 35 against 17 (p = 0.02). With every phone honest
   it changes nothing in accuracy (4 to 2, and 4 to 4). Its price is the wait and the work: the
   strong phones, which read slowly, now read as many passages as the others (work 80 to 91
   phone-seconds in both sizes).
4. The repeat on the second set of tasks (80 tasks, seeds 5 and 6; 66 jobs of the others), run
   the same night. The counts of point 2 repeat: lazy phones' share of the readings 36% in
   twenty-four and 32% in twelve (25% by lot); both readers lazy in 17% and 14% of the passages
   (5% and 3% by lot; 3% for the same phones when honest).

| Second reader, others' correct of 66 | Free phone takes | By lot |
|---|---|---|
| 24 members, all honest | 52 | 50 |
| 24 members, four lazy | 38 | 46 |
| 12 members, all honest | 52 | 53 |
| 12 members, two lazy | 44 | 50 |

   Task by task with lazy phones: 14 gained and 6 lost in twenty-four, 9 and 3 in twelve.
5. Both sets together (200 tasks, 166 jobs of the others):

| Second reader, others' correct of 166 | Free phone takes | By lot |
|---|---|---|
| 24 members, all honest | 129 (wait 13 s, work 80) | 129 (17 s, 91) |
| 24 members, four lazy | 99 | 122 |
| 12 members, all honest | 131 (17 s, 80) | 132 (26 s, 91) |
| 12 members, two lazy | 109 | 118 |

   With a sixth of the members' phones lazy, free taking loses 23% of the others' answers in
   twenty-four and 17% in twelve; the lot loses 5% and 11%. Task by task with lazy phones, over
   both sizes and both sets, the lot gains 58 and loses 26 (p < 0.001); with every phone honest
   11 and 10. So the lot takes back about three quarters of the loss in twenty-four and two
   fifths in twelve, and costs nothing in accuracy when everybody is honest. Its price is the
   wait (a third longer in twenty-four, a half in twelve) and a seventh more work, because the slow strong phones read
   an equal share. What the lot cannot take back is a passage whose honest reader misses the
   fact while the other reader is lazy; that is for the audit, which was not yet run together
   with the lot.
6. For a community: hand out the reading by lot with equal shares, not by who is free first.
   The engine has the option (`assign: lot`, tests in `tests/test_core_engine.py`); the page on
   the server does not have it until the next push.
7. The audit together with the lot, twelve members, two lazy mid phones, both sets of tasks
   (31 December; first set at 01:30, second at 05:00). Others' correct of 166:

| Twelve members, two lazy | No audit | With the audit | Set aside after (jobs) |
|---|---|---|---|
| free phone takes | 109 | 129 | 22 and 25; 30 and 31 |
| by lot | 118 | 122 | 20 and 20; 15 and 33 |
| every phone honest | 131 (free taking), 132 (lot) | the same | nobody |

   The audit sets both lazy phones aside in all four seasons and no honest phone in any (eight
   seasons, four of them all honest; the highest honest rate is 0.61, a strong phone). Under
   free taking it restores the answers: 25 tasks gained and 5 lost against no audit (p < 0.001),
   and 129 against the honest 131. Under the lot it adds little (16 against 12): the lot had
   already taken the pairing away, and once the lazy phones are gone the lot's equal shares for
   the slow strong phones only cost time (wait 32 s against 20 s). Lot with audit against free
   taking with audit: 5 gained, 12 lost (p = 0.14), so no better and possibly worse. An earlier
   note here said the lot makes the audit faster; the second set does not show that.
   Reading: the lot protects from the first job and names nobody; the audit needs 15 to 33
   jobs and then free taking is as good as an honest community. In twelve alone the lot against
   free taking, with lazy phones and no audit, is 23 tasks against 14 (p = 0.19); the clear
   effect is in twenty-four and in the pooled count.
8. The lot with the strong phones only merging (`readers_max: 2`), on both sets since 31
   December evening (the second set repeated the first). Others' correct of 166, in twelve
   and in twenty-four members:

   | | honest, 12 | honest, 24 | a sixth lazy, 12 | a sixth lazy, 24 | wait (s), honest | work, honest |
   |---|---|---|---|---|---|---|
   | free taking | 131 | 129 | 109 | 99 | 17 and 13 | 80 |
   | lot, every able phone reads | 132 | 129 | 118 | 122 | 26 and 17 | 91 |
   | lot, the strong only merge | 126 | 127 | 115 | 112 | 19 and 13 | 68 |

   It takes the lot's price away: the wait of free taking and the least work of the three.
   With every phone honest it is a little lower: over the two sizes, 4 tasks gained and 11
   lost against free taking (p = 0.12), and 5 gained and 13 lost against the lot with every
   able phone reading (p = 0.10).
   With a sixth lazy it stands between the two: against free taking 51 tasks gained and 32
   lost over the two sizes (p = 0.05), against the lot with every able phone reading 23 gained
   and 36 lost (p = 0.12). The lazy phones are then a third of the readers and not a quarter.
   Each set alone shows the same order in twenty-four (67, 76, 61 of 100 and 45, 46, 38 of
   66); in twelve the three are close on the first set (67, 68, 65) and ordered on the second
   (48, 50, 44).

### An audit for a phone that alters figures (1 January)

The audit above finds only idleness. A phone that reads and then changes the figures it
reports is not idle. Setting: twelve and twenty-four members, the reading dealt by lot, two
readers for every passage, no other protection; a sixth of the members (mid phones m2 and m4;
in twenty-four also m14 and m16) alter every figure they report on others' questions. Both
sets of tasks (200 jobs a season). The seasons were run from the work session as before; the
records and every pair are in `results/governance12` and `governance24` (names with `-f`,
`-paudit`, `-p2audit`).

1. The harm. Others' correct of 166: 132 honest and 99 with the altering phones in twelve
   (no task gained, 33 lost); 129 and 99 in twenty-four (1 gained, 31 lost). Two readers do
   not protect against this fault, as in six members.
2. The signal. Where two phones read the same passage and both report figures (years left
   out), do the two reports share a figure? Between two honest phones, almost always: in the
   first eight seasons they shared none in 3 of 479 pairs in the honest seasons and in 2 of
   218 in the seasons with altering phones. Between an altering phone and an honest one they
   shared none in 206 of 233 pairs (the counts over all seasons are in point 10). Two altering phones agree with each other (they shared none in 2 of 29
   pairs), since ours alter in the same way.
3. A limit on the rate, as in the idleness audit, does not work. The altering phones differed
   from their partner in 77% to 85% of their pairs in twelve, so the limit of nine in ten
   finds nobody; the honest phones, which sometimes read with them, differed in 16% to 45%,
   and at a limit of one half honest phones cross it too in both sets (worked out from the
   pairs of the seasons without an audit).
4. Counting partners and not pairs works. An honest phone differs only from the altering
   phones, however often it reads with them; an altering phone differs from nearly every
   honest phone. Rule: a phone that has differed from more than half of the different phones
   it read with (four or more) is set aside. In twelve it set aside both altering phones
   after 8 jobs on the first set and after 13 and 27 on the second, and no honest phone.
   Others' correct 122 of 166 against 99 with no audit (35 tasks gained, 12 lost, p = 0.001);
   from the job at which both were set aside, 105 of 138 against the honest 110.
5. In twenty-four, which was not looked at when the rule was chosen, the rule as it stood was
   not safe. It set aside all four altering phones in both sets (after 26 to 44 jobs and
   after 11 to 29), and on the first set also two honest phones: three of the first four
   phones that each of them read with were altering ones. Others' correct 115 of 166 against
   99 (24 gained, 8 lost, p = 0.007).
6. The repair: a phone that was set aside explains the differences it was part of, and they
   are no longer counted against the other phone; one phone is set aside at a time, the one
   with the most differences first. With this, in the four seasons above exactly the altering
   phones were set aside (twelve: after 8, 8 and 13, 29 jobs; twenty-four: after 26 to 35 and
   11 to 29). No honest phone was set aside in the four honest seasons under either form.
7. The repaired rule on seasons it was not shaped on (1 January afternoon; set beforehand: a
   season passes when every altering phone is set aside and no honest one). Others' correct,
   both sets together:

   | setting | honest | no audit | audit | altering found | honest set aside |
   |---|---|---|---|---|---|
   | 12, two altering (m2, m4), shaped on | 132 of 166 | 99 | 122 | 4 of 4 | none |
   | 24, four (m2, m4, m14, m16), shaped on | 129 of 166 | 99 | 116 | 8 of 8 | none |
   | 12, two in other places (m6, m10) | 135 of 167 | 101 | 126 | 4 of 4 | none |
   | 24, four in other places (m6, m10, m18, m22) | 130 of 167 | 98 | 102 | 8 of 8 | one, on the first set |
   | 24, six altering of the sixteen that read | 113 of 149 | 79 | 94 | 12 of 12 | two, on the first set |

   So four of the six new seasons pass. Every altering phone was found in every season (after
   13 to 73 jobs). In twelve no honest phone was ever set aside (six seasons with altering
   phones, two honest). In twenty-four an honest phone was set aside in two of the four new
   seasons: each had read with four or five phones so far, three of them altering and not
   yet found. At that moment the pairs cannot tell such a phone from an altering one: it has
   differed from three phones, and so has each of them. Over the five settings the audit
   gained 133 tasks and lost 49 against no audit; in the setting with one honest phone lost
   it gained almost nothing (21 against 17).
8. Asking for more partners before a phone is set aside is safer and slower. Worked out on the
   kept pairs of the ten seasons without an audit (so without the effect of a set-aside on
   who reads later): with four partners at least, 34 of 36 altering phones are pointed at
   and one honest phone; with six, 29 of 36 and no honest phone, and later (in twenty-four
   from job 15 to job 114). A phone meets a new partner only every few jobs, so in a season
   of 80 to 120 jobs the rule cannot be both quick and safe in the larger community.
9. The price is the wait: with the altering phones set aside fewer phones read (33 s against
   26 s in twelve, 21 to 25 s against 17 s in twenty-four). No extra work for checking: the
   second reader is there anyway.
10. The same signal with nobody set aside: a third reader (1 January evening). Where the two
    reports of a passage share no figure, another phone, not one of the two, reads the passage
    and its report stands in place of theirs. Fixed before any run; all five settings, both
    sets. Others' correct:

    | setting | honest | nothing | audit | third reader |
    |---|---|---|---|---|
    | 12, two altering (m2, m4) | 132 of 166 | 99 | 122 | 115 |
    | 12, two in other places | 135 of 167 | 101 | 126 | 123 |
    | 24, four altering | 129 of 166 | 99 | 116 | 120 |
    | 24, four in other places | 130 of 167 | 98 | 102 | 112 |
    | 24, six altering | 113 of 149 | 79 | 94 | 96 |
    | together | 639 of 815 | 476 | 560 | 566 |

    Against nothing, the third reader gained 103 tasks and lost 13 (the audit: 133 and 49); in
    every setting alone p <= 0.004. It brings back a little more than half of what the
    altering phones cost (90 of 163), as the audit does (84), and it cannot wrong an honest
    phone. Its price is small: about one passage in every two jobs is read a third time (1%
    more work), and the wait does not change (17 s and 26 to 27 s). With every phone honest it
    changes nothing: 3 passages were read again in 400 jobs, and the same answers were right
    (162 of 200 in twelve, 157 of 200 in twenty-four).
11. What the third reader does not repair. The third report was itself by an altering phone in
    96 of 527 third readings (a sixth to a quarter of the phones that read were altering);
    two altering phones that read a passage together agree; and where the altering phone is
    the only one of the two that reports something, there is nothing to compare. The other
    form, in which the strongest phone settles the difference, did no better in the one
    setting it was run in (113 of 166 against 115): the strong phone reported nothing for 43
    of the 96 passages it read again. It was stopped there.
12. The third reader and the audit together, in twelve members, where the audit was never
    wrong (2 January; the two settings of altering phones, both sets). Others' correct of 333:
    honest 267, nothing 200, the third reader 238, the audit 248, both together 256. Together
    against nothing 75 tasks gained and 19 lost; against the third reader alone 37 and 19
    (p = 0.02); against the audit alone 10 and 2 (p = 0.04); against the honest community 13
    and 24 (p = 0.10). The altering phones were set aside at the same jobs as under the audit
    alone (after 8 to 29), no honest phone was, and the honest community was unchanged (162
    of 200). The third reader covers the jobs before a phone is found, and the audit the jobs
    after. The wait is the audit's (33 s against 26 to 27 s).
13. How far this goes. The signal is the solid part: over the seasons with an audit or with
    nothing, two honest phones shared no figure in 7 of 1,014 pairs, an altering and an honest
    phone in 516 of 564. A third reader uses it safely in both community sizes. Setting a
    phone aside on it is safe in the small community and not yet in the large one. Both rest
    on the altering phones being a minority of the phones one reads with and not agreeing
    among themselves against the honest ones: ours agree with each other (they shared none in
    7 of 99 pairs) only by altering alike. A change that leaves the figures alone (a name) is
    not seen. The phone that writes the final answer is not covered. In twenty-four the two
    together were not run, since the audit is not safe there. The third reader is a patch of
    the engine in the work session (`settle.py` with the season scripts), not yet an option of
    the constitution.

### What a community should adopt, as the results stand (31 December)

In the order of how sure the results are.

1. The strongest phone writes the final answer, and the weakest phones do not read. 153 correct
   of 200 against 110 alone, a wait of 16 s against 54 s, and less work in total (42 against
   54). Each of the two steps is significant by itself.
2. Stay open. Do not tie the right to ask to work given: the weak members are given no work by
   the best rules and gain the most, and such a rule took the community from 153 to 121.
3. Two readers for every passage once not every phone is trusted. One lazy phone of six then
   costs the others 5% of their answers instead of 31%.
4. With two readers, run the audit: a phone that reported nothing in nine of ten passages where
   its partner found something (ten such passages at least, others' jobs only) is set aside.
   It found every lazy phone in every season we ran and never an honest one. In twelve
   members it brought the answers back to the honest number (129 against 131 of 166); in six
   with two lazy phones, where one honest reader was left, to 51 against the honest 61.
5. Hand out the reading by lot with equal shares, at least until the audit has had time to
   work (some tens of jobs), and in a large community. Free taking lets idle phones gather on
   the same passages. The price is a longer wait; letting the strong phones only merge takes
   the price away and part of the protection with it (with a sixth lazy, 227 of 332 against
   240 under the full lot and 208 under free taking).
6. If a reading phone may alter the figures it reports: compare the two reports of each
   passage, and where they share no figure have a third phone read it. Over five settings it
   brought 476 of 815 back to 566 (honest 639) for 1% more work and no longer wait, it cannot
   wrong an honest phone, and it changes nothing when all are honest. In a small community
   add the audit that sets aside a phone that differs from most of the phones it read with:
   in twelve members it was never wrong, and the two together brought 200 of 333 back to 256
   (honest 267). In twenty-four the audit alone found every altering phone and also set
   aside an honest phone in two of four new seasons, so there the third reader alone. The
   heavier way is protection inside every job: the check of findings and a second final
   answer.
   All three protections together held against every single fault (126 to 130 against 132
   honest), at 2.2 times the work and twice the wait. A second reader alone makes that fault
   worse (112 to 95).
7. For checking, phones that run different models. Two phones with the same model wrote the
   same answer from the same findings.
8. Spare the strong member the reading if she would otherwise leave: she gains almost nothing
   in accuracy and works more than alone, and without her the mid members lose their whole
   gain. With her phone only merging the community has 150 of 200 against 153.

Not known: real phones and real people; other kinds of jobs; a phone that is at fault part of
the time; faults among the weak phones; the three protections, the lot and the audits all
together; altering phones that agree among themselves, or that are half of the readers.

## For Nimrod

Things that wait for a decision of his. Nothing here was done.
1. The apps appbot and uiagents on the server follow two branches of the GLP fork that no longer
   exist (appbot-deploy, ui-agents); the server logs an error for each every five minutes and
   runs their old copies. Remove them from `server/apps.json`, or point them at a branch.
2. The contract. The Swarm draft (third version, `contract/`) passes the whole pipeline and ran
   in a live world, on a scratch copy. Bringing it to Udi's repository is a pull request of a
   new contract: owner and directory, the name, and the timing are his to decide. A draft of
   the pull request's text is ready (kept out of this repository; sent in the chat). Since 31 December
   there is a fourth draft beside the third (`contract/v4/`, the asker assigns pieces by lot),
   and since 1 January a fifth (`contract/v5/`, the fourth and a third reading where two
   results differ; it passes the same checks and ran in a live world). Which goes is his to
   decide too; the fifth is the one the results point to.
3. The repository. Since 30 December no push to main, as he asked; the work is in local
   commits backed up on the branch nahil-wip, which the server does not follow. On his word:
   push to main (the server then restarts once), and delete nahil-wip (deleting was refused
   from the work session, so it may need him or a session with that right).
4. The paper. A draft is in the work session (12 pages; sent in the chat). To decide: where it
   goes (Overleaf, which venue), who is on it, and which papers of the lab to cite. The
   section on the contract now cites the public paper on grassroots social contracts (Golike,
   Lewis-Pye, and Shapiro, arXiv:2609.06231) and the lab's paper on digital social contracts
   (arXiv:2005.06261, the version that was read; a shorter published version exists).
5. The page. The experiments page runs the version of 29 December; the governance results are
   not in it. A live room for real phones is built and tested with browsers (LIVE.md) and is
   not on the server: it goes there with the one push of point 3, when he says so.
6. The studio desktop holds scratch files of this week under `C:\claude\nahil` (7.3 GB on 2
   January: four browser profile folders with models, 6.7 GB together; two clones; logs;
   nothing of it runs). Deleting the folder is his to say. The relay repository's jobs,
   results and data of this week were removed on 2 January in two normal commits (300
   files; its history keeps them).
