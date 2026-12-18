#!/usr/bin/env python3
"""Nature Frontiers SA autopilot builder.

Reads queue/<date>.json files that have no matching built/<date>.done marker,
builds each post (Reels from free Pixabay (or Pexels) footage + offline Piper narration,
image posts from free Pexels photos + text overlay) and writes them to
out/<date>/ with a manifest.json. The GitHub workflow uploads out/<date>/ as a
release named posts-<date>.

Plan: the daily Claude task drops plan-<date>.json files into a public Google
plans/ folder in this repo (or the Drive folder PLAN_FOLDER_ID); each new day is copied to queue/<date>.json.

Day format:
{
  "date": "2026-12-18",
  "posts": [
    {"code": "R1", "type": "reel", "slot": "03:00", "title": "...",
     "beats": [{"query": "bison snow", "text": "On-screen words", "say": "Narration line",
                "pixabay_id": 240271, "start": 4.5, "must": ["kangaroo", "fight"]}, ...],
     (pixabay_id, start and must are optional: pixabay_id pins an exact clip, which
      can be reused by several beats at different start seconds; must lists words
      that have to appear in the clip's tags when no id is pinned)
     "caption": "...", "first_comment": "..."},
    {"code": "I1", "type": "image", "slot": "09:00", "title": "...",
     "query": "giraffe", "pixabay_id": 123456 (optional exact photo), "overlay": "8-15 word headline", "subtext": "optional line",
     "caption": "...", "first_comment": "..."}
  ]
}

Local test mode: set NF_OFFLINE=1 to use generated test footage and silent
narration (no network needed).
"""
import json
import os
import random
import shutil
import subprocess
import sys
import tempfile
import textwrap
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageFilter

ROOT = Path(__file__).resolve().parent
QUEUE = ROOT / "queue"
BUILT = ROOT / "built"
OUT = ROOT / "out"
USED = ROOT / "data" / "used_media.json"
OFFLINE = os.environ.get("NF_OFFLINE") == "1"
PEXELS_KEY = os.environ.get("PEXELS_API_KEY", "")
PIXABAY_KEY = os.environ.get("PIXABAY_API_KEY", "")
PIPER_BIN = os.environ.get("PIPER_BIN", "piper/piper")
PIPER_MODEL = os.environ.get("PIPER_MODEL", "voices/en_US-ljspeech-high.onnx")
W, H = 1080, 1920          # Reel frame
IW, IH = 1080, 1350        # 4:5 image post
FONT_BOLD = next((p for p in [
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/dejavu/DejaVuSans-Bold.ttf"] if Path(p).exists()), None)


def font(size):
    return ImageFont.truetype(FONT_BOLD, size) if FONT_BOLD else ImageFont.load_default()


def run(cmd):
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)


def probe_duration(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                          "-of", "default=nw=1:nk=1", str(path)],
                         capture_output=True, text=True, check=True).stdout.strip()
    return float(out or 0)


# ---------------------------------------------------------------- media sources
USAGE = ROOT / "data" / "usage.json"
_PREFIX = {"x": "pixabay", "y": "pixabay-photo", "v": "pexels", "p": "pexels-photo", "d": "drive"}


def usage_key(credit_id):
    """Credit id (x123, y123, v123, p123, d<Drive id>) -> clip library key (pixabay:123 ...)."""
    cid = str(credit_id)
    return f"{_PREFIX[cid[0]]}:{cid[1:]}" if cid and cid[0] in _PREFIX else None


def record_usage(date, credits):
    """Keep data/usage.json up to date: for every media file, the post dates it appears on.
    The planner reads it for the 21-day no-repeat rule, so nobody has to log uses by hand."""
    data = json.loads(USAGE.read_text()) if USAGE.exists() else {}
    for c in credits or []:
        k = usage_key(c.get("id", ""))
        if k:
            data[k] = sorted(set(data.get(k, [])) | {date})
    USAGE.parent.mkdir(parents=True, exist_ok=True)
    USAGE.write_text(json.dumps(dict(sorted(data.items())), indent=1))


def load_used():
    if USED.exists():
        return set(json.loads(USED.read_text()))
    return set()


def save_used(used):
    USED.parent.mkdir(parents=True, exist_ok=True)
    USED.write_text(json.dumps(sorted(used)))


def pexels(path, params):
    import requests
    r = requests.get(f"https://api.pexels.com/{path}", params=params,
                     headers={"Authorization": PEXELS_KEY}, timeout=30)
    r.raise_for_status()
    return r.json()


def pixabay(path, params):
    import requests
    params = dict(params, key=PIXABAY_KEY, safesearch="true")
    r = requests.get(f"https://pixabay.com/api/{path}", params=params, timeout=30)
    r.raise_for_status()
    return r.json()


def _pixabay_pick(v, tmp, used):
    vid = f"x{v['id']}"
    vids = v.get("videos", {})
    pick = next((vids[k] for k in ("large", "medium", "small")
                 if vids.get(k, {}).get("url") and (vids[k].get("height") or 0) >= 540), None)
    if not pick:
        return None
    p = tmp / f"{vid}.mp4"
    if not p.exists():
        download(pick["url"], p)
    used.add(vid)
    return p, {"id": vid, "by": v.get("user", "Pixabay"), "url": v.get("pageURL", ""), "site": "Pixabay"}


def find_video_pixabay(query, min_len, used, tmp, pin=None, must=None):
    """pin: exact Pixabay video id chosen by the planner (may be reused across beats).
    must: words that must all appear in the clip's tags (e.g. ["kangaroo", "fight"])."""
    if pin:
        hits = pixabay("videos/", {"id": str(pin).lstrip("x")}).get("hits", [])
        if hits:
            got = _pixabay_pick(hits[0], tmp, used)
            if got:
                return got
        raise RuntimeError(f"pinned Pixabay video {pin} not available")
    must = [m.lower() for m in (must or [])]
    for page in (1, 2, 3):
        hits = pixabay("videos/", {"q": query, "per_page": 50, "page": page}).get("hits", [])
        for v in hits:
            vid = f"x{v['id']}"
            if vid in used or v.get("duration", 0) < min_len:
                continue
            tags = (v.get("tags") or "").lower()
            if must and not all(m in tags for m in must):
                continue
            got = _pixabay_pick(v, tmp, used)
            if got:
                return got
        if len(hits) < 50:
            break
    raise RuntimeError(f"no usable footage for '{query}'" + (f" with tags {must}" if must else ""))


def find_photo_pixabay(query, used, tmp, pin=None):
    if pin:
        hits = pixabay("", {"id": str(pin).lstrip("y")}).get("hits", [])
        if not hits:
            raise RuntimeError(f"pinned Pixabay photo {pin} not available")
        ph = hits[0]
        pid = f"y{ph['id']}"
        p = tmp / f"{pid}.jpg"
        download(ph.get("largeImageURL") or ph["webformatURL"], p)
        used.add(pid)
        return p, {"id": pid, "by": ph.get("user", "Pixabay"), "url": ph.get("pageURL", ""), "site": "Pixabay"}
    for orient in ("vertical", "all"):
        hits = pixabay("", {"q": query, "image_type": "photo", "orientation": orient,
                            "per_page": 50, "min_width": 1080}).get("hits", [])
        for ph in hits:
            pid = f"y{ph['id']}"
            if pid in used:
                continue
            p = tmp / f"{pid}.jpg"
            download(ph["largeImageURL"], p)
            used.add(pid)
            return p, {"id": pid, "by": ph.get("user", "Pixabay"), "url": ph.get("pageURL", ""), "site": "Pixabay"}
    raise RuntimeError(f"no usable photo for '{query}'")


def download(url, dest):
    import requests
    with requests.get(url, stream=True, timeout=120) as r:
        r.raise_for_status()
        with open(dest, "wb") as f:
            for chunk in r.iter_content(1 << 20):
                f.write(chunk)


def fetch_own(drive_id, tmp, ext):
    """Download one of the owner's own files from the shared Drive folder
    "Nature Frontiers SA - my own footage" (link-shared by the owner, 2026-12-17)."""
    import gdown
    p = tmp / f"own_{drive_id}{ext}"
    if not p.exists():
        out = gdown.download(id=str(drive_id), output=str(p), quiet=True)
        if not out or not p.exists() or p.stat().st_size == 0:
            raise RuntimeError(f"own Drive file {drive_id} could not be downloaded (is the folder still shared by link?)")
    # Source is decided by the daily task (own / Pexels / unknown), never assumed here.
    return p, {"id": f"d{drive_id}", "by": "owner Drive folder", "url": "", "site": "drive"}


def find_video_pexels_pin(pin, used, tmp):
    """Exact Pexels video chosen by the planner (e.g. found by the clip scout)."""
    v = pexels(f"videos/videos/{str(pin).lstrip('v')}", {})
    files = [f for f in v.get("video_files", [])
             if f.get("file_type") == "video/mp4" and (f.get("width") or 0) >= 540]
    if not files:
        raise RuntimeError(f"pinned Pexels video {pin} not available")
    files.sort(key=lambda f: abs((f.get("height") or 0) - 1920))
    vid = f"v{v['id']}"
    p = tmp / f"{vid}.mp4"
    if not p.exists():
        download(files[0]["link"], p)
    used.add(vid)
    return p, {"id": vid, "by": v.get("user", {}).get("name", "Pexels"), "url": v.get("url", ""), "site": "Pexels"}


def find_photo_pexels_pin(pin, used, tmp):
    ph = pexels(f"v1/photos/{str(pin).lstrip('p')}", {})
    pid = f"p{ph['id']}"
    p = tmp / f"{pid}.jpg"
    download(ph["src"]["large2x"], p)
    used.add(pid)
    return p, {"id": pid, "by": ph.get("photographer", "Pexels"), "url": ph.get("url", ""), "site": "Pexels"}


def find_video(query, min_len, used, tmp, pin=None, must=None, drive=None, pexels_pin=None):
    """Return (path, credit) for a clip: the owner's Drive file if drive is set, a pinned Pexels
    clip if pexels_pin is set, else a free clip (Pixabay first, Pexels fallback)."""
    if pexels_pin and not OFFLINE:
        return find_video_pexels_pin(pexels_pin, used, tmp)
    if drive and not OFFLINE:
        return fetch_own(drive, tmp, ".mp4")
    if OFFLINE:
        p = tmp / f"test_{random.randint(0, 1 << 30)}.mp4"
        run(["ffmpeg", "-y", "-f", "lavfi", "-i",
             f"testsrc2=size=720x1280:rate=24:duration={min_len + 1}", "-pix_fmt", "yuv420p", str(p)])
        return p, {"id": "offline", "by": "test", "url": ""}
    if PIXABAY_KEY:
        return find_video_pixabay(query, min_len, used, tmp, pin=pin, must=must)
    for orient in ("portrait", None):
        params = {"query": query, "per_page": 30, "size": "medium"}
        if orient:
            params["orientation"] = orient
        res = pexels("videos/search", params).get("videos", [])
        for v in res:
            vid = f"v{v['id']}"
            if vid in used or v.get("duration", 0) < min_len:
                continue
            files = [f for f in v.get("video_files", [])
                     if f.get("file_type") == "video/mp4" and (f.get("width") or 0) >= 640]
            if not files:
                continue
            files.sort(key=lambda f: abs((f.get("height") or 0) - 1920))
            p = tmp / f"{vid}.mp4"
            download(files[0]["link"], p)
            used.add(vid)
            return p, {"id": vid, "by": v.get("user", {}).get("name", "Pexels"), "url": v.get("url", ""), "site": "Pexels"}
    raise RuntimeError(f"no usable footage for '{query}'")


def find_photo(query, used, tmp, pin=None, drive=None, pexels_pin=None):
    if pexels_pin and not OFFLINE:
        return find_photo_pexels_pin(pexels_pin, used, tmp)
    if drive and not OFFLINE:
        p, cr = fetch_own(drive, tmp, ".img")
        try:
            import pillow_heif
            pillow_heif.register_heif_opener()
        except Exception:
            pass
        return p, cr
    if OFFLINE:
        p = tmp / "test.jpg"
        Image.new("RGB", (1200, 1800), (70, 90, 60)).save(p)
        return p, {"id": "offline", "by": "test", "url": ""}
    if PIXABAY_KEY:
        return find_photo_pixabay(query, used, tmp, pin=pin)
    for orient in ("portrait", None):
        params = {"query": query, "per_page": 30}
        if orient:
            params["orientation"] = orient
        for ph in pexels("v1/search", params).get("photos", []):
            pid = f"p{ph['id']}"
            if pid in used:
                continue
            p = tmp / f"{pid}.jpg"
            download(ph["src"]["large2x"], p)
            used.add(pid)
            return p, {"id": pid, "by": ph.get("photographer", "Pexels"), "url": ph.get("url", ""), "site": "Pexels"}
    raise RuntimeError(f"no usable photo for '{query}'")


# ---------------------------------------------------------------- narration
TTS_ENGINE = os.environ.get("TTS_ENGINE", "kokoro")      # "kokoro" (main) or "piper" (fallback)
KOKORO_VOICE = os.environ.get("KOKORO_VOICE", "bm_lewis")   # owner's choice, 2026-12-17
_kokoro = None


def _kokoro_pipe():
    global _kokoro
    if _kokoro is None:
        from kokoro import KPipeline
        _kokoro = KPipeline(lang_code="b" if KOKORO_VOICE.startswith("b") else "a")
    return _kokoro


def _piper(text, dest):
    subprocess.run([PIPER_BIN, "--model", PIPER_MODEL, "--output_file", str(dest),
                    "--length_scale", "1.0", "--sentence_silence", "0.15"],
                   input=text.encode(), check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)


def tts(text, dest):
    """Narration. Kokoro (Apache-2.0) voice first; Piper LJ Speech if Kokoro is unavailable, so posts never stop."""
    if OFFLINE:
        secs = max(1.5, len(text.split()) / 2.6)
        run(["ffmpeg", "-y", "-f", "lavfi", "-i", "anullsrc=r=22050:cl=mono", "-t", f"{secs:.2f}", str(dest)])
        return
    raw = Path(str(dest) + ".raw.wav")
    try:
        if TTS_ENGINE != "kokoro":
            raise RuntimeError("kokoro switched off")
        import numpy as np
        import soundfile as sf
        parts = [a for _, _, a in _kokoro_pipe()(text, voice=KOKORO_VOICE, speed=1.0)]
        sf.write(str(raw), np.concatenate([np.asarray(p) for p in parts]), 24000)
    except Exception as e:
        print(f"Kokoro voice unavailable ({e}); using Piper")
        if not Path(PIPER_BIN).exists():
            raise RuntimeError("no narrator voice installed")
        _piper(text, raw)
    # even loudness for every narration line
    run(["ffmpeg", "-y", "-i", str(raw), "-af", "loudnorm=I=-16:TP=-1.5", "-ar", "24000", str(dest)])
    raw.unlink(missing_ok=True)


# ---------------------------------------------------------------- overlays
def caption_png(text, dest, width=W, height=H):
    """Bold on-screen words with a soft dark band, placed in the upper-middle (safe zone)."""
    img = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    if text:
        f = font(68)
        lines = textwrap.wrap(text.upper(), width=20)[:3]
        d = ImageDraw.Draw(img)
        lh = 84
        block = lh * len(lines)
        y0 = int(height * 0.18)
        band = Image.new("RGBA", (width, block + 60), (0, 0, 0, 120))
        img.alpha_composite(band, (0, y0 - 30))
        for i, ln in enumerate(lines):
            tw = d.textlength(ln, font=f)
            x = (width - tw) / 2
            y = y0 + i * lh
            d.text((x + 3, y + 3), ln, font=f, fill=(0, 0, 0, 200))
            d.text((x, y), ln, font=f, fill=(255, 255, 255, 255))
    img.save(dest)


def card_png(card, dest, width=W, height=H):
    """Original fact card: a big figure and a short line, drawn by this builder."""
    img = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    big = str(card.get("big", ""))[:14]
    small = textwrap.wrap(str(card.get("small", "")), width=26)[:3]
    fb, fs = font(150), font(58)
    panel_h = 230 + 70 * len(small)
    y0 = int(height * 0.40)
    d.rounded_rectangle((70, y0 - 40, width - 70, y0 + panel_h), radius=36, fill=(10, 18, 12, 175),
                        outline=(214, 170, 74, 255), width=5)
    tw = d.textlength(big, font=fb)
    d.text(((width - tw) / 2, y0), big, font=fb, fill=(240, 196, 92, 255))
    for i, ln in enumerate(small):
        tw = d.textlength(ln, font=fs)
        d.text(((width - tw) / 2, y0 + 190 + i * 70), ln, font=fs, fill=(255, 255, 255, 255))
    img.save(dest)


def point_png(point, dest, width=W, height=H):
    """Highlight ring drawn around the detail a beat talks about (x, y as 0-1 of the frame)."""
    img = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    x, y = float(point[0]) * width, float(point[1]) * height
    r = 120
    d.ellipse((x - r, y - r, x + r, y + r), outline=(240, 196, 92, 255), width=9)
    img.save(dest)


MOVES = ["in", "left", "out", "right", "in", "none"]


def motion_filter(move, dur):
    """Slow camera move on a 9:16 frame: push in, pull out, pan left/right, or none."""
    cover = f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H}"
    n = max(1, int(dur * 30))
    if move in ("in", "out"):
        z = f"1+0.12*on/{n}" if move == "in" else f"1.12-0.12*on/{n}"
        return (f"{cover},zoompan=z='{z}':d=1:x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)'"
                f":s={W}x{H}:fps=30")
    if move in ("left", "right"):
        big = f"scale={int(W*1.12)}:{int(H*1.12)}:force_original_aspect_ratio=increase,crop={int(W*1.12)}:{int(H*1.12)}"
        x = f"(iw-{W})*(1-t/{dur:.2f})" if move == "left" else f"(iw-{W})*t/{dur:.2f}"
        return f"{big},crop={W}:{H}:x='{x}':y='(ih-{H})/2'"
    return cover


def tag_ai_audio(path):
    """Write IPTC provenance into the file: real footage combined with an AI (synthetic) voice."""
    import shutil
    if shutil.which("exiftool"):
        subprocess.run(["exiftool", "-overwrite_original", "-q",
                        "-XMP-iptcExt:DigitalSourceType=http://cv.iptc.org/newscodes/digitalsourcetype/compositeWithTrainedAlgorithmicMedia",
                        "-XMP-dc:Description=Real wildlife footage with AI-generated narration (synthetic voice).",
                        str(path)], check=False)


EPISODE_MAX_BEAT = 9.0    # a weekly episode's beats may linger longer than a short Reel's


def beat_durations(post, tmp):
    """Voice every beat, then give each beat its length in seconds.
    Short Reels: the narration length plus a breath, 2.6 to 5 s per beat.
    Weekly episodes ("target_seconds", e.g. 180): the beats are stretched evenly
    (each 2.6 to 9 s) so the whole video is exactly the target length, frame-exact at
    30 fps. Too many words or too few beats for the target is an error, so the
    planner fixes the script instead of the video being cut or padded with nothing."""
    natural = []
    for i, b in enumerate(post["beats"]):
        wav = tmp / f"{post['code']}_{i}.wav"
        tts(b.get("say", ""), wav)
        natural.append(max(2.6, probe_duration(wav) + 0.35))
    target = post.get("target_seconds")
    if not target:
        return [min(5.0, d) for d in natural]
    target = float(target)
    if sum(natural) > target:
        raise RuntimeError(f"episode narration runs {sum(natural):.1f} s, more than {target:.0f} s: cut words or beats")
    if len(natural) * EPISODE_MAX_BEAT < target:
        raise RuntimeError(f"episode has {len(natural)} beats; needs at least {int(-(-target // EPISODE_MAX_BEAT))} for {target:.0f} s")
    durs = list(natural)
    for _ in range(50):                       # share the spare time out, respecting the 9 s cap
        spare = target - sum(durs)
        open_ = [i for i, d in enumerate(durs) if d < EPISODE_MAX_BEAT - 1e-6]
        if spare < 1e-6 or not open_:
            break
        add = spare / len(open_)
        for i in open_:
            durs[i] = min(EPISODE_MAX_BEAT, durs[i] + add)
    frames = [round(d * 30) for d in durs]   # whole frames, then the last beat takes the rounding
    frames[-1] += round(target * 30) - sum(frames)
    return [f / 30 for f in frames]


def build_reel(post, outdir, used, tmp):
    beats = post["beats"]
    segs, credits, audio_parts = [], [], []
    first_clip = None
    pinned = {}
    durs = beat_durations(post, tmp)
    for i, b in enumerate(beats):
        wav = tmp / f"{post['code']}_{i}.wav"
        dur = durs[i]
        if b.get("loop") and first_clip is not None and not b.get("pixabay_id") and not b.get("drive_id") and not b.get("pexels_id"):
            clip, cr = first_clip, None
        else:
            pin = b.get("pixabay_id")
            drive = b.get("drive_id")
            pex = b.get("pexels_id")
            key = f"d{drive}" if drive else (f"v{pex}" if pex else (str(pin) if pin else None))
            if key and key in pinned:
                clip, cr = pinned[key], None
            else:
                clip, cr = find_video(b.get("query", ""), dur + 1, used, tmp, pin=pin, must=b.get("must"), drive=drive, pexels_pin=pex)
                if key:
                    pinned[key] = clip
            if first_clip is None:
                first_clip = clip
        if cr and cr["id"] not in {c["id"] for c in credits}:
            credits.append(cr)
        cap = tmp / f"{post['code']}_{i}.png"
        caption_png(b.get("text", ""), cap)
        seg = tmp / f"{post['code']}_{i}.mp4"
        clip_len = probe_duration(clip)
        if b.get("start") is not None:
            start = max(0.0, min(float(b["start"]), clip_len - dur - 0.05))
        else:
            start = 0.0 if b.get("loop") else min(1.0, max(0.0, clip_len - dur - 0.1))
        move = b.get("move") or MOVES[(i + len(post.get("title", ""))) % len(MOVES)]
        img_in = lambda p: ["-loop", "1", "-framerate", "30", "-t", f"{dur:.2f}", "-i", str(p)]
        inputs = img_in(cap)
        chain = f"[0:v]fps=30,{motion_filter(move, dur)},setsar=1,eq=contrast=1.04:saturation=1.06"
        if b.get("card"):
            chain += ",boxblur=12:2,eq=brightness=-0.18"
        chain += "[v];[v][1:v]overlay=0:0:shortest=1[o0]"
        last = "o0"
        extra = []
        if b.get("card"):
            cp = tmp / f"{post['code']}_{i}_card.png"
            card_png(b["card"], cp)
            extra.append(cp)
        if b.get("point"):
            pp = tmp / f"{post['code']}_{i}_pt.png"
            point_png(b["point"], pp)
            extra.append(pp)
        for k, e in enumerate(extra):
            inputs += img_in(e)
            chain += f";[{last}][{k + 2}:v]overlay=0:0:shortest=1[o{k + 1}]"
            last = f"o{k + 1}"
        run(["ffmpeg", "-y", "-ss", f"{start:.2f}", "-t", f"{dur:.2f}", "-i", str(clip), *inputs,
             "-filter_complex", chain,
             "-map", f"[{last}]", "-t", f"{dur:.2f}", "-an", "-c:v", "libx264", "-preset", "veryfast", "-crf", "21",
             "-pix_fmt", "yuv420p", str(seg)])
        padded = tmp / f"{post['code']}_{i}_pad.wav"
        run(["ffmpeg", "-y", "-i", str(wav), "-af", f"apad,atrim=0:{dur:.2f}", "-ar", "44100", "-ac", "2", str(padded)])
        segs.append(seg)
        audio_parts.append(padded)
    lst = tmp / f"{post['code']}_list.txt"
    lst.write_text("".join(f"file '{s}'\n" for s in segs))
    vid = tmp / f"{post['code']}_v.mp4"
    run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy", str(vid)])
    alst = tmp / f"{post['code']}_alist.txt"
    alst.write_text("".join(f"file '{a}'\n" for a in audio_parts))
    aud = tmp / f"{post['code']}_a.wav"
    run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(alst), "-c", "copy", str(aud)])
    final = outdir / f"{post['code']}.mp4"
    if post.get("target_seconds"):             # exact length: pad the sound, cut both at the target
        t = f"{float(post['target_seconds']):.3f}"
        run(["ffmpeg", "-y", "-i", str(vid), "-i", str(aud), "-map", "0:v", "-map", "1:a",
             "-c:v", "copy", "-af", "apad", "-c:a", "aac", "-b:a", "160k", "-t", t,
             "-movflags", "+faststart", str(final)])
    else:
        run(["ffmpeg", "-y", "-i", str(vid), "-i", str(aud), "-map", "0:v", "-map", "1:a",
             "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart", str(final)])
    if post.get("target_seconds"):
        got = probe_duration(final)
        if abs(got - float(post["target_seconds"])) > 0.1:
            raise RuntimeError(f"episode came out {got:.2f} s, not {post['target_seconds']} s")
    tag_ai_audio(final)
    return final, credits


def _cover(img, w, h):
    s = max(w / img.width, h / img.height)
    img = img.resize((round(img.width * s), round(img.height * s)), Image.LANCZOS)
    left, top = (img.width - w) // 2, (img.height - h) // 2
    return img.crop((left, top, left + w, top + h))


def build_versus(post, outdir, used, tmp):
    """Face-off card (owner, 2026-12-18): two real photos side by side with a VS badge,
    a question headline on top and a label under each animal. Plan fields:
    "layout": "versus", "overlay", optional "subtext", and "left"/"right" each with
    "label" plus "pixabay_id", "drive_id" or "query"."""
    halves, credits = [], []
    for side in ("left", "right"):
        s = post[side]
        src, cr = find_photo(s.get("query", ""), used, tmp, pin=s.get("pixabay_id"), drive=s.get("drive_id"), pexels_pin=s.get("pexels_id"))
        halves.append(_cover(Image.open(src).convert("RGB"), IW // 2, IH))
        if cr["id"] not in {c["id"] for c in credits}:
            credits.append(cr)
    img = Image.new("RGBA", (IW, IH), (0, 0, 0, 255))
    img.paste(halves[0], (0, 0))
    img.paste(halves[1], (IW // 2, 0))
    # top band for the question, bottom band for the labels
    for y0, h, top in ((0, int(IH * 0.36), True), (int(IH * 0.80), int(IH * 0.20), False)):
        band = Image.new("RGBA", (IW, h), (0, 0, 0, 0))
        bd = ImageDraw.Draw(band)
        for y in range(h):
            frac = (1 - y / h) if top else (y / h)
            bd.line([(0, y), (IW, y)], fill=(0, 0, 0, int(190 * frac)))
        img.alpha_composite(band, (0, y0))
    d = ImageDraw.Draw(img)
    d.rectangle((IW // 2 - 3, int(IH * 0.36), IW // 2 + 3, IH), fill=(214, 170, 74, 255))
    r, cx, cy = 78, IW // 2, int(IH * 0.55)
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(10, 18, 12, 235), outline=(214, 170, 74, 255), width=7)
    fv = font(64)
    tw = d.textlength("VS", font=fv)
    d.text((cx - tw / 2, cy - 38), "VS", font=fv, fill=(240, 196, 92, 255))
    f1, f2 = font(60), font(34)
    y = 60
    for ln in textwrap.wrap(post["overlay"], width=26)[:4]:
        tw = d.textlength(ln, font=f1)
        d.text(((IW - tw) / 2 + 3, y + 3), ln, font=f1, fill=(0, 0, 0, 220))
        d.text(((IW - tw) / 2, y), ln, font=f1, fill=(255, 255, 255, 255))
        y += 72
    if post.get("subtext"):
        y += 8
        for ln in textwrap.wrap(post["subtext"], width=46)[:2]:
            tw = d.textlength(ln, font=f2)
            d.text(((IW - tw) / 2, y), ln, font=f2, fill=(235, 225, 190, 255))
            y += 44
    for i, side in enumerate(("left", "right")):
        lab = str(post[side].get("label", "")).upper()[:18]
        size = 44
        while size > 26 and d.textlength(lab, font=font(size)) > IW // 2 - 50:
            size -= 2
        fl = font(size)
        tw = d.textlength(lab, font=fl)
        x = (IW // 4) * (1 + 2 * i) - tw / 2
        d.text((x + 3, IH - 110 + 3), lab, font=fl, fill=(0, 0, 0, 220))
        d.text((x, IH - 110), lab, font=fl, fill=(255, 255, 255, 255))
    final = outdir / f"{post['code']}.jpg"
    img.convert("RGB").save(final, quality=92)
    return final, credits


def build_image(post, outdir, used, tmp):
    if post.get("layout") == "versus":
        return build_versus(post, outdir, used, tmp)
    src, cr = find_photo(post.get("query", ""), used, tmp, pin=post.get("pixabay_id"), drive=post.get("drive_id"), pexels_pin=post.get("pexels_id"))
    img = Image.open(src).convert("RGB")
    s = max(IW / img.width, IH / img.height)
    img = img.resize((round(img.width * s), round(img.height * s)), Image.LANCZOS)
    left, top = (img.width - IW) // 2, (img.height - IH) // 2
    img = img.crop((left, top, left + IW, top + IH)).convert("RGBA")
    # gradient band in the top third for legibility
    grad = Image.new("RGBA", (IW, int(IH * 0.42)), (0, 0, 0, 0))
    gd = ImageDraw.Draw(grad)
    for y in range(grad.height):
        a = int(175 * (1 - y / grad.height))
        gd.line([(0, y), (IW, y)], fill=(0, 0, 0, a))
    img.alpha_composite(grad, (0, 0))
    d = ImageDraw.Draw(img)
    f1, f2 = font(64), font(36)
    y = 70
    for ln in textwrap.wrap(post["overlay"], width=24)[:4]:
        tw = d.textlength(ln, font=f1)
        d.text(((IW - tw) / 2 + 3, y + 3), ln, font=f1, fill=(0, 0, 0, 220))
        d.text(((IW - tw) / 2, y), ln, font=f1, fill=(255, 255, 255, 255))
        y += 78
    if post.get("subtext"):
        y += 10
        for ln in textwrap.wrap(post["subtext"], width=44)[:2]:
            tw = d.textlength(ln, font=f2)
            d.text(((IW - tw) / 2, y), ln, font=f2, fill=(235, 225, 190, 255))
            y += 46
    final = outdir / f"{post['code']}.jpg"
    img.convert("RGB").save(final, quality=92)
    return final, [cr]


# ---------------------------------------------------------------- plan sync
PLAN_FOLDER_ID = os.environ.get("PLAN_FOLDER_ID", "1HWuC45JLhAlplAGbtiSS7edBlnMOGGkW")


def _plan_days(obj):
    days = obj.get("days", [obj]) if isinstance(obj, dict) else []
    return [d for d in days if isinstance(d, dict) and "date" in d and "posts" in d]


def sync_plan():
    """Copy day plans into queue/ and rebuild coming days whose plan changed.

    Plans come from the repo folder plans/ (YYYY-MM-DD.json, written by the daily
    Claude task) and, as a fallback, from the shared Google Drive folder
    (plan-YYYY-MM-DD.json). When both hold the same date, the repo copy wins."""
    import datetime
    today = (datetime.datetime.utcnow() + datetime.timedelta(hours=2)).strftime("%Y-%m-%d")
    found = {}
    if not OFFLINE and PLAN_FOLDER_ID:
        try:
            import re
            import requests
            html = requests.get(f"https://drive.google.com/embeddedfolderview?id={PLAN_FOLDER_ID}",
                                timeout=60).text
            for fid in dict.fromkeys(re.findall(r"/file/d/([A-Za-z0-9_-]{20,})", html)):
                try:
                    r = requests.get("https://drive.google.com/uc", params={"export": "download", "id": fid},
                                     timeout=60, stream=True)
                    if int(r.headers.get("Content-Length") or 0) > 2_000_000:
                        continue
                    for d in _plan_days(json.loads(r.raw.read(2_000_000, decode_content=True))):
                        found[d["date"]] = d
                except Exception:
                    continue
        except Exception as e:
            print(f"Drive plan folder not read: {e}")
    plans_dir = ROOT / "plans"
    if plans_dir.exists():
        for f in sorted(plans_dir.glob("*.json")):
            try:
                for d in _plan_days(json.loads(f.read_text())):
                    found[d["date"]] = d
            except Exception as e:
                print(f"skipped {f.name}: {e}")
    QUEUE.mkdir(exist_ok=True)
    for date, d in sorted(found.items()):
        q = QUEUE / f"{date}.json"
        b = BUILT / f"{date}.json"
        if not q.exists() and not b.exists():
            q.write_text(json.dumps(d, indent=2))
            print(f"queued {date}")
        elif q.exists() and date >= today and json.loads(q.read_text()) != d:
            q.write_text(json.dumps(d, indent=2))
            if b.exists():
                b.unlink()
            print(f"plan for {date} changed: queued for rebuild")


# ---------------------------------------------------------------- main
def main():
    if not OFFLINE and not (PIXABAY_KEY or PEXELS_KEY):
        sys.exit("PIXABAY_API_KEY secret is missing")
    BUILT.mkdir(exist_ok=True)
    sync_plan()
    used = load_used()
    built_any = False
    for qf in sorted(QUEUE.glob("*.json")):
        date = qf.stem
        if (BUILT / f"{date}.json").exists():
            continue
        spec = json.loads(qf.read_text())
        outdir = OUT / date
        outdir.mkdir(parents=True, exist_ok=True)
        manifest = {"date": date, "posts": []}
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            for post in spec["posts"]:
                entry = {k: post.get(k) for k in ("code", "type", "slot", "title", "caption", "first_comment")}
                try:
                    if post["type"] == "reel":
                        path, credits = build_reel(post, outdir, used, tmp)
                    else:
                        path, credits = build_image(post, outdir, used, tmp)
                    entry.update(file=path.name, credits=credits, ok=True)
                    if not date.startswith("209"):
                        record_usage(date, credits)
                except Exception as e:  # keep going; report the failure
                    entry.update(ok=False, error=str(e)[:300])
                manifest["posts"].append(entry)
                print(f"{date} {post['code']}: {'ok' if entry['ok'] else 'FAILED ' + entry['error']}")
        (outdir / "manifest.json").write_text(json.dumps(manifest, indent=2))
        (BUILT / f"{date}.json").write_text(json.dumps(manifest, indent=2))
        built_any = True
    save_used(used)
    print("built" if built_any else "nothing to build")


if __name__ == "__main__":
    main()
