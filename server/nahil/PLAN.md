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

## Second update, 27 December, 23:22 (Nimrod)

1. Deadline: Saturday night, 2 January. The closing session that evening hands over.
2. Scale. With a hundred members it may already be useful, and phones will get stronger.
   So the research also asks how the gain grows with the number of phones (6, 12, 25, 50,
   100) and with the strength of the phone models (today's weak, mid, strong; tomorrow's
   larger ones), on jobs sized to match (piles far too large for one phone in a reasonable
   wait). Reference points: one phone alone, and the lab's large model as an upper mark.
3. "Works" means: easy to install and use as a grassroots contract. The web page at /nahil
   is the laboratory; the product is a Nahil contract in GLP (clauses and speech acts for
   asking, taking a piece, results, checks, disputes, the answer, stopping; the work
   constitution as part of the contract's state), which passes the cascade's check and runs
   in the Grassroots app store on talmonlab, with the members' agents as bot persons that
   run phone-size models. Follow the glp skill strictly: read the repo and papers fresh,
   the paper is the specification, every screen comes from the contract through the general
   renderer, no hand-written screens. Work on the fork (nimrodtalmon/GLP-nimrod) and deploy
   to his own app store; do NOT open issues or pull requests on Udi's repositories while
   Nimrod is away: prepare them and list them under "For Nimrod".
4. Order of the product track therefore: (a) the Nahil contract checked and running in the
   app store with bot agents, a first version by 30 December; (b) the /nahil page fixes that
   serve the experiments and the lab's play (full answers in the asker's language, against
   one phone alone, feedback); (c) the rest. If (a) is blocked (tools, Dart, the checker),
   record exactly where, keep the contract text and schemas ready, and go on with (b).

## Third update, 27 December, 23:24 (Nimrod)

Confirmed: nothing is opened on Udi's repositories while he is away. And: "feel free to
change and do things as you see fit; you are the boss meanwhile." So this plan may be
changed when the findings call for it; every change is recorded in LOG.md with its reason.
The rules below still hold (no contact, no spending, only solid claims).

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
   model included).
4. The server is shared: tournaments run at below-normal priority; if the lab's model is
   in use and slow, wait.
5. No contact with anybody, no posts, no issues or pull requests outside this repo, no
   spending. A decision that is Nimrod's is written under "For Nimrod" in RESULTS.md with
   both options prepared, and the work goes on with the next item.
6. No personal identifier is ever sent anywhere. The Nahil key stays out of the repo and
   out of the chat.
7. Every session ends with a dated entry in LOG.md: what was done, what was found, what
   is next.

## Update, 28 December 12:43 (Nimrod, leaving to rest)

He asked to be told only if something is very interesting or needs him. So the chat note of
a session stays two or three plain lines, and a line that needs him or is a real surprise
starts with a clear mark (in Hebrew: "דורש אותך" or "מעניין במיוחד"). Everything else waits
for the closing summary.

## Update, 28 December 14:00: the product track, corrected

"Running in the app store on talmonlab" was a wrong target: talmonlab has no app store now. The
store is Udi's peoplesweb.org and shows what is on his main. Corrected targets:
1. /nahil on talmonlab is what the lab plays with this week (web page, lab accounts). Default
   rule becomes "roles". Then: file upload, side by side with one phone alone, feedback, limits.
2. The Swarm contract: passes the whole pipeline (done 28 Dec). Next: a live world of it from a
   scratch clone, agents that act in it through its API, the clauses fitted to the findings, and
   the request and pull request text ready for Nimrod. See CONTRACT-NOTES.md.
3. The studio desktop is used through the private relay repository for anything that needs Dart
   (C:\claude\nahil only; read-only elsewhere; nothing destructive; no secret in a job).

## Update, 28 December 19:45: pushes

Every push to this repository restarts all its apps on the server, not only Nahil: the lab's
model (/llm), /baby, /crowd and the others go down for some seconds, and the lab's model has to
load again. Today there were about ten pushes. From now: collect changes and push at most three
or four times a day, never for documents alone, and by preference at night (Israel time).

## Update, 29 Dec, 08:30: Nimrod asks for tests of interaction and governance

His words (translated): he would be glad of interesting tests of how the swarm's interaction and
governance should be. This becomes the main research line for the rest of the week, ahead of
more size runs. Order, each first with honest phones and then with a bad one:
1. Who pays and who gains: per phone class, work given against help received, under each rule;
   then rules that limit a phone's giving (a daily budget) or tie help to past giving (credit).
2. A bad or lazy phone (wrong results, or takes and never reports): which rule of checking
   (second reader, support and reject, vote, the strongest decides) holds up, and at what cost.
3. The members choose the rule themselves: each member votes by her own interest (her wait,
   her accuracy, her phone's work); compare majority, consent of all, and weight by giving.
   Does the group reach the rule that is best for all, or one that loads the few strong phones?
4. Several askers at once: who is served first (first come, least served so far, by credit).
5. Disagreement between readers: a vote, a third reader, the strongest decides, the asker decides.
Each result that holds goes into the contract draft as a clause or as the group's choice.

## Update, 29 Dec, 09:15: the members' attitude as a second axis

Nimrod: curious mainly about the governance and how it works best; and about the members'
attitude: fully altruistic, cooperative by ideology (grassroots), or self-interested (my reading
of a word with a typo; told him so). So every governance test above runs over a population mix:
1. Altruist: the phone always takes work and does it fully.
2. Cooperative: does its fair share and keeps the group's rule, but stops giving to members who
   do not give back (a conditional cooperator).
3. Self-interested: gives only when it pays under the rule in force (credit, being served
   first), otherwise asks and does not work; votes for the rule that is best for itself.
Questions: which governance rule gives the best help under each mix; how many self-interested
members a rule bears before the swarm is no better than a phone alone; which rule makes giving
worthwhile for a self-interested member, and what that rule costs a group of altruists.
First step: the members' behavior as a policy of the simulated phone (no new model calls for
the decision to help; the cached model calls give the answers), so mixes are cheap to sweep.

## Update, 29 Dec, 15:00: where the governance line stands and what is next

Found so far (RESULTS.md, three governance sections): giving follows ability and gaining follows
need; credit shuts out the weak; duty costs nothing but counts coming; a member who comes and
does not work is far worse than one who stays away; the second reader is insurance; a work rule
in which the strong phone only merges cuts her work below what her phone does alone.
Next, in this order:
1. Finding the lazy phone: with two readers, a phone that says "nothing" where its partner
   found a fact. A ledger of this per phone, and a rule that stops calling a phone above a
   limit. Needs the job outcomes kept with their entries (today they are stripped).
2. A wrong phone (reports a made-up finding) under the same rules; a lazy or wrong strong phone
   (the merger): who checks the merger?
3. The self-interested member under duty who comes and does not work, against duty with
   two readers and the ledger of 1.
4. The members choose the work rule: the table of what each class pays and gets is there;
   add the vote (majority, consent of all, weight by giving) over no-plan, two readers,
   merger-only, and merger-only with two readers.
5. Honest baselines still missing on these 120 tasks: no-plan with two readers; teams without
   mid phones (79 of 120 jobs kept).
6. Repeat the main governance seasons on a second set of tasks (seeds 5 and 6) before any of
   it is called a finding; then a larger group (12 and 24 members).
7. Contract: duty and the second reader as clauses; the ledger as state every member can see.

## Update, 30 Dec, 08:40: no pushes to main this week

Nimrod, in the chat: leave the server's GitHub problem alone and do not try to push this week;
the university may be blocking. So: no push to main until he is back. Work is kept in local
commits and backed up on the side branch nahil-wip, which the server does not follow (told
him so). Main already holds the push of 29 Dec 19:31 (2b79610); if the server reaches GitHub
again it will take that once and restart. Everything else in the plan stands; the experiments
run from the work sessions and need no new version on the server.

## Update, 31 Dec, 00:40: how the reading is handed out

Found on the way to the community of twenty-four: under "a free phone takes the next piece",
lazy phones are free first and end up reading the same passages, which is why the second
reader protected less as the community grew. Dealing by lot with equal shares takes most of
that back (RESULTS.md, "Twenty-four members, and who reads together"; repeated on the second
set). The engine has the option `assign: lot`. Still open, in this order: the audit together
with the lot (twelve members; three fills of teams without the phones set aside); the lot in
the community of six with one lazy phone (fills started and stopped, kept); the lot as a clause
of the contract (today the contract's Taking clause is free taking). Then the closing as planned.

Update, 31 Dec, 02:00: the audit together with the lot is done (RESULTS.md, point 7), and the
lot is a clause of a fourth contract draft that passed the pipeline and a live world
(CONTRACT-NOTES.md). Left of the list above: the lot in the community of six (low value).
What remains is the closing.

## Update, 31 Dec, 07:15: real phones, to be tried on Saturday (Nimrod, 31 Dec, in chat)

Nimrod, asked what there is for people to actually use: a grassroots contract with screens and
an explanation, and an easy way for people to put simple models on their phones, are critical.
His decision: "build locally and get everything ready; on Saturday I will try to run it." So
this is now the first priority until Saturday 19:30, before any further research. Still no push
to main (only the backup branch nahil-wip); on Saturday he, or I at his word, push once.

What to have ready, in this order.
1. Live room (a server in the middle, which he approved for the early stage). A member opens
   one page on her phone; a small model downloads and runs inside the browser (wllama, the same
   llama.cpp and the same GGUF models as the server; WebGPU where the phone has it); the phone
   joins the room and takes real model calls from the engine. A member asks a question about a
   text and the room's phones answer under the recommended work constitution (strongest merges,
   weakest do not read when stronger ones are there, two readers, by lot).
   Parts: `nahil/live.py` (room, router), a hook in the engine that hands dealt reading to the
   phones all at once, server endpoints under /api/phone and /api/room, `phone.html` (join,
   ask, see the room; Hebrew, dry and clear, with a short explanation), tests with fake phones.
2. A real test before Saturday without a phone of mine: the server and headless browsers as
   phones on the studio desktop, with the real small model. What cannot be tested there (a
   phone's memory and speed, iPhone) is said plainly in the instructions.
3. One short page of instructions for Saturday: what to push, the link to open on the phone,
   what to expect, what to do when it fails.
4. The contract: its screens as the general renderer draws them (the pipeline already derives
   the buttons and fields), a short explanation, and a written proposal to the Grassroots
   project for the missing piece: an agent on the phone that calls a local model to do a piece
   (private draft; nothing is opened at Udi's).
5. The closing summary and the files, as planned.

## Update, 1 January, night: where things stand, and Saturday's steps

Standing. The five points above are done (LIVE.md; the Saturday instructions and the closing
summary's draft are private, with the paper). Since then: checks with Safari's engine and with
the lab's real strong model writing; the research of 1 January on a phone that alters figures
(an audit by partners, safe in twelve members and not in twenty-four; a third reader where two
reports differ, which works in both); a fifth contract draft with the third reading; the paper
at 12 pages with these. Nothing is on main; everything is on nahil-wip.

Saturday, 2 January.
1. Until he writes: only small things. No change to the code of the live room or the engine
   unless a fault is found. Keep the summary's draft current.
2. When he writes "push" (in Hebrew, "תדחוף"): check that no tournament runs and nothing is
   queued; `git push origin HEAD:main` (a fast-forward; never a force-push); wait for the
   server's status page to show the new commit and the app up (up to five minutes); run
   `bash /home/claude/livetest/after-push.sh` (a real small-model phone from the session in the
   real room, two sample questions with the lab's machine writing); then give him the link
   https://talmonlab.bgu.ac.il/nahil/phone and the short instructions, with what the check
   showed and what was not tested (a real phone, a real iPhone).
3. If the app does not come up: LIVE.md, "Putting it on the server", step 5.
4. At 19:30 Israel time: the closing summary in the chat (the draft, brought up to date), the
   paper's file, the private pull-request text and the proposal, and the decisions that wait
   for him (RESULTS.md, "For Nimrod"). One line offering a brief.
5. Cleaning, after the summary: the relay repository's nahil jobs, results and data (a normal
   commit that removes them); the list of what is left on the studio desktop for him
   (C:\claude\nahil: browser profile folders with models, about 6.6 GB; the scratch clones);
   the backup branch nahil-wip stays until main has the work.
6. After Saturday, if he wants it: the third reader as an option of the constitution (today a
   patch in the work session), the live room with it, the third reader and the audit together.
