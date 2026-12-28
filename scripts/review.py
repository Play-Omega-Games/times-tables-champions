#!/usr/bin/env python3
"""Reference model of the Times Tables Champions practice and spaced review rules.

The practice skill describes these rules in words; this script is the same rules in code, so the tests can
simulate weeks of practice (misses, correct answers, unanswered practices, Start over) and check them.
Practice days are counted, not calendar days: practice day 1 is the first practice sent, and each later
practice day adds one, so the spacing works the same for 2, 3 or 5 days a week.

Fact state: box 0 to 4, due (practice day number), introduced (practice day or null), misses, rights.
Boxes and intervals (practice days until the fact comes back):
  0 Again soon 1 | 1 Learning 2 | 2 Getting there 3 | 3 Solid 5 | 4 Champion 8
A correct answer moves a fact up one box (top is 4). A miss moves it to box 0, due the next practice day.
A fact is championed (solid) at box 3 or 4. A family is championed when all 13 of its facts are at box 3 or 4.

Usage: python3 scripts/review.py demo [--start "2s"] [--age 8] [--days 40]
"""
import json, os, sys, copy

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PLAN = json.load(open(os.path.join(ROOT, "plans", "times-tables-champions.json"), encoding="utf-8"))
META = PLAN["meta"]
INTERVAL = {int(k): v["interval_practice_days"] for k, v in META["boxes"].items()}
CHAMP = META["champion_box"]
FAM = {f["id"]: f for f in PLAN["families"]}


def new_state(start="2s", age="8"):
    return {
        "start": start, "age": str(age), "order": list(META["orders"][start]), "position": 0,
        "practice_day": 0,
        "facts": {},
        "practiced": [], "skipped": [],
        "champion facts": [], "families championed": [], "counted": [],
        "open practice": None, "unanswered in a row": 0, "holding": False, "hold line sent": False,
        "streak": 0, "best streak": 0, "practice days delivered": 0, "last delivered date": None, "paused": False,
    }


def fact(st, fid):
    if fid not in st["facts"]:
        st["facts"][fid] = {"box": 0, "due": None, "introduced": None, "misses": 0, "rights": 0}
    return st["facts"][fid]


def current_family(st):
    return st["order"][st["position"]] if st["position"] < len(st["order"]) else None


def family_done(st, fam_id):
    return all(fact(st, x["id"])["box"] >= CHAMP for x in FAM[fam_id]["facts"])


def advance_families(st):
    moved = []
    while current_family(st) and family_done(st, current_family(st)):
        fam = current_family(st)
        if fam not in st["families championed"]:
            st["families championed"].append(fam)
        moved.append(fam)
        st["position"] += 1
    return moved


def build_practice(st):
    """Pick today's questions for the practice day after st['practice_day']. Does not change state."""
    day = st["practice_day"] + 1
    introduced = {k: v for k, v in st["facts"].items() if v["introduced"] is not None}
    due = [k for k, v in introduced.items() if v["due"] is not None and v["due"] <= day]
    missed = sorted([k for k in due if introduced[k]["box"] == 0], key=lambda k: (introduced[k]["due"], k))
    review = sorted([k for k in due if introduced[k]["box"] > 0], key=lambda k: (introduced[k]["due"], introduced[k]["box"], k))
    fam0 = current_family(st)
    # due reviews of the current family go before reviews of earlier families, so the family being learned keeps moving
    review = [k for k in review if fam0 and k.split("x")[0] == fam0[1:]] + [k for k in review if not (fam0 and k.split("x")[0] == fam0[1:])]
    qs = missed[:META["max_due_missed"]] + review[:META["max_due_review"]]
    fam = current_family(st)
    new = []
    if fam:
        limit = META["new_facts_per_practice"][st["age"]]
        for fid in FAM[fam]["intro"]:
            if len(new) >= limit:
                break
            if fact(st, fid)["introduced"] is None:
                new.append(fid)
    qs += new
    # fill with other due facts, then with current-family facts not yet solid, then with the soonest upcoming reviews
    for k in missed[META["max_due_missed"]:] + review[META["max_due_review"]:]:
        if len(qs) >= META["max_questions"]:
            break
        qs.append(k)
    # current-family facts not yet solid join only to fill a short practice (fewer than 6), soonest due first,
    # so a fact answered right is not asked again before its due day while there is other work
    if fam and len(qs) < 6:
        extra = sorted([fid for fid in FAM[fam]["intro"] if fact(st, fid)["introduced"] is not None
                        and fact(st, fid)["box"] < CHAMP and fid not in qs], key=lambda k: (fact(st, k)["due"] or 0, k))
        qs += extra[: 6 - len(qs)]
    if len(qs) < 4:
        upcoming = sorted([k for k, v in introduced.items() if k not in qs], key=lambda k: (introduced[k]["due"] or 0, k))
        qs += upcoming[: 6 - len(qs)]
    return {"day": day, "family": fam, "new": new, "questions": qs[:META["max_questions"]]}


def deliver(st, date):
    """Routine fires on a practice day. Returns what to send: ('practice', p), ('ready',), ('nothing', reason)."""
    if st["paused"]:
        return ("nothing", "paused")
    if st["last delivered date"] == date:
        return ("nothing", "already delivered today")
    if st["holding"]:
        return ("nothing", "holding until the owner answers or says ready")
    op = st["open practice"]
    if op is not None and not op["answered"]:
        st["unanswered in a row"] += 1
        if st["unanswered in a row"] >= 2:
            st["holding"] = True
            st["hold line sent"] = True
            return ("ready",)
        # second delivery: send the same open practice again, never a new one
        op["deliveries"] += 1
        st["last delivered date"] = date
        st["practice days delivered"] += 1
        return ("practice", op)
    p = build_practice(st)
    st["practice_day"] = p["day"]
    for fid in p["new"]:
        fact(st, fid)["introduced"] = p["day"]
        fact(st, fid)["due"] = p["day"]
    p = dict(p, answered=False, deliveries=1)
    st["open practice"] = p
    st["last delivered date"] = date
    st["practice days delivered"] += 1
    return ("practice", p)


def answer(st, results):
    """Owner reports results for the open practice: {fact id: True (right) or False (missed)}.
    Facts in the practice with no result are left as they are (due again next practice day)."""
    op = st["open practice"]
    if op is None:
        return []
    day = op["day"]
    events = []
    for fid in op["questions"]:
        if fid not in results:
            continue
        f = fact(st, fid)
        was_missed = f["misses"] > 0 and f["box"] == 0
        if results[fid]:
            f["rights"] += 1
            f["box"] = min(f["box"] + 1, 4)
            if was_missed:
                events.append(("comeback", fid))
            if f["box"] >= CHAMP and fid not in st["champion facts"]:
                st["champion facts"].append(fid)
        else:
            f["misses"] += 1
            f["box"] = 0
        f["due"] = day + INTERVAL[f["box"]]
        if fid not in st["counted"]:
            st["counted"].append(fid)
    for fid in op["questions"]:
        if fid not in results:
            f = fact(st, fid)
            f["due"] = day + 1
    if op["family"] and op["family"] not in st["practiced"]:
        st["practiced"].append(op["family"])
    op["answered"] = True
    st["unanswered in a row"] = 0
    st["holding"] = False
    st["hold line sent"] = False
    st["streak"] += 1
    st["best streak"] = max(st["best streak"], st["streak"])
    for fam in advance_families(st):
        events.append(("family championed", fam))
    return events


def ready(st):
    """Owner says they are ready while holding: resend the open practice, no new one."""
    st["holding"] = False
    return st["open practice"]


def start_over(st):
    keep = {k: copy.deepcopy(st[k]) for k in ("champion facts", "families championed", "counted", "streak", "best streak",
                                              "practice days delivered", "last delivered date")}
    st["position"] = 0
    st["practiced"] = []
    st["skipped"] = []
    st["facts"] = {}
    st["practice_day"] = 0
    st["open practice"] = None
    st["unanswered in a row"] = 0
    st["holding"] = False
    st.update(keep)
    return st


def demo(argv):
    start = argv[argv.index("--start") + 1] if "--start" in argv else "2s"
    age = argv[argv.index("--age") + 1] if "--age" in argv else "8"
    days = int(argv[argv.index("--days") + 1]) if "--days" in argv else 40
    st = new_state(start, age)
    for d in range(1, days + 1):
        kind = deliver(st, "d%d" % d)
        if kind[0] != "practice":
            print("day", d, kind)
            continue
        p = kind[1]
        res = {q: not (q.endswith("x7") or q.endswith("x8")) or d % 3 == 0 for q in p["questions"]}
        ev = answer(st, res)
        print("practice day %d, family %s: %s | new %s | %s" % (p["day"], p["family"], " ".join(p["questions"]), " ".join(p["new"]),
                                                             ", ".join("%s %s" % e for e in ev)))
    print("champion facts %d, families championed %s" % (len(st["champion facts"]), st["families championed"]))


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "demo":
        demo(sys.argv)
    else:
        print(__doc__)
