# Ranking video style guide

Based on 4 example Top 5 TikToks (in `examples/rankings/`, links and views in `links.txt`):

| Account | Topic | Views | Length | Order shown |
|---|---|---|---|---|
| @top_5_ranker | top 5 10/10 ragebaits | 6.3M | 64s | 5 → 1 |
| @content.stop26 | Top 5 Funniest Interview Moments | 5.0M | 39s | 3, 4, 5, 2, 1 |
| @top5momentsseries | Top 5 Joe Bart Moments | 2.1M | 63s | 5 → 1 |
| @afrotales001 | Ranking Funniest Sibling Moments | 1.1M | 55s | 5 → 1 |

How I studied them: one frame per second (10 per second around the cuts), Whisper transcripts, and a loudness check at every cut.

## The big idea: a "ranking board" that fills in

All 4 videos are built around the same thing: **a numbered list (1. to 5.) that stays on screen the whole time and fills in as the video goes.**

- At second 0 the list is empty ("1.", "2.", "3.", "4.", "5."). Only the first entry's label shows.
- When an entry starts, its short label appears next to its number. It stays there for the rest of the video.
- By the last second the whole list is filled in. The final frame shows the complete ranking.

The empty "1." slot is the hook. People stay to see what fills it.

## Screen layout (9:16, top to bottom)

1. **Title (top ~8%)**, 2 lines, visible the whole video. One word or line is colored for emphasis, e.g. "Top 5 Funniest / **Interview** Moments" with "Interview" in purple, or "top 5 / **10/10** ragebaits" with "10/10" in yellow. One video adds a small "(watch till the end)" under the title.
2. **Ranking board (from about 10% to 32% down)**: 5 rows, left-aligned, numbers 1 at the top to 5 at the bottom.
3. **The clip (middle to lower part)**, shown **whole and uncropped** (wide 16:9 or 4:3), full width.
4. **Background:** a blurred, zoomed copy of the same clip fills the rest of the screen (3 of 4 videos). One uses plain black instead.

## How the numbers and labels look

- **Font:** bold, rounded sans-serif, white with a thin dark outline. Medium size: the title is about 4-5% of screen height and each board row about 3-4%. They don't use giant numbers.
- **Number colors:** the top 3 stand out in 3 of 4 videos: gold/silver/bronze numbers, 🥇🥈🥉 medal emoji, or one color per rank (green, white, red, blue, purple). One video keeps every number white.
- **Labels are 1-4 words**, usually a quote or the punchline from the clip, often with one emoji: "NOW PULL", "IS HE DEAD?", "not happening", "Honey Calm Down 🥀", "Peanuts incident 😭", "Richard".
- **No animation.** Labels appear instantly on the cut, with no pop, slide or fade. I checked frame by frame at 10 frames per second.

## Opening (first 3 seconds)

- **None of the 4 flashes #1 at the start.** They all open straight on the first entry (usually #5) with the title and empty board already on screen.
- The first entry starts **mid-action**. The first words are the clip's own audio ("now pull it as hard as you can", "This looks like peanuts", "don't even think about it").
- No voiceover and no intro card. Frame 1 already has title, board and clip.

## Entries

- **Length per entry:** 4 to 21 seconds, usually **8-14 seconds**. Each moment runs until its punchline or reaction lands, then cuts right away.
- **#1 is long, about 10-14s, and the payoff is its last beat.**
- **Order:** 3 of 4 count down 5 → 1. One shuffles (3, 4, 5, 2, 1) but still saves #1 for last.
- **Moments come from different sources or people**, except the "Joe Bart" one (all one streamer).

## Transitions, sound, captions

- **Hard cuts only.** No whooshes or transition effects, and no sound effect on number changes (no loudness spike at any cut).
- **Audio:** the clips' own sound only. No narrator, no added music I could detect, and every TikTok sound is listed as "original sound".
- **Speech captions:** 3 of 4 add none. The board label works as the caption. The 4th has captions that came burned into its source clips.

## Length and ending

- **Total: 39-64 seconds, typically ~55s.**
- **The ending is abrupt:** it stops right after the #1 payoff, with no outro, "follow for more" or end card. The last frame is the full board, and the video loops straight back to #5.

## Post caption

- Short or empty text plus hashtags: `#top5 #ranking #funny #fyp`, plus one topic tag (`#ragebait`, `#interview`, `#joebartolozzi`).

## Where this differs from our original plan (needs your call)

1. **Hook:** the plan's "flash of #1 + '#1 is insane'" isn't used by any example. They rely on the empty board.
2. **Entry length:** the plan said 4-10s; the examples run 8-14s and let the reaction finish.
3. **Big popping numbers and whooshes:** not used. The look is the quiet, persistent board.
4. **Captions:** the examples mostly skip speech captions.
5. **Framing:** the examples show the whole wide clip over a blurred background. Our streamer-clip renderer crops to a face; that won't be used here.

## What we'll build (if you agree)

- **Default look:** the 2-line title with one highlighted word, a filling 5-row board with gold/silver/bronze for 1-3, the whole clip over a blurred copy, hard cuts, original audio only, and an ending right on the #1 payoff.
- **Which clip goes where (your rule, 2026-12-19):** the slot number is about pacing, not a true ranking.
  - **#5 = the strongest clip overall**, so it opens the video and grabs people right away.
  - **#1 = the second-strongest clip**, so the payoff is still very good.
  - **#4, #3, #2 = the calmer middle clips** (the 3rd to 5th best, in any order).
- **Entries:** 6-14s each (trimmed to start on the action and end just after the reaction), 40-60s total, counting 5 → 1.
- **Hook versions** (all on the same board):
  - **A, "Board":** exactly like the examples, opening straight on #5.
  - **B, "Tease text":** same, plus "(watch till the end)" or "#1 is insane 😭" under the title for the first 3s.
  - **C, "Flash #1":** a half-second flash of #1's best frame, then cut to #5. This is your idea, tested against the examples' style.
- **Speech captions:** off by default, with a switch to turn them on (using the shared caption style).
