#!/usr/bin/env python3
"""Small helper for Google Gemini's free plan (secret GEMINI_API_KEY). Never prints the key.

  python backup/gemini.py        checks the key and shows which free models answer"""
import base64
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request

API = "https://generativelanguage.googleapis.com/v1beta/"


class Unavailable(Exception):
    """Gemini gave no usable answer. The backup then leaves the post out."""


def call(path, body=None, key=None, timeout=75):
    key = (key or os.environ.get("GEMINI_API_KEY") or "").strip()
    if not key:
        raise Unavailable("no key saved")
    req = urllib.request.Request(API + path, method="POST" if body else "GET",
                                 data=json.dumps(body).encode() if body else None,
                                 headers={"x-goog-api-key": key, "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        try:
            msg = json.load(e)["error"]["message"]
        except Exception:
            msg = ""
        raise Unavailable(f"code {e.code} {msg.replace(key, '***')[:160]}")
    except Exception as e:
        raise Unavailable(type(e).__name__)


def models():
    """Flash models that can write text, newest first; the small 'lite' ones last."""
    names = []
    for m in call("models?pageSize=200").get("models", []):
        n = m["name"].split("/")[-1]
        if "generateContent" in m.get("supportedGenerationMethods", []) and re.fullmatch(
                r"gemini-[\d.]+-flash(-lite)?(-preview)?", n):
            names.append(n)
    ver = lambda n: float(re.search(r"gemini-(\d+(?:\.\d+)?)", n)[1])
    return sorted(names, key=lambda n: ("lite" in n, -ver(n), "preview" in n))


_line = []                                   # models still in use, best first
_works = []                                  # models that gave an answer


def ask(prompt, images=(), as_json=True, temperature=0.9):
    """Send a prompt (and JPEG pictures). Each model has its own free limit, so a busy one goes
    to the back of the line; one that is not free or no longer offered is dropped for this run."""
    parts = [{"text": prompt}] + [{"inline_data": {"mime_type": "image/jpeg",
                                                   "data": base64.b64encode(i).decode()}} for i in images]
    cfg = {"temperature": temperature}
    if as_json:
        cfg["responseMimeType"] = "application/json"
    if not _line:
        _line.extend(models())
    why, began = "no model", time.time()
    for turn in range(2):
        for name in list(_line):
            if time.time() - began > 300:
                raise Unavailable(f"no answer in 5 minutes ({why})")
            try:
                r = call(f"models/{name}:generateContent",
                         {"contents": [{"role": "user", "parts": parts}], "generationConfig": cfg})
                text = "".join(p.get("text", "") for p in r["candidates"][0]["content"]["parts"]
                               if not p.get("thought"))
                out = json.loads(text) if as_json else text
                if name not in _works:
                    _works.append(name)
                return out
            except Unavailable as e:
                why = f"{name}: {e}"
                _line.remove(name)
                if re.match(r"code (429|5\d\d)|TimeoutError|URLError", str(e)):
                    _line.append(name)
            except (KeyError, IndexError, ValueError):
                why = f"{name}: unreadable answer"
        if turn == 0:
            time.sleep(65)                   # the per-minute limits start again
    raise Unavailable(why)


if __name__ == "__main__":
    print("# Gemini key check\n")
    try:
        names = models()
    except Unavailable as e:
        print(f"- NOT READY: {e}")
        sys.exit(1)
    good = 0
    for n in names[:8]:
        try:
            call(f"models/{n}:generateContent", {"contents": [{"parts": [{"text": "Say OK"}]}]})
            print(f"- {n}: answers")
            good += 1
        except Unavailable as e:
            print(f"- {n}: no ({e})")
    print(f"\n**{'GOOD' if good else 'NOT READY'}**")
    sys.exit(0 if good else 1)
