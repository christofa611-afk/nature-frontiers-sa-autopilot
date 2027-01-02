#!/usr/bin/env python3
"""For Claude: looks for new clips and draws each one in the tall cut, so that Claude can judge them by eye.
Approves nothing by itself.

  python backup/find.py "cheetah" "warthog" pixabay:134765"""
import json
import os
import re
import sys
import tempfile
import time
import urllib.parse
import urllib.request
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

import build
import planner as P

OUT = P.ROOT / "backup_out/screen"
NOT_REAL = (r"\bai\b|ai[- ]?(generated|art)|cgi|3d|render|cartoon|animat(ed|ion)|illustrat|chroma|green[- ]?screen|fantasy|surreal|toy|figurine|sculpture|"
            r"statue|zoo|captiv|enclosure|aquarium|farm|fence|cage|feeding trough|drawing|digital")
EACH = 7


def ask(**q):
    q = {"key": os.environ["PIXABAY_API_KEY"], "safesearch": "true", "per_page": 30, **q}
    req = urllib.request.Request("https://pixabay.com/api/videos/?" + urllib.parse.urlencode(q), headers={"User-Agent": "nature-frontiers-backup/1"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.load(r)["hits"]


def main():
    sys.path.insert(0, str(P.ROOT))
    OUT.mkdir(parents=True, exist_ok=True)
    font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 13)
    known = set(P.load("backup/clips.json")["clips"]) | {k for k, c in P.load("data/clips.json")["clips"].items() if c.get("status") == "rejected"}
    todo, rows, notes = {}, [], []
    for q in sys.argv[1:]:
        try:
            hits = ask(id=q.split(":")[1]) if q.startswith("pixabay:") else ask(q=q)
        except Exception as e:
            print("SEARCH FAILED", q, type(e).__name__, getattr(e, "code", ""))
            continue
        n = 0
        for v in hits:
            key = f"pixabay:{v['id']}"
            if key in known or key in todo or n >= EACH or v["duration"] < 5 or v.get("isAiGenerated") or re.search(NOT_REAL, v["tags"], re.I):
                continue
            todo[key] = (q, v)
            n += 1
        time.sleep(1)
    if os.environ.get("ONLY_FLAGS"):                  # only what Pixabay itself says about each clip
        for q in sys.argv[1:]:
            for v in ask(id=q.split(":")[1]):
                print("FLAG", v["id"], {k: x for k, x in v.items() if "ai" in k.lower() or "gen" in k.lower() or k in ("user", "duration")}, v["tags"][:400])
            time.sleep(1)
        return
    for key, (q, v) in todo.items():
        with tempfile.TemporaryDirectory() as td:
            try:
                f = Path(td) / "c.mp4"
                size = next(s for s in ("medium", "small", "large") if v["videos"].get(s, {}).get("url"))
                req = urllib.request.Request(v["videos"][size]["url"], headers={"User-Agent": "Mozilla/5.0"})
                f.write_bytes(urllib.request.urlopen(req, timeout=120).read())
                last = v["duration"] - 0.4
                times = [t for t in (0.2, 1, 2, 3, 4.5, 6, 8, 11, 15, 20) if t < last]
                row = Image.new("RGB", (1700, 322), "white")
                ImageDraw.Draw(row).text((4, 3), f"{key}  {q}  {v['duration']}s  by {v['user']}  {v['tags'][:150]}", fill="red", font=font)
                for i, t in enumerate(times):
                    p = Path(td) / f"{i}.jpg"
                    build.sh("ffmpeg", "-v", "error", "-y", "-ss", t, "-i", f, "-frames:v", "1", "-vf",
                             "scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,scale=168:298", p)
                    im = Image.open(p).convert("RGB")
                    d = ImageDraw.Draw(im)
                    d.line((0, 45, 168, 45), fill="yellow"), d.line((0, 86, 168, 86), fill="yellow")      # words at the top
                    d.line((0, 179, 168, 179), fill="cyan"), d.line((0, 222, 168, 222), fill="cyan")      # words low
                    d.text((3, 284), f"{t}s", fill="white", font=font, stroke_width=2, stroke_fill="black")
                    row.paste(im, (i * 170, 22))
                rows.append(row)
                notes.append({"key": key, "q": q, "secs": v["duration"], "by": v["user"], "tags": v["tags"], "page": v["pageURL"]})
                print("ok", key, q, flush=True)
            except Exception as e:
                print("FAILED", key, str(e)[:120], flush=True)
    for n in range(0, len(rows), 6):
        part = rows[n:n + 6]
        sheet = Image.new("RGB", (1700, 324 * len(part)), "white")
        for i, r in enumerate(part):
            sheet.paste(r, (0, i * 324))
        sheet.save(OUT / f"find-{n // 6:02d}.jpg", quality=80)
    (OUT / "find.json").write_text(json.dumps(notes, indent=1))


if __name__ == "__main__":
    main()
