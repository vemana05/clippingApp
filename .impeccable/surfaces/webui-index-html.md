---
version: 1
slug: "webui-index-html"
primary_target: "webui/index.html"
related_targets: []
---

# Surface: Clipping App shell (Home, Generate video, Review, Settings)

Scope: the whole local web app UI (webui/index.html + webui/static/). Mode: Operate.
Audience: two non-technical partners, each on their own Mac laptop, often in the evening at a desk; mostly reviewing what the daily check made, sometimes generating by hand.
Job: see what is waiting, review a video, send it to the right TikTok account's drafts; start a new video in four steps; manage sources and settings.
Constraints: front-end only except approved additions (cancel, clip count, stories to drafts). Keep every feature (see the feature map). No campaign-brief UI (user dropped it). Plain short labels, no hype. Laptop first. Reduced motion respected.
Pinned by the user: dark theme, one typeface, restrained palette, simple modern product feel, 150-300ms motion.
Open decisions: horror "format" and "animation on/off" wait for the partner; stories cancel waits for the partner.

## Direction contract

THESIS: A tape shelf for short videos: every video is a labelled cassette you can read from across the room (what it is, what state it is in), refusing the category default of a grey admin dashboard with a purple accent.

OWN-WORLD: Tape-black ground (#111012) with case-grey panels, off-white label stock (#ece6da) carrying heavy black Archivo type on every video's label, one rental-sticker round status dot per video. Category inks on labels only: horror red, Top 5 amber, streamer off-white. Primary action is the label stock itself: an off-white button with black type. Square-ish 6px radius, hairline 1px case seams, no gradients, no glass.

STORY: Open Home, see how many tapes wait for review, open one, check the caption, pick the account, Approve and send. Or press Generate video, pick a cassette type, set it up, watch plain step names, review and send.

FIRST VIEWPORT: Top bar (Clipping App, Home, Settings, TikTok account indicator, Generate video button on the right). Left 2/3: "Waiting for review" shelf of 9:16 tape cards with labels and status stickers; below, Recent videos rows with filters. Right 1/3: Sources panel (last checked, Check now, channel list with on/off), "Making now" strip when a job runs.

FORM: Grounded list (VHS rental shelf), position 5 of 7; raises: split-flap board (rows restyle by state without breaking the grid), orienteering map (accent reserved for the one next action), transit diagram (Generate progress drawn as a line with stops), vertical feed (review shows the video full-height 9:16 with actions beside it), ticket wallet (nothing disappears: discarded is stamped, restorable). seed:611511fcc40251a8

FINISH: "unreviewed and undocumented is unfinished; this build ends with the finish review, the verdict, DESIGN.md, and every shipping raster carrying its provenance"
