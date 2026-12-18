# Facebook Page policy rules for this automation

These rules are permanent for the life of this automation. The daily autopilot task
reads this file at the start of every run and must not schedule anything that breaks
it. The weekly growth review checks Meta's official policy pages and updates this file
when Meta changes a rule (see "Change log" at the end). Where Meta's live policy and
this file disagree, the stricter rule wins until the file is updated.

Owner's rules adopted 2026-12-16.

## 1. AI-generated content disclosure and labelling

- Turn on the "Add AI label" setting before publishing any photorealistic image,
  realistic video or realistic-sounding audio created or meaningfully altered with AI.
- Unlabelled realistic AI posts lose recommendations to non-followers and get an
  in-app restriction notice; repeated failures restrict the whole Page and threaten
  monetization.
- Pages built mainly around AI personas or synthetic creators get a public
  "AI-generated Page" designation.
- Never strip C2PA Content Credentials or IPTC Digital Source Type metadata from
  AI-generated files.
- Never crop, compress, filter or remove watermarks to pass synthetic media off as
  real footage.
- No AI label is needed for minor AI-assisted edits (colour, lighting, upscaling,
  background blur, noise removal) or for AI-written captions and scripts.

**How this system applies it:** footage and photos are real Pixabay media, never
AI-generated; the narration is an AI voice. Every Reel caption ends with "AI
disclosure: the narration is an AI voice. Footage: real wildlife video by ... via
Pixabay." Instagram Reels are sent with isAiGenerated = true. Metricool cannot switch
on Facebook's "Add AI label" setting, and neither can Buffer (checked 2026-12-16), so
every Reel file also carries the IPTC provenance marker DigitalSourceType =
compositeWithTrainedAlgorithmicMedia (real footage combined with AI-made audio), which
Meta's systems read to apply "AI info" labels. The caption line stays as well. Any
AI-generated image or video must be labelled "AI-generated" in its footer and on
Instagram, and must keep any C2PA or IPTC metadata its tool wrote.

## 2. Original content and Limited Originality of Content (LOC)

- Facebook favours content filmed or produced by the Page and suppresses or
  demonetizes unoriginal content.
- Never re-upload videos or clips from YouTube, TikTok, Instagram or other Pages
  without substantial transformative editing.
- Borders, auto-captions, filters, background music, speed changes or stitching clips
  together without meaningful original commentary or storytelling do NOT make
  third-party or stock footage original.
- Never post videos with visible third-party watermarks (TikTok, CapCut, YouTube
  Shorts, other Pages' logos).
- Never mass-produce templated videos where backgrounds, scripts or slideshow formats
  repeat with only minor word swaps.
- Every video must deliver fresh information, educational value, original narration
  or distinct analysis.
- An LOC violation usually means a 90-day monetization suspension, withheld earnings
  and loss of non-follower reach; repeats mean permanent demonetization.
- Never bulk-delete videos to clear an LOC flag; review flagged posts one by one in
  Professional Dashboard and appeal or remove only confirmed violations.

**How this system applies it:** every Reel has an original script written for its
exact clip, explains behaviour and biology, and carries a "Field note" written from
the frames. The builder adds original editing on top of the footage: a slow camera
move that changes from beat to beat (push in, pull out, pan), at least one original
fact-card graphic per Reel where a number or fact deserves it, and a highlight ring
pointing at the detail the narration describes. Captions, openers, closers and structures are never reused within 7
days. The visual check rejects any frame showing a third-party watermark or logo.
Risk to watch: Pixabay clips are free for anyone, so other pages may use the same
footage. Original narration and analysis are what keep each Reel original.

## 3. Copyright and audio licensing

- Never use unlicensed commercial music, trending audio without commercial clearance,
  or copyrighted sound effects.
- Use only the Meta Sound Collection or tracks with explicit commercial licences.
- Every AI video, image and voice tool in the pipeline must allow commercial and
  monetized use.

**How this system applies it:** no music or sound effects are added. Footage and
photos come from Pixabay, whose content licence allows commercial use, and from Pexels
(https://www.pexels.com/license/, checked 2026-12-18: commercial use and editing
allowed, attribution not required but given anyway; not allowed: selling unaltered
copies, redistributing on stock sites, implying endorsement by people or brands,
showing identifiable people in a bad light). The narrator
is the Kokoro-82M voice bm_lewis (chosen by the owner on 2026-12-17). Kokoro's model
weights are Apache-2.0, which allows commercial use, and its makers state it was
trained only on permissive or non-copyrighted audio
(https://huggingface.co/hexgrad/Kokoro-82M). If Kokoro cannot run, the builder falls
back to the Piper voice en_US-ljspeech-high, trained on the public-domain LJ Speech
dataset (used since 2026-12-16 in place of en_US-ryan-high, whose RyanSpeech training
data is CC BY-NC-SA 4.0 and does not allow commercial use). Any new tool must have its
licence checked and recorded here before it is used.

## 4. Inauthentic engagement and engagement bait

- No engagement bait in captions, overlays or voiceovers ("Like if you agree",
  "Comment YES", "Share with 5 friends", tagging prompts).
- No bots, pods or services to inflate views, likes, shares, followers or comments.
- No automated comment-reply bots posting repetitive or templated replies.
- No rapid cross-posting of identical links or videos across many Groups or Pages.

**How this system applies it:** the policy gate blocks bait phrases. Captions end
with one genuine open question. The system never replies to comments and never
posts to Groups or other Pages.

## 5. Spam, clickbait and links

- No sensational, exaggerated or misleading titles, thumbnails or captions.
- Captions natural and concise, with 3 to 5 relevant hashtags at most.
- Do not flood the Page with external links.
- Space automated posts at least 4 to 6 hours apart.

**How this system applies it:** titles and hooks must be true of the footage (visual
check). Captions carry 3 to 4 hashtags. Captions carry no links; one affiliate link
goes in the first comment of each post. Posts are locked to 02:30, 07:20, 12:10,
17:00 and 21:50 (Africa/Johannesburg), about 4 h 50 min apart, and the daily task
reports any two posts less than 4 h 40 min apart.
Each scheduled Reel is also re-shared once as a Facebook Story 2 hours after its slot
(owner, 2026-12-18). Stories are not feed posts and are not counted in this spacing
check; they carry the same file, so the IPTC AI-provenance marker comes with them.

## 6. Page monetization and account integrity

- The Page needs an established, authentic presence of at least 30 days and must be
  in a monetization-eligible country.
- Never use VPNs, proxies, fake addresses or mismatched tax or payout identities.
- All Page admins, editors and linked Business Manager assets must have clean policy
  records.
- Keep two-factor authentication on for every profile that manages the Page.
- Keep the Page name, category, bio and contact details consistent; never rename the
  Page repeatedly or switch niches to farm followers.

**How this system applies it:** these are owner actions. The system never changes
Page settings, name, category or bio, and stays in the wildlife niche.

## 7. Prohibited topics, misinformation and community standards

- Never use AI to fabricate news, disasters, celebrity deaths, medical breakthroughs
  or political or civic statements.
- Never give medical, financial, legal or election advice through AI personas or
  automated videos.
- Never clone or simulate the face or voice of a real identifiable person without
  explicit legal consent.
- No graphic violence, animal cruelty, gore, sexual imagery, hate speech, harassment
  or dangerous activities.
- Content rated false by Meta's fact-checkers loses recommendations and monetization.

**How this system applies it:** wildlife education only. Facts come from
well-established biology or pages opened that day; uncertain behaviour is hedged and
statistics are never invented. Confrontation series are non-graphic: no injuries,
blood or deaths in words or footage. The narrator is a generic synthetic voice, not
a clone of any real person.

## 8. Technical API and automation security

- Publish only through the official Meta Graph API or verified Meta Business
  Partners (Buffer, Metricool, Meta Business Suite).
- Never use browser automation, headless browsers, password-sharing bots or scrapers
  on Facebook.
- Respect Graph API rate limits; avoid aggressive polling.
- Store tokens in encrypted secrets; never put tokens in public repositories or
  client-side code.
- Keep a human-in-the-loop review before publishing, to catch distortions, garbled
  text, factual errors, missing AI labels and watermark leaks.

**How this system applies it:** posting goes only through Metricool's official
integration; nothing logs in to Facebook. API keys live in GitHub secrets and on
cron-job.org, never in this repo. Every Reel and image is checked frame by frame by
Claude before scheduling. The owner's own review before publishing is not yet in
place (see Open gaps).

## Open gaps (owner decisions)

1. Facebook "Add AI label": neither Metricool nor Buffer can switch on Facebook's
   AI label through their APIs (checked 2026-12-16). Reels carry the caption
   disclosure and the IPTC provenance marker. Meta reads such markers reliably for
   images; for video it is not guaranteed. If a Reel shows no "AI info" label on
   Facebook, the owner can add it by hand where Meta's post editor offers it. The
   weekly review checks again whether Metricool or Buffer has added the setting.
2. Human review before publishing (rule 8): the owner has not yet chosen between
   approving each post in Metricool's review queue and fully automatic posting. The
   system stays fully automatic, after Claude's frame-by-frame check, until the
   owner chooses.

## Change log

- 2026-12-16: rules adopted by the owner. Narrator switched to en_US-ljspeech-high
  (rule 3). Scheduled Reels re-voiced with the same clips.
- 2026-12-16: IPTC AI-provenance marker added to every Reel (rule 1). Originality
  editing added: camera moves, fact cards and highlight rings (rule 2). Buffer
  checked as an alternative for the Facebook AI label: not supported.
- 2026-12-17: narrator switched to Kokoro-82M voice bm_lewis (Apache-2.0), Piper
  en_US-ljspeech-high kept as fallback (rule 3). Posts already scheduled for
  2026-12-17 to 2026-12-19 keep the previous voice.
- 2026-12-18: owner added GROWTH-RULES.md (face-off image cards, Facebook Stories
  re-sharing each Reel, recurring characters, daily-views ramp). Rule 5 note added
  for Stories. No rule loosened.
- 2026-12-18: Pexels added as a footage and photo source (clip scout and pinned
  `pexels_id`), licence checked and recorded in rule 3. The page's own rule against
  recognisable faces already covers Pexels' people restrictions. No rule loosened.
