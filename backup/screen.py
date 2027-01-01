#!/usr/bin/env python3
"""For Claude: pictures of every clip in the tall cut, at each allowed start, with the two places where
words can go drawn on them (yellow = top, blue = low). Shows whether a face would be covered."""
import json
import sys
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

import build
import planner as P

TOP, LOW = (0.164, 0.275), (0.60, 0.711)        # two lines of words need this much height
OUT = P.ROOT / "backup_out/screen"


def main():
    sys.path.insert(0, str(P.ROOT))
    import builder
    builder.fetch_own = build.commons_fetch(builder)
    font = ImageFont.truetype(builder.FONT_BOLD, 15)
    OUT.mkdir(parents=True, exist_ok=True)
    clips = P.load("backup/clips.json")["clips"]
    only = sys.argv[1:]
    cells = []
    for key, c in clips.items():
        if only and key not in only:
            continue
        with tempfile.TemporaryDirectory() as td:
            try:
                site, ident = key.split(":", 1)
                f, _ = builder.find_video("", 1, set(), Path(td), pin=ident if site == "pixabay" else None, drive=key if site == "wm" else None,
                                          pexels_pin=ident if site == "pexels" else None)
                length = builder.probe_duration(f)
                for s in c["starts"][:4]:
                    for add in (0.2, 3.5):
                        t = min(min(s, max(0, length - 5)) + add, length - 0.2)
                        p = Path(td) / f"{s}_{add}.jpg"
                        build.sh("ffmpeg", "-v", "error", "-y", "-ss", f"{t:.2f}", "-i", f, "-frames:v", "1", "-vf",
                                 "scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,scale=198:352", p)
                        im = Image.open(p).convert("RGB")
                        d = ImageDraw.Draw(im)
                        for (a, b), col in ((TOP, "yellow"), (LOW, "cyan")):
                            d.rectangle((1, a * 352, 196, b * 352), outline=col, width=2)
                        cell = Image.new("RGB", (200, 376), "white")
                        cell.paste(im, (1, 22))
                        ImageDraw.Draw(cell).text((2, 2), f"{key.split(':')[-1][:14]} {s}+{add:.0f} L{length:.0f}", fill="red", font=font)
                        cells.append(cell)
                print("ok", key, f"{length:.1f}s", flush=True)
            except Exception as e:
                print("FAILED", key, str(e)[:150], flush=True)
    for n in range(0, len(cells), 50):
        part = cells[n:n + 50]
        sheet = Image.new("RGB", (2000, 376 * ((len(part) + 9) // 10)), "white")
        for i, c in enumerate(part):
            sheet.paste(c, (i % 10 * 200, i // 10 * 376))
        sheet.save(OUT / f"screen-{n // 50:02d}.jpg", quality=82)


if __name__ == "__main__":
    main()
