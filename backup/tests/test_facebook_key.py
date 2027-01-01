import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import facebook_key as F

KEY = "EAAsecret"


def fake(me=F.PAGE, scopes=F.NEED, end=0, planned=None):
    def get(path, token, **q):
        if path == "me":
            return me if isinstance(me, dict) else {"id": me}
        if path == "debug_token":
            return {"data": {"scopes": list(scopes), "expires_at": end}}
        return planned or {"data": []}
    return get


class Key(unittest.TestCase):
    def run_it(self, key=KEY, **kw):
        ok, lines = F.check(key, get=fake(**kw), now=0)
        self.assertNotIn(KEY, " ".join(lines))
        return ok

    def test_good(self):
        self.assertTrue(self.run_it())

    def test_refused(self):
        self.assertFalse(self.run_it(key=""))
        self.assertFalse(self.run_it(me="999"))
        self.assertFalse(self.run_it(me={"error": {"code": 190}}))
        self.assertFalse(self.run_it(scopes=F.NEED[:3]))
        self.assertFalse(self.run_it(end=86400))
        self.assertFalse(self.run_it(planned={"error": {"code": 200}}))


if __name__ == "__main__":
    unittest.main()
