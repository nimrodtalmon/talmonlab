# Nahil, stage 0: the swarm in a box

Nahil (Hebrew for swarm) is a shared agent for a group: each member's phone runs a small
language model, and the phones split a job, check one another and return one answer.
In stage 0 the phones are simulated on the lab's server, each with a real phone-size model.
The design is in [DESIGN.md](DESIGN.md).

This app is the page at `/nahil/`: members sign in with the lab's accounts (those of the
llm app), ask a question, and watch the board live; the owner runs tournaments between
work constitutions.

## Run

    python server.py 6201

Python 3.9 or later, standard library only. It listens on 127.0.0.1 only; the proxy serves
it at `/nahil/` with the prefix stripped, so the page uses relative links.

Environment:

- `DATA`: the data folder (default `./data`).
- `NAHIL_FAKE=1`: for local runs and tests. No llama-server is started, the core's
  `FakeModel` answers, any non-empty `X-Key` signs in and is the member's name (`Nimrod`
  is the owner), and the page asks for a name only.
- `NAHIL_LLM_APP`: where the accounts app listens (default `http://127.0.0.1:5901`).

Local try: `NAHIL_FAKE=1 DATA=/tmp/nahil python server.py 6201`, then open
`http://127.0.0.1:6201/`.

## Ports

- `<port>`: this app.
- `<port>+1`, `+2`, `+3`: one llama-server per model of `nahil.phones.MODELS`, in its
  order (weak, mid, strong), each with `-t 12 -np 4 -c 32768` (8,192 tokens per slot), at below-normal priority.
  Nothing is downloaded or started at boot. The first job, tournament or `api/warm` does
  it in the background; all three are stopped after 30 minutes with no model call.

## Agent keys

`agents.json` lists agents that may use this app without a lab account: a name, the SHA-256 of the
agent's key, and whether it may start and stop tournaments. The key itself is never in the repo and
works only here (not in the llm app). To revoke an agent, delete its entry and push.

## Endpoints

`POST api/chat` (agents only): raw calls to the phone-size models, `{"calls": [{model, messages, max_tokens, seed, temperature}]}`, at most 16, answered in order and cached. For driving experiments from outside.


All replies are JSON in UTF-8 unless noted. A member's key goes in the header `X-Key`; it is
checked with the llm app (`/api/me`) and remembered for 5 minutes. Errors are
`{"error": "..."}` with a 4xx or 5xx code.

| Method and path | Who | What |
|---|---|---|
| `GET /` | anyone | the page |
| `GET status` | anyone | plain text: models' phases, queue, last error, notes |
| `GET api/state` | anyone | phones, models' phases, presets (`describe` and `fields`), queue length, whether a job or a tournament runs, limits |
| `GET api/tournament` | anyone | `running`, `done`, `total`, `row`, `error`, `results` (the saved file without its list of single jobs; `?full=1` gives all of it) |
| `GET api/me` | member | `name`, `owner`, and the member's simulated `member` and `phone` |
| `POST api/ask` | member | `{kind: "read" or "opinion", question, docs: [{title, text}], constitution}` gives `{id}`. Limits: question 2,000 characters, 40 documents, 60,000 characters of documents, 20 waiting jobs per member |
| `GET api/job/<id>?since=<n>` | member | `status`, `entries` from n on, `next`, `outcome` when ended, `position` in the queue (0: running), `may_stop`, `error` |
| `POST api/job/<id>/stop` | see below | stops a waiting or running job |
| `GET api/jobs` | member | the 30 most recent jobs of all members |
| `POST api/warm` | member | starts the model servers |
| `POST api/tournament/start` | owner | `{read: n, opinion: n, seed, constitutions: [names] or null}`; up to 60 and 80 tasks. The preset `alone` is left out of the list: the tournament always runs it as its baseline |
| `POST api/tournament/stop` | owner | stops it after its current job |

A job may be stopped by the member who asked, by the owner, and by any member when the
job's constitution has `stop == "any_member"`.

One job runs at a time. The next one is the oldest waiting job of the member who has
received the least work so far (the sum of `work_s` of their ended jobs): equal shares.
A tournament lets members' jobs go first between its own jobs.

## Data folder

- `jobs/<id>.json`: every ended job with its board and outcome.
- `members.json`: members in order of first appearance (member i gets phone i mod 6).
- `tournament.json`: the last tournament's results. `cache.db`: its model replies.
- `models/<model id>/`: the GGUF files, with `complete.txt` when a download is whole.
- `llama/`: llama-server, if the llm app's copy (`D:\bench-data\llama`) is not there.
- `llama-<model id>.log`, `llama-<model id>.pid`: each model server's log and process id.

Jobs that wait or run when the app restarts are lost; ended jobs are kept.

## Tests

    python -m unittest discover -s tests -p "test_server*.py"

They start the server on a free port with `NAHIL_FAKE=1` and a temporary data folder and
use it over HTTP. On Linux a second part runs the server without `NAHIL_FAKE`
against a stand-in llama-server and a stand-in accounts app.
