#!/usr/bin/env python3
"""Wikimedia Commons footage for Nature Frontiers SA (owner approved 2026-12-25). Additive: changes no existing file.

  python tools/commons.py search   answers every wm/requests/<name>.json that has no wm/results/<name>.json yet
  python tools/commons.py build    builds plans_wm/<date>.json with the normal builder; a beat names its clip as
                                   "drive_id": "wm:File:Name.webm"

Safety: only files whose licence on Commons is Public domain or CC0, with no listed restrictions
(trademark, personality rights and so on), and only clips listed in wm/approved.json after somebody
looked at them. The licence is checked again at build time.
"""
import hashlib, html, json, re, subprocess, sys, tempfile, time
from pathlib import Path
import requests

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
API = "https://commons.wikimedia.org/w/api.php"
UA = {"User-Agent": "NatureFrontiersSA/1.0 (https://github.com/christofa611-afk/nature-frontiers-sa-autopilot)"}
OK = re.compile(r"^(public domain|pd\b|cc0|cc-zero)", re.I)
# Never used, whatever the licence: captivity, people, graphic scenes, AI or animation, doubtful licences.
BAD = re.compile(r"\bzoo|aquarium|captiv|circus|taxiderm|trophy|carcass|slaughter|necropsy|dissect|autopsy|\bai[- ]generated|"
                 r"midjourney|\bmarines?\b(?! (life|mammal|sanctuar|iguana|turtle|biolog))|\barmy\b|\bsoldier|\bairmen|\bsgt\b|squadron|helicopter|aircraft|\bcctv\b|\bcrash|hunter|hunting season|euthan|animation|animated|cartoon|video game|deletion request|license review needed|"
                 r"licen[cs]e review failed|no permission|copyright violation", re.I)


def api(**p):
    p.update(action="query", format="json", formatversion=2, maxlag=5, prop="videoinfo",
             viprop="url|size|mime|extmetadata|derivatives")
    for n in range(5):
        r = requests.get(API, params=p, headers=UA, timeout=60)
        if r.status_code in (429, 503) or '"code":"maxlag"' in r.text[:300]:
            time.sleep(int(r.headers.get("Retry-After", 5)) + 5 * n)
            continue
        r.raise_for_status()
        return r.json().get("query", {}).get("pages", [])
    raise RuntimeError("Commons is busy")


def find(q, want=500):
    """Up to `want` search hits, 50 at a time (the API gives video details for 50 files a call)."""
    pages = {}
    for off in range(0, want, 50):
        got = api(generator="search", gsrsearch=f"{q} filetype:video", gsrnamespace=6, gsrlimit=50, gsroffset=off)
        for p in got:
            pages.setdefault(p["title"], p)
        if len(got) < 50:
            break
        time.sleep(1)
    return list(pages.values())


ANIMAL = re.compile(r"\b(bears?|cubs?|wol(f|ves)|bison|elk|moose|caribou|deer|pronghorn|sheep|goats?|eagles?|hawks?|falcons?|osprey|owls?|owlets?|condors?|"
                    r"cranes?|herons?|egrets?|pelicans?|puffins?|albatross(es)?|penguins?|terns?|plovers?|ducks?|geese|swans?|hummingbirds?|"
                    r"otters?|beavers?|bobcats?|lynx|cougars?|panthers?|fox(es)?|coyotes?|badgers?|bats?|ferrets?|weasels?|porcupines?|"
                    r"whales?|orcas?|dolphins?|porpoises?|seals?|sea lions?|walrus(es)?|manatees?|sharks?|rays?|octopus(es)?|squids?|cuttlefish|jell(y|ies)(fish)?|"
                    r"turtles?|tortoises?|alligators?|crocodiles?|snakes?|rattlesnakes?|lizards?|iguanas?|frogs?|toads?|salamanders?|salmon|crabs?|"
                    r"bees?|butterfl(y|ies)|monarchs?|spiders?|mantis(es)?|lions?|leopards?|cheetahs?|elephants?|giraffes?|zebras?|rhino(ceros)?s?|hippo(potamus)?s?|gorillas?|monkeys?|squirrels?|marmots?|pikas?)\b", re.I)


def text(m, k):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", str((m.get(k) or {}).get("value", ""))))).strip()


def describe(page):
    v = (page.get("videoinfo") or [{}])[0]
    m = v.get("extmetadata") or {}
    lic = text(m, "LicenseShortName")
    words = " ".join([page.get("title", ""), text(m, "ImageDescription"), text(m, "Categories")])
    why = None
    if not OK.match(lic):
        why = f"licence is {lic or 'unknown'}"
    elif text(m, "Restrictions"):
        why = "listed restrictions"
    elif BAD.search(words):
        why = f"unsuitable word {BAD.search(words).group(0).lower()}"
    elif not str(v.get("mime", "")).startswith(("video/", "application/ogg")):
        why = "not a video"
    elif (v.get("height") or 0) < 540 or (v.get("duration") or 0) < 4:
        why = "too small or too short"
    d = {"title": page.get("title"), "licence": lic, "author": text(m, "Artist")[:120], "credit": text(m, "Credit")[:200],
         "description": text(m, "ImageDescription")[:400], "categories": text(m, "Categories")[:300],
         "date": text(m, "DateTimeOriginal")[:40], "seconds": round(v.get("duration") or 0, 1),
         "width": v.get("width"), "height": v.get("height"), "page": v.get("descriptionurl")}
    ders = [x for x in v.get("derivatives") or [] if x.get("src") and 540 <= min(x.get("width") or 0, x.get("height") or 0) <= 1080]
    best = max(ders, key=lambda x: min(x["width"], x["height"]), default=None)
    return d, why, (best or {}).get("src") or v.get("url")


def save(url, dest, limit=700_000_000):
    with requests.get(url, headers=UA, stream=True, timeout=180) as r:
        r.raise_for_status()
        n = 0
        with open(dest, "wb") as f:
            for c in r.iter_content(1 << 20):
                n += len(c)
                if n > limit:
                    raise RuntimeError("file is too large")
                f.write(c)


def sheet(path, seconds, dest):
    """20 frames spread over the clip (first 3 minutes), each stamped with its second."""
    span = min(seconds, 180)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-t", f"{span:.1f}", "-i", str(path), "-vf",
                    f"fps=20/{span:.2f},scale=320:180:force_original_aspect_ratio=decrease,pad=320:180:(ow-iw)/2:(oh-ih)/2,"
                    "drawtext=fontfile=/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf:text='%{pts\\:flt}':x=5:y=5:fontsize=18:fontcolor=yellow:box=1:boxcolor=black,tile=5x4",
                    "-frames:v", "1", "-q:v", "6", str(dest)], check=True, timeout=600, stderr=subprocess.PIPE)


def search():
    res, shd = ROOT / "wm" / "results", ROOT / "wm" / "sheets"
    res.mkdir(parents=True, exist_ok=True)
    shd.mkdir(parents=True, exist_ok=True)
    seen = {c["title"] for f in res.glob("*.json") for c in json.loads(f.read_text())["clips"]}
    for rq in sorted((ROOT / "wm" / "requests").glob("*.json")):
        out = res / rq.name
        if out.exists():
            continue
        spec = json.loads(rq.read_text())
        clips, rejected, cap = [], {}, int(spec.get("max_clips", 40))
        for q in spec["queries"]:
            pages = []
            try:
                pages = find(q, int(spec.get("depth", 200)))
            except Exception as e:
                rejected[f"search {q}"] = str(e)[:150]
            took = 0
            for p in sorted(pages, key=lambda x: x.get("index", 0)):
                if len(clips) >= cap or took >= int(spec.get("per_query", 4)):
                    break
                d, why, url = describe(p)
                if d["title"] in seen:
                    continue
                if not why and spec.get("animals_only") and not ANIMAL.search(d["title"] + " " + d["description"]):
                    why = "no animal named"
                if why:
                    rejected[why] = rejected.get(why, 0) + 1
                    continue
                name = hashlib.sha1(d["title"].encode()).hexdigest()[:12] + ".jpg"
                with tempfile.TemporaryDirectory() as td:
                    try:
                        f = Path(td) / "v"
                        save(url, f)
                        sheet(f, d["seconds"], shd / name)
                    except Exception as e:
                        rejected[d["title"]] = ((getattr(e, "stderr", b"") or b"").decode()[-160:] or str(e)[:150])
                        continue
                d.update(query=q, sheet=f"wm/sheets/{name}")
                clips.append(d)
                seen.add(d["title"])
                took += 1
                time.sleep(1)
            print(q, took, "of", len(pages))
        out.write_text(json.dumps({"clips": clips, "rejected": rejected}, indent=1, ensure_ascii=False))


def build():
    import builder as b
    ap = ROOT / "wm" / "approved.json"
    approved = json.loads(ap.read_text()) if ap.exists() else {}
    original = b.fetch_own

    def fetch(drive_id, tmp, ext):
        if not str(drive_id).startswith("wm:"):
            return original(drive_id, tmp, ext)
        title = drive_id[3:]
        if title not in approved:
            raise RuntimeError(f"{title} is not in wm/approved.json")
        pages = api(titles=title)
        if not pages or pages[0].get("missing"):
            raise RuntimeError(f"{title} is not on Commons any more")
        d, why, url = describe(pages[0])
        if why:
            raise RuntimeError(f"{title} refused: {why}")
        p = tmp / ("wm_" + hashlib.sha1(title.encode()).hexdigest()[:12] + ".mp4")
        if not p.exists():
            raw = p.with_suffix(".src")
            save(url, raw)
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-t", "200", "-i", str(raw), "-an", "-vf",
                            "fps=30,scale='trunc(iw/2)*2':'trunc(ih/2)*2'", "-c:v", "libx264", "-preset", "veryfast",
                            "-crf", "16", "-g", "30", "-pix_fmt", "yuv420p", str(p)], check=True)
        return p, {"id": f"w{title}", "by": approved[title].get("credit") or d["author"] or "unknown author",
                   "url": d["page"], "site": "Wikimedia Commons", "licence": d["licence"]}

    b.fetch_own = fetch
    b._PREFIX["w"] = "commons"
    b.USED = ROOT / "data" / "used_media_wm.json"
    b.USAGE = ROOT / "data" / "usage_wm.json"
    b.QUEUE = ROOT / "queue_wm"

    def sync():
        b.QUEUE.mkdir(exist_ok=True)
        for f in sorted((ROOT / "plans_wm").glob("*.json")):
            d = json.loads(f.read_text())
            q, done = b.QUEUE / f.name, b.BUILT / f.name
            if (ROOT / "plans" / f.name).exists():
                print(f"{f.name} also exists in plans/: skipped")
                continue
            if not q.exists() or json.loads(q.read_text()) != d:
                q.write_text(json.dumps(d, indent=2))
                if done.exists():
                    done.unlink()

    b.sync_plan = sync
    b.main()


if __name__ == "__main__":
    {"search": search, "build": build}[sys.argv[1]]()
