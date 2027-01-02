#!/usr/bin/env python3
"""For Claude: makes the videos listed in backup/batch.json from the reserve scripts, for booking in Make.
Books and posts nothing. The videos go to the release "backup-for-make", with result.json beside them.

  python backup/batch.py            every video of the list that is not on the release yet"""
import datetime as D
import json
import subprocess
import sys

import build
import planner as P
import rules
import run
import writer as W

TAG = "backup-for-make"


def main():
    s, clips = P.load("backup/settings.json"), P.load("backup/clips.json")["clips"]
    history, results = W.old_posts(), []
    only = set(sys.argv[1:])
    for job in P.load("backup/batch.json"):
        at, key = D.datetime.fromisoformat(job["at"]), job["clip"]
        name = f"{at:%Y-%m-%d-%H%M}"
        if only and name not in only:
            continue
        post, log = W.from_reserve(at, key, clips[key], history, [job["link"]], [])
        if not post:
            print(f"## {name}: FAILED {log}", flush=True)
            continue
        history.append(post)
        video, shots = run.OUT / f"{name}.mp4", run.OUT / name
        shots.mkdir(parents=True, exist_ok=True)
        try:
            text = build.message(post, build.make(post, video, clips[key].get("words") == "low"))
            bad, secs, _ = build.check(post, clips[key], video, shots)
            bad += rules.check(post, text, {key}, P.beat_key, [job["link"]], [], [])
            url = run.publish_file(video, TAG)
        except Exception as e:
            print(f"## {name}: FAILED {str(e)[:300]}", flush=True)
            continue
        results.append(dict(job, name=name, title=post["title"], post=post, message=text, url=url, secs=round(secs, 1), problems=bad))
        print(f"## {name}: {post['title']}, {secs:.0f} s, " + ("all checks passed" if not bad else "LOOK: " + "; ".join(bad)), flush=True)
    f = run.OUT / "result.json"
    f.write_text(json.dumps(results, indent=1, ensure_ascii=False))
    subprocess.run(["gh", "release", "upload", TAG, str(f), "--clobber", "-R", run.REPO], check=True)


if __name__ == "__main__":
    main()
