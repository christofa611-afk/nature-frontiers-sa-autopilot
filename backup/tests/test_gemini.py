import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import gemini as G


class Line(unittest.TestCase):
    def test_busy_model_goes_to_the_back_and_dead_one_is_dropped(self):
        def call(path, body=None, **k):
            name = path.split("/")[1].split(":")[0]
            if name == "busy":
                raise G.Unavailable("code 429 quota")
            if name == "gone":
                raise G.Unavailable("code 404")
            return {"candidates": [{"content": {"parts": [{"text": "{}"}]}}]}
        G._line[:] = []
        with mock.patch.object(G, "models", lambda: ["busy", "gone", "good"]), mock.patch.object(G, "call", call):
            self.assertEqual(G.ask("x"), {})
        self.assertEqual(G._line, ["good", "busy"])

    def test_all_busy_gives_no_answer(self):
        G._line[:] = ["a"]
        with mock.patch.object(G, "call", side_effect=G.Unavailable("code 429")), mock.patch.object(G.time, "sleep"):
            self.assertRaises(G.Unavailable, G.ask, "x")
        G._line[:] = []


if __name__ == "__main__":
    unittest.main()
