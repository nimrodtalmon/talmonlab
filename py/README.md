# talmonlab

Python tools for the Digital Cooperation Lab. `talmonlab.llm` calls the lab's language model, the
same one behind the chat page at https://talmonlab.bgu.ac.il/llm/, from your own computer, with your
own key. Use it for independent agents, multi-round discussions, voting and other experiments: each
call sends the messages you give it and returns the answer. Your experiment keeps its own agents,
histories and rules.

## 1. Get your key

Sign in at https://talmonlab.bgu.ac.il/llm/ with your name (for example your last name, in small
letters) and the lab password; the first time, this makes your account. Then open the settings (the
gear at the bottom left) and look under **For programs**: it shows the base URL, the model ID and your
key. Keep the key to yourself: it is your identity on the server.

## 2. Install

```
git clone https://github.com/nimrodtalmon/talmonlab
cd talmonlab/py
python -m pip install -e .
```

Python 3.9 or newer. This installs the `openai` package as well.

## 3. Configure

Three environment variables. Put your key where the example says `<your key>`.

Windows PowerShell, for the current window:

```
$env:TALMONLAB_BASE_URL = "https://talmonlab.bgu.ac.il/llm/v1"
$env:TALMONLAB_API_KEY  = "<your key>"
$env:TALMONLAB_MODEL    = "qwen3.6-35b-a3b"
```

To keep them for new windows too, run once (then open a new window):

```
[Environment]::SetEnvironmentVariable("TALMONLAB_BASE_URL", "https://talmonlab.bgu.ac.il/llm/v1", "User")
[Environment]::SetEnvironmentVariable("TALMONLAB_API_KEY", "<your key>", "User")
[Environment]::SetEnvironmentVariable("TALMONLAB_MODEL", "qwen3.6-35b-a3b", "User")
```

macOS or Linux, for the current terminal (add the same lines to `~/.zshrc` or `~/.bashrc` to keep them):

```
export TALMONLAB_BASE_URL="https://talmonlab.bgu.ac.il/llm/v1"
export TALMONLAB_API_KEY="<your key>"
export TALMONLAB_MODEL="qwen3.6-35b-a3b"
```

The settings are read on the first call, so `import talmonlab` works before they are set.

## 4. First call

```python
from talmonlab.llm import chat

answer = chat(
    [
        {"role": "system", "content": "You are a simulated juror."},
        {"role": "user", "content": "Assess this evidence independently."},
    ],
    temperature=0.7,
)
print(answer)
```

`chat(messages, model=None, temperature=None, max_tokens=None)` returns the answer's text.
`messages` is the whole conversation the model should see, as a list of
`{"role": "system" | "user" | "assistant", "content": "..."}`. Nothing is remembered between calls:
for a multi-round discussion, append each answer to your own history and send it again.

### Tuning

`chat()` also takes `top_p`, `top_k`, `min_p`, `repeat_penalty`, `seed`, `stop` and `think`
(keyword-only). In short:

| setting | default | what it does |
|---|---|---|
| `temperature` | 0.7 | 0: steady, repeatable answers; around 1: more varied ones |
| `top_p` | 0.9 | keep only the most likely words whose chances add up to this share |
| `top_k` | 40 | keep only this many most likely words (0 = no limit) |
| `min_p` | 0.05 | drop words far less likely than the best one |
| `repeat_penalty` | 1.0 | above 1, fewer repeated phrases |
| `max_tokens` | 1024 | longest answer, in tokens (at most 4096) |
| `seed` | random | the same seed, settings and messages usually give the same answer |
| `think` | off | let the model reason step by step first (slower) |

The full explanation, with advice for experiments, is at https://talmonlab.bgu.ac.il/llm/help/.
For experiments, record every setting you use: agents from one model stay correlated even at a high
temperature.

Errors are clear: `ConfigError` (a setting is missing or wrong), `AuthError` (the key was not
accepted), `ServerBusyError` (the model stayed busy too long), all subclasses of `TalmonlabError`.
Messages never include your key.

## 5. Example: two agents, same prompt

```
python examples/two_agents.py
```

Two agents with different instructions answer the same question about a neighborhood budget, at the
same time, each without seeing the other's answer.

## 6. Tests

```
python -m pip install -e ".[test]"
python -m pytest            # mocked tests: no network, no key
python -m pytest -m live -v # live smoke test with your settings: lists models, one answer, two at once
```

## What to expect from the server

- Two models, both Qwen3.6 35B-A3B (open weights), 4-bit, running on talmonlab's CPUs at BGU with
  llama.cpp: `qwen3.6-35b-a3b`, always loaded, and `qwen3.6-35b-a3b-uncensored`, the same model with
  its refusals removed (huihui-ai's abliteration). The uncensored one wakes on its first request (that
  answer takes about a minute more) and sleeps after 30 minutes without requests. Choose with
  `TALMONLAB_MODEL` or `chat(..., model=...)`.
- Speed: about 10 tokens per second per answer; a short answer takes a few seconds.
- At most 4 answers per model are written at once, for everyone together (the chat page included). Further
  requests wait in line for up to 5 minutes, then fail with `ServerBusyError`. For big experiments,
  run at most 4 requests in parallel and prefer nights.
- An answer is at most 4096 tokens (1024 if you do not set `max_tokens`). A conversation can hold
  about 16,000 tokens.
- The model's step-by-step "thinking" is off, to keep answers fast.
- Calls through this package may be recorded on the server: messages, settings, answer and times. You
  can see, search, download (JSONL) and delete yours at https://talmonlab.bgu.ac.il/llm/calls/;
  Nimrod can see everyone's. Do not send anything you would not want recorded.

Any OpenAI-compatible client works with the same base URL, key and model ID.
