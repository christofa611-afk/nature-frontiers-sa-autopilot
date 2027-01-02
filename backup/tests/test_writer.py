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
ANSWER = {"title": GOOD["title"], "series": "Standoff", "music": "tension", "field_note": "The horns stay locked while both rams push.", "comment": "Springbok live on the dry open plains of southern Africa.",
          "caption": GOOD["caption"].split("\n\n#")[0], "hashtags": ["#Springbok", "African Wildlife"],
          "parts": [{k: b[k] for k in ("say", "text", "start")} for b in GOOD["beats"]],
          "card": {"part": 3, "big": "GROUND", "small": "visited by more females"}}
QUOTE = "Rams with good territories attract more females"
IDEA = {"idea": "x", "facts": [{"fact": "x", "quote": QUOTE}] * 4}
CLAIM = {"claim": "x", "about": "animal", "verdict": "true", "quote": QUOTE}
FACTS = {"claims": [CLAIM] * 3, "picture_problems": [], "tone_problems": []}


GOOD_EDIT = {"refuse": [], "human": 8, "stop_scrolling": 7, "clear_story": 8}


class Writer(unittest.TestCase):
    def run_it(self, answer=ANSWER, facts=FACTS, idea=IDEA, editor=GOOD_EDIT):
        def ask(p, **k):
            return copy.deepcopy(editor if "editor-in-chief" in p else facts if "fact checker" in p else idea if p.startswith("SOURCE") else answer)
        with mock.patch.object(W.gemini, "ask", ask):
            return W.write(D.datetime(2027, 1, 20, 12, 10, tzinfo=P.SAST), "pixabay:81467", CLIP, SOURCE, [], S["affiliate_links"], [])[0]

    def test_good_script_passes(self):
        self.assertIsNotNone(self.run_it())

    def test_doubt_means_no_post(self):
        made_up = "a sentence that was simply made up"
        for change in ({"claims": [dict(CLAIM, verdict="unsure")] * 3}, {"claims": [dict(CLAIM, quote=made_up)] * 3},
                       {"claims": []}, {"claims": [dict(CLAIM, about="video")] * 3}, {"picture_problems": ["x"]}, {"tone_problems": ["x"]}):
            self.assertIsNone(self.run_it(facts=dict(FACTS, **change)), change)
        self.assertIsNone(self.run_it(idea={"idea": "x", "facts": [{"fact": "x", "quote": made_up}] * 8}))

    def test_joined_quotes_must_all_be_real(self):
        self.assertTrue(W.proved("Rams with good territories ... Springbok live on open plains", SOURCE))
        self.assertFalse(W.proved("Rams with good territories ... and they never sleep at night", SOURCE))
        self.assertFalse(W.proved("Rams ... open plains", SOURCE))

    def test_bad_answers_mean_no_post(self):
        self.assertIsNone(self.run_it(answer={}))
        self.assertIsNone(self.run_it(answer=dict(ANSWER, title="The Deadly Ram")))
        late = copy.deepcopy(ANSWER)
        late["parts"][0]["start"] = 99
        self.assertIsNone(self.run_it(answer=late))

    def test_editor_can_refuse(self):
        for change in ({"refuse": ["part 1 is about a male, the video shows a mother"]}, {"human": 5}, {"clear_story": 4}, {"stop_scrolling": None}):
            self.assertIsNone(self.run_it(editor=dict(GOOD_EDIT, **change)), change)

    def test_bad_card_is_left_off(self):
        cards = lambda post: [b["card"] for b in post["beats"] if "card" in b]
        self.assertEqual(len(cards(self.run_it())), 1)
        for big, small in (("GROUND", "holds each patch of ground"), ("14 KG", "a ram with good"), ("RAM", "a ram with good ground"), ("FEMALES", "a ram with good ground is visited by")):
            self.assertEqual(cards(self.run_it(answer=dict(ANSWER, card={"part": 3, "big": big, "small": small}))), [], big)

    def test_human_touch(self):
        post = self.run_it()
        self.assertIn("Field note: The horns stay locked", post["caption"])
        self.assertIsNone(self.run_it(answer=dict(ANSWER, title="A Majestic Ram At Work")))
        self.assertIsNone(self.run_it(answer=dict(ANSWER, field_note="I saw this ram near my car last year.", title="What I Saw Near The Road")))
        self.assertIsNone(self.run_it(answer=dict(ANSWER, field_note="Horns.")))

    def test_local_line_only_once(self):
        new = W.add_local_line("Text.\n\n#Hippo", "hippo", [])
        self.assertIn("seekoei", new)
        self.assertTrue(new.endswith("#Hippo"))
        self.assertEqual(W.add_local_line("Text.\n\n#Hippo", "hippo", [{"caption": new}]), "Text.\n\n#Hippo")
        self.assertEqual(W.add_local_line("Text.\n\n#X", "bighorn sheep", []), "Text.\n\n#X")

    def test_classroom_words_mean_no_post(self):
        self.assertIsNone(self.run_it(answer=dict(ANSWER, title="The Only Member Of Its Genus")))

    def test_no_gemini_means_no_post(self):
        with mock.patch.object(W.gemini, "ask", side_effect=W.gemini.Unavailable("busy")):
            self.assertIsNone(W.write(D.datetime(2027, 1, 20, 12, 10, tzinfo=P.SAST), "pixabay:81467", CLIP, SOURCE, [], S["affiliate_links"], [])[0])


if __name__ == "__main__":
    unittest.main()
