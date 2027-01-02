#!/usr/bin/env python3
"""Backup planner, practice mode: looks, reports, changes nothing and posts nothing.

  python backup/planner.py                     the real situation now
  python backup/planner.py --pretend-away      what would happen if Claude were away
"""
import argparse
import datetime as D
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SAST = D.timezone(D.timedelta(hours=2))      # South Africa has no summer time
BOT = "nf-autopilot@"                         # GitHub's own daily saves do not count as Claude


def load(path):
    return json.loads((ROOT / path).read_text())


def claude_saves():
    """(last save of any kind, last save of a plan) made by somebody other than the robot."""
    def newest(*paths):
        out = subprocess.run(["git", "log", "--format=%cI|%ae", "HEAD", "--", *paths],
                             cwd=ROOT, capture_output=True, text=True, check=True).stdout
        for line in out.splitlines():
            when, mail = line.split("|", 1)
            if not mail.startswith(BOT):
                return D.datetime.fromisoformat(when)
        return None
    return newest("."), newest("plans", "plans_wm", ":!plans/2099*")   # 2099 files are only tests


def library():
    """Checked clips from backup/clips.json. A clip rejected anywhere in the project is left out."""
    main = load("data/clips.json")["clips"]
    return {k: c["animal"].lower() for k, c in load("backup/clips.json")["clips"].items()
            if main.get(k, {}).get("status", "verified") == "verified"}


def beat_key(b):
    if b.get("pixabay_id"):
        return f"pixabay:{b['pixabay_id']}"
    if b.get("pexels_id"):
        return f"pexels:{b['pexels_id']}"
    d = b.get("drive_id")
    return None if not d else d if str(d).startswith("wm:") else f"drive:{d}"


def clips_in(media):
    """'posts-2080-01-05/R2.mp4' -> the clips used in that video, read from its plan."""
    made = ROOT / "backup/made.json"
    if (media or "").startswith("backup-for-make/") and made.exists():
        return {r["clip"] for r in json.loads(made.read_text()) if media.endswith("/" + r["file"])}
    m = re.fullmatch(r"posts-(\d{4}-\d\d-\d\d)/(\w+)\.\w+", media or "")
    if not m:
        return set()
    for folder in ("plans", "plans_wm"):
        f = ROOT / folder / f"{m[1]}.json"
        if f.exists():
            for p in json.loads(f.read_text())["posts"]:
                if p.get("code") == m[2]:
                    return {beat_key(b) for b in p.get("beats", [])} - {None}
    return set()


def clip_dates(booked):
    """clip -> every date it is on the page. Uses the true posting dates from the Make copy,
    plus data/usage.json for real dates (2080, 2081 and 2099 there are only file names)."""
    dates = {}
    for b in booked:
        for k in set(b.get("clips", ())) | clips_in(b["media"]):
            dates.setdefault(k, set()).add(b["at"].date())
    for k, days in load("data/usage.json").items():
        for d in days:
            if d < "2079":
                dates.setdefault(k, set()).add(D.date.fromisoformat(d))
    return dates


def booked_posts(queue):
    return [dict(p, at=D.datetime.fromisoformat(p["at"])) for p in queue["posts"]]


def backup_posts():
    """What the backup itself has booked (backup/log.json), in the same shape as the Make copy."""
    f = ROOT / "backup/log.json"
    rows = json.loads(f.read_text())["posts"] if f.exists() else []
    return [{"at": D.datetime.fromisoformat(r["at"]), "title": r["post"]["title"], "media": "", "clips": [r["clip"]]} for r in rows]


def empty_slots(booked, now, s):
    """Empty times, nearest first. A time also counts as taken when any post is too close to it,
    and a day that already has 3 posts is left alone."""
    gaps = []
    for n in range(s["days_ahead"]):
        day = now.date() + D.timedelta(days=n)
        room = len(s["slots"]) - sum(b["at"].date() == day for b in booked)
        for slot in s["slots"]:
            at = D.datetime.combine(day, D.time.fromisoformat(slot), SAST)
            close = any(abs((b["at"] - at).total_seconds()) < s["min_gap_minutes"] * 60 for b in booked)
            if room > 0 and not close and at > now:
                gaps.append(at)
                room -= 1
    return gaps


def same_animal(a, text):
    """True when the two share an animal word ('lion' and 'lion cub'; 'grey heron and coot')."""
    words = lambda t: {w.rstrip("s") for w in re.findall(r"[a-z]{3,}", t.lower())} - {
        "and", "the", "with", "wild", "african", "european", "japanese", "grey", "red", "black",
        "footed", "plain", "common", "bald", "great", "sea", "tree", "japan"}
    return bool(words(a) & words(text))


def fill(gaps, clips, dates, booked, s):
    """Trial run: give each empty time one checked clip that breaks no repeat rule."""
    dates = {k: set(v) for k, v in dates.items()}
    african = {k for k, c in load("backup/clips.json")["clips"].items() if c["africa"]}
    shown = [(b["at"].date(), b.get("title") or "") for b in booked]
    plan = []
    for at in gaps:
        day = at.date()
        pick = None
        for key in sorted(clips, key=lambda k: (len(dates.get(k, ())), k not in african, k)):
            if any(abs((day - d).days) < s["clip_repeat_days"] for d in dates.get(key, ())):
                continue
            if any(abs((day - d).days) < s["animal_repeat_days"] and same_animal(clips[key], t) for d, t in shown):
                continue
            pick = key
            break
        if pick:
            dates.setdefault(pick, set()).add(day)
            shown.append((day, clips[pick]))
        plan.append((at, pick))
    return plan


def quiet(now, last_save, s):
    """True when Claude has saved nothing for 24 hours, and always from the fixed date on. (Owner, 2 January 2027: switch on
    24 hours after Claude fails; Claude ends on the 15th, run from the 16th.) The date is late on the 15th, so that the
    run of 23:43 can get the posts of the 16th ready."""
    if s.get("always_on_from") and now >= D.datetime.fromisoformat(s["always_on_from"]):
        return True
    return not last_save or now - last_save >= D.timedelta(hours=s["quiet_hours"])


def decide(now, last_save, last_plan, copied_at, gaps, s):
    """-> (state, reason). Only AWAKE and CAREFUL may fill a time."""
    stale = bool(last_plan and last_plan > copied_at)
    if not quiet(now, last_save, s):
        return "ASLEEP", f"Claude saved something less than {s['quiet_hours']} hours ago ({last_save:%d %b %H:%M}), so Claude is working."
    if not gaps:
        return "ASLEEP", "Every coming day already has its posts."
    if stale:
        return "CAREFUL", "Claude is away and the Make copy may miss a few posts at 17:00, so only 12:10 and 21:50 may be filled."
    return "AWAKE", "Claude is silent, there are empty times, and the copy of the Make list is up to date."


def may_fill(gaps, state):
    """Claude's own tasks only ever add posts at 17:00 on far dates, so with an old copy that time is left alone."""
    if state == "AWAKE":
        return gaps
    return [g for g in gaps if g.strftime("%H:%M") != "17:00"] if state == "CAREFUL" else []


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pretend-away", action="store_true")
    ap.add_argument("--go", action="store_true", help="only says true or false: may the backup post now?")
    a = ap.parse_args()
    if a.go:
        s, queue, now = load("backup/settings.json"), load("backup/make_queue.json"), D.datetime.now(SAST)
        gaps = empty_slots(booked_posts(queue) + backup_posts(), now, dict(s, days_ahead=s["fill_days"]))
        state, why = decide(now, *claude_saves(), D.datetime.fromisoformat(queue["copied_at"]), gaps, s)
        print(f"{state}: {why}", file=sys.stderr)
        print(str(s["mode"] == "live" and not (ROOT / "backup/PAUSED").exists() and bool(may_fill(gaps, state))).lower())
        return
    s, queue = load("backup/settings.json"), load("backup/make_queue.json")
    now = D.datetime.now(SAST)
    booked = booked_posts(queue) + backup_posts()
    copied = D.datetime.fromisoformat(queue["copied_at"])
    gaps = empty_slots(booked, now, s)
    last_save, last_plan = claude_saves()
    state, why = decide(now, None if a.pretend_away else last_save, last_plan, copied, gaps, s)
    clips = library()
    plan = fill(gaps, clips, clip_dates(booked), booked, s)
    ok = sum(1 for _, k in plan if k)
    print("# Backup practice run\n")
    print("**Practice mode: nothing was posted, booked or changed.**\n")
    if a.pretend_away:
        print("This run pretends that Claude is away.\n")
    print(f"- Backup is **{state}**: {why}")
    print(f"- Make list copied: {copied:%d %b %Y %H:%M}. Last post booked: {max(b['at'] for b in booked):%d %b %Y}")
    print(f"- Empty times in the next {s['days_ahead']} days: **{len(gaps)}**")
    print(f"- Checked clips that are safe to use: {len(clips)}")
    print(f"- Empty times those clips could fill: **{ok} of {len(gaps)}**")
    if ok < len(gaps):
        print(f"- **Not enough checked clips: {len(gaps) - ok} times would stay empty.** A doubtful clip is never used.")
    print("\n| Empty time | Clip it could use |\n|---|---|")
    for at, k in plan:
        print(f"| {at:%a %d %b %H:%M} | {clips[k] + ' (' + k[:60] + ')' if k else 'none: would stay empty'} |")


if __name__ == "__main__":
    main()
