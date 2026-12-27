"""Simulated phones: the three model classes, populations, and when a phone is online."""
from dataclasses import replace

from .types import Phone

# The speeds are assumptions, to be replaced by measurements on real phones (see DESIGN.md).
MODELS = {
    "qwen3.5-0.8b": {"class": "weak", "repo": "ggml-org/Qwen3.5-0.8B-GGUF", "quant": "Q4_0",
                     "decode_tps": 20.0, "prefill_tps": 150.0, "strength": 1},
    "gemma-4-e2b": {"class": "mid", "repo": "ggml-org/gemma-4-E2B-it-GGUF", "quant": "Q4_0",
                    "decode_tps": 30.0, "prefill_tps": 250.0, "strength": 2},
    "qwen3.5-4b": {"class": "strong", "repo": "ggml-org/Qwen3.5-4B-GGUF", "quant": "Q4_K_M",
                   "decode_tps": 12.0, "prefill_tps": 100.0, "strength": 3},
}

# class name -> model id
CLASSES = dict((spec["class"], model) for model, spec in MODELS.items())

DEFAULT_CLASSES = ["weak", "mid", "strong", "mid", "weak", "mid"]


def population(classes, online=None):
    """Phones p1, p2, ... owned by m1, m2, ..., one for each class name in `classes`.

    `online` is None (all always online) or one entry for each phone: None or a sorted
    list of (start_s, end_s) intervals.
    """
    if online is not None and len(online) != len(classes):
        raise ValueError("online must have one entry for each phone")
    phones = []
    for i, cls in enumerate(classes):
        if cls not in CLASSES:
            raise ValueError("unknown phone class %r (use weak, mid or strong)" % (cls,))
        model = CLASSES[cls]
        spec = MODELS[model]
        times = None
        if online is not None and online[i] is not None:
            times = [(float(a), float(b)) for a, b in online[i]]
        phones.append(Phone(id="p%d" % (i + 1), owner="m%d" % (i + 1), model=model,
                            decode_tps=spec["decode_tps"], prefill_tps=spec["prefill_tps"],
                            strength=spec["strength"], online=times))
    return phones


def default_population():
    """Six members with one phone each: 2 weak, 3 mid, 1 strong, all always online."""
    return population(DEFAULT_CLASSES)


def flaky(phones, rng, horizon_s, mean_on_s, mean_off_s):
    """Copies of the phones that come and go at random between time 0 and horizon_s.

    Online and offline spells alternate, with lengths drawn from exponential distributions
    with the given means. After horizon_s every phone is offline for good, so choose a
    horizon longer than the jobs. `rng` is a random.Random; phones are drawn in order.
    """
    out = []
    share_on = mean_on_s / float(mean_on_s + mean_off_s)
    for phone in phones:
        t = 0.0
        on = rng.random() < share_on
        spells = []
        while t < horizon_s:
            length = rng.expovariate(1.0 / (mean_on_s if on else mean_off_s))
            end = min(t + length, float(horizon_s))
            if on and end > t:
                spells.append((t, end))
            t = end
            on = not on
        out.append(replace(phone, online=spells))
    return out


def is_online(phone, t):
    if phone.online is None:
        return True
    for start, end in phone.online:
        if start <= t < end:
            return True
    return False


def online_until(phone, t):
    """The end of the online spell that holds t, or float("inf"). If offline at t, it is t."""
    if phone.online is None:
        return float("inf")
    for start, end in phone.online:
        if start <= t < end:
            return end
    return t


def next_online(phone, t):
    """The first time at or after t when the phone is online, or None if never."""
    if phone.online is None:
        return t
    for start, end in phone.online:
        if t < end:
            return max(start, t)
    return None


def offline_since(phone, t):
    """When the phone, offline at t, went offline (0.0 if it has not been online yet).

    None if the phone is online at t.
    """
    if is_online(phone, t):
        return None
    since = 0.0
    for start, end in phone.online:
        if end <= t:
            since = max(since, end)
    return since


def strongest(phones):
    """The strongest of the phones (largest strength; ties go to the smallest id), or None."""
    best = None
    for phone in phones:
        if best is None or (-phone.strength, phone.id) < (-best.strength, best.id):
            best = phone
    return best
