import copy
import datetime as D
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import planner as P
import writer as W
from test_backup import GOOD, S

SOURCE = "Rams with good territories attract more females. Springbok live on open plains."
CLIP = {"animal": "springbok", "starts": [1, 2, 3, 4], "shows": "two rams pushing"}
ANSWER = {"title": GOOD["title"], "series": "Standoff", "music": "tension", "comment": "Springbok live on the dry open plains of southern Africa.",
          "caption": GOOD["caption"].replace(" #AnimalBehaviour", ""),
          "beats": [{k: b[k] for k in ("say", "text", "start", "card") if k in b} for b in GOOD["beats"]]}
CLAIM = {"claim": "x", "verdict": "true", "quote": "Rams with good territories attract more females"}
FACTS = {"claims": [CLAIM] * 3, "picture_problems": [], "tone_problems": []}


class Writer(unittest.TestCase):
    def run_it(self, answer=ANSWER, facts=FACTS):
        asks = lambda p, **k: copy.deepcopy(facts if "fact checker" in p else answer)
        with mock.patch.object(W.gemini, "ask", asks):
            return W.write(D.datetime(2027, 1, 20, 12, 10, tzinfo=P.SAST), "pixabay:81467", CLIP, SOURCE, [], S["affiliate_links"], [])[0]

    def test_good_script_passes(self):
        self.assertIsNotNone(self.run_it())

    def test_doubt_means_no_post(self):
        for change in ({"claims": [dict(CLAIM, verdict="unsure")] * 3}, {"claims": [dict(CLAIM, quote="a sentence that was made up")] * 3},
                       {"claims": []}, {"picture_problems": ["x"]}, {"tone_problems": ["x"]}):
            self.assertIsNone(self.run_it(facts=dict(FACTS, **change)), change)

    def test_bad_answers_mean_no_post(self):
        self.assertIsNone(self.run_it(answer={}))
        self.assertIsNone(self.run_it(answer=dict(ANSWER, title="The Deadly Ram")))
        late = copy.deepcopy(ANSWER)
        late["beats"][0]["start"] = 99
        self.assertIsNone(self.run_it(answer=late))

    def test_no_gemini_means_no_post(self):
        with mock.patch.object(W.gemini, "ask", side_effect=W.gemini.Unavailable("busy")):
            self.assertIsNone(W.write(D.datetime(2027, 1, 20, 12, 10, tzinfo=P.SAST), "pixabay:81467", CLIP, SOURCE, [], S["affiliate_links"], [])[0])


if __name__ == "__main__":
    unittest.main()
