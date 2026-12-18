# Growth rules for Nature Frontiers SA (owner, 2026-12-18)

The daily autopilot task reads this file every run, after POLICY-FACEBOOK.md, and
applies it to everything it plans and schedules. POLICY-FACEBOOK.md always wins
where the two disagree. The weekly growth review measures the page against the
daily-views ramp below. Nothing here changes posts that are already live.

Why these rules: Metricool data from 13 Nov to 17 Dec 2026 showed that confrontation
and survival-story Reels held viewers about 6 seconds on average and earned about
19 minutes of watch time per Reel, while plain fact Reels held about 4 seconds and
about 10 minutes. The top five Reels were all contests (mongoose vs king cobra,
honey badger vs wild dogs, honey badger vs lion, hyena packs vs honey badger).
Feed image posts reached only 1 to 4 people each. Viewers leave in the first
seconds, so the opening second decides most of the reach.

## 1. The first second (every Reel)

- Beat 1 starts on the clip's strongest moment (the clash, gape, roar, charge or
  standoff), never on an empty or establishing shot. Set its "start" to that second.
- Beat 1 "say" is at most 9 words, so the hook plays in about 3 seconds.
- Beat 1 "text" is the hook as a short question or surprising claim that the
  Reel truly answers by its last beat (policy rules still apply: true, non-graphic,
  no bait).
- The caption's first line repeats the hook with a searchable phrase.

## 2. Recurring characters and the daily mix

- Default mix (owner, 2026-12-18): 2 of the 3 daily Reels are confrontation or
  survival stories (Wild Rivals, Standoff, Honey Badger Files, Mongoose Files) and
  1 is a "Built to Survive" or fact Reel, whenever real verified clips allow. If
  they do not, say so in the summary rather than using a doubtful clip.

- The page's proven stars are the honey badger and the mongoose. Whenever a real,
  verified clip of either exists (owner's Drive folder, Pexels files there, or
  Pixabay), make it a numbered series: "Honey Badger Files #N" or
  "Mongoose Files #N". These count as confrontation Reels when they show a real
  standoff or contest. Never use AI footage for them.
- Run 2-part stories across two days ("Part 1 of 2") whenever one long clip holds
  two clear moments.

## 3. Face-off image cards (I1, every day)

- I1 is a face-off card built with "layout": "versus": two real, verified photos
  side by side, a question headline, and a label under each animal. Plan format:
  {"code":"I1","type":"image","layout":"versus","slot":"07:20","title":"...",
   "overlay":"8-15 word question","subtext":"up to 10 words",
   "left":{"label":"Hippo","pixabay_id":123},"right":{"label":"Nile crocodile","pixabay_id":456},
   "caption":"...","first_comment":"..."}
  Each side takes "pixabay_id", "drive_id" or "query", plus "label".
- Pair animals that truly meet in the wild (shared habitat and range). The caption
  gives the honest, well-established answer, with "usually" or "often" where
  behaviour varies, and ends with one genuine open question. Never "comment your
  answer", "vote", "pick a side" or any other bait.
- Each photo must clearly show the animal its label names (visual check as for
  other images). Non-graphic only.
- I2 stays an educational fact image as before.

## 4. Facebook Stories (every Reel)

- After a Reel is scheduled and has passed every check, also schedule the same
  video as a Facebook Story 2 hours after the Reel's slot: R1 at 04:30, R2 at
  14:10, R3 at 23:50 (Africa/Johannesburg). Use createScheduledPost with providers
  facebook only, facebookData {"type":"STORY"}, the same release media URL, no text
  and no first comment, autoPublish true, draft false.
- A Story only goes out for a Reel that is scheduled. If the Reel is replaced, its
  Story uses the replacement.
- Stories are not feed posts: they do not take a locked slot and do not count in
  the 4h40m spacing check.

## 5. Daily views ramp (organic, Facebook)

"Daily views" = Facebook Page media views per day (Metricool FBEV49), averaged over
7 days. Starting point: about 200 a day (week to 17 Dec 2026).

| Week ending  | Target daily views (7-day average) |
|--------------|------------------------------------|
| 2026-12-24   | 400                                |
| 2026-12-31   | 700                                |
| 2027-01-14   | 1,500                              |
| 2027-01-31   | 3,000                              |
| 2027-02-28   | 8,000                              |
| 2027-03-31   | 20,000                             |
| 2027-04-30   | 50,000                             |
| 2027-05-31   | 80,000                             |
| 2027-06-30   | 120,000                            |
| 2027-08-31   | 200,000                            |
| 2027-10-31   | 320,000                            |
| 2027-12-31   | 500,000 (owner's stretch goal)     |

The owner's goal (2026-12-18) is at least 500,000 organic views a day, reached step
by step from about 200 a day. Rows after April 2027 are a stretch: they need several
breakout Reels and a much bigger follower base, and they are only kept while the
page is meeting the earlier rows.

Growth on Facebook comes in jumps when a Reel breaks out, so the ramp is a guide,
not a promise. If the page is below the ramp two weeks in a row, the weekly review
turns on the next lever in this order (one per week) and records it in the growth
plan doc's weekly update:
1. Remake the best Reel by watch time with new footage, a new hook and a new
   structure (never a re-upload).
2. Make all 3 daily Reels confrontation or survival stories when verified clips allow.
3. Test longer story Reels (30 to 45 seconds) for clips with a clear payoff.
4. Offer the best Reel to a partner lodge or wildlife page for a share.
5. Once longer story Reels beat 15-25 second Reels on watch time per Reel, make
   one 45-90 second "Files" episode a week (Honey Badger Files, Mongoose Files or
   a 2-part Standoff joined into one), built from verified clips only.
6. Turn each week's best Reel into the next day's face-off card (same two animals,
   new photos) so viewers who liked the Reel meet the page again in their feed.
Levers 1 and 6 are always on since 2026-12-18 (see section 6), so when the page is
behind, the weekly review turns on levers 2, 3, 4 and 5 in that order.
Never pay for boosts, never use bait, and never relax a policy rule to chase the ramp.

## 6. Always-on growth habits (owner, 2026-12-18)

- Winner follow-up: each weekly review names the week's best Reel by watch time.
  The daily task plans a follow-up into the next unplanned day: same animal or
  behaviour, a new verified clip, a new hook and structure ("Part 2", a rival, or
  "what happens next" only if the footage truly shows it). Never a re-upload.
- Winner face-off: the day after that follow-up, I1 is a face-off card built around
  the same animal (lever 6), with new photos.
- Stars first: the clip scout searches honey badger, mongoose and contest words
  every day before anything else (data/scout_queries.json, "priority"). Every
  verified honey badger or mongoose clip becomes a "Files" episode within the
  planning window.
- Plan for the calendar: posts are planned 30 to 31 days ahead, so the weekly review
  looks for wildlife events and seasons 4 to 6 weeks ahead (migrations, ruts,
  breeding seasons, holidays in the target markets) and writes themes for those days.
- Learn from search: each weekly review adds up to 10 new search words to
  data/scout_queries.json for the animals and behaviours that did best.

## 7. Frontier Sunday and the 382-day calendar (owner, 2026-12-18)

- Every Sunday from 2026-12-27, the 21:50 Reel is a weekly episode of exactly 3
  minutes, "Frontier Sunday #N" (54 episodes up to 2028-01-02). Nothing else in the
  posting plan changes. Details: AUTOPILOT.md, "The 382-day calendar".
- Why: longer videos earn more watch time per viewer and give the page a weekly
  appointment, while the daily short Reels keep reach up.
- The calendar (data/calendar.json, CALENDAR.md) is a living plan: the weekly review
  may rewrite themes more than 31 days ahead to follow results and trends, keeping
  awareness days on their dates and the episode on Sundays.
