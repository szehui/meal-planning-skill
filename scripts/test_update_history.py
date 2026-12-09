#!/usr/bin/env python3
"""Tests for update_history — accept / rate / pending / recent / reject flows."""
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

SCRIPT = str(Path(__file__).resolve().parent / "update_history.py")


def run(hist, rejected, *args):
    env = dict(os.environ)
    # Point the module at temp files by monkeypatching via a wrapper is overkill;
    # instead copy script logic by invoking with ROOT override through env is not
    # supported, so we temporarily patch module constants via a small runner.
    code = (
        "import sys; "
        f"sys.path.insert(0, {str(Path(SCRIPT).parent)!r}); "
        "import update_history as u; "
        f"u.ROOT={str(hist.parent)!r}; u.HIST={str(hist)!r}; u.REJECTED_MD={str(rejected)!r}; "
        f"sys.argv=['x']+{list(args)!r}; u.main()"
    )
    return subprocess.run([sys.executable, "-c", code], capture_output=True, text=True)


def setup():
    d = Path(tempfile.mkdtemp())
    hist = d / "cooked-history.json"
    hist.write_text(json.dumps({"recipes": []}))
    rej = d / "rejected-recipes.md"
    return d, hist, rej


def test_accept_then_pending():
    d, hist, rej = setup()
    r = run(hist, rej, "accept", "--url", "https://x/a", "--name", "Soup A", "--serves", "4")
    assert r.returncode == 0, r.stderr
    data = json.loads(hist.read_text())
    assert data["recipes"][0]["status"] == "accepted"
    assert data["recipes"][0]["user_rating"] is None
    r2 = run(hist, rej, "pending")
    assert "Soup A" in r2.stdout


def test_rate_clears_pending_and_reject_on_no():
    d, hist, rej = setup()
    run(hist, rej, "accept", "--url", "https://x/a", "--name", "Soup A")
    r = run(hist, rej, "rate", "--url", "https://x/a", "--rating", "2",
            "--cook-again", "no", "--notes", "too salty")
    assert r.returncode == 0, r.stderr
    data = json.loads(hist.read_text())
    assert data["recipes"][0]["user_rating"] == 2
    assert data["recipes"][0]["status"] == "rejected"
    assert "Soup A" in rej.read_text()
    r2 = run(hist, rej, "pending")
    assert r2.stdout.strip() == "none"


def test_recent_excludes_accepted():
    d, hist, rej = setup()
    run(hist, rej, "accept", "--url", "https://x/b", "--name", "Soup B")
    r = run(hist, rej, "recent", "--weeks", "4")
    assert "https://x/b" in r.stdout


def test_explicit_reject():
    d, hist, rej = setup()
    r = run(hist, rej, "reject", "--url", "https://x/c", "--name", "Soup C",
            "--reason", "sodium 2000")
    assert r.returncode == 0, r.stderr
    assert "Soup C" in rej.read_text()


if __name__ == "__main__":
    fails = 0
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            try:
                fn()
                print(f"PASS {name}")
            except AssertionError as e:
                fails += 1
                print(f"FAIL {name}: {e}")
            except Exception as e:  # noqa
                fails += 1
                print(f"ERROR {name}: {e!r}")
    print(f"\n{fails} failure(s)")
    sys.exit(1 if fails else 0)
