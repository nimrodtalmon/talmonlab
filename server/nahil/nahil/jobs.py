"""Cutting documents into chunks, and comparing short answers."""
import re
from dataclasses import dataclass


@dataclass
class Chunk:
    id: str        # "<doc id>#<k>", k from 0
    doc_id: str
    title: str
    text: str


def _units(text, limit):
    """Cut a text into units of at most `limit` words: (unit, starts_a_paragraph).

    A unit is a whole paragraph when it fits, else a sentence, else a run of words.
    """
    for para in re.split(r"\n\s*\n", text):
        para = para.strip()
        if not para:
            continue
        if len(para.split()) <= limit:
            yield para, True
            continue
        first = True
        for sentence in re.split(r"(?<=[.!?])\s+", para):
            words = sentence.split()
            for i in range(0, len(words), limit):
                yield " ".join(words[i:i + limit]), first
                first = False


def chunks(docs, chunk_words):
    """Cut every Doc into chunks of at most chunk_words words, on paragraph ends when possible."""
    limit = max(1, int(chunk_words))
    out = []
    for doc in docs:
        parts = []
        text, count = "", 0
        for unit, starts_paragraph in _units(doc.text, limit):
            n = len(unit.split())
            if text and count + n > limit:
                parts.append(text)
                text, count = "", 0
            if text:
                text += ("\n\n" if starts_paragraph else " ") + unit
            else:
                text = unit
            count += n
        if text:
            parts.append(text)
        for k, part in enumerate(parts):
            out.append(Chunk(id="%s#%d" % (doc.id, k), doc_id=doc.id, title=doc.title, text=part))
    return out


_SIGNS = "$€£₪"
_MONEY = r"(?:nis|ils|usd|eur|gbp|dollars?|euros?|shekels?|pounds?)"
_NUMBER = r"-?\d+(?:\.\d+)?"


def normalise(answer):
    """A short answer in a plain form, for comparing.

    Lower case, single spaces, no punctuation around it, no leading article. A number
    loses its thousands commas, its currency sign or word, and a zero fraction, so
    "1,200 NIS", "$1200" and "1200.00" all become "1200".
    """
    s = " ".join(str(answer).lower().split())
    s = re.sub(r"(?<=\d),(?=\d{3}(?!\d))", "", s)
    s = re.sub(r"[%s]\s*(?=\d)" % _SIGNS, "", s)
    s = re.sub(r"\b%s\s+(?=\d)" % _MONEY, "", s)
    s = re.sub(r"(?<=\d)\s*(?:[%s]|%s\b)" % (_SIGNS, _MONEY), "", s)
    s = re.sub(r"(\d)\.0+(?!\d)", r"\1", s)
    s = s.strip(" .,;:!?\"'()[]*`")
    for article in ("a ", "an ", "the "):
        if s.startswith(article):
            s = s[len(article):]
            break
    return " ".join(s.split())


def same_answer(a, b):
    """True if two short answers say the same thing.

    They are the same if their plain forms are equal, or if each holds one number, the
    numbers are equal, and at least one answer is nothing but the number ("42" and "42 km").
    """
    if a is None or b is None:
        return False
    na, nb = normalise(a), normalise(b)
    if na == nb:
        return True
    xa, xb = re.findall(_NUMBER, na), re.findall(_NUMBER, nb)
    if len(xa) == 1 and len(xb) == 1 and float(xa[0]) == float(xb[0]):
        return bool(re.fullmatch(_NUMBER, na) or re.fullmatch(_NUMBER, nb))
    return False
