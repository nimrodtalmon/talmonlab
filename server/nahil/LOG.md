# Nahil: work log

## 2026-12-27 (evening)
1. Stage 0 built and live at /nahil: engine, seven-question work constitutions, two jobs,
   test sets with known answers, tournament, page. 173 tests pass.
2. Local checks with real models on a small sample: the 0.8B model found 2 of 7 relevant
   documents and flagged 11 of 33 others; Gemma 4 E2B found 4 of 5 and flagged 1 of 19.
3. Nimrod's first real job (an open question in Hebrew, constitution "board"): the weak
   phone answered nonsense, a mid phone's check rejected it, the mid phone answered again.
   Fault seen: an open question gets a terse final line and English reasoning.
4. Agent key added (only its SHA-256 in agents.json).
5. First tournament started at about 23:03: 20 reading and 20 opinion tasks, seed 1, all
   presets, 520 jobs.
6. Nimrod left for a week and handed over the research; PLAN.md written.
Next: phase 1.

## 2026-12-28 (morning)
1. Tournament 1 finished in 85 minutes (520 jobs, no errors). Results saved in results/ and
   summarised in RESULTS.md as preliminary.
2. Read two failed two-document tasks on live boards: the weak phones miss facts, and a passage
   with half of the answer is often judged "nothing". The reading prompt and the assignment by
   ability are the first things to fix.
3. Added `api/chat` (agents only): raw, cached calls to the phone-size models, so experiments
   can be driven from a work session without a deploy. Long tournaments still run on the server.
4. Plan change: the limit of two pushes a day is dropped (Nimrod: "work more, it will not bother
   anyone"); the rule that stays is never to push while a tournament runs.
Next: with api/chat, tune the reading prompt and roles on seed 1 (development set); keep seeds 2
and 3 untouched for confirmation.

## 2026-12-28 (morning, continued)
1. Experiment 1 (reading prompts) done; see RESULTS.md. Adopted: the plan lists the needed
   facts and each passage is asked for one of them.
2. Code: two new choices in the work constitution, `readers` (the least strength of a phone
   that may do a piece) and `checkers` (a peer check only by a phone at least as strong as the
   author); presets plan, roles, roles2; answers and merges are written in the language of the
   question; the sentence "If the documents do not say, answer NOT FOUND" is no longer appended
   to test questions; tournaments run six tasks side by side; model servers get 12 threads.
3. Contract track: a first draft, working name Swarm ("Swarm extends Groups"), compiles through
   the calculus tools on the first try: gcsas "commute yes; return yes; recover same",
   relations "Swarm extends Groups: holds", toglp 22 schemas. Draft and schemas in contract/,
   notes in CONTRACT-NOTES.md. Not yet: the Dart check, interface pragmas, running in the app
   store, bot agents.
4. Tournament 2 started after the push: seed 2, 40 reading and 40 opinion tasks, constitutions
   fast, plan, board, foreman, vote, roles, roles2 (pairs and careful left out).
Next (13:30): read tournament 2; contract: interface pragmas, the Dart check on the server or the
studio desktop, and how a bot person joins a group in the app store.

## 28 Dec, 11:35 to 12:30 (Nimrod asked what is running, and why I do not work all the time)

- Tournament 2 (seed 2, 40+40, 1200 jobs) ended 10:46, no errors. Raw: `results/2026-12-28-seed2-40x40.json`.
- Read it. Reading half is solid and in RESULTS.md: rules with a plan beat one phone alone on
  accuracy (roles2 32 of 40 against 21; 12 against 1 task by task).
- Found a flaw in the opinion half of both tournaments: the 256-token reply limit cut the mid
  model before its final line in 23 of 40 answers. Experiment 2 in RESULTS.md. Opinion findings
  of tournament 1 withdrawn. Fix: answer limit 1024, merge limit 512 (engine.py).
- Tournament 3 (seed 3) was started at 11:37 before the flaw was found, and stopped by me at
  110 of 1200. It is restarted after the fix is deployed.
- Work sessions are now every three hours (extra ones at 04:30, 10:30, 16:30, 22:30) until
  2 January, and each session does as many pieces as are ready, not one.
- Scripts in the workspace: ex3.py, ex3b.py, ex3c.py (reply-limit measurement).
- Next: read tournament 3 (both halves valid now); rerun the opinion half of seed 2; harder
  opinion tasks, since the mid model alone gets 36 of 40 with room to finish; then the contract
  (interface pragmas, the Dart check, how a bot person joins a group).
- 12:09: fix deployed (dd31324); tournament 3 restarted: seed 3, 40+40, same seven constitutions,
  answer limit 1024. Do not push before it ends (this line itself is not yet pushed).

## 28 Dec, 13:30

- Tournament 3 (seed 3, fixed answer limit) ended; raw: `results/2026-12-28-seed3-40x40.json`.
- RESULTS.md: reading pooled over seeds 2 and 3 (80 tasks) is now the main result: rules with a
  plan beat one phone alone (roles 61 of 80 against 42; 24 to 5 task by task), a second copy adds
  nothing, roles2's lead on seed 2 did not repeat. Opinion (first valid run): the whole gain is
  that a weak phone's owner gets a stronger phone's answer (4 of 14 to 13 of 14).
- Analysis script: workspace `nahil-results/scripts/table.py`.
- Next on the server: opinion-only rerun of seed 2 (if the tournament accepts no reading tasks),
  then seed 4 for more reading tasks. Next off the server: the contract (interface pragmas, Dart
  check, how a bot person joins a group); harder opinion tasks.
- 13:30 to 14:00, continued. Opinion rerun of seed 2 done (raw: `results/2026-12-28-seed2-opinion-rerun.json`)
  and pooled with seed 3 in RESULTS.md: one phone alone 61 of 80, foreman 75, roles 74; all of it
  the weak-phone owners' gain (11 of 27 to 24 of 27).
- Contract: the Swarm draft passes the project's whole pipeline on the studio desktop (certified,
  platform compiles and loads; Groups as control). Record in `contract/Swarm.cascade-record.txt`;
  what it means for "install and use" in CONTRACT-NOTES.md; PLAN.md corrected.
- Tournament 4 started 13:58: seed 4, 40+40, fast, plan, foreman, vote, roles, roles2. Local commits
  (eee05b2 and after) are NOT pushed; push when it ends.
- Next: read tournament 4 and pool three seeds; make "roles" the page's default; a live world of
  Swarm (CONTRACT-NOTES "Next for the contract"); harder opinion tasks; start the paper draft.

## 28 Dec, 16:30

- Tournament 4 (seed 4) read; raw: `results/2026-12-28-seed4-40x40.json`. RESULTS.md now has
  "The result to quote" over three fresh seeds (120 reading, 120 opinion tasks): roles 90 of 120
  against 65 alone in reading (33 to 8), and it takes both a plan and keeping weak phones off
  reading (a plan with everyone reading: 77, not reliably better). Opinion: 92 alone, 112 to 114
  when a stronger phone answers, all of it the weak-phone owners' gain.
- The page's default rule is now "roles". Workspace script: `nahil-results/scripts/pool.py`.
- Code: a tournament can take its own list of phones ("phones": class names) and piles shared by
  several communities ("communities": 1 to 8, evalset.generate_read_archive; the question names
  its community and the other communities' documents are distractors); the amendment search is
  on the API ("evolve": a rule's name, "rounds", "wait_weight"). 183 tests pass. The first two
  commits are pushed (a4e0c86); the archive commit (59abbd5) is local only, push when the search ends.
- Running since 16:38: amendment search from "roles" on the development tasks (seed 1, 40 reading
  tasks, 2 rounds, wait weight 0.05). Its winner is to be tested against roles on a fresh seed (5).
- Paper: first skeleton in the workspace, `/home/claude/nahil-paper/main.tex` (not in this public
  repository): setting, rules, the two result tables, the contract paragraph. No citations yet;
  the literature goes in only after the sources in `/home/claude/lit` are read in full.
- Next: read the search and test its winner on seed 5; scale study with the new options
  (communities 1, 2, 4, 8 by phones 6, 24, 96; roles against one phone alone); the live world of
  the Swarm contract; related work for the paper.

## 28 Dec, 19:30

- Amendment search read (raw: `results/2026-12-28-search-from-roles-seed1.json`): from roles (30 of
  40 on the development tasks) the search moved to roles with two copies (33 of 40) and stopped.
  Single changes that hurt most: the asker merges instead of the strongest (24), weak phones read
  (27). A surprise to check: roles WITHOUT a plan scored 31 of 40 on the development tasks.
- So the run now on the server (started 19:38, about two hours): seeds 2, 3, 4, 40 reading tasks
  each, rules fast, plan, roles, and three written out in the request: "lead" (fast, the strongest
  merges), "noplan" (roles without a plan), "rolesc2" (the search's winner). It separates the two
  ingredients (plan; weak phones off reading) and tests the search's winner on fresh tasks.
- Code (pushed, 2e533ca): a tournament takes rules written out in full, several seeds in one run,
  its own list of phones, and piles shared by several communities. 183 tests.
- Page: a builder agent is adding, in a separate working copy (/home/claude/talmonlab-build, branch
  page-play): files as documents, "my phone alone" comparison, one-tap feedback, the recommended
  rule first, a how-to-play panel. To merge after review; push with the next code push.
- Paper (workspace, /home/claude/nahil-paper): the motivating incident and four related works are
  in, each read in the primary source, evidence in notes-lit.md (ledger). Still to read: the
  cost-accuracy study of small-model workflows (arXiv:2612.15580), the equal-budget study
  (arXiv:2604.02460), and the classics. The fresh check of every claim is still to run.
- Contract: two routes into the app store noted in CONTRACT-NOTES.md.
- Rule added to PLAN.md: at most three or four pushes a day (each one restarts every app of the
  repository, the lab's model included).
- Next (22:30): read the run; write the ingredients result; merge and check the page work; push
  once; start the scale study (communities 1, 2, 4 by phones 6, 24; roles against one phone alone).
- 19:50: the builder's page work is reviewed (pictures and the server code) and merged locally
  (e78b1e8, 185 tests pass); NOT pushed, the run is on. Push it with the next code push. Checked
  with the stand-in model only: after the push, try one real question with a file, the comparison
  and the feedback on the live page.

## 28 Dec, 22:30

- The ingredients run is read (raw: `results/2026-12-28-ingredients-seeds234.json`) and it
  CORRECTS the explanation given earlier today: the plan is not what makes the swarm accurate.
  With the strongest phone writing the answer: 82 (weak phones read, no plan), 74 (weak read,
  plan), 91 (weak do not read, no plan), 93 (roles). Asker writes the answer: 66. One phone alone:
  65. The search's winner (roles, two readers a piece, findings added) got 101, 14 to 6 against
  roles (p = 0.12). RESULTS.md has the table ("What matters in the rule") and the correction.
- Page: the builder's work is live. Tried on the live server with the real models: a question
  with 16 documents under roles (316, right), the same under alone, feedback once (ok) and twice
  (refused). That showed a bug: "alone" on the page ran with all six phones. Fixed (the asker's
  phone only, as in the tournament), test added, 186 tests, pushed (49d3445).
- Paper draft brought in line with the correction (abstract, rules table, reading section).
- Stated before the next run (seeds 5 and 6, never used; 80 reading tasks; rows fast, lead,
  noplan, roles, rolesc2, noplanc2): expect lead above fast, noplan above lead, roles about equal
  to noplan, rolesc2 above roles, noplanc2 above noplan. Whatever comes out is reported.
- Paper: the equal-budget study (Tran and Kiela, arXiv:2604.02460) read and added; five related
  works are now in, evidence in /home/claude/nahil-paper/notes-lit.md. Still to read:
  arXiv:2612.15580 (39k words) and the classics; then the fresh check of every claim.
- Running since 22:38: the confirmation run on seeds 5 and 6 (1040 jobs). Local commits after
  49d3445 are not pushed (log only).
- Next (01:30): read the confirmation run; if it holds, make "noplan" (under a plain name) the
  page's recommended rule; then the scale study (communities 1, 2, 4 by phones 6, 24).

## 29 Dec, 01:30

- Confirmation run read (seeds 5 and 6, never used; raw `results/2026-12-29-confirmation-seeds56.json`):
  alone 45 of 80, fast 49, lead 59, noplan 62, roles 65, rolesc2 67, noplanc2 64. Against what
  was written beforehand: lead above fast held (13 to 3); noplan above lead held in direction
  only; roles about equal to noplan held; two readers above one: 2 tasks, not shown.
- RESULTS.md now has the table over all five fresh seeds (200 reading tasks): alone 110, fast
  115, lead 141, noplan 153, roles 158, rolesc2 168. These are the numbers to quote.
- Server code (pushed, 4f0539f, 187 tests): `api/tournament/queue` runs several requests one
  after another, and a copy of every finished run is kept (`api/tournament/saved`, `?name=`),
  so the server works through the night without a session.
- Queued at 01:38, seven runs, seed 7, 30 reading tasks each, rules noplan, roles, rolesc2 (and
  one phone alone): scale-c1-p6, scale-c2-p6, scale-c4-p6, scale-c4-p24, future-c1-nw (three mid
  and three strong phones), scale-c8-p24, scale-c8-p96. "cN" = N communities share a pile (16
  documents each); "pN" = N phones in the stage-0 mix. The request is in the workspace,
  `nahil-results/queue1.json`. Expected to take about six hours.
- Paper draft: the reading section and abstract now use the 200-task table.
- Next (04:30, 07:30): read the kept runs as they finish (`api/tournament/saved`); do not push
  while the queue runs; meanwhile the contract's live world on the studio desktop, and the rest
  of the related work (arXiv:2612.15580, the classics), then the fresh check.

## 29 Dec, 04:30

- Size study, four of seven runs done (kept on the server; copies in the workspace
  `nahil-results/scale/`), seed 7, 30 reading tasks each. Correct of 30 for one phone alone /
  noplan / roles / rolesc2, and the asker's wait in seconds:
  16 documents, 6 phones: 17 / 21 / 23 / 25; wait 55 / 16 / 20 / 31.
  32 documents (2 communities), 6 phones: 16 / 21 / 23 / 23; wait 107 / 25 / 30 / 51.
  64 documents (4 communities), 6 phones: 16 / 20 / 24 / 24; wait 206 / 43 / 50 / 89.
  64 documents, 24 phones: 16 / 21 / 26 / 25; wait 206 / 16 / 20 / 32.
  So far: accuracy holds as the pile grows and other communities' documents are mixed in; the
  lone phone's wait grows with the pile, the swarm's does not if phones grow with it. Not yet in
  RESULTS.md: wait for the three remaining runs (future-c1-nw, scale-c8-p24, scale-c8-p96).
- Contract: the draft runs as a live world on the studio desktop; a flaw in clause 1 found by
  running and fixed; adding a member to a group does not complete (also in Groups itself).
  Details and next steps in CONTRACT-NOTES.md. Studio jobs nahil-015 to nahil-032 in the relay
  repository; the local server there is stopped.
- Local commits after 4f0539f are not pushed (the queue is running).
- Next (07:30): the remaining size-study runs into RESULTS.md and the paper; rerun the pipeline
  on the fixed draft; the Join question; then literature (arXiv:2612.15580, classics) and the
  fresh check.

## 29 Dec, 07:30

- Size study: six of seven runs done. The two new ones, correct of 30 for one phone alone /
  noplan / roles / rolesc2, and the asker's wait in seconds:
  128 documents (8 communities), 24 phones: 15 / 19 / 24 / 25; wait 406 / 26 / 31 / 52.
  16 documents, 6 phones of which none is weak (3 mid, 3 strong): 20 / 20 / 22 / 25;
  wait 58 / 16 / 20 / 28.
  The last run (128 documents, 96 phones) is at 51 of 210. RESULTS.md waits for it.
- Contract: the Join problem was my own mistake (the act names the member first); closed.
  The fixed draft passes the whole pipeline again and the record is updated. Every act of the
  draft ran in a live world with four persons: the two-taker limit, one result per taker, one
  check per checker, and closing are all enforced as written. Running it showed six things to
  change in the draft, the main one that a checker cannot see the result he checks.
  CONTRACT-NOTES.md, section "29 December, 07:30". The studio's local server is stopped.
- Nothing pushed (the queue is running). Local commits after 4f0539f wait.
- Next (10:30): the last size run into RESULTS.md and the paper, one push, then the second seed
  of the size study; second version of the draft (results through the group, takers as the
  group's number); literature (arXiv:2612.15580, classics) and the fresh check.
- 08:30, same session: second version of the contract draft. A result is now a message that
  can be checked only after it was posted to the group, and is refused after the question is
  closed. Passes the whole pipeline; ran in a live world with four persons (a check before the
  result was posted is refused, after it accepted). Record and notes updated. Not pushed.

## 29 Dec, 10:30

- Nimrod (in chat, 08:30 and 09:15): the main line for the rest of the week is governance and
  interaction, over three attitudes of members (altruist, cooperative, self-interested).
  PLAN.md has both updates.
- Size study, seed 7, all seven settings: in RESULTS.md ("Size and mix"). A repeat on seed 8 was
  queued; its first run (16 documents, 6 phones) is kept on the server. I stopped the rest at
  11:10 because the strong model was taken up by it (a single call waited 29 s) and the
  governance runs needed it. Two short ones are queued again at the end of this session; the
  long one (128 documents, 24 phones) is for the night.
- Engine: an outcome now holds the work of each phone (`work_by`). New module
  `nahil/society.py`: a season of questions with a ledger, three rules of governance (open,
  credit, duty), three attitudes. 12 new tests; 199 pass.
- First governance results, 13 seasons of 120 questions under no-plan, in RESULTS.md
  ("Governance, first results"): giving follows ability and gaining follows need; a credit rule
  shuts out the weak and costs altruists 14 to 21 tasks of 120; a duty rule costs nothing;
  refusing the strong member takes only her speed.
- How the seasons are run: from the work session, the engine here and the models through
  api/chat, with job outcomes kept in the workspace (`nahil-results/gov/jobs.db`; scripts
  season.py, warm.py, ledger.py in `nahil-results/scripts/`). Not in the repository (they
  hold workspace paths).
- Not pushed to main (midday; code changed, so the next push is for tonight). All commits are
  backed up on the branch nahil-wip of the repository, which the server does not follow;
  delete it after the push to main.
- Running when the session ended: outcomes for teams without any mid phone (41 of 120 done;
  what is done is kept).
- Next (13:30): seasons without mid phones; the same seasons under roles and two readers; what a
  weak phone can give (second reader, checking); then the members' vote on the work rule by
  their own interest, and a lazy or wrong phone. Contract: the duty rule as a clause.

## 29 Dec, 13:30

- Size study, second seed (8), three settings: in RESULTS.md. The size results hold; the gain of
  the second reader without weak phones did not repeat (25 against 20 on seed 7, 20 against 19
  on seed 8), and the text now says so. The setting with 128 documents and 24 phones on seed 8
  is still to run, at night.
- Governance, second batch, in RESULTS.md: what each class of member pays and gets under seven
  work rules; a lazy phone (no-plan falls from 91 to 61, below phones alone at 65; two readers
  from 101 to 92); a new option of the work rule, `readers_max`, with which the strong phone
  only merges (87 of 120 with one reader, 93 with two, and her phone works 35 to 39
  phone-seconds per question she asks against 81 alone).
- Code: `readers_max` in the constitution (3 tests); the lazy and the wrong phone live in the
  workspace script only (season.py: BadModel). 202 tests pass.
- Not pushed to main (afternoon). Backed up on the branch nahil-wip. Tonight: push to main when
  nothing runs, delete nahil-wip, then queue the long size run.
- The server is idle now; nothing left running.
- Next: PLAN.md, update of 15:00, items 1 to 4.

## 29 Dec, 16:30

- Governance, third batch, in RESULTS.md ("Duty without a check of the work, and finding the
  lazy phone"): with one reader, a duty rule answered by coming and not working loses 13 tasks
  of 120 against no rule; an audit between two readers (count the passages of others'
  questions where the partner found something and the phone reported nothing) finds the lazy
  phone after 7 to 23 rounds and flags no honest phone; with two readers one self-interested
  member hardly moves the others' accuracy and costs them wait and work.
- A mistake caught on the way: the first audit counted a member's own questions too, and a
  phone lazy for others only stayed under the limit (83%). Now only work for others counts.
- Code: governance kind "audit" in `nahil/society.py`, 3 tests; 205 pass. The season script in
  the workspace takes the task seeds from NAHIL_SEEDS and keeps reading results with
  NAHIL_READS=1 (a separate set of kept jobs).
- Paper draft (workspace): new subsection "Larger Piles and More Phones" with the size table;
  compiles.
- Noted on the way: plain `sleep` of 120 s or more in a command is refused here unless the
  call's time limit is raised; several earlier "waits" had not run at all.
- Not pushed to main; backed up on nahil-wip. Server idle; nothing left running.
- Next: tonight push to main and queue the long size run. Research: a phone that makes
  findings up, and a lazy or wrong merger (who checks the strongest phone?); a phone lazy part
  of the time; two self-interested members; then the same seasons on seeds 5 and 6.

## 29 Dec, 19:30

- Pushed the day's commits to main at 19:31 (2b79610). The server has not taken them: its log
  shows "Could not resolve host: github.com" from 19:36 on (still at 20:19). The apps run as
  before on the old version. Nothing I can do from here; it should mend itself, and the server
  then restarts once at a time I cannot foresee. So the long size run is not queued tonight
  until the new version is seen on the status page.
- The backup branch nahil-wip could not be deleted from here (the delete was refused). It stays
  as the backup branch; for Nimrod to delete at the end, or to say how.
- Governance, fourth batch, in RESULTS.md ("A phone that changes the figures"): a table of four
  work rules against three kinds of member's phone (honest, lazy, changes figures), the
  others' 100 questions. A second reader alone insures against the lazy phone (73 against 51)
  and opens the door to the one that changes figures (54 against 69; with two readers it
  reaches twice the passages); a check of each finding alone helps neither; both together
  hold (81 honest, 75, 73) at twice the work.
- The season script gained: a phone that changes figures (liar), faults on others' questions
  only, rules with a peer check. All in the workspace.
- Next: a faulty merger (the strongest phone lazy or changing figures): who checks the merge?
  Two self-interested members. Then the repeat of the main governance seasons on seeds 5, 6.
  Contract: support and rejection as the check, the ledger as state. Paper: a governance
  section once the repeat is in.

## 29 Dec, 22:30

- The server still cannot reach GitHub (first seen 19:36, still so at 22:29), so it runs the
  old version; everything I need from it (the models through api/chat, tournaments) works.
- Engine: `merge_check` ("second": a second phone writes the final answer too, a third settles
  a difference), 6 tests; 211 pass.
- Governance, fifth batch, in RESULTS.md: "Who checks the merging phone" (a merger that changes
  figures takes one reader from 78 to 38 of 100; with the checked merge 73 either way; the two
  mid phones always agree with each other, so same-model phones are not independent checkers);
  the summary table "One faulty phone of six, under each work rule" (only the rule with a
  second reader, checked findings, and a checked merge holds against all three faults, at 2.2
  times the work); and the repeat on seeds 5 and 6, which confirms the main pattern.
- Paper draft (workspace): a Governance section with definitions only (season, ledger,
  attitude, fault, rule of governance).
- Left running on the server: the long size run on seed 8 (128 documents, 24 phones), queued
  at the end of the session on the old version. If the server comes back to GitHub meanwhile
  it restarts and the run is lost; then queue it again.
- The repeat fills on seeds 5 and 6 got to 12 of 21; the rest (figures under two readers
  checked; teams without the strong or one mid phone; merger-only; roles, two readers, lead,
  fast) are for the next session, when the size run is done.
- Next: finish the repeat; two faulty phones; a phone faulty part of the time; a third merger
  of another model; contract clauses for the three protections; the governance experiments
  into the paper.

## 30 Dec, 01:30

- Server: still cannot reach GitHub (since 19:36 on the 29th), old version running. The long
  size run on seed 8 is at 183 of 210. No fills this session, to leave it the models.
- Contract, third version: the experiments' protections as clauses. Propose (up to three
  members may each propose a reply; the second answer), Bar and Admit (an asker may bar a
  member once a result of hers was rejected on a question of his; a barred member may not take
  or propose on his questions). Passes the whole pipeline on the studio and ran in a live
  world with four persons; every refusal expected was refused. CONTRACT-NOTES.md, section
  "30 December, 01:30"; the record is of this version. The studio's local server is stopped.
- Paper draft (workspace): subsection "Who Gives and Who Gains" with the ledger table and the
  credit result, both task sets. Compiles.
- Not pushed to main (the server would not take it anyway); backed up on nahil-wip.
- Next (04:30): the size run's result into RESULTS.md; the rest of the repeat on seeds 5 and 6
  (9 fills, then the seasons with a self-interested member, the audit, the faulty merger);
  two faulty phones. If the server still cannot reach GitHub in the morning, say so to Nimrod
  with the mark that it needs him.

## 30 Dec, 04:30

- The long size run on seed 8 finished (alone 16, no-plan 22, roles 22, two readers 22 of 30);
  in RESULTS.md and in the paper's size subsection. The size study is done on two seeds for
  four settings.
- The repeat of the governance seasons on seeds 5 and 6 is complete but for the audit and the
  staying-away table; RESULTS.md, "The repeat on other tasks". It confirms the summary: only
  the rule with a second reader, checked findings, and a checked merge holds against each of
  the three faults.
- New: "How many members may stay away" (first tasks): accuracy holds at 83 to 89 of 120 as
  long as one able phone comes, and falls to phones alone (65) with none; what is lost is
  wait (16 s to 81 s). The weak members' gain needs any able phone; the mid members' gain
  needs the strong phone to merge.
- Paper draft (workspace): subsection "One Faulty Phone" with the table over both task sets
  (200 jobs). Compiles.
- Server: still cannot reach GitHub at 04:30. Idle now; nothing left running.
- Not pushed to main; backed up on nahil-wip.
- Next: the audit seasons and the staying-away table on seeds 5 and 6; two faulty phones at
  once and a phone faulty part of the time; the fresh check of the paper's claims and the
  remaining reading (arXiv:2612.15580, classics); the text for Udi (private, for Nimrod).

## 30 Dec, 07:30

- Server: still cannot reach GitHub at 07:29 (twelve hours). Told Nimrod in the chat with the
  mark that it needs him, not urgently: nothing of the research is blocked, only new versions
  do not go up.
- The repeat on seeds 5 and 6 is complete: the staying-away table and the audit seasons are in
  RESULTS.md (points 9 and 10 of "The repeat on other tasks"). Everything repeats; the one
  difference is that being set aside costs a member with a mid phone little on those tasks.
- New: "Two faulty phones of six" under the rule with all three protections: two faults of
  different kinds are held; two lazy mid phones are not (44 of 80 against 63).
- Literature: read Yagubyan, arXiv:2612.15580 (sections 1 to 4 and 9 to 11); into the related
  work of the paper draft and the ledger. The closest study of small-model coordination at
  matched cost; its agents are copies of one model, and it agrees with our same-model finding.
- A slip: a broad stop command of mine also stopped the chain of two-fault fills after its
  first fill; noticed half an hour later and restarted. Nothing lost but time.
- Running when the session ended: the fill for two phones that change figures (13 of 120) and
  the no-mid-phones team on seeds 5 and 6 (72 of 80); what is done is kept.
- Not pushed to main; backed up on nahil-wip.
- Next: the two unfinished fills; the audit with two lazy phones; a third reader; then the
  paper: governance experiments complete, fresh check of every claim, and the closing
  materials for Nimrod (decisions, the text for Udi kept private).

## 30 Dec, 10:30

- Server: it reached GitHub again by itself at about 09:26 and took the push of the 29th
  (2b79610); the apps restarted then. Nimrod's instruction of 08:40 stands: no push to main
  this week. Backups go to nahil-wip.
- Two faulty phones, finished: two phones that change figures 52 of 80 (63 honest); the audit
  with two lazy phones brings 30 back to 51 (61 honest) and sets both aside after 12 and 13
  rounds. RESULTS.md.
- The repeat's last row (all three mid members away): 55 of 80, wait 81 s.
- Paper draft (workspace), now 9 pages: subsections "Members Who Stay Away" (table over both
  task sets) and "Duty and Audit"; the honest miss rates checked on the second set too.
- Nothing left running on the server.
- Next: a third reader against two lazy phones (optional); then the paper: abstract and
  introduction to match the governance results, the contract paragraph for version three, the
  fresh check of every claim; the closing notes for Nimrod.

## 30 Dec, 13:30

- Nimrod asked in the chat whether there is a demo or a paper; sent him the draft PDF and the
  page's address, with their state.
- Paper draft (workspace), now 10 pages: abstract and introduction rewritten around both parts
  (which constitution helps, and what keeps the help when members do not do their part); the
  ledger subsection over all 200 tasks with the merger-only result; the fault table's rows
  named as protections added to no-plan (the old names clashed with the "two readers"
  constitution of the reading table); two faulty phones; the contract section for version
  three; related work and outlook brought up to date.
- Fresh check of citations by a new reader given only claims and references: 9 of 15 claims
  stood as worded, 6 were reworded (all in the draft now), the bibliography matches. Open:
  the author order of the METR report (its PDF has no byline). Ledger: notes-lit.md.
- GLP's CONTRIBUTING.md read again (it changed): new contracts go as far as checked schemas,
  nothing new is compiled to a platform for now, and a new contract appears first on
  peoplesweb.org/next. A draft of the pull request's text for the Swarm contract is written
  and kept private in the work session (for-nimrod/contract-PR-draft.md).
- RESULTS.md: the list "For Nimrod" rewritten (six decisions).
- Running when the session ended: a rule with three readers, honest and with two lazy phones
  (34 of 120 of the first fill; kept).
- Next: the three-reader fills; a last pass over the paper against the records (every number);
  the closing summary and files for Saturday.

## 30 Dec, 16:30

- Every number in the paper's reading and opinion tables and their sign tests recomputed from
  the kept records: all match. (The governance tables were recomputed when written.)
- New: the shares of the reading (a mid phone reads 29% of the passages under one reader and
  59% under two; two given mid phones share about a quarter), which explain the sizes in the
  fault tables; in RESULTS.md and the paper.
- New: "A community of twelve" in RESULTS.md and a paragraph in the paper. One reader: the loss
  from lazy phones follows their share of the reading (1 of 12: 23%; 2 of 12: 36%; 1 of 6:
  35%). Two readers: two lazy of twelve cost 18% where one of six cost 5%; a fixed number of
  readers covers a fixed number of lazy phones, so a larger community needs the audit more.
- The three-reader fills were stopped at 48 of 120 of the first (slow: the strong model reads a
  third copy); they are kept and can go on if wanted. The season script takes a larger
  community from NAHIL_CLASSES.
- Nothing left running on the server. Not pushed to main; backed up on nahil-wip.
- Next: the audit in the community of twelve (does it find two lazy phones there, and how
  fast); 24 members if cheap; then the closing: a last read of the whole paper, the summary,
  and the files for Saturday.

## 30 Dec, 19:30

- The audit in the community of twelve (second reader, two lazy mid phones): both set aside
  after 22 and 25 rounds, no honest phone set aside, and the others back at the honest number
  (79 of 100, from 65). RESULTS.md, "A community of twelve", point 4; one sentence in the paper.
- The whole governance and contract part of the compiled paper read through once: two small
  corrections (which seasons the audit counts refer to; the asker's pronoun in the contract
  section made the same as elsewhere). Writing rules checked by search (if-then, dashes,
  section openings): clean.
- Nothing left running on the server. Not pushed to main; backed up on nahil-wip.
- Next: optional research is done unless something comes up (24 members only if cheap). The
  closing: the summary for Nimrod with what a community should adopt, the paper as it stands,
  the private pull-request text, the list of decisions; cleaning the workspace notes so a new
  session can pick up.

## 30 Dec, 22:30 (ran until 31 Dec, 00:45)

- A community of twenty-four (8 weak, 12 mid, 4 strong), four lazy mid phones: the second reader
  is no better there than one reader (61 and 61 of 100 for the others; honest 77).
- Why, counted from the reading records: lazy phones answer at once, are free first, take more
  of the reading (32% to 36% against 29% when honest), and take the two copies of the same
  passage (14% to 17% of the passages against 3%).
- New option in the engine, `assign: lot` (equal shares, the passage drawn by lot per job), with
  tests; 212 pass. With it both readers are lazy in 3% to 5% of the passages.
- Claim against lot, second reader, twelve and twenty-four members, both sets of tasks (200):
  with lazy phones the lot gains 58 tasks and loses 26; honest 11 and 10. Others' correct of 166:
  24 members 99 to 122 (honest 129), 12 members 109 to 118 (honest 131). Price: wait 13 to 17 s
  and 17 to 26 s, work 80 to 91.
- Paper: the governance section's paragraph on size rewritten around this (two short
  paragraphs), one sentence in the introduction, two items in the outlook; the three tables of
  the first half are now referred to in the text. Recompiled, 10 pages, no warnings.
- The six-member fills for the lot were started and stopped to make room for the repeat (kept).
- Nothing left running on the server. Not pushed to main; backed up on nahil-wip.
- Next: the audit together with the lot; then the closing (summary, files, decisions).

## 31 Dec, 01:30

- The audit together with the lot, twelve members, two lazy phones: both set aside after 20
  rounds each (22 and 25 under free taking), no honest phone, the others at 75 of 100 (lot
  alone 68; honest 79). RESULTS.md, point 7; one sentence in the paper.
- Contract: a fourth draft beside the third, `contract/v4/`: the asker assigns each piece to up
  to two members (Assign in place of Take) and undertakes to do it by lot. It passes the python
  tools here, the whole pipeline on the studio (certified, 25 displays, loads), and a run in a
  live world of four persons (jobs nahil-048 to 054; the local world was stopped, 0 listeners).
  CONTRACT-NOTES.md has the section. The studio's scratch copy now holds the fourth version as
  Swarm; the third version's two files are kept there under calc\v3.
- Paper: a short paragraph on the second draft in the contract section; the two outlook items
  that are now done were removed. 11 pages, compiles clean.
- Nothing left running on the server or the studio. Not pushed to main; backed up on nahil-wip.
- Next: the closing. The summary for Nimrod (what a community should adopt, in order), a last
  read of the whole paper from the top, the pull-request text brought up to the fourth draft,
  the list of decisions (which contract draft goes to Udi is a new one), and the cleaning of
  the relay repository and the studio's scratch at the week's end.

## 31 Dec, 04:30

- The audit seasons in the community of twelve repeated on the second set, under free taking
  and under the lot. Both sets together, others' correct of 166: free taking 109, with the audit
  129 (honest 131); lot 118, with the audit 122 (honest 132). Both lazy phones set aside in all
  four seasons, no honest phone in eight. So the audit restores the answers under free taking,
  and adds little under the lot; an earlier note that the lot makes the audit faster was
  dropped (the second set does not show it). RESULTS.md point 7 rewritten; the paper's
  paragraph on the audit in twelve now gives both sets and says what each rule is for.
- The lot with the strong phones only merging, first set, twelve and twenty-four: it takes the
  lot's longer wait away and part of its protection in twenty-four. RESULTS.md point 8; an
  indication only, not in the paper.
- RESULTS.md has a new section, "What a community should adopt", eight points in the order of
  how sure they are, and what is not known. It is the base of the summary for Nimrod.
- Paper: read from the top; the lot is in the abstract (one sentence); the larger-community
  part is its own subsection; date line updated. 11 pages, compiles clean.
- The private pull-request text is brought up to the fourth contract draft (both drafts
  described; which goes is Nimrod's decision).
- Nothing left running. Not pushed to main; backed up on nahil-wip.
- Next: nothing in research is waiting. Closing pieces left: the Hebrew summary (Saturday
  19:30), sending the paper and the pull-request text then, and cleaning the relay repository
  and the studio's scratch. If a session has time before that: the repeat of point 8 on the
  second set, or the lot in the community of six.

## 31 Dec, 07:10 (Nimrod in the chat; ran until about 09:30)

- Nimrod asked for the bottom line and then whether there is a grassroots contract with
  screens, an explanation, and an easy way for people to put simple models on their phones:
  "this is critical too". The honest answer was no. His decision: build locally, get everything
  ready, he will try to run it on Saturday. PLAN.md has the new priority and its parts.
- Built the live room, first working version (all local; nothing pushed to main):
  1. `nahil/live.py`: a room that phones join, and a model backend that sends each call to
     the phone that is to make it. A phone says it is alive every few seconds; a quiet phone is
     dropped within 30 s and its job starts again with the phones that are left.
  2. Engine: dealt reading is handed to a backend that can take many calls at once, so real
     phones work side by side. Nothing changes for the simulated models (all old tests pass).
  3. Server: /api/phone/join, next, done, beat, leave; /api/room, /api/room/ask,
     /api/room/sample; a runner of its own for live jobs; the page /phone and the library under
     /lib. Live jobs run under the recommended rules (strongest merges, weakest do not read,
     two readers, by lot).
  4. `phone.html`: sign in, choose a model, download it into the browser, measure the phone's
     speed, join, work; see who is in the room; ask (own text, or a ready sample); a short
     explanation. Hebrew, three tabs, boxes of fixed height.
  5. The library that runs the model in the browser is wllama 4.1.0 (llama.cpp in WebAssembly,
     WebGPU where there is one), copied into `lib/wllama` (26 MB with the Safari build), so the
     page depends on nothing outside but the model file on Hugging Face.
- Checked for real, here: a headless Chrome on this machine downloaded the small model (Qwen3.5
  0.8B, 563 MB), loaded it, measured itself (about 23 tokens a second reading, 8 writing, one
  CPU thread), joined, and answered through the whole chain: "17 plus 25" gave 42 in 18 s; a
  sample of eight documents gave the right answer (755) in 196 s, and the simulated clock said
  195 s. Two stand-in phones did 16 readings side by side in 1 s. 232 tests pass.
- What a phone's browser can hold: the small model. The mid and strong models are 2.8 and 3 GB
  files; they are for a laptop's browser, which joins from the same page. A room of phones
  alone therefore gives speed and not accuracy (the experiments' "fast"); the accuracy gain
  needs one stronger machine in the room. To say plainly to Nimrod.
- Next, in this order: (1) two or more real-model phones at once here, and the mid model in a
  browser; pictures of every screen at phone size and fixes; (2) the lab's server itself as a
  strong member of the room (its own model servers), so that a room of phones has a strong
  merger; (3) the instructions for Saturday; (4) the contract's screens and the written proposal
  for the missing piece of the platform; (5) the closing.

## 31 Dec, 07:30 (server clock; the scheduled session)

- The lab's machine as a member of the live room ("lab", the strong model): a live job may
  include it (on by default, a box on the ask tab). It wakes the model servers and waits for
  them up to five minutes; if they do not wake, the job runs without it and says so.
- The room's rules follow who is there: mid phones read when there are any, otherwise the weak
  ones; a strong one only writes the final answer when anybody else can read. So in a room of
  phones with the lab's machine the phones read and the lab's machine writes the answer (the
  experiments' "lead" step, the largest single gain).
- Two real-model phones at once on this machine (headless Chrome, the small model, one CPU
  thread each): 16 readings side by side, then the answer; 223 s real, 228 s on the simulated
  clock. The answer was wrong (5360 for 5490): a small model writing the final answer, as in
  the experiments.
- On the studio desktop, with real Chrome and the models taken from Hugging Face as a phone
  would (jobs nahil-055 to 059; all stopped, 0 listeners): the small model joined in about 80 s
  (64 tokens a second writing), and the mid model, a 2.8 GB file, loaded in the browser in
  under four minutes (55 a second). Asked without the lab's machine: "17 plus 25" gave 42 in
  2 s, and three samples of eight documents were all answered right (15, 101, 39), each in 5 s,
  read and written by the mid model while the small one rested, as the rules say.
  So the whole path works in a real browser: page, library, model from Hugging Face under the
  isolation headers, joining, work side by side, answer.
- Not tested, and cannot be from here: a real phone (memory, speed, heat, the screen going
  off), Safari on an iPhone, the lab's sign-in on talmonlab, the lab's machine with its real
  model inside a live job (its code path is the one stage 0 uses).
- Left on the studio's scratch folder: the two browser profile folders with the models
  (chrome-ann 1.2 GB, chrome-bo 5.5 GB), kept for the next test; to delete at the week's end.
- 234 tests pass. Not pushed to main; backed up on nahil-wip.
- Next: (1) the phone reports its real speeds with every call, so the simulated clock follows
  (it said 33 s where the real time was 5 s); (2) the instructions for Saturday; (3) the
  contract's screens and the proposal for the platform's missing piece; (4) the closing.

## 31 Dec, 10:10 (Nimrod asked in the chat whether I am still working)

- A device's measured speeds are corrected by its real calls (the page reports them with every
  reply), so the simulated clock of a live job follows the real one. Links between the main
  page and the live room. 235 tests pass.
- LIVE.md: what a member does, the rules of a live job, how it is built, what was and was not
  tested, how it goes on the server on Saturday (one fast-forward push; main has not moved,
  the branch is 33 commits ahead and touches only server/nahil), and what to do when
  something fails.
- The written proposal for the platform's missing piece (private, in the workspace's
  for-nimrod folder, nothing opened): a Model service of the operating system, an environment
  predicate the phone keeps current ("the phone finds f in the piece"), and a standing request
  ("Carol stands on [Work] until [Rest]"), each with its precedent in the project (the day,
  Nearby in Encounters, expired in Rendezvous, the standing request of Encounter), what it
  ripples into, and a smallest first step.
- Next: the contract's own lines for its look, tabs, and the standing request; its screens as
  the project's renderer draws them, on the studio; then the Hebrew instructions for Saturday
  and the closing summary.

## 31 Dec, 10:30

- The contract's screens. The project's own app page (the site's live app, four phones) runs
  the fourth draft here: Dart was fetched into the work session, the pipeline gives the same
  result as on the studio, and the page shows every act as a button and each refusal with its
  reason. Two pictures kept in `contract/v4/pictures/`.
- The UI layer (programs/gce/ui, Nimrod's): its tools read the contract, and the mechanical UI
  structure compiles with the platform, complete and visible. Kept in `contract/v4/ui/`.
  A written, pleasant structure is next. One fault found in the tools (a wrong path in
  mechanical.js), noted in CONTRACT-NOTES.md for Nimrod.
- On the studio a picture attempt hung (headless Chrome with --screenshot on a page that keeps
  polling), the relay ran the server job twice after the timeout, and both were stopped
  (jobs nahil-060 to 063; 0 listeners). The pictures are taken here instead, with a driver.
- Nothing left running here or on the studio. Not pushed to main; backed up on nahil-wip.
- Next: the written UI structure and style for Swarm; the Hebrew instructions for Saturday;
  the closing summary. If time: three or four real-model browser phones at once on the studio.

## 31 Dec, 13:30

- A written UI structure and UI style for the fourth contract draft, in the UI layer's own
  language, compiled with the contract's platform: complete, every fact shown (some on inner
  screens, as in Groups' own description), 14 warnings about places the platform does not ask
  for. Files in `contract/v4/ui/`; CONTRACT-NOTES.md, points 5 and 6 (what the screens are, and
  what writing them showed about the contract's wording). Not seen drawn: the renderer is the
  Flutter app.
- A smaller model for phones with little memory was tried and rejected: Gemma 3 270M (292 MB)
  loads and is fast, but as a reader it reports something for every passage (8 of 8 in three
  samples, never "nothing") and as the writer of the answer it gave none. Not offered. The
  small model (563 MB) stays the least a device can run.
- The Hebrew instructions for Saturday are drafted (workspace, for-nimrod/saturday-he.md):
  one word from Nimrod, one push, the link, what to expect, what to do when it fails, and what
  was not tested.
- 235 tests pass. Nothing left running. Not pushed to main; backed up on nahil-wip.
- Next: a last pass over the live page on a small screen (two or three more states pictured);
  three or four real browser phones at once on the studio; then the closing summary, the
  paper's last read with the live room mentioned in its outlook, and the cleaning.

## 31 Dec, 16:30

- Four real browser phones at once on the studio (jobs nahil-064 to 067; all stopped, 0
  listeners): with the mid model in the room it reads and writes, 4 to 5 s a job, right; three
  small ones alone read side by side and one writes, 7 to 8 s a job, two of four right; a
  browser closed two seconds into a job was dropped and the job finished without it.
  A device that already has its model joins in 10 to 15 s. Real calls corrected the mid
  device's measured speed after its first job (simulated 26 s against 5 s real, then 5 against 4).
- A fault found by this and fixed: a phone that had gone left its waiting request on the
  server, and the request kept counting as a sign of life for up to 20 s more, so the phone was
  dropped after about 50 s and not 30. Now only what the phone itself sends counts. Test added;
  236 pass.
- Paper: one paragraph in the outlook on the live room and its first test. LIVE.md updated.
- The studio's scratch holds five browser profile folders (6.6 GB together) to delete at the
  week's end, with the rest of the scratch files.
- Not pushed to main; backed up on nahil-wip.
- Next: the closing. The Hebrew summary for Saturday (what there is, what a community should
  adopt, what is not known, the decisions), a last read of the whole paper, the cleaning of
  the relay repository and the studio's scratch. If a session has spare time before that:
  pictures of the live page's less common states (download, failure, the lab's machine waking).

## 31 Dec, 19:50

- A check with the engine of Safari, which was on the untested list: WebKit (Playwright's Linux
  build, reports Safari 27.2) with an iPhone's screen size, against a local server and the
  real small model. It downloaded the model, stored it, loaded it (no WebGPU, two threads),
  joined, and alone read eight passages and wrote a sample job's answer, right, 170 s real
  against 172 s simulated. The page looks as it should there.
- Found by it: in a window with no storage (WebKit without a profile; a private window in a
  real browser) the library failed at once with an unclear error. The page now checks first
  and says to open an ordinary window.
- Two small things: the server no longer writes an error when it answers a phone that has
  already gone; "phone/" with a slash goes to "phone" (the page's links are relative).
  237 tests pass.
- The sign-in of the phone page is the same call as the experiments page's
  (`../llm/api/login`, the same stored key), read side by side; so it is off the untested list.
- LIVE.md and the Saturday instructions (private, Hebrew) updated: what was tested, the
  private-window message. Still not tested and said so: a real phone, a real iPhone (memory),
  the lab's machine with its real model inside a live job.
- Server idle, models asleep; nothing left running. Not pushed to main; backed up on nahil-wip.
- Next: the closing (Hebrew summary, the paper's last read, cleaning of the relay repository
  and the studio's scratch).

## 31 Dec, 22:50

- Research, the one open repeat: the lot with the strong phones only merging, on the second
  set (four seasons of 80 jobs, twelve and twenty-four members, honest and with a sixth lazy).
  Both sets together, others' correct of 166: honest 126 and 127 (free taking 131 and 129, the
  full lot 132 and 129); with lazy phones 115 and 112 (free taking 109 and 99, the full lot 118
  and 122). Wait 19 s and 13 s, as under free taking; work 68 against 80 and 91. So it takes the
  lot's price away and keeps part of its protection: with lazy phones, against free taking 51
  tasks gained and 32 lost over the two sizes (p = 0.05), against the full lot 23 and 36
  (p = 0.12). RESULTS.md point 8 of the section on twenty-four members is rewritten with both
  sets, and point 5 of "What a community should adopt". Season records added to
  results/governance12 and governance24.
- Paper: read from start to end against the tables (every row sum and every paired count that
  the text states adds up; the audit's limit matches the code). One short paragraph added on
  the result above; the p-values tied to their words. 11 pages.
- Found in the read: the section on the contract cites nothing for grassroots contracts. The
  public paper is Golike, Lewis-Pye, and Shapiro, "Formalising and implementing grassroots
  social contracts: from legal text to grassroots platforms" (arXiv:2609.06231; found as
  reference 37 of Shapiro's paper on grassroots currencies). arXiv could not be opened from
  the session tonight (the fetch service's limit, twice), so nothing was cited. To do in a
  next session: read it, and Cardelli, Orgad, Shahaf, Shapiro, and Talmon, "Digital social
  contracts" (arXiv:2005.06261), and cite what the section rests on.
- "For Nimrod" in RESULTS.md brought up to date (the paper's pages, the live room, the missing
  citation). A draft of the Hebrew closing summary is written (private, with the paper).
- Server: the models were woken for the seasons and go to sleep by themselves; nothing left
  running. Not pushed to main; backed up on nahil-wip.
- Next: the two papers to read and cite; the closing summary's last form; the cleaning list.

## 1 Jan, 01:50

- Paper, the gap found in the last read: the section on the contract now says in two
  sentences what a grassroots contract is and where the idea comes from, and cites what was
  read tonight in the primary text: Golike, Lewis-Pye, and Shapiro on grassroots social
  contracts (arXiv:2609.06231v2; Sections 1 to 3, 8 and 9, the theorems' statements) and
  Cardelli, Orgad, Shahaf, Shapiro, and Talmon on digital social contracts (arXiv:2005.06261v6;
  a paper of the lab). The second draft's undertaking is now named as the cited paper names
  it (an undertaken clause). 11 pages, no warnings. The literature notes hold the quotes.
- arXiv opens from the shell (export.arxiv.org and the PDF address) when the fetch tool is
  at its limit.
- "For Nimrod" in RESULTS.md updated for this.
- Server idle, models asleep; nothing left running. Not pushed to main; backed up on nahil-wip.
- Next: the closing summary's last form and the cleaning list; pictures of the live page's
  less common states if a session has time.

## 1 Jan, 04:50

- The case that Saturday is most likely to be, tested: one device with the small model
  reading and the lab's real strong model writing. A local test server whose lab machine
  called the real model on the lab's server (a workspace harness, not in the repository),
  one headless Chrome as the phone: four sample jobs of eight documents, four right, 166 to
  187 s real on the slow test machine against 174 to 199 s simulated.
- Found by it and fixed, in the page: a running question said "0 readings of 16" until the
  very end. Two faults. The total assumed two readers for every passage (now it counts the
  readings that were really handed out). And the count moved only when all the phones'
  replies were in, since the engine writes the readings to the board together; on a slow
  phone that looks stuck for minutes. The room now counts replies as they come
  (`Room.answered`), a running live job shows that count (`got`), and the page uses it.
  Watched on a real run: 1, 2, 3, ... 8 of 8. 238 tests pass.
- Pictures on a phone-size screen of the states not pictured before: a download in progress,
  a question waiting behind another, a question on its way, an answer written by the lab's
  machine with the sample's right answer under it, the room with a phone and the lab's
  machine. All read well.
- LIVE.md and the Saturday instructions updated: what was tested, and what still was not (a
  real phone, a real iPhone, the lab machine's waking from inside a live job on the server).
- Server: the strong model was woken for the test and sleeps by itself; nothing left running.
  Not pushed to main; backed up on nahil-wip.
- Next: the closing summary's last form and the cleaning list.

## 1 Jan, 07:40

- Prepared: the check to run right after Saturday's push, before Nimrod is given the link.
  The work session can reach the lab's server with its headless Chrome (checked: the
  experiments page opens, with the session's proxy and proper certificates), and the agent
  key is a member there ("Claude"). So a real small-model phone can join the real room from
  the session: the page asks Hugging Face for the model, which the session cannot reach, and
  the browser's request is sent to a local file server with the same file (a workspace tool;
  byte ranges and the headers an isolated page needs). Then sample questions are asked with
  the lab's machine writing. This will check the three things that cannot be checked before
  the push: the key on the real server, the page behind the server's front, the lab
  machine's waking inside a live job.
- Rehearsed end to end against a local server that points at Hugging Face as the real one
  does: the model request was sent to the local file, the phone joined in 25 s, a sample was
  read and answered (the local lab machine is a stand-in, so the answer is not the point).
- LIVE.md: the steps of the push now include this check and how to go back without a
  force-push. Nothing changed in the code.
- Server idle; nothing left running. Not pushed to main; backed up on nahil-wip.
- Next: the closing summary's last form; the cleaning list.

## 1 Jan, 12:40

- Research, a point from the "not known" list: an audit for a phone that alters the figures
  it reports (the audit so far finds only idleness). Twelve and twenty-four members, the lot,
  two readers, a sixth of the members altering on others' questions, both sets of tasks.
  Written up in RESULTS.md ("An audit for a phone that alters figures").
- The signal is clean: two honest readers of a passage who both report figures share a
  figure (they shared none in 5 of 697 pairs); an altering phone and an honest one shared
  none in 206 of 233.
- A limit on the rate of differing pairs, like the idleness audit's, does not work: the
  honest phones that read with the altering ones differ too often (16% to 45%) and the
  altering ones not always (77% to 85%).
- Counting partners works: set aside a phone that has differed from more than half of the
  different phones it read with (four or more). In twelve: both altering phones, no honest
  one, others' correct 99 -> 122 of 166 (honest 132). In twenty-four, not looked at before,
  the rule also set aside two honest phones on one set. Repair: a phone set aside explains
  its differences. Then exactly the altering phones in all four seasons; 122 and 116 of 166.
- What is not yet there: a season the repaired rule was not shaped on. Next session: the
  altering phones in other places (and more of them), then the paper and the summary get a
  sentence if it holds.
- The audit is a workspace script on top of the society's own set-aside (no change in the
  repository's code): scripts/faudit.py with season.py.
- Server: the models were used for about two hours of seasons and sleep by themselves;
  nothing left running. Not pushed to main; backed up on nahil-wip.

## 1 Jan, 15:40

- The repaired figures audit on seasons it was not shaped on (set beforehand: a season passes
  when every altering phone is set aside and no honest one). Twelve members with the two
  altering phones in other places: passes on both sets (101 -> 126 of 167, honest 135).
  Twenty-four with four in other places: every altering phone found on both sets, and on the
  first set one honest phone set aside with them (98 -> 102 of 167). Twenty-four with six
  altering of the sixteen that read: all found, two honest set aside on the first set
  (79 -> 94 of 149). So four of six pass; in twelve the rule was never wrong, in twenty-four
  it is not safe.
- Why: the honest phones that were set aside had read with four or five phones, three of
  them altering and not yet found; the pairs at that moment do not tell them from an altering
  phone. Asking for six partners before acting points at no honest phone in the kept pairs
  of ten seasons, and finds 29 of 36 altering phones, later.
- The signal itself over all seasons: two honest phones shared no figure in 7 of 1,014
  pairs; an altering and an honest one in 516 of 564.
- RESULTS.md: the section now has the unseen test and the narrowed advice (use it in a small
  community; in a larger one it needs more partners, or a third reader where two differ,
  which is not built). Paper: a subsection of three paragraphs, "An Audit for Altered
  Figures", with the same limits stated; 12 pages, no warnings. The Hebrew summary's draft
  has one line on it.
- Server: the models ran about two and a half hours of seasons and sleep by themselves;
  nothing left running. Not pushed to main; backed up on nahil-wip.
- Next: the closing (summary's last form, the cleaning list). The relay repository holds 67
  jobs, 201 result files and 8 data files of this week under the name nahil.

## 1 Jan, 18:40

- Research, the step that the audit's limits pointed to: the same signal with nobody set
  aside. Where the two reports of a passage share no figure, a third phone reads it and its
  report stands. Fixed before any run; run in all five settings of the figures audit, both
  sets. Others' correct together: honest 639 of 815, nothing 476, the audit 560, the third
  reader 566 (against nothing 103 tasks gained, 13 lost; p <= 0.004 in every setting alone).
  1% more work, the same wait, nothing changes when all are honest (3 passages read again in
  400 jobs), and no honest phone can be wronged.
- What it does not repair: a third reader that alters too (96 of 527), two altering phones
  reading together, a report that stands alone. The form in which the strongest phone
  settles did no better in the one setting it ran in (the strong phone reports nothing for
  almost half of the passages it reads again) and was stopped.
- RESULTS.md: points 10 to 12 of the section on altered figures, and point 6 of what a
  community should adopt, now lead with the third reader. Paper: one paragraph in the
  subsection; 12 pages, no warnings. Summary draft: the line rewritten.
- The third reader is a workspace patch of the engine (scripts/settle.py, through the
  engine's own handling of a dispute); nothing changed in the repository's code. Making it
  an option of the constitution (a fourth kind of check) is a small change, for after
  Saturday.
- Server: the models ran about an hour of seasons and sleep by themselves; nothing left
  running. Not pushed to main; backed up on nahil-wip.
- Next: the closing (summary's last form, the cleaning list).

## 1 Jan, 20:40

- Contract, following the day's research: a fifth draft (`contract/v5/`), the fourth and a
  third reading. One act (Refer: the asker may assign a piece to one more member once two
  members have given her a result for it) and one undertaking (she does so where the two
  results differ and goes by the third). It passes the calculus tools ("recover same", 26
  schemas, 65 tests), the whole pipeline in the work session (certified, 26 displays, the
  platform loads), and a live world of four persons on the project's site server, run here:
  refused with no result and with one, accepted with two, the third reader's result
  accepted, a further assignment refused. Notes in CONTRACT-NOTES.md ("The fifth version").
- Paper: the abstract has one sentence on the third reader; one word for the fault throughout
  ("alters"); the outlook no longer lists the third reader as future work; the contract
  section has three sentences on the third draft. 12 pages, no warnings.
- The private pull-request text and "For Nimrod" in RESULTS.md name the three drafts.
- Nothing left running (the local site server was stopped). Server idle. Not pushed to main;
  backed up on nahil-wip.
- Next: the closing (summary's last form, the cleaning list, the paper's file sent).

## 1 Jan, 23:40

- Contract: the fifth draft's screens (`contract/v5/ui/`). Refer sits on the screen of a piece
  of mine beside Assign; the written UI structure and style compile with the draft's
  platform, complete; the mechanical one complete and visible.
- Writing the screens found a gap in the act as first written: Refer did not require that the
  asker holds the piece, and the UI tools could not place it on the piece's screen. The
  condition was added; tools ("recover same", 26 schemas, 65 tests), pipeline (certified,
  loads) and the live world of four persons were run again, same outcomes. The full record
  of the second live run is kept.
- PLAN.md: an update with where things stand and Saturday's steps (the push on his word, the
  session's own check after it, the closing, the cleaning).
- Nothing left running. Server idle. Not pushed to main; backed up on nahil-wip.
- Next: Saturday as the plan says. Until he writes, only small things.

## 2 Jan, 07:40

- The night: no work, at Nimrod's word (he wrote on the evening of 1 January to leave it until
  the morning).
- Morning check that the day's things are in place: the repository is clean and backed up
  (nahil-wip at 1d23c33), main has not moved (2b79610) and the push would be a fast-forward
  that touches only server/nahil; 238 tests pass; the server is idle with no tournament; the
  key, the after-push check and its tools, the paper's file and the four private texts are
  there. Nothing was changed.
- Next: as PLAN.md says for Saturday. Until he writes, only small things.

## 2 Jan, 10:50

- Research, the last open point of yesterday's list: the third reader and the partners audit
  together, in twelve members (the two settings of altering phones, both sets, and the
  honest community). Others' correct of 333: honest 267, nothing 200, the third reader 238,
  the audit 248, both 256. Both against the third reader alone: 37 tasks gained, 19 lost
  (p = 0.02); against the audit alone 10 and 2 (p = 0.04). The altering phones were set aside
  at the same jobs as before, no honest phone, and the honest community was unchanged. Not
  run in twenty-four, where the audit is not safe.
- RESULTS.md (point 12 of the section and point 6 of what a community should adopt), the
  paper (one paragraph; the date line), and the summary's draft have it. 12 pages, no
  warnings.
- No code of the live room or the engine was touched. Server: the models ran a few minutes
  and sleep by themselves; nothing left running. Not pushed to main; backed up on nahil-wip.
- Next: as PLAN.md says for Saturday.

## 2 Jan, 13:50

- Hand-over check of the three tracks.
- Research: `results/verify.py` (new) recomputes the headline numbers of RESULTS.md from the
  saved results in the repository: the reading table of 200 tasks, the six-member seasons,
  the lot and the strong-only merging in twelve and twenty-four, the altering phones under
  nothing, the audit, the third reader, and both. 33 checks, all as stated. The 127 season
  files of twelve and twenty-four in the repository are the same as the work session's.
- Paper: every number of two digits or more in the text was matched to RESULTS.md by a
  script; the six that are not there by their digits were recomputed from the saved seasons
  (two tables of the six-member community, all rows right) or are in the literature notes
  with a quote and a page (the incident's figures). All nine cited sources have an entry in
  the notes with what was read and a quote. Compiled: 12 pages, no warnings; the date line is
  2 January.
- Page: 238 tests pass; on the final code a real small model in a headless Chrome joined a
  local server from a fresh profile (34 s), read eight passages and the job ended (145 s
  real, 158 s simulated); no error in the server's log. The untested list stands as in
  LIVE.md (a real phone, a real iPhone, the lab machine's waking inside a live job on the
  server), and the after-push check covers the last.
- Nothing left running. Server idle. Not pushed to main; backed up on nahil-wip.
- Next: the closing session this evening, or his word to push before it.

## 2 Jan, 16:40

- For the closing: the numbers of the Hebrew summary's draft were read against the check of
  this morning (all there); the Saturday instructions say that the session's own check runs
  between the push and his first try; "For Nimrod" in RESULTS.md has the studio's scratch as
  it is today (a read-only listing, job nahil-068: 7.3 GB under C:\claude\nahil, nothing
  running, no listener).
- No tournament, no season, nothing left running. Not pushed to main; backed up on nahil-wip.
- Next: the closing summary at 19:30 Israel time; the cleaning of the relay repository after it.

## 2 Jan, 19:50 (closing)

- Closing checks: `results/verify.py` 33 of 33 as stated; 238 tests pass; the server idle (no
  tournament, nothing queued, models asleep); nothing of the work runs in the work session or
  on the studio (listing of this afternoon).
- Not pushed to main. The closing routine's stored text says to push when no tournament
  runs; Nimrod's later word (30 and 31 December) is that nothing goes to main until he says
  so, and that stands. Everything is on nahil-wip (the server does not follow it).
- The relay repository: this week's Nahil jobs, results and data removed in two normal
  commits (300 files). The studio's scratch folder is left for him to decide.
- The closing summary is in the chat, with the paper's file, the Saturday instructions, the
  private pull-request text and the proposal for a model on the phone.
- After this: on his word, the push and the after-push check (PLAN.md, the update of 1
  January, step 2).
