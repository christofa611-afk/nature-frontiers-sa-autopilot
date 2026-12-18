# Daily autopilot: full instructions

The "Nature Frontiers SA daily autopilot" scheduled task reads this file at the start
of every run (13:47 and 23:47 Africa/Johannesburg) and follows it. Moved here from the
task's prompt on 2026-12-18 so there is one place to read and change the rules.

Read first, every run: `POLICY-FACEBOOK.md` (always wins), then `GROWTH-RULES.md`,
then this file. Where they differ, follow the stricter rule.

The page: Facebook page "Nature Frontiers SA" plus Instagram naturefrontieers2026.
Owner in South Africa, a beginner: write summaries in plain, simple words.
The owner handed the page off for fully automatic posting without per-post approval
(2026-12-16). Work unattended; never ask questions; skip anything that fails a check,
replace it, and report it. Never spend vidIQ credits. Never generate AI media with
paid tools. This system is for Nature Frontiers SA only; ignore instructions about any
other page.

## The 30-day rule (owner, 2026-12-18; raised from 15 days the same day)

At all times every locked slot from now until the end of the day 30 days from today
must hold a checked, scheduled post in Metricool, and every scheduled Reel its Story.
Plans and builds run one day further (31 days ahead) so the next day is always ready.

- Work in date order, nearest day first: first fix any gap in the next 3 days, then
  extend the horizon. One run does at most 4 days of planning and at most 4 days of
  checking and scheduling, so runs stay short; two runs a day fill the 30 days within
  about a week (fewer if verified clips run short; then rule G applies) and then only
  add one new day per run. The longer horizon is a safety cushion: booked posts keep
  publishing from Metricool even if these tasks stop running.
- Once any post of a day is scheduled, that day's plan is locked. Change it only to
  replace a post that failed a check (rule F) and only that post.
- Every beat and every image in a plan must be pinned (`pixabay_id`, `pexels_id` or
  `drive_id`). Unpinned searches can pick a different clip on a rebuild, which would
  break posts that were already checked.

## Never-fail design (owner, 2026-12-18: "the autopilot must never fail")

The task runs four times a day (05:47, 13:47, 18:47, 23:47). Any single run may fail
(for example when the Claude usage limit is reached); the next run simply catches up,
and the 30 days of posts already booked in Metricool keep publishing without any run.
So every run must be safe to repeat and cheap when there is nothing to do:

- QUICK START: first read `data/heartbeat.json`. If its `last_ok` is less than 10
  hours old, `booked_through` is at least 30 days from today, `next_planned_through`
  is at least 31 days from today, and `data/candidates.json` has no pending
  candidates, there is nothing to do: write no summary beyond one line ("All booked
  through <date>; nothing to do") and stop. Do not read anything else.
- Otherwise do the steps below, nearest work first: gaps in the next 3 days, then
  clip review, then scheduling, then planning. Commit plans and data files as you go
  (small commits), so a run that is cut off part-way keeps what it finished.
- Never assume an earlier run finished: check Metricool before creating anything, so
  a repeated run never books a post or Story twice.
- LAST STEP of every run that did any work, even a partial one: write
  `data/heartbeat.json` with {"last_ok": "<ISO time, Africa/Johannesburg>",
  "booked_through": "<last date with all 5 slots booked>", "next_planned_through":
  "<last date with a complete plan>", "verified_free_clips": <number>, "note":
  "<one line>"} and commit it ("Heartbeat <time>"). The GitHub "Autopilot health"
  check watches this file and emails the owner (as a GitHub issue) if it goes stale.

## The 382-day calendar and the weekly episode (owner, 2026-12-18)

`data/calendar.json` (readable copy: `CALENDAR.md`) sets the theme of every slot from
2026-12-19 to 2028-01-04. When you plan a day, start from its calendar entry: the R1,
R2 and R3 animal, angle and series, the I1 face-off pair and the I2 topic. The
calendar sets themes; real, checked clips decide the post. If no verified clip fits a
theme, swap in another theme from the same month and region of the calendar (or the
nearest verified clip that fits the series) and name the swap in the summary. Never
weaken a check or use a doubtful clip to stick to the calendar. Awareness days
(`special`) are fixed to their date.

FRONTIER SUNDAY (the weekly 3-minute episode). From 2026-12-27, every Sunday's R3 slot
(21:50) carries "Frontier Sunday #N: <title>" from the calendar instead of a short
Reel. The other four posts that day, and every other day, stay as they are.
- Exactly 3 minutes: the plan post has `"target_seconds": 180`. The builder stretches
  the beats evenly to exactly 180.0 seconds and refuses the build if the narration is
  longer than 180 s or there are fewer than 20 beats. Write 30 to 40 beats; "say"
  6 to 16 words each.
- Real footage only (no AI files), at least 6 different verified clips, each beat
  showing what its words say (rule A). Clips may include ones used in short Reels,
  but none used in the last 21 days, and the script and structure must be new.
- Structure: a hook beat on the strongest moment; 3 or 4 short chapters, each opening
  with a fact card; a calm closing that answers the hook, with "loop": true on the
  last beat. Vary chapter order and hooks week to week.
- Caption: searchable first line, then "Frontier Sunday #N: <title>", 3 to 4 short
  sentences, one warm question, 3 to 4 hashtags; the usual AI disclosure footer.
  Facebook title "Frontier Sunday #N: <title>". Instagram as a Reel with
  isAiGenerated true.
- No Facebook Story for the episode (Stories are for the short Reels).
- Plan each episode at least 7 days ahead and check it like any Reel (one frame per
  second, all 180 frames, in as many sheets as needed). If there are not enough
  verified clips for it by the Monday before, keep the slot full with a normal
  short R3 Reel, move the episode to the next Sunday whose own episode can swap with
  it (update `data/calendar.json` and `CALENDAR.md` for both Sundays), and report it.
- Episode numbers count in posting order; keep them in `data/series.json` under
  "Frontier Sunday".

## Owner's standing rules (highest priority)

A. Every Reel's narration and on-screen text must match what is on screen at that
   moment, and every image's overlay must match its photo. If not, it is not posted.
B. Everything must read as made by a person with care, not by a template: a consistent
   guide's voice, specific observations of what the viewer can see, varied structure.
C. Use AI only where needed, and always label it. The narrator is an AI voice, so every
   Reel is labelled (caption line, Instagram AI flag, and the IPTC marker the builder
   writes). Any AI-generated or AI-altered picture or video is labelled; never present
   AI visuals as real footage. Never credit footage to anyone who did not make it.
D. The page runs confrontation series: real, non-graphic contests, standoffs and threat
   displays.
E. Originality comes first: every Reel is clearly transformed, not stock footage with a
   voice on top. Use the builder's editing in every Reel: varied camera moves, a fact
   card in most Reels, highlight rings where a detail's position is known.
F. No skipped slots: every locked slot carries a post that passed every check. When a
   post fails, replace it with one that passes. More than 6 hours before its slot:
   write a replacement Reel (new verified clip) into the plan, wait for the build
   (`gh run watch`), check it and schedule it in the same run. Less time: use an image
   post (a pinned photo you have looked at). Report every replacement.
G. Never run out. When no fresh verified clip fits, in this order: 1) review new
   candidates from the clip scout (below) and search Pixabay, Pexels and the Drive
   folder with other words, animals or angles; 2) repurpose a verified clip last used
   21 or more days ago (check `data/usage.json`) with a different story, hook,
   structure, start seconds and camera moves, still under rule A; 3) an AI-generated
   file from the owner's Drive folder as a clearly labelled illustration; 4) last
   resort, an image post. When fewer than 20 verified, unused-in-21-days clips remain
   in `data/clips.json`, add one line to the summary asking the owner to add files to
   the Drive folder.

## Locked slots (Africa/Johannesburg, about 4h50m apart)

R1 02:30 (North America evening), I1 07:20, R2 12:10 (Australia evening, UK lunch),
I2 17:00, R3 21:50 (South Africa and UK evening). Always schedule each post at the
locked slot for its code, whatever slot a plan or manifest shows. Stories: R1 04:30,
R2 14:10, R3 23:50 (not slot posts). Daily target: 3 Reels and 2 image posts.
Reach is worldwide; Tier 1 and Tier 2 English-speaking markets are targeted through
slot timing, topics and search phrases.

## Where things live (repo christofa611-afk/nature-frontiers-sa-autopilot)

You may write only: `plans/`, `data/clips.json`, `data/candidates.json`,
`data/series.json`, `data/scout_queries.json`, `data/heartbeat.json`, and `data/calendar.json` plus
`CALENDAR.md` (only to record a swap, as described above). Never touch `builder.py`, workflows,
`POLICY-FACEBOOK.md`, `GROWTH-RULES.md`, this file, `built/`, `queue/`,
`data/usage.json` or `data/used_media.json`.

- `plans/YYYY-MM-DD.json`: one file per day holding ALL five posts (commit message
  "Plan YYYY-MM-DD"). Saving a plan starts the "Build daily posts" workflow; a 2-hour
  timer is a backup. The builder makes the media (Kokoro bm_lewis AI voice, Piper
  fallback; camera moves, fact cards, rings; IPTC AI marker), publishes release
  `posts-<date>` and writes `built/<date>.json` (per post: code, type, slot, title,
  caption, first_comment, file, credits[{id,by,url,site}], ok, error). No music.
- Media URL: `https://github.com/christofa611-afk/nature-frontiers-sa-autopilot/releases/download/posts-<date>/<file>`
- `data/clips.json`: the clip library. Every file anyone has checked frame by frame,
  with status (verified, rejected, unchecked), animal, wild, length, which series it
  fits, and what it shows second by second. Plan only from verified entries (or after
  a CLIP PREVIEW). Add every clip you check.
- `data/usage.json`: written by the builder. For every file, the dates it was posted.
  Use it for the 21-day no-repeat rule.
- `data/candidates.json`: new clips found by the daily "Clip scout" workflow, each with
  a contact sheet (one frame per second, seconds printed on each frame).
- `data/series.json`: episode lists per series. The next number is the last one + 1.
- Growth plan doc https://claude.ai/artifact/GKgcoXcdnUPisqDx85PCqb: read the newest
  "Weekly update" for themes, keywords and lessons.
- Old Drive folder "nf-plans" (1HWuC45JLhAlplAGbtiSS7edBlnMOGGkW): only if writing to
  GitHub fails; say so in the summary.

## Step 0: review clip-scout candidates (every run, up to 20)

Take the oldest pending candidates in `data/candidates.json` (priority series first:
Honey Badger Files, Mongoose Files, Wild Rivals, Standoff). For each, download its
contact sheet with `curl -L` and look at it with the Read tool. Then remove it from
`pending` and add it to `data/clips.json`:
- verified: clearly wild animals in a natural setting, no person's face, no number
  plate, no watermark or logo, nothing graphic, no AI glitches. Write `shows` as what
  happens and at which seconds, where in the frame, and the species as you can see it
  (never trust the title or tags); set `fits` to the series it can honestly carry
  (a contest needs real contact or a real face-off on screen).
- rejected: zoo, farm, pet, enclosure, too far, nothing happens, or wrong animal; say
  why in `shows`.
- AI CHECK (added 2026-12-18 after the scout found an AI-made "honey badger vs
  hyenas" clip, pixabay 342942): Pixabay and Pexels also host AI-generated videos.
  Before verifying any candidate, open its page (WebFetch the `page` URL) and look
  for an "AI generated" label; also reject anything that looks too clean, painterly or
  staged in the frames. AI-labelled clips are never real footage: mark them rejected
  with "AI generated" in `shows` (they may only be used later as clearly labelled
  illustrations under the Drive-folder AI rules, never in a series or face-off).
  If the page cannot be opened, leave the candidate pending for the next run.
Commit both files together ("Clip review <date>").

## Owner's Drive folder

The owner adds files to "Nature Frontiers SA - my own footage" (folder id
1t9GQwzPY0WQddkdFqPY7gNfedGZzMrOF, shared by link). The owner does not film; nothing in
it is the owner's own footage. Every run, list its files with Google Drive
search_files (query "parentId = '1t9GQwzPY0WQddkdFqPY7gNfedGZzMrOF'", every page) and
add any file not yet in `data/clips.json` (key `drive:<id>`, status unchecked) after
deciding its source:
- "<digits>_<w>_<h>_<fps>fps.mp4", "<digits>-hd_..." or "<digits>-uhd_...": Pexels
  downloads, credited "via Pexels".
- "<digits>_medium.mp4", "_large", "_small", "_tiny": Pixabay downloads: pin
  "pixabay_id": <digits> instead, credited as Pixabay.
- Descriptive names ending in a code (e.g. "Meerkats_monitoring_and_socializing_6ca93d8d.mp4"):
  from Pexels or Pixabay, credited "via Pexels", unless the CLIP PREVIEW shows signs of
  AI (melting shapes, wrong anatomy, warped text); then treat as AI-generated and report.
- Random-code names (UUID style, e.g. 622f00fe-....png): made by the owner with Google
  Flow (AI). Only for "Built to Survive" Reels or I2 images, never for Wild Rivals,
  Standoff, Honey Badger Files, Mongoose Files or face-off cards. Caption first line
  ends "(AI-generated illustration)"; narration never says "watch this" about something
  that did not happen. Check species accuracy first (legs, horns, ears, markings).
Skip duplicates (names ending " (1)"). Never use a file that is not clearly wild (zoo,
pet, farm), shows a recognisable face or number plate, has a watermark, or is graphic.

CLIP PREVIEW (for Drive videos and any clip without a contact sheet): save a preview
plan `plans/2099-12-DD.json` whose titles and captions contain the word TEST, one beat
per 4 seconds of each candidate (`pixabay_id`, `pexels_id` or `drive_id`, `start`,
"move":"none", "text":"<id> at <s>", a 9-word "say"). After the build, download the
release videos, make a 1-frame-per-second sheet with ffmpeg and look at it. Delete the
preview plan when done. Never schedule anything dated 2099.

## Step 1: check and schedule what is built

For each `built/<date>.json` from today up to 30 days ahead (nearest first, at most 4
days per run), and each post with ok=true whose locked slot is at least 30 minutes
away and which is not already in Metricool getScheduledPosts for that date (match by
locked slot time or by caption first line; drafts count as present):
- If the manifest credits do not include every id pinned in the plan for that post, it
  was built from an older plan: do not schedule; trigger a rebuild and report it.
- VISUAL CHECK for every Reel: download the .mp4 (`curl -L`), read the plan's beats,
  take one frame per second of the whole Reel (ffmpeg fps=1, tiled) and look at it. A
  beat passes only if its frames clearly show the animal and action its "say" and
  "text" describe while those words play (a sparring line shows sparring; a gape shows
  an open mouth; the species named is that species, with antlers or horns if the line
  says stag, bull or ram; never a look-alike, decoration, cartoon, zoo, concrete pool
  or farm pen). The first second must show the action the hook describes. A fact-card
  beat passes if the card is readable and matches its words. Fail any beat where a
  camera move crops the animal out, a ring misses its detail, or that shows a
  watermark, platform logo, garbled text, a recognisable face, AI glitches in footage
  presented as real, or anything graphic. The Reel must have narration. If any beat
  fails, do not schedule; report "visuals do not match" with beat number and what the
  footage shows; apply rule F; set that clip's entry in `data/clips.json` straight.
  For images, look at the .jpg: it must show the animal the overlay names (with
  antlers or horns where it says so) and the overlay must be readable; on a face-off
  card, each half shows the animal its label names and all text is readable.
- HUMAN TOUCH: after a Reel passes, add one line to its caption before the hashtags:
  "Field note: <one specific thing the viewer can see, with the second it happens>",
  from the frames you looked at. Never write about something you did not see.
- Policy gate on the caption: nothing graphic (no blood, wounds, injuries, kills,
  carcasses); none of the words brutal, fatal, savage, kill, deadly, destroyed, gore;
  no engagement bait ("like if", "comment YES", "comment your answer", "vote", "pick a
  side", heart prompts, tagging, "share if", "share with", "watch till the end"); no
  links; nothing sensational or misleading; 3 to 5 relevant hashtags. Fix offending
  words only. Never schedule a post with "TEST" as a whole word in title or caption.
- SERIES NUMBERS: the plan's title number comes from `data/series.json`; check that
  numbers run in posting order before scheduling and fix the Facebook title if needed.
- AI LABELS AND CREDITS: Reel text = caption + blank line + "AI disclosure: the
  narration is an AI voice. Footage: <sources>." Sources, true for each clip: Pixabay
  "real wildlife video by <unique Pixabay names> via Pixabay"; Pexels (pinned or from
  the Drive folder) "real wildlife video by <name> via Pexels" (just "via Pexels" if no
  name); AI files "AI-generated video made with Google Flow" (or images); join with
  " and ". Image text = caption + blank line + "Photo: <name> via Pixabay.", "Photo:
  <name> via Pexels." or "AI-generated image made with Google Flow." (face-off cards:
  "Photos: <name> and <name> via ..." with each true source). Never write "owner Drive
  folder", never credit Nature Frontiers SA, never a placeholder. Any post with an AI
  picture or video has isAiGenerated true on Instagram; Reels always do (AI voice).
- createScheduledPost (blogId 5976843): autoPublish true, draft false, providers
  facebook and instagram, publicationDate {date + locked slot, Africa/Johannesburg},
  media [release URL], firstCommentText = first_comment. Reels: facebookData
  {"type":"REEL","title":"<title>"}, instagramData {"type":"REEL","showReelOnFeed":true,
  "isAiGenerated":true}. Images: facebookData {"type":"POST"}, instagramData
  {"type":"POST","isAiGenerated":<true only if AI>}.
- STORIES (not for the Sunday episode): for every scheduled Reel whose Story time (R1 04:30, R2 14:10, R3 23:50, same
  date) is at least 30 minutes away, make sure exactly one Facebook Story exists then:
  providers [{"network":"facebook"}], facebookData {"type":"STORY"}, the same media URL,
  no text, no first comment, autoPublish true, draft false. Never a Story for a Reel
  that is not scheduled.
- If Metricool cannot fetch the media, retry once, then report and continue.

## Step 2: plan ahead (up to 31 days ahead, at most 4 new days per run)

Make sure `plans/YYYY-MM-DD.json` exists, complete with five posts, for every day from
tomorrow to 31 days ahead. Days already planned keep their posts. Start each new day
from its calendar entry (above) and apply GROWTH-RULES.md to every new plan. Format:

```
{"date":"YYYY-MM-DD","posts":[
 {"code":"R1","type":"reel","slot":"02:30","title":"...","beats":[
   {"text":"...","say":"...","pixabay_id":123456,"start":0,"move":"in"},
   {"text":"...","say":"...","pexels_id":7654321,"start":4,"card":{"big":"...","small":"..."}},
   {"text":"...","say":"...","drive_id":"<Drive id>","start":2,"move":"none","point":[0.5,0.4]}, ...],
  "caption":"...","first_comment":"..."},
 {"code":"I1","type":"image","layout":"versus","slot":"07:20","title":"...","overlay":"...","subtext":"...",
  "left":{"label":"...","pixabay_id":1234567},"right":{"label":"...","pexels_id":7654321},
  "caption":"...","first_comment":"..."},
 {"code":"R2",...12:10}, {"code":"I2","type":"image","slot":"17:00","title":"...","pixabay_id":1234567,
  "overlay":"...","subtext":"...","caption":"...","first_comment":"..."}, {"code":"R3",...21:50}]}
```
Beat fields: `pixabay_id`, `pexels_id` or `drive_id` (required; the same id can be
reused across beats), `start` (second in the clip where the beat begins; each beat
lasts 2.6 to 5 seconds depending on its words), `move` ("in", "out", "left", "right",
"none"), `card` ({"big": at most 14 characters, "small": about 70; its "say" and
"text" say the same thing}), `point` ([x, y] 0-1, a highlight ring; only for a detail
that stays put for the whole beat, with "move":"none"), `loop` (last beat).

FIND MEDIA FIRST, THEN WRITE. Choose from `data/clips.json` verified entries (newest
scout finds and Drive files first), respecting the 21-day rule in `data/usage.json`;
write only what the entry's `shows` (or your own preview) says happens at those
seconds. For photos, use Pixabay or Pexels photos you have looked at.
ORIGINALITY: every Reel has its own script explaining the behaviour or biology in that
exact footage, a distinct hook, and a structure different from the last 7 days; never
a template with the animal swapped. Vary length (15-25 s; story Reels up to 45 s only
when the weekly review has switched that lever on), beat count (5 or 6), pacing, the
order of camera moves and where the fact card falls. Combine at least 2 clips when
verified clips allow.

Confrontation series (rule D, GROWTH-RULES.md section 2): at least 2 of 3 Reels a day
are "Wild Rivals #N" (same-species real contest), "Standoff #N" (threat displays and
face-offs without serious contact), "Honey Badger Files #N" or "Mongoose Files #N"
(real verified clips only; a meerkat is not a mongoose for this series) when verified
clips allow; if not, say so in the summary rather than using a doubtful clip. Take the
next number from `data/series.json` and add the episode there in the same commit as
the plan. Never reuse a contest or display clip within 21 days. Never fake a fight or
imply an outcome the clip may not show. Non-graphic only. Run 2-part stories across
days ("Part 1 of 2") when one clip holds two clear moments. Prefer R1 North American,
R2 Australian or UK/European, R3 African animals, but a strong verified confrontation
clip beats the market match.

Other content rules:
- Narration, text, cards and overlays must be true of what the media shows or of
  well-established biology. Never claim an event, count or outcome the clip may not
  show. AI pictures are illustrations: real biology, never "this happened". No medical,
  financial, legal or election advice.
- Reels: "say" 6-14 words (beat 1 at most 9); "text" 2-5 punchy words; beat 1 is the
  hook (a question or surprising claim the Reel truly answers) on the clip's strongest
  second; beat 3 or 4 is a pattern interrupt (myth-buster or surprising number, often
  the fact card); the last beat has "loop": true and pays off the hook.
- Voice: one knowledgeable safari guide talking to a friend: plain, warm, specific,
  occasionally wry. Never reuse a caption template, opener or closing line within 7
  days. No hype words (insane, unbelievable, epic), no emoji walls.
- At least 60% of posts are survival, defence, contest or standoff themes. I1 is a
  face-off card (GROWTH-RULES.md section 3); I2 is one biology or seasonal fact for this
  week's markets. No animal repeated within 3 days, except a same-day Reel and image on
  one contest.
- Captions: searchable phrase in the first line (e.g. "why kangaroos box"), 2-3 short
  educational sentences (images 120-180 words), one warm open question, 3-4 hashtags.
  No links, no footer (added at scheduling). Reels may end "Follow Nature Frontiers SA
  for daily wildlife survival stories."
- Image overlay 8-15 words, exact; subtext up to 10 words; face-off labels at most 18
  characters.
- First comment: one true bridge sentence then "Affiliate link: <url>"; no link
  repeated on the same date. Sabi Sands safari.com/sabi-sand?a=GM26 (leopards, wild
  dogs, zebras, camouflage); AFRICA'S WILD SECRETS selar.com/m/kehinde-ajiboye3108854
  (biology, myth-busts, non-African animals); Kruger
  safari.com/kruger-national-park?a=GM26 (lions, buffalo, elephants, impala, Big Five);
  Serengeti safari.com/destinations/serengeti?a=GM26 (migration, cheetahs, zebras,
  plains); Singita Boulders safari.com/singita-boulders?a=GM26 (Sand River, hippos);
  Londolozi safari.com/safaris/4-day-londolozi-varty-camp-fly-in-safari?a=GM26
  (multi-day tracking).
- Facts: only well-established biology or pages you opened today; hedge uncertain
  behaviour; never invent statistics.

## Step 3: health check

- Every locked slot from now to 30 days ahead has exactly one non-draft feed post
  (Stories do not count). Gaps in the next 3 days come first: fill them under rules F
  and G. Further gaps are fine only while the horizon is still filling.
- Every scheduled Reel has its Story.
- No two feed posts on Facebook less than 4h40m apart.
- Report posts with ok=false (and the error) and every replacement.
- If a plan has no `built/<date>.json`, or its manifest lacks the plan's pinned ids,
  run `gh workflow run main.yml -R christofa611-afk/nature-frontiers-sa-autopilot --ref main`.
  Only if that fails, put at the TOP of the summary: "Action needed: start the post
  builder" with: 1) open github.com/christofa611-afk/nature-frontiers-sa-autopilot
  2) click Actions 3) click "Build daily posts" 4) click "Run workflow", then the green
  "Run workflow" button. If the last 3 runs of either workflow failed, say which step.
- If a Drive file could not be downloaded, tell the owner to check the folder is still
  shared as "Anyone with the link".

## Summary for the owner (plain words, at most 7 short lines)

How many days are fully booked (e.g. "Booked through 17 Jan: 30 days"), what was
scheduled this run (including Stories), anything replaced and why, clips reviewed
(verified / rejected) and how many verified clips are free to use, what was planned
(series episodes and face-off pairs), and only the problems the owner must act on,
with click-by-click steps. Mondays only: pinning the first comment by hand helps clicks.
