#!/usr/bin/env python3
"""Is posting healthy? Prints problems; the workflow turns them into one GitHub issue, which GitHub emails.

Looks in Buffer, which also shows posts that Make put on the page."""
import datetime as D
import json
import os
import subprocess
import sys

import buffer_post as B
import planner as P


def problems(now, mode, paused, expected, live, waiting, errors, make_end, runs, last_commit, s, quiet=True):
    """Plain function, so that it can be tested. expected: times that should have had a post."""
    bad = []
    missed = [t for t in expected if not any(abs((x - t).total_seconds()) < 3000 for x in live)]
    if missed:
        bad.append("No post was seen on the page for: " + ", ".join(f"{t:%a %d %b %H:%M}" for t in missed)
                   + ". Look at the page, then at Make (is \"NF SA - Publish due posts\" switched on?).")
    if errors:
        bad.append(f"Buffer could not publish {len(errors)} post(s): " + "; ".join(sorted(set(errors)))[:300]
                   + ". If it speaks about permission or connection, open publish.buffer.com and reconnect the page.")
    days = (make_end - now).days
    if days < 14:
        bad.append(f"Make only has posts until {make_end:%d %b %Y}.")
    if paused:
        bad.append("The backup is paused: " + paused)
    if mode == "live" and not paused and quiet:      # while Claude works, Claude looks after the times
        for n in (1, 2):
            day = now.date() + D.timedelta(days=n)
            have = sum(t.date() == day for t in waiting)
            if have < len(s["slots"]):
                bad.append(f"{day:%a %d %b} has only {have} of {len(s['slots'])} posts so far.")
    if len(runs) >= 3 and all(r == "failure" for r in runs[:3]):
        bad.append("The last 3 runs of \"Backup maker\" failed. Open GitHub, Actions, Backup maker, to see why.")
    if (now - last_commit).days >= 20:
        bad.append("Nothing was saved in the project for 20 days. GitHub switches timed tasks off after 60 quiet days.")
    return bad


def main():
    now = D.datetime.now(P.SAST)
    s = P.load("backup/settings.json")
    booked = P.booked_posts(P.load("backup/make_queue.json"))
    backup = P.backup_posts()
    pause = P.ROOT / "backup/PAUSED"
    try:
        org = B.organization()
        live = [B.when(p["sentAt"] or p["dueAt"]) for p in B.posts(org, ["sent"], now - D.timedelta(hours=40), now + D.timedelta(hours=1))]
        errors = [(p.get("error") or {}).get("message") or "unknown reason" for p in B.posts(org, ["error"], now - D.timedelta(days=3), now)]
        note = []
    except B.Problem as e:
        live, errors, note = None, [], [f"Buffer could not be reached with the saved key ({e}). The backup cannot post until this works."]
    times = sorted({b["at"] for b in booked + backup})
    due = [t for t in times if now - D.timedelta(hours=30) < t < now - D.timedelta(hours=2)]
    out = subprocess.run(["gh", "run", "list", "--workflow", "backup-run.yml", "-L", "3", "--json", "conclusion", "--jq", ".[].conclusion"],
                         capture_output=True, text=True).stdout.split()
    last = D.datetime.fromisoformat(subprocess.run(["git", "log", "-1", "--format=%cI"], cwd=P.ROOT, capture_output=True, text=True).stdout.strip())
    bad = note + problems(now, s["mode"], pause.read_text() if pause.exists() else "", due if live is not None else [], live or [],
                          [t for t in times if t > now], errors, max(b["at"] for b in booked), out, last, s, P.quiet(now, P.claude_saves()[0], s))
    print("\n".join("- " + b for b in bad))
    sys.exit(0)


if __name__ == "__main__":
    main()
