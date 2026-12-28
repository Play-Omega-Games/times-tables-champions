#!/usr/bin/env python3
"""Offline checks for plans/times-tables-champions.json and the spaced review model in scripts/review.py.
Run from the repo root: python3 tests/test_plan.py"""
import json, os, sys, importlib.util
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
plan = json.load(open(os.path.join(ROOT, "plans", "times-tables-champions.json"), encoding="utf-8"))
spec = importlib.util.spec_from_file_location("review", os.path.join(ROOT, "scripts", "review.py"))
rv = importlib.util.module_from_spec(spec); spec.loader.exec_module(rv)
res = []
def check(name, ok, info=""):
    res.append((name, bool(ok), info))

meta, F = plan["meta"], plan["families"]
check("13 families", len(F) == 13, len(F))
check("families are tables 0 to 12", sorted(f["table"] for f in F) == list(range(13)))
check("169 facts", sum(len(f["facts"]) for f in F) == 169)
for f in F:
    n = f["table"]
    check(f["id"] + ": fields", all(f.get(k) for k in ("name", "trick", "skip_count", "story", "example", "intro")))
    check(f["id"] + ": products are right", all(x["product"] == x["a"] * x["b"] and x["a"] == n for x in f["facts"]) and sorted(x["b"] for x in f["facts"]) == list(range(13)))
    check(f["id"] + ": intro lists every fact once", sorted(f["intro"]) == sorted(x["id"] for x in f["facts"]))
    ex = f["example"].replace(" ", "")
    a, rest = ex.split("x"); b, p = rest.split("=")
    check(f["id"] + ": example is right", int(a) * int(b) == int(p))
    sc = [int(v) for v in f["skip_count"].rstrip(".").split(",") if v.strip().isdigit()]
    check(f["id"] + ": skip count counts by the table", all(v == n * (i + 1) for i, v in enumerate(sc)), f["skip_count"])
ids = ["t%d" % n for n in range(13)]
for k, o in meta["orders"].items():
    check("order %s lists every family once" % k, sorted(o) == sorted(ids))
check("2s order starts with 2s", meta["orders"]["2s"][0] == "t2")
check("5s and 10s order starts 5s, 10s", meta["orders"]["5s and 10s"][:2] == ["t5", "t10"])
check("pick 7s starts with 7s", meta["orders"]["pick 7s"][0] == "t7")
check("boxes 0 to 4 with growing intervals", [meta["boxes"][str(i)]["interval_practice_days"] for i in range(5)] == [1, 2, 3, 5, 8])
check("shelf is Story Shelf, ages 7 to 10", meta["shelf"] == "Story Shelf" and meta["ages"] == "7 to 10")
check("contact line", meta["contact"] == "Questions or ideas? Contact Omega Games at john@playomega.games.")
picks = meta["next_shelf"]["picks"]
check("Next shelf picks have https links", len(picks) >= 2 and all(p["url"].startswith("https://x.ai/bot/") for p in picks))
check("at least 8 games", len(plan["games"]) >= 8)
for g in plan["games"]:
    check(g["id"] + ": game fields", all(g.get(k) for k in ("title", "how", "grown_up", "ages")) and g["ages"] in ("all", "7", "9 to 10"))
check("unanswered rule names Ready when you are", "Ready when you are." in meta["unanswered_rule"])
own = json.dumps(plan, ensure_ascii=False)
check("no em or en dashes, no double hyphen", "\u2014" not in own and "\u2013" not in own and " " + "-" * 2 + " " not in own)

# ---- spaced review model
def run(st, results_fn, days, date0=1):
    log = []
    for d in range(days):
        k = rv.deliver(st, "day%d" % (date0 + d))
        log.append(k)
        if k[0] == "practice":
            r = results_fn(k[1], d)
            if r is not None:
                rv.answer(st, r)
    return log

st = rv.new_state("2s", "8")
k = rv.deliver(st, "a")
p = k[1]
check("first practice is the 2s with 4 new facts for age 8", p["family"] == "t2" and len(p["new"]) == 4, p)
st7 = rv.new_state("2s", "7")
check("age 7 gets 3 new facts", len(rv.deliver(st7, "a")[1]["new"]) == 3)

# missed fact returns next practice day; correct facts space out
st = rv.new_state("2s", "8")
p = rv.deliver(st, "a")[1]
miss = p["questions"][0]
rv.answer(st, {q: q != miss for q in p["questions"]})
check("missed fact goes to box 0, due next practice day", st["facts"][miss]["box"] == 0 and st["facts"][miss]["due"] == 2)
right = p["questions"][1]
check("right fact moves to box 1, due 2 practice days later", st["facts"][right]["box"] == 1 and st["facts"][right]["due"] == 3)
p2 = rv.deliver(st, "b")[1]
check("missed fact is in the next practice", miss in p2["questions"], p2)
check("right fact is not due the next practice", right not in p2["questions"] or right in p2["new"])
rv.answer(st, {q: True for q in p2["questions"]})
check("comeback: missed fact right moves to box 1", st["facts"][miss]["box"] == 1)
boxes = []
b = 0
for i in range(5):
    b = min(b + 1, 4); boxes.append(rv.INTERVAL[b])
check("correct facts space out 2, 3, 5, 8, 8", boxes == [2, 3, 5, 8, 8], boxes)

# all correct: family championed and next family starts
st = rv.new_state("2s", "8")
log = run(st, lambda p, d: {q: True for q in p["questions"]}, 30)
check("all correct: 2s championed and 5s started within 30 practices", "t2" in st["families championed"] and st["position"] >= 1, (st["families championed"], st["position"]))
check("all correct: every practice has at most 10 questions", all(len(k[1]["questions"]) <= 10 for k in log if k[0] == "practice"))
check("champion facts counted once", len(st["champion facts"]) == len(set(st["champion facts"])))

# a fact always missed keeps the family open but the practice stays bounded
st = rv.new_state("2s", "8")
log = run(st, lambda p, d: {q: not q.endswith("x7") for q in p["questions"]}, 25)
check("always-missed fact stays in box 0 and keeps coming back", st["facts"]["2x7"]["box"] == 0 and sum("2x7" in k[1]["questions"] for k in log if k[0] == "practice") >= 15)
check("always-missed fact: practices stay at most 10 questions", all(len(k[1]["questions"]) <= 10 for k in log if k[0] == "practice"))

# unanswered
st = rv.new_state("2s", "8")
k1 = rv.deliver(st, "mon")
k2 = rv.deliver(st, "wed")
check("first unanswered: same practice sent again (second delivery)", k2[0] == "practice" and k2[1]["questions"] == k1[1]["questions"] and k2[1]["deliveries"] == 2)
check("unanswered: no fact box changes", all(v["box"] == 0 and v["misses"] == 0 for v in st["facts"].values()))
k3 = rv.deliver(st, "fri")
check("two unanswered deliveries: one Ready when you are line", k3 == ("ready",) and st["holding"])
k4 = rv.deliver(st, "mon2")
k5 = rv.deliver(st, "wed2")
check("holding: later runs send nothing", k4[0] == "nothing" and k5[0] == "nothing")
check("hold line does not add practice days delivered", st["practice days delivered"] == 2, st["practice days delivered"])
op = rv.ready(st)
check("ready: resends the open practice, no new one", op["questions"] == k1[1]["questions"] and not st["holding"])
rv.answer(st, {q: True for q in op["questions"]})
k6 = rv.deliver(st, "fri2")
check("after answering, a new practice is built", k6[0] == "practice" and k6[1]["day"] == 2)

# same day twice sends nothing
st = rv.new_state()
rv.deliver(st, "x")
check("second run on the same day sends nothing", rv.deliver(st, "x")[0] == "nothing")
st["paused"] = True
check("paused sends nothing", rv.deliver(st, "y")[0] == "nothing")

# start over
st = rv.new_state("5s and 10s", "8")
run(st, lambda p, d: {q: True for q in p["questions"]}, 30)
before = {k: json.dumps(st[k]) for k in ("champion facts", "families championed", "streak", "best streak", "practice days delivered")}
rv.start_over(st)
check("Start over sets position back to 0 and clears fact boxes", st["position"] == 0 and st["facts"] == {} and st["practiced"] == [])
check("Start over keeps champion facts, families championed, streak, best streak, practice days delivered", all(json.dumps(st[k]) == v for k, v in before.items()))
n_ch = len(st["champion facts"])
run(st, lambda p, d: {q: True for q in p["questions"]}, 30)
check("second time through: champion facts counted once", len(st["champion facts"]) == len(set(st["champion facts"])) and len(st["champion facts"]) >= n_ch)
check("families championed counted once", len(st["families championed"]) == len(set(st["families championed"])))

# every starting choice reaches the end when all answers are right
for start in ["2s", "5s and 10s", "pick 7s", "pick 0s"]:
    st = rv.new_state(start, "9 to 10")
    run(st, lambda p, d: {q: True for q in p["questions"]}, 260)
    check("start %s: all 13 families championed with all right" % start, len(st["families championed"]) == 13, len(st["families championed"]))

bad = [r for r in res if not r[1]]
print("%d of %d plan and review checks passed" % (len(res) - len(bad), len(res)))
for n, ok, info in bad: print("FAIL", n, info)
sys.exit(1 if bad else 0)
