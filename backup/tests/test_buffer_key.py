import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import buffer_key as B

KEY = "secretkey"


def fake(channel=B.CHANNEL, waiting=2, fail=None):
    def ask(q, key):
        part = next(p for p in ("account", "channels", "posts") if "{ " + p in q)
        if part == fail:
            return None, "code 401"
        return {"account": {"account": {"organizations": [{"id": "o1"}]}},
                "channels": {"channels": [{"id": channel, "name": "NF", "service": "facebook"}]},
                "posts": {"posts": {"edges": [{}] * waiting}}}[part], None
    return ask


class Key(unittest.TestCase):
    def test_good(self):
        ok, lines = B.check(KEY, fake())
        self.assertTrue(ok)
        self.assertIn("Room for 8 more", lines[-1])

    def test_refused(self):
        self.assertFalse(B.check("")[0])
        self.assertFalse(B.check(KEY, fake(channel="other"))[0])
        for part in ("account", "channels", "posts"):
            ok, lines = B.check(KEY, fake(fail=part))
            self.assertFalse(ok)
            self.assertNotIn(KEY, " ".join(lines))

    def test_it_can_only_read(self):
        self.assertNotIn("mutation", Path(B.__file__).read_text())


if __name__ == "__main__":
    unittest.main()
