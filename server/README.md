# talmonlab.bgu.ac.il — how the server works

A Windows machine at BGU (132.72.116.76). Ports 80 and 443 are open to the
internet; logging in needs the BGU VPN and Remote Desktop, but day-to-day changes
do not: **the server follows this repo.**

Status: <https://talmonlab.bgu.ac.il/status/> (apps up or down, deployed commit,
last restart, missing secrets, recent log).

## How it works

Every 5 minutes (and at boot) the task `talmonlab-reconcile` runs
[`reconcile.ps1`](reconcile.ps1) as SYSTEM. It pulls this repo into `C:\sites\root`
and then makes the server match it:

- **Home page** (`/`): `index.html` of this repo, served as static files, with section pages in subfolders (`grassroots/`, `contribution-graph/`; shared `style.css`; `aidemocracy/` is self-contained, Hebrew, with its own style). A subfolder name must not clash with an app name.
- **Apps** ([`apps.json`](apps.json)): each is cloned to `C:\sites\<name>` and kept at
  its GitHub version. When the code changes it is reinstalled (Python:
  `requirements.txt` into `.venv`; otherwise the app's `build` script from this
  folder) and restarted. An app that is down is restarted. Each app runs from the
  generated `C:\sites\run-<name>.ps1` as the boot-time task `<name>-run`, listening
  only on 127.0.0.1:`port`. An app removed from `apps.json` is stopped (its files stay).
- **Caddy** (Windows service `caddy`) is the only thing facing the internet. It gets
  the HTTPS certificate by itself and routes `/<name>/…` to each app with the prefix
  stripped, so an app sees `/` but must link with its prefix (BGULAB: `BASE_PATH`;
  the GLP pages use relative links). The Caddyfile is generated from `apps.json`
  and checked before Caddy is restarted.
- **Private pages** (`/p/<folder>/`): static pages from a private repo, cloned to
  `C:\sites\privroot\p` and kept at its GitHub version; no directory listing, not on
  the status page, so a page is reachable only by its address. The repo's address and a
  read-only token are in `C:\sites\secrets\private.ps1` (`$env:PRIVATE_REPO`,
  `$env:PRIVATE_TOKEN`); without that file nothing happens. The folder `p` is reserved.
- **Logs**: `C:\sites\logs\reconcile.log` and `C:\sites\logs\<name>.log`.
- **Secrets** never enter this repo: `C:\sites\secrets\<name>.ps1` (lines like
  `$env:KEY = '...'`), readable only by Administrators and SYSTEM. An app lists the
  names it needs under `secrets`; the status page shows the missing ones.

## Add an app

Add an entry to `apps.json` and push; it is live at `/<name>` within about 5 minutes.

```json
{ "name": "demo", "repo": "https://github.com/nimrodtalmon/demo.git", "port": 4401,
  "env": { "BASE_PATH": "/demo" },
  "start": ".\\.venv\\Scripts\\uvicorn app:app --host 127.0.0.1 --port 4401" }
```

- `start` runs in the app's folder (or `workdir`); it must listen on 127.0.0.1:`port`.
- `branch` (optional): follow that branch alone, in a shallow clone, as for big repositories. (`/gas` and `/gasweb`, GAS and GAS on the web from nimrodtalmon/GLP, were removed on 2026-11-15: GAS now lives in Udi's GLP repo, at peoplesweb.org.) A change of `repo` or `branch` moves the old clone aside (`<name>.old-<time>`) and clones afresh.
- `aliases` (optional): old names of the app; `/<alias>/…` redirects to `/<name>/…` (GAS was `/glp`, then `/gas2`).
- Ports in use: 4101 lab, 4201 cdw, 4601 gasrelay (the relay of GAS phones not near each other, server/gasrelay); 4401 and 4501 were the first GAS and its web version, 4701 its downloads (4501 was also udpcheck, which showed that inbound UDP never reaches talmonlab through BGU's network; Caddy still runs without HTTP/3). 4801 cgraph (Contribution Graph, repo nimrodtalmon/cgraph; Python standard library only, data in `C:\sites\cgraph-data`). 5001 gcv (GCV, Grassroots Contracts Verifier: Lean-verified properties of grassroots contracts, repo nimrodtalmon/GFV, `app/server.py`, Python standard library only; on first start it downloads Lean 4.32 into `C:\sites\gcv-data` and builds each contract's Lean project there; alias /gfv, its old name on port 4901). 5101 and 5201 were GAS and GAS on the web until 2026-11-15 (5101 gas2 (GAS2: every contract of Udi's GLP main down the cascade to a mini-app of the Grassroots Super-App, with live runs; the GLP fork's branch GAS2, `servers/gas2/server.py`, Python standard library only, plus Git, Dart and Git's bash with perl; it keeps two working copies of GLP main in `C:\sites\gas2-data` and rebuilds hourly). 5201 gas2web (GAS2 on the web, for iPhones: each person's super-app on the server, over the relay; the same branch, `servers/gas2/device/bin/web.dart`, the device tree of gas2's live build, data in `C:\sites\gas2web-data`)). 5301 ben (Ben's drawing kit for the benanimation puppet project: phone uploads of drawings, one per part; repo nimrodtalmon/benanimation, `ben-app/server.py`, Python standard library only, data in `C:\sites\ben-data`, uploads need the family key). 5401 agora (AI-Agora simulator and replay, repo nimrodtalmon/aiagora, `web/server.py`, standard library plus numpy/scipy from its requirements.txt). 5501 steer (Steer: a living fund split kept on course by scarce human attention; this repo, `server/steer/server.py`, Python standard library only, data in `C:\sites\steer-data`). 5601 uiagents (real GLP agents for the Grassroots UI layer's web demo, /grassroots/ui/?real=1: each person the miniapp agent of a real app; the GLP fork's branch ui-agents, `servers/uiagents/bin/server.dart`, plain Dart, no data kept). 5701 appbot (the Grassroots Bot: a person on the Grassroots network whose person is a script, which phones far apart meet through gasrelay; the GLP fork's branch appbot-deploy, `servers/appbot/bin/appbot.dart`, plain Dart, its Windows libsodium on the branch, its key and state in `C:\sites\appbot-data`; /appbot/ says how it is). 5801 baby (a shared list of possible baby names; this repo, `server/baby/server.py`, Python standard library only, data in `C:\sites\baby-data`). 5901 llm: a local language model for the other apps (this repo, `server/llm/server.py`, Python standard library only). It runs llama.cpp's llama-server on 127.0.0.1:5902 (no Caddy route: this machine only; OpenAI-style API at `http://127.0.0.1:5902/v1/chat/completions`), Qwen3.6 35B-A3B Q4_K_M, 24 threads, 4 slots of 16k tokens, below-normal priority, files in `D:\bench-data`. A second model, `qwen3.6-35b-a3b-uncensored` (the same model with its refusals removed: huihui-ai's abliteration, GGUF mradermacher/Huihui-Qwen3.6-35B-A3B-abliterated-GGUF Q4_K_M, in `D:\bench-data\models-uncensored`, downloaded once at start), runs in its own llama-server on 127.0.0.1:5903 with the same flags, started by the first request that names it and stopped after 30 minutes without requests; requests and the chat page pick a model with `model`, and its log is `llama-server-uncensored.log`. /llm/ is a small chat page (`server/llm/index.html`), /llm/status a plain-text status, /llm/api/info model and live numbers; the rest of /llm/api/ needs a user's key: each line of `llm-key.txt` in a folder of the private pages is `KEY NAME [PASSWORD-HASH]` (no key file: everyone is refused); a new user is a new line. Sign-in with name and password (`pbkdf2_sha256$rounds$salt$hex`) returns the key; failed tries are slowed and limited per address. Self sign-up: `llm-signup.txt` beside it holds the lab's shared password hash; signing in with a new name and that password makes the account (`D:\bench-data\users\<name>\account.json`, with its key). Per user, kept only on the server in `D:\bench-data\users\<name>`: their instructions (added at the start of every conversation) and their chats. API calls are recorded in `D:\bench-data\calls.db` (`server/llm/calls.py`) and shown at /llm/calls/: each member sees, downloads and deletes their own, the owner (`OWNER` in server.py, by the key in `llm-key.txt`) everyone's. The owner's calls are always recorded, other members' only while "Record everyone" on that page is on (off at first). Nimrod's private link carries his key. Programs use the OpenAI-compatible API at `https://talmonlab.bgu.ac.il/llm/v1` (`/models`, `/chat/completions`, Authorization: Bearer <user's key>, model `qwen3.6-35b-a3b`, answers up to 4096 tokens, thinking off unless asked, requests wait up to 5 minutes for one of the 4 slots; sampling settings temperature, top_p, top_k, min_p, repeat_penalty, seed, stop, and `think`); /llm/help/ explains the settings and the API (`server/llm/help.html`); in the chat each user's settings are kept in their `settings.json`; the lab's Python package for it is in `py/` (`talmonlab.llm.chat`). 6001 was gbot, the Grassroots Bot, until 2026-12-14: BGU's network drops the UDP replies it needs, so it runs on the studio desktop instead. 6101 crowd (a live wisdom-of-crowds guess for talks: phones at /crowd/?r=<round> guess how many candies are in a jar, a slide reads /crowd/api/stats (CORS open); this repo, `server/crowd/server.py`, Python standard library only, data in `C:\sites\crowd-data`). 6201 nahil (Nahil: a community swarm of small models, stage 0: six simulated phones, each a real phone-size model, a shared board, swappable work constitutions and a tournament between them; this repo, `server/nahil/server.py`, Python standard library only; design in `server/nahil/DESIGN.md`; it runs three llama-servers of its own on 127.0.0.1:6202 to 6204 (Qwen3.5 0.8B, Gemma 4 E2B, Qwen3.5 4B; 6 threads each, below-normal priority, started on the first job and stopped after 30 idle minutes), reusing the llm app's llama-server.exe; model files, jobs, cache and results in `C:\sites\nahil-data`; members sign in with their llm accounts; the llm app kills every llama-server.exe when it starts, so a Nahil job in flight then fails and the next one wakes the models again). Take the next free hundred.
- Only an app that needs secrets requires one login, to write `C:\sites\secrets\<name>.ps1`.
- The first run of a heavy app (e.g. CDW downloads models) can take several minutes.

## One-time setup

Caddy as a service, Git, Python, Dart in `C:\tools\dart-sdk`, then
[`bootstrap.ps1`](bootstrap.ps1). Notes: interactive PowerShell blocks scripts
(run `Set-ExecutionPolicy Bypass -Scope Process -Force` first in a window);
Windows Defender flags `dart compile exe` output, so GAS runs with `dart bin\server.dart`.
