import copy
import datetime as D
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import planner as P
import rules as R

S = dict(P.load("backup/settings.json"), always_on_from=None)
T = lambda s: D.datetime.fromisoformat(s).replace(tzinfo=P.SAST)
post = lambda at, title="x": {"at": T(at), "title": title, "media": ""}


class Waking(unittest.TestCase):
    now = T("2027-01-20T08:00")

    def state(self, save, plan, copied, gaps=(1,)):
        return P.decide(self.now, T(save), T(plan), T(copied), list(gaps), S)[0]

    def test_awake_when_the_copy_is_fresh(self):
        self.assertEqual(self.state("2027-01-19T08:00", "2027-01-10T08:00", "2027-01-11T08:00"), "AWAKE")

    def test_asleep_until_claude_was_silent_for_24_hours(self):
        self.assertEqual(self.state("2027-01-19T08:01", "2027-01-10T08:00", "2027-01-11T08:00"), "ASLEEP")
        self.assertEqual(self.state("2027-01-20T07:00", "2027-01-12T08:00", "2027-01-11T08:00"), "ASLEEP")

    def test_asleep_when_full(self):
        self.assertEqual(self.state("2027-01-10T07:00", "2027-01-10T08:00", "2027-01-11T08:00", ()), "ASLEEP")

    def test_always_on_from_the_fixed_date(self):
        real = P.load("backup/settings.json")
        on = lambda now: P.decide(T(now), T(now), T("2027-01-10T08:00"), T("2027-01-11T08:00"), [1], real)[0]
        self.assertEqual(on("2027-01-15T11:13"), "ASLEEP")
        self.assertEqual(on("2027-01-15T23:43"), "AWAKE")
        self.assertEqual(on("2027-02-20T09:23"), "AWAKE")

    def test_old_copy_means_careful(self):
        self.assertEqual(self.state("2027-01-10T07:00", "2027-01-12T08:00", "2027-01-11T08:00"), "CAREFUL")

    def test_careful_never_fills_17_00(self):
        gaps = [T("2027-01-20T12:10"), T("2027-01-20T17:00"), T("2027-01-20T21:50")]
        self.assertEqual(len(P.may_fill(gaps, "CAREFUL")), 2)
        self.assertEqual(P.may_fill(gaps, "ASLEEP"), [])


class Go(unittest.TestCase):
    def go(self, hours, mode="live"):
        import contextlib
        import io
        from unittest import mock
        now, out, real = D.datetime.now(P.SAST), io.StringIO(), P.load
        save = now - D.timedelta(hours=hours)
        load = lambda p: dict(S, mode=mode) if p.endswith("settings.json") else {"copied_at": save.isoformat(), "posts": []} if p.endswith("make_queue.json") else real(p)
        with mock.patch.multiple(P, load=load, backup_posts=lambda: [], claude_saves=lambda: (save, save)), \
                mock.patch.object(sys, "argv", ["planner.py", "--go"]), contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
            P.main()
        return out.getvalue().strip()

    def test_go(self):
        self.assertEqual(self.go(23), "false")
        self.assertEqual(self.go(25), "true")
        self.assertEqual(self.go(25, "practice"), "false")


class Slots(unittest.TestCase):
    now = T("2027-01-20T08:00")
    one = dict(S, days_ahead=1)

    def gaps(self, *booked):
        return [g.strftime("%H:%M") for g in P.empty_slots(list(booked), self.now, self.one)]

    def test_empty_day(self):
        self.assertEqual(self.gaps(), ["12:10", "17:00", "21:50"])

    def test_booked_time_is_never_offered(self):
        self.assertEqual(self.gaps(post("2027-01-20T17:00")), ["12:10", "21:50"])

    def test_past_time_is_never_offered(self):
        self.assertNotIn("12:10", [g.strftime("%H:%M") for g in P.empty_slots([], T("2027-01-20T13:00"), self.one)])

    def test_never_more_than_three_a_day(self):
        self.assertEqual(self.gaps(post("2027-01-20T02:30"), post("2027-01-20T07:20"), post("2027-01-20T17:00")), [])

    def test_odd_time_keeps_four_hours_apart(self):
        self.assertEqual(self.gaps(post("2027-01-20T15:00")), ["21:50"])


class Clips(unittest.TestCase):
    def test_no_clip_within_21_days(self):
        gaps = [T("2027-01-20T12:10"), T("2027-02-09T12:10"), T("2027-02-10T12:10")]
        got = [k for _, k in P.fill(gaps, {"pixabay:1": "hippo"}, {}, [], S)]
        self.assertEqual(got, ["pixabay:1", None, "pixabay:1"])

    def test_no_animal_within_3_days(self):
        got = P.fill([T("2027-01-20T12:10")], {"pixabay:1": "hippo"}, {}, [post("2027-01-22T17:00", "The Hippos Return")], S)
        self.assertIsNone(got[0][1])

    def test_rejected_clips_are_left_out(self):
        raw = P.load("data/clips.json")["clips"]
        for k in P.library():
            self.assertEqual(raw.get(k, {}).get("status", "verified"), "verified")

    def test_every_clip_is_complete(self):
        for k, c in P.load("backup/clips.json")["clips"].items():
            self.assertTrue(c["animal"] and c["wiki"] and c["starts"] and c["shows"], k)

    def test_real_queue_has_no_settings_or_secrets(self):
        q = P.load("backup/make_queue.json")
        for p in q["posts"]:
            self.assertEqual(set(p), {"at", "type", "status", "title", "media"})
            self.assertIn(p["type"], ("reel", "photo", "video"))


GOOD = {
    "code": "B1", "type": "reel", "title": "The Ram Who Will Not Move",
    "beats": [
        {"text": "Horns are locked", "say": "Neither of these rams wants to leave.", "pixabay_id": 81467, "start": 1},
        {"text": "Why push so hard?", "say": "So what makes this patch of dust worth a fight?", "pixabay_id": 81467, "start": 2},
        {"text": "A place to breed", "say": "A ram with good ground is visited by more females.", "pixabay_id": 81467, "start": 3,
         "card": {"big": "GROUND", "small": "holds each patch of ground"}},
        {"text": "Strength, not stabbing", "say": "The curved horns catch each other, so most of it is pushing.", "pixabay_id": 81467, "start": 4},
        {"text": "One will walk away", "say": "Sooner or later, the weaker ram simply turns and goes.", "pixabay_id": 81467, "start": 1, "loop": True}],
    "caption": "Why do springbok rams lock horns? Often it is about ground, not anger.\n\nA ram that holds a good patch of veld "
               "is visited by more females. When a rival steps in, the two lower their heads and push to find out who is stronger. "
               "Most contests end when one ram turns away.\n\nWhich of these two would you have backed away from?\n\n"
               "#Springbok #AfricanWildlife #AnimalBehaviour",
    "first_comment": "Springbok live on the dry open plains of southern Africa. Affiliate link: selar.com/m/kehinde-ajiboye3108854"}
NOTE = "\n\nAI disclosure: the narration is an AI voice. Footage: real wildlife video by someone via Pixabay."


class Rules(unittest.TestCase):
    def problems(self, edit=lambda p: None, note=NOTE, **kw):
        p = copy.deepcopy(GOOD)
        edit(p)
        return R.check(p, p["caption"] + note, P.library(), P.beat_key, S["affiliate_links"], **kw)

    def refused(self, word, *a, **kw):
        self.assertTrue(any(word in b for b in self.problems(*a, **kw)), self.problems(*a, **kw))

    def test_good_post_passes(self):
        self.assertEqual(self.problems(), [])

    def test_card_number_may_be_said_in_words(self):
        for big, said in (("14 kg", "up to fourteen kilograms"), ("1,300", "one thousand three hundred"), ("70 km/h", "70 kilometres"), ("250", "two hundred and fifty")):
            self.assertEqual(R.card_numbers_missing({"card": {"big": big}, "say": said}), [], big)

    def test_bad_posts_are_refused(self):
        def put(field, text):
            return lambda p: p.update({field: p[field] + text})
        def beat(i, **kw):
            return lambda p: p["beats"][i].update(kw)
        self.refused("banned word", put("title", " Kills"))
        self.refused("engagement bait", put("caption", " Comment YES"))
        self.refused("engagement bait", beat(1, say="Share this with five friends who love springbok"))
        self.refused("out of date", put("caption", " Seen today."))
        self.refused("link in the caption", put("caption", " safari.com"))
        self.refused("hashtags", put("caption", " #one #two"))
        self.refused("AI voice note", note="")
        self.refused("checked list", beat(0, pixabay_id=384520))
        self.refused("longer than 9", beat(0, say="one two three four five six seven eight nine ten"))
        self.refused("affiliate", put("first_comment", ".evil"))
        self.refused("already used that day", same_day_links=["selar.com/m/kehinde-ajiboye3108854"])
        self.refused("title already used", history=[{"title": GOOD["title"]}])
        self.refused("card shows", beat(2, card={"big": "30 pounds", "small": "x"}))
        self.refused("too close", history=[dict(GOOD, title="Other")])


if __name__ == "__main__":
    unittest.main()
