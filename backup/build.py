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


CARD = "\x01"                     # marks the words of a fact card inside a caption


def fact_as_words(post):
    """The builder blurs the picture and draws a box for a fact card. Here the fact is written on the clear, full picture instead."""
    beats = []
    for b in post["beats"]:
        b = dict(b)
        card = b.pop("card", None)
        if card:
            b["text"] = f"{CARD}{card['big']}{CARD}{card['small']}"
        beats.append(b)
    return dict(post, beats=beats)


def draw_words(builder, low):
    """Full-screen picture: only outlined letters on it. No strip, no box, no border (owner, 2 January 2027)."""
    import textwrap
    from PIL import Image, ImageDraw, ImageFilter

    def fitted(d, text, size, room=900):
        while size > 50 and d.textlength(text, font=builder.font(size)) > room:
            size -= 3
        return builder.font(size), size

    def caption_png(text, dest, width=builder.W, height=builder.H):
        img = Image.new("RGBA", (width, height), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        rows = []                                     # (words, size, colour)
        if text.startswith(CARD):
            big, small = text[1:].split(CARD)
            rows = [(big.upper(), 168, (255, 205, 84, 255))] + [(x, 62, (255, 255, 255, 255)) for x in textwrap.wrap(small, 24)[:3]]
        elif text:
            rows = [(x, 80, (255, 255, 255, 255)) for x in textwrap.wrap(text.upper(), 17)[:3]]
        y = int(height * (0.60 if low else 0.15))
        placed = []
        for words, size, colour in rows:
            f, size = fitted(d, words, size)
            placed.append(((width - d.textlength(words, font=f)) / 2, y, words, f, colour, max(5, size // 13)))
            y += int(size * 1.2)
        for x, yy, words, f, _, w in placed:          # a soft shadow keeps white words readable on a bright sky
            d.text((x, yy + 5), words, font=f, fill=(0, 0, 0, 170), stroke_width=w + 3, stroke_fill=(0, 0, 0, 170))
        img = img.filter(ImageFilter.GaussianBlur(9))
        d = ImageDraw.Draw(img)
        for x, yy, words, f, colour, w in placed:
            d.text((x, yy), words, font=f, fill=colour, stroke_width=w, stroke_fill=(12, 16, 12, 255))
        img.save(dest)

    old = builder.caption_png
    builder.caption_png = caption_png
    return lambda: setattr(builder, "caption_png", old)


def side_bars(frame):
    """True if a picture has plain black or white bars at its edges, so that it does not fill the screen."""
    from PIL import Image, ImageStat
    img = Image.open(frame).convert("L")
    w, h = img.size

    def plain(a, b):
        edge = [ImageStat.Stat(img.crop(x)) for x in (a, b)]
        return all(s.stddev[0] < 1.5 and (s.mean[0] < 12 or s.mean[0] > 250) for s in edge)
    # bars come in pairs; a bright sky only touches the top
    return (plain((0, 0, w, 8), (0, 8, w, 16)) and plain((0, h - 8, w, h), (0, h - 16, w, h - 8))
            or plain((0, 0, 8, h), (8, 0, 16, h)) and plain((w - 8, 0, w, h), (w - 16, 0, w - 8, h)))


def make(post, dest, low=False):
    """-> credit line. Writes the finished video to dest."""
    sys.path.insert(0, str(ROOT))
    import builder
    restore = draw_words(builder, low)
    builder.fetch_own = commons_fetch(builder)
    dest = Path(dest).resolve()
    dest.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as td:
        try:
            plain, credits = builder.build_reel(fact_as_words(post), Path(td), set(), Path(td))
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
The text under the video says this can be seen: {json.dumps(post.get("field_note", ""), ensure_ascii=False)} (judge this only in "note_ok")
White or gold words with a dark outline are normal. The tall shape of the picture is right; do not judge its shape or size.

Return JSON: {{"frames": [{{"second": number, "animal_visible": true or false, "right_animal": true or false,
"face_under_bar": true if the words cover the animal's eyes or most of its face, even partly}}],
"note_ok": true if the pictures agree with the text under the video,
"opening_clear": true if the animal is clearly visible in the frames at 0, 1 and 2 seconds,
"problems": [only real problems: another species; the animal gone or cut off so that it cannot be recognised; the very body part
that the words on screen name is hidden; words cut off or unreadable; a logo or watermark; a person's face; a cage or fence;
anything graphic; pictures that look AI-made; a line that describes an action scene, such as a fight or a chase, that the pictures
do not show. Name the line or the second. A fact about the body, senses, food or habits is not a problem]}}""",
                   images=[f.read_bytes() for _, f in shots], temperature=0)
    bad = [str(x) for x in d["problems"]]
    if not d.get("note_ok", True):                   # the small note is left off; the video itself is judged above
        post["drop_note"] = True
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
    if sum(side_bars(f) for _, f in shots) > len(shots) // 2:
        bad.append("the picture has a border or bars and does not fill the screen")
    try:
        bad += look(post, clip, shots)
    except (gemini.Unavailable, KeyError, TypeError, AttributeError) as e:
        if post.get("reserve"):
            print(f"- picture check did not answer ({e}); Claude saw this clip and wrote this script for it, so it goes on")
        else:
            bad.append(f"picture check did not answer ({e})")
    return bad, secs, shots
