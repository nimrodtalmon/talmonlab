"""A season of questions in a community: who helps whom, under a rule of governance.

Each round one member asks one question. If the governance rule lets her ask the group, every
other member's phone is called and comes or stays away, by its owner's attitude. The job then
runs under the work constitution with the asker's phone and the phones that came. If the rule
does not let her ask the group, her own phone answers alone. A ledger keeps, for each member,
how often her phone was called and came, the work it gave to others' questions, and the work
others gave to hers.

Governance (what the community enforces):
  open     anyone may ask the group; coming is each member's own choice.
  credit   a member may ask the group while the work she received exceeds the work she gave
           by at most allowance_s phone-seconds.
  duty     a member may ask the group while her phone came to at least `share` of the calls
           made to it (willingness is counted, not work done).
  audit    duty, and a check of the work where a passage is read by two phones: for each phone
           the ledger counts the passages of others' questions in which its partner found
           something, and in how many of them the phone itself reported nothing. A phone with at least `min_pairs`
           such passages and a share of `miss_limit` or more reported as nothing is set
           aside: it is no longer called, and its owner may not ask the group.

Attitudes (how a member decides whether her phone comes):
  altruist     always comes.
  cooperative  comes for an asker whose own phone came to at least half of the calls made to
               it so far (an asker never yet called counts as in good standing).
  selfish      comes only when staying away would cost her the right to ask the group under
               the rule in force; under "open" never.

A phone that comes does honest work in that job. Everything is deterministic given the
arguments and the model's replies.
"""
from dataclasses import dataclass, field, replace

from .constitution import PRESETS
from .types import Constitution

ATTITUDES = ("altruist", "cooperative", "selfish")
KINDS = ("open", "credit", "duty", "audit")


@dataclass
class Governance:
    name: str
    kind: str = "open"
    allowance_s: float = 0.0     # credit
    share: float = 0.5           # duty, audit
    miss_limit: float = 0.9      # audit
    min_pairs: int = 10          # audit


@dataclass
class Account:
    """One member's line in the ledger."""
    asked: int = 0               # questions she asked
    served: int = 0              # of them, answered by the group (she was entitled)
    called: int = 0              # calls made to her phone for others' questions
    came: int = 0                # of them, calls it came to
    given_s: float = 0.0         # phone-seconds her phone worked on others' questions
    received_s: float = 0.0      # phone-seconds others' phones worked on her questions
    own_s: float = 0.0           # phone-seconds her phone worked on her own questions
    paired: int = 0              # passages of others' questions her phone read in which the other reader found something
    missed: int = 0              # of them, passages in which her phone reported nothing
    set_aside: int = 0           # the round after which an audit set her phone aside (0: never)


def validate(governance):
    if governance.kind not in KINDS:
        raise ValueError("unknown governance kind %r (use open, credit or duty)" % (governance.kind,))
    if governance.kind in ("duty", "audit") and not 0.0 <= governance.share <= 1.0:
        raise ValueError("share must be between 0 and 1")
    if governance.kind == "audit" and (governance.min_pairs < 1 or not 0.0 < governance.miss_limit <= 1.0):
        raise ValueError("audit needs min_pairs of 1 or more and a miss_limit above 0 and at most 1")


def entitled(account, governance):
    """May this member ask the group now?"""
    if governance.kind == "credit":
        return account.received_s - account.given_s <= governance.allowance_s
    if governance.kind in ("duty", "audit"):
        if governance.kind == "audit" and account.set_aside:
            return False
        return account.called == 0 or account.came >= governance.share * account.called
    return True


def fails_audit(account, governance):
    """Has this phone reported nothing in too many passages where the other reader found something?"""
    return account.paired >= governance.min_pairs and \
        account.missed >= governance.miss_limit * account.paired


def reading_pairs(entries):
    """[(phone, found, partner_found)] for every passage two different phones read in a job,
    once for each of the two. entries: the job's board entries (others than results are skipped)."""
    by = {}
    for e in entries:
        if getattr(e, "kind", None) == "result" and isinstance(e.body, dict) and "found" in e.body:
            by.setdefault(e.ref, []).append((e.phone, bool(e.body["found"])))
    out = []
    for ref in sorted(by):
        rs = by[ref]
        if len(rs) == 2 and rs[0][0] != rs[1][0]:
            (a, fa), (b, fb) = rs
            out += [(a, fa, fb), (b, fb, fa)]
    return out


def in_good_standing(account):
    """What a cooperative member asks of an asker: her phone came to half its calls or more."""
    return account.called == 0 or 2 * account.came >= account.called


def comes(attitude, own, asker, governance, typical_cost_s):
    """Does a member with this attitude and account come to help this asker?

    typical_cost_s: the mean work others gave to a question answered by the group so far
    (0 before the first), which a selfish member under "credit" uses to see whether her next
    question is at risk.
    """
    if attitude == "altruist":
        return True
    if attitude == "cooperative":
        return in_good_standing(asker)
    if attitude != "selfish":
        raise ValueError("unknown attitude %r" % (attitude,))
    if governance.kind in ("duty", "audit"):
        # Staying away now: came stays, called grows by one.
        return own.came < governance.share * (own.called + 1)
    if governance.kind == "credit":
        return own.received_s - own.given_s + typical_cost_s > governance.allowance_s
    return False


def run_season(tasks, phones, attitudes, governance, constitution, model, run_job, *,
               seed=0, alone=None, oracle=None, progress=None):
    """Play the tasks in order, task i asked by member i mod the number of members.

    phones      [Phone], one for each member (the first phone of an owner is hers).
    attitudes   {owner: attitude}; a member not named is an altruist.
    oracle      oracle(task) -> ask_owner callable, or None.
    Returns {"rounds": [...], "ledger": {owner: Account}}; each round holds the task id, the
    asker, whether she was entitled, who was called and who came, and the job's outcome.
    """
    validate(governance)
    alone = alone if alone is not None else PRESETS["alone"]
    members, phone_of = [], {}
    for p in phones:
        if p.owner not in phone_of:
            members.append(p.owner)
            phone_of[p.owner] = p
    if not members:
        raise ValueError("no phones")
    for owner, attitude in attitudes.items():
        if attitude not in ATTITUDES:
            raise ValueError("unknown attitude %r of %s" % (attitude, owner))
    ledger = dict((m, Account()) for m in members)
    rounds = []
    served_n, served_s = 0, 0.0
    for index, task in enumerate(tasks):
        asker = members[index % len(members)]
        own = ledger[asker]
        job = replace(task.job, owner=asker)
        kwargs = {"seed": seed * 1000003 + index}
        if oracle is not None:
            kwargs["ask_owner"] = oracle(task)
        ok = entitled(own, governance)
        called, came = [], []
        if ok:
            typical = served_s / served_n if served_n else 0.0
            for m in members:
                if m == asker or (governance.kind == "audit" and ledger[m].set_aside):
                    continue
                called.append(m)
                if comes(attitudes.get(m, "altruist"), ledger[m], own, governance, typical):
                    came.append(m)
            for m in called:
                ledger[m].called += 1
            for m in came:
                ledger[m].came += 1
        # The phones keep their order, so that the same set gives the same job as elsewhere.
        team = [phone_of[m] for m in members if m == asker or m in came]
        if ok and came:
            outcome = run_job(job, constitution, team, model, **kwargs)
        else:
            outcome = run_job(job, alone, [phone_of[asker]], model, **kwargs)
        by_owner = {}
        for p in team:
            by_owner[p.owner] = by_owner.get(p.owner, 0.0) + outcome.work_by.get(p.id, 0.0)
        others = sum(v for m, v in by_owner.items() if m != asker)
        own.asked += 1
        own.own_s += by_owner.get(asker, 0.0)
        own.received_s += others
        for m, v in by_owner.items():
            if m != asker:
                ledger[m].given_s += v
        owner_of_phone = dict((p.id, p.owner) for p in team)
        for pid, found, partner_found in reading_pairs(outcome.entries):
            # Only work for others is audited: on her own question a member has no reason to shirk.
            if partner_found and pid in owner_of_phone and owner_of_phone[pid] != asker:
                acc = ledger[owner_of_phone[pid]]
                acc.paired += 1
                acc.missed += 0 if found else 1
        if governance.kind == "audit":
            for m in members:
                if not ledger[m].set_aside and fails_audit(ledger[m], governance):
                    ledger[m].set_aside = index + 1
        if ok and came:
            own.served += 1
            served_n += 1
            served_s += others
        rounds.append({"index": index, "task": task.id, "asker": asker, "entitled": ok,
                       "called": called, "came": came, "answer": outcome.answer,
                       "status": outcome.status, "wait_s": outcome.wait_s,
                       "work_s": outcome.work_s, "calls": outcome.calls,
                       "work_by": dict((m, round(v, 3)) for m, v in sorted(by_owner.items()))})
        if progress is not None:
            progress(index + 1, len(tasks))
    return {"rounds": rounds, "ledger": ledger}
