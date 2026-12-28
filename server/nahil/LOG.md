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
