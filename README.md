# nature-frontiers-sa-autopilot
## Where plans live (since 2026-12-16)

The daily Claude task saves each day's plan as `plans/YYYY-MM-DD.json` in this repo.
Saving or changing a plan starts the "Build daily posts" workflow straight away; the
2-hour timer is a backup. A changed plan for any day from today on is rebuilt
automatically. The old Google Drive folder is still read as a fallback, but the repo
copy wins when both hold the same date. The builder is `builder.py`.

## Growth rules (since 2026-12-18)

`GROWTH-RULES.md` holds the owner's growth rules (first-second hooks, recurring
characters, face-off image cards, Stories, daily-views ramp). Image posts with
`"layout": "versus"` are built as two-photo face-off cards by `build_versus()` in
`builder.py`.
