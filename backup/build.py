"""Turns one checked script into a finished video with the project's own builder and music, then
looks at the pictures. Changes no project file."""
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

import gemini

ROOT = Path(__file__).resolve().parent.parent


def sh(*a):
    r = subprocess.run([str(x) for x in a], capture_output=True, text=True, cwd=ROOT)
    if r.returncode:
        raise RuntimeError(f"{a[0]} {a[1]}: {r.stderr[-300:]}")
    return r.stdout + r.stderr


def commons_fetch(builder):
    """Public domain clips ("wm:File:..."), with the same licence check the main project uses."""
    sys.path.insert(0, str(ROOT / "tools"))
    import commons
    approved = json.loads((ROOT / "wm/approved.json").read_text())
    original = builder.fetch_own

    def fetch(drive_id, tmp, ext):
        if not str(drive_id).startswith("wm:"):
            return original(drive_id, tmp, ext)
        title = drive_id[3:]
        if title not in approved:
            raise RuntimeError("clip is not in wm/approved.json")
        pages = commons.api(titles=title)
        if not pages or pages[0].get("missing"):
            raise RuntimeError("clip is not on Commons any more")
        d, why, url = commons.describe(pages[0])
        if why:
            raise RuntimeError(f"clip refused: {why}")
        p = Path(tmp) / "commons.mp4"
        if not p.exists():
            commons.save(url, p.with_suffix(".src"))
            sh("ffmpeg", "-v", "error", "-y", "-t", "200", "-i", p.with_suffix(".src"), "-an", "-vf",
               "fps=30,scale='trunc(iw/2)*2':'trunc(ih/2)*2'", "-c:v", "libx264", "-preset", "veryfast", "-crf", "16",
               "-pix_fmt", "yuv420p", p)
        return p, {"id": f"w{title}", "by": approved[title]["credit"], "site": "Wikimedia Commons"}
    return fetch


def place_words(builder, post, low):
    """Keeps the words off the animal's face, and inside their box. Changes only this run, not builder.py."""
    from PIL import Image, ImageDraw
    caption, card, font = builder.caption_png, builder.card_png, builder.font
    carded = {i for i, b in enumerate(post["beats"]) if b.get("card")}

    def caption_png(text, dest, *a, **k):
        caption(text, dest, *a, **k)
        part = int(Path(dest).stem.split("_")[-1])
        if low and part not in carded:               # a fact card already fills the middle
            img = Image.open(dest).convert("RGBA")
            moved = Image.new("RGBA", img.size, (0, 0, 0, 0))
            moved.paste(img, (0, int(img.height * 0.436)))
            moved.save(dest)

    def card_png(c, dest, *a, **k):
        ruler = ImageDraw.Draw(Image.new("RGB", (1, 1)))
        size = 150
        while size > 60 and ruler.textlength(str(c["big"])[:14], font=font(size)) > 840:
            size -= 4
        builder.font = lambda s: font(size if s == 150 else s)
        try:
            card(c, dest, *a, **k)
        finally:
            builder.font = font
    builder.caption_png, builder.card_png = caption_png, card_png
    return lambda: vars(builder).update(caption_png=caption, card_png=card)


def make(post, dest, low=False):
    """-> credit line. Writes the finished video to dest."""
    sys.path.insert(0, str(ROOT))
    import builder
    restore = place_words(builder, post, low)
    builder.fetch_own = commons_fetch(builder)
    dest = Path(dest).resolve()
    dest.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as td:
        try:
            plain, credits = builder.build_reel(post, Path(td), set(), Path(td))
        finally:
            restore()
        sh(sys.executable, "tools/music.py", "mix", plain, dest, post["music"], f"backup-{dest.stem}")
    names = {}
    for c in credits:
        names.setdefault(c["site"], []).append(c["by"] + (" (public domain)" if c["site"] == "Wikimedia Commons" else ""))
    return "real wildlife video by " + " and ".join(f"{', '.join(dict.fromkeys(v))} via {k}" for k, v in names.items()) + "."


def message(post, credit):
    return f"{post['caption']}\n\nAI disclosure: the narration is an AI voice. Footage: {credit}"


def sound_and_size(video):
    """-> (problems, seconds)"""
    info = json.loads(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration:stream=codec_type,width,height",
                                      "-of", "json", str(video)], capture_output=True, text=True, check=True).stdout)
    secs, bad = float(info["format"]["duration"]), []
    v = next((s for s in info["streams"] if s["codec_type"] == "video"), {})
    if (v.get("width"), v.get("height")) != (1080, 1920):
        bad.append("picture is not 1080 x 1920")
    if not 12 <= secs <= 45:
        bad.append(f"video is {secs:.0f} seconds long")
    if not any(s["codec_type"] == "audio" for s in info["streams"]):
        return bad + ["no sound"], secs
    vol = re.search(r"mean_volume: (-?[\d.]+)", sh("ffmpeg", "-i", video, "-af", "volumedetect", "-vn", "-f", "null", "-"))
    if not vol or float(vol[1]) < -32:
        bad.append("sound is too quiet")
    return bad, secs


def frames(video, secs, folder):
    """Pictures at 0, 1, 2 and 3 seconds, then every 2 seconds."""
    times = [0, 1, 2, 3] + [t for t in range(5, int(secs), 2)]
    out = []
    for t in times:
        f = Path(folder) / f"{t:02d}.jpg"
        sh("ffmpeg", "-v", "error", "-y", "-ss", t, "-i", video, "-frames:v", "1", "-vf", "scale=432:-2", f)
        out.append((t, f))
    return out


def look(post, clip, shots):
    """A separate AI reading of the real pictures. Any doubt is a problem."""
    lines = [{"screen": b["text"], "voice": b["say"]} for b in post["beats"]]
    d = gemini.ask(f"""You check a finished wildlife video before it is published. Be strict and honest.
The pictures are frames at these seconds, in this order: {[t for t, _ in shots]}.
The animal must be: {clip['animal']}. The clip should show: {clip['shows']}.
On-screen words and voice, in order: {json.dumps(lines, ensure_ascii=False)}
A blurred frame with a gold box (a fact card) is normal. A dark bar with white words near the top or below the middle is normal.

Return JSON: {{"frames": [{{"second": number, "animal_visible": true or false, "right_animal": true or false,
"face_under_bar": true if the dark bar with words covers the animal's eyes or most of its face, even partly}}],
"opening_clear": true if the animal is clearly visible in the frames at 0, 1 and 2 seconds,
"problems": [only real problems: another species; the animal gone or cut off so that it cannot be recognised; the very body part
that the words on screen name is hidden; words cut off or unreadable; a logo or watermark; a person's face; a cage or fence;
anything graphic; pictures that look AI-made; a line that describes an action scene, such as a fight or a chase, that the pictures
do not show. Name the line or the second. A fact about the body, senses, food or habits is not a problem]}}""",
                   images=[f.read_bytes() for _, f in shots], temperature=0)
    bad = [str(x) for x in d["problems"]]
    if len(d["frames"]) < len(shots) - 1:
        bad.append("picture check skipped some frames")
    if not d["opening_clear"]:
        bad.append("the animal is not clear in the first seconds")
    if any(not f["right_animal"] for f in d["frames"] if f["animal_visible"]):
        bad.append("wrong animal")
    hidden = [f["second"] for f in d["frames"] if f["face_under_bar"]]
    if any(x <= 2 for x in hidden) or len(hidden) > len(shots) // 4:
        bad.append(f"the words cover the animal's face at {hidden} seconds")
    if sum(not f["animal_visible"] for f in d["frames"]) > len(shots) // 4:
        bad.append("the animal is missing from too many frames")
    return bad


def check(post, clip, video, folder):
    bad, secs = sound_and_size(video)
    shots = frames(video, secs, folder)
    try:
        bad += look(post, clip, shots)
    except (gemini.Unavailable, KeyError, TypeError, AttributeError) as e:
        bad.append(f"picture check did not answer ({e})")
    return bad, secs, shots
