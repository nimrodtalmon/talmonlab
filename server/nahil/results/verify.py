"""Recomputes the headline numbers of RESULTS.md from the saved results in this folder and says for each
whether it is what RESULTS.md states.  python3 results/verify.py   (from server/nahil)"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ok = bad = 0
def check(what, got, want):
    global ok, bad
    good = got == want
    ok += good; bad += not good
    print("%s  %-74s %s%s" % ("ok  " if good else "FAIL", what, got, "" if good else "   (RESULTS.md says %s)" % (want,)))

# 1. The reading tasks, 200 (seeds 2, 3, 4 and 5, 6): correct answers of each constitution.
A = json.load(open(HERE + "/2026-12-28-ingredients-seeds234.json"))["results"]["rows"]
B = json.load(open(HERE + "/2026-12-29-confirmation-seeds56.json"))["results"]["rows"]
tot = {}
for r in A + B: tot[r["name"]] = tot.get(r["name"], 0) + r["correct"]
for name, want in (("alone", 110), ("fast", 115), ("lead", 141), ("noplan", 153), ("roles", 158), ("rolesc2", 168)):
    check("reading, 200 tasks, %s" % name, tot[name], want)

# 1b. Seasons of six members, both sets (200 jobs): the open community, a rule that ties asking to the
# work one gave, and one lazy phone (m2) with one reader and with two.
def six(name, alt=None, skip=()):
    R = json.load(open("%s/governance/%s.json" % (HERE, name)))["rounds"] + json.load(open("%s/governance56/56-%s.json" % (HERE, alt or name)))["rounds"]
    O = [x for x in R if x["asker"] not in skip]
    return sum(x["correct"] for x in O), len(O)
for what, got, want in (
    ("six, open, no plan", six("alt-noplan"), (153, 200)),
    ("six, asking tied to work given", six("alt-credit0"), (121, 200)),
    ("six, honest, one reader: the others", six("alt-noplan", skip=("m2",)), (130, 166)),
    ("six, one lazy, one reader: the others", six("o2-open-noplan", "o2-noplan", skip=("m2",)), (90, 166)),
    ("six, honest, two readers: the others", six("alt-noplanc2", skip=("m2",)), (131, 166)),
    ("six, one lazy, two readers: the others", six("o2-noplanc2", skip=("m2",)), (125, 166)),
): check(what, got, want)

# 2. Seasons of twelve and twenty-four members: others' correct on both sets of tasks (166 or so jobs).
def season(folder, name): return json.load(open("%s/%s/%s.json" % (HERE, folder, name)))["rounds"]
def others(size, name, bad):
    R = season("governance" + size, size + "-" + name) + season("governance" + size, size + "s56-" + name)
    O = [x for x in R if x["asker"] not in {"m%d" % i for i in bad}]
    return sum(x["correct"] for x in O), len(O)
L12, L24 = (2, 4), (2, 4, 14, 16)
for what, got, want in (
    ("12, honest, free taking", others("12", "alt-noplanc2", L12), (131, 166)),
    ("12, honest, lot", others("12", "alt-noplanc2lot", L12), (132, 166)),
    ("12, two lazy, free taking", others("12", "o2o4-noplanc2", L12), (109, 166)),
    ("12, two lazy, lot", others("12", "o2o4-noplanc2lot", L12), (118, 166)),
    ("24, honest, free taking", others("24", "alt-noplanc2", L24), (129, 166)),
    ("24, honest, lot", others("24", "alt-noplanc2lot", L24), (129, 166)),
    ("24, four lazy, free taking", others("24", "o4-noplanc2", L24), (99, 166)),
    ("24, four lazy, lot", others("24", "o4-noplanc2lot", L24), (122, 166)),
    ("12, honest, lot with the strong only merging", others("12", "alt-mergerc2lot", L12), (126, 166)),
    ("24, honest, lot with the strong only merging", others("24", "alt-mergerc2lot", L24), (127, 166)),
    ("12, two lazy, lot with the strong only merging", others("12", "o2o4-mergerc2lot", L12), (115, 166)),
    ("24, four lazy, lot with the strong only merging", others("24", "o4-mergerc2lot", L24), (112, 166)),
): check(what, got, want)

# 3. Phones that alter figures: nothing, the partners audit, a third reader, both.
SET = (("12", "v2v4", (2, 4), "alt-noplanc2lot-f", (132, 99, 122, 115, 166)),
       ("12", "vB", (6, 10), "alt-noplanc2lot-f", (135, 101, 126, 123, 167)),
       ("24", "v4", (2, 4, 14, 16), "alt-noplanc2lot", (129, 99, 116, 120, 166)),
       ("24", "vA", (6, 10, 18, 22), "alt-noplanc2lot", (130, 98, 102, 112, 167)),
       ("24", "vC", (2, 4, 6, 14, 16, 18), "alt-noplanc2lot", (113, 79, 94, 96, 149)))
sums = [0, 0, 0, 0, 0]
for size, who, badp, hon, want in SET:
    got = (others(size, hon, badp)[0], others(size, who + "-noplanc2lot-f", badp)[0], others(size, who + "-noplanc2lot-p2audit", badp)[0],
           others(size, who + "-noplanc2lot-sr", badp)[0], others(size, hon, badp)[1])
    sums = [a + b for a, b in zip(sums, got)]
    check("%s, altering %s: honest, nothing, audit, third reader, of" % (size, list(badp)), got, want)
check("the five settings together", tuple(sums), (639, 476, 560, 566, 815))
both = sum(others("12", w + "-noplanc2lot-srp2", b)[0] for w, b in (("v2v4", (2, 4)), ("vB", (6, 10))))
check("12, third reader and audit together, two settings (of 333)", both, 256)
def aside(folder, name):
    d = json.load(open("%s/%s/%s.json" % (HERE, folder, name)))
    return sorted(m for m, x in d["ledger"].items() if x["set_aside"])
check("24, four in other places, first set: set aside", aside("governance24", "24-vA-noplanc2lot-p2audit"), ["m10", "m14", "m18", "m22", "m6"])
check("12, two in other places, first set: set aside", aside("governance12", "12-vB-noplanc2lot-p2audit"), ["m10", "m6"])
print("\n%d as stated, %d not" % (ok, bad)); sys.exit(1 if bad else 0)
