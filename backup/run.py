#!/usr/bin/env python3
"""The backup itself: finds the empty times of the next days, makes videos, checks them, books them.

  python backup/run.py practice    one video, checked, shown on the GitHub page; nothing leaves GitHub
  python backup/run.py draft       the same, and saved in Buffer as a DRAFT, which is never posted by itself
  python backup/run.py live        books real posts, and only if backup/settings.json says "mode": "live"
"""
import datetime as D
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

import build
import buffer_post as B
import planner as P
import rules
import writer as W

LOG = P.ROOT / "backup/log.json"
PAUSED = P.ROOT / "backup/PAUSED"
OUT = P.ROOT / "backup_out"
REPO = os.environ.get("GITHUB_REPOSITORY", "christofa611-afk/nature-frontiers-sa-autopilot")


def publish_file(video, tag):
    """Put the video on the project's public release page, where Buffer can fetch it. -> address"""
    if subprocess.run(["gh", "release", "view", tag, "-R", REPO], capture_output=True).returncode:
        build.sh("gh", "release", "create", tag, "-R", REPO, "--title", f"Backup videos {tag[7:]}", "--notes", "Made by the GitHub backup.",
                 "--prerelease")
    build.sh("gh", "release", "upload", tag, video, "--clobber", "-R", REPO)
    return f"https://github.com/{REPO}/releases/download/{tag}/{Path(video).name}"


def one(at, ctx):
    """Try up to 3 different clips for one time. -> finished row or None"""
    s = ctx["s"]
    links = [p["post"]["first_comment"].split("Affiliate link: ")[1] for p in ctx["log"] if p["at"][:10] == at.date().isoformat()]
    clips, dates = P.library(), P.clip_dates(ctx["booked"])
    titles = {h.get("title") for h in ctx["history"]}
    ready = {k: clips[k] for k, d in P.load("backup/reserve.json")["scripts"].items() if k in clips and d["title"] not in titles}
    keys = W.choices(at, ready, dates, ctx["booked"], s) + W.choices(at, clips, dates, ctx["booked"], s)
    for key in dict.fromkeys(keys):                  # scripts by Claude first, then the AI writer
        clip = ctx["clips"][key]
        print(f"\n## {at:%a %d %b %H:%M}: {clip['animal']} ({key})\n")
        post, log = W.from_reserve(at, key, clip, ctx["history"], s["affiliate_links"], links)
        if not post:
            post, more = W.attempt(at, key, clip, ctx["history"], s["affiliate_links"], links)
            log += more
        print("\n".join("- " + x for x in log) + "\n", flush=True)
        if not post:
            continue
        video = OUT / f"{at:%Y-%m-%d-%H%M}-{D.datetime.now(P.SAST):%d%H%M%S}.mp4"      # a new name every time, so no link ever changes
        shots = OUT / video.stem
        shots.mkdir(parents=True, exist_ok=True)
        try:
            text = build.message(post, build.make(post, video, clip.get("words") == "low"))
        except Exception as e:
            print(f"- video could not be built: {str(e)[:300]}")
            continue
        bad, secs, _ = build.check(post, clip, video, shots)
        if post.pop("drop_note", False):
            line = f"Field note: {post['field_note']}\n\n"
            post["caption"], text = post["caption"].replace(line, ""), text.replace(line, "")
            print("- the field note did not match the pictures and was left off")
        bad += rules.check(post, text, {key}, P.beat_key, s["affiliate_links"], ctx["history"], links)
        print(W.show(post) + f"\n- video: {secs:.0f} seconds\n- picture check: " + ("passed" if not bad else "; ".join(bad)), flush=True)
        if not bad:
            return {"at": at.isoformat(), "clip": key, "post": post, "text": text, "video": video}
        if ctx["mode"] == "practice":
            video.rename(video.with_name("refused-" + video.name))
    return None


def main():
    mode = sys.argv[1]
    s = P.load("backup/settings.json")
    print(f"# Backup run: {mode}\n")
    if mode == "live" and s["mode"] != "live":
        print("The backup is still switched to practice (backup/settings.json). Nothing was done.")
        return
    if mode == "live" and PAUSED.exists():
        print("The backup is paused: " + PAUSED.read_text())
        return
    now = D.datetime.now(P.SAST)
    queue = P.load("backup/make_queue.json")
    log = json.loads(LOG.read_text())["posts"] if LOG.exists() else []
    booked = P.booked_posts(queue) + P.backup_posts()
    room = 1
    if mode != "practice":
        org = B.organization()
        waiting = B.posts(org, ["scheduled", "sending"])
        booked += [{"at": B.when(p["dueAt"]).astimezone(P.SAST), "title": (p["text"] or "")[:110], "media": ""} for p in waiting if p["dueAt"]]
        room = 10 - len(waiting)
    gaps = [g for g in P.empty_slots(booked, now, dict(s, days_ahead=s["fill_days"] if mode == "live" else s["days_ahead"]))
            if g >= now + D.timedelta(minutes=s["lead_minutes"])]
    if mode == "live":
        save, plan = P.claude_saves()
        state, why = P.decide(now, save, plan, D.datetime.fromisoformat(queue["copied_at"]), gaps, s)
        print(f"- {state}: {why}")
        gaps = P.may_fill(gaps, state)[:min(s["posts_per_run"], room)]
    else:
        clips, known = P.load("backup/clips.json")["clips"], P.clip_dates(booked)
        local = [g for g in gaps if any(clips[k]["africa"] for k in W.choices(g, P.library(), known, booked, s, 1))]
        gaps = (local or gaps)[:1]                   # a trial shows an African animal if one is free
    print(f"- times to fill in this run: {', '.join(f'{g:%a %d %b %H:%M}' for g in gaps) or 'none'}")
    ctx = {"s": s, "mode": mode, "booked": booked, "log": log, "clips": P.load("backup/clips.json")["clips"],
           "history": W.old_posts() + [r["post"] for r in log]}
    OUT.mkdir(exist_ok=True)
    failed = 0
    began = D.datetime.now(P.SAST)
    for at in gaps:
        if D.datetime.now(P.SAST) - began > D.timedelta(minutes=55):
            print("\nTime is up for this run. The next run goes on.")
            break
        row = one(at, ctx)
        if not row:
            failed += 1
            print(f"\n**{at:%a %d %b %H:%M} stays empty: nothing passed every check.**")
            continue
        video, text = row.pop("video"), row.pop("text")
        if mode == "practice":
            print("\n**Practice video made. Nothing was posted.**")
            (OUT / "practice.json").write_text(json.dumps(dict(row, text=text), indent=1, ensure_ascii=False))
            continue
        url = publish_file(video, "backup-draft" if mode == "draft" else f"backup-{at:%Y-%m-%d}")
        row["buffer_id"] = B.create(text, url, at, draft=mode == "draft")
        if mode == "draft":
            print(f"\n**Saved in Buffer as a draft ({row['buffer_id']}). It will not be posted.**\n\n{url}")
            (OUT / "draft.json").write_text(json.dumps(dict(row, text=text, url=url), indent=1, ensure_ascii=False))
            continue
        log.append(row)
        LOG.write_text(json.dumps({"_about": "Posts the backup booked in Buffer.", "posts": log}, indent=1, ensure_ascii=False))
        ctx["booked"].append({"at": at, "title": row["post"]["title"], "media": "", "clips": [row["clip"]]})
        ctx["history"].append(row["post"])
        print(f"\n**Booked for {at:%a %d %b %H:%M}.**", flush=True)
    if failed and mode != "practice":
        print(f"\n{failed} time(s) could not be filled. The next run tries again.")
    if mode != "live" and failed:
        sys.exit(1)


if __name__ == "__main__":
    main()
