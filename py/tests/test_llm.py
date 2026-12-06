"""Mocked tests: no network, no real key."""
import json

import pytest

try:  # newer openai releases use httpx2, older ones httpx
    import httpx2 as httpx
except ImportError:
    import httpx
from openai import OpenAI

import talmonlab.llm as llm

BASE = "https://example.test/llm/v1"
FAKE_KEY = "test-key-not-real-0000"


@pytest.fixture(autouse=True)
def clean(monkeypatch):
    for v in ("TALMONLAB_BASE_URL", "TALMONLAB_API_KEY", "TALMONLAB_MODEL"):
        monkeypatch.delenv(v, raising=False)
    llm._cache.clear()
    yield
    llm._cache.clear()


def configure(monkeypatch):
    monkeypatch.setenv("TALMONLAB_BASE_URL", BASE)
    monkeypatch.setenv("TALMONLAB_API_KEY", FAKE_KEY)
    monkeypatch.setenv("TALMONLAB_MODEL", "qwen3.6-35b-a3b")


def fake_server(monkeypatch, handler):
    """Route the OpenAI client to handler(request) -> httpx.Response; collect the requests."""
    seen = []

    def wrapped(request):
        seen.append(request)
        return handler(request)

    def make(base_url, api_key):
        return OpenAI(base_url=base_url, api_key=api_key, max_retries=0,
                      http_client=httpx.Client(transport=httpx.MockTransport(wrapped)))
    monkeypatch.setattr(llm, "_make_client", make)
    return seen


def completion(text):
    return httpx.Response(200, json={
        "id": "x", "object": "chat.completion", "created": 0, "model": "qwen3.6-35b-a3b",
        "choices": [{"index": 0, "finish_reason": "stop",
                     "message": {"role": "assistant", "content": text}}],
        "usage": {"prompt_tokens": 1, "completion_tokens": 1, "total_tokens": 2}})


# configuration

def test_import_works_without_settings():
    import importlib
    importlib.reload(llm)  # no environment variables set: importing must not fail


def test_missing_settings_named_clearly():
    with pytest.raises(llm.ConfigError) as e:
        llm.chat([{"role": "user", "content": "hi"}])
    msg = str(e.value)
    for v in ("TALMONLAB_BASE_URL", "TALMONLAB_API_KEY", "TALMONLAB_MODEL"):
        assert v in msg


def test_one_missing_setting(monkeypatch):
    configure(monkeypatch)
    monkeypatch.delenv("TALMONLAB_MODEL")
    with pytest.raises(llm.ConfigError, match="TALMONLAB_MODEL") as e:
        llm.chat([{"role": "user", "content": "hi"}])
    assert "TALMONLAB_API_KEY" not in str(e.value)


def test_bad_base_url(monkeypatch):
    configure(monkeypatch)
    monkeypatch.setenv("TALMONLAB_BASE_URL", "talmonlab.bgu.ac.il/llm/v1")
    with pytest.raises(llm.ConfigError, match="https://"):
        llm.chat([{"role": "user", "content": "hi"}])


def test_settings_read_at_call_time(monkeypatch):
    seen = fake_server(monkeypatch, lambda r: completion("ok"))
    configure(monkeypatch)
    llm.chat([{"role": "user", "content": "hi"}])
    monkeypatch.setenv("TALMONLAB_MODEL", "other-model")
    llm.chat([{"role": "user", "content": "hi"}])
    assert json.loads(seen[-1].content)["model"] == "other-model"


# messages and the request

def test_request_shape_and_answer(monkeypatch):
    seen = fake_server(monkeypatch, lambda r: completion("Guilty, on balance."))
    configure(monkeypatch)
    msgs = [{"role": "system", "content": "You are a simulated juror."},
            {"role": "user", "content": "Assess this evidence independently."}]
    answer = llm.chat(msgs, temperature=0.7, max_tokens=50)
    assert answer == "Guilty, on balance."
    req = seen[0]
    assert str(req.url) == BASE + "/chat/completions"
    assert req.headers["authorization"] == "Bearer " + FAKE_KEY
    body = json.loads(req.content)
    assert body["messages"] == msgs
    assert body["model"] == "qwen3.6-35b-a3b"
    assert body["temperature"] == 0.7 and body["max_tokens"] == 50


def test_optional_arguments_left_out(monkeypatch):
    seen = fake_server(monkeypatch, lambda r: completion("ok"))
    configure(monkeypatch)
    llm.chat([{"role": "user", "content": "hi"}], model="another")
    body = json.loads(seen[0].content)
    assert body["model"] == "another"
    for k in ("temperature", "max_tokens", "top_p", "top_k", "min_p", "repeat_penalty", "seed", "stop", "think"):
        assert k not in body


def test_tuning_settings_sent(monkeypatch):
    seen = fake_server(monkeypatch, lambda r: completion("ok"))
    configure(monkeypatch)
    llm.chat([{"role": "user", "content": "hi"}], temperature=0.9, top_p=0.95, top_k=20, min_p=0.1,
             repeat_penalty=1.1, seed=7, stop=["\n"], think=True, max_tokens=64)
    body = json.loads(seen[0].content)
    assert body["top_p"] == 0.95 and body["seed"] == 7 and body["stop"] == ["\n"]
    assert body["top_k"] == 20 and body["min_p"] == 0.1 and body["repeat_penalty"] == 1.1
    assert body["think"] is True and body["max_tokens"] == 64


def test_messages_not_changed(monkeypatch):
    fake_server(monkeypatch, lambda r: completion("ok"))
    configure(monkeypatch)
    msgs = [{"role": "user", "content": "hi", "name": "alice"}]
    llm.chat(msgs)
    assert msgs == [{"role": "user", "content": "hi", "name": "alice"}]


@pytest.mark.parametrize("bad", [
    [], "hi", [{"role": "user"}], [{"role": "robot", "content": "x"}], [{"role": "user", "content": 3}], ["hi"],
])
def test_bad_messages(monkeypatch, bad):
    configure(monkeypatch)
    with pytest.raises(ValueError):
        llm.chat(bad)


# errors

def test_auth_error_is_clear_and_hides_key(monkeypatch):
    fake_server(monkeypatch, lambda r: httpx.Response(
        401, json={"error": {"message": "Invalid or missing API key.", "type": "invalid_api_key"}}))
    configure(monkeypatch)
    with pytest.raises(llm.AuthError) as e:
        llm.chat([{"role": "user", "content": "hi"}])
    assert "TALMONLAB_API_KEY" in str(e.value)
    assert FAKE_KEY not in str(e.value)


def test_unknown_model(monkeypatch):
    fake_server(monkeypatch, lambda r: httpx.Response(
        404, json={"error": {"message": "Unknown model", "type": "model_not_found"}}))
    configure(monkeypatch)
    with pytest.raises(llm.ConfigError, match="TALMONLAB_MODEL"):
        llm.chat([{"role": "user", "content": "hi"}])


def test_busy(monkeypatch):
    fake_server(monkeypatch, lambda r: httpx.Response(
        429, json={"error": {"message": "busy", "type": "rate_limit_exceeded"}}))
    configure(monkeypatch)
    with pytest.raises(llm.ServerBusyError):
        llm.chat([{"role": "user", "content": "hi"}])


def test_list_models(monkeypatch):
    fake_server(monkeypatch, lambda r: httpx.Response(200, json={
        "object": "list", "data": [{"id": "qwen3.6-35b-a3b", "object": "model", "created": 0,
                                    "owned_by": "talmonlab"}]}))
    configure(monkeypatch)
    assert llm.list_models() == ["qwen3.6-35b-a3b"]
