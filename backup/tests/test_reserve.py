import datetime as D
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import planner as P
import writer as W


class Reserve(unittest.TestCase):
    def test_every_script_passes_the_code_checks(self):
        clips, links = P.load("backup/clips.json")["clips"], P.load("backup/settings.json")["affiliate_links"]
        scripts = P.load("backup/reserve.json")["scripts"]
        at, done, bad = D.datetime(2027, 1, 20, 12, 10, tzinfo=P.SAST), [], []
        for name, script in scripts.items():
            key = name.split("#")[0]
            post, log = W.from_reserve(at, key, clips[key], [h for h in done if h["title"] != script["title"]], links, [])
            if post and post["title"] == script["title"]:
                done.append(post)
            else:
                bad.append((name, script["title"], log, post and post["title"]))
        self.assertEqual(bad, [])
        self.assertEqual(len({s["title"] for s in scripts.values()}), len(scripts))
        self.assertEqual(W.from_reserve(at, key, clips[key], done, links, []), (None, []))      # each only once


if __name__ == "__main__":
    unittest.main()
