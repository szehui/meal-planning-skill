#!/usr/bin/env python3
"""Manage the meal-planning cooked-history for repeat-avoidance + feedback gate.

Source of truth: wiki/projects/recipe-planner/cooked-history.json

Commands:
  pending                          # accepted recipes still missing feedback (feedback gate)
  recent [--weeks N]               # URLs cooked within lookback window (hard-exclude set)
  accept --url U --name N [--source S] [--serves 4] [--sodium 534] [--tier acceptable]
  rate --url U --rating 1-5 --cook-again yes|no|maybe [--notes "..."]
  reject --url U --name N [--reason "..."]   # add to rejected-recipes.md + history

Design:
- `accept` adds an entry with status=accepted, user_rating=null (feedback pending).
- `rate` fills user_rating/cooked_again/notes; cook_again=no flips status to rejected
  and appends to rejected-recipes.md.
- `recent` returns accepted/cooked URLs inside the lookback window for exclusion.
Exit 0 always unless bad args; prints JSON where useful.
"""
import argparse
import json
import os
import sys
from datetime import datetime, timedelta, timezone

DEFAULT_ROOT = os.path.expanduser("~/personal-wiki/projects/recipe-planner")
ROOT = os.environ.get("RECIPE_PLANNER_ROOT", DEFAULT_ROOT)
HIST = os.path.join(ROOT, "cooked-history.json")
REJECTED_MD = os.path.join(ROOT, "rejected-recipes.md")


def load():
    if not os.path.exists(HIST):
        return {"recipes": []}
    with open(HIST) as f:
        return json.load(f)


def save(data):
    os.makedirs(os.path.dirname(HIST), exist_ok=True)
    tmp = HIST + ".tmp"
    with open(tmp, "w") as f:
        json.dump(data, f, indent=2)
        f.write("\n")
    os.replace(tmp, HIST)


def today():
    return datetime.now(timezone.utc).astimezone().strftime("%Y-%m-%d")


def find(data, url):
    for r in data["recipes"]:
        if r["url"] == url:
            return r
    return None


def cmd_accept(a):
    data = load()
    if find(data, a.url):
        print(f"already recorded: {a.url}")
        return
    data["recipes"].append({
        "url": a.url,
        "name": a.name,
        "source": a.source,
        "serves": a.serves,
        "sodium_mg": a.sodium,
        "sodium_tier": a.tier,
        "accepted_on": today(),
        "status": "accepted",
        "user_rating": None,
        "cooked_again": None,
        "notes": "",
    })
    save(data)
    print(f"accepted: {a.name}")


def cmd_rate(a):
    data = load()
    r = find(data, a.url)
    if not r:
        print(f"not found: {a.url}", file=sys.stderr)
        sys.exit(2)
    r["user_rating"] = a.rating
    r["cooked_again"] = a.cook_again
    r["notes"] = a.notes or ""
    r["rated_on"] = today()
    if a.cook_again == "no":
        r["status"] = "rejected"
        _append_rejected(r["name"], r["url"], a.notes or "cooked_again=no")
    save(data)
    print(f"rated: {r['name']} -> {a.rating}/5, cook again={a.cook_again}")


def cmd_reject(a):
    data = load()
    r = find(data, a.url)
    if r:
        r["status"] = "rejected"
        r["notes"] = a.reason or r.get("notes", "")
    else:
        data["recipes"].append({
            "url": a.url, "name": a.name, "source": None, "serves": None,
            "sodium_mg": None, "sodium_tier": None, "accepted_on": today(),
            "status": "rejected", "user_rating": None, "cooked_again": "no",
            "notes": a.reason or "",
        })
    save(data)
    _append_rejected(a.name, a.url, a.reason or "rejected")
    print(f"rejected: {a.name}")


def _append_rejected(name, url, reason):
    os.makedirs(os.path.dirname(REJECTED_MD), exist_ok=True)
    line = f"- {name} — {url} — {reason} — added {today()}\n"
    if not os.path.exists(REJECTED_MD):
        with open(REJECTED_MD, "w") as f:
            f.write("# Rejected Recipes (permanent excludes)\n\n## Rejected\n\n")
    with open(REJECTED_MD, "r") as f:
        content = f.read()
    if url in content:
        return
    with open(REJECTED_MD, "a") as f:
        f.write(line)


def cmd_pending(_a):
    data = load()
    pending = [r for r in data["recipes"]
               if r.get("status") == "accepted" and r.get("user_rating") is None]
    if not pending:
        print("none")
        return
    for r in pending:
        print(f"{r['name']}\t{r['url']}\taccepted {r['accepted_on']}")


def cmd_recent(a):
    data = load()
    cutoff = (datetime.now(timezone.utc).astimezone()
              - timedelta(weeks=a.weeks)).strftime("%Y-%m-%d")
    for r in data["recipes"]:
        if r.get("status") in ("accepted", "cooked") and r.get("accepted_on", "") >= cutoff:
            print(r["url"])


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)

    pa = sub.add_parser("accept")
    pa.add_argument("--url", required=True)
    pa.add_argument("--name", required=True)
    pa.add_argument("--source", default=None)
    pa.add_argument("--serves", type=int, default=None)
    pa.add_argument("--sodium", type=int, default=None)
    pa.add_argument("--tier", default=None)
    pa.set_defaults(func=cmd_accept)

    pr = sub.add_parser("rate")
    pr.add_argument("--url", required=True)
    pr.add_argument("--rating", type=int, choices=range(1, 6), required=True)
    pr.add_argument("--cook-again", dest="cook_again", required=True,
                    choices=["yes", "no", "maybe"])
    pr.add_argument("--notes", default="")
    pr.set_defaults(func=cmd_rate)

    pj = sub.add_parser("reject")
    pj.add_argument("--url", required=True)
    pj.add_argument("--name", required=True)
    pj.add_argument("--reason", default="")
    pj.set_defaults(func=cmd_reject)

    pp = sub.add_parser("pending")
    pp.set_defaults(func=cmd_pending)

    pc = sub.add_parser("recent")
    pc.add_argument("--weeks", type=int, default=4)
    pc.set_defaults(func=cmd_recent)

    a = ap.parse_args()
    a.func(a)


if __name__ == "__main__":
    main()
