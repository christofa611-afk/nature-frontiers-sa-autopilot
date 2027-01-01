import copy
import datetime as D
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import build
import buffer_post as B
import planner as P
import run
import writer as W
from test_backup import GOOD, S

AT = D.datetime(2027, 1, 20, 12, 10, tzinfo=P.SAST)


class Buffer(unittest.TestCase):
    def save(self, status, draft):
        calls = []

        def ask(q, v=None):
            calls.append((q, v))
            return {"createPost": {"post": {"id": "1", "status": status}}, "deletePost": {}}
        with mock.patch.object(B, "ask", ask):
            try:
                return B.create("t", "https://x/v.mp4", AT, draft), calls
            except B.Problem:
                return None, calls

    def test_draft_is_a_draft(self):
        pid, calls = self.save("draft", True)
        self.assertEqual(pid, "1")
        sent = calls[0][1]["i"]
        self.assertTrue(sent["saveToDraft"])
        self.assertEqual(sent["channelId"], B.CHANNEL)
        self.assertEqual(sent["dueAt"], "2027-01-20T10:10:00Z")

    def test_wrong_status_is_removed(self):
        pid, calls = self.save("scheduled", True)
        self.assertIsNone(pid)
        self.assertIn("deletePost", calls[-1][0])

    def test_no_key_stops(self):
        with mock.patch.dict(B.os.environ, {"BUFFER_API_KEY": ""}):
            self.assertRaises(B.Problem, B.ask, "x")


class Look(unittest.TestCase):
    shots = [(t, Path(__file__)) for t in (0, 1, 2, 3, 5, 7, 9, 11)]

    def look(self, **kw):
        ans = {"frames": [{"second": t, "animal_visible": True, "right_animal": True, "face_under_bar": False} for t, _ in self.shots], "opening_clear": True, "problems": []}
        ans.update(kw)
        with mock.patch.object(build.gemini, "ask", lambda *a, **k: ans):
            return build.look(GOOD, {"animal": "springbok", "shows": "x"}, self.shots)

    def test_look(self):
        self.assertEqual(self.look(), [])
        self.assertTrue(self.look(opening_clear=False))
        self.assertTrue(self.look(problems=["logo"]))
        self.assertTrue(self.look(frames=[]))
        ok = {"animal_visible": True, "right_animal": True}
        self.assertTrue(self.look(frames=[dict(ok, second=t, face_under_bar=t == 1) for t, _ in self.shots]))
        self.assertTrue(self.look(frames=[{"second": 0, "animal_visible": True, "right_animal": False, "face_under_bar": False}] * 8))
        self.assertTrue(self.look(frames=[{"second": 0, "animal_visible": False, "right_animal": False, "face_under_bar": False}] * 8))


class Words(unittest.TestCase):
    def test_low_words_and_long_card_words(self):
        try:
            from PIL import Image
            sys.path.insert(0, str(P.ROOT))
            import builder
        except ImportError:
            self.skipTest("Pillow is not installed here")
        td = Path(tempfile.mkdtemp())
        restore = build.place_words(builder, {"beats": [{}, {"card": {"big": "x"}}]}, True)
        builder.caption_png("TWO LINES OF WORDS HERE", td / "B1_0.png")
        builder.caption_png("TWO LINES OF WORDS HERE", td / "B1_1.png")
        builder.card_png({"big": "REVERSIBLE", "small": "toes"}, td / "c.png")
        restore()
        top, bottom = (lambda b: (b[1] / 1920, b[3] / 1920))(Image.open(td / "B1_0.png").getbbox())
        self.assertTrue(0.58 < top < bottom < 0.73, (top, bottom))
        self.assertLess(Image.open(td / "B1_1.png").getbbox()[1] / 1920, 0.2)
        box = Image.open(td / "c.png").getbbox()
        self.assertTrue(box[0] >= 60 and box[2] <= 1020, box)


class Live(unittest.TestCase):
    """The whole run with pretend tools."""

    def go(self, settings="live", waiting=(), copied="2027-01-20T07:30:00+02:00", plan="2027-01-19T08:00", bad=(), paused=False):
        made = []
        td = Path(tempfile.mkdtemp())
        queue = {"copied_at": copied, "posts": [{"at": f"2027-01-{d}T17:00:00+02:00", "type": "reel", "status": "QUEUED", "title": "x", "media": ""} for d in (20, 21, 22)]}
        if paused:
            (td / "PAUSED").write_text("rule change")
        real = P.load
        load = lambda p: dict(S, mode=settings) if p.endswith("settings.json") else queue if p.endswith("make_queue.json") else real(p)

        class Now(D.datetime):
            @classmethod
            def now(cls, tz=None):
                return cls(2027, 1, 20, 8, 0, tzinfo=P.SAST)
        n = [0]

        def attempt(at, key, *a):
            n[0] += 1
            return dict(copy.deepcopy(GOOD), title=f"Title {n[0]}", music="warm"), ["ok"]
        t = lambda x: D.datetime.fromisoformat(x).replace(tzinfo=P.SAST)
        with mock.patch.multiple(run, LOG=td / "log.json", PAUSED=td / "PAUSED", OUT=td / "out", publish_file=lambda v, tag: "https://x/" + tag), \
                mock.patch.multiple(P, load=load, backup_posts=lambda: [], claude_saves=lambda: (t(plan), t(plan))), \
                mock.patch.multiple(W, attempt=attempt, old_posts=lambda: []), \
                mock.patch.multiple(build, make=lambda p, v, low: "real wildlife video by a via Pixabay.", check=lambda *a: (list(bad), 20, [])), \
                mock.patch.multiple(B, organization=lambda: "o", posts=lambda *a, **k: list(waiting)), \
                mock.patch.object(B, "create", lambda text, url, at, draft: made.append((at, draft)) or str(len(made))), \
                mock.patch.object(run.rules, "check", lambda *a, **k: []), mock.patch.object(run.D, "datetime", Now), \
                mock.patch.object(sys, "argv", ["run.py", "live"]), mock.patch("builtins.print"):
            run.main()
            saved = json.loads((td / "log.json").read_text())["posts"] if (td / "log.json").exists() else []
        self.assertEqual(len(saved), len(made))
        return [f"{a:%d %H:%M}" for a, _ in made]

    def test_fills_nearest_empty_times(self):
        self.assertEqual(self.go(), ["20 12:10", "20 21:50", "21 12:10"])

    def test_does_nothing_in_practice_or_paused(self):
        self.assertEqual(self.go(settings="practice"), [])
        self.assertEqual(self.go(paused=True), [])

    def test_never_books_a_time_buffer_already_has(self):
        w = [{"dueAt": "2027-01-20T10:10:00Z", "text": "x"}]
        self.assertEqual(self.go(waiting=w), ["20 21:50", "21 12:10", "21 21:50"])

    def test_full_buffer_stops(self):
        self.assertEqual(self.go(waiting=[{"dueAt": "2027-02-20T10:10:00Z", "text": "x"}] * 10), [])

    def test_old_copy_blocks(self):
        self.assertEqual(self.go(copied="2027-01-18T08:00:00+02:00"), [])

    def test_bad_video_is_never_booked(self):
        self.assertEqual(self.go(bad=["logo"]), [])


if __name__ == "__main__":
    unittest.main()
