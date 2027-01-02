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
TRIES = 6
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
    """Every copied piece must really be on the page. Pieces may be joined with "..."; each needs 4 words, 5 in all."""
    pieces = [plain(q) for q in re.split(r"\.\.\.|\u2026|\[\.*\]", quote or "")]
    pieces = [q for q in pieces if q]
    page = plain(source)
    return bool(pieces) and sum(len(q.split()) for q in pieces) >= 5 and all(len(q.split()) >= 4 and q in page for q in pieces)


def old_posts():
    """Every real script so far (2099 files are only tests)."""
    posts = []
    for folder in ("plans", "plans_wm"):
        for f in sorted((P.ROOT / folder).glob("*.json")):
            if not f.stem.startswith("2099"):
                posts += [p for p in json.loads(f.read_text())["posts"] if p.get("type") == "reel"]
    made = P.ROOT / "backup/made.json"               # reserve scripts that Claude booked in Make
    return posts + ([r["post"] for r in json.loads(made.read_text())] if made.exists() else [])


def facts_brief(clip, source, used):
    return f"""SOURCE about the {clip['animal']}:
<<<
{source}
>>>
A wildlife page has this footage: {clip['shows']}.
Choose ONE surprising idea from the SOURCE that suits this footage, would make a friend say "really?", and is not about hunting by people,
disease, mating, blood, wounds or captivity. Also nothing about scientific names, classification, relatives, fossils or DNA: choose something
the animal DOES, or what a visible part of its body can do. Plain size or colour is not surprising unless it solves a puzzle. Then list 6 to 8 facts that together explain that one idea.
If the footage description says the animals are far away or small in the picture, choose what the group does or where it lives, never a small body part.
The facts must fit the animal that is shown: if it is a mother, a female or a young one, never choose a story about males, and the other way round.
The idea must be about what people can SEE in this footage: this animal's visible body, or what it is doing there. Leave out every
fact about a body part that the footage description does not name, or that may be missing or hidden (a seasonal growth, the underside of
a foot, the inside of the body), and about a scene that is not shown (if it only eats or stands, nothing about fights, chases, charges, hunts, births or journeys).
Ideas already used, do not choose them again: {json.dumps(used)}
Return JSON: {{"idea": "one sentence", "facts": [{{"fact": "in very simple English, not stronger than the source",
"quote": "the exact words from the SOURCE that say so, copied character for character, 6 to 40 words"}}]}}"""


GOOD_OPENINGS = [
    "This giant lives in water, but cannot really swim. | TOO HEAVY TO FLOAT",
    "There is not one bone inside this trunk. | NOT ONE BONE",
    "This hunter may rest twenty hours a day. | DO NOT CALL HER LAZY",
    "This fight could be very good news for lions. | WHO IS ON GUARD?",
    "Even a lion has to respect these back legs. | WATCH THE KICK",
    "The brain is up there. The heart is not. | A LONG WAY UP"]


def openings_brief(clip, idea, facts):
    return f"""Write the opening of a wildlife Reel. Most people scroll away in 2 seconds; this line must stop them.
THE VIDEO SHOWS: {clip['shows']}
IDEA: {idea}
FACTS:
{chr(10).join(f"{i}. {f['fact']}" for i, f in enumerate(facts, 1))}

Openings that worked on this page (voice | words on screen). Learn the style, never copy them:
{chr(10).join(GOOD_OPENINGS)}

Write 5 openings, each of a different kind: a contradiction, a surprising number, a belief that is wrong, and at least two
real questions that begin with Why, How, Can or Do and that the facts answer. (On this page question openings get far more views.) Each must be fully true from the facts, and the Reel must be able to explain it.
Where a fact says "can", "may", "some", "often" or "up to", the opening must say it too.
"say": 5 to 9 words, about what this animal does or has. Never "Look at", "Did you know", "Meet", "Imagine".
"text": 2 to 4 words that add a second thought.
Then be a hard judge: which ONE would make a stranger stop, and is still strictly true?
Return JSON: {{"openings": [{{"say": "...", "text": "...", "fact": number of the fact that proves it, "stop_power": 1 to 10}}], "best": index from 0}}"""


def openings(clip, idea, facts):
    """Openings that keep the rules, strongest first."""
    good = []
    try:
        d = gemini.ask(openings_brief(clip, idea, facts), temperature=1.0)
        order = sorted(range(len(d["openings"])), key=lambda i: (i != d["best"], -d["openings"][i]["stop_power"]))
        for o in (d["openings"][i] for i in order):
            words = o["say"] + " " + o["text"]
            if 4 <= rules.words(o["say"]) <= 9 and 2 <= rules.words(o["text"]) <= 4 and not re.search(
                    "|".join((rules.BANNED, rules.BAIT, rules.DATED, rules.DANGER)), words, re.I) \
                    and not re.search(rules.NO_START + r"|^look at", o["say"], re.I):
                good.append({"say": o["say"].strip(), "text": o["text"].strip()})
    except (gemini.Unavailable, KeyError, TypeError, AttributeError, IndexError):
        pass
    return good


SHAPES = [
    "part 1 surprises, part 2 asks what everybody now wonders, parts 3 and 4 explain step by step, part 5 pays off part 1",
    "part 1 is what most people would think or ask, part 2 gently turns it around, parts 3 and 4 show why, part 5 is a last small surprise",
    "part 1 points at one small detail in the picture, parts 2 and 3 tell what it is for, part 4 opens a second question, part 5 answers it",
    "part 1 is a puzzle, part 2 gives the first clue, part 3 the second clue, part 4 the answer, part 5 what it means for the animal's day",
    "part 1 puts the viewer in the animal's place, parts 2 and 3 tell what it must manage, part 4 tells how, part 5 the fact people will retell"]
WORN = r"\b(majestic\w*|fascinating|incredibl[ey]|truly|nature's|marvel\w*|remarkabl[ey]|masterpiece|testament|delve\w*|showcas\w*|stunning|breathtaking)\b"


def brief(clip, idea, facts, first=None, draft=None, problems=(), shape=SHAPES[0]):
    fix = f"""
YOUR LAST DRAFT:
{json.dumps(draft, ensure_ascii=False)}
IT WAS REFUSED FOR THESE REASONS:
{json.dumps(list(problems), ensure_ascii=False)}
Repair only what is wrong. Cut a claim that could not be proved, or say it exactly as the fact says it. Keep what was good.
""" if problems else ""
    return f"""You write one short Facebook Reel for Nature Frontiers SA, a South African wildlife page.
HUMAN TOUCH: it must sound like one warm, calm safari guide talking to one friend on the seat next to them, never like an article.
Use short words, "it's", "doesn't", "you". Mix short and longer sentences. In one part, point at a small thing that can really be seen
in this video ("See how..."). Be a little curious or gently funny where it is true. Never say "I", "we saw" or that the speaker was there.
Never use worn-out words such as majestic, fascinating, incredible, truly, nature's, marvel, remarkable, masterpiece, testament.

THE VIDEO SHOWS ONLY THIS: {clip['shows']}
THE ONE IDEA: {idea}
THE ONLY FACTS YOU MAY USE (keep words like "may", "often", "some", "up to"):
{chr(10).join(f"{i}. {f['fact']}" for i, f in enumerate(facts, 1))}

Good writing here is plain and close to the facts. Say nothing about the animal that is not in these facts or visible in the video. No reasons, purposes or feelings of your own.
Story shape for this Reel: {shape}
Each part must make the next one needed. Never say the same thing twice.
{"Part 1 is fixed. Use exactly: " + json.dumps(first) if first else ""}
{fix}
Return JSON:
{{"title": "4 to 9 words, no colon", "series": one of {json.dumps(SERIES)} (the key only),
 "music": one of ["tension","wonder","warm","playful","journey"],
 "parts": [EXACTLY 5 items: {{"say": "one full sentence", "text": "words on screen", "start": one of {clip['starts']}}}],
 "card": {{"part": 3 or 4, "big": "a number or word, at most 10 characters", "small": "at most 8 words"}},
 "caption": "...", "field_note": "...", "hashtags": ["two hashtags about the animal"], "comment": "..."}}

- The card repeats the voice of that same part, never another fact: "big" is the strongest word or number the voice says there,
  "small" is 3 to 8 words the voice says there. Use no word on the card that the voice does not say in that part.
  A number goes in figures with its unit ("14 KG"), and the small words say what it measures, without the number.
- Part 5 must bring a new fact or answer. It never says part 1 or part 4 again in other words.
- Part 1 "say": 4 to 9 words. Parts 2 to 5: 7 to 13 words each. Count them.
- Words and picture must match. Never describe an action scene that the video does not show, not even as a general fact.
- "text": 2 to 4 words about the same thing the voice says in that part, adding a second thought, not repeating it.
- "caption": the first line is a question people search for, then its answer. Then 2 or 3 short sentences from the facts.
  The last sentence is one easy question about the viewer's own experience or opinion, such as "Have you ever heard one?".
  50 to 100 words, no hashtags. Do not sum up the idea in big words ("a rich variety of"); say the plain facts.
- "field_note": one sentence of 6 to 16 words about one small thing that is really visible in this video and easy to miss.
- "comment": one sentence of 8 to 20 words that repeats one of the facts. No link.
- Never use: kill, blood, brutal, deadly, fatal, savage, epic, insane, unbelievable, today, tomorrow, this week.
- Never ask for likes, shares, tags, votes, comments or follows. Never say an animal is safe to touch or approach.
- No links, no emoji. Do not start with "Did you know", "Meet" or a greeting."""


def fact_brief(post, clip, source):
    lines = [f"part {i}: {b['say']}" + (f" [CARD: {b['card']['big']} / {b['card']['small']}]" if b.get("card") else "")
             for i, b in enumerate(post["beats"], 1)]
    return f"""You are a strict fact checker for a wildlife page. Trust nothing.

SOURCE:
<<<
{source}
>>>
THE VIDEO SHOWS ONLY: {clip['shows']}

TEXT TO CHECK:
{json.dumps({"title": post["title"], "voice": lines, "screen": [b["text"] for b in post["beats"]], "caption": post["caption"], "field_note": post.get("field_note", ""), "comment": post["comment_sentence"]}, ensure_ascii=False)}

Return JSON: {{"claims": [{{"claim": "...", "about": "animal" or "video", "verdict": "true" or "false" or "unsure",
"quote": "for an animal claim: the exact words from the SOURCE that prove it, copied character for character, at least 5 words.
If a claim joins two facts, join the two copied pieces with ' ... '"}}],
"picture_problems": [...], "tone_problems": [...]}}

- claims: EVERY factual claim in the title, voice, screen words, caption and comment. Questions, and hooks such as
  "look at this", are not claims. "about": "video" is only for what is seen in the footage; judge those by what the video shows.
- A claim stronger than the source ("always" where the source says "often", or "weighs" where the source says "can weigh"), or a reason the source does not give, is "false".
  If the source does not say it, "unsure".
- picture_problems: lines that tell the viewer something is happening in this video when it is not, and lines that describe an
  action scene (a fight, a charge, a chase, a birth, a journey) that the video does not show, because people would expect to see it.
  A fact about the animal's body, senses, food or habits is not a problem. An empty list if there is none.
- picture_problems also gets the card, if the card tells another fact than the voice of the same part: "card does not match part N".
- tone_problems: only cruel, graphic, clearly misleading, or unsafe advice about wild animals. An empty list if there is none."""


def good_card(beat):
    """A card that says another thing than the voice, or the same word twice, is left off. Not every Reel needs one."""
    big, small = plain(str(beat["card"]["big"])).split(), plain(str(beat["card"]["small"])).split()
    return bool(big and small) and len(str(beat["card"]["big"])) <= 10 and not card_strays(beat) \
        and small[-1] not in SMALL and not rules.card_numbers_missing(beat) and not (set(big) & set(small)) - SMALL


def assemble(d, pin, clip, at, link):
    """Gemini's answer -> a post in the shape the video builder reads."""
    card = d.get("card") or {"part": 3, "big": "", "small": ""}
    beats = [{"text": b["text"].strip(), "say": b["say"].strip(), **pin, "start": b["start"], "move": P_MOVES[i % len(P_MOVES)]}
             for i, b in enumerate(d["parts"])]
    beats[int(card["part"]) - 1]["card"] = {"big": str(card["big"]), "small": str(card["small"])}
    if not card["big"] or not good_card(beats[int(card["part"]) - 1]):
        del beats[int(card["part"]) - 1]["card"]
    beats[-1]["loop"] = True
    series = d["series"] if d["series"] in SERIES else "BuiltToSurvive"
    tags = ["#" + re.sub(r"\W", "", h) for h in d["hashtags"][:3]]
    caption = re.sub(r"\s*#\w+", "", d["caption"]).strip()
    note = re.sub(r"^field note:?\s*", "", str(d["field_note"]).strip(), flags=re.I)
    return {"code": "B1", "type": "reel", "slot": at.strftime("%H:%M"), "title": d["title"].strip(), "beats": beats,
            "music": d.get("music", "wonder"), "field_note": note, "caption": f"{caption}\n\nField note: {note}\n\n" + " ".join(tags + ["#" + series]),
            "comment_sentence": d["comment"].strip(), "first_comment": f"{d['comment'].strip()} Affiliate link: {link}"}


SMALL = set("a an the of in on at to by for and or its it is are be this that they them their his her with from as up".split())


UNITS = {"kg": "kilogram", "km": "kilometre", "m": "metre", "cm": "centimetre", "kph": "kilometre"}


def card_strays(beat):
    """Words on the card that the voice does not say in the same part (plain code, so the AI cannot be wrong about it)."""
    said = plain(beat["say"]).split()
    card = plain(f"{beat['card']['big']} {beat['card']['small']}").split()
    said += [u for u, full in UNITS.items() if any(v.startswith((full, full.replace("metre", "meter"))) for v in said)]
    return [w for w in card if w not in SMALL and not w.isdigit() and not any(w == v or (len(w) > 3 and w.rstrip("s") == v.rstrip("s")) for v in said)]


CLASSROOM = r"\b(genus|genera|taxonom\w*|molecular|sister group|dna|phylogen\w*|subspecies|clade|biological family|monotypic)\b"


def editor_brief(post, clip, facts):
    parts = [f"{i}. voice: {b['say']} | screen: {b['text']}" + (f" | card: {b['card']['big']} / {b['card']['small']}" if b.get("card") else "")
             for i, b in enumerate(post["beats"], 1)]
    return f"""You are the editor-in-chief of a wildlife page, known for refusing work. You did not write this Reel. Read it as a stranger who scrolls by.

THE VIDEO SHOWS: {clip['shows']}
PROVED FACTS: {json.dumps(facts, ensure_ascii=False)}
REEL:
{chr(10).join(parts)}
CAPTION: {post['caption']}

Refuse it for any of these, and name the line:
- the story is about another animal than the one in the video: a male when a mother is shown, adults when a young one is shown, another species,
  or words like "this", "he" or "she" that point at the wrong one
- a line that says more than the proved facts, even one small made-up word such as "loud", "always" or "loves"
- a line that does not follow from the one before, a question that is never answered, an idea told twice, or a sentence or card that stops halfway
- a line no person would say out loud to a friend, or that sounds like a school book or an advert
- the caption does not give a clear answer to its own first question
Return JSON: {{"refuse": ["the line, and what to change", ...] (empty if there is nothing), "human": 1 to 10 (10 = a warm person talking),
"stop_scrolling": 1 to 10, "clear_story": 1 to 10}}"""


def edit(post, clip, facts):
    """A last strict reading. -> list of problems."""
    try:
        d = gemini.ask(editor_brief(post, clip, [f["fact"] for f in facts]), temperature=0)
        bad = [f"editor: {x}" for x in d["refuse"]]
        for k, need in (("human", 7), ("stop_scrolling", 6), ("clear_story", 7)):
            if d[k] < need:
                bad.append(f"editor gives {k} {d[k]} of 10, needs {need}. Make it better")
        return bad
    except gemini.Unavailable as e:
        return [f"the editor did not answer ({e})"]
    except (KeyError, TypeError, AttributeError):
        return ["the editor's answer had the wrong shape"]


def add_local_line(caption, animal, history):
    """A true South African line, written by hand, if the last 90 posts do not have it yet."""
    names = P.load("backup/local_names.json")
    line = next((v for k, v in names.items() if k != "_about" and k in animal.lower()), None)
    if not line or "sea lion" in animal.lower() or any(line in (h.get("caption") or "") for h in history[-90:]):
        return caption
    body, tags = caption.rsplit("\n\n", 1)
    return f"{body}\n\n{line}\n\n{tags}"


def code_problems(post, clip, key, links, history, same_day):
    """The checks that need no AI."""
    message = post["caption"] + "\n\nAI disclosure: the narration is an AI voice. Footage: real wildlife video by PRACTICE via Pixabay."
    problems = rules.check(post, message, {key}, P.beat_key, links, history, same_day)
    problems += [f"part {i}: start must be one of {clip['starts']}" for i, b in enumerate(post["beats"], 1) if b["start"] not in clip["starts"]]
    for i, b in enumerate(post["beats"], 1):
        if b.get("card") and card_strays(b):
            problems.append(f"part {i}: the card says {', '.join(card_strays(b))}, but the voice of part {i} is '{b['say']}'. Use only its words on the card")
        if b.get("card") and set(plain(str(b["card"]["big"])).split()) & set(plain(str(b["card"]["small"])).split()) - SMALL:
            problems.append(f"part {i}: the small words on the card repeat the big one. If it is a number, write it in figures with its unit, such as 14 KG")
    if not 5 <= rules.words(post.get("field_note")) <= 18:
        problems.append("field_note must be one sentence of 6 to 16 words")
    human = " ".join([post["title"], post["caption"], rules.script(post)])
    m = re.search(WORN, human, re.I)
    if m:
        problems.append(f"worn-out word: '{m[0]}'. Say it plainly")
    if re.search(r"\b(I|I'm|I've|we (saw|filmed|watched|found))\b", human):
        problems.append("the speaker must not pretend to have been there")
    m = re.search(CLASSROOM, " ".join([post["title"], post["caption"], rules.script(post), *(b["text"] for b in post["beats"])]), re.I)
    if m:
        problems.append(f"sounds like a classroom: '{m[0]}'. Tell what the animal does instead")
    return problems


def judge(post, clip, key, source, links, history, same_day):
    """-> list of problems. Empty means every check passed."""
    problems = code_problems(post, clip, key, links, history, same_day)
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
        problems += [f"not visible: {x}" for x in c.get("picture_problems", [])
                     if not re.fullmatch(r"card does not match part \d\.?", str(x).strip())]   # proved above by code
        problems += [f"tone: {x}" for x in c.get("tone_problems", [])]
        post["claims"] = c["claims"]
    except gemini.Unavailable as e:
        problems.append(f"fact check did not answer ({e})")
    except (KeyError, TypeError, AttributeError):
        problems.append("fact check answer had the wrong shape")
    return problems


def pin_of(key):
    site, ident = key.split(":", 1)
    return {"drive_id": key} if site == "wm" else {f"{site}_id": int(ident)}


def reserve():
    """clip -> its finished scripts. "clip#2" in reserve.json is a second script for the same clip."""
    out = {}
    for k, d in P.load("backup/reserve.json")["scripts"].items():
        out.setdefault(k.split("#")[0], []).append(d)
    return out


def from_reserve(at, key, clip, history, links, same_day):
    """-> (post or None, log). A finished script by Claude for this very clip, if it has not been used yet."""
    titles = {h.get("title") for h in history}
    d = next((d for d in reserve().get(key, []) if d["title"] not in titles), None)
    if not d:
        return None, []
    post = assemble(d, pin_of(key), clip, at, next(l for l in links if l not in same_day))
    post["reserve"] = True
    problems = code_problems(post, clip, key, links, history, same_day)
    if problems:
        return None, ["reserve script refused: " + "; ".join(problems)]
    post["caption"] = add_local_line(post["caption"], clip["animal"], history)
    return post, ["reserve script written by Claude"]


def write(at, key, clip, source, history, links, same_day):
    """-> (post or None, log). Up to TRIES attempts; anything doubtful is thrown away."""
    used = [h["title"] for h in history if P.same_animal(clip["animal"], h["title"] + " " + (h.get("caption") or "")[:200])]
    pin = pin_of(key)
    link = next(l for l in links if l not in same_day)
    try:
        for _ in range(2):
            f = gemini.ask(facts_brief(clip, source, used), temperature=0.6)
            facts = [x for x in f["facts"] if proved(x.get("quote"), source)]
            idea = f["idea"]
            if len(facts) >= 4:
                break
    except (gemini.Unavailable, KeyError, TypeError, AttributeError) as e:
        return None, [f"no facts: {e}"]
    log = [f"idea: {idea}", f"{len(facts)} facts proved word for word from the source"]
    if len(facts) < 4:
        return None, log + ["too few proved facts"]
    starts = openings(clip, idea, facts)
    log.append("openings, strongest first: " + (" / ".join(o["say"] for o in starts) or "left to the writer"))
    draft, problems = None, []
    shape = SHAPES[len(history) % len(SHAPES)]       # the next Reel is told in another way
    for n in range(1, TRIES + 1):
        try:
            d = gemini.ask(brief(clip, idea, facts, starts[0] if starts else None, draft, problems, shape), temperature=0.8 if n == 1 else 0.4)
            post = assemble(d, pin, clip, at, link)
        except gemini.Unavailable as e:
            log.append(f"try {n}: Gemini did not answer ({e})")
            continue
        except (KeyError, TypeError, ValueError, IndexError, AttributeError) as e:
            log.append(f"try {n}: answer had the wrong shape ({type(e).__name__})")
            continue
        draft, problems = d, judge(post, clip, key, source, links, history, same_day)
        problems = problems or edit(post, clip, facts)
        if not problems:
            log.append(f"try {n}: passed every check")
            post["caption"] = add_local_line(post["caption"], clip["animal"], history)
            return post, log
        log.append(f"try {n}: refused. " + "; ".join(problems))
        if starts and any(plain(starts[0][k]) in plain(p) or "opening line" in p or "first " in p for p in problems for k in ("say", "text")):
            starts.pop(0)                            # that opening could not be proved: take the next one
    return None, log


P_MOVES = ["in", "left", "out", "right", "in", "out"]


def choices(at, clips, dates, booked, s, want=3):
    """Up to `want` clips that may be used at this time, best first."""
    left, out = dict(clips), []
    while left and len(out) < want:
        key = P.fill([at], left, dates, booked, s)[0][1]
        if not key:
            break
        out.append(key)
        animal = left.pop(key)
        for k in [k for k, a in left.items() if a == animal]:      # the next try is another animal
            left.pop(k)
    return out


def show(post):
    out = [f"**{post['title']}**\n"]
    out += [f"- [{b['text']}] {b['say']}" + (f"  (card: {b['card']['big']} / {b['card']['small']})" if b.get("card") else "") for b in post["beats"]]
    return "\n".join(out) + "\n\n> " + post["caption"].replace("\n", "\n> ") + "\n"


def main():
    want = int(sys.argv[1]) if len(sys.argv) > 1 else 2
    s, queue = P.load("backup/settings.json"), P.load("backup/make_queue.json")
    now = D.datetime.now(P.SAST)
    booked = P.booked_posts(queue) + P.backup_posts()
    clips = P.load("backup/clips.json")["clips"]
    plan = [x for x in P.fill(P.empty_slots(booked, now, s), P.library(), P.clip_dates(booked), booked, s) if x[1]][:want]
    history, links = old_posts(), s["affiliate_links"]
    OUT.mkdir(exist_ok=True)
    print("# Backup writer: practice\n\n**Nothing was posted, booked or built.**\n")
    made = []
    for at, key in plan:
        post, log = attempt(at, key, clips[key], history, links, [])
        print(f"## {at:%a %d %b %H:%M}: {clips[key]['animal']} ({key})\n\n" + "\n".join("- " + x for x in log) + "\n")
        print(show(post) if post else "**Left out.**\n")
        if post:
            made.append({"at": at.isoformat(), "clip": key, "post": post})
            history.append(post)
    (OUT / "practice.json").write_text(json.dumps(made, indent=1, ensure_ascii=False))
    print(f"\n**{len(made)} of {len(plan)} scripts passed.** Models used: {', '.join(gemini._works) or 'none'}")


def attempt(at, key, clip, history, links, same_day):
    try:
        return write(at, key, clip, wiki(clip["wiki"]), history, links, same_day)
    except Exception as e:                           # a page that cannot be read means no post
        return None, [f"stopped: {type(e).__name__} {e}"]


if __name__ == "__main__":
    main()
