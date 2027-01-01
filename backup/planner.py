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
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SAST = D.timezone(D.timedelta(hours=2))      # South Africa has no summer time
BOT = "nf-autopilot@"                         # GitHub's own daily saves do not count as Claude
DOUBT = re.compile(r"do not use|too weak|hidden by|only in frame", re.I)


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
    return newest("."), newest("plans", "plans_wm")


def library():
    """Checked video clips only. Any written doubt about a clip leaves it out."""
    clips = {}
    for key, c in load("data/clips.json")["clips"].items():
        if key.split(":")[0] in ("pixabay", "pexels") and c.get("status") == "verified" \
                and c.get("wild") is not False and not DOUBT.search(c.get("shows", "")):
            clips[key] = c["animal"].lower()
    for name, c in load("wm/approved.json").items():
        if not DOUBT.search(c.get("shows", "")):
            clips["wm:" + name] = c["animal"].lower()
    return clips


def beat_key(b):
    if b.get("pixabay_id"):
        return f"pixabay:{b['pixabay_id']}"
    if b.get("pexels_id"):
        return f"pexels:{b['pexels_id']}"
    d = b.get("drive_id")
    return None if not d else d if str(d).startswith("wm:") else f"drive:{d}"


def clips_in(media):
    """'posts-2080-01-05/R2.mp4' -> the clips used in that video, read from its plan."""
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
        for k in clips_in(b["media"]):
            dates.setdefault(k, set()).add(b["at"].date())
    for k, days in load("data/usage.json").items():
        for d in days:
            if d < "2079":
                dates.setdefault(k, set()).add(D.date.fromisoformat(d))
    return dates


def booked_posts(queue):
    return [dict(p, at=D.datetime.fromisoformat(p["at"])) for p in queue["posts"]]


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
    shown = [(b["at"].date(), b.get("title") or "") for b in booked]
    plan = []
    for at in gaps:
        day = at.date()
        pick = None
        for key in sorted(clips, key=lambda k: (len(dates.get(k, ())), k)):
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


def decide(now, last_save, last_plan, copied_at, gaps, s):
    """-> (state, reason). Only AWAKE may ever fill a time."""
    if last_plan and last_plan > copied_at:
        return "BLOCKED", "Claude saved a newer plan than the copy of the Make list. Filling now could book a time twice."
    if last_save and (now - last_save) < D.timedelta(hours=s["asleep_hours"]):
        return "ASLEEP", f"Claude saved work {(now - last_save).total_seconds() / 3600:.0f} hours ago."
    if not gaps:
        return "ASLEEP", "Every day is already full."
    return "AWAKE", "Claude has been quiet and there are empty times."


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pretend-away", action="store_true")
    a = ap.parse_args()
    s, queue = load("backup/settings.json"), load("backup/make_queue.json")
    now = D.datetime.now(SAST)
    booked = booked_posts(queue)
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
