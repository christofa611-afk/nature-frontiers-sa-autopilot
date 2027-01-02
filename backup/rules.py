"""Strict checks for every post the backup makes. Plain code, no AI. An empty list means it passed.

These only ever add to POLICY-FACEBOOK.md. If a check is unsure, the post is left out."""
import difflib
import json
import re
from pathlib import Path

BANNED = r"\b(brutal\w*|fatal\w*|savage\w*|kill\w*|deadly|destroy\w*|gore|gory|blood\w*|carcass\w*|insane\w*|unbelievabl\w*|epic)\b"
BAIT = (r"like if|comment (yes|no|your|below)|\bvote\b|pick a side|\btag (a|your|\d+|someone)|share (if|with|this|before)"
        r"|watch (till|until|to) the end|follow for part|double tap|type (yes|amen)|smash")
DATED = r"\b(today|tomorrow|yesterday|tonight|this (week|month|year)|breaking|just in)\b"
DANGER = r"\b(safe to (touch|feed|approach|hold|pet)|harmless|go (pet|touch|feed))\b"
LINK = r"https?://|www\.|\b[\w-]+\.(com|org|net|co\.za|link|ly)\b"
NO_START = r"^(hello|hi|hey|welcome|meet the|did you know)\b"

_EXTRA = Path(__file__).with_name("extra_banned.json")     # only ever grows; see policy.py


def extra_banned():
    return json.loads(_EXTRA.read_text())["phrases"] if _EXTRA.exists() else []


def norm(t):
    return re.sub(r"[^a-z0-9 ]", "", (t or "").lower()).strip()


def words(t):
    return len((t or "").split())


ONES = "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split()
TENS = "zero ten twenty thirty forty fifty sixty seventy eighty ninety".split()


def spoken(n):
    """42 -> 'forty two', so that a number on a card can be found in the voice."""
    if n < 20:
        return ONES[n]
    if n < 100:
        return TENS[n // 10] + (" " + ONES[n % 10] if n % 10 else "")
    if n < 1000:
        return ONES[n // 100] + " hundred" + (" " + spoken(n % 100) if n % 100 else "")
    return spoken(n // 1000) + " thousand" + (" " + spoken(n % 1000) if n % 1000 else "") if n < 1000000 else str(n)


def card_numbers_missing(beat):
    """Numbers on the fact card that the voice does not say in the same part."""
    voice = re.sub(r"[-,]| and ", " ", " " + beat.get("say", "").lower().replace(",", "") + " ")
    voice = re.sub(r"\s+", " ", voice)
    found = re.findall(r"\d+", str(beat["card"].get("big", "")).replace(",", ""))
    return [n for n in found if f" {n}" not in voice and spoken(int(n)) not in voice]


def script(post):
    return " ".join(b.get("say", "") for b in post.get("beats", []))


def check(post, message, clips, clip_key, links, history=(), same_day_links=()):
    """post: one Reel from a plan. message: the full Facebook text, AI note included.
    clips: the checked clips. clip_key: function beat -> clip name. history: earlier posts."""
    bad = []
    say = bad.append
    beats = post.get("beats", [])
    caption = post.get("caption") or ""
    comment = post.get("first_comment") or ""
    title = post.get("title") or ""
    spoken = script(post)
    screen = " ".join([title, *(b.get("text", "") for b in beats),
                       *(str(v) for b in beats for v in (b.get("card") or {}).values())])
    everything = "\n".join([screen, spoken, message, comment])

    for name, pat, text in (("banned word", BANNED, everything), ("engagement bait", BAIT, everything),
                            ("words that go out of date", DATED, everything),
                            ("unsafe advice about animals", DANGER, everything),
                            ("link in the caption", LINK, message)):
        m = re.search(pat, text, re.I)
        if m:
            say(f"{name}: '{m[0]}'")
    for phrase in extra_banned():
        if re.search(r"\b" + re.escape(phrase) + r"\b", everything, re.I):
            say(f"phrase Facebook now warns about: '{phrase}'")
    if re.search(r"\btest\b", title + " " + caption, re.I):
        say("has the word TEST")

    if post.get("type") != "reel":
        say("the backup makes Reels only")
    if not 5 <= len(beats) <= 6:
        say(f"{len(beats)} parts; needs 5 or 6")
    if beats:
        if words(beats[0].get("say")) > 9:
            say("first spoken line is longer than 9 words")
        if not 2 <= words(beats[0].get("text")) <= 4:
            say("first words on screen must be 2 to 4 words")
        if norm(beats[0].get("say")) == norm(beats[0].get("text")):
            say("first words on screen only repeat the voice")
        if re.search(NO_START, beats[0].get("say", "").strip(), re.I):
            say("weak first line")
        if not beats[-1].get("loop"):
            say("last part is not marked as the loop")
    for i, b in enumerate(beats, 1):
        if not (3 if i == 1 else 6) <= words(b.get("say")) <= 14:
            say(f"part {i}: spoken line must be 6 to 14 words")
        if not 2 <= words(b.get("text")) <= 5:
            say(f"part {i}: words on screen must be 2 to 5")
        if clip_key(b) not in clips:
            say(f"part {i}: clip is not on the checked list")
        if not isinstance(b.get("start"), (int, float)):
            say(f"part {i}: no start second")
    cards = [b["card"] for b in beats if b.get("card")]
    if len(cards) > 1 or (cards and len(str(cards[0].get("big", ""))) > 10):
        say("one fact card at most, 10 characters or fewer")

    for i, b in enumerate(beats, 1):
        if b.get("card") and card_numbers_missing(b):
            say(f"part {i}: the card shows {b['card']['big']}, but the voice does not say that number in this part")

    tags = re.findall(r"#\w+", message)
    if not 3 <= len(tags) <= 4:
        say(f"{len(tags)} hashtags; needs 3 or 4")
    if not 30 <= words(caption) <= 180:
        say(f"caption is {words(caption)} words; needs 30 to 180")
    if "?" not in caption:
        say("caption has no question")
    if "AI disclosure: the narration is an AI voice." not in message:
        say("AI voice note is missing")
    if not re.search(r"Footage: real wildlife video by \S.* via (Pixabay|Pexels|Wikimedia Commons)", message):
        say("footage credit is missing")
    m = re.fullmatch(r"(.{20,}?[.!?]) Affiliate link: (\S+)", comment.strip(), re.S)
    if not m or m[2] not in links:
        say("first comment needs one true sentence, then an approved affiliate link")
    elif m[2] in same_day_links:
        say("this affiliate link is already used that day")

    opening = norm(beats[0].get("say")) if beats else ""
    for h in history:
        if norm(h.get("title")) == norm(title):
            say(f"title already used: {title}")
        if ":" in title and ":" in (h.get("title") or "") and title.split(":")[0] == h["title"].split(":")[0] \
                and h.get("neighbour"):
            say("same title pattern as the day before or after")
        if h.get("beats"):
            if opening and norm(h["beats"][0].get("say")) == opening:
                say("opening line already used")
            if difflib.SequenceMatcher(None, norm(script(h)), norm(spoken), autojunk=False).ratio() > 0.6:
                say(f"script is too close to '{h.get('title')}'")
    return bad
