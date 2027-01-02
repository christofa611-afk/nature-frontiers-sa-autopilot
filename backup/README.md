# GitHub backup

Keeps the Facebook page Nature Frontiers SA at 3 posts a day (12:10, 17:00 and 21:50, South Africa time),
also when Claude is away. The owner asked for it on 1 January 2027. Nothing else in this project uses this
folder. Deleting it and the four `.github/workflows/backup*.yml` files removes the backup completely.

**On or off:** in `settings.json`, `"mode": "practice"` means off and `"mode": "live"` means on standby:
it sleeps while Claude works, and takes over when Claude has saved nothing here for 24 hours (owner, 2 January 2027).
When Claude saves something again, it goes back to sleep. From 16 January 2027 it is always on (`always_on_from`; Claude ends on the 15th).
If a file called `PAUSED` is here, the backup has stopped itself; the file says why.

## What happens, in plain words
1. Three times a day, "Backup maker" looks for empty times in the next 3 days. Posts already booked in Make always come first.
2. It picks a checked clip that was not used for 21 days, and an animal not shown for 3 days.
3. It first uses a finished script that Claude wrote for that clip (`reserve.json`). When those are used up, Google Gemini (free plan) writes one: every fact must be on the animal's Wikipedia page, word for word, and a strict AI editor reads it last.
4. The project's own builder makes the video, with voice, words and original music. The picture fills the whole screen: no strip, box, border or blur.
5. Plain code checks the rules, and a separate AI reading checks the facts and the real pictures. Any doubt: no post.
6. Good videos are booked in Buffer, which posts them. Facebook does not allow Buffer to add a first comment to Reels, so these have no affiliate link.
7. "Backup watch" checks twice a day, and after every Backup maker run, that posts really went out, and reads Facebook's rule pages every Monday. Problems open a GitHub issue, which GitHub emails.

It can only become stricter by itself: ban a phrase or pause. It can never loosen a rule.

## For Claude
- `make_queue.json` is a copy of the Make list; GitHub cannot look inside Make's Free plan. After adding rows in Make, run `python backup/refresh_queue.py` with the saved pages of the list, and push. With an old copy the backup fills only 12:10 and 21:50.
- `log.json` holds the posts the backup booked. Treat those times as taken.
- Test: `python -m unittest discover -s backup/tests`

| File | What it is |
|---|---|
| `settings.json` | on/off, times, limits, approved affiliate links |
| `clips.json` | the clips it may use, each one looked at |
| `planner.py` `writer.py` `build.py` `buffer_post.py` `run.py` | find a time, write, make and check, book, and the run that joins them |
| `reserve.json` `reserve_check.py` `local_names.json` | finished scripts by Claude, their fact check, and the South African animal names |
| `find.py` `screen.py` | finding and looking at clips |
| `rules.py` `extra_banned.json` | the strict checks, and phrases added later |
| `health.py` `policy.py` `policy_pages/` | warnings and the Facebook rule pages |
| `gemini.py` `buffer_key.py` | the two keys; "Check backup keys" tests them |
