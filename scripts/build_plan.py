#!/usr/bin/env python3
"""Build plans/times-tables-champions.json for Times Tables Champions (Omega Home Library, Story Shelf, ages 7 to 10).

data/times-tables.json holds the reviewed plan: every trick, story, game and prompt is original Omega Games writing.
This script checks it, adds the 13 fact families (each table times 0 to 12) and the family order for each starting choice,
and writes plans/times-tables-champions.json.
Run from the repo root: python3 scripts/build_plan.py
"""
import json, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
src = json.load(open(os.path.join(ROOT, "data", "times-tables.json"), encoding="utf-8"))
meta = src["meta"]
need = ("plan", "shelf", "ages", "base_order", "start_orders", "intro_order", "boxes", "next_shelf", "contact", "license")
missing = [k for k in need if k not in meta]
if missing:
    sys.exit("meta is missing: " + ", ".join(missing))
tables = sorted(f["table"] for f in src["families"])
if tables != list(range(13)):
    sys.exit("families must be the tables 0 to 12")
if sorted(meta["base_order"]) != list(range(13)) or sorted(meta["intro_order"]) != list(range(13)):
    sys.exit("base_order and intro_order must each list 0 to 12 once")

fams = []
for f in sorted(src["families"], key=lambda x: x["table"]):
    n = f["table"]
    facts = [{"id": "%dx%d" % (n, m), "a": n, "b": m, "product": n * m, "twin": "%dx%d" % (m, n)} for m in range(13)]
    intro = ["%dx%d" % (n, m) for m in meta["intro_order"]]
    fams.append(dict(f, id="t%d" % n, facts=facts, intro=intro))

orders = {}
for key, order in meta["start_orders"].items():
    if isinstance(order, list):
        orders[key] = ["t%d" % n for n in order]
for n in range(13):
    orders["pick %ds" % n] = ["t%d" % n] + ["t%d" % m for m in meta["base_order"] if m != n]

out = {"meta": dict(meta, orders=orders), "families": fams, "games": src["games"], "prompts": src["prompts"]}
dst = os.path.join(ROOT, "plans", "times-tables-champions.json")
os.makedirs(os.path.dirname(dst), exist_ok=True)
open(dst, "w", encoding="utf-8").write(json.dumps(out, indent=1, ensure_ascii=False) + "\n")
print("wrote plans/times-tables-champions.json with %d families, %d facts, %d games" % (len(fams), sum(len(f["facts"]) for f in fams), len(src["games"])))
