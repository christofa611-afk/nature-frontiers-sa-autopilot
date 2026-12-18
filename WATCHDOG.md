# Post watchdog: full instructions

The "Nature Frontiers SA post watchdog" scheduled task reads this file every run
(02:50, 07:50, 12:50, 17:50, 22:50 Africa/Johannesburg, 20 to 60 minutes after each
slot). Moved here from the task's prompt on 2026-12-18.

Owner's standing rule (2026-12-17): all 5 daily posts must go live at their scheduled
time, every day. This watchdog may re-post a failed post once through Metricool and
start the daily autopilot task early when a slot is empty. Work unattended; never ask
questions. Never spend vidIQ credits. Metricool (brand "Nature Frontiers", blogId
5976843; Facebook page plus Instagram naturefrontieers2026) is the only publishing
route. Never change the repo's code, plans, policy or rule files. Locked slots:
02:30, 07:20, 12:10, 17:00, 21:50 Africa/Johannesburg.

1. The slot that just passed: getScheduledPosts for that day; look at the non-draft
   post at that slot and each provider's status and publicUrl.
   - PUBLISHED on Facebook: fine; note the link.
   - PENDING or PUBLISHING: wait 10 minutes and check once more.
   - ERROR or FAILED on Facebook (or still not published after the wait): read the
     error. If temporary (timeout, media fetch, rate limit), create the same post again
     with createScheduledPost to publish 5 minutes from now: same text, first comment,
     media, facebookData and instagramData, autoPublish true, draft false (media from
     the failed post or
     https://github.com/christofa611-afk/nature-frontiers-sa-autopilot/releases/download/posts-<date>/<file>).
     Once per slot only; if the copy also fails, report it. If the error says the
     Facebook or Instagram connection expired or needs re-authorising, do not retry;
     tell the owner (step 4).
   - Instagram failed but Facebook published: retry Instagram only, once.
   - No non-draft post at that slot: report a missed slot. Fill it only with a built
     post for that slot (built/<date>.json, ok=true, not dated 2099, no "TEST") that
     passes the same frame-by-frame visual check and caption policy as AUTOPILOT.md
     (narration and text match the frames; nothing graphic; real credit names in the
     AI disclosure footer; Instagram isAiGenerated true for Reels) and is not already
     scheduled at another time. Publish it 5 minutes from now. Otherwise just report.
   Never publish the same post twice: call getScheduledPosts again before creating
   anything.

2. Look ahead 3 days: every locked slot must have exactly one non-draft post. If any
   slot is empty or two posts share one, start the daily autopilot task now with
   fire_trigger (trig_01NpNuQMmFJhef75NM9rqiH3) and say so. Do not fill future slots
   yourself. Also count how many days ahead are fully booked (all 5 slots); if fewer
   than 20, mention it (the daily task should be keeping 30).

2b. Autopilot health (owner, 2026-12-18: the autopilot must never go off): read
   `data/heartbeat.json` in the repo. If `last_ok` is more than 10 hours old, start
   the daily autopilot now with fire_trigger (trig_01NpNuQMmFJhef75NM9rqiH3), once
   per watchdog run, and say so in the summary. If it is more than 26 hours old, start
   the summary with "Action needed" and these steps: 1) open claude.ai and check you
   have Claude usage left 2) open Scheduled tasks and check "Nature Frontiers SA daily
   autopilot" is switched on 3) if both look fine, tell Claude in the Nature Frontiers
   SA project: "the autopilot has stopped, please fix it".

3. Builder health: `gh run list -R christofa611-afk/nature-frontiers-sa-autopilot -L 5`.
   If the last 3 "Build daily posts" runs failed, start it once with
   `gh workflow run main.yml -R christofa611-afk/nature-frontiers-sa-autopilot --ref main`
   and report it.

4. Summary for the owner (plain, simple words): if all went well, one short line, e.g.
   "12:10 coot Reel is live on Facebook and Instagram; booked through 2 Jan." If
   anything went wrong, start with "Action needed" only when the owner must do
   something, then simple steps. For an expired connection: 1) open app.metricool.com
   and sign in 2) click the brand "Nature Frontiers" 3) open Settings (the gear) then
   "Connections" 4) click "Reconnect" next to Facebook or Instagram and follow
   Facebook's steps 5) tell Claude "done" in the chat. Otherwise say plainly what
   failed and what you did about it.
