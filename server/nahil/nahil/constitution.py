"""Work constitutions: presets, validation, load and save, neighbours (for amendments)."""
import json
from dataclasses import asdict, fields, replace

from .types import Constitution

# The legal values of every field that is a choice.
OPTIONS = {
    "split": ("code", "phone"),
    "lead": ("asker", "strongest"),
    "merge": ("lead", "majority"),
    "merge_check": ("none", "second"),
    "assign": ("deal", "deal_strength", "lot", "claim"),
    "check": ("none", "peer", "majority"),
    "checkers": ("any", "not_weaker"),
    "vanish": ("wait", "retake"),
    "dispute": ("drop", "redo", "strongest", "ask_owner"),
    "stop": ("owner", "any_member"),
}

# neighbours() keeps copies within 1..MAX_COPIES, and readers within 1..MAX_READERS.
MAX_COPIES = 4
MAX_READERS = 3

PRESETS = {
    # One phone on its own: the baseline.
    "alone": Constitution(name="alone", split="code", lead="asker", assign="claim", copies=1,
                          check="none", vanish="wait", dispute="drop"),
    # Every phone grabs work, nobody checks.
    "fast": Constitution(name="fast", assign="claim", copies=1, check="none"),
    # Claim, hold, hand over: the working norms of the swarm that inspired this.
    "board": Constitution(name="board", assign="claim", copies=1, check="peer",
                          vanish="retake", dispute="redo"),
    # The strongest phone plans, merges, and settles disputes.
    "foreman": Constitution(name="foreman", split="phone", lead="strongest",
                            assign="deal_strength", copies=1, check="peer", dispute="strongest"),
    # Every piece is done twice; the strongest phone breaks ties.
    "pairs": Constitution(name="pairs", assign="deal", copies=2, check="majority",
                          dispute="strongest"),
    # Every piece is done three times and the majority decides.
    "vote": Constitution(name="vote", assign="deal", copies=3, check="majority",
                         dispute="strongest", merge="majority"),
    # The strongest phone first lists the facts to look for, and writes the final answer.
    "plan": Constitution(name="plan", split="phone", lead="strongest", assign="claim", copies=1,
                         check="none"),
    # Plan, and roles by ability: weak phones do not do pieces.
    "roles": Constitution(name="roles", split="phone", lead="strongest", assign="claim",
                          readers=2, copies=1, check="none"),
    # Plan, roles by ability, and every piece is done twice; the strongest phone breaks ties.
    "roles2": Constitution(name="roles2", split="phone", lead="strongest", assign="claim",
                           readers=2, copies=2, check="majority", dispute="strongest",
                           merge="majority"),
    # Every piece is done twice and the owner settles disagreements.
    "careful": Constitution(name="careful", assign="claim", copies=2, check="majority",
                            dispute="ask_owner"),
}


def _is_int(value):
    return isinstance(value, int) and not isinstance(value, bool)


def _is_number(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def validate(c):
    """Raise ValueError if `c` is not a legal constitution. Return `c` otherwise."""
    if not isinstance(c, Constitution):
        raise ValueError("not a Constitution: %r" % (c,))
    if not isinstance(c.name, str) or not c.name:
        raise ValueError("a constitution needs a name")
    for name, allowed in OPTIONS.items():
        value = getattr(c, name)
        if value not in allowed:
            raise ValueError("%s: %s must be one of %s, not %r"
                             % (c.name, name, ", ".join(allowed), value))
    if not _is_int(c.copies) or c.copies < 1:
        raise ValueError("%s: copies must be a whole number, 1 or more, not %r" % (c.name, c.copies))
    if not _is_int(c.readers) or c.readers < 1:
        raise ValueError("%s: readers must be a whole number, 1 or more, not %r" % (c.name, c.readers))
    if not _is_int(c.readers_max) or c.readers_max < 0 or (c.readers_max and c.readers_max < c.readers):
        raise ValueError("%s: readers_max must be 0 (no limit) or a whole number not below readers, not %r"
                         % (c.name, c.readers_max))
    if not _is_int(c.chunk_words) or c.chunk_words < 1:
        raise ValueError("%s: chunk_words must be a whole number, 1 or more, not %r"
                         % (c.name, c.chunk_words))
    if not _is_int(c.redo_max) or c.redo_max < 0:
        raise ValueError("%s: redo_max must be a whole number, 0 or more, not %r"
                         % (c.name, c.redo_max))
    if not _is_number(c.vanish_timeout_s) or c.vanish_timeout_s < 0:
        raise ValueError("%s: vanish_timeout_s must be a number, 0 or more, not %r"
                         % (c.name, c.vanish_timeout_s))
    if c.check == "majority" and c.copies < 2:
        raise ValueError("%s: check 'majority' needs copies of 2 or more" % c.name)
    # merge "majority" is legal everywhere: it applies to opinion jobs, and read jobs use the lead.
    return c


def to_dict(c):
    return asdict(c)


def from_dict(d):
    """Build a Constitution from a dict. Missing fields take their defaults; unknown ones are an error."""
    if not isinstance(d, dict):
        raise ValueError("a constitution must be a JSON object")
    known = set(f.name for f in fields(Constitution))
    unknown = sorted(k for k in d if k not in known)
    if unknown:
        raise ValueError("unknown constitution field(s): %s" % ", ".join(unknown))
    if "name" not in d:
        raise ValueError("a constitution needs a name")
    return validate(Constitution(**d))


def load(path):
    with open(path, "r", encoding="utf-8") as f:
        return from_dict(json.load(f))


def save(c, path):
    validate(c)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(to_dict(c), f, indent=2, sort_keys=True)
        f.write("\n")


# The fields an amendment may change, in the order neighbours() lists them.
_AMENDABLE = ("split", "lead", "merge", "assign", "readers", "copies", "check", "checkers",
              "vanish", "dispute")


def neighbours(c):
    """The valid constitutions that differ from `c` in exactly one amendable field.

    Each is named after the change, for example "board+copies=2".
    """
    out = []
    for name in _AMENDABLE:
        if name == "copies":
            values = [v for v in (c.copies - 1, c.copies + 1) if 1 <= v <= MAX_COPIES]
        elif name == "readers":
            values = [v for v in (c.readers - 1, c.readers + 1) if 1 <= v <= MAX_READERS]
        elif name == "checkers" and c.check != "peer":
            values = []     # it only matters with a peer check
        else:
            values = [v for v in OPTIONS[name] if v != getattr(c, name)]
        for value in values:
            other = replace(c, **{name: value, "name": "%s+%s=%s" % (c.name, name, value)})
            try:
                validate(other)
            except ValueError:
                continue
            out.append(other)
    return out


_PHRASES = {
    "split": {"code": "the program cuts the documents into chunks",
              "phone": "the lead phone first writes what to look for"},
    "lead": {"asker": "the asker's phone writes the final answer",
             "strongest": "the strongest phone writes the final answer"},
    "merge": {"lead": "the lead phone writes the final answer from the results",
              "majority": "opinions: the most common answer wins, with no model call"},
    "assign": {"deal": "pieces are dealt to the phones in turn",
               "deal_strength": "pieces are dealt in proportion to each phone's speed",
               "lot": "pieces are dealt by lot, the same number to each phone",
               "claim": "a free phone takes the oldest open piece"},
    "check": {"none": "nobody checks",
              "peer": "another phone checks each result against its source",
              "majority": "the copies of a piece must agree"},
    "checkers": {"any": "any other phone may check",
                 "not_weaker": "only a phone at least as strong as the author may check"},
    "vanish": {"wait": "a piece waits for its phone to come back",
               "retake": "a piece left by a vanished phone is open again after %s seconds"},
    "dispute": {"drop": "a disputed result is left out",
                "redo": "another phone redoes a disputed piece (at most %s time(s))",
                "strongest": "the strongest phone online redoes a disputed piece and its result stands",
                "ask_owner": "the owner of the job settles a dispute"},
    "stop": {"owner": "only the owner can stop a job",
             "any_member": "any member can stop a job"},
}


def describe(c):
    """A dict field -> short plain-English phrase, for display."""
    out = {}
    for name in ("split", "lead", "merge", "assign"):
        out[name] = _PHRASES[name][getattr(c, name)]
    out["readers"] = "any phone may do a piece" if c.readers <= 1 else \
        "only phones of strength %d or more do pieces" % c.readers
    if c.readers_max:
        out["readers"] += "; phones stronger than %d do no pieces" % c.readers_max
    out["chunk_words"] = "a chunk has at most %d words" % c.chunk_words
    out["copies"] = "each piece is done once" if c.copies == 1 else \
        "each piece is done by %d different phones" % c.copies
    out["check"] = _PHRASES["check"][c.check]
    if c.check == "peer":
        out["checkers"] = _PHRASES["checkers"][c.checkers]
    vanish = _PHRASES["vanish"][c.vanish]
    out["vanish"] = vanish % ("%g" % c.vanish_timeout_s) if c.vanish == "retake" else vanish
    dispute = _PHRASES["dispute"][c.dispute]
    out["dispute"] = dispute % c.redo_max if c.dispute == "redo" else dispute
    out["stop"] = _PHRASES["stop"][c.stop]
    return out
