# Segment Selection: How to Pick Which Part of a Long Video Becomes a Viral Short

Scope: talking-head, podcast, stream and interview source material. The goal is a rubric an LLM can apply to a timestamped Whisper transcript to pick 30-60s segments. Research ran on 2026-12-02. Most sources are vendor blogs (OpusClip, Descript, Fame, ClipSpeed), which have a commercial interest. Independent data comes from three places: academic papers (Rhapsody/COLM 2025, Spotify/ACL Industry 2025), OpusClip's own large-sample production data (correlational), and Buffer/Socialinsider platform length studies.

## 1. What types of moments go viral as clips?

### Takeaway
No source ranks moment types with rigorous evidence. Practitioner guides agree on a short list: counter-intuitive insights or strong claims, personal stories with stakes, emotional peaks (laughs, surprise, vulnerability), and immediately usable advice. OpusClip's 2026 production data adds a surprise: "serious/thought-provoking" expert content is the most common viral tone, not comedy. Guest fame is an outside factor that dominates everything else.

### Cited Findings
- **OpusClip production data (13.5M+ clips, Jan-Mar 2026, correlational).** The most common tonal fingerprint in the viral tier is "serious and professional + thought-provoking" at 25.7%. Conversational delivery appears in 59.4% of clips. "Expert Explainer" is the most frequent storyline (2,626 clips). "Story-setup" openers were the *lowest-performing* hook type. "Project & Product Showcase" hooks averaged about 2x the views of the lowest hook type. The author notes it is "correlation, not causation." — [OpusClip, Anatomy of a Viral TikTok 2026](https://www.opus.pro/blog/anatomy-of-a-viral-tiktok-2026)
- **Fame (podcast clip agency) lists the moments that work** as: thought-provoking insights that challenge popular opinion (a new angle on a familiar topic), relatable personal stories (growth, investing, selling) that open with a cliffhanger-style line, and "bold claims, surprising facts, and strong opinions." Its value test is "a laugh, advice viewers can use immediately, or real vulnerability." This is opinion, not data. — [Fame, Ultimate Podcast Clip Guide](https://www.fame.so/post/ultimate-podcast-clip-guide)
- **Descript lists** self-contained moments, original insights or practical advice from guests, laughter peaks, and moments that fit the show's identity. Opinion. — [Descript, How to choose clips](https://www.descript.com/blog/article/how-to-choose-clips-for-social-media)
- **ClipSpeed's GPT-4o rubric** weights an "emotional peak" (laughs, surprises, revelations, strong reactions) at 25% and "quotability" (memorable lines, punchlines) at 10%. No validation. — [dev.to / ClipSpeed](https://dev.to/kyle_clipspeedai/how-i-used-gpt-4o-to-score-video-clips-for-virality-with-prompt-engineering-5hho)
- **Spotify's production LLM preview prompt** asks for segments that "evoke emotion" and "provide value" and that match the episode's central theme. — [Spotify, arXiv 2505.23908](https://arxiv.org/html/2505.23908v1)
- **Guest fame is an outside factor.** Nathan Barry argues that viral podcast moments usually depend on "a wildly famous person on one of the most popular podcasts." Opinion. — [Nathan Barry](https://nathanbarry.com/podcasting/)
- **Genre affects how hard detection is.** In the Rhapsody benchmark, fine-tuned models did best on Comedy, and LLM methods did worst on News & Politics. — [Rhapsody, arXiv 2505.19429](https://arxiv.org/html/2505.19429v2)

### Inferences
- A rough evidence ranking for the moment categories, from strongest support to weakest:
  1. Insight / strong or counter-intuitive claim / "expert explains a surprising thing" (supported by OpusClip data and every guide).
  2. Emotional peak: genuine laughter, surprise, vulnerability or confession (supported by every guide and rubric).
  3. A personal story with stakes and a payoff. Guides support it, but OpusClip data shows slow "story-setup" *openings* underperform, so the story has to be entered close to the tension.
  4. Actionable advice.
  5. Name drops / celebrity gossip and arguments / disagreements. These are mentioned only implicitly (as "strong opinions" and "fame"). I found no data.
- The current pipeline over-weights "funniness" and loudness. The 2026 data suggests "thought-provoking" content is at least as common among winners, so the rubric should score *interestingness* (novelty, stakes, surprise) and not only humor.

### Gaps
- No source ranks hot takes, confessions, arguments, gossip, "wait for it" moments and the other categories against each other with view data.
- Nothing I found was specific to Reddit clipper communities. The Whop/Content Rewards guides found were index pages without selection data.

## 2. Structure of a good clip and ideal length

### Takeaway
Every source converges on the same structure: open on a complete, arresting sentence (no warm-up), deliver one complete idea, and end on a clean stop or a strong line. The length data conflicts. OpusClip's clip data favors about 15-60s (the viral-tier median is 41s), while Buffer's whole-platform TikTok data favors longer than 60s for reach. For clips cut from long-form, 30-60s is the defensible target, with a tolerance of about 15-90s.

### Cited Findings
- **OpusClip clip lengths.** The overall median is 50s. The viral tier (top 10% by views) has a median of 41s, which is 18% shorter. The 15-30s bucket is overrepresented in the viral tier and the 60-90s bucket is underrepresented. The FAQ also says 30-60s is overrepresented. The viral-tier p90 is 179s. — [OpusClip 2026](https://www.opus.pro/blog/anatomy-of-a-viral-tiktok-2026)
- **Buffer (1.1M TikToks, March 2025, via secondary coverage).** 86% of TikToks are under 60s, but content over 60s gets 43.2% more reach and 63.8% more watch time. Buffer cautions that length "isn't necessarily the determining factor." — [Buffer](https://buffer.com/resources/longer-tiktoks-get-more-views-data/); [eMarketer](https://www.emarketer.com/content/longer-tiktoks-perform-better-new-opportunities-advertisers). (The numbers come from secondary summaries and were not verified on the original page.)
- **Socialinsider.** Videos around 30s have the highest engagement rate, and 2-3 minute videos get the most views. — [Socialinsider](https://www.socialinsider.io/blog/how-long-are-tiktok-videos/)
- **Spotify's production previews** target about 1 minute (the LLM averaged about 62s). Post-processing trims to the last complete sentence that starts within one minute. The prompt requires an "engaging introduction," starting and ending "on complete thoughts," and "exclude ads." — [Spotify, arXiv 2505.23908](https://arxiv.org/html/2505.23908v1)
- **Fame.** The first 5 seconds decide retention. A strong hook with nothing behind it fails. "If it needs more than a minute to make the point, it usually isn't the right clip." — [Fame](https://www.fame.so/post/ultimate-podcast-clip-guide)
- **High-scoring OpusClip clips "started on a complete, arresting sentence."** "Flow" means a single idea that starts and finishes inside the clip, and fragments of a longer argument scored lower. — [Marc Andrews review](https://marcandrews.com/?p=6263); OpusClip help center defines Flow as "moves logically between sections and ends satisfactorily" — [OpusClip Help](https://help.opus.pro/docs/article/virality-score)
- **Captions.** 80.2% of viral-tier clips use burned-in captions (packaging rather than selection, but relevant). — [OpusClip 2026](https://www.opus.pro/blog/anatomy-of-a-viral-tiktok-2026)

### Inferences
- Conflict note: Buffer measures *all* TikToks, mostly native creator content. OpusClip measures *repurposed clips*, which is the closer analogue to this pipeline. For clips from long-form, the OpusClip finding (shorter wins, 60-90s underperforms) is more applicable.
- Practical rule: aim for 25-55s and allow up to about 75s only if the story arc truly needs it. Never pad to reach a length.
- Structure for the LLM, in order: HOOK (the first sentence is a claim, question, number or tension-loaded line that makes sense on its own) → TENSION/BODY (one idea, no tangents) → PAYOFF (a punchline, reveal, conclusion or quotable line). Cut immediately after the payoff, with no trailing "yeah, so anyway."
- The finding that "story-setup openers underperform" implies the start time should be moved forward to the first tension line, even if that drops some setup. The caption or text overlay can supply missing context.

### Gaps
- I found no rigorous 2025-2026 per-platform length study for Reels or Shorts (one search was rate-limited). No retention-curve data is broken down by clip structure.

## 3. What clippers explicitly avoid

### Takeaway
They avoid anything that needs outside context (inside jokes, references to earlier parts of the show, fragments of a longer argument), slow or warm-up intros, ads and sponsor reads, awkward endings mid-thought, and padding clip counts with weak moments.

### Cited Findings
- **Descript avoids** clips needing long setup, inside jokes as the main hook, provocative lines pulled out of context, and chasing micro-trends. Its self-containment test asks four things: does it make sense to someone who hasn't heard the episode, does it deliver value alone, does it represent the show, and would it stop your scroll? — [Descript](https://www.descript.com/blog/article/how-to-choose-clips-for-social-media)
- **Spotify's prompt** explicitly excludes ads and requires complete thoughts at both boundaries. — [Spotify, arXiv 2505.23908](https://arxiv.org/html/2505.23908v1)
- **Fame warns against** padding a quota with weak moments ("lowers average performance and trains the algorithm to show your content less"), giving away the payoff in the post text, and clips over 60s. — [Fame](https://www.fame.so/post/ultimate-podcast-clip-guide)
- **OpusClip failure modes from tests.** Of 76 clips, about 62% were publishable, about 25% needed edits and about 13% were unusable. Reported issues were awkward endings, missing quiet or slow-building or context-dependent moments, and hook detection that "favors loud words, emotional tone, and keywords." One Reddit user said the tool suggests decent sections "but misses the best ones." — [BIGVU test roundup](https://bigvu.tv/blog/opus-clip-tested-2026-where-ai-wins-40-percent-discard/)
- **ClipSpeed reports GPT-4o struggled** with purely visual humor, dialogue-less reaction shots, and jargon-dense segments. — [dev.to / ClipSpeed](https://dev.to/kyle_clipspeedai/how-i-used-gpt-4o-to-score-video-clips-for-virality-with-prompt-engineering-5hho)
- **Rhapsody found a strong replay bias** on the first segment of episodes (intros), which it had to correct. — [Rhapsody](https://arxiv.org/html/2505.19429v2)

### Inferences
- Hard filters before scoring:
  - Drop sponsor or ad reads (keywords: "sponsored by," "use code," "link in description," "promo").
  - Drop intros and outros ("welcome back," "subscribe," "that's all for today").
  - Drop segments whose first sentence contains an unresolved pronoun or back-reference ("he," "that," "like I said," "going back to," "as we discussed") without its referent inside the clip.
  - Drop segments that end mid-sentence or on a filler word.
- The BIGVU finding directly mirrors this pipeline's failure. Loudness and keyword signals pick "loud" moments, not the best ones, so these signals should be demoted to tie-breakers.

### Gaps
- I found no quantified data on how much each failure type (needing context versus a slow intro) reduces views.

## 4. How top clippers find moments fast, and how reliable each signal is

### Takeaway
Audience-behavior signals (the YouTube most-replayed heatmap, Twitch chat spikes, laughter) are the most commonly used, but they are noisy and only point to *where* to look. The best text-only model in research reaches about 0.2 F1 at predicting replay peaks, and zero-shot LLMs barely beat random. Treat these signals as candidate generators. A human or LLM still has to judge self-containment and arc.

### Cited Findings
- **Most-replayed as ground truth (Rhapsody, 13K podcast episodes).** The heatmap gives 100 segment scores. Highlights (peaks above 0.5, at most 20) make up about 5% of segments. Text-only hit rate / F1: random 0.220/0.039, GPT-4o zero-shot 0.265/0.057, Gemini zero-shot 0.327/0.065, fine-tuned Llama 1B 0.452/0.163, and fine-tuned Llama with HuBERT audio 0.490/0.197. Audio helped only when fine-tuned. — [Rhapsody, arXiv 2505.19429](https://arxiv.org/html/2505.19429v2)
- **Heatmap availability.** It needs roughly 50K+ views (per scraper vendors, unverified), may be missing on videos with manual chapters, and values are relative to the top segment. — [vidIQ](https://vidiq.com/blog/post/most-replayed-scenes-youtube-video/); [Apify scraper](https://apify.com/karamelo/youtube-most-replayed-scraper-heatmap-extractor)
- **OpusClip's workflow** treats heatmap peaks as the clip list and uses the AI score only to break ties (vendor). — [OpusClip](https://www.opus.pro/mcp/inspiration/clip-the-exact-moments-your-viewers-rewatch-most)
- **Twitch chat.** Academic work predicts highlights from chat reactions (Fu et al., EMNLP 2017). Common heuristics bin chat in 10s buckets and flag peaks above about 2x the median, then start the clip about 30s *before* the spike because chat lags the moment (a vendor heuristic). The Helix API does not expose VOD chat. — [Fu et al. EMNLP 2017](https://aclanthology.org/D17-1102/); [dev.to chat velocity](https://dev.to/devil_scrapes/charting-twitch-chat-velocity-hype-curve-analysis-for-esports-vods-5fbc); [OpusClip chat](https://www.opus.pro/mcp/inspiration/clip-the-moments-your-live-chat-exploded)
- **Emotes make up about one third of unique tokens on Twitch** and summarize viewer reactions. — [Twitch blog](https://medium.com/twitch-news/using-chat-emotes-as-signals-for-content-themes-13c31d4a0f74)
- **Laughter / volume spikes.** One host scans the timeline for volume spikes as a laughter proxy (anecdote). — [Descript](https://www.descript.com/blog/article/how-to-choose-clips-for-social-media)
- **Yield.** A 3-hour interview yields about 5-10 strong candidates (vendor estimate) — [AutoClip](https://autoclip.dev/blog/how-to-clip-podcast-highlights). Fame's baseline is 3-5 clips per episode — [Fame](https://www.fame.so/post/ultimate-podcast-clip-guide).

### Inferences
- Heatmap peaks mark the *payoff* moment (people rewind to rewatch a punchline or number). Expand backward to find the hook and setup rather than centering the window on the peak.
- The same applies to chat spikes and laughter: they lag the moment. Look 10-30s earlier for the setup.
- Use 5-10 picks from a 1-3 hour source as a quality ceiling. Forcing more clips lowers average quality.
- Comment timestamps: I found no reliability data, but they are conceptually similar to replay peaks (explicit audience pointers).

### Gaps
- I found no reliability study for comment timestamps or YouTube chapters as clip signals. The arXiv paper predicting most-replayed for vlogs (2309.06102) was not read in full.

## 5. How AI clipping tools describe their selection criteria

### Takeaway
OpusClip is the only major tool with a published rubric: Hook, Flow, Value and Trend, combined into a 0-99 score. The weighting is not public, and independent tests show the score does not predict real performance. Other tools describe similar ideas loosely (emotional peaks, topic completeness, speech patterns).

### Cited Findings
- **OpusClip help center definitions.** *Hook*: does the intro grab attention and relate to the main topic? *Flow*: does it move logically and end satisfactorily? *Value*: is it useful, emotionally resonant, building personal connection? *Trend*: does it match current trends or audience interests? The score runs 0-99. — [OpusClip Help](https://help.opus.pro/docs/article/virality-score)
- **The score does not predict views.** In a 76-clip test, the best performer scored 64 and the weakest scored 87. — [BIGVU](https://bigvu.tv/blog/opus-clip-tested-2026-where-ai-wins-40-percent-discard/). The reviewer's correlation with views is "unproven" — [Marc Andrews](https://marcandrews.com/?p=6263). OpusClip itself advises using the score to sort, not to pick winners — [OpusClip blog](https://www.opus.pro/blog/best-ai-tools-to-predict-video-virality)
- **Generic vendor description:** tools weigh "speech patterns, emotional peaks, and topic completeness." — [AutoClip / podcast guides](https://autoclip.dev/blog/podcast-clipping-strategy-2026)
- **Spotify (an independent, production-scale, published system)** reasons step by step: identify the main topic, then evaluate segments for relevance and engagement, then output an engagement explanation and tags. It used few-shot examples of curated previews. Against the legacy ML model it won or tied 81% of the time with human raters (54.2% outright wins, p=1.4e-10), with significant gains in understandability, contextual clarity and interest. It also raised per-user evaluation time 4.6% in a 6-week A/B test. — [Spotify, arXiv 2505.23908](https://arxiv.org/html/2505.23908v1)

### Inferences
- Hook/Flow/Value/Trend is a reasonable skeleton, but "Trend" cannot be judged from a transcript alone. Replace it with "Stakes/Novelty," which can be.
- The Spotify result is the strongest evidence that an LLM given good criteria plus few-shot examples beats a feature-based model on *understandability and interest*. That is exactly this pipeline's "not entertaining" problem.

### Gaps
- Vizard, Klap, Submagic, Munch and Descript do not publish their scoring methodology (not found in this research).

## 6. Concrete transcript-level signals and LLM prompt patterns

### Takeaway
The proven pattern is a two-stage process. First, generate candidates from audience signals plus LLM sliding windows over sentence-indexed transcripts. Second, have the LLM score each candidate on an explicit, weighted rubric (hook, self-containment, payoff, emotion/stakes) with a written reason. Snap boundaries to sentence edges and use few-shot examples. Calibrate expectations: zero-shot LLMs alone are weak at predicting what audiences replay, so supervision (examples, or eventually fine-tuning on your own clip performance) matters.

### Cited Findings
- **ClipSpeed's GPT-4o rubric** (0-10 per dimension, weights stated in the prompt): Hook 30%, Emotional peak 25%, Self-contained 20%, Speaker energy 15%, Quotability 10%. It returns a short reason per segment. Windows are about 90s with 15s overlap, using `[start]`-prefixed lines. At temperature 0 most scores bunched at 6-7, so they used 0.3. — [dev.to / ClipSpeed](https://dev.to/kyle_clipspeedai/how-i-used-gpt-4o-to-score-video-clips-for-virality-with-prompt-engineering-5hho)
- **Spotify feeds sentence-level lines** with `[start - end]` timestamps plus the title and description. The LLM returns start and end timestamps, and post-processing snaps to complete sentences within the length cap. — [Spotify](https://arxiv.org/html/2505.23908v1)
- **imgly/videoclipper has the LLM return transcript *text*** rather than timestamps, then matches it back to word-level timestamps, because "LLMs are bad at outputting precise timestamps." — [imgly/videoclipper](https://github.com/imgly/videoclipper)
- **Fine-tuning a small (1B) model** on replay-labeled data nearly triples F1 versus zero-shot GPT-4o (0.163 vs 0.057). — [Rhapsody](https://arxiv.org/html/2505.19429v2)
- **Zero-shot LLM blind spots:** visual humor, dialogue-less reactions, and jargon. — [ClipSpeed](https://dev.to/kyle_clipspeedai/how-i-used-gpt-4o-to-score-video-clips-for-virality-with-prompt-engineering-5hho)

### Inferences (a proposed implementable rubric, synthesized from the sources above, not itself validated)
**Stage 0, hard filters.** Drop ads and sponsor reads, intros and outros, and segments outside 15-90s. Drop segments whose opening sentence depends on an unresolved reference ("that," "he," "like I said," "back to what you said").

**Stage 1, candidates.** Union of:
- (a) heatmap peaks, chat spikes, laughter and comment timestamps, each expanded *backward* 10-30s to find setup.
- (b) LLM-proposed spans from about 3-5 minute sentence-indexed windows with overlap.

**Stage 2, LLM scoring (0-10 each, weights in the prompt, with a reason and a quoted hook line and payoff line):**
1. **Hook (25%).** Is the first sentence alone a strong claim, surprising number, provocative question, confession or tension line? Is it understandable cold? Penalize warm-ups ("so," "yeah," "I mean," "story-setup" openers).
2. **Self-contained (20%).** Could a stranger follow it with zero context? Are all named people and things introduced inside the clip?
3. **Payoff (20%).** Does it end on a punchline, reveal, conclusion or quotable line? Is there a complete arc (setup → tension → resolution)? Penalize trailing off.
4. **Stakes / novelty / emotion (20%).** Look for counter-intuitive claims, specific numbers, money, conflict or disagreement, vulnerability, named famous entities, and genuine laughter (Whisper `[laughter]` tokens or "haha"), plus strong emotional words.
5. **Single idea / density (15%).** One topic, no tangents, low filler ratio.

Loudness, excitement keywords and "funniness" become tie-breakers only.

**Transcript signals to compute and pass alongside the text:**
- laughter tokens
- speaker changes (Q&A or a back-and-forth disagreement)
- question → answer pairs where the answer is surprising
- digits, currency and percentages
- named entities (especially famous people or brands)
- superlatives and absolutes ("never," "the biggest," "nobody talks about")
- first-person confession markers ("I've never told," "honestly," "the truth is")
- contrast markers ("but actually," "the problem is," "everyone thinks X")
- filler-word ratio and words-per-second (energy proxy)
- unresolved pronouns at the start (penalty)

**Prompt patterns:**
- Have the model first state the episode's main topic and audience, as Spotify does.
- Require it to quote the exact hook sentence and payoff sentence before scoring. This forces it to verify a payoff exists.
- Ask "explain to a stranger why they'd keep watching." If that requires context, reject.
- Use temperature around 0.3 for score spread.
- Include 3-5 few-shot examples of good and bad clips from your own niche.
- Return text spans (or sentence IDs) rather than raw timestamps, and snap to sentence boundaries.
- Rank, and keep only the top 3-10 per source rather than a fixed quota.

**Feedback loop.** Log real views and retention per posted clip and use them as few-shot examples. Eventually fine-tune, since Rhapsody shows supervision is what moves accuracy.

### Gaps
- No published A/B test compares transcript rubrics (for example, weighting hooks versus payoffs) against real TikTok, Reels or Shorts views.
- No validated lexicon of "clip-worthy" words exists. The signal list above is a synthesis, not a tested feature set.
- PodReels (arXiv 2311.05867) and HiLAIT (Stanford CS231n 2024) were found but not read in full.
