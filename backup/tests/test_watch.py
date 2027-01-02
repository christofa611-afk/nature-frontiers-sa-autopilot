import datetime as D
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import health as H
import planner as P
import policy as L
import refresh_queue as Q
import rules as R
from test_backup import S

T = lambda x: D.datetime.fromisoformat(x).replace(tzinfo=P.SAST)
NOW = T("2027-01-20T06:30")


class Health(unittest.TestCase):
    def bad(self, **kw):
        base = dict(now=NOW, mode="live", paused="", expected=[T("2027-01-19T17:00")], live=[T("2027-01-19T17:02")],
                    waiting=[T(f"2027-01-{d}T{h}") for d in (21, 22) for h in ("12:10", "17:00", "21:50")], errors=[],
                    make_end=T("2027-03-16T17:00"), runs=["success"], last_commit=NOW, s=S)
        base.update(kw)
        return H.problems(**base)

    def test_all_well(self):
        self.assertEqual(self.bad(), [])

    def test_no_warning_about_empty_times_while_claude_works(self):
        self.assertEqual(self.bad(waiting=[], quiet=False), [])

    def test_each_problem_is_seen(self):
        for kw in (dict(live=[]), dict(errors=["token"]), dict(make_end=T("2027-01-25T17:00")), dict(paused="x"), dict(waiting=[]),
                   dict(runs=["failure"] * 3), dict(last_commit=T("2026-12-20T00:00"))):
            self.assertTrue(self.bad(**kw), kw)


class Policy(unittest.TestCase):
    def go(self, answer, text="old rule line that is long enough\nnew rule line that is long enough"):
        td = Path(tempfile.mkdtemp())
        (td / "pages").mkdir()
        (td / "pages/a.txt").write_text("old rule line that is long enough")
        (td / "extra.json").write_text('{"phrases": ["old phrase"], "history": []}')
        with mock.patch.multiple(L, PAGES={"a": "u"}, HOME=td / "pages", STATE=td / "s.json", EXTRA=td / "extra.json", PAUSED=td / "PAUSED",
                                 read=lambda u: text), mock.patch.object(P, "ROOT", td), mock.patch.object(sys, "argv", ["x"]), \
                mock.patch("builtins.print"), mock.patch.object(L.gemini, "ask", answer):
            L.main()
        return json.loads((td / "extra.json").read_text())["phrases"], (td / "PAUSED").exists(), (td / "pages/a.txt").read_text(), (td / "backup_out/tell.txt").read_text()

    def test_only_gets_stricter(self):
        ans = {"real_rule_change": True, "breaks_page": False, "summary": "x", "phrases": ["drop a heart", "x", "<b>"]}
        phrases, paused, _, tell = self.go(lambda *a, **k: ans)
        self.assertEqual(phrases, ["old phrase", "drop a heart"])
        self.assertFalse(paused)
        self.assertIn("drop a heart", tell)

    def test_pauses_when_the_page_would_break_a_rule(self):
        self.assertTrue(self.go(lambda *a, **k: {"real_rule_change": True, "breaks_page": True, "phrases": []})[1])

    def test_menu_changes_are_ignored(self):
        self.assertEqual(self.go(lambda *a, **k: {"real_rule_change": False, "breaks_page": False})[1:2] + self.go(lambda *a, **k: {"real_rule_change": False, "breaks_page": False})[3:], (False, ""))

    def test_a_change_that_could_not_be_read_is_seen_again(self):
        def busy(*a, **k):
            raise L.gemini.Unavailable("busy")
        self.assertEqual(self.go(busy)[2], "old rule line that is long enough")

    def test_unreadable_page_is_not_no_change(self):
        self.assertIn("could be read", self.go(None, text=None)[3])

    def test_new_phrases_block_posts(self):
        with mock.patch.object(R, "extra_banned", lambda: ["visited by more females"]):
            from test_backup import GOOD, NOTE
            out = R.check(GOOD, GOOD["caption"] + NOTE, P.library(), P.beat_key, S["affiliate_links"])
        self.assertTrue(any("now warns" in x for x in out))


class Refresh(unittest.TestCase):
    def page(self, total, recs):
        f = Path(tempfile.mkstemp()[1])
        f.write_text(json.dumps({"total": total, "records": recs}))
        return str(f)

    def test_private_row_is_never_copied_and_missing_pages_stop(self):
        recs = [{"key": "a", "data": {"post_type": "settings", "status": "SETTINGS", "message": "secret", "scheduled_unix": 1}},
                {"key": "b", "data": {"post_type": "reel", "status": "QUEUED", "title": "T", "message": "m", "media_url": "https://x/posts-1/R1.mp4", "scheduled_unix": 1800000000}}]
        out = Q.rows([self.page(2, recs)])
        self.assertEqual([r["title"] for r in out], ["T"])
        self.assertNotIn("secret", json.dumps(out))
        self.assertRaises(SystemExit, Q.rows, [self.page(3, recs)])


if __name__ == "__main__":
    unittest.main()
