# Editing Style of Viral Short-Form Clips (Podcasts / Streams / Interviews)

Context: specs for an automated renderer (Pillow caption PNGs + ffmpeg onto 1080x1920 with face tracking). Current problems: a top title card covers the face; captions are plain white, 3 words at a time; framing is one tracked crop.

Note on sources: most usable material comes from vendor blogs (Submagic, Captions, Cut.Pro, Reap, BlitzCut, Opus) and third-party safe-zone tools. Platforms publish safe zones only for **ads**, not organic posts. Where sources disagree, these notes say so. Items marked "INFERENCE" are my own recommendations from the cited material, not sourced facts.

## 1. Burned-in caption style (2025-2026)

### Takeaway
The standard is animated, word-synced captions: a bold heavy sans-serif (Montserrat Black/ExtraBold, Anton, The Bold Font, Archivo Black, Bebas Neue, TikTok Sans), white fill with a black outline or shadow, and the active word or keyword picked out in **one** accent colour (yellow is the default, red for urgency), shown 1-3 words at a time or in short 2-line chunks. By 2026 the full "Hormozi package" (yellow + all caps + emoji + whoosh on every word + shake) reads as generic. The trend is cleaner: minimal bold captions, pill/box backgrounds behind the active word, one accent colour at most.

### Cited Findings
- Hormozi style: large, bold, **uppercase** text in the lower-middle part of the frame — [Choppity](https://www.choppity.com/tools/recreate-video-editing-style/alex-hormozi/); [Fluxnote](https://fluxnote.io/guides/how-to-make-alex-hormozi-style-captions)
- Submagic's breakdown of Hormozi captions: **new style uses Anton** (Google Font), old style used **TheBoldFont**. "Text in uppercase, put shadow (a little bit), yellow stroke, pop-in effect from bottom to the top." Old style had no stroke. CapCut shadow settings: Opacity 100%, Blur 70%, Distance 14%, Angle 10%. Segmentation: "a maximum of 4-6 words for 2 lines"; in Premiere, "Maximum length in characters to 15", "Minimum duration 2 seconds", Double Line on. Keywords are coloured and sometimes enlarged, with animated emojis added — [Submagic](https://www.submagic.co/blog/how-to-make-alex-hormozi-captions)
- Sources disagree on the Hormozi font: The Bold Font vs Montserrat Black 900 (all caps) vs Anton vs Proxima Nova Bold — [Flixier](https://flixier.com/create/alex-hormozi-video-captions); [SendShort](https://sendshort.ai/guides/hormozi-captions/); [BlitzCut](https://blitzcutai.com/blog/tiktok-caption-trends-2026)
- Yellow and green are the most common active-word highlight colours. Yellow **#F7C204** is cited for business/education keyword highlights — [Fluxnote](https://fluxnote.io/guides/hormozi-style-captions-tutorial); [BlitzCut](https://blitzcutai.com/hormozi-caption-app)
- One guide gives a size of **48-56 px** on 1080x1920 (this seems small next to what top pages actually show; see Inferences). Another says roughly 80-100 on a generic editor scale, without covering the subject — [Fluxnote](https://fluxnote.io/guides/how-to-make-alex-hormozi-style-captions); [VidPros](https://vidpros.com/learn-secrets-hormozi-style-video-captions/)
- BlitzCut 2026 trends:
  - Baseline is white text with a black outline or shadow.
  - Common fonts: Montserrat (Bold-Black), Bebas Neue (caps only), Anton, Archivo Black, Poppins, Inter, TikTok Sans. Thin and script fonts are out for main captions.
  - Bright yellow keyword highlight is "less distinctive" now. Red single-word accent is steady. Neon green/electric blue are fading outside gaming/fitness. Three or more colours per line is out.
  - **Pill/box backgrounds** behind words are rising.
  - Emoji inside the subtitle line are fading; separate emoji stickers are still common.
  - "Woosh" sound on each word, shake on every word, and static full-sentence blocks are overdone.
  - Word-by-word timing, "each word or two" as spoken.
  - (Author's observations, not data.) — [BlitzCut](https://blitzcutai.com/blog/tiktok-caption-trends-2026)
- OpusClip's own analysis of 13.5M clips, as cited by BlitzCut: ~80% of top-performing videos used burned-in captions, and 79% animated them. This is vendor data — [BlitzCut](https://blitzcutai.com/blog/tiktok-caption-trends-2026)
- Captions app has an "Active word" setting: highlight colour, background box, or size increase on the spoken word — [Captions.ai](https://captions.ai/help/guides/engagement/highlight-keywords); [Captions.ai template docs](https://captions.ai/help/web/captions/customizing-a-template)
- Submagic: one primary caption colour plus **up to 3 highlight colours** for emphasised words. Theme categories include Speakers, Emoji and Trend — [Submagic help](https://care.submagic.co/en/article/how-to-apply-highlighting-colors-to-your-words-16ttppq/); [Submagic themes](https://care.submagic.co/en/article/what-are-themes-and-themes-categories-1pv8wvz/)
- Cut.Pro lists "captions flashing in colors" as overdone. It recommends a **different caption colour per speaker** in multi-person clips — [Cut.Pro pacing](https://cut.pro/en/blog/hard-cuts-pacing-short-video-2026); [Cut.Pro framing](https://cut.pro/en/blog/vertical-framing-multi-person-podcast-2026)
- Vertical position:
  - Full-screen speaker: captions go "just below the chin, above the bottom 35% safe-zone limit".
  - Split screen: captions go in the seam between the two faces. Captions under the lower face overlap the account name and description.
  - Full frame with blurred background: captions go directly under the middle band.
  - [Cut.Pro](https://cut.pro/en/blog/vertical-framing-multi-person-podcast-2026)
- Captions and watch time:
  - Facebook's internal study found captions raised video ad view time by **12%** on average. A&W Canada saw +25%.
  - DDN/3Play found captioned YouTube videos got +7.32% views (+13.48% in the first 14 days).
  - Verizon/Publicis found no notable difference in average watch time, but interaction metrics improved.
  - Claims such as "word-by-word highlighting +18-23% watch time" come from an unsourced blog and are unverified.
  - [3Play Media](https://www.3playmedia.com/blog/captions-increase-viewership-for-facebook-video-ads/); [Vimeo](https://vimeo.com/blog/post/video-caption-benefits); [Kapwing subtitle stats](https://www.kapwing.com/resources/subtitle-statistics/)

### Inferences
- INFERENCE, recommended default caption spec:
  - **Font:** Montserrat ExtraBold/Black (free, OFL) or Anton. Uppercase for the punchy style. Optionally offer a sentence-case "clean" preset.
  - **Words per screen:** 1-3 words per chunk (≤15 characters, one line). Break chunks at phrase boundaries and punctuation, never mid-phrase.
  - **Highlight:** the active word in yellow (~#F7C204 or #FFD700). Keywords from the LLM in red or green, at most one accent per chunk. Optionally a rounded pill behind the active word instead of a colour change.
  - **Text size:** cap height around 75-95 px on 1080 wide (font size roughly 90-110 px for Montserrat Black). The text block should span ≤ ~80% of the safe width (~840 px). The 48-56 px figure is too small for the bold clip-page look.
  - **Stroke:** 6-10 px black stroke plus a soft drop shadow (offset ~4-6 px, blur ~8-12 px, ~60-80% opacity).
  - **Animation:** pop-in scale 80%→105%→100% over ~100-150 ms per chunk.
- INFERENCE: Placement is "below the chin" in single-speaker layout, at about y = 1150-1300 px (60-68% of height). That keeps captions clear of the face (eyes near the upper third, ~640 px) and above the bottom UI band (starts ~y = 1250-1440). In split layout, centre the captions on the seam at y ≈ 960.
- INFERENCE: Avoid emoji inside lines and per-word sound effects by default (fading or overdone). Make them optional.

### Gaps
- No primary measurement of caption pixel sizes on top clip pages. Size recommendations are inference.
- No public, independent data comparing 1-word vs 3-word vs full-line captions on watch time.
- I couldn't find MrBeast-specific caption specs. Submagic's exact default themes and fonts weren't documented in what I fetched.

## 2. Safe zones on 1080x1920 (TikTok / Reels / Shorts)

### Takeaway
No platform publishes organic-post safe zones. The figures below come from ad templates or third-party measurements and vary widely. A conservative cross-platform box is roughly: **top ~250-290 px, bottom ~480-670 px, left ~60-120 px, right ~140-190 px**. Captions and titles belong in the central band, roughly y = 290 to y = 1250-1440, x = 120 to 900.

### Cited Findings
- **TikTok In-Feed ad template**, measured from TikTok's official template and scaled 1.5x from 720x1280:
  - Margins: **top 240 px, bottom 660 px, left 120 px, right 120 px**.
  - Right button column: **180 px wide, 1080 px tall from the bottom**, so it starts at y ≈ 840.
  - With anchor + caption, the bottom grows to 812 / 878 / 946 / 1014 px for a 1 / 2 / 3 / 4-line caption.
  - TikTok doesn't publish these numbers in its help text.
  - [ManyPixels](https://www.manypixels.co/blog/social-media-design/tiktok-ad-specs)
- TikTok's official spec pages say safe zones differ by placement, caption length and LTR/RTL language. The numbers are only in downloadable template zips — [TikTok Ads Help](https://ads.tiktok.com/help/article/tiktok-reservation-topview?lang=en)
- Other TikTok figures conflict:
  - 220 top / 480 bottom / 140 right / 60 left for organic-style posts.
  - 198 top / 528 bottom / 185 right.
  - 160 top / 440 bottom / 80 sides.
  - "Keep above bottom 270 px, left of right 100 px."
  - [Socialync](https://www.socialync.io/tools/safe-zones/tiktok); [RightBlogger](https://rightblogger.com/blog/tiktok-safe-zone-template); [TikTok safe zone search summary/Emplifi](https://emplifi.io/resources/blog/tiktok-ad-specs)
- **Meta Reels (ads):** keep the top **14%** (~269 px), bottom **35%** (~672 px) and each side **6%** (~65 px) free. These are secondhand citations of Meta's Ads Guide, ads only. Some sources say leave the bottom 40% clear with disclaimers — [AdNabu](https://blog.adnabu.com/meta-ads/meta-safe-zones/); [Billo](https://billo.app/blog/meta-ads-safe-zones)
- **YouTube Shorts:**
  - Bottom: ~672 px (ads), ~470 px (organic, per Faceless), or ~300 px (Adaptly).
  - Right: ~192 px (Revid/Socialync), ~178 px (Faceless organic), or 96 px (Adaptly).
  - Top: 288 px (ads) or 144 px (organic).
  - Left: 48 px (ads) or 40 px (organic).
  - Google publishes an overlay PNG/PDF without pixel values in text.
  - [Faceless](https://faceless.so/tools/youtube-shorts-safe-zone); [Socialync](https://www.socialync.io/tools/safe-zones/youtube-shorts); [Google universal safe zones](https://services.google.com/fh/files/misc/universalsafezones-youtube.pdf)
- Reap gives conservative cross-platform working margins: top ~15% (288 px), sides 10-15% (108-162 px), bottom 25-35% (480-672 px). It says these are "working margins, not official universal specifications". Keep faces near the vertical centre with headroom. On TikTok, avoid the lowest quarter for essential text — [Reap](https://reap.video/blog/short-form-video-safe-zones)

### Inferences
- INFERENCE, renderer safe box (organic, cross-platform): **x 90-900 (right margin ~180 px), y 270-1380 (bottom margin ~540 px)**. Captions sit in y ≈ 1100-1350. Nothing essential goes in x > 900 below y ≈ 840 (the button column).
- INFERENCE: Title/hook text must sit **between y ≈ 270 and the top of the face box**, or in a dedicated bar (see Section 3). It must never be a fixed overlay at y < 270, which the TikTok/Reels top bar ("Following | For You", search) covers anyway, or over the tracked face.
- INFERENCE: Any title should be face-aware. Compute the face bbox per shot, and if the title would overlap it, move the title below the face, shrink it, or switch to the headline-bar layout.

### Gaps
- No official organic safe zones exist for any platform. Exact numbers depend on device and app version.

## 3. Layouts: single crop vs split vs "podcast layout" vs gameplay split

### Takeaway
The working model is **multiple layouts within one clip**, switched by who is talking:
- Full-screen tracked speaker is the default.
- A stacked 2-speaker split is for rapid back-and-forth.
- A full 16:9 frame on a blurred background is used briefly for group or set moments.

Gameplay split-screen ("Subway Surfers") is a 2022-2023 meme format. I found no evidence it helps in 2025-2026, and it raises reused-content risk (unverified).

### Cited Findings
- Cut.Pro layouts:
  1. **Full screen on the speaker** is the default for stories, explanations and opinions. Eyes go near the upper third.
  2. **Split screen (stacked)**, one face top and one bottom, is for quick exchanges, jokes with comebacks, and interviews where the question matters. It's bad for long single-speaker stretches, where the silent half sits empty.
  3. **Full frame with blurred background**: the original horizontal frame in a band in the middle, with an enlarged blurred copy filling the rest. Faces get small, so keep it to "a few seconds".
  4. **Reaction cutaway** of 1-2 s, only when the reaction is the point.

  Rules:
  - "A good podcast clip almost always uses two or three layouts in sequence, not one."
  - Switch when the floor changes hands, at the start of the new speaker's sentence.
  - Don't switch on laughs or "mm-hm".
  - Don't switch twice within 1 s; if it's that fast, use a split.
  - With three people, avoid a 3-band split.
  - Small faces read as "not worth stopping", so open on a large face.
  - Cropping 9:16 from 16:9 at the same height keeps 608 of 1920 px.

  [Cut.Pro](https://cut.pro/en/blog/vertical-framing-multi-person-podcast-2026)
- OpusClip:
  - **Fill** centres one speaker when only they talk. **Split** stacks 2 speakers. Presets support up to 4 speakers. Split only works if both speakers appear in the source frame.
  - For B-roll segments, Opus offers Fill, Picture-in-Picture (speaker in a small window over B-roll), and Split (speaker and B-roll stacked).
  - The AI picks a layout per clip on the default Brand Kit.
  - [OpusClip help](https://help.opus.pro/docs/article/layout-and-reframing); [Opus blog](https://www.opus.pro/blog/how-to-edit-podcast-shorts-like-a-pro-using-opus-clip-pc-mac)
- Quso and Cliphi also offer "Two Speakers — Split" and 2-3 person stacked grids — [Quso](https://quso.ai/help/editor/using-split-layout); [Cliphi](https://www.cliphi.com/tools/split-screen-video)
- Blurred-fill or darkened backgrounds keep white text readable ("darkening veil or a shaded bottom") — [Mubert Cast docs](https://mubert.com/tools/cast/docs/visualizer-styles)
- Gameplay split-screen went viral on TikTok in 2023 (Subway Surfers / Family Guy). I found no 2025-2026 performance or monetization data — [Bloomberg 2023](https://www.bloomberg.com/news/newsletters/2023-02-03/tiktok-subway-surfers-family-guy-videos-are-terrible-for-attention-span)

### Inferences
- INFERENCE, layout specs for the renderer:
  - **Single tracked crop (default):** a 608x1080 crop region scaled to 1080x1920. Face eye-line at y ≈ 560-700. Captions at y ≈ 1150-1300.
  - **Stacked split (2 speakers both in frame, fast exchange):** two 1080x960 panes, top pane = speaker A face-crop, bottom = speaker B. Each pane's face sits centred slightly high in its pane (top-pane eyes ~y 380, bottom-pane eyes ~y 1300). Captions sit on the seam at y ≈ 900-1020, optionally on a thin dark strip. Caption colour differs per speaker.
  - **"Podcast layout" (headline bar + wide shot):** the full 16:9 source scaled to 1080x608, centred vertically or slightly high (band y ≈ 560-1168), over a blurred and darkened (≈ -30-40% brightness) upscaled copy that fills 1080x1920.
    - The **headline/title text goes in the empty blurred area above the band**, y ≈ 290-540: e.g. 2 lines of bold white text, 64-80 px, max ~900 px wide, optionally on a solid white or black rounded box.
    - Captions go below the band, y ≈ 1200-1350.
    - The top band is empty background by construction, so the title can never cover a face. This is the direct fix for the current bug.
  - **Gameplay split:** skip by default, or make it optional for low-visual-interest audio-only sources.
- INFERENCE: For a tracked single-crop layout, show the hook title only in the first ~2-3 s and place it face-aware (above the face only if the face top is > ~450 px, otherwise below the chin, replacing captions briefly), or drop it there and rely on captions.

### Gaps
- No published pixel spec for "headline bar" podcast templates. The numbers above are inference.
- No data on gameplay split-screen performance or policy status in 2025-2026.

## 4. Pacing: silences, jump cuts, zooms, b-roll, SFX, music

### Takeaway
Expected in 2025-2026:
- Trim dead air (pauses ≥ ~0.5-0.8 s) and leading fillers, but keep micro-pauses.
- 2-3 subtle punch-ins (5-10%) per minute on emphasis.
- Little b-roll (≤ ~10% of runtime).
- Sparse SFX.
- Quiet ducked music or none.

Overdone: a zoom every ~10 s, constantly pulsing music, colour-flashing captions, maximum silence removal, whoosh on every word, shake effects.

### Cited Findings
- Cut.Pro on pacing:
  - Cut pauses "of 0.8 seconds or more" between ideas (the FAQ says > 0.5 s, so the page is inconsistent).
  - **Keep 0.1-0.3 s micro-pauses**; removing them sounds synthetic.
  - Cut sentence-initial fillers ("uh", "so", "like") where the cut isn't jarring.
  - Punch-in zoom of **5-10%** is enough. "A one-minute clip can take two, at most three zooms like that."
  - B-roll: 4 s is "already a lot in a forty-second clip" (~10%).
  - First 3 s should be a direct hook.
  - Overdone: zoom "every ten seconds", continuously pulsing music, captions flashing in colours, no breathing room, silence removal at max sensitivity.
  - [Cut.Pro](https://cut.pro/en/blog/hard-cuts-pacing-short-video-2026)
- Jump cuts help trim pauses and fillers, but overuse feels choppy. SFX (chimes, swooshes, laughter) should be used sparingly for emphasis or humour — [CapCut podcast clips guide](https://www.capcut.com/create/podcast-clips-for-social-media-long-form-editing); [Quso](https://quso.ai/blog/how-to-edit-podcast-shorts-like-a-pro)
- A vendor claims top TikTok podcast clips use 4-8 jump cuts per minute and get +10-25% retention, citing no data. Treat as unverified — [Conbersa](https://www.conbersa.ai/learn/podcast-clip-jump-cuts)
- Critique: "If your story sucks, no amount of flame overlays, anime punch sounds, or digital zooms are going to save it" — [Taylor Gunn Substack](https://thetaylorgunn.substack.com/p/retention-editing-isnt-what-you-think)
- Music under dialogue: one guide says **10-25%** volume on CapCut's slider when dialogue is present. Others say a single dB value doesn't fit all recordings, so use gentle ducking with a long enough release to avoid pumping — [Hollyland](https://www.hollyland.com/blog/topics/best-volume-for-background-music-in-capcut); [CapCut ducking](https://www.capcut.com/create/audio-ducking-for-clear-dialogue-in-video); [Epidemic Sound](https://epidemicsound.com/blog/how-to-get-the-volume-right-in-your-videos)
- Per-word "woosh" SFX is overdone in 2026 — [BlitzCut](https://blitzcutai.com/blog/tiktok-caption-trends-2026)

### Inferences
- INFERENCE, renderer defaults:
  - Remove inter-word silences > 0.6 s down to ~0.15-0.25 s.
  - Cut leading "um/uh" via word timestamps.
  - Punch-in of 1.08x scale on LLM-flagged emphasis words, max 1 per ~20 s. Use a hard cut-in or a ~150 ms ease, and reset at the next sentence or cut.
  - Music off by default. If enabled, set it ~-20 to -25 dB below dialogue (roughly 8-15% linear) with sidechain ducking. This is an engineering default, not a sourced figure.
  - No per-word SFX.

### Gaps
- No rigorous public data on jump-cut frequency, zoom frequency, or music level vs retention. No sourced dB figure for music under speech in short-form.

## 5. Endings and loops

### Takeaway
Clippers end hard on the payoff or punchline line, with no outro, end card or "follow for more" tail. Where possible, the last line flows back into the first, so the autoplay replay feels continuous and earns rewatches. Platforms haven't confirmed that loop count itself boosts distribution.

### Cited Findings
- A seamless loop is edited so the end runs into the start. The last words should lead logically into the first. A long pause, outro card, or visible jump back to the opening pose makes viewers notice the boundary. Comedy clips get replayed because the punchline lands better on a second view — [CapCut loop guide](https://www.capcut.com/create/seamless-loop-videos-continuity-techniques); [Webiano](https://webiano.digital/knowledge-base/creator-economy/short-form-video/seamless-loop/)
- CapCut notes the platform has not said loop count alone increases recommendation weight — [CapCut loop count](https://www.capcut.com/create/short-form-video-loop-count)
- vidIQ describes looping Shorts as a way to increase watch time — [vidIQ](https://vidiq.com/blog/post/double-youtube-watch-time-looping-shorts)
- On YouTube, auto-replay inflates watch-time metrics (metric artifact) — [AutoClip](https://autoclip.dev/blog/best-clip-length-for-each-platform)

### Inferences
- INFERENCE: End the clip within ~0.2-0.4 s after the last word of the payoff sentence. No fade-out, no end card, no lingering silence.
- INFERENCE: Prefer clip boundaries where the final sentence connects with the opening hook. The hook-teaser approach, opening on a line from later in the clip, naturally sets up a loop if the clip ends just after that line.

### Gaps
- No independent data quantifying rewatch lift from seamless loops vs hard endings.

## 6. Optimal clip length per platform

### Takeaway
There is no consensus. Vendor advice clusters around **20-60 s** for podcast clips. Buffer's 1.1M-TikTok dataset found longer videos (>60 s) get more reach and watch time. Reels and Shorts now allow up to 3 minutes.

### Cited Findings
- Buffer, 1.1M TikToks: median reach was 194 for 5-10 s, 302 for 30-60 s, and 432.5 for 1-10 min. Videos >60 s got 43.2% more reach than 30-60 s. Median watch time was 3.1 s for 5-10 s, 6.9 s for 30-60 s, and 11.3 s for 1-10 min. Some reported percentages are internally inconsistent — [Buffer](https://buffer.com/resources/longer-tiktoks-get-more-views-data/)
- Instagram Reels extended to 3 min (Jan 2025). YouTube Shorts extended to 3 min (late 2024). Vendor recommendations: TikTok 15-30 s; Reels 7-30 s or 25-40 s; Shorts 30-60 s. A 45-s clip at 60% completion beats a 15-s clip at 75% on total watch time. Suggested completion targets (unsourced): 65%+ for <30 s, 50%+ for 30-60 s — [AutoClip](https://autoclip.dev/blog/best-clip-length-for-each-platform); [AutoClip completion](https://autoclip.dev/blog/clip-length-vs-completion-rate-data); [Hootsuite](https://blog.hootsuite.com/how-long-should-a-social-media-video-be/); [Shortimize](https://www.shortimize.com/blog/video-length-sweet-spots-tiktok-reels-shorts)

### Inferences
- INFERENCE: Target 25-60 s by default: Shorts ≤ 60 s, Reels 20-45 s, TikTok 30-75 s. Allow up to ~90 s when a complete story needs it, and let the clip's natural payoff set the length rather than a fixed number.

### Gaps
- No platform-published or podcast-specific length data. Most figures come from vendor blogs.
