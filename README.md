# Nature Frontiers SA autopilot

Posts 3 Reels and 2 image posts a day to the Facebook page Nature Frontiers SA (and
Instagram), always booked 30 days ahead, through Metricool. Every Sunday at 21:50 the
Reel is a weekly episode of exactly 3 minutes, "Frontier Sunday". All themes up to
4 January 2028 are in the 382-day calendar: `CALENDAR.md`.

## How it works, in plain words

1. **Clip scout** (GitHub Action, daily 05:17): searches Pixabay and Pexels for new
   wildlife clips (honey badgers, mongooses and animal contests first) and makes a
   one-frame-per-second contact sheet of each. List: `data/candidates.json`.
2. **Daily autopilot** (Claude scheduled task, 13:47 and 23:47): looks at the contact
   sheets and keeps the good clips in the clip library (`data/clips.json`), writes
   day plans (`plans/`), checks every built post frame by frame, and books it in
   Metricool with its Story. Full rules: `AUTOPILOT.md`.
3. **Post builder** (GitHub Action, `builder.py`): turns each plan into finished Reels
   and images with the AI narrator, publishes them as release `posts-<date>`, and
   records which clips were used when (`data/usage.json`).
4. **Post watchdog** (Claude scheduled task, after each slot): checks each post went
   live and re-posts a failed one once. Full rules: `WATCHDOG.md`.
5. **Weekly growth review** (Claude scheduled task, Sundays 12:37): measures views,
   keeps the Facebook policy file up to date and sets the themes. Full rules:
   `WEEKLY-REVIEW.md`.

## The rule files (change these to change how the page runs)

| File | What it holds |
|---|---|
| `POLICY-FACEBOOK.md` | Facebook's rules, always wins |
| `GROWTH-RULES.md` | Hooks, series, face-off cards, Stories, views ramp, growth habits |
| `AUTOPILOT.md` | Everything the daily task does |
| `WATCHDOG.md` | Everything the watchdog does |
| `WEEKLY-REVIEW.md` | Everything the weekly review does |

## Safety nets

- Posts are booked 30 days ahead in Metricool, so they keep publishing even if every Claude run fails.
- The daily autopilot runs 4 times a day; each run catches up whatever an earlier failed run missed.
- `data/heartbeat.json` records the last good run; the free GitHub check "Autopilot health" (every 6 hours) opens an issue, which GitHub emails you, if it goes quiet for 26 hours.

## Data files

| File | Written by | What it holds |
|---|---|---|
| `data/clips.json` | daily task | every checked clip: verified or rejected, what it shows when |
| `data/candidates.json` | clip scout | new clips waiting to be checked |
| `data/usage.json` | builder | dates each clip was posted (21-day no-repeat rule) |
| `data/series.json` | daily task | episode numbers for each series |
| `data/scout_queries.json` | weekly review | the scout's search words |
| `data/calendar.json` | weekly review (days 32+ ahead) | the 382-day theme calendar (readable: `CALENDAR.md`) |

Plan format and fields: see "Step 2" in `AUTOPILOT.md`. Beats and images pin media
with `pixabay_id`, `pexels_id` or `drive_id`.
