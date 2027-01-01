# GitHub backup (step 1: practice mode)

This folder is the start of the backup that keeps the page going when Claude is away.
The owner asked for it on 1 January 2027.

**It cannot post anything yet.** It has no posting code, and its GitHub permission is
read-only. The daily practice run has no password or key. It only looks and writes a report.

What it does now, once a day (and when you press "Run workflow"):

1. Checks when Claude last saved work here. Less than 48 hours ago: the backup stays asleep.
2. Looks at the next 14 days for empty times at 12:10, 17:00 and 21:50.
3. Counts which empty times could be filled with checked clips, without repeating a clip
   within 21 days or an animal within 3 days.
4. Prints the report on the run's page in GitHub (Actions, "Backup practice run").

| File | What it is |
|---|---|
| `settings.json` | the times, limits and approved affiliate links |
| `make_queue.json` | copy of what is already booked in Make (times and titles only) |
| `planner.py` | finds the empty times and decides if the backup should wake up |
| `rules.py` | the strict checks every backup post must pass, done by code, not by AI |
| `buffer_key.py` | checks the Buffer key (reads only); run by "Check backup keys" |
| `gemini.py` | talks to Google Gemini's free plan |
| `clips.json` | the clips the backup may use, each one looked at |
| `writer.py` | writes and checks practice scripts (action "Backup writer practice") |
| `tests/` | proof that the above works |

GitHub cannot look inside Make on Make's Free plan, so `make_queue.json` is a copy that
Claude must refresh after it books posts. If Claude saved a newer plan than the copy, the
backup refuses to fill anything, because it might book a time twice.

Nothing else in this project uses this folder. Deleting it and
`.github/workflows/backup.yml` removes the backup completely.
