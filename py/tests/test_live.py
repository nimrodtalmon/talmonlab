"""Live smoke test: reaches the real server with your own settings.

Runs only when TALMONLAB_API_KEY is set:  python -m pytest -m live -v
"""
import os
import time
from concurrent.futures import ThreadPoolExecutor

import pytest

import talmonlab.llm as llm

pytestmark = [pytest.mark.live,
              pytest.mark.skipif(not os.environ.get("TALMONLAB_API_KEY"),
                                 reason="set TALMONLAB_BASE_URL, TALMONLAB_API_KEY, TALMONLAB_MODEL")]


def test_model_is_listed():
    assert os.environ["TALMONLAB_MODEL"] in llm.list_models()


def test_one_answer():
    answer = llm.chat([{"role": "user", "content": "Reply with the single word: ready"}],
                      temperature=0, max_tokens=10)
    assert "ready" in answer.lower()


def test_two_at_once():
    def ask(i):
        return llm.chat([{"role": "user", "content": "Reply with the number %d and nothing else." % i}],
                        temperature=0, max_tokens=10)
    t0 = time.time()
    with ThreadPoolExecutor(max_workers=2) as pool:
        answers = list(pool.map(ask, [1, 2]))
    print("two requests together took %.1f s" % (time.time() - t0))
    assert "1" in answers[0] and "2" in answers[1]
