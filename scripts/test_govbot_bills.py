#!/usr/bin/env python3
"""Offline checks for the shared download step (.github/actions/govbot-bills):
which states a day skips because Govbot's index calls them quiet, that any
doubt means downloading everything, and that Monday's full download flags a
"quiet" state that really had recent activity. Nothing is fetched.
Run: python3 scripts/test_govbot_bills.py"""
from __future__ import annotations

import sys
from datetime import date, datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / ".github" / "actions" / "govbot-bills"))

import active_states as a  # noqa: E402
import filter_by_date as f  # noqa: E402

TODAY = date(2026, 12, 2)


def index(**recent):
    return {
        "generated_at": "2026-12-02T05:58:42Z",
        "repos": {code: {} for code in ["gu", "ma", "mi", "pr", "usa", "xx"]},
        "recent": {code: [{"latest_action": d} for d in dates] for code, dates in recent.items()},
    }


def check(name, got, want):
    if got != want:
        print(f"FAIL {name}: got {got!r}, want {want!r}")
        sys.exit(1)
    print(f"ok   {name}")


idx = index(
    ma=["2026-08-31", "2026-08-01"],   # quiet: older than 45 + 30 days
    mi=["2026-12-01"],                 # active
    pr=["2026-10-09"],                 # inside the margin, so kept
    usa=["2027-01-01", "2026-06-01"],  # a future date proves nothing: quiet
    gu=[],                             # no dated bills: kept
)                                      # xx: missing from recent: kept
active, quiet = a.plan(idx, TODAY, 45)
check("quiet states are skipped", quiet, ["ma", "usa"])
check("everything else is downloaded", active, ["gu", "mi", "pr", "xx"])

old = dict(idx, generated_at="2026-11-20T00:00:00Z")
check("an old index means everything", a.plan(old, TODAY, 45), (None, []))
check("a malformed index means everything", a.plan({"repos": {}}, TODAY, 45), (None, []))
check("an empty index means everything", a.plan({}, TODAY, 45), (None, []))

built = a.parse_time("2026-12-07T05:45:30Z")
repos = {
    "de": {"repo": "govbot-history/de-legislation-data", "sessions": {"153": "govbot-data/de-153"}},
    "ia": {"repo": "govbot-history/ia-legislation-data", "sessions": {"2025": "govbot-data/ia-2025-2026"}},
    "ok": {"repo": "govbot-history/ok-legislation-data", "sessions": {"2025": "govbot-archive/ok-2025"}},
    "vi": {"repo": "govbot-history/vi-legislation-data"},
}
pushes = {
    "govbot-history/de-legislation-data": "2026-11-01T00:00:00Z",
    "govbot-data/de-153": "2026-12-07T16:10:00Z",            # pushed after the index: changed
    "govbot-history/ia-legislation-data": "2026-12-01T00:00:00Z",
    "govbot-data/ia-2025-2026": "2026-12-07T05:00:00Z",       # before the index: still quiet
    "govbot-history/ok-legislation-data": "2026-11-01T00:00:00Z",
    "govbot-archive/ok-2025": "2026-12-07T20:00:00Z",         # an archive: never checked
}
seen = []
def lookup(name):
    seen.append(name)
    return a.parse_time(pushes[name]) if name in pushes else None  # vi: unreadable
check("a quiet state pushed after the index is downloaded; unreadable counts as changed",
      a.changed_since_index(["de", "ia", "ok", "vi"], repos, built, lookup), ["de", "vi"])
check("finished-session archives aren't looked up", "govbot-archive/ok-2025" in seen, False)
check("no quiet states, no lookups", a.changed_since_index([], repos, built, lookup), [])

day = 86400
cutoff = int(datetime(2026, 10, 18, tzinfo=timezone.utc).timestamp())
newest = {"MA": cutoff + 3 * day, "US": cutoff - 90 * day}
wrong = f._check_index_quiet(newest, "ma usa", cutoff)
check("Monday flags a 'quiet' state with recent activity", len(wrong), 1)
check("...and names it", wrong[0].startswith("Govbot's index calls MA quiet"), True)
check("a truly quiet state isn't flagged", f._check_index_quiet(newest, "usa", cutoff), [])
check("no quiet list, no warnings", f._check_index_quiet(newest, "", cutoff), [])

# The weekly digests end their week on the shared download's date.
import os  # noqa: E402
from unittest import mock  # noqa: E402

os.environ.setdefault("BOT_TOPIC", "labor")
sys.path.insert(0, str(Path(__file__).resolve().parent))
import post_to_bluesky as pb  # noqa: E402

fri, sat = datetime(2026, 12, 4), datetime(2026, 12, 5)
with mock.patch.object(pb, "local_today", return_value=sat):
    for value, want, name in [
        ("2026-12-04", fri, "Saturday's digest ends its week on Friday's download"),
        ("", sat, "no shared date: the week ends today"),
        ("2026-11-20", sat, "a stale date is ignored"),
        ("2026-12-09", sat, "a future date is ignored"),
        ("not-a-date", sat, "a bad date is ignored"),
    ]:
        with mock.patch.dict(os.environ, {"DIGEST_WEEK_END": value}):
            check(name, pb.digest_today(), want)
print("all passed")
