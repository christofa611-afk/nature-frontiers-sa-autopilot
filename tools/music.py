#!/usr/bin/env python3
"""Original background music for Nature Frontiers SA videos (added 2026-12-25, owner's request).

Every tune is composed here, note by note, from plain sine waves and noise. No samples,
no songs, no music service: nothing in it belongs to anybody else. Each video gets its
own tune (key, chords, pattern and tempo are chosen from the video's name).

  python tools/music.py preview MOOD SECONDS out.wav [name]
  python tools/music.py mix in.mp4 out.mp4 MOOD NAME       voice stays clearly on top
  python tools/music.py releases                           used by .github/workflows/music.yml
"""
import datetime as D, hashlib, json, os, pathlib, re, shutil, subprocess, sys, tempfile, time
import numpy as np
from scipy.io import wavfile
from scipy.signal import fftconvolve, butter, sosfilt

SR = 44100
TAG = "nf-original-music-v1"
ROOT = pathlib.Path(__file__).resolve().parent.parent
LOG = ROOT / "music" / "done.json"
MINOR, MAJOR, DORIAN = [0, 2, 3, 5, 7, 8, 10], [0, 2, 4, 5, 7, 9, 11], [0, 2, 3, 5, 7, 9, 10]
MOODS = {   # tempo range, scale, chord loops (scale steps), pluck density, drum level, pad brightness
    "tension": ((72, 84), MINOR, [[0, 5, 3, 4], [0, 0, 5, 6], [0, 3, 0, 4]], .35, .55, 700),
    "wonder":  ((66, 78), MAJOR, [[0, 4, 5, 3], [0, 2, 3, 4], [3, 0, 4, 5]], .55, .18, 1100),
    "warm":    ((74, 86), MAJOR, [[0, 3, 0, 4], [0, 5, 3, 4], [3, 4, 0, 0]], .60, .28, 1000),
    "playful": ((96, 108), MAJOR, [[0, 3, 4, 0], [0, 5, 1, 4], [0, 4, 3, 4]], .75, .35, 1200),
    "journey": ((84, 94), DORIAN, [[0, 6, 3, 0], [0, 3, 6, 4], [0, 2, 6, 3]], .60, .60, 900),
}
WORDS = [
    ("playful", "monkey|macaque|squirrel|otter|penguin|crab|hedgehog|piglet|coot|dance|clumsy|housekeeper|ants\\b|mantis"),
    ("tension", "warning|standoff|rival|fight|crocodile|croc|snake|clash|danger|strike|roar|angry|vulture|hunter|stare|vs|predator|escape|box"),
    ("warm", "mother|baby|babies|calf|cub|pup|chick|family|parent|foal|cygnet"),
    ("journey", "migrat|wildebeest|run|travel|serengeti|kilomet|ocean|journey|zebra|across|fly"),
]


def pick_mood(text):
    t = text.lower()
    best = [(len(re.findall(r"\b(?:%s)" % w, t)), -i, m) for i, (m, w) in enumerate(WORDS)]
    n, _, m = max(best)
    return m if n else "wonder"


def compose(mood, seconds, name):
    rng = np.random.default_rng(int(hashlib.sha256(name.encode()).hexdigest()[:12], 16))
    (lo, hi), scale, loops, dens, drum, bright = MOODS[mood]
    bpm = rng.uniform(lo, hi); beat = 60 / bpm; bar = 4 * beat
    root = 45 + int(rng.integers(0, 8))
    loop = loops[int(rng.integers(len(loops)))]
    n = int((seconds + 4) * SR); L = np.zeros(n); R = np.zeros(n)
    hz = lambda m: 440 * 2 ** ((m - 69) / 12)
    step = lambda s: root + 12 * (s // 7) + scale[s % 7]

    def put(sig, t, gain, pan):
        i = int(t * SR)
        if i >= n: return
        s = sig[:n - i]
        L[i:i + len(s)] += s * gain * np.cos((pan + 1) * np.pi / 4)
        R[i:i + len(s)] += s * gain * np.sin((pan + 1) * np.pi / 4)

    def pad(m, dur):
        t = np.arange(int(dur * SR)) / SR; f = hz(m); s = 0
        for det in (-.0025, 0, .0025):
            ph = rng.uniform(0, 6.28)
            for k in range(1, 9):
                if f * k > 5000: break
                s = s + np.sin(2 * np.pi * f * (1 + det) * k * t + ph * k) / k * np.exp(-f * k / bright)
        env = np.minimum(1, t / (dur * .35)) * np.minimum(1, (dur - t) / (dur * .35))
        return s * np.sin(env * np.pi / 2) ** 2

    wood = rng.random() < .5

    def pluck(m, dur=1.8):
        t = np.arange(int(dur * SR)) / SR; f = hz(m)
        parts = ((1, 1, 3.2), (4, .28, 11), (9.2, .06, 26)) if wood else ((1, 1, 2.6), (2, .35, 4.5), (5.4, .10, 16))
        s = sum(a * np.sin(2 * np.pi * f * k * t) * np.exp(-d * t) for k, a, d in parts if f * k < 9000)
        return s * np.minimum(1, t / .004)

    def hit(f0, dur, noise):
        t = np.arange(int(dur * SR)) / SR
        s = np.sin(2 * np.pi * (f0 * t + f0 * .10 * (1 - np.exp(-t * 28)))) * np.exp(-t * 6.5)
        w = rng.standard_normal(len(t)) * np.exp(-t * 60) * noise
        return (s + w) * np.minimum(1, t / .003)

    # a short melody idea that comes back, with small changes, like a real theme
    idea = [(int(s), int(d)) for s, d in zip(rng.integers(0, 16, 6), rng.choice([0, 2, 4, 6, 7, 9], 6))]
    pat = rng.random(16)
    bars = int(np.ceil((seconds + 2) / bar))
    for b in range(bars):
        c = loop[b % 4]; t0 = b * bar
        prog = min(1, b / 3)                       # starts softly, then opens up
        part = (b // 8) % 3                        # every 8 bars the texture changes
        for s in (c, c + 2, c + 4):
            put(pad(step(s) + 12, bar * 1.45), t0, .045, rng.uniform(-.5, .5))
        put(pad(step(c), bar * 1.3), t0, .075, 0)
        for q in range(16):                        # gentle broken chord
            if pat[q] < dens * (.55 + .45 * prog) and not (part == 1 and q % 4):
                s = c + [0, 2, 4, 7, 4, 2, 9, 4][q % 8]
                put(pluck(step(s) + 24), t0 + q * beat / 4 + rng.uniform(0, .010), rng.uniform(.07, .12), rng.uniform(-.6, .6))
        if b % 4 in (1, 3) and part != 1:          # the theme
            for q, d in idea:
                put(pluck(step(c + d) + 24, 2.4), t0 + q * beat / 4, .17, .15)
        if drum and b > 0:
            put(hit(58, .9, .02), t0, drum * .30, 0)
            put(hit(58, .7, .02), t0 + 2.5 * beat, drum * .17, 0)
            if part != 1:
                for q in (2, 5, 7):
                    put(hit(150, .25, .25), t0 + q * beat / 2, drum * rng.uniform(.05, .10), rng.uniform(-.5, .5))
    # room sound
    ir_t = np.arange(int(2.2 * SR)) / SR; out = []
    for ch in (L, R):
        ir = rng.standard_normal(len(ir_t)) * np.exp(-ir_t * 3.0)
        ir = sosfilt(butter(2, 3500, fs=SR, output="sos"), ir); ir /= np.sqrt((ir ** 2).sum())
        out.append(ch + .30 * fftconvolve(ch, ir)[:n])
    x = np.stack(out, 1)[:int(seconds * SR)]
    x = sosfilt(butter(2, 45, "high", fs=SR, output="sos"), x, axis=0)
    x = np.tanh(x / (np.sqrt((x ** 2).mean()) * 7)) ; x *= .10 / np.sqrt((x ** 2).mean())
    fi, fo = int(.25 * SR), int(min(2.0, seconds / 6) * SR)
    x[:fi] *= np.linspace(0, 1, fi)[:, None]; x[-fo:] *= np.linspace(1, 0, fo)[:, None] ** 1.5
    return np.clip(x, -1, 1)


def sh(*a):
    r = subprocess.run([str(x) for x in a], capture_output=True, text=True)
    if r.returncode: raise RuntimeError(f"{a[0]}: {r.stderr[-400:]}")
    return r.stdout


def probe(p):
    return json.loads(sh("ffprobe", "-v", "error", "-show_entries", "format=duration:format_tags:stream=codec_type,duration", "-of", "json", p))


def has_music(p):
    return TAG in json.dumps(probe(p)["format"].get("tags", {}))


def mix(src, dst, mood, name):
    dur = float(probe(src)["format"]["duration"])
    with tempfile.TemporaryDirectory() as td:
        w = f"{td}/m.wav"
        wavfile.write(w, SR, (compose(mood, dur, name) * 32767).astype(np.int16))
        # music sits well under the voice, and dips further while the narrator speaks
        fc = ("[0:a]aresample=44100,aformat=channel_layouts=stereo,asplit=2[v][k];[1:a]volume=0.62[m];"
              "[m][k]sidechaincompress=threshold=0.02:ratio=4:attack=60:release=600[d];"
              "[v][d]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.95:level=0[a]")
        sh("ffmpeg", "-v", "error", "-y", "-i", src, "-i", w, "-filter_complex", fc, "-map", "0:v", "-map", "[a]",
           "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", "-map_metadata", "0", "-metadata", f"comment={TAG} {mood}",
           "-movflags", "+faststart", dst)
    # copying a video drops its AI label, so copy the same label over from the original
    if shutil.which("exiftool"): sh("exiftool", "-overwrite_original", "-q", "-TagsFromFile", src, "-XMP:all", dst)
    if abs(float(probe(dst)["format"]["duration"]) - dur) > .15 or not has_music(dst):
        raise RuntimeError("the finished file does not match the original")


def wait_for_quiet_time():
    """Never swap a file while Make may be posting (each slot runs for about 15 minutes)."""
    while True:
        n = D.datetime.now(D.timezone(D.timedelta(hours=2))); m = n.hour * 60 + n.minute
        busy = [s for s in (150, 440, 730, 1020, 1310) if s - 8 <= m <= s + 28]
        if not busy: return
        print("waiting for the posting slot to pass"); time.sleep(60)


def releases():
    repo = os.environ["GITHUB_REPOSITORY"]
    done = json.loads(LOG.read_text()) if LOG.exists() else {}
    today = D.datetime.now(D.timezone(D.timedelta(hours=2))).date().isoformat()
    only = (ROOT / "music" / "only.txt").read_text().split() if (ROOT / "music" / "only.txt").exists() else None
    failed = 0
    for q in [] if only else sorted((ROOT / "media").glob("*/*.mp4")):       # videos kept inside the project itself
        try:
            if has_music(q): continue
            with tempfile.TemporaryDirectory() as td:
                dst = pathlib.Path(td) / q.name
                mix(q, dst, "tension" if "croc" in str(q) else "wonder", f"{q.parent.name}/{q.stem}")
                shutil.copyfile(dst, q); print(q.relative_to(ROOT), "music added", flush=True)
        except Exception as e: failed += 1; print(q.name, "FAILED", str(e)[:300], flush=True)
    for f in sorted((ROOT / "built").glob("*.json")):
        date = f.stem
        if only and date not in only: continue
        if date < today or date[:3] == "209": continue            # past days and tests
        posts = [p for p in json.loads(f.read_text())["posts"] if p.get("ok") and str(p.get("file", "")).endswith(".mp4")]
        plan = {}
        for d in ("plans", "plans_wm"):
            q = ROOT / d / f"{date}.json"
            if q.exists():
                try: plan = {p["code"]: p for p in json.loads(q.read_text())["posts"]}
                except Exception: pass
        try: rel = json.loads(sh("gh", "api", f"repos/{repo}/releases/tags/posts-{date}"))
        except RuntimeError as e: print(date, "no release", e); continue
        assets = {a["name"]: a for a in json.loads(sh("gh", "api", f"repos/{repo}/releases/{rel['id']}/assets?per_page=100"))}
        for p in posts:
            name, key = p["file"], f"{date}/{p['code']}"; a = assets.get(name); tmp = f"music-{name}"
            try:
                if not a:
                    if tmp in assets:          # an earlier run stopped between delete and rename
                        sh("gh", "api", "-X", "PATCH", f"repos/{repo}/releases/assets/{assets[tmp]['id']}", "-f", f"name={name}"); print(key, "restored")
                    continue
                if done.get(key, {}).get("asset") == a["id"]: continue
                with tempfile.TemporaryDirectory() as td:
                    sh("gh", "release", "download", f"posts-{date}", "-p", name, "-D", td, "-R", repo)
                    src, dst = f"{td}/{name}", f"{td}/{tmp}"
                    if has_music(src): done[key] = {"asset": a["id"], "mood": "kept"}; continue
                    want = str((plan.get(p["code"]) or {}).get("music") or "").lower()
                    mood = want if want in MOODS else pick_mood(f"{p.get('title') or ''} {(p.get('caption') or '')[:220]}")
                    mix(src, dst, mood, key)
                    sh("gh", "release", "upload", f"posts-{date}", dst, "--clobber", "-R", repo)
                    now = {x["name"]: x for x in json.loads(sh("gh", "api", f"repos/{repo}/releases/{rel['id']}/assets?per_page=100"))}
                    if now[tmp]["size"] != os.path.getsize(dst): raise RuntimeError("upload incomplete")
                    wait_for_quiet_time()
                    sh("gh", "api", "-X", "DELETE", f"repos/{repo}/releases/assets/{a['id']}")
                    for k in range(6):
                        try: sh("gh", "api", "-X", "PATCH", f"repos/{repo}/releases/assets/{now[tmp]['id']}", "-f", f"name={name}"); break
                        except RuntimeError:
                            if k == 5: raise
                            time.sleep(5)
                    done[key] = {"asset": now[tmp]["id"], "mood": mood}
                    print(key, mood, "music added", flush=True)
            except Exception as e:
                failed += 1; print(key, "FAILED", str(e)[:300], flush=True)
            LOG.parent.mkdir(exist_ok=True); LOG.write_text(json.dumps(done, indent=1, sort_keys=True))
    LOG.parent.mkdir(exist_ok=True); LOG.write_text(json.dumps(done, indent=1, sort_keys=True))
    if failed: sys.exit(f"{failed} videos could not get music (they keep their old sound)")


if __name__ == "__main__":
    c = sys.argv[1]
    if c == "preview":
        wavfile.write(sys.argv[4], SR, (compose(sys.argv[2], float(sys.argv[3]), (sys.argv + ["demo"])[5]) * 32767).astype(np.int16))
    elif c == "mix": mix(*sys.argv[2:6])
    elif c == "releases": releases()
