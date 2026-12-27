"""Scoring: is a short answer right, and how sure are we of an accuracy.

Works on its own (no other module of the package is needed).
"""
import math
import re
import unicodedata

NOT_FOUND = "not found"

_ARTICLES = {"a", "an", "the"}
_DROP = {"answer", "answers", "final"}
# Words stripped from the start of an answer ("it is Tuesday" -> "tuesday").
_LEAD = {"is", "are", "was", "were", "it", "its", "that", "be", "will", "would"}

# Words that may stand next to a number without changing it ("1,250 crowns" -> "1250").
_UNITS = {
    "crowns", "crown", "euros", "euro", "eur", "pounds", "pound", "dollars", "dollar", "usd",
    "francs", "franc", "shekels", "shekel", "nis",
    "people", "persons", "members", "visitors", "guests", "residents", "singers", "players",
    "items", "pieces", "votes", "ways", "packs", "bags", "pages", "seats", "markers",
    "days", "day", "weeks", "week", "hours", "hour", "h", "hrs", "minutes", "minute", "min",
    "mins", "seconds", "second", "sec",
    "km", "kilometres", "kilometers", "m", "metres", "meters", "cm", "mm",
    "kg", "g", "grams", "kilograms", "litres", "liters", "l", "ml",
    "kmh", "kph", "per", "percent", "in", "total", "of", "all",
}

# An answer that is exactly one of these means "the pile does not hold it".
_NF_WHOLE = {
    "not found", "none", "nothing", "unknown", "no answer", "n a", "na", "not known",
    "not applicable",
}
# An answer that starts with one of these, or holds one and no digit, means the same.
_NF_PHRASES = [p.split() for p in (
    "not found", "not mentioned", "not stated", "not specified", "not given", "not provided",
    "not available", "not recorded", "not listed", "not in documents", "not in document",
    "no answer", "no information", "no data", "no mention", "no record",
    "cannot be determined", "cant be determined", "can not be determined", "cannot determine",
    "cannot be found", "could not be found", "does not say", "doesnt say", "do not say",
    "dont say", "does not mention", "do not mention", "does not state", "do not state",
    "does not give", "do not give", "does not contain", "do not contain",
)]

_PLAIN_NUMBER = re.compile(r"-?\d+(?:\.\d+)?$")
_FRACTION = re.compile(r"(-?\d+)/(\d+)$")
_ORDINAL = re.compile(r"(\d+)(?:st|nd|rd|th)$")

# A number in running text: 1250 | 1,250 | 12.5 | -3 | 3/8, with an optional % after it.
# It must not be glued to a word or sit inside a date or a time (2024-06-15, 10:30).
_NUMBER_IN_TEXT = re.compile(
    r"(?<![\w.,:/-])(-?)(\d{1,3}(?:,\d{3})+|\d+)(\.\d+)?(?:\s?/\s?(\d+)(?![\d/]))?(\s?%)?")

_SMALL = {
    "zero": 0, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7,
    "eight": 8, "nine": 9, "ten": 10, "eleven": 11, "twelve": 12, "thirteen": 13,
    "fourteen": 14, "fifteen": 15, "sixteen": 16, "seventeen": 17, "eighteen": 18,
    "nineteen": 19,
}
_TENS = {"twenty": 20, "thirty": 30, "forty": 40, "fifty": 50, "sixty": 60, "seventy": 70,
         "eighty": 80, "ninety": 90}


def _clean(text):
    """Lower-case and replace punctuation by spaces; keeps . : / - between two digits."""
    s = str(text).lower().strip()
    for a, b in (("\u2019", "'"), ("\u2018", "'"), ("\u201c", '"'), ("\u201d", '"'),
                 ("\u2013", "-"), ("\u2014", "-"), ("\u2212", "-")):
        s = s.replace(a, b)
    # cafe\u0301 and caf\u00e9 -> cafe
    s = "".join(ch for ch in unicodedata.normalize("NFKD", s) if not unicodedata.combining(ch))
    s = re.sub(r"(?<=\d),(?=\d{3}(?!\d))", "", s)      # 1,250 -> 1250
    s = s.replace("'", "")                              # children's -> childrens
    out = []
    n = len(s)
    for i, ch in enumerate(s):
        if ch.isalnum():
            out.append(ch)
        elif ch in ".:/-" and 0 < i < n - 1 and s[i - 1].isdigit() and s[i + 1].isdigit():
            out.append(ch)
        elif ch == "-" and i < n - 1 and s[i + 1].isdigit() and (i == 0 or not s[i - 1].isalnum()):
            out.append(ch)                              # a negative number
        else:
            out.append(" ")
    return "".join(out)


def _canon(token):
    """15th -> 15; 4250.00 -> 4250; 007 -> 7. Other tokens are returned as they are."""
    m = _ORDINAL.match(token)
    if m:
        token = m.group(1)
    if _PLAIN_NUMBER.match(token):
        value = float(token)
        if value == int(value):
            return str(int(value))
        return repr(value)
    return token


def _contains(tokens, part):
    """True if the list `part` appears in the list `tokens` as a run of whole words."""
    if not part:
        return False
    k = len(part)
    return any(tokens[i:i + k] == part for i in range(len(tokens) - k + 1))


def _is_not_found(tokens):
    joined = " ".join(tokens)
    if joined in _NF_WHOLE:
        return True
    for phrase in _NF_PHRASES:
        if tokens[:len(phrase)] == phrase:
            return True
    if len(tokens) <= 10 and not any(ch.isdigit() for ch in joined):
        return any(_contains(tokens, phrase) for phrase in _NF_PHRASES)
    return False


def normalise(text):
    """A short answer in a plain form that can be compared.

    Lower case; no punctuation, quotes or articles; no words like "answer"; a number with
    commas, a currency sign or a unit becomes the bare number; every way of saying "it is
    not there" becomes "not found".
    """
    if text is None:
        return ""
    tokens = [_canon(t) for t in _clean(text).split()]
    if " ".join(tokens) in _NF_WHOLE:                   # "n/a", before the "a" is dropped
        return NOT_FOUND
    tokens = [t for t in tokens if t not in _ARTICLES and t not in _DROP]
    while tokens and tokens[0] in _LEAD:
        tokens.pop(0)
    if not tokens:
        return ""
    if _is_not_found(tokens):
        return NOT_FOUND
    nums = [t for t in tokens if _PLAIN_NUMBER.match(t) or _FRACTION.match(t)]
    if len(nums) == 1 and all(t in _UNITS for t in tokens if t != nums[0]):
        return nums[0]
    return " ".join(tokens)


def _word_numbers(text):
    """Numbers written as words ("twenty-five", "two hundred"), in order."""
    found = []
    tokens = _clean(text).replace("-", " ").split()
    i = 0
    while i < len(tokens):
        t = tokens[i]
        if t not in _SMALL and t not in _TENS:
            i += 1
            continue
        value = 0
        part = 0
        while i < len(tokens):
            t = tokens[i]
            if t in _SMALL:
                part += _SMALL[t]
            elif t in _TENS:
                part += _TENS[t]
            elif t == "hundred" and part:
                part *= 100
            elif t == "thousand" and part:
                value += part * 1000
                part = 0
            elif t == "and" and (value or part) and i + 1 < len(tokens) and (
                    tokens[i + 1] in _SMALL or tokens[i + 1] in _TENS):
                pass
            else:
                break
            i += 1
        found.append((float(value + part), False))
    return found


def numbers(text):
    """The numbers in a text, in order, as [(value, is_percent)].

    Digits win: number words are only read when the text holds no number in digits.
    """
    found = []
    for m in _NUMBER_IN_TEXT.finditer(str(text)):
        value = float(m.group(2).replace(",", "") + (m.group(3) or ""))
        if m.group(4):
            if int(m.group(4)) == 0:
                continue
            value = value / int(m.group(4))
        if m.group(1):
            value = -value
        found.append((value, bool(m.group(5))))
    if not found:
        found = _word_numbers(text)
    return found


def gold_number(gold):
    """The gold answer as a float if it is a number or a fraction, else None."""
    g = normalise(gold)
    if _PLAIN_NUMBER.match(g):
        return float(g)
    m = _FRACTION.match(g)
    if m and int(m.group(2)) != 0:
        return int(m.group(1)) / int(m.group(2))
    return None


def is_correct(answer, task):
    """True if `answer` (Outcome.answer; may be None) is right for `task`.

    `task` needs .gold and .accept; .reject (answers that must not appear) is optional.
    """
    if answer is None:
        return False
    ans = normalise(answer)
    if not ans:
        return False
    gold = normalise(task.gold)
    if gold == NOT_FOUND:
        return ans == NOT_FOUND
    if ans == NOT_FOUND:
        return False

    target = gold_number(task.gold)
    if target is not None:
        # The first number in the answer must be the gold number.
        nums = numbers(answer)
        if not nums:
            return False
        value, is_percent = nums[0]
        if abs(value - target) <= 1e-6:
            return True
        return is_percent and abs(value / 100.0 - target) <= 1e-6

    accepted = set()
    for a in [task.gold] + list(getattr(task, "accept", None) or []):
        a = normalise(a)
        if a:
            accepted.add(a)
    if ans in accepted:
        return True
    tokens = ans.split()
    if len(tokens) > 8:
        return False
    if not any(_contains(tokens, a.split()) for a in accepted):
        return False
    # An answer that also names a wrong candidate ("Ada or Ben") is not right.
    for r in getattr(task, "reject", None) or []:
        r = normalise(r)
        if r and r not in accepted and _contains(tokens, r.split()):
            return False
    return True


def wilson(k, n):
    """The 95% Wilson interval (low, high) for k successes out of n."""
    if n <= 0:
        return (0.0, 1.0)
    z = 1.959963984540054
    p = k / n
    denom = 1.0 + z * z / n
    centre = (p + z * z / (2 * n)) / denom
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4.0 * n * n)) / denom
    return (max(0.0, centre - half), min(1.0, centre + half))
