#!/usr/bin/env python3
"""For Claude: reads every reserve script against its Wikipedia page and lists the lines that page does not prove."""
import datetime as D
import sys

import gemini
import planner as P
import writer as W


def main():
    clips, s = P.load("backup/clips.json")["clips"], P.load("backup/settings.json")
    scripts = P.load("backup/reserve.json")["scripts"]
    for key in [k for k in scripts if not sys.argv[1:] or k.split(":")[1] in sys.argv[1:]]:
        clip = clips[key.split("#")[0]]
        post = W.assemble(scripts[key], W.pin_of(key.split("#")[0]), clip, D.datetime.now(P.SAST), s["affiliate_links"][0])
        try:
            c = gemini.ask(W.fact_brief(post, clip, W.wiki(clip["wiki"])), temperature=0)
            bad = [f"{x['verdict']}: {x['claim']}" for x in c["claims"] if x["verdict"] != "true"]
            bad += [f"picture: {x}" for x in c.get("picture_problems", [])] + [f"tone: {x}" for x in c.get("tone_problems", [])]
        except (gemini.Unavailable, KeyError, TypeError) as e:
            bad = [f"NOT CHECKED {type(e).__name__} {e}"]
        print(f"## {key} {post['title']}: " + ("all proved" if not bad else ""), *(f"- {b}" for b in bad), sep="\n", flush=True)


if __name__ == "__main__":
    main()
