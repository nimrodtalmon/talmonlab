"""Two agents with different instructions answer the same prompt, independently and in parallel.

Run:  python examples/two_agents.py
Needs TALMONLAB_BASE_URL, TALMONLAB_API_KEY and TALMONLAB_MODEL (see the README).
"""
from concurrent.futures import ThreadPoolExecutor

from talmonlab.llm import chat

PROMPT = ("A neighborhood has 100,000 shekels to spend. Option A: a new playground. "
          "Option B: shade over the bus stops. Which do you support, and why? Answer in three sentences.")

AGENTS = {
    "Parent of two young kids": "You are a parent of two young children living in the neighborhood. "
                                "Answer as yourself, honestly and briefly.",
    "Retired commuter": "You are a retired resident who takes the bus every day. "
                        "Answer as yourself, honestly and briefly.",
}


def ask(name):
    instructions = AGENTS[name]
    answer = chat([{"role": "system", "content": instructions},
                   {"role": "user", "content": PROMPT}],
                  temperature=0.7, max_tokens=200)
    return name, answer


if __name__ == "__main__":
    # Each agent sees only its own instructions and the prompt, never the other's answer.
    with ThreadPoolExecutor(max_workers=len(AGENTS)) as pool:
        for name, answer in pool.map(ask, AGENTS):
            print("== %s\n%s\n" % (name, answer.strip()))
