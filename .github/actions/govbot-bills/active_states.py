#!/usr/bin/env python3
"""Decide which states to download today, from Govbot's published bill index.

The posters only use actions from the last SINCE_DAYS days, but `govbot clone
all` downloads every state (~110 GB in Dec 2026), most of which has had no
activity for months (legislatures out of session). Govbot's site publishes a
small index (bills/index.json, ~16 KB) with each jurisdiction's newest bills.
A state is skipped only when the index shows its newest action is older than
SINCE_DAYS + MARGIN_DAYS. The margin covers the index trailing the data a
little (it is built from bill metadata twice a day, while the posters read the
activity logs: in Dec 2026 Puerto Rico's logs ran 26 days past its index entry).

Anything the index can't vouch for is downloaded: a state missing from it, a
state with no dated bills, an index that is unreachable, malformed or more
than MAX_INDEX_AGE_DAYS old, and a quiet state whose data repo was pushed after
the index was built (GitHub's repo list for each data account, newest push
first: about one call per account; in Dec 2026 Delaware and Iowa got
weeks of new actions hours after an index that still called them quiet, and
Govbot's scheduled rebuilds run hours late). Finished-session archives
(govbot-archive/) are not checked; if GitHub can't be read, every quiet state
counts as changed. Once a week (FULL_WEEKDAY, ISO 1 = Monday, UTC)
everything is downloaded anyway, and the quiet list is handed to the coverage
check, which warns if a "quiet" state actually has recent activity.

Prints two lines to stdout, for $GITHUB_OUTPUT:
  target=<"all" or space-separated codes>
  quiet=<space-separated codes the index calls quiet>
and a human summary to stderr. Never fails: any error means target=all.
"""
from __future__ import annotations

import json
import os
import sys
import urllib.request
from datetime import date, datetime, timedelta, timezone

INDEX_URL = "https://getgovbot.org/dashboard/bills/index.json"
MARGIN_DAYS = 30
MAX_INDEX_AGE_DAYS = 3
FULL_WEEKDAY = 1  # Monday (UTC)


def plan(index: dict, today: date, since_days: int) -> tuple[list[str] | None, list[str]]:
    """Return (codes to download, quiet codes). None means download everything."""
    try:
        built = datetime.fromisoformat(index["generated_at"].replace("Z", "+00:00")).date()
        repos = index["repos"]
        recent = index.get("recent") or {}
    except (KeyError, TypeError, ValueError, AttributeError):
        return None, []
    if (today - built).days > MAX_INDEX_AGE_DAYS or not repos:
        return None, []

    cutoff = (today - timedelta(days=since_days + MARGIN_DAYS)).isoformat()
    active, quiet = [], []
    for code in sorted(repos):
        # Future dates (effective dates) can't prove activity, so cap at today.
        dates = [str(b.get("latest_action") or "")[:10] for b in recent.get(code) or []]
        dates = [d for d in dates if d and d <= today.isoformat()]
        if dates and max(dates) < cutoff:
            quiet.append(code)
        else:
            active.append(code)
    return active, quiet


API = "https://api.github.com/orgs/"


def changed_since_index(quiet: list[str], repos: dict, built: datetime, list_pushed) -> list[str]:
    """Quiet codes with a current data repo pushed after the index was built.
    list_pushed(org, since) returns the names of org's repos pushed after `since`,
    or None when GitHub can't be read; then every quiet state counts as changed."""
    wanted = {}
    for code in quiet:
        entry = repos.get(code) or {}
        for name in [entry.get("repo"), *(entry.get("sessions") or {}).values()]:
            if isinstance(name, str) and "/" in name and not name.startswith("govbot-archive/"):
                wanted.setdefault(name.split("/")[0], set()).add(name)
    pushed = set()
    for org in sorted(wanted):  # one listing per account (govbot-data, govbot-history), not per repo
        names = list_pushed(org, built)
        if names is None:
            return list(quiet)
        pushed |= set(names)
    return [code for code in quiet
            if any(name in pushed for name in [(repos.get(code) or {}).get("repo"),
                                               *((repos.get(code) or {}).get("sessions") or {}).values()])]


def github_pushed_since(org: str, since: datetime) -> list[str] | None:
    """The org's public repos pushed after `since`, from GitHub's REST API: its repo
    list sorted newest push first, 100 a page, stopping at the first older one (one
    call on a normal day). The runner's token only lifts the rate limit."""
    names = []
    for page in range(1, 11):
        req = urllib.request.Request(f"{API}{org}/repos?sort=pushed&direction=desc&per_page=100&page={page}",
                                     headers={"Accept": "application/vnd.github+json"})
        token = os.environ.get("GH_TOKEN")
        if token:
            req.add_header("Authorization", f"Bearer {token}")
        try:
            with urllib.request.urlopen(req, timeout=20) as resp:
                rows = json.load(resp)
        except Exception:
            return None
        for row in rows:
            if not row.get("pushed_at") or parse_time(row["pushed_at"]) <= since:
                return names
            names.append(row["full_name"])
        if len(rows) < 100:
            return names
    return names


def parse_time(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def main() -> int:
    today = datetime.now(timezone.utc).date()
    since_days = int(os.environ.get("SINCE_DAYS") or 45)
    full_day = today.isoweekday() == FULL_WEEKDAY or os.environ.get("FULL_CLONE") == "true"

    try:
        with urllib.request.urlopen(INDEX_URL, timeout=30) as resp:
            index = json.load(resp)
    except Exception as e:  # network, HTTP or JSON error: download everything
        sys.stderr.write(f"Govbot's bill index unavailable ({e}); downloading every state.\n")
        index = {}

    active, quiet = plan(index, today, since_days)
    if active is None:
        sys.stderr.write("Govbot's bill index is missing or out of date; downloading every state.\n")
        print("target=all")
        print("quiet=")
        return 0

    changed = changed_since_index(quiet, index["repos"], parse_time(index["generated_at"]), github_pushed_since)
    if changed:
        sys.stderr.write(f"{len(changed)} state(s) the index calls quiet have data pushed since it was built "
                         f"({index['generated_at']}), or GitHub couldn't be read; "
                         f"downloading them: {' '.join(changed)}.\n")
        active = sorted(active + changed)
        quiet = [c for c in quiet if c not in changed]

    if full_day:
        sys.stderr.write(f"Weekly full download: every state. The index calls {len(quiet)} quiet "
                         f"({' '.join(quiet) or 'none'}); the coverage check will confirm.\n")
        print("target=all")
    else:
        sys.stderr.write(f"Downloading {len(active)} state(s) active in the last "
                         f"{since_days + MARGIN_DAYS} days per Govbot's index; skipping "
                         f"{len(quiet)} quiet: {' '.join(quiet) or 'none'}.\n")
        print(f"target={' '.join(active) if active else 'all'}")
    print(f"quiet={' '.join(quiet)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
