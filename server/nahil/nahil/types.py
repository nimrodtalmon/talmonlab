"""The shared data types and the engine's interface. Everything else codes against this file.

Times are simulated seconds (see DESIGN.md, "Time is simulated").
"""
from dataclasses import dataclass, field
from typing import Callable, Optional, Protocol


@dataclass
class Phone:
    id: str                    # "p1", ...
    owner: str                 # the member's name
    model: str                 # a model id the Model backend knows, e.g. "gemma-4-e2b"
    decode_tps: float          # tokens per second when writing
    prefill_tps: float         # tokens per second when reading the prompt
    strength: int              # larger is stronger; ties broken by id
    online: Optional[list] = None  # [(start_s, end_s), ...] sorted, or None for always online


@dataclass
class Doc:
    id: str
    title: str
    text: str


@dataclass
class Job:
    id: str
    owner: str                 # the member who asked; "the asker's phone" is the owner's phone
    kind: str                  # "read" or "opinion"
    question: str
    docs: list = field(default_factory=list)   # [Doc], for "read"


@dataclass
class Constitution:
    """A work constitution: one choice for each of the seven questions of DESIGN.md."""
    name: str
    split: str = "code"            # 1: "code" | "phone"
    lead: str = "asker"            # 1: "asker" | "strongest"  (who splits when split == "phone", and who merges)
    merge: str = "lead"            # 1: "lead" (the lead phone writes the final answer) | "majority" (opinion jobs only: the plurality of the accepted answers, by the program)
    chunk_words: int = 350         # 1: size of a chunk when cutting documents
    assign: str = "claim"          # 2: "deal" | "deal_strength" | "lot" | "claim"
    readers: int = 1               # 2: the least strength of a phone that may do a piece (1: any phone)
    readers_max: int = 0           # the greatest strength of a phone that may do a piece (0: no limit);
                                   # with readers=2, readers_max=2 the strong phones only plan and merge
    merge_check: str = "none"      # read jobs: "none" | "second" (a second phone writes the final answer from the same
                                   # results; if the two answers differ a third phone does too, and the answer two of the
                                   # three agree on stands; with no two agreeing, the lead's)
    copies: int = 1                # 3
    check: str = "none"            # 4: "none" | "peer" | "majority"
    checkers: str = "any"          # 4: "any" | "not_weaker" (a peer check only by a phone at least as strong as the author)
    vanish: str = "retake"         # 5: "wait" | "retake"
    vanish_timeout_s: float = 60.0  # 5
    dispute: str = "drop"          # 6: "drop" | "redo" | "strongest" | "ask_owner"
    redo_max: int = 1              # 6
    stop: str = "owner"            # 7: "owner" | "any_member"


@dataclass
class Reply:
    text: str
    prompt_tokens: int
    completion_tokens: int


class Model(Protocol):
    def chat(self, model: str, messages: list, max_tokens: int = 256, seed: int = 0,
             temperature: float = 0.0) -> Reply:
        """One call to the model `model`. `messages` is OpenAI-style [{"role", "content"}]."""
        ...


@dataclass
class Entry:
    """One line of the board. Entries are only ever appended."""
    n: int                     # position on the board, from 0
    t: float                   # simulated time
    phone: str                 # the phone that wrote it, or "" for the program
    kind: str                  # job | split | piece | claim | result | check | dispute | human | vanish | retake | merge | answer | stop
    ref: str                   # the piece or job it is about
    body: dict                 # small, JSON-serialisable


@dataclass
class Outcome:
    job_id: str
    answer: Optional[str]      # the text after "ANSWER:" on the final answer's last such line, stripped; None if there is none
    full_answer: str           # the whole final answer text ("" if none)
    status: str                # "done" | "stopped" | "deadline" | "failed"
    wait_s: float              # from asking to the answer
    work_s: float              # phone-seconds spent on model calls
    wasted_s: float            # of work_s: calls whose result was not used
    human_questions: int
    calls: int                 # model calls made
    entries: list              # [Entry]
    work_by: dict = field(default_factory=dict)   # phone id -> phone-seconds of its model calls (sums to work_s)


# engine.run_job(job, constitution, phones, model, *, seed=0, deadline_s=None,
#                on_entry=None, should_stop=None, ask_owner=None) -> Outcome
#
#   phones        [Phone]; the asker's phone is the one whose owner == job.owner (if the
#                 owner has none, the first phone stands in).
#   deadline_s    if set, at that simulated time the lead merges whatever is accepted so far
#                 (status "deadline").
#   on_entry      called with each Entry as it is appended (for the live page).
#   should_stop   called with no arguments between events; True ends the job (status "stopped").
#   ask_owner     called with {"job", "piece", "question", "options"} and returns the chosen
#                 option or None; each call counts one human question. None means nobody to ask
#                 (the dispute is then dropped).
#   The run is deterministic given its arguments and the model's replies.
RunJob = Callable[..., Outcome]
