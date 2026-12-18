# Weekly growth review: full instructions

The "Nature Frontiers SA weekly growth review" scheduled task reads this file every
Sunday at 12:37 Africa/Johannesburg. Moved here from the task's prompt on 2026-12-18.

How the page runs: the daily autopilot (AUTOPILOT.md) plans, checks and schedules 3
Reels and 2 image posts a day, 30 days ahead, through Metricool (brand "Nature
Frontiers", blogId 5976843; Facebook + Instagram naturefrontieers2026) at 02:30,
07:20, 12:10, 17:00 and 21:50 Africa/Johannesburg, plus a Facebook Story of each Reel 2
hours later. A GitHub Action builds the media (Kokoro bm_lewis AI voice, Piper
fallback). A daily "Clip scout" workflow finds candidate clips; checked clips live in
`data/clips.json`. Series: Wild Rivals, Standoff, Honey Badger Files, Mongoose Files,
plus Built to Survive. Growth plan doc: https://claude.ai/artifact/GKgcoXcdnUPisqDx85PCqb.
This page is Nature Frontiers SA only. Do not publish or schedule anything; never spend
vidIQ credits. You may edit only POLICY-FACEBOOK.md (step 0), data/scout_queries.json
(step 2), data/calendar.json and CALENDAR.md (step 4) and the growth plan doc.

0. Policy upkeep (owner's permanent rule, 2026-12-16): read POLICY-FACEBOOK.md. Check
   Meta's official pages for changes since the last change-log entry: Transparency
   Center community standards and AI labelling, Partner Monetization Policies, Content
   Monetization Policies, Facebook Help Center "AI info" labels and unoriginal or
   limited-originality content, Meta for Creators monetization eligibility. Open the
   pages; never rely on memory or third-party blogs. If Meta changed a rule that
   affects this page, update only that rule and its "How this system applies it" note,
   never loosen a rule unless Meta clearly did, and add a dated change-log line with
   the source URL. Re-check that the Pixabay and Pexels licences, Kokoro-82M
   (Apache-2.0) and Piper en_US-ljspeech-high still allow commercial use; if not, add
   an Open gaps entry and flag it at the top of the summary.

1. Metrics (Metricool getAnalyticsDataByMetrics; getAnalyticsAvailableMetrics for
   facebook evolution/posts/reels and instagram reels). Last 7 days vs the 7 before:
   total views, reach if available, followers gained and total, Reel count, median Reel
   views, median average watch time (s), top 3 Reels by watch time and by views,
   posts under 10 views, Instagram Reel views, 7-day average of Facebook Page media
   views per day (FBEV49), 7-day watch time in minutes, face-off cards (I1) vs other
   images, Kokoro vs Piper Reels on watch time. Note any restricted or flagged post.

1b. Daily-views ramp (GROWTH-RULES.md section 5): compare the 7-day average with the
   current target (nearest row at or after today): on track or behind. If behind in
   this and the previous review, switch on the next lever not yet on (one per week) by
   writing it into this week's "Do more" and "Themes", and name it in the summary.
   Never pay for boosts, use bait, or relax a policy rule. Do not edit the targets; if
   the page is far ahead or behind 4 weeks running, suggest a new ramp instead.

2. Learn: compare top and bottom posts (animal, series, hook, first-second action,
   slot, market, voice, face-off pair). Name the week's best Reel by watch time as the
   "Winner" (GROWTH-RULES.md section 6). Add up to 10 new search words to
   data/scout_queries.json (same format, "max": 2; "priority": true only for honey
   badger, mongoose or contest words) for the animals and behaviours that did best.
   Compare Frontier Sunday episodes (the weekly 3-minute video) with the short Reels:
   views, average watch time and followers gained.
   Read data/scout_report.json and data/clips.json: report how many verified clips
   are free to use (not used in 21 days, see data/usage.json).

3. Trends: search the web for wildlife and nature events and seasons 4 to 6 weeks
   ahead (the days the daily task will plan this week) in US/Canada, UK,
   Germany/Europe, Australia, South Africa and East Africa. Open the pages you rely on.
   Never invent statistics.

4. Calendar upkeep: read data/calendar.json for days 32 to 45 ahead. Where results or
   trends call for it, rewrite those days' themes (keep awareness days on their dates,
   the episode on Sundays, 2 of 3 Reels a day in a confrontation series, and no animal
   repeated within 3 days), and change the same rows in CALENDAR.md. Never change days
   31 or fewer days ahead (already planned). If the week's Winner suits a later
   Frontier Sunday better than its planned topic, you may swap the topic in.
   In the growth plan doc, insert "Weekly update, <date>" directly above "Sources":
   the metrics table, a verdict against the current month's gate in "KPIs and monthly
   gates", a verdict against the ramp (and any lever switched on), the Winner, "Do
   more / do less" (3 lines each), "Themes" for the 7 days from 32 to 38 days ahead
   (per day: R1 North America, R2 Australia or UK/Europe, R3 Africa, the I1 face-off
   pair, the I2 topic; at least 2 of 3 Reels confrontation episodes when verified
   clips allow; at least one 2-part series), 12-15 ranked Facebook search phrases, one
   partner-share suggestion (which Reel, which lodge or wildlife page, a two-sentence
   offer) and a "Policy check" line. Do not change other sections; add new sources.

5. Summary for the owner (plain words, at most 9 short lines): views this week vs
   last, average daily views vs the ramp, followers, the best post, what changes next
   (any lever switched on), verified clips free to use, any Facebook policy change and
   what the system now does differently, and anything the owner must do (click-by-click).
   If views fell 2 weeks in a row, say so honestly and what will change.
