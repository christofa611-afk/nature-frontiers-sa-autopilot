#!/usr/bin/env python3
"""Clip scout for Nature Frontiers SA (added 2026-12-18 to fix the clip shortage).

Every day it searches the Pixabay and Pexels video APIs (both licences allow
commercial use) with the search words in data/scout_queries.json, skips every clip
already seen or already in the clip library (data/clips.json), downloads a small
copy of up to MAX_NEW new candidates and makes a contact sheet for each: one frame
per second, with the second printed on every frame. The sheets are uploaded to the
GitHub release "scout-<date>" by the workflow, and each candidate is listed in
data/candidates.json. The daily Claude task looks at the sheets, then moves each
candidate into data/clips.json as verified (with what it shows, and when) or rejected.

Nothing here posts anything or decides what a clip shows.
"""
import datetime
import json
import os
import subprocess
import tempfile
from pathlib import Path

import requests
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
QUERIES = DATA / "scout_queries.json"
SEEN = DATA / "scout_seen.json"
CLIPS = DATA / "clips.json"
CANDS = DATA / "candidates.json"
OUT = ROOT / "out_scout"
PIXABAY_KEY = os.environ.get("PIXABAY_API_KEY", "")
PEXELS_KEY = os.environ.get("PEXELS_API_KEY", "")
MAX_NEW = int(os.environ.get("SCOUT_MAX", "30"))
MAX_PENDING = 120            # stop adding while this many candidates wait for review
MIN_LEN, MAX_LEN = 5, 60     # seconds
COLS, THUMB_W = 6, 240
FONT = next((p for p in ["/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"] if Path(p).exists()), None)
TODAY = (datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(hours=2)).strftime("%Y-%m-%d")


def load(path, default):
    return json.loads(path.read_text()) if path.exists() else default


def get(url, **kw):
    r = requests.get(url, timeout=40, **kw)
    r.raise_for_status()
    return r.json()


def pixabay_search(q, page):
    if not PIXABAY_KEY:
        return []
    res = get("https://pixabay.com/api/videos/", params={
        "key": PIXABAY_KEY, "q": q, "per_page": 20, "page": page, "safesearch": "true"})
    out = []
    for v in res.get("hits", []):
        vids = v.get("videos", {})
        small = next((vids[k]["url"] for k in ("tiny", "small", "medium")
                      if vids.get(k, {}).get("url")), None)
        out.append({"key": f"pixabay:{v['id']}", "source": "pixabay", "id": v["id"],
                    "page": v.get("pageURL", ""), "by": v.get("user", ""),
                    "length_s": v.get("duration", 0), "tags": v.get("tags", ""),
                    "height": max((vids.get(k, {}).get("height") or 0) for k in ("large", "medium", "small")),
                    "preview": small})
    return out


def pexels_search(q, page):
    if not PEXELS_KEY:
        return []
    res = get("https://api.pexels.com/videos/search", headers={"Authorization": PEXELS_KEY},
              params={"query": q, "per_page": 20, "page": page})
    out = []
    for v in res.get("videos", []):
        files = [f for f in v.get("video_files", []) if f.get("file_type") == "video/mp4"]
        if not files:
            continue
        files.sort(key=lambda f: f.get("width") or 9999)
        small = next((f["link"] for f in files if (f.get("width") or 0) >= 360), files[0]["link"])
        out.append({"key": f"pexels:{v['id']}", "source": "pexels", "id": v["id"],
                    "page": v.get("url", ""), "by": v.get("user", {}).get("name", ""),
                    "length_s": v.get("duration", 0), "tags": v.get("url", "").rstrip("/").split("/")[-1],
                    "height": max((f.get("height") or 0) for f in files), "preview": small})
    return out


GENERIC = {"fight", "fighting", "yawn", "mock", "charge", "attack", "roar", "rut", "strike",
           "hunting", "herd", "swarm", "camouflage", "wild", "boxing", "bugle", "animals",
           "africa", "american", "bird"}


def animal_words(q):
    """Words that must appear in a clip's tags: the query's 'must' list, else its animal words."""
    if q.get("must"):
        return [m.lower() for m in q["must"]]
    words = [w for w in q["q"].lower().split() if w not in GENERIC]
    return words[-1:] or q["q"].lower().split()[-1:]


def tags_match(h, q):
    tags = h.get("tags", "").lower().replace("-", " ")
    if q["q"].lower() in ("animals fighting", "bird fight"):
        return "zoo" not in tags and "animation" not in tags
    return all(w in tags for w in animal_words(q)) and "zoo" not in tags


def contact_sheet(video, dest, label):
    """One frame per second, numbered, tiled COLS wide."""
    with tempfile.TemporaryDirectory() as td:
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", str(video), "-vf",
                        f"fps=1,scale={THUMB_W}:-2", "-frames:v", str(MAX_LEN), f"{td}/f%03d.jpg"],
                       check=True)
        frames = sorted(Path(td).glob("f*.jpg"))
        if not frames:
            raise RuntimeError("no frames")
        ims = [Image.open(f).convert("RGB") for f in frames]
        th = ims[0].height
        rows = (len(ims) + COLS - 1) // COLS
        sheet = Image.new("RGB", (COLS * THUMB_W, rows * th + 40), (20, 20, 20))
        d = ImageDraw.Draw(sheet)
        f_small = ImageFont.truetype(FONT, 20) if FONT else ImageFont.load_default()
        d.text((8, 8), label[:110], font=f_small, fill=(255, 220, 120))
        for i, im in enumerate(ims):
            x, y = (i % COLS) * THUMB_W, 40 + (i // COLS) * th
            sheet.paste(im, (x, y))
            d.rectangle((x, y, x + 52, y + 26), fill=(0, 0, 0))
            d.text((x + 4, y + 2), f"{i}s", font=f_small, fill=(255, 255, 255))
        sheet.save(dest, quality=80)


def main():
    queries = load(QUERIES, {"queries": []})["queries"]
    seen = load(SEEN, {"keys": [], "next_page": {}})
    library = load(CLIPS, {"clips": {}})["clips"]
    cands = load(CANDS, {"pending": []})
    known = set(seen["keys"]) | set(library) | {c["key"] for c in cands["pending"]}
    room = max(0, min(MAX_NEW, MAX_PENDING - len(cands["pending"])))
    OUT.mkdir(exist_ok=True)
    added, report = [], {"date": TODAY, "pixabay_key": bool(PIXABAY_KEY), "pexels_key": bool(PEXELS_KEY),
                         "searched": [], "errors": []}
    # priority queries first, then the rest; rotate the start so every query gets turns
    day = int(datetime.date.today().strftime("%j"))
    pri = [q for q in queries if q.get("priority")]
    rest = [q for q in queries if not q.get("priority")]
    if rest:
        rest = rest[day % len(rest):] + rest[:day % len(rest)]
    for q in pri + rest:
        if len(added) >= room:
            break
        words = q["q"]
        page = seen["next_page"].get(words, 1)
        if page > 5:
            continue
        hits, ok = [], False
        for fn in (pixabay_search, pexels_search):
            try:
                hits += fn(words, page)
                ok = True
            except Exception as e:
                report["errors"].append(f"{fn.__name__} '{words}': {str(e)[:120]}")
        if ok and (PIXABAY_KEY or PEXELS_KEY):
            seen["next_page"][words] = page + 1
        report["searched"].append(f"{words} p{page}: {len(hits)} hits")
        per_query = 0
        for h in hits:
            if len(added) >= room or per_query >= q.get("max", 3):
                break
            if h["key"] in known or not h["preview"]:
                continue
            known.add(h["key"])
            seen["keys"].append(h["key"])
            if not (MIN_LEN <= (h["length_s"] or 0) <= MAX_LEN) or h["height"] < 540 or not tags_match(h, q):
                continue
            name = h["key"].replace(":", "_")
            try:
                with tempfile.TemporaryDirectory() as td:
                    vp = Path(td) / "c.mp4"
                    with requests.get(h["preview"], stream=True, timeout=120) as r:
                        r.raise_for_status()
                        with open(vp, "wb") as f:
                            for chunk in r.iter_content(1 << 20):
                                f.write(chunk)
                    contact_sheet(vp, OUT / f"{name}.jpg",
                                  f"{h['key']}  {h['length_s']}s  search: {words}  tags: {h['tags']}")
            except Exception as e:
                report["errors"].append(f"{h['key']}: {str(e)[:120]}")
                continue
            h.pop("preview", None)
            h.update(query=words, series_hint=q.get("series", ""), found=TODAY,
                     sheet=f"https://github.com/christofa611-afk/nature-frontiers-sa-autopilot/releases/download/scout-{TODAY}/{name}.jpg")
            added.append(h)
            per_query += 1
    cands["pending"] += added
    report["added"] = len(added)
    report["pending_total"] = len(cands["pending"])
    seen["keys"] = sorted(set(seen["keys"]))
    SEEN.write_text(json.dumps(seen, indent=1))
    CANDS.write_text(json.dumps(cands, indent=1))
    (DATA / "scout_report.json").write_text(json.dumps(report, indent=1))
    print(json.dumps({k: report[k] for k in ("added", "pending_total", "pixabay_key", "pexels_key")}))
    for e in report["errors"][:10]:
        print("error:", e)


if __name__ == "__main__":
    main()
