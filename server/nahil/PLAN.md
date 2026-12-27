# Nahil: research plan for the week of 28 December 2026 to 3 January 2027

Nimrod is away for the week and has handed the research to Claude: plan it, run it, own it.
He does not want to be contacted. He reads the outcome when he is back.
This file is the plan; `LOG.md` is the record of every work session; `RESULTS.md` holds
only what is solid. A session starts by reading all three and ends by updating them.

## What should exist when he is back

1. A solid answer to the first goal: does the swarm give a member a better answer than
   their own phone alone in the same waiting time, for which members (weak, mid, strong
   phone), on which jobs. Several seeds, intervals, no claim beyond the numbers.
2. The best work constitution found, how it was found, and its confirmation on fresh tasks.
3. Numbers for sharing (equal shares when several members ask at once) and for resilience
   (phones that come and go).
4. A page that is pleasant to use: a full answer in the asker's language, self-amendment
   of the work constitution that members approve, a constitution any member may stop.
5. A first version of stage 1 (a real device joins by a link, its model runs in the
   browser), tested as far as possible without a real phone, with a ten-minute test for
   him and his family.
6. One short summary in the chat, with the decisions that are his.
7. A page ready to send to the lab, a paper draft, and a plain statement of where the
   research stands and what to improve next (see the update below).

## Update, 27 December, late evening (Nimrod, before leaving)

He asked for three things on top of the plan, and allowed more work sessions:

1. Push it as far as possible towards something ready to use: on his return he wants to
   send the link to the lab and have people play at once with something that works and
   is useful. So the product track now runs from the first day, beside the research.
2. A paper in parallel that explains what is going on.
3. A clear picture of where we stand research-wise and what to improve next.

### Product track: ready for the lab (target: usable by 31 December, polished after)

1. A member opens the link, understands in ten seconds, signs in, asks, and gets a good
   answer in their own language, with where it came from.
2. Reading jobs take files (text and PDF), not only pasted text.
3. "Against one phone alone": the same question answered by the member's phone alone, side
   by side with the swarm, so everybody sees what the swarm adds (or does not).
4. One tap of feedback on every answer (good / not good, an optional line), kept with the
   job: this is the real-use evidence.
5. A short "how to play and what to tell us" panel for lab members.
6. Honest limits on the page: what it is good at, what it is not.
Each item is checked on a phone-size screen before it is called done.

### Paper track

1. A LaTeX draft, kept private (not in this public repo), in the structure Nimrod likes:
   story and motivation with the literature, then the model, then what can be proved for
   special cases, then the experiments. Short title. US spelling, serial comma.
2. Written little at a time, in plain human language; every claim verified; every citation
   read in the primary source before it is cited, else left out; no notes to self or
   placeholders left in the text; the lab's own related papers are cited where relevant.
3. The paper says only what RESULTS.md holds. Sections whose results do not exist yet are
   not written.
4. A PDF is sent in the chat at the closing session; it moves to Overleaf when he is back.

## Phases (move on when a phase's question is answered, not by the calendar)

1. Ground truth. Analyse the first tournament (20 + 20 tasks, seed 1). Read wrong answers
   one by one; fix measurement faults before trusting any number. Then 40 + 40 tasks on
   three seeds.
2. Roles. The first sign is that the weakest model cannot read. Add assignment by ability
   (who may read, who may only check, who merges), then run the amendment search and
   confirm each winner on a fresh seed.
3. Real-phone conditions. Phones that come and go; several members asking at once.
4. Product. Full answers in the asker's language; Hebrew tasks in the test set; amendment
   proposals on the page; speed (model calls in parallel).
5. Stage 1 prototype.
6. Related work for the main finding; RESULTS.md; the summary.

## Rules

1. Only solid claims. A number enters RESULTS.md with its sample size and interval, after
   the wrong answers behind it were read.
2. Simple first. One change at a time, measured before the next.
3. Never push while a tournament runs (a push restarts every app of this repo, the lab's
   model included). At most two pushes a day.
4. The server is shared: tournaments run at below-normal priority; if the lab's model is
   in use and slow, wait.
5. No contact with anybody, no posts, no issues or pull requests outside this repo, no
   spending. A decision that is Nimrod's is written under "For Nimrod" in RESULTS.md with
   both options prepared, and the work goes on with the next item.
6. No personal identifier is ever sent anywhere. The Nahil key stays out of the repo and
   out of the chat.
7. Every session ends with a dated entry in LOG.md: what was done, what was found, what
   is next.
