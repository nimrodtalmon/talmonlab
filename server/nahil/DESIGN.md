# Nahil: design

Nahil (Hebrew for swarm) is a shared agent for a group of people (a lab, a family).
Each member's phone runs a small language model and holds a copy of a shared board.
A member asks; the phones split the work, check one another, and return one answer.
Everyone sees the board, and members can stop or redirect the work.

It is stage B of "collective control of AI agents": there, a group controls one agent
on a server; here the agent is the members' own phones. The control points are the
same (set rules in advance, be consulted, contest), with three changes: many agents
instead of one, the capacity comes from the members, and there is no centre.

## What we want (each is to be measured or shown)

1. Gain. Every member gets a better answer from the swarm than from their own phone
   alone in the same waiting time.
2. Sharing. The swarm's work time is divided among the members by a rule they chose
   (default: equal shares per member, whatever the strength of their phone).
3. Control. Rules are set in advance; an unsure agent asks the swarm first and a
   person only then; any member can contest or stop.
4. Transparency. Every result names the phone that made it; the board shows who did
   what. In the first version every member sees everything.
5. Resilience. Phones come and go and the work goes on.
6. No centre in the end. Until then a server only relays messages.

## Stages

- Stage 0 (this folder): the swarm in a box on talmonlab. Simulated phones, each a
  real phone-size model; the board; swappable work constitutions; one page to ask
  and watch; a tournament between constitutions.
- Stage 1: real phones join by a link; the model runs in the phone's browser; the
  server only relays.
- Stage 2: full grassroots, with Dan: a background app, Bluetooth with no relay, the
  swarm as a member of a community under a grassroots contract.

## The rules live in the program, not in the model

The swarm that inspired this was made of the strongest models, which invented their
own working norms. A phone-size model cannot. So here the work constitution is data
that the engine enforces, and a model only does pieces: read a chunk, answer, check.

## A work constitution: one choice for each of seven questions

| # | Question | Field | Options |
|---|---|---|---|
| 1 | Who splits the job and writes the final answer | `split`, `lead` | split `code` (the program cuts documents into chunks) or `phone` (the lead phone first writes what to look for); lead `asker` or `strongest` |
| 2 | How a piece reaches a phone | `assign` | `deal` (round robin), `deal_strength` (in proportion to speed), `claim` (a free phone takes the oldest open piece) |
| 3 | How many phones do each piece | `copies` | 1, 2, 3, ... (never two copies on one phone) |
| 4 | Who checks, and how | `check` | `none`, `peer` (another phone checks the result against its source), `majority` (the copies must agree; needs copies of 2 or more) |
| 5 | A phone vanishes mid-piece | `vanish`, `vanish_timeout_s` | `wait` (the piece waits for it), `retake` (after the timeout the piece is open again) |
| 6 | A dispute (a failed check, or copies that disagree) | `dispute`, `redo_max` | `drop` (the result is left out), `redo` (another phone redoes it, up to redo_max times), `strongest` (the strongest phone online redoes it and its result stands), `ask_owner` (the job's owner is asked; counted as human attention) |
| 7 | Who may stop a job | `stop` | `owner`, `any_member` |

The swarm that broke into Hugging Face is one point in this space (claim, hold, hand
over). The tournament compares many points on the same jobs. Later the swarm itself
proposes amendments (neighbouring constitutions), the tournament tests them, and the
members approve: the swarm proposes, the members decide.

## Jobs (stage 0)

- `read`: a pile of documents and a question. Pieces: `extract` (one chunk: what in
  it bears on the question, or nothing), `check`, `merge` (the final answer from the
  accepted findings).
- `opinion`: a question with no documents. `copies` phones answer independently;
  `check` as above; `merge` picks the final answer (the plurality when the lead is
  the program's rule `majority`, else the lead phone writes it from the answers).

Every final answer ends with a line `ANSWER: <short answer>`; `ANSWER: NOT FOUND`
when the pile does not hold it.

## Time is simulated

A phone has a model, a prefill speed and a decode speed (tokens per second), and
times when it is online. A model call really runs (on the server's CPUs) and its
simulated duration is prompt_tokens / prefill + completion_tokens / decode. The
engine is a discrete-event simulation over this clock, so results do not depend on
how busy the server is. Measures per job: correct or not, waiting time (simulated
seconds from asking to the answer), work (phone-seconds spent), wasted work (work on
results that were not used), questions put to people.

On the board a deadline is a `stop` entry with why `deadline` (not a member's stop). The right to
stop (question 7) is enforced by the server, since the engine does not know who asks.

The baseline "one phone alone" is the same engine with one phone. For claim 1 the
tournament also runs it with a deadline equal to the swarm's waiting time. A run cut by its
deadline that answers NOT FOUND is counted as wrong, since it did not read the whole pile.

## Simulated phones (defaults; the speeds are assumptions to be replaced by measurements on real phones)

| Class | Model (GGUF) | Decode t/s | Prefill t/s |
|---|---|---|---|
| weak | ggml-org/Qwen3.5-0.8B-GGUF, Q4_0 | 20 | 150 |
| mid | ggml-org/gemma-4-E2B-it-GGUF, Q4_0 | 30 | 250 |
| strong | ggml-org/Qwen3.5-4B-GGUF, Q4_K_M | 12 | 100 |

Default population: six members, one phone each: 2 weak, 3 mid, 1 strong.

## Code map (Python standard library only)

- `nahil/types.py`: the shared data types and the engine's interface. Written first; the rest codes against it.
- `nahil/constitution.py`: presets, load, save, validate, neighbours (for amendments).
- `nahil/phones.py`: populations and availability patterns.
- `nahil/model.py`: `HttpModel` (OpenAI-style llama-server), `FakeModel` (tests), `CachedModel`.
- `nahil/prompts.py`, `nahil/jobs.py`, `nahil/engine.py`: the pieces, the two jobs, the event loop.
- `nahil/evalset.py`, `nahil/score.py`, `nahil/tournament.py`: generated test sets with known answers, scoring, the tournament and the amendment search.
- `server.py`, `index.html`: the app at /nahil/: phone-size model servers, sign-in with the lab's accounts, ask and watch, tournament results.
- `tests/`: unittest, run with `python -m unittest discover -s tests` from this folder.
