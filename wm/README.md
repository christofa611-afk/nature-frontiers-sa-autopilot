# Wikimedia Commons footage (owner approved 25 December 2026)

Facebook safety comes first. POLICY-FACEBOOK.md always wins.

1. Put search words in `wm/requests/<name>.json`. The GitHub task writes `wm/results/<name>.json` and picture sheets in `wm/sheets/`.
2. Look at every sheet and open the clip's Commons page. Approve a clip only if ALL are true:
   - licence is Public domain or CC0, and the reason given is believable (for example a US government agency filmed it, or the author released their own work);
   - real, wild animal: no zoo, aquarium, pet, cage, collar shown close up, drawing, animation or AI;
   - no recognisable person, no logo, agency badge, watermark, burned-in text or title card in the seconds used;
   - nothing graphic: no wounds, blood, kills, dead or suffering animals, no hunting, no handling of animals;
   - the species is certain.
3. Add it to `wm/approved.json`: `"File:Name.webm": {"credit": "<maker>", "animal": "...", "shows": "...", "good_seconds": "4-19", "licence": "...", "checked": "YYYY-MM-DD"}`. The builder refuses anything not listed there, and checks the licence again.
4. Plans go in `plans_wm/<unused 2081 date>.json`, same shape as `plans/`, with `"drive_id": "wm:File:Name.webm"` in each beat.
5. Always add our own script, voice and captions, use short parts, and use at least two different clips where possible. Never re-post a clip as it is.
6. Caption credit: `Footage: real wildlife video by <maker> (public domain) via Wikimedia Commons.` Never suggest that an agency supports this page. Drop the clip's own sound.
