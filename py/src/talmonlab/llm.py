"""Call the lab's language model on talmonlab.

    from talmonlab.llm import chat
    answer = chat([
        {"role": "system", "content": "You are a simulated juror."},
        {"role": "user", "content": "Assess this evidence independently."},
    ], temperature=0.7)

Settings come from three environment variables, read on the first call (not on import):
    TALMONLAB_BASE_URL   e.g. https://talmonlab.bgu.ac.il/llm/v1
    TALMONLAB_API_KEY    your own key (chat page -> settings -> For programs)
    TALMONLAB_MODEL      e.g. qwen3.6-35b-a3b

Each call is independent: pass the whole conversation you want the model to see.
Experiments keep their own agents, histories and rules; this module only sends messages.
"""
import os
import threading

__all__ = ["chat", "list_models", "TalmonlabError", "ConfigError", "AuthError", "ServerBusyError"]

ROLES = ("system", "user", "assistant")


class TalmonlabError(Exception):
    """Any error from talmonlab.llm."""


class ConfigError(TalmonlabError):
    """A setting is missing or malformed."""


class AuthError(TalmonlabError):
    """The server did not accept the API key."""


class ServerBusyError(TalmonlabError):
    """The server was busy for too long; try again later."""


_lock = threading.Lock()
_cache = {}  # (base_url, api_key) -> client


def _settings():
    base = os.environ.get("TALMONLAB_BASE_URL", "").strip()
    key = os.environ.get("TALMONLAB_API_KEY", "").strip()
    model = os.environ.get("TALMONLAB_MODEL", "").strip()
    missing = [n for n, v in (("TALMONLAB_BASE_URL", base), ("TALMONLAB_API_KEY", key),
                              ("TALMONLAB_MODEL", model)) if not v]
    if missing:
        raise ConfigError("Missing setting%s: %s. Set %s as environment variable%s; see the README."
                          % ("s" if len(missing) > 1 else "", ", ".join(missing),
                             "them" if len(missing) > 1 else "it", "s" if len(missing) > 1 else ""))
    if not base.startswith(("http://", "https://")):
        raise ConfigError("TALMONLAB_BASE_URL must start with https:// (got something else).")
    return base.rstrip("/"), key, model


def _make_client(base_url, api_key):
    """Build the OpenAI client. Separate so tests can replace it."""
    from openai import OpenAI
    return OpenAI(base_url=base_url, api_key=api_key, timeout=900, max_retries=2)


def _client():
    base, key, model = _settings()
    with _lock:
        c = _cache.get((base, key))
        if c is None:
            c = _cache[(base, key)] = _make_client(base, key)
    return c, model


def _check_messages(messages):
    if not isinstance(messages, (list, tuple)) or not messages:
        raise ValueError("messages must be a non-empty list of {'role': ..., 'content': ...} dicts.")
    out = []
    for i, m in enumerate(messages):
        if not isinstance(m, dict) or "role" not in m or "content" not in m:
            raise ValueError("messages[%d] must be a dict with 'role' and 'content'." % i)
        if m["role"] not in ROLES:
            raise ValueError("messages[%d]['role'] must be one of %s, not %r." % (i, ", ".join(ROLES), m["role"]))
        if not isinstance(m["content"], str):
            raise ValueError("messages[%d]['content'] must be a string." % i)
        out.append({"role": m["role"], "content": m["content"]})
    return out


def _translate(e):
    """Turn openai errors into clear talmonlab errors (never including the key)."""
    import openai
    if isinstance(e, (openai.AuthenticationError, openai.PermissionDeniedError)):
        return AuthError("The server did not accept TALMONLAB_API_KEY. Check that it is your current key "
                         "(chat page -> settings -> For programs).")
    if isinstance(e, openai.NotFoundError):
        return ConfigError("The server did not find that model or address. Check TALMONLAB_MODEL and "
                           "TALMONLAB_BASE_URL (it should end with /llm/v1).")
    if isinstance(e, openai.RateLimitError):
        return ServerBusyError("The model stayed busy for too long; try again in a few minutes.")
    if isinstance(e, openai.APIConnectionError):
        return TalmonlabError("Cannot reach TALMONLAB_BASE_URL. Check the address and your connection.")
    return None


def chat(messages, model=None, temperature=None, max_tokens=None, *, top_p=None, top_k=None,
         min_p=None, repeat_penalty=None, seed=None, stop=None, think=None):
    """Send a conversation to the model and return the text of its answer.

    messages        list of {"role": "system" | "user" | "assistant", "content": str}
    model           model ID; default TALMONLAB_MODEL
    temperature     how adventurous the word choice is: 0 steady and repeatable, ~1 varied
    max_tokens      cap on the answer's length (1024 if not set; the server allows up to 4096)
    top_p           keep only the most likely words whose chances add up to this share (0-1)
    top_k           keep only this many most likely words (0 = no limit)
    min_p           drop words far less likely than the best one (0-1)
    repeat_penalty  above 1, fewer repeated phrases (1 = off)
    seed            same seed, settings and messages usually give the same answer
    stop            a string or list of strings at which to stop writing
    think           True to let the model reason step by step first (slower; off by default)
    Left as None, a setting takes the server's default. See https://talmonlab.bgu.ac.il/llm/help/
    """
    msgs = _check_messages(messages)
    client, default_model = _client()
    kwargs = {"model": model or default_model, "messages": msgs}
    if temperature is not None:
        kwargs["temperature"] = float(temperature)
    if max_tokens is not None:
        kwargs["max_tokens"] = int(max_tokens)
    if top_p is not None:
        kwargs["top_p"] = float(top_p)
    if seed is not None:
        kwargs["seed"] = int(seed)
    if stop is not None:
        kwargs["stop"] = stop
    extra = {}
    if top_k is not None:
        extra["top_k"] = int(top_k)
    if min_p is not None:
        extra["min_p"] = float(min_p)
    if repeat_penalty is not None:
        extra["repeat_penalty"] = float(repeat_penalty)
    if think is not None:
        extra["think"] = bool(think)
    if extra:
        kwargs["extra_body"] = extra
    try:
        r = client.chat.completions.create(**kwargs)
    except Exception as e:
        t = _translate(e)
        if t is not None:
            raise t from None
        raise
    return r.choices[0].message.content or ""


def list_models():
    """IDs of the models the server offers."""
    client, _ = _client()
    try:
        return [m.id for m in client.models.list().data]
    except Exception as e:
        t = _translate(e)
        if t is not None:
            raise t from None
        raise
