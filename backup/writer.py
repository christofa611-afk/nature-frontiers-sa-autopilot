#!/usr/bin/env python3
"""Backup writer, practice mode. Writes scripts for empty times and checks them. Posts nothing.

It first collects facts whose exact words are on the animal's Wikipedia page, then writes only from
those, then repairs its own draft. A separate AI reading must copy the sentence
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


def facts_brief(clip, source, used):
    return f"""SOURCE about the {clip['animal']}:
<<<
{source}
>>>
A wildlife page has this footage: {clip['shows']}.
Choose ONE surprising idea from the SOURCE that suits this footage, is pleasant to hear, and is not about hunting by people,
disease, mating or captivity. Then list 6 to 8 facts that together explain that one idea.
Ideas already used, do not choose them again: {json.dumps(used)}
Return JSON: {{"idea": "one sentence", "facts": [{{"fact": "in very simple English, not stronger than the source",
"quote": "the exact words from the SOURCE that say so, copied character for character, 6 to 40 words"}}]}}"""


def brief(clip, idea, facts, draft=None, problems=()):
    fix = f"""
YOUR LAST DRAFT:
{json.dumps(draft, ensure_ascii=False)}
IT WAS REFUSED FOR THESE REASONS:
{json.dumps(list(problems), ensure_ascii=False)}
Repair only what is wrong. Cut a claim that could not be proved, or say it exactly as the fact says it. Keep what was good.
""" if problems else ""
    return f"""You write one short Facebook Reel for Nature Frontiers SA, a South African wildlife page.
Voice: a warm, calm safari guide talking to a friend. Very simple English. Specific, never hype.

THE VIDEO SHOWS ONLY THIS: {clip['shows']}
THE ONE IDEA: {idea}
THE ONLY FACTS YOU MAY USE (keep words like "may", "often", "some", "up to"):
{chr(10).join(f"{i}. {f['fact']}" for i, f in enumerate(facts, 1))}

Say nothing about the animal that is not in these facts or visible in the video. No reasons, purposes or feelings of your own.
Story: part 1 surprises, part 2 asks a question, the middle explains, the last part answers part 1.
{fix}
Return JSON:
{{"title": "4 to 9 words, no colon", "series": one of {json.dumps(SERIES)} (the key only),
 "music": one of ["tension","wonder","warm","playful","journey"],
 "parts": [EXACTLY 5 items: {{"say": "one full sentence", "text": "words on screen", "start": one of {clip['starts']}}}],
 "card": {{"part": 3 or 4, "big": "a number or word, at most 10 characters", "small": "at most 8 words"}},
 "caption": "...", "hashtags": ["two hashtags about the animal"], "comment": "..."}}

- Part 1 "say": 4 to 9 words. Parts 2 to 5: 7 to 13 words each. Count them.
- "text": 2 to 4 words, adding to the voice, not repeating it.
- "caption": the first line is a question people search for, then its answer. Then 2 or 3 short sentences from the facts.
  The last sentence is one honest question people would like to answer. 50 to 100 words, no hashtags.
- "comment": one sentence of 8 to 20 words that repeats one of the facts. No link.
- Never use: kill, blood, brutal, deadly, fatal, savage, epic, insane, unbelievable, today, tomorrow, this week.
- Never ask for likes, shares, tags, votes, comments or follows. Never say an animal is safe to touch or approach.
- No links, no emoji. Do not start with "Did you know", "Meet" or a greeting."""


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

Return JSON: {{"claims": [{{"claim": "...", "about": "animal" or "video", "verdict": "true" or "false" or "unsure",
"quote": "for an animal claim: the exact words from the SOURCE that prove it, copied character for character, at least 5 words"}}],
"picture_problems": [...], "tone_problems": [...]}}

- claims: EVERY factual claim in the title, voice, screen words, caption and comment. Questions, and hooks such as
  "look at this", are not claims. "about": "video" is only for what is seen in the footage; judge those by what the video shows.
- A claim stronger than the source ("always" where the source says "often"), or a reason the source does not give, is "false".
  If the source does not say it, "unsure".
- picture_problems: only lines that tell the viewer something is happening in this video when it is not. A general fact about
  the animal, told while other footage plays, is not a problem. An empty list if there is none.
- tone_problems: only cruel, graphic, clearly misleading, or unsafe advice about wild animals. An empty list if there is none."""


def assemble(d, pin, clip, at, link):
    """Gemini's answer -> a post in the shape the video builder reads."""
    card = d["card"]
    beats = [{"text": b["text"].strip(), "say": b["say"].strip(), **pin, "start": b["start"], "move": P_MOVES[i % len(P_MOVES)]}
             for i, b in enumerate(d["parts"])]
    beats[int(card["part"]) - 1]["card"] = {"big": str(card["big"]), "small": str(card["small"])}
    beats[-1]["loop"] = True
    series = d["series"] if d["series"] in SERIES else "BuiltToSurvive"
    tags = ["#" + re.sub(r"\W", "", h) for h in d["hashtags"][:3]]
    caption = re.sub(r"\s*#\w+", "", d["caption"]).strip()
    return {"code": "B1", "type": "reel", "slot": at.strftime("%H:%M"), "title": d["title"].strip(), "beats": beats,
            "music": d.get("music", "wonder"), "caption": caption + "\n\n" + " ".join(tags + ["#" + series]),
            "comment_sentence": d["comment"].strip(), "first_comment": f"{d['comment'].strip()} Affiliate link: {link}"}


def judge(post, clip, key, source, links, history, same_day):
    """-> list of problems. Empty means every check passed."""
    message = post["caption"] + "\n\nAI disclosure: the narration is an AI voice. Footage: real wildlife video by PRACTICE via Pixabay."
    problems = rules.check(post, message, {key}, P.beat_key, links, history, same_day)
    problems += [f"part {i}: start must be one of {clip['starts']}" for i, b in enumerate(post["beats"], 1) if b["start"] not in clip["starts"]]
    if problems:
        return problems
    try:
        c = gemini.ask(fact_brief(post, clip, source), temperature=0)
        if sum(x["about"] == "animal" for x in c["claims"]) < 3:
            problems.append("fact check looked at too few claims")
        for x in c["claims"]:
            if x["verdict"] != "true":
                problems.append(f"not in the source: {x['claim']}")
            elif x["about"] != "video" and not proved(x.get("quote"), source):
                problems.append(f"could not prove from the source: {x['claim']}")
        problems += [f"not visible: {x}" for x in c.get("picture_problems", [])]
        problems += [f"tone: {x}" for x in c.get("tone_problems", [])]
        post["claims"] = c["claims"]
    except gemini.Unavailable as e:
        problems.append(f"fact check did not answer ({e})")
    except (KeyError, TypeError, AttributeError):
        problems.append("fact check answer had the wrong shape")
    return problems


def write(at, key, clip, source, history, links, same_day):
    """-> (post or None, log). Up to TRIES attempts; anything doubtful is thrown away."""
    used = [h["title"] for h in history if P.same_animal(clip["animal"], h["title"] + " " + (h.get("caption") or "")[:200])]
    site, ident = key.split(":", 1)
    pin = {"drive_id": key} if site == "wm" else {f"{site}_id": int(ident)}
    link = next(l for l in links if l not in same_day)
    try:
        f = gemini.ask(facts_brief(clip, source, used), temperature=0.6)
        facts = [x for x in f["facts"] if proved(x.get("quote"), source)]
        idea = f["idea"]
    except (gemini.Unavailable, KeyError, TypeError, AttributeError) as e:
        return None, [f"no facts: {e}"]
    log = [f"idea: {idea}", f"{len(facts)} facts proved word for word from the source"]
    if len(facts) < 4:
        return None, log + ["too few proved facts"]
    draft, problems = None, []
    for n in range(1, TRIES + 1):
        try:
            d = gemini.ask(brief(clip, idea, facts, draft, problems), temperature=0.8 if n == 1 else 0.4)
            post = assemble(d, pin, clip, at, link)
        except gemini.Unavailable as e:
            log.append(f"try {n}: Gemini did not answer ({e})")
            continue
        except (KeyError, TypeError, ValueError, IndexError, AttributeError) as e:
            log.append(f"try {n}: answer had the wrong shape ({type(e).__name__})")
            continue
        draft, problems = d, judge(post, clip, key, source, links, history, same_day)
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
