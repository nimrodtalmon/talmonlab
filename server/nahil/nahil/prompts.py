"""The prompts, as functions returning OpenAI-style message lists, and the reply parsers.

The models are small (0.8B to 4B parameters), so every prompt is short, asks for one
thing, and fixes the form of the reply. A prompt is one user message (some chat
templates have no system role). Its first line says which prompt it is.
"""
import re

HEADS = {
    "extract": "You read one passage and look for a fact that helps answer one question.",
    "check_finding": "You check one claim against one passage.",
    "plan": "You help search a pile of documents for the answer to one question.",
    "merge_read": "You answer one question, using only the findings listed below.",
    "answer": "You answer one question.",
    "check_answer": "You check one answer to one question.",
    "merge_opinion": "Several assistants answered one question. You write the final answer.",
}


def _line(text):
    """Text on one line."""
    return " ".join(str(text).split())


def _block(text):
    """Text between two lines of three double quotes."""
    return '"""\n%s\n"""' % str(text).strip().replace('"""', "'''")


def _user(kind, parts):
    return [{"role": "user", "content": HEADS[kind] + "\n\n" + "\n\n".join(parts)}]


def extract(question, chunk_title, chunk_text, hints):
    ask = "Question: " + _line(question)
    hints = [_line(h) for h in (hints or []) if _line(h)]
    if hints:
        ask += "\nLook for: " + "; ".join(hints)
    return _user("extract", [
        ask,
        'Passage from "%s":\n%s' % (_line(chunk_title), _block(chunk_text)),
        "Use only what the passage says.\n"
        "If the passage states a fact that helps answer the question, reply with one line:\n"
        "FOUND: <one short sentence stating the fact, with its numbers and names>\n"
        "If it does not, reply with exactly:\n"
        "NOTHING",
    ])


def check_finding(question, chunk_text, finding):
    return _user("check_finding", [
        "Question: " + _line(question),
        "Passage:\n" + _block(chunk_text),
        "Claim: " + _line(finding),
        "Does the passage clearly state this claim?\n"
        "Reply with one word: SUPPORTED or UNSUPPORTED",
    ])


def plan(question):
    return _user("plan", [
        "Question: " + _line(question),
        "Write up to three short lines that say what to look for in the documents "
        "(names, numbers, words).\n"
        "One thing on each line. Write nothing else.",
    ])


def merge_read(question, findings):
    """`findings` is a list of (source title, finding)."""
    lines = ['%d. (from "%s") %s' % (i + 1, _line(title), _line(text))
             for i, (title, text) in enumerate(findings)]
    return _user("merge_read", [
        "Question: " + _line(question),
        "Findings:\n" + "\n".join(lines),
        "Reason in one or two short sentences. Then end with one line:\n"
        "ANSWER: <short answer>\n"
        "If the findings do not answer the question, end with:\n"
        "ANSWER: NOT FOUND",
    ])


def answer(question):
    return _user("answer", [
        "Question: " + _line(question),
        "Think step by step, briefly. Then end with one line:\n"
        "ANSWER: <short answer>",
    ])


def check_answer(question, answer_text):
    return _user("check_answer", [
        "Question: " + _line(question),
        "Answer to check:\n" + _block(answer_text),
        "Is the reasoning sound and the final result right?\n"
        "Reply with one word: SUPPORTED or UNSUPPORTED",
    ])


def merge_opinion(question, answers):
    """`answers` is a list of answer texts."""
    blocks = ["Answer %d:\n%s" % (i + 1, _block(text)) for i, text in enumerate(answers)]
    return _user("merge_opinion", [
        "Question: " + _line(question),
        "\n\n".join(blocks),
        "Say in one or two short sentences which answer is right. Then end with one line:\n"
        "ANSWER: <short answer>",
    ])


# --- reading a prompt back (used by FakeModel and by tests) ---

def read_back(messages):
    """What a prompt built here holds: (kind, fields). kind is None for any other text.

    fields: question, hints (list), title, blocks (the quoted texts, in order), claim,
    findings (list of (title, text)).
    """
    text = "\n\n".join(str(m.get("content", "")) for m in messages)
    head = text.split("\n", 1)[0].strip()
    kind = None
    for name, value in HEADS.items():
        if value == head:
            kind = name
    out = {"question": "", "hints": [], "title": "", "blocks": [], "claim": "", "findings": []}
    m = re.search(r"^Question: (.*)$", text, re.M)
    if m:
        out["question"] = m.group(1).strip()
    m = re.search(r"^Look for: (.*)$", text, re.M)
    if m:
        out["hints"] = [h.strip() for h in m.group(1).split(";") if h.strip()]
    m = re.search(r'^Passage from "(.*)":$', text, re.M)
    if m:
        out["title"] = m.group(1)
    out["blocks"] = re.findall(r'^"""\n(.*?)\n"""$', text, re.M | re.S)
    m = re.search(r"^Claim: (.*)$", text, re.M)
    if m:
        out["claim"] = m.group(1).strip()
    out["findings"] = re.findall(r'^\d+\. \(from "(.*?)"\) (.*)$', text, re.M)
    return kind, out


# --- parsing replies ---

def _clean(text):
    """A reply without any thinking block."""
    text = re.sub(r"<think>.*?</think>", "", str(text or ""), flags=re.S)
    return text.strip()


def _bare(line):
    """A line without the marks small models like to add around it (*, #, >, quotes)."""
    return line.strip().lstrip("*#>-`\"' ").strip()


def parse_extract(text):
    """The finding of an extract reply, or None for NOTHING (or for a reply in no known form)."""
    for line in _clean(text).splitlines():
        line = _bare(line)
        if line.upper().startswith("FOUND:"):
            finding = line[len("FOUND:"):].strip().strip("*`").strip()
            if not finding or finding.upper().rstrip(".") == "NOTHING":
                return None
            return finding
        if line.upper().startswith("NOTHING"):
            return None
    return None


def parse_verdict(text):
    """True if the first word of the reply is SUPPORTED."""
    m = re.search(r"[A-Za-z]+", _clean(text))
    return bool(m) and m.group(0).upper() == "SUPPORTED"


def final_answer(text):
    """The text after "ANSWER:" on the last line that starts with it, or None."""
    found = None
    for line in _clean(text).splitlines():
        line = _bare(line)
        if line.upper().startswith("ANSWER:"):
            found = line[len("ANSWER:"):].strip().strip("*`").strip()
    return found or None
