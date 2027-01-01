#!/usr/bin/env python3
"""Backup writer, practice mode. Writes scripts for empty times and checks them. Posts nothing.

Every fact must come from the animal's Wikipedia page: a second AI reading must copy the sentence
that proves each claim, and plain code checks that the sentence really is on the page.

  python backup/writer.py 2        write for the first 2 empty times"""
import datetime as D
import json
import re
import sys
import urllib.parse
import urllib.request
from pathlib import Path

import gemini
import planner as P
import rules

OUT = Path("backup_out")
TRIES = 4
SERIES = {"Standoff": "animals warning or facing each other", "BuiltToSurvive": "a body part or skill that keeps an animal alive",
          "AnimalFamilies": "mothers, young and groups", "WildMyths": "a common belief that is wrong"}


def wiki(title):
    q = urllib.parse.urlencode({"action": "query", "prop": "extracts", "explaintext": 1, "redirects": 1,
                                "format": "json", "titles": title})
    req = urllib.request.Request("https://en.wikipedia.org/w/api.php?" + q, headers={
        "User-Agent": "nature-frontiers-backup/1 (https://github.com/christofa611-afk/nature-frontiers-sa-autopilot)"})
    with urllib.request.urlopen(req, timeout=60) as r:
        page = next(iter(json.load(r)["query"]["pages"].values()))
    text = re.split(r"\n== (?:References|See also|Notes|External links) ==", page.get("extract", ""))[0]
    if len(text) < 1500:
        raise gemini.Unavailable(f"no good source page for {title}")
    return text[:60000]


def plain(t):
    return re.sub(r"\W+", " ", t.lower()).strip()


def proved(quote, source):
    """The copied sentence must be at least 5 words and really be in the source."""
    q = plain(quote or "")
    return len(q.split()) >= 5 and q in plain(source)


def old_posts():
    """Every real script so far (2099 files are only tests)."""
    posts = []
    for folder in ("plans", "plans_wm"):
        for f in sorted((P.ROOT / folder).glob("*.json")):
            if not f.stem.startswith("2099"):
                posts += [p for p in json.loads(f.read_text())["posts"] if p.get("type") == "reel"]
    return posts


def brief(clip, source, used, links, problems):
    return f"""You write one short Facebook Reel for Nature Frontiers SA, a South African wildlife page.
Voice: a warm, calm safari guide talking to a friend. Very simple English. Specific, never hype.

WHAT THE VIDEO SHOWS (the only footage; never say that anything else is visible or happens): {clip['shows']}
ANIMAL: {clip['animal']}

SOURCE. Use ONLY facts stated in this text. Keep words like "may", "often" and "some". Do not add numbers or facts from memory.
<<<
{source}
>>>

Pick ONE surprising idea from the source that suits this footage, and tell it as a small story:
part 1 surprises, part 2 opens a question, the middle explains, the last part answers part 1.

Return JSON:
{{"title": "4 to 9 words, no colon",
 "series": one of {json.dumps(SERIES)} (the key only),
 "music": one of ["tension","wonder","warm","playful","journey"],
 "beats": [5 or 6 items: {{"say": "...", "text": "...", "start": number}}],
 "caption": "...", "comment": "..."}}

Strict rules:
- Part 1 "say": 4 to 9 words. Other parts: 7 to 13 words. Each "say" is one full sentence.
- "text" (words on screen): 2 to 4 words, adding to the voice, not repeating it.
- "start": one of {clip['starts']}.
- Exactly ONE part also has "card": {{"big": "at most 10 characters", "small": "at most 8 words"}}.
- caption: the first line answers a question people search for. Then 2 or 3 short sentences. Then one honest question
  people would like to answer. Then a last line with exactly 2 hashtags about the animal. 60 to 110 words.
- comment: one true sentence, 8 to 20 words, about this animal from the source. No link.
- Never use: kill, blood, brutal, deadly, fatal, savage, epic, insane, unbelievable, today, tomorrow, this week.
- Never ask for likes, shares, tags, votes, comments or follows. Never say that an animal is safe to touch or approach.
- No links. No emoji. Do not start with "Did you know", "Meet" or a greeting.
- Do not reuse these old titles or ideas: {json.dumps(used)}
{"- Your last try was refused. Fix this: " + json.dumps(problems) if problems else ""}"""


def fact_brief(post, clip, source):
    lines = [b["say"] for b in post["beats"]] + [f"{b['card']['big']} {b['card']['small']}" for b in post["beats"] if b.get("card")]
    return f"""You are a strict fact checker for a wildlife page. Trust nothing.

SOURCE:
<<<
{source}
>>>
THE VIDEO SHOWS ONLY: {clip['shows']}

TEXT TO CHECK:
{json.dumps({"title": post["title"], "voice": lines, "screen": [b["text"] for b in post["beats"]], "caption": post["caption"], "comment": post["comment_sentence"]}, ensure_ascii=False)}

Return JSON: {{"claims": [{{"claim": "...", "verdict": "true" or "false" or "unsure", "quote": "the exact sentence, or part of it, copied word for word from the SOURCE"}}],
"picture_problems": ["each line that says something is happening in the video that it does not show"],
"tone_problems": ["anything cruel, misleading, exaggerated, or unsafe advice about wild animals"]}}
List EVERY factual claim in the title, voice, caption and comment. A claim that is stronger than the source
(for example "always" where the source says "often") is "false". Use "unsure" when the source does not say it."""


def write(at, key, clip, source, history, links, same_day):
    """-> (post or None, log). Up to TRIES attempts; anything doubtful is thrown away."""
    log, problems = [], []
    used = [h["title"] for h in history if P.same_animal(clip["animal"], h["title"] + " " + (h.get("caption") or "")[:200])]
    site, ident = key.split(":", 1)
    pin = {"drive_id": key} if site == "wm" else {f"{site}_id": int(ident)}
    link = next(l for l in links if l not in same_day)
    for n in range(1, TRIES + 1):
        try:
            d = gemini.ask(brief(clip, source, used, links, problems))
            beats = [{"text": b["text"], "say": b["say"], **pin, "start": b["start"],
                      "move": P_MOVES[i % len(P_MOVES)], **({"card": b["card"]} if b.get("card") else {})}
                     for i, b in enumerate(d["beats"])]
            beats[-1]["loop"] = True
            series = d["series"] if d["series"] in SERIES else "BuiltToSurvive"
            post = {"code": "B1", "type": "reel", "slot": at.strftime("%H:%M"), "title": d["title"].strip(), "beats": beats,
                    "music": d.get("music", "wonder"), "caption": d["caption"].strip() + f" #{series}",
                    "comment_sentence": d["comment"].strip(),
                    "first_comment": f"{d['comment'].strip()} Affiliate link: {link}"}
        except gemini.Unavailable as e:
            log.append(f"try {n}: Gemini did not answer ({e})")
            continue
        except (KeyError, TypeError, ValueError, IndexError) as e:
            log.append(f"try {n}: answer had the wrong shape ({type(e).__name__})")
            continue
        message = post["caption"] + "\n\nAI disclosure: the narration is an AI voice. Footage: real wildlife video by PRACTICE via Pixabay."
        problems = rules.check(post, message, {key}, P.beat_key, links, history, same_day)
        problems += [f"part {i}: start must be one of {clip['starts']}" for i, b in enumerate(beats, 1) if b["start"] not in clip["starts"]]
        if not problems:
            try:
                c = gemini.ask(fact_brief(post, clip, source), temperature=0)
                claims = c["claims"]
                if len(claims) < 3:
                    problems.append("fact check looked at too few claims")
                for x in claims:
                    if x["verdict"] != "true":
                        problems.append(f"not in the source: {x['claim']}")
                    elif not proved(x.get("quote"), source):
                        problems.append(f"could not prove from the source: {x['claim']}")
                problems += [f"not visible: {x}" for x in c.get("picture_problems", [])]
                problems += [f"tone: {x}" for x in c.get("tone_problems", [])]
                post["claims"] = claims
            except gemini.Unavailable as e:
                problems.append(f"fact check did not answer ({e})")
            except (KeyError, TypeError, AttributeError):
                problems.append("fact check answer had the wrong shape")
        if not problems:
            log.append(f"try {n}: passed every check")
            return post, log
        log.append(f"try {n}: refused. " + "; ".join(problems))
    return None, log


P_MOVES = ["in", "left", "out", "right", "in", "out"]


def main():
    want = int(sys.argv[1]) if len(sys.argv) > 1 else 2
    s, queue = P.load("backup/settings.json"), P.load("backup/make_queue.json")
    now = D.datetime.now(P.SAST)
    booked = P.booked_posts(queue)
    clips = P.load("backup/clips.json")["clips"]
    plan = P.fill(P.empty_slots(booked, now, s), P.library(), P.clip_dates(booked), booked, s)
    history, links = old_posts(), s["affiliate_links"]
    OUT.mkdir(exist_ok=True)
    print("# Backup writer: practice\n\n**Nothing was posted, booked or built.**\n")
    made, day_links = [], {}
    for at, key in [x for x in plan if x[1]][:want]:
        clip = clips[key]
        try:
            post, log = write(at, key, clip, wiki(clip["wiki"]), history, links, day_links.get(at.date(), []))
        except Exception as e:                       # a page that cannot be read means no post
            post, log = None, [f"stopped: {type(e).__name__} {e}"]
        print(f"## {at:%a %d %b %H:%M}: {clip['animal']} ({key})\n")
        print("\n".join("- " + x for x in log) + "\n")
        if not post:
            print("**Left out.** The time would stay empty.\n")
            continue
        made.append({"at": at.isoformat(), "clip": key, "post": post})
        history.append(post)
        day_links.setdefault(at.date(), []).append(post["first_comment"].split("Affiliate link: ")[1])
        print(f"**{post['title']}**\n")
        for b in post["beats"]:
            print(f"- [{b['text']}] {b['say']}" + (f"  (card: {b['card']['big']} / {b['card']['small']})" if b.get("card") else ""))
        print("\n> " + post["caption"].replace("\n", "\n> ") + "\n")
    (OUT / "practice.json").write_text(json.dumps(made, indent=1, ensure_ascii=False))
    print(f"\n**{len(made)} of {min(want, len(plan))} scripts passed.** Models used: {', '.join(gemini._works) or 'none'}")


if __name__ == "__main__":
    main()
