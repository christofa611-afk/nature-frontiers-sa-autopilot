#!/usr/bin/env python3
"""For Claude: writes backup/make_queue.json from the saved answers of Make's list of data store 309888.

  python backup/refresh_queue.py page1.json page2.json ...     (every page of the list)

Only times, titles and file names are kept. The "settings" row may hold private things and is never copied."""
import datetime as D
import json
import sys
from pathlib import Path

import planner as P


def rows(files):
    found, total = {}, 0
    for f in files:
        d = json.loads(Path(f).read_text())
        total = max(total, d["total"])
        found.update({r["key"]: r["data"] for r in d["records"]})
    if len(found) != total:
        raise SystemExit(f"Only {len(found)} of {total} rows were given. Nothing was changed.")
    out = []
    for r in found.values():
        if r["post_type"] in ("reel", "photo", "video", "text"):
            out.append({"at": D.datetime.fromtimestamp(r["scheduled_unix"], P.SAST).isoformat(), "type": r["post_type"], "status": r["status"],
                        "title": (r.get("title") or r["message"].split("\n")[0])[:110], "media": "/".join((r.get("media_url") or "").split("/")[-2:])})
    return sorted(out, key=lambda x: x["at"])


if __name__ == "__main__":
    posts = rows(sys.argv[1:])
    now = D.datetime.now(P.SAST).replace(microsecond=0).isoformat()
    (P.ROOT / "backup/make_queue.json").write_text(
        '{"_about": "Copy of the posts booked in Make (store 309888). Refreshed by Claude after booking.",\n "copied_at": "' + now
        + '",\n "posts": [\n' + ",\n".join("  " + json.dumps(p, ensure_ascii=False) for p in posts) + "\n ]}\n")
    print(f"{len(posts)} posts copied; last one {posts[-1]['at']}")
