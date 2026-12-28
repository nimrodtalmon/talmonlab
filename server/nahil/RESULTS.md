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
a group, but not the order among them (roles2 led here and roles led there); the pooled table
further down is the one to quote.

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

### Reading, seeds 2 and 3 together (80 fresh tasks)

| Row | Correct of 80 | One fact (32) | Two documents (32) | Not there (16) | Wait (s) | Work (phone-s) | One phone alone in the same wait | Against one phone alone, task by task |
|---|---|---|---|---|---|---|---|---|
| one phone alone, no time limit | 42 | 27 | 10 | 5 | 54 | 54 | | |
| fast (no plan, no check) | 42 | 27 | 8 | 7 | 13 | 49 | 9 | 6 to 6 |
| board (no plan, peer check) | 46 | 25 | 12 | 9 | 16 | 60 | 11 | 11 to 7 |
| vote (no plan, 3 copies) | 48 | 29 | 12 | 7 | 42 | 153 | 33 | 14 to 8 |
| plan | 55 | 25 | 17 | 13 | 21 | 57 | 18 | 24 to 11, p = 0.04 |
| foreman (plan, peer check) | 56 | 27 | 16 | 13 | 24 | 66 | 22 | 22 to 8, p = 0.02 |
| roles (plan, weak phones do not read) | 61 | 28 | 20 | 13 | 20 | 49 | 17 | 24 to 5, p = 0.0005 |
| roles2 (roles, 2 copies) | 58 | 28 | 15 | 15 | 31 | 90 | 28 | 22 to 6, p = 0.004 |

The last column counts the tasks where only the swarm was right against those where only the
lone phone was right, with the exact sign test; seven rules were compared, and "roles" stays
significant after correcting for that (0.0005 times 7).

What it supports:

1. With a plan, the swarm reads more accurately than one phone alone and makes the asker wait
   less than half as long: roles is right on 61 of 80 against 42, waits 20 s against 54 s,
   and costs less work (49 phone-seconds against 54). All four rules with a plan beat the lone
   phone; none of the three without a plan does at this size.
2. The gain is on questions that need two documents (10 of 32 alone, 15 to 20 with a plan)
   and on questions whose answer is not there (5 of 16 alone, 13 to 15). On one-fact
   questions nothing changes (27 of 32 alone, 25 to 28).
3. A second copy of every piece buys nothing measurable in reading: roles2 against roles is
   6 to 9 task by task, at nearly twice the work. The order between the two flipped between
   the seeds (29 and 32, then 32 and 26).
4. Who gains: askers with a weak phone, 9 of 26 alone and 21 of 26 under roles; askers with a
   mid phone, 21 of 40 and 28 of 40; askers with the strong phone, 12 of 14 both ways.
5. What still fails: of the 19 wrong answers of roles, 12 are two-document questions, and
   the usual form is "not found" (13 of the 19: a missed fact), less often a wrong fact.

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

### Opinion, seeds 2 and 3 together (80 tasks; seed 2 rerun with the 1024-token limit)

| Row | Correct of 80 | Weak-phone askers (27) | Mid (40) | Strong (13) | Wait (s) | Work (phone-s) | Against one phone alone, task by task |
|---|---|---|---|---|---|---|---|
| one phone alone | 61 | 11 | 38 | 12 | 12 | 12 | |
| board (peer check, redo) | 69 | 19 | 38 | 12 | 18 | 18 | 8 to 0, p = 0.008 |
| foreman (the strongest phone merges) | 75 | 24 | 38 | 13 | 17 | 17 | 14 to 0, p = 0.0001 |
| roles (weak phones do not answer) | 74 | 24 | 38 | 12 | 13 | 13 | 13 to 0, p = 0.0002 |
| vote (3 copies, majority) | 73 | 23 | 38 | 12 | 23 | 45 | 15 to 3, p = 0.008 |
| roles2 (2 copies, majority) | 70 | 22 | 36 | 12 | 20 | 32 | 13 to 4, p = 0.05 |

The rerun of seed 2 repeats seed 3: the gain is the weak-phone owner's (11 of 27 alone, 24 of
27 when a stronger phone answers or merges), and owners of mid and strong phones stay where
they were (50 of 53 alone). Routing to a stronger phone costs the asker about one second of
waiting (roles) and never lost a task; a majority of copies costs two to four times the work
and lost three or four tasks the lone phone had right.

## For Nimrod

1. Not Nahil, seen on the way: on talmonlab the apps appbot and uiagents follow branches of the
   GLP fork that no longer exist there (appbot-deploy, ui-agents). They keep running from their
   old copies, cannot be updated, and the status page logs "couldn't find remote ref
   appbot-deploy" every five minutes. Either restore the branches or remove the two entries from
   `server/apps.json`. I changed nothing.
2. The Swarm contract draft passes the project's whole pipeline (`contract/Swarm.cascade-record.txt`).
   To appear in the app store it has to enter Udi's repository, with a name and an owner he
   approves. The request and the pull request text will be ready for you; nothing is opened.
