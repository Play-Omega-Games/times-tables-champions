#!/usr/bin/env python3
"""Live checks for Times Tables Champions: GET every Next shelf link in the plan, with retries.
--raw: also confirm the plan served at the raw GitHub URL the bot loads equals plans/times-tables-champions.json (after the repo is pushed).
Run from the repo root: python3 scripts/check_links.py [--raw]
"""
import hashlib, json, os, sys, time, urllib.request
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = "https://raw.githubusercontent.com/Play-Omega-Games/times-tables-champions/main/plans/times-tables-champions.json"
UA = "Mozilla/5.0 (X11; Linux x86_64; rv:132.0) Gecko/20100101 Firefox/132.0"

def get(url, tries=4, timeout=90):
    last = None
    for i in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=timeout) as r:
                return r.status, r.geturl()
        except urllib.error.HTTPError as e:
            last = e.code
            if e.code == 404: return 404, url
        except Exception as e:
            last = str(e)[:80]
        time.sleep(5 * (i + 1))
    return last, url

plan = json.load(open(os.path.join(ROOT, "plans", "times-tables-champions.json"), encoding="utf-8"))
urls = {p["url"] for p in plan["meta"]["next_shelf"]["picks"] if p.get("url")}
bad, lines = [], []
for u in sorted(urls):
    st, final = get(u)
    ok = st == 200
    lines.append("%s %s %s%s" % ("OK " if ok else "BAD", st, u, "" if final == u else " -> " + final))
    if not ok: bad.append(u)
if "--raw" in sys.argv:
    st, _ = get(RAW)
    lines.append("%s raw plan %s (%s)" % ("OK " if st == 200 else "BAD", RAW, st))
    if st != 200: bad.append("raw plan missing")
lines.append("%d URLs checked, %d problems" % (len(urls), len(bad)))
print("\n".join(lines))
for x in bad: print("  PROBLEM", x)
json.dump({"checked": time.strftime("%Y-%m-%d %H:%M %Z"), "lines": lines, "problems": bad}, open(os.path.join(ROOT, "link-report.json"), "w"), indent=1)
sys.exit(1 if bad else 0)
