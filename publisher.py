"""
Sending finished videos to TikTok drafts - one place every video type uses
(streamer clips, Reddit stories, Top 5, ...).

    import publisher
    publisher.quota()                         # how many draft slots are left today
    rec = publisher.send_to_drafts(path, caption="...", hashtags=["#story"],
                                   ai_generated=True, video_type="reddit_story")
    rec["state"]     # "in_inbox" | "posted" | "processing" | "failed" | "blocked"
    rec["message"]   # plain-English status / what to do

What TikTok allows in drafts ("Upload") mode, per its docs (checked 2026-12-19):
- Only the video goes up. TikTok's draft endpoint has no caption, hashtag or
  "AI-generated" field (those exist only for Direct Post, which needs TikTok
  to audit the app). So every send carries a ready-to-paste `post_text`
  (caption + hashtags) and an `ai_label_needed` reminder; the person finishing
  the post in the TikTok app pastes the text and turns on the AI label.
- At most 5 unposted drafts per account in any 24 hours
  (spam_risk_too_many_pending_share). quota() counts our own recent sends and
  blocks the 6th before TikTok refuses it. Drafts you've since posted (status
  PUBLISH_COMPLETE) stop counting.

Every attempt is appended to state/tiktok_sends.jsonl (one JSON object per
line, gitignored): what was sent, when, and how it ended.
"""
from __future__ import annotations

import json
import re
import threading
import time
import uuid
from pathlib import Path

import store
import tiktok

DAILY_DRAFT_LIMIT = 5
WINDOW_S = 24 * 3600
MAX_HASHTAGS = 5
POLL_SECS = 10
POLL_MAX_SECS = 15 * 60

_log_lock = threading.Lock()

# Plain-English explanations for TikTok's error codes / fail reasons.
FRIENDLY_ERRORS = {
    "spam_risk_too_many_pending_share": "TikTok's limit of 5 unposted drafts per 24 hours is reached. Post or "
                                        "delete some drafts in the TikTok app, or wait until tomorrow.",
    "spam_risk_too_many_posts": "TikTok says this account has hit its daily posting limit. Try again tomorrow.",
    "spam_risk_user_banned_from_posting": "TikTok has blocked this account from posting through apps. Check the "
                                          "account in the TikTok app; don't retry.",
    "spam_risk": "TikTok flagged this upload as possible spam. Wait a while before trying again.",
    "spam_risk_text": "TikTok flagged the text in this upload. Try again later.",
    "access_token_invalid": "The TikTok login isn't valid any more. Click Connect TikTok again.",
    "scope_not_authorized": "The TikTok app isn't allowed to upload (missing video.upload). Check the app's "
                            "scopes on developers.tiktok.com, then click Connect TikTok again.",
    "rate_limit_exceeded": "Too many requests to TikTok in a minute. Wait a minute and try again.",
    "invalid_param": "TikTok rejected the upload request as invalid. This is a bug in the app - tell whoever "
                     "maintains it.",
    "auth_removed": "The TikTok account removed this app's access. Click Connect TikTok again.",
    "duration_check_failed": "TikTok rejected the video's length.",
    "file_format_check_failed": "TikTok couldn't read the video file format.",
    "frame_rate_check_failed": "TikTok rejected the video's frame rate.",
    "picture_size_check_failed": "TikTok rejected the video's picture size.",
    "publish_cancelled": "The upload was cancelled.",
    "internal": "TikTok had an internal problem. Try again in a few minutes.",
    "internal_error": "TikTok had an internal problem. Try again in a few minutes.",
}
STATE_FROM_STATUS = {"SEND_TO_USER_INBOX": "in_inbox", "PUBLISH_COMPLETE": "posted", "FAILED": "failed"}


def friendly_error(err) -> str:
    code = getattr(err, "code", None) or (err if isinstance(err, str) else None)
    if code and code in FRIENDLY_ERRORS:
        return f"{FRIENDLY_ERRORS[code]} (TikTok code: {code})"
    return f"Upload failed: {err}"


# ----------------------------------------------------------------- text
def normalize_hashtags(tags) -> list:
    out = []
    for t in tags or []:
        t = re.sub(r"[^\w]", "", str(t).lstrip("#"))
        if t and t.lower() not in {o.lower() for o in out}:
            out.append(t)
    return ["#" + t for t in out]


def post_text(caption: str, hashtags=None) -> str:
    """Caption plus up to MAX_HASHTAGS hashtags, without repeating tags that
    are already in the caption. This is what gets pasted in TikTok."""
    caption = (caption or "").strip()
    in_caption = {t.lower() for t in re.findall(r"#\w+", caption)}
    extra = [t for t in normalize_hashtags(hashtags) if t.lower() not in in_caption]
    room = max(0, MAX_HASHTAGS - len(in_caption))
    return " ".join(x for x in [caption] + extra[:room] if x).strip()


# ------------------------------------------------------------------ log
def log_path() -> Path:
    return store.STATE_DIR / "tiktok_sends.jsonl"


def _append(entry: dict):
    log_path().parent.mkdir(parents=True, exist_ok=True)
    with _log_lock, open(log_path(), "a", encoding="utf-8") as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")


def sends() -> list:
    """Latest record per send, newest first."""
    latest: dict = {}
    if log_path().exists():
        for line in log_path().read_text(encoding="utf-8").splitlines():
            try:
                e = json.loads(line)
            except json.JSONDecodeError:
                continue
            latest.setdefault(e["send_id"], {}).update(e)
    return sorted(latest.values(), key=lambda e: e.get("started_ts", 0), reverse=True)


# ---------------------------------------------------------------- quota
def _rec_account(rec: dict) -> str | None:
    """Which connected account a logged send went to. Sends logged before
    multi-account support only have a display name (or nothing = default)."""
    return rec.get("account_id") or tiktok.resolve(rec.get("account")) or tiktok.resolve()


def _counts_against_limit(rec: dict, now: float, account: str | None = None) -> bool:
    if account and _rec_account(rec) != account:
        return False
    if now - rec.get("started_ts", 0) > WINDOW_S:
        return False
    # it reached TikTok (has a publish_id) and hasn't been posted or failed
    return bool(rec.get("publish_id")) and rec.get("state") not in ("posted", "failed")


def refresh_statuses(max_checks: int = 10, account: str | None = None):
    """Asks TikTok about recent drafts so ones you've posted free their slot."""
    now = time.time()
    for rec in [r for r in sends() if _counts_against_limit(r, now, account)][:max_checks]:
        try:
            st = tiktok.fetch_status(rec["publish_id"], _rec_account(rec))
        except Exception:
            return
        state = STATE_FROM_STATUS.get(st.get("status"))
        if state and state != rec.get("state"):
            _append({"send_id": rec["send_id"], "state": state, "tiktok_status": st.get("status"),
                     "updated": _now()})


def quota(refresh: bool = False, account: str | None = None) -> dict:
    """Draft slots left for one account (TikTok's limit is per account);
    the default account if none given."""
    account = tiktok.resolve(account)
    if refresh:
        refresh_statuses(account=account)
    now = time.time()
    active = [r for r in sends() if _counts_against_limit(r, now, account)]
    remaining = max(0, DAILY_DRAFT_LIMIT - len(active))
    out = {"limit": DAILY_DRAFT_LIMIT, "used": len(active), "remaining": remaining, "next_free_at": None}
    if not remaining and active:
        nxt = min(r["started_ts"] for r in active) + WINDOW_S
        out["next_free_at"] = time.strftime("%Y-%m-%d %H:%M", time.localtime(nxt))
    out["message"] = (f"{remaining} of {DAILY_DRAFT_LIMIT} TikTok draft slots left today" if remaining else
                      f"Daily TikTok draft limit reached ({DAILY_DRAFT_LIMIT} unposted drafts in 24h). Post or "
                      f"delete drafts in the TikTok app, or wait until {out['next_free_at']}.")
    return out


# ----------------------------------------------------------------- send
def _now() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%S")


def send_to_drafts(video_path, caption: str = "", hashtags=None, ai_generated: bool = False,
                   video_type: str = "unknown", source: str | None = None, ref: str | None = None,
                   meta: dict | None = None, on_update=None, poll_secs: float | None = None,
                   poll_max: float | None = None, account: str | None = None) -> dict:
    """Uploads one video to a connected account's TikTok drafts (`account`:
    open_id or display name; default account if None) and waits
    (up to poll_max) for TikTok to confirm. Never raises: the returned record
    has state "in_inbox" / "posted" / "processing" / "failed" / "blocked" and a
    plain-English `message`. on_update(record) is called on every change."""
    poll_secs = POLL_SECS if poll_secs is None else poll_secs
    poll_max = POLL_MAX_SECS if poll_max is None else poll_max
    video_path = Path(video_path)
    key = tiktok.resolve(account)
    rec = {"send_id": uuid.uuid4().hex[:12], "started": _now(), "started_ts": time.time(),
           "video": str(video_path), "video_type": video_type, "source": source, "ref": ref,
           "caption": caption, "hashtags": normalize_hashtags(hashtags),
           "post_text": post_text(caption, hashtags), "ai_generated": bool(ai_generated),
           "ai_label_needed": bool(ai_generated), "account": tiktok.tokens(key).get("display_name") if key else account,
           "account_id": key,
           "meta": meta or {}}

    def update(**changes):
        rec.update(changes, updated=_now())
        _append({"send_id": rec["send_id"], **changes, "updated": rec["updated"]})
        if on_update:
            try:
                on_update(dict(rec))
            except Exception:
                pass

    _append(rec)
    if not tiktok.is_configured() or not key or not tiktok.is_connected(key):
        msg = tiktok.status()["message"] if not account or not tiktok.is_configured() else \
            f"TikTok account {rec['account'] or account} isn't connected - connect it on the Review tab"
        update(state="blocked", message=msg, error="not_connected")
        return rec
    if not video_path.is_file():
        update(state="failed", message=f"Video file not found: {video_path}", error="missing_file")
        return rec
    q = quota(refresh=True, account=key)
    if not q["remaining"]:
        update(state="blocked", message=q["message"], error="daily_limit")
        return rec

    try:
        update(state="uploading", message="Uploading to TikTok...")
        publish_id = tiktok.upload_to_inbox(
            video_path, on_progress=lambda i, n: update(message=f"Uploading to TikTok ({i}/{n} parts)..."),
            account=key)
        update(state="processing", publish_id=publish_id, message="Uploaded - TikTok is processing it")
        deadline = time.time() + poll_max
        while time.time() < deadline:
            st = tiktok.fetch_status(publish_id, key)
            s = st.get("status")
            state = STATE_FROM_STATUS.get(s)
            if state == "failed":
                reason = st.get("fail_reason") or "unknown reason"
                update(state="failed", tiktok_status=s, error=reason,
                       message=f"TikTok rejected the upload: {friendly_error(reason)}")
                return rec
            if state:
                whose = f"{rec['account']}'s" if rec["account"] else "your"
                msg = (f"In {whose} TikTok drafts - open TikTok, paste the caption"
                       + (", turn on the AI-generated label" if ai_generated else "") + " and post"
                       if state == "in_inbox" else "Posted from your TikTok drafts")
                update(state=state, tiktok_status=s, message=msg)
                return rec
            if s != rec.get("tiktok_status"):
                update(tiktok_status=s, message=tiktok.FRIENDLY_STATUS.get(s, s or "Waiting for TikTok"))
            time.sleep(poll_secs)
        update(message="Still processing on TikTok's side - check your TikTok inbox in a few minutes")
    except tiktok.TikTokError as e:
        update(state="failed", error=e.code or str(e), message=friendly_error(e))
    except Exception as e:  # network down, file unreadable, ...
        update(state="failed", error=str(e), message=f"Upload failed: {e}")
    return rec


if __name__ == "__main__":
    import argparse

    ap = argparse.ArgumentParser(description="Send a video to TikTok drafts, or show the send log / quota.")
    ap.add_argument("video", nargs="?")
    ap.add_argument("--caption", default="")
    ap.add_argument("--hashtags", default="", help="comma or space separated")
    ap.add_argument("--ai", action="store_true", help="video is AI-generated (reminds you to label it)")
    ap.add_argument("--type", default="manual")
    ap.add_argument("--account", default=None, help="TikTok account display name (default account if omitted)")
    a = ap.parse_args()
    if not a.video:
        print(quota(refresh=True, account=a.account)["message"])
        for r in sends()[:15]:
            print(f"{r['started']}  {r.get('state', '?'):10} {r.get('video_type', ''):12} {Path(r['video']).name}"
                  f"  {r.get('message', '')}")
    else:
        r = send_to_drafts(a.video, a.caption, re.split(r"[,\s]+", a.hashtags) if a.hashtags else [],
                           a.ai, a.type, account=a.account, on_update=lambda r: print(f"  [{r.get('state')}] {r.get('message')}"))
        print("\nPaste in TikTok:\n  " + r["post_text"])
