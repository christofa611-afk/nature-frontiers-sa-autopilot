import sys
from pathlib import Path
import unittest
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import writer as W


class CardWords(unittest.TestCase):
    def test_same_words(self):
        self.assertEqual(W.card_strays({"say": "Its long legs can cover five metres in one stride.",
                                        "card": {"big": "5 METRES", "small": "in one stride"}}), [])

    def test_short_units(self):
        beat = {"say": "These large horns can weigh up to fourteen kilograms.", "card": {"big": "14 KG", "small": "these large horns can weigh"}}
        self.assertEqual(W.card_strays(beat), [])
        self.assertEqual(W.card_strays(dict(beat, card={"big": "14 KM", "small": "these large horns"})), ["km"])

    def test_other_fact(self):
        self.assertEqual(W.card_strays({"say": "The horn sits near the tip of the bill.",
                                        "card": {"big": "BOTH", "small": "males grow a horn"}}), ["both", "males", "grow"])
