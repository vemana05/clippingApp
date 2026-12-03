# Hook Design (First 1-3 Seconds) for Short-Form Clips Cut From Podcasts, Streams and Long-Form Video

Research date: 2026-12-02. Most of the sources are clipping-tool vendors (Opus, Captions, Klap, CapCut) and marketing blogs. Very little of it is controlled data. Data-backed claims are labelled **[DATA]**, platform guidance **[PLATFORM]**, and practitioner opinion **[OPINION]**.

## 1. Hook formulas used by clippers and short-form experts

### Takeaway
There is wide agreement on one rule: the first spoken words must be the most provocative or interesting line in the clip, with no setup. That line can be a surprising claim, a contrarian "correction", a direct question, or the loudest and most reactive moment. Opus's analysis of 13.5M clips found "shock/surprise" openers were the most common hook in its high-performing clips, followed by direct questions and "intriguing promises." No source analysed specific clip pages (Rogan, Theo Von, Flagrant, DOAC, Hormozi) in a citable way.

### Cited Findings
- **[DATA, vendor, weak method]** In OpusClip's analysis of 13.5M clips, "shock/surprise" openers were the most common hook type among high-performing clips. Direct questions and "intriguing promises" came next. No percentages were given, and "performing" was not defined. — [Opus: 50 Video Editing Tips (13.5M clips)](https://www.opus.pro/blog/video-editing-tips)
- **[DATA, vendor]** Branded intros appear in only about 1% of clips, which Opus cites as evidence that you should never open on an intro or logo. — [Opus](https://www.opus.pro/blog/video-editing-tips)
- **[PLATFORM]** TikTok's Auction Ads Creative Tips says that over 63% of the videos with the highest CTR present the key message or product in the first 3 seconds. This applies to ads, and the finding is correlational. TikTok for Business also advises introducing the content proposition in the first 3 seconds. — [TikTok Auction Ads Creative Tips PDF](https://ads.tiktok.com/business/library/Auction_Ads_Creative_Tips.pdf); discussed at [houseofmarketers](https://houseofmarketers.com/importance-of-tiktok-ad-hooks-first-3-seconds/)
- **[OPINION]** Formula list for Shorts:
  - pattern interrupt: a contradiction, or starting mid-action ("I made more money after I stopped posting daily")
  - direct specific promise
  - question hook: specific and self-identifying, not generic
  - numbered hook
  - mid-action story hook: start in the middle of the moment, add context after
  - combinations such as "contradiction + promise"
  
  The source says to deliver the full hook within 2-2.5 seconds. — [Opus: YouTube Shorts Hook Formulas](https://www.opus.pro/blog/youtube-shorts-hook-formulas)
- **[OPINION]** For podcast clips:
  - The "correction" shape (common belief, then twist) is described as high-performing because it promises a payoff within about 4 seconds.
  - Cut list labels and lead-ins so the clip starts on the problem. In Async's example a clip went from 49s to about 42s and the hook landed in the first 3 seconds.
  - Podcast openings are built for listeners who already chose to stay. Social viewers are about to leave. — [Async: podcast repurposing](https://async.com/blog/podcast-repurposing)
- **[OPINION]** Most repurposed clips get stronger if you cut their first 5-10 seconds. — [Captions.ai: hook a repurposed clip](https://captions.ai/help/guides/creators/hook-repurposed-clip)
- **[OPINION]** If a clip opens with background explanation instead of the disagreement, question or surprising claim, viewers leave before the premise is clear. — [Klap: podcast clips for TikTok](https://klap.app/blog/podcast-clips-for-tiktok)
- **[OPINION]** CapCut's guidance is to open on the strongest clear statement, question or tension point. — [CapCut podcast clip editing](https://www.capcut.com/create/podcast-clips-for-social-media-long-form-editing)
- **[OPINION]** A clipping agency's tested framework uses a contrarian question or surprising claim within the first 2.5 seconds. Guides describe "open on the loudest, most reactive moment, then drop a captioned title bar" as a standard pattern. — summarised from [Verge Clips 2026 guide](https://vergeclips.com/blog/podcast-clipping-guide-2026), [Clipspeed](https://www.clipspeed.ai/blog/how-to-clip-podcast-highlights-short-form.html), [BlitzReels](https://blitzreels.com/blog/podcast-clips). These came via search synthesis, so the attribution of each point to a specific page is approximate.
- **[OPINION]** Fame (a podcast agency whose clients include DOAC-style shows) recommends contrarian or new-angle openers, e.g. "Something you may not know about Rolex is that they make over a million Rolex a year". It also recommends relatable personal story openers. — [Fame.so podcast clip guide](https://www.fame.so/post/ultimate-podcast-clip-guide)
- **[OPINION]** Buffer recommends combining three layers: visual, on-screen text and spoken audio. The spoken hook should be "quick, casual, and confident." Buffer warns against clickbait and against giving away the full answer in line one. — [Buffer: Anatomy of a Great Hook (Aug 2025)](https://buffer.com/resources/good-hooks/)
- An independent podcaster's test argued that Opus cannot detect emotional hooks and that manual moment selection still wins. This is a single opinion. — [The Podcast Host](https://www.thepodcasthost.com/recording-skills/can-opusclip-make-your-podcast-go-viral/)

### Inferences
- For the pipeline, the LLM's hook-selection prompt should rank candidate opening sentences by these types, in this order: (1) surprising or contrarian factual claim with a specific number or name, (2) emotionally charged or reactive moment (laughter, outrage, "no way"), (3) direct question that the clip answers, (4) bold opinion or "correction". It should reject sentences that are setup ("So, the thing is...", "Like I was saying...", list labels, "Great question").
- Hook sentences should be **self-contained**. They must make sense with zero prior context, with no unresolved pronouns ("he", "that", "it") whose referent comes earlier.

### Gaps
- I found no citable breakdowns of the specific hook styles of Rogan, Theo Von, Flagrant, DOAC or Hormozi clip pages, and no interviews with named top clippers about hook technique. Coverage of the clipping economy (TheWrap, NPR, Digiday, Tubefilter 2025-26) covers pay rates but not editing technique. — e.g. [TheWrap](https://www.thewrap.com/media-platforms/tv/creators-rise-of-clipping-explained/), [Digiday](https://digiday.com/media/the-case-for-and-against-clipping/), [NPR/KUOW](https://www.kuow.org/stories/the-clipping-economy-how-short-form-video-clippers-are-overrunning-the-internet). Context: clippers are paid $1-5 per 1K views, Kick's clipping program reportedly produced over 3B views in Sept 2025, and N3on paid more than $1.4M to 303 clippers over 5 weeks ([Tubefilter](https://www.tubefilter.com/2026/04/29/n3on-spending-millions-stream-clippers-tiktok-kick/amp/)).

## 2. Flash-forward teaser vs. starting on the strongest sentence; teaser length and clean cuts

### Takeaway
Both approaches are used, and no data compares them. The common opinion: if the clip's strongest line can sit naturally at the start, just start there. Use a flash-forward teaser only when the payoff comes late and the natural start needs setup. Recommended teaser length is about 1-3 seconds, i.e. "1-2 sentences where the energy hits hardest." I found nothing on sentence-boundary cutting, so the cutting rules below are engineering inferences.

### Cited Findings
- **[OPINION]** Cold-open method: cut a short preview from the clip's most engaging "hook moment" and prepend it. 1-2s suits a punchy flash cut on very short clips. About 3s is the "sweet spot" for most short-form. — [CNAPS Studio: Hook Teaser Cold Open tool](https://cnapsstudio.notion.site/Tool-Video-Editing-Hook-Teaser-Cold-Open-39af00afbadf80abb77fecf1a87d516c)
- **[OPINION]** "Clip 1–2 sentences from your long-form content where your energy, tone, or message hits the hardest. Use that as your short-form intro. Wrap it with a one-liner that teases what's still to come." — [Social Media Examiner](https://www.socialmediaexaminer.com/how-to-create-short-form-video-content-that-stops-the-scroll/)
- **[OPINION]** "Start with the punchline, then show a title card that promises the full story", called a context hook. — via search synthesis of [Verge Clips](https://vergeclips.com/blog/podcast-clipping-guide-2026) / [Clipspeed](https://www.clipspeed.ai/blog/how-to-clip-podcast-highlights-short-form.html). Attribution is approximate.
- **[OPINION]** One creator flashes a 0.3-second preview of the end result. No performance data was given. — [Opus Shorts hook formulas](https://www.opus.pro/blog/youtube-shorts-hook-formulas)
- **[OPINION]** If a good moment underperforms, re-cut the first 3 seconds before discarding it. Opus suggests exporting 3 versions of the opening and testing them on different days. — [Async](https://async.com/blog/podcast-repurposing); [Opus](https://www.opus.pro/blog/video-editing-tips)
- **[DATA, vendor]** Starting human speech within the first 3 seconds (vs. music-only) gave **+11.7% 3-second retention** on Facebook Reels. — [Emplifi Facebook Reels data (Mar 2026)](https://emplifi.io/resources/facebook-reels-data/). This supports starting on speech immediately, with no silent title card and no music-only intro.

### Inferences (engineering rules for the Whisper + LLM pipeline. These are not sourced, so treat them as design proposals)
- **Decide between teaser and no teaser per clip.** If the best hook sentence falls in the first ~3 seconds of the chosen range, or the range can be re-started at that sentence without losing meaning, skip the teaser and start the clip on that sentence. Use a teaser only when the payoff sits late (e.g. after 10s or more) and the clip needs its setup.
- **Teaser length.** Aim for 1.5-4s, one complete sentence, with a hard cap of about 5s or 15 words. If the best sentence is longer, ask the LLM for a shorter complete sentence or a clause that ends on strong punctuation.
- **Clean start (fixes failure a).** Snap the teaser start to the first word of a sentence. A word is a valid start if the previous Whisper word ends in `.?!` or there is a gap of 0.35s or more before it. The LLM should return the sentence **text**. The code should then fuzzy-match it to word timestamps and expand left to the nearest sentence start. It should never trust LLM-supplied timestamps. Strip leading fillers and conjunctions ("and", "so", "but", "like", "um", "you know", "I mean") only when the remaining words still form a sentence.
- **Clean end.** End on a word followed by `.?!` or by a gap of 0.3s or more. Add 120-250ms of tail padding so the last syllable isn't clipped. Add about 80ms of head padding, plus a short (~30-50ms) audio fade to avoid clicks.
- **Self-containment check.** Have the LLM verify that the teaser sentence has no dangling referent ("that's why he did it"). If it does, pick another sentence or include the previous sentence.
- **Don't spoil the full payoff.** Tease the provocative claim or reaction, not the full resolution. Buffer warns against giving away the full answer up front ([Buffer](https://buffer.com/resources/good-hooks/)).
- **Transition.** After the teaser, use a hard cut, optionally with a quick whoosh, a 2-4 frame flash, or a "rewind" cue, then the clip's natural start. The teaser should not appear again uninterrupted in a way that feels like a glitch. It is fine, and common, for viewers to hear the line again in context later.
- **Whisper punctuation is unreliable.** Combine punctuation with pause length. Optionally run a punctuation or sentence-segmentation pass over the transcript text before boundary detection.

### Gaps
- No A/B data found comparing "teaser + context" against "start at strongest line" for podcast clips.
- No published guidance on sentence-boundary detection for teasers.

## 3. On-screen text hooks: wording, length, font, case, placement, duration, safe zones

### Takeaway
Keep the text hook short: about 5-9 words, one or two lines. Use a bold sans-serif with high contrast (white on black or black on white bar). Show it in the first frame for at least 2-3 seconds. Many podcast clip pages keep it the whole clip as a "headline." Place it in the top band, **above the face and below the top UI margin**, never over the speaker's face, and inside safe zones. Safe-zone numbers come from third parties and conflict. A conservative cross-platform choice for 1080x1920 is to keep text roughly between y≈250 and y≈1300-1400 and x≈65 to x≈960.

### Cited Findings
**Length and wording**
- **[OPINION]** Recommended word counts vary: 5-9 words for an overlay title, 5-8 words for a text hook, and five words or fewer in a third guide. — via search synthesis of [Skeepers: writing text hooks](https://community.skeepers.io/blog/writing-text-hooks/), [faceless.so on-screen text](https://faceless.so/blog/on-screen-text-that-converts-for-short-video), [CapCut hooks](https://www.capcut.com/create/short-form-video-hooks). The attribution of each number to each site is approximate.
- **[OPINION]** Text overlays should reinforce the verbal hook and be "short, high-contrast, and on-screen for at least two seconds." — [Opus Shorts hook formulas](https://www.opus.pro/blog/youtube-shorts-hook-formulas)
- **[OPINION]** Put a text hook on the first frame for 2-3 seconds so viewers can read it while the audio starts. — [Captions.ai](https://captions.ai/help/guides/creators/hook-repurposed-clip)
- **[OPINION]** Each clip should make sense to someone who has never heard the show. Use brief overlays or captions that establish **who's speaking and why it matters**. — [Opus podcast shorts guide](https://www.opus.pro/blog/how-to-edit-podcast-shorts-like-a-pro-using-opus-clip-pc-mac)
- **[PLATFORM, tool]** Opus's "Auto headline" (formerly Auto hook) is a *short, one-line* overlay at the start of the clip that gives instant context. Font, size, weight, colours, corner radius and box width are configurable. No word limit or duration is published. — [Opus Help: Auto headline](https://help.opus.pro/docs/article/auto-headline)
- **[OPINION]** Buffer's text-hook examples rely on **specific tension**: "I doubled my income — and still felt broke," "My client ghosted me two hours before our launch." — [Buffer](https://buffer.com/resources/good-hooks/)

**Font, case, style**
- **[OPINION]** Bold, clean, readable fonts with strong contrast. No more than two fonts per frame. Make the hook bolder or larger than body captions. White text with a dark outline or shadow reads best over video. — search synthesis of [Skeepers](https://community.skeepers.io/blog/writing-text-hooks/), [faceless.so](https://faceless.so/blog/on-screen-text-that-converts-for-short-video), [Clipspeed TikTok guide](https://clipspeed.ai/blog/how-to-clip-podcasts-for-tiktok.html)
- **[DATA, vendor]** Captions appear in 80.2% of clips and animated captions in 78.6%. Only about 4.5% use dedicated text overlays (a separate hook overlay is uncommon). Opus advises placing captions in the lower third, clear of the bottom ~15%. — [Opus 13.5M clips](https://www.opus.pro/blog/video-editing-tips)

**Safe zones on 1080x1920. Third-party figures that conflict. No official TikTok organic spec found.**
| Platform | Top | Bottom | Left | Right | Source |
|---|---|---|---|---|---|
| TikTok | 108 px | 320 px (370 ads) | 60 px | 120 px | [AdaptlyPost 2026](https://adaptlypost.com/blog/social-media-safe-zones-2026-complete-guide) |
| TikTok (alt) | 240 px | n/a | n/a | n/a | [Socialync](https://www.socialync.io/tools/safe-zones/tiktok) |
| Instagram Reels | 210 px | 310 px | n/a | 84 px | [AdaptlyPost](https://adaptlypost.com/blog/social-media-safe-zones-2026-complete-guide) |
| Meta Reels **ads** (per Meta Ads Guide) | 14% ≈ 269 px | 35% ≈ 672 px | 6% ≈ 65 px | 6% ≈ 65 px | [admakeai](https://admakeai.com/free-tools/instagram-reels-safe-zone), [Billo](https://billo.app/blog/meta-ads-safe-zones); one guide says bottom 40% |
| YouTube Shorts | 120 px | 300 px (360 with description open) | n/a | 96 px | [AdaptlyPost](https://adaptlypost.com/blog/social-media-safe-zones-2026-complete-guide) |
| Cross-platform | central 900x1400 px | | | | [AdaptlyPost](https://adaptlypost.com/blog/social-media-safe-zones-2026-complete-guide) |
- Tools for checking: [Kapwing safe-zone overlay](https://www.kapwing.com/video-editor/tiktok/safe-zone), [Merginit checker](https://merginit.com/tools/safe-zone-checker/tiktok), [Remotion social safe zones](https://www.remotion.dev/elements/overlays/social-safe-zones/). Instagram does not publish pixel margins for organic Reels ([admakeai](https://admakeai.com/free-tools/instagram-reels-safe-zone)).

### Inferences (concrete render rules for the pipeline)
- **Placement (fixes "covers the face").** Do not overlay the title on the video. Use a **layout band**: a solid or blurred band at the top of the 1080x1920 canvas, with the cropped speaker video below it. Place the title in roughly y = 250-560 px. That clears the strictest top margin (Meta 14% ≈ 269 px; TikTok alt 240 px). Then run face detection on the cropped video and confirm the title's bounding box never intersects a face box. If it does, move the video down or shrink the title. Keep captions in the y ≈ 1150-1350 px zone, above the ~35% bottom UI.
- **Horizontal margins.** Use x from 80 to 960, which respects TikTok's 120 px right-side icon column. Centre-align.
- **Size and case.** Use a bold geometric or grotesk sans (e.g. Montserrat ExtraBold, Inter Black, TikTok Sans, Poppins Bold) at roughly 56-72 px cap size for 1080 width. Allow at most 2 lines, about 18-22 characters per line. Use sentence case or Title Case. Use ALL CAPS only for 1-2 emphasis words; full-caps sentences hurt legibility. Use one emphasis colour (e.g. yellow) on the key word or number. Allow no more than one emoji, or none.
- **Formatting sanitiser (fixes "weird formatting").** Enforce in code:
  - strip quotes, hashtags, and colons used as "Topic: subtitle"
  - remove trailing periods, and allow `?` or `!` only once
  - collapse whitespace and remove line breaks the LLM inserted
  - reject text containing emojis or markdown (`**`)
  - balance line breaks by pixel width, not character count
  - never leave a widow word alone on line 2
- **Duration.** Show the title in the first frame (t=0) for at least 3s. For podcast clip layouts, a persistent headline bar for the whole clip is common and keeps context for viewers who join mid-loop. This is an inference from the observed layout convention; I found no data source. Keep it static, with no animated entrance longer than ~150ms, so it is readable on frame 1.
- **Word count rule for the LLM.** Ask for 4-9 words with a hard max of 10 and 45 characters. Reject output that exceeds this and regenerate.

### Gaps
- No official TikTok or YouTube pixel spec for organic safe zones. All pixel numbers are third-party, and TikTok's UI changes often.
- No data on whether a persistent headline bar beats a 3-second title.

## 4. How popular "podcast clip" layouts handle the title

### Takeaway
I found no authoritative documentation. The observed convention (inference, uncited) is a 9:16 canvas with a **header band** (black, white, or blurred background) carrying a 1-2 line headline. Below it sits the cropped speaker video (single-speaker crop or stacked split-screen for two speakers), then captions in the lower-middle. A guest name or credential sometimes appears as a small lower-third or in the headline itself. Tools provide stacked split layouts with active-speaker tracking.

### Cited Findings
- Opus's "Split" layout stacks two speakers in panes so both are visible reacting. OpenClip offers a 9:16 split preset with active-speaker face tracking. An iOS "Podcast Clips: Split Screen" app offers top/bottom, side-by-side and 3-stack layouts. — [Opus podcast shorts guide](https://www.opus.pro/blog/how-to-edit-podcast-shorts-like-a-pro-using-opus-clip-pc-mac), [OpenClip split-screen template](https://openclip.app/for/tiktok-creators/split-screen-template), [App Store](https://apps.apple.com/us/app/-/id6777823854)
- A search for a white header bar plus title above the video found no ready template. The guidance found was to build it yourself as a rectangle and text at the top of a 9:16 canvas. — [Clipspeed TikTok guide](https://clipspeed.ai/blog/how-to-clip-podcasts-for-tiktok.html) (via search synthesis)
- Guides recommend "a bold title bar with a hook phrase," with room at the top so platform UI doesn't cover it. A title card should appear only when it clarifies the promise. — search synthesis of [BlitzReels](https://blitzreels.com/blog/podcast-clips), [Verge Clips](https://vergeclips.com/blog/podcast-clipping-guide-2026)
- Opus says overlays should establish who's speaking and why it matters. — [Opus](https://www.opus.pro/blog/how-to-edit-podcast-shorts-like-a-pro-using-opus-clip-pc-mac)

### Inferences
- Recommended pipeline layout for 1080x1920:
  - top 0-240 px: empty, or the band colour (UI zone)
  - 250-560 px: headline band text
  - roughly 560-1500 px: face-tracked video crop (or a two-pane stack)
  - 1150-1350 px: captions, overlaid on the lower part of the video, below the chin
  - bottom 1500-1920 px: band colour or blurred video, no critical content
- Name the speaker either in the headline ("Naval on why...") or as a small lower-third label (e.g. 32-36 px, "JOE ROGAN × ELON MUSK") just under the headline. Do not use both, to save vertical space.

### Gaps
- No sourced teardown of the layouts used by specific clip channels (Rogan, DOAC, Flagrant, Theo Von, Hormozi). The description above is an uncited observation and should be checked by sampling the channels manually.

## 5. What makes a text hook "meaningless" vs. effective

### Takeaway
Effective hooks are **specific and concrete**: they name a person, number, object or stake, open a gap the clip closes soon, and match what is actually said. Meaningless hooks rely on abstract hype words with no referent ("INSANE truth," "Mind-blowing revelation," "This changes everything") or promise something the clip doesn't deliver.

### Cited Findings
- **[OPINION]** "Curiosity is created by information gaps, not information": give just enough to make the gap worth closing. The curiosity gap works when the payoff arrives soon. — search synthesis of [Captions.ai blog](https://captions.ai/blog/video-hooks-how-to-write-a-scroll-stopping-opening), [vidIQ Shorts hooks](https://vidiq.com/blog/post/viral-video-hooks-youtube-shorts/)
- **[OPINION]** Buffer: avoid clickbait, and the hook should set up the value the content delivers. Don't be so vague you miss the window. Don't manufacture urgency. "Specificity keeps it believable." Use emotional specificity, e.g. "two hours before our launch". — [Buffer](https://buffer.com/resources/good-hooks/)
- **[OPINION]** Opus favours specific, measurable promises and specific, self-identifying questions over generic ones. — [Opus Shorts hook formulas](https://www.opus.pro/blog/youtube-shorts-hook-formulas)
- **[OPINION]** Fame example of a specific hook: "...they make over a million Rolex a year". — [Fame.so](https://www.fame.so/post/ultimate-podcast-clip-guide)

### Inferences (LLM prompt rules for the title card)
- **Must contain at least one concrete anchor:** a named person or role ("Ex-Navy SEAL", "Billionaire"), a number ("$40M", "3 years"), a specific object or place, or an explicit stake (lost, fired, arrested, quit, broke).
- **Banned vague words unless paired with a specific:** insane, crazy, shocking, mind-blowing, unbelievable, truth, secret, revelation, everything, nobody, this. Also ban "You won't believe", "Wait for it", "Watch till the end", and pure hashtags.
- **Templates that work for podcast/stream clips:**
  - `<Name> on why <specific claim>` (e.g. "Hormozi on why he'd never raise prices again")
  - `<Name/role> explains <specific thing>`
  - `"<5-8 word paraphrased quote>"` — <Name>
  - `<Role> reveals what <specific stake>` (e.g. "Ex-FBI agent reveals how he spotted liars")
  - `Why <specific surprising claim>?`
  - `<Name> didn't expect <specific reaction>`, used only if the reaction is shown
- **Faithfulness check:** every noun in the title must be supported by the transcript of that clip. Reject titles that make claims the clip doesn't contain.
- **Complement, don't duplicate:** the title should give the *context* (who and what topic) while the spoken hook gives the *provocation*. Repeating the spoken line verbatim as the title wastes the slot (inference).

### Gaps
- No controlled data comparing specific vs. generic text hooks for clips.

## 6. Retention numbers

### Takeaway
Reliable public numbers are scarce. The most concrete dataset is Emplifi's Facebook Reels analysis (speech in first 3s: +11.7% 3-second retention; text overlay: +5.1%; person visible: +3.6%). Widely repeated figures like "65% / 70% / 80% drop in 3 seconds" are unsourced. TikTok's 63% figure applies to ads.

### Cited Findings
- **[DATA, vendor, dataset size not disclosed]** Emplifi (Facebook Reels, published Mar 19, 2026):
  - speech starting within the first 3s vs. music-only: **+11.7%** 3-second retention
  - person visible ≥1s in the first 3s: **+3.6%**
  - text overlays overall: **+5.1%** (music-based Reels: +4%)
  - for speech-driven videos, text overlays showed *drops* at 10s and 30s (magnitude not captured)
  - vertical format: +9.1%; seamless loops: +9.4%
  - slow-paced start: about equal (no meaningful difference)
  
  — [Emplifi](https://emplifi.io/resources/facebook-reels-data/)
- **[PLATFORM]** TikTok: over 63% of the highest-CTR ad videos show the key message in the first 3s. — [TikTok Auction Ads Creative Tips](https://ads.tiktok.com/business/library/Auction_Ads_Creative_Tips.pdf)
- **[SURVEY]** Clutch surveyed 483 consumers. 55% say they will stop scrolling for a compelling hook. — [Clutch](https://clutch.co/resources/what-makes-viewers-watch)
- **[CITED STUDY]** 75% of people watch mobile video on mute (Digiday, via Buffer), which argues for on-screen text. — [Buffer](https://buffer.com/resources/good-hooks/)
- **[UNSOURCED/ANECDOTAL — do not rely on]**
  - "65% drop off within 3 seconds" ([Medium](https://medium.com/@techwithlandon/want-over-70-retention-on-your-short-form-videos-heres-how-to-do-it-5ce7bae94a43))
  - "70% decide within 3 seconds" (clip guides)
  - "80% gone in 3 seconds" ([Product Hunt post](https://www.producthunt.com/p/self-promotion/80-of-your-viewers-are-gone-in-3-seconds))
  - single-creator anecdotes of 2-second retention rising from 62% to 84% after a hook rewrite ([Telegram](https://t.me/s/HookConfessions/11))
  - Opus's "retest if 3-second retention is consistently below 60%" ([Opus](https://www.opus.pro/blog/youtube-shorts-hook-formulas))
  - the claim that "TikTok penalises losing more than 35% in 3s" is unconfirmed
- **[PLATFORM METRICS]** Instagram defines "Skip rate" as the share of viewers leaving within the first 3s. YouTube Shorts analytics shows "viewed vs. swiped away." No public averages were found. — via search synthesis ([Emplifi](https://emplifi.io/resources/facebook-reels-data/), [Shortimize](https://www.shortimize.com/blog/compare-watch-time-tiktok-vs-reels-vs-shorts))

### Inferences
- The Emplifi data supports two hook rules for talking clips: **start with speech at frame 0** (no silent title card, no music intro) and **show a face immediately**. The +5.1% text-overlay lift at 3s, combined with possible later drops in speech videos, suggests the text hook should be short and should not compete with captions for attention. This also argues for keeping the title in a separate band rather than on top of the video.
- Use the platform metrics (TikTok's first-2s/3s retention, YouTube "viewed vs swiped away", Instagram skip rate) as the pipeline's feedback signal to A/B test teaser vs. no-teaser and title templates.

### Gaps
- No public, large-sample, independent benchmark for 3-second swipe rates on TikTok, Reels or Shorts in 2024-2026.
- No data isolating the effect of a flash-forward teaser.
