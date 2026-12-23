# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Users

Two partners who run TikTok channels together, not technical. Each runs their own copy of the app on their own Mac (local Flask server at 127.0.0.1:5050) and shares code through GitHub. Their job: turn YouTube footage and stories into short vertical videos and get them into the right TikTok account's drafts.

## Product Purpose

A local studio that makes TikTok-ready videos of several types and sends them to TikTok drafts:
- **Streamer clips:** best moments cut from a YouTube video (5 clips per video), with captions.
- **Horror stories:** narrated, illustrated or gameplay-backed story shorts (built by the partner in `videotypes/reddit_story/`).
- **Top 5 rankings:** countdown videos built from compilation channels, rendered in 3 hook versions (A, B, C).

More types (gym, love stories) are planned. Success: videos that are ready to post with little manual work, sent to the right account.

## Operating Context

Mostly automatic (confirmed): a daily channel check finds new videos on approved channels, picks the promising ones and makes clips on its own. The user mostly comes in to review, edit the caption and send to drafts. Making a video by hand is the secondary path.

TikTok rules shape the review step: drafts ("inbox") only, so the caption, hashtags and AI-generated label are pasted by hand in the TikTok app; about 5 unposted drafts per account per 24 hours. Several TikTok accounts can be connected (one for rankings, one for horror stories); each send picks an account.

Jobs take minutes (clips, stories) to 15-40 minutes (Top 5). Everything runs on the local machine (Whisper, Ollama, ComfyUI, ffmpeg).

## Capabilities and Constraints

- The redesign is front-end only. Small back-end additions are approved as separate, reviewable changes: cancel a running job, send horror stories to TikTok drafts, choose the number of streamer clips. Horror "format" and "animation on/off" options wait for the partner, since that code is theirs.
- Shared files (`webui/index.html`, `webui/server.py`) are edited by both partners; the redesign happens on the `redesign` branch.
- The Reddit Stories tab is mounted by `videotypes/reddit_story/dashboard.py`, which string-patches `webui/index.html`. Its hook strings must keep working, or its mount must be replaced in coordination with the partner.
- Channels exist in three lists today: approved sources, channel-finder channels (which also add to sources), and separate ranking channels.
- API keys live in `.env`; the app can only show their status, not edit them.
- Only channels and stories the user has permission to use.

## Brand Commitments

Name: "Clipping App". Plain, short labels ("Generate video", "Sources", "Approve and send"). No hype copy, no sparkle emojis, no "AI-powered" language.

## Evidence on Hand

Real data in `state/` and `output/` (jobs, review queue, rankings jobs, stories). No testimonials or metrics to show.

## Product Principles

1. The review queue is the heart of the app: what's waiting, what's sent, what failed.
2. One clear next action per screen.
3. Every message says what happened and what to do next.
4. Nothing reaches TikTok without the user approving it, and the account it goes to is always visible.
5. New video types plug in as a card plus their own settings.

## Accessibility & Inclusion

Laptop screens first. Respect reduced-motion settings. Plain language for non-technical users.
