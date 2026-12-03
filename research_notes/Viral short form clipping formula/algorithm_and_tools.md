# Short-Form Algorithms (TikTok, Reels, Shorts) and AI Auto-Clipping Pipelines (research as of Dec 2026)

Source-quality legend: **[OFFICIAL]** = platform/vendor primary source or a direct quote reported by reputable press; **[PRESS]** = reputable tech press; **[3P]** = third-party marketing blog or aggregator, often unverified and sometimes contradictory. Numbers marked [3P] should be treated as rules of thumb, not platform disclosures.

## 1. TikTok: which ranking signals matter, how test-batch distribution works, and benchmarks

### Takeaway
TikTok's official position (2020, still the canonical statement) is that strong interest signals, especially **finishing a longer video from start to end**, and interactions (likes, shares, comments) carry the most weight, and that follower count is **not** a direct factor. The leaked 2021 "Algo 101" doc puts this as a weighted sum of predicted likes, comments, playtime and plays. Exact completion thresholds for virality and the size of the test batch are **not** officially disclosed. Every number in circulation comes from third-party blogs and they disagree.

### Cited Findings
- **[OFFICIAL, June 18 2020]** TikTok Newsroom post "How TikTok recommends videos #ForYou" names its inputs as user interactions (likes, shares, accounts followed, comments, content created), video information (captions, sounds, hashtags) and device/account settings (language, country, device type). Device/account settings get less weight. — [TikTok Newsroom](https://newsroom.tiktok.com/en-us/how-tiktok-recommends-videos-for-you)
- **[OFFICIAL, 2020]** Weighting: "a strong indicator of interest, such as whether a user finishes watching a longer video from beginning to end" carries more weight than weak signals such as viewer and creator sharing a country. — [TikTok Newsroom](https://newsroom.tiktok.com/en-us/how-tiktok-recommends-videos-for-you)
- **[OFFICIAL, 2020]** "Neither follower count nor whether the account has had previous high-performing videos are direct factors." Diversity is "an important and intentional component" of the feed. — [TikTok Newsroom](https://newsroom.tiktok.com/en-us/how-tiktok-recommends-videos-for-you)
- **[PRESS, Dec 2021, leaked NYT doc]** "TikTok Algo 101" (TikTok confirmed it was authentic, describing it as written for nontechnical staff) gives a simplified scoring formula: Plike×Vlike + Pcomment×Vcomment + Eplaytime×Vplaytime + Pplay×Vplay. P = model-predicted probability, E = estimated playtime, V = how much the company values each action. "The recommender system gives scores to all the videos based on this equation, and returns to users videos with the highest scores." The stated top business goal is daily active users (retention plus time spent). — [DeepLearning.AI The Batch](https://www.deeplearning.ai/the-batch/what-makes-tiktok-tick); [Gizmodo](https://gizmodo.com/leaked-tiktok-doc-reveals-its-obvious-secret-to-an-addi-1848166901); [TechTimes](https://www.techtimes.com/articles/269024/20211206/tiktok-algo-101-leaked-document-tiktok-secret-algorithm-tiktok.htm). Caveat: the NYT never published the document, so the formula rests on secondhand reporting.
- **[3P, unverified]** Dash Hudson's 2025 benchmarks (5M videos) reportedly found that videos with >50% completion got 6.2x more distribution than those under 30%. Socialinsider 2025 reportedly puts median completion at 32% for brand accounts and 41% for creator accounts, with a 1.2% save rate for brands. Hootsuite 2025 reportedly found that videos with a save rate above 2% were 3.4x more likely to reach the FYP. — cited secondhand in [Hootsuite blog](https://blog.hootsuite.com/tiktok-algorithm/), [Darkroom](https://www.darkroomagency.com/observatory/tiktok-algorithm-guide-2026), [go-viral.app](https://www.go-viral.app/blog/tiktok-algorithm-2026/). None of these were verified against the original reports.
- **[3P, conflicting]** The claimed completion threshold for a "boost" varies: "60%+ ideal", "~70% completion plus 15–20% rewatch rate to clear the test pool", or "75–100%". — [beatstorapon](https://beatstorapon.com/blog/tiktok-algorithm-the-ultimate-guide/), [Creoviral](https://creoviral.com/blog/tiktok-algorithm-2025), [hashmeta](https://hashmeta.com/insights/how-tiktok-algorithm-works). These are unsourced rules of thumb.
- **[OFFICIAL-adjacent]** Creator Rewards "qualified views" reportedly require at least 5 seconds of watch, a viewer in an eligible country and one count per account, which makes the first 5 seconds a monetization threshold as well as a ranking one. — [tallyterms](https://tallyterms.com/blog/tiktok-creator-rewards-program-requirements), [tokconnect](https://tokconnect.com/guides/tiktok-creator-rewards-program/) (3P summaries of TikTok terms)

### Inferences
- An objective function for clips should approximate: P(watch to end) × length-adjusted watch time, plus P(share), P(comment) and P(like/save). "Finishes a *longer* video" means a 45–70s clip that people finish is worth more than a 12s clip that people finish, which supports targeting >60s clips when the content can hold attention (this also matches the Creator Rewards 1-minute minimum).
- Since follower count isn't a direct factor, new clip accounts can break out on a single clip. Each clip is judged on its own early-viewer response.
- Swipe-away in the first 2–3 seconds feeds directly into Pplay and playtime, so the opening seconds are the single most important part of the clip.

### Gaps
- No official TikTok figure exists for the initial test-batch size. The "200–500 viewers" figure is folklore, and I found no primary source for it.
- I found no primary source for a "2-second hold" metric. TikTok Studio shows retention curves and "watched full video" percentage, but no official benchmark.
- The current TikTok support page ("How TikTok recommends content") redirected to a page I couldn't render, so I couldn't quote 2025–26 wording.
- No verified dataset links a given completion percentage to virality.

## 2. TikTok policies affecting clip accounts (unoriginal content, Creator Rewards, adding originality)

### Takeaway
Creator Rewards requires original videos **over 1 minute**, and it excludes unoriginal or lightly edited reposts: other creators' watermarks, speed/filter/text-only edits, low-effort duets/stitches/reactions. Clip pages need substantive transformation to qualify, and much of the detail comes from third-party summaries of TikTok's rules.

### Cited Findings
- **[3P summaries of TikTok terms]** Eligibility: 18+, 10,000 followers, 100,000 views in the last 30 days, original videos longer than one minute. Reported RPM is about $0.40–$1.00 per 1,000 qualified views, and estimates vary widely. — [switcherstudio](https://www.switcherstudio.com/blog/tiktok-monetization), [makeviral](https://www.makeviral.ai/blog/tiktok-creator-rewards-program), [viewlify](https://viewlify.app/blog/tiktok-creator-rewards-program-requirements)
- **[3P]** Content flagged as unoriginal includes: material copied or slightly altered, other creators' watermarks, reposts changed only by speed/filters/text/stickers, minimal edits, split screens, "meaningless reactions", slideshows, and clickbait. Repurposing your own YouTube videos is also flagged without substantial editing or added value. — [socialboostdigital](https://socialboostdigital.com/blog/tiktok-creator-rewards-unoriginal-content-flag), [sirency](https://www.sirency.com/blog/tiktok-creator-rewards-program-eligibility), [postlabs](https://postlabs.ai/blog/tiktok-growth/tiktok-creator-rewards-program-payouts-rules-reality)
- **[3P, conflicting]** The For You view floor is usually cited as 1,000 FYF views, but EEA terms reportedly say 1,000 *qualified* views. — [tallyterms](https://tallyterms.com/blog/tiktok-creator-rewards-program-requirements)

### Inferences
- Ways clip pages typically add originality, consistent with the exclusions above: original voiceover or commentary, on-screen context/hook text written by the channel, editorial framing (title cards, chapters, combining moments), custom captions and B-roll. Raw re-uploads with only captions are high-risk.
- Clips must be at least 61s to earn Creator Rewards. Pipelines targeting TikTok monetization should bias toward 60–90s segments with a strong arc.

### Gaps
- I could not access TikTok's Creator Academy or Community Guidelines "unoriginal content" text directly. Verify the wording there.
- There is no official data on how far unoriginal content is down-ranked in FYF (as opposed to demonetized).

## 3. YouTube Shorts: ranking signals, length, reused/inauthentic content policy

### Takeaway
YouTube's Shorts team frames ranking as audience-driven ("the audience is the algorithm"). The creator-facing metric is **"viewed vs. swiped away"** (share of feed impressions where the viewer chose to watch). Since Oct 15 2024, Shorts can be **up to 3 minutes**. Since Mar 31 2025, "views" count every start or replay, and the old stricter count is called "engaged views". Clip channels face the **reused content** policy, which requires significant original commentary or value. The July 2025 "inauthentic content" rename targets mass-produced, repetitive channels.

### Cited Findings
- **[OFFICIAL]** "Any videos uploaded on or after [October 15, 2024] with a square or vertical aspect ratio up to three minutes in length will be categorized as Shorts." — [YouTube Help: Understand three-minute Shorts](https://support.google.com/youtube/answer/15424877?hl=en)
- **[OFFICIAL via secondary, Aug 23 2023]** In a Creator Insider Q&A, Todd Sherman (Shorts product lead) said "the audience is the algorithm" and described early views as exploratory: each Short goes first to a seed audience, then expands or stalls. — [Search Engine Journal](https://www.searchenginejournal.com/youtube-explains-how-shorts-algorithm-works/494953/); [Creator Insider video](https://www.youtube.com/watch?v=n3jsYK_-aRU)
- **[OFFICIAL via 3P]** YouTube Studio's "Shown in feed" and "Viewed vs. swiped away" metrics measure how many feed impressions turned into views. YouTube publishes **no target** for this metric. — [prepublish.ai](https://prepublish.ai/blog/viewed-vs-swiped-away-youtube-shorts), [everpop](https://everpop.app/blog/how-to-read-youtube-shorts-analytics)
- **[3P]** Benchmarks conflict: "top Shorts 70–90% viewed"; "~70%+ strong, under 30% means the hook is failing"; another guide calls exact thresholds folklore. — [Medium/Ershov](https://medium.com/@AlexanderErshov/youtube-shorts-getting-0-views-heres-exactly-why-and-how-to-fix-it-84202c3eb6b3), [1of10](https://1of10.com/blog/youtube-shorts-analytics/), [gyre](https://gyre.pro/blog/understanding-the-youtube-shorts-algorithm-a--guide)
- **[3P]** From March 31 2025, a Shorts "view" counts any start or replay with no minimum watch time, while "engaged views" (the stricter count) are used for YPP eligibility and monetization. YouTube reportedly said the counting change doesn't affect distribution. — [creatoressentials](https://www.creatoressentials.com/glossary/engaged-views/), [vidseeds](https://vidseeds.ai/blog/youtube-shorts-strategy-2026/)
- **[OFFICIAL via press, July 15 2025]** The YPP "repetitious content" guideline was renamed "inauthentic content", described by YouTube as "a minor update to our longstanding guideline". It targets mass-produced or repetitive content at the channel level. YouTube said the **reused content** policy (commentary, clips, compilations, reactions) was **not changed**: such content remains monetizable with significant original commentary or value. — [Search Engine Journal](https://www.searchenginejournal.com/youtube-targets-mass-produced-content-in-monetization-update/550337/), [PPC Land](https://ppc.land/youtube-clarifies-inauthentic-content-policy-changes/)
- **[3P, single source, unverified]** In July 2026 the monetization policies were reportedly restructured into sections such as "Generic or Repetitive", "Reused" and "Unsatisfying or Off-putting" content, with no "Inauthentic content" heading. There is also a report that 16 channels (~35M subscribers) were terminated in Jan 2026. — [channelterminated.com](https://channelterminated.com/demonetized/inauthentic-content/)

### Inferences
- For Shorts, the opening frame and line decide "viewed vs. swiped away", which acts as the gate to wider distribution. A clip pipeline should score and A/B the first 1–3s separately.
- Mass-producing near-identical clips from one source with templated captions is exactly what "inauthentic/repetitive" targets. Varying formats, adding commentary or context, and limiting per-source volume reduces channel-level risk.

### Gaps
- There is no official YouTube statement weighting completion vs. likes/shares for Shorts. I couldn't access the Creator Insider video transcript.
- The July 2026 policy restructure is unverified against YouTube Help.

## 4. Instagram Reels: Mosseri's ranking statements, originality rules, length

### Takeaway
Mosseri (Jan 2025) named **watch time, likes and sends (DM shares)** as the top signals and told creators to track **average watch time, likes per reach and sends per reach**. Sends matter more for reaching non-followers. Since April 2024 Instagram replaces duplicate reposts with the original in recommendations, and in April 2026 it went further, making repost-heavy aggregator accounts effectively ineligible for recommendations unless they remix or credit. Reels can be up to 3 minutes (Jan 2025).

### Cited Findings
- **[OFFICIAL quote via 3P, Jan 2025]** Mosseri named watch time, likes and sends as the most important ranking signals. Likes are "slightly more important for connected content, and sends are slightly more important for unconnected content". Metrics to watch: average watch time, likes per reach, sends per reach. — [dataslayer](https://www.dataslayer.ai/blog/instagram-algorithm-2025-complete-guide-for-marketers), [kompozy](https://kompozy.io/news/instagram-mosseri-ranking-signals-guidance), [zoomsphere](https://www.zoomsphere.com/blog/instagram-algorithm-2026-what-actually-gets-reach)
- **[3P, unverified]** The widely repeated "sends are worth 3–5x a like" has no primary Mosseri source. One source notes Mosseri has said Instagram focuses "way less on watch time" than competitors. — [blckalpaca](https://blckalpaca.at/en/knowledge-base/social-media/social-media-algorithms-distribution/instagram-algorithm-2026), [creatorflow](https://creatorflow.so/blog/instagram-algorithm/)
- **[PRESS, Apr 30 2024]** Instagram's ranking update favors smaller, original creators: when it finds two or more identical pieces of content it recommends only the original, but it won't replace content that has been significantly changed. Repost labels link back to the original creator. — [TechCrunch](https://techcrunch.com/2024/04/30/instagram-is-updating-its-ranking-systems-to-surface-more-content-from-smaller-original-creators); [Engadget](https://www.engadget.com/instagrams-algorithm-overhaul-will-reward-original-content-and-penalize-aggregators-130018977.html)
- **[PRESS, Apr 30 2026]** A new crackdown on aggregators covers Reels, photos and carousels. Instagram looks at an account's output over a month, and if most of it is reposted the account is effectively invisible in recommendation surfaces like Explore. Mosseri said aggregators can keep reach by remixing or crediting original creators. — [TechCrunch](https://techcrunch.com/2026/04/30/instagram-restricts-reach-of-content-aggregators-in-new-crackdown/), [PetaPixel](https://petapixel.com/2026/04/30/new-instagram-policies-target-reposted-content/), [MediaPost](https://www.mediapost.com/publications/article/414773/instagram-algorithm-update-deprioritizes-unorigina.html)
- **[PRESS, Apr 2022]** Earlier Mosseri statement: creators who make something from scratch deserve more credit than those who reshare. — [TechCrunch 2022](https://techcrunch.com/2022/04/20/instagram-ranking-system-recommend-original-content/)
- **[OFFICIAL via press, Jan 2025]** Reels extended from 90 seconds to 3 minutes. Mosseri said 90s was "too short for those who want to share longer stories". — [Storyboard18](https://www.storyboard18.com/digital/instagram-extends-reels-to-three-minutes-and-updates-profile-layout-54043.htm), [Marketing Dive](https://www.marketingdive.com/news/instagram-reels-tips-3-minutes-unfiltered-nyc/742335/)
- **[3P, disputed]** Mosseri's Dec 31 2025 year-end memo is described by one blog as favoring "raw, real human" content over AI, and by another as committing only to labeling, verification and originality ranking. — [keywordseverywhere](https://keywordseverywhere.com/news/instagram-algorithm-updates/), [posteverywhere](https://posteverywhere.ai/blog/how-the-instagram-algorithm-works)

### Inferences
- For Reels, optimize "send-worthiness": moments that viewers would DM to a specific friend (relatable, surprising, useful, funny). That is the main lever for non-follower reach.
- Clip accounts on IG must transform heavily (commentary, edits, combined moments) and credit/tag the original creator. Identical reposts of a clip another account already posted will lose to the original.

### Gaps
- No official weights or thresholds for watch time and sends.
- I could not confirm the exact text of the Dec 2025 memo.

## 5. AI clipping tools: pipelines, selection/scoring, framing, captions

### Takeaway
All the major tools share the same broad pipeline: **ASR transcript → LLM/ML segmentation into candidate clips → a per-clip "virality" score → 9:16 reframing via face/active-speaker tracking → animated word-level captions (plus emojis/B-roll) → scheduling**. Vendors disclose little about how scoring works internally. Opus Clip's score is described as hook + flow + value + trend (0–99). Its predictive accuracy is weak in independent tests.

### Cited Findings
- **[OFFICIAL vendor]** Opus Clip assigns each clip a Virality Score (0–99) based on hook, flow and trend fit. — [OpusClip AI viral clip maker](https://www.opus.pro/tools/ai-viral-clip-maker)
- **[3P citing Opus help center]** The score is built from four judgements: **hook, flow, value, trend**. — [Autoposting.ai](https://autoposting.ai/blog/opus-clip-review) (help article not directly accessed)
- **[3P, conflicting]** Reviewers list varying score inputs: hooks, pacing, topic shifts; or pacing, caption density, topic interest, emotional impact; or opening-hook clarity, topic-transition density and historical performance. The score is computed on the clip in isolation, with no account audience, posting time or platform trend context. — [artificial-intelligence-wiki](https://artificial-intelligence-wiki.com/ai-for-content-creators/ai-image-and-video-generation/opus-clip-viral-score-explained/), [scalereach](https://www.scalereach.ai/blog/opus-clip-review)
- **[3P test]** In a 30-clip test, the best-performing clip scored 64 and the worst scored 87. Other reviewers saw low-scored clips go viral. The consensus is that the score is a ranking aid, not a prediction. — [scalereach](https://www.scalereach.ai/blog/opus-clip-review), [ssemble](https://www.ssemble.com/blog/opus-clip-review-2026)
- **[3P]** Opus Clip's virality score is reportedly paywalled (not on the free plan). ClipAnything is described as clipping from any public video URL, and I found no detail on its scoring. — [ssemble](https://www.ssemble.com/blog/opus-clip-review-2026), [vidpal](https://www.vidpal.ai/blog/opus-clip-review)
- **[OFFICIAL vendor]** Klap: virality score, active-speaker reframing and animated captions on every clip, with finding, reframing, captioning and scheduling in one flow. — [Klap alternatives page](https://klap.app/alternatives)
- **[3P]** Vizard: viral score 0–10 **with a written reason**, speaker auto-focus, 9:16/1:1/16:9 output, scheduler. Submagic is primarily a caption/animation tool; long-form clipping is a paid add-on and it has only per-speaker caption colours (no multi-speaker layout). Riverside Magic Clips works on full recordings and uploads, is strong when multi-track recording is used, and weaker at post-hoc multi-speaker handling. Eklipse is built for gaming streams. — [whipscribe comparison](https://whipscribe.com/tools/clipping) (competitor-authored), [jupitrr](https://jupitrr.com/best/ai-video-clipping-tools), [overlap.ai](https://overlap.ai/blogs/best-ai-video-clipping-tools-2026)
- **[3P]** Klap is described as having cleaner crops and 4K export. Opus is described as the most complete option for multi-hour podcasts, with a six-platform scheduler. — [reap.video](https://reap.video/blog/best-ai-clipping-tools), [whipscribe](https://whipscribe.com/tools/clipping)

### Inferences
- The scoring dimensions worth copying are hook strength, narrative flow/self-containedness, value/payoff, trend/topic relevance, plus a **written rationale** per clip (as Vizard does), which makes human review and debugging easier.
- Because isolated-clip scores correlate poorly with outcomes, a pipeline that calibrates its scorer on the account's **own** posted-clip analytics (retention, viewed-vs-swiped, sends) should beat a generic score.

### Gaps
- I found no technical documentation for Munch, Descript (clip feature), Captions, Spikes Studio or StreamLadder in this session.
- No vendor discloses the models or prompts behind its scoring.

## 6. Known weaknesses of AI clippers, and what expert human clippers do better

### Takeaway
The recurring complaints are **hit-or-miss clip selection (often only ~10–15% usable)**, **clips that start mid-thought or after the setup** (the hook lands mid-sentence or context is lost), and **reframing that drifts or locks onto the wrong subject** with multiple speakers or screen shares. Evidence is anecdotal (G2, Trustpilot, review blogs). I found no systematic study.

### Cited Findings
- **[User review, G2]** On Opus Clip: "really hit or miss. If it generates 20 clips, maybe two or three are ready to go"; the reviewer checks for things like whether the framing is centered. — [G2 OpusClip](https://www.g2.com/products/opusclip)
- **[3P aggregator]** The most common Opus complaint is inconsistent selection, with clips cutting off mid-thought or stripping the context that made a moment work. — [checkthat.ai](https://checkthat.ai/brands/opusclip/reviews)
- **[3P test]** A clip started about 3 seconds into the thought rather than before it, so the hook landed mid-sentence. — [aitoolblaze](https://aitoolblaze.com/blog/opusclip-review-2026)
- **[3P]** Auto-reframe drifts or locks onto the wrong subject on multi-person and screen-share footage, so clips need manual review. — [autoposting.ai](https://autoposting.ai/blog/opus-clip-review)
- **[User reviews, Trustpilot]** Vizard complaints are mostly about reliability and billing, plus background music cutting off abruptly when an outro is appended. — [Trustpilot Vizard](https://se.trustpilot.com/review/vizard.ai)

### Inferences
- Pipeline fixes implied by these complaints: snap clip boundaries to sentence/thought boundaries (ASR word timestamps plus punctuation), require the setup to be inside the clip or recreate it with a text/voice hook, run a "self-contained? does it make sense cold?" LLM check, and use diarization plus per-shot active-speaker detection with a fallback layout (split screen or wide shot) when confidence is low.
- What expert human clippers do (from general practice, not sourced here): reorder or cold-open with the payoff, cut dead air, combine non-contiguous lines, and write a custom on-screen hook. These are the "transformation" steps that also help with platform originality rules.

### Gaps
- I found no Reddit threads with direct, quotable clipper workflows in this session, and no quantitative study of AI vs. human clip performance.

## 7. Open-source projects and papers worth borrowing from

### Takeaway
Several open-source repos copy the commercial pipeline and expose their scoring designs. The most useful academic work is **Rhapsody** (2025), which trains podcast highlight detection on YouTube's **"most replayed" graph** as ground truth. That is a strong idea for building a calibration or evaluation dataset.

### Cited Findings
- **OpenShorts (MIT):** Gemini or a local OpenAI-compatible LLM ranks the transcript plus scene boundaries to pick 3–15 moments of 15–60s, each with a virality score. It also does face tracking, subtitles and dubbing. The repo warns that Ollama's default 4096-token context silently truncates long transcripts. — [GitHub openshorts](https://github.com/mutonby/openshorts)
- **clipgen:** Prompt profiles for VODs and podcasts give a virality score from 1–10, written to a per-clip JSON sidecar with the AI's reasoning. — [GitHub clipgen](https://github.com/gnilobaiter/clipgen)
- **ViralClip:** Hook, engagement, value and shareability subscores, combined into a 0–100 score. — [GitHub viralclip](https://github.com/VictorCodexKing/viralclip)
- **ClipForge:** A deterministic, transparent weighted sum of multimodal features (audio cues, OCR, emotion, face reactions, scene cuts, hook, emotional payoff, quotability) instead of a single LLM number. It also does 9:16 face-tracked reframing and karaoke captions. — [GitHub clipforge](https://github.com/Benniako/clipforge)
- **publikclip/terraclip:** "Auditable" virality scoring that discounts LLM humor scores when no laughter is detected in the audio, plus calibration against Instagram outcomes. — [GitHub publikclip-terrabyte](https://github.com/TerraByte-Dev/publikclip-terrabyte)
- **Niche-Podcast-Clipper:** Fully local, with Whisper for ASR and Flan-T5 scoring windows on virality, hook strength, emotion and quotability. — [GitHub](https://github.com/spark-369/Niche-Podcast-Clipper)
- **[Paper] Rhapsody (arXiv 2505.19429, 2025):** First study of podcast highlight detection. It uses about 13K YouTube podcast episodes labelled with YouTube's replay graph and frames the task as segment-level binary classification. The best model was a fine-tuned Llama using HuBERT audio features (audio + text beat text-only). — [arXiv](https://arxiv.org/html/2505.19429)
- **[Paper] SVHighlights / TF-SELECTOR (arXiv 2606.06926, 2026):** Training-free pipeline: split into segments, a VLM describes each segment, then an LLM scores saliency (sports domain). — [arXiv](https://arxiv.org/html/2606.06926v2)
- **[Paper] HIPPO-Video (arXiv 2507.16873, 2025):** LLM-simulated watch histories for personalized highlighting. — [arXiv](https://arxiv.org/pdf/2507.16873)

### Inferences
- Borrowable design: (a) an LLM proposes candidates with sub-scores plus a rationale; (b) multimodal corroboration (laughter, vocal energy, face reaction) adjusts LLM scores; (c) calibrate weights with the account's own outcomes; (d) use the YouTube "most replayed" heatmap of the *source* video as a prior or label when available. This is the Rhapsody insight, and it's cheap to exploit.
- Watch context limits when sending full podcast transcripts to local LLMs (OpenShorts warning). Chunk with overlap.

### Gaps
- I didn't extract actual prompt text from any repo. Inspect clipgen and OpenShorts source files for prompt wording.
- I found no paper specifically evaluating LLM-picked podcast clips against real short-form platform performance.
