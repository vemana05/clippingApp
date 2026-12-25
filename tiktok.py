"""
TikTok Content Posting API - UPLOAD (inbox/drafts) mode only, scope
video.upload. Approving a clip sends it to the creator's TikTok inbox;
they finish the post (caption, sound, privacy) inside the TikTok app.
This module never direct-posts anything.

Docs checked 2026-11-30 (see BUILD_NOTES.md for what was/wasn't verifiable):
- OAuth uses TikTok's DESKTOP Login Kit flow, because it's the one that
  allows a http://localhost / 127.0.0.1 redirect URI with a port.
  Desktop requires PKCE, and TikTok's desktop docs specify the
  code_challenge as the HEX-encoded SHA256 of the code_verifier (not the
  RFC 7636 base64url form).
  Authorize: https://www.tiktok.com/v2/auth/authorize/
  Token:     https://open.tiktokapis.com/v2/oauth/token/  (form-encoded)
  Access token lasts ~2h, refresh token ~180 days; every refresh returns a
  NEW refresh token that must replace the stored one.
- Upload: POST /v2/post/publish/inbox/video/init/ with
  {"source_info": {"source": "FILE_UPLOAD", video_size, chunk_size,
  total_chunk_count}} -> data.publish_id + data.upload_url (valid 1h),
  then PUT the bytes with Content-Range (206 = more chunks, 201 = done),
  then POST /v2/post/publish/status/fetch/ {"publish_id"}.
  Status SEND_TO_USER_INBOX = it's in the inbox. No caption can be sent
  in this mode.

Config comes from .env (TIKTOK_CLIENT_KEY, TIKTOK_CLIENT_SECRET, optional
TIKTOK_REDIRECT_URI). Several TikTok accounts can be connected at once
(e.g. one for rankings, one for stories); their tokens are stored in
state/tiktok_accounts.json (gitignored), keyed by TikTok's open_id, with
one marked default. An old single-account state/tiktok_tokens.json is
moved in automatically. Every token/upload function takes an optional
`account` (open_id or display name); leaving it out means the default.
Missing config is not an error - the app just shows "TikTok not connected".
"""
from __future__ import annotations

import hashlib
import json
import os
import secrets
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

import store

PROJECT_DIR = Path(__file__).parent
ENV_PATH = PROJECT_DIR / ".env"

AUTHORIZE_URL = "https://www.tiktok.com/v2/auth/authorize/"
TOKEN_URL = "https://open.tiktokapis.com/v2/oauth/token/"
INBOX_INIT_URL = "https://open.tiktokapis.com/v2/post/publish/inbox/video/init/"
STATUS_URL = "https://open.tiktokapis.com/v2/post/publish/status/fetch/"
USER_INFO_URL = "https://open.tiktokapis.com/v2/user/info/?fields=open_id,display_name,avatar_url"

SCOPES = "user.info.basic,video.upload,user.info.stats,video.list"
# Read-only numbers for HQ's Analyst (Display API): follower/like counts and per-video views.
STATS_USER_URL = ("https://open.tiktokapis.com/v2/user/info/?fields=open_id,display_name,follower_count,"
                  "following_count,likes_count,video_count")
VIDEO_LIST_URL = ("https://open.tiktokapis.com/v2/video/list/?fields=id,title,video_description,create_time,"
                  "duration,share_url,view_count,like_count,comment_count,share_count")
DEFAULT_REDIRECT_URI = "http://127.0.0.1:5050/tiktok/callback/"

# Chunking: TikTok wants chunks between 5 MB and 64 MB (final chunk up to
# 128 MB), files under 5 MB sent whole. The docs don't say whether MB is
# 10^6 or 2^20, so 10,000,000 bytes is used - inside the range either way.
CHUNK_SIZE = 10_000_000
REFRESH_MARGIN_S = 300  # refresh the access token when it has < 5 min left

_ACCOUNTS_DEFAULT: dict = {"accounts": {}, "default": None, "by_kind": {}}
_pending_auth: dict = {}  # state -> {"verifier", "created"}
_token_lock = threading.Lock()


class TikTokError(Exception):
    """`code` is TikTok's machine-readable error code when there is one
    (e.g. "spam_risk_too_many_pending_share"), so callers can explain it."""

    def __init__(self, message: str, code: str | None = None, http_status: int | None = None):
        super().__init__(message)
        self.code = code
        self.http_status = http_status


# ---------------------------------------------------------------- config
def load_env() -> dict:
    """Minimal .env reader (KEY=VALUE lines, # comments, optional quotes).
    Real environment variables win over the file."""
    vals: dict = {}
    if ENV_PATH.exists():
        for line in ENV_PATH.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            vals[k.strip()] = v.strip().strip('"').strip("'")
    for k in ("TIKTOK_CLIENT_KEY", "TIKTOK_CLIENT_SECRET", "TIKTOK_REDIRECT_URI"):
        if os.environ.get(k):
            vals[k] = os.environ[k]
    return vals


def config() -> dict:
    env = load_env()
    return {
        "client_key": env.get("TIKTOK_CLIENT_KEY", ""),
        "client_secret": env.get("TIKTOK_CLIENT_SECRET", ""),
        "redirect_uri": env.get("TIKTOK_REDIRECT_URI") or DEFAULT_REDIRECT_URI,
    }


def is_configured() -> bool:
    c = config()
    return bool(c["client_key"] and c["client_secret"])


# -------------------------------------------------------------- accounts
def _load() -> dict:
    """All connected accounts. Folds in the old single-account file (and
    anything a test or older code writes there) under its open_id."""
    with store.lock():
        data = store.load("tiktok_accounts", _ACCOUNTS_DEFAULT)
        data.setdefault("accounts", {})
        data.setdefault("by_kind", {})
        legacy = store.load("tiktok_tokens", {})
        if legacy.get("refresh_token"):
            key = legacy.get("open_id") or "default"
            data["accounts"].setdefault(key, {}).update(legacy)
            if data.get("default") not in data["accounts"]:
                data["default"] = key
            store.save("tiktok_accounts", data)
            store.save("tiktok_tokens", {})
        if data.get("default") not in data["accounts"]:
            data["default"] = next(iter(data["accounts"]), None)
        return data


def _alive(t: dict) -> bool:
    return bool(t.get("refresh_token")) and t.get("refresh_expires_at", 0) > time.time()


def resolve(account: str | None = None) -> str | None:
    """open_id for an account given by open_id or display name (any case);
    None means the default account. Returns None if there's no match."""
    data = _load()
    if not account:
        return data.get("default")
    if account in data["accounts"]:
        return account
    for key, t in data["accounts"].items():
        if (t.get("display_name") or "").lower() == str(account).lower():
            return key
    return None


def tokens(account: str | None = None) -> dict:
    key = resolve(account)
    return dict(_load()["accounts"].get(key) or {}) if key else {}


def _save_tokens(key: str, t: dict):
    def fn(data):
        data.setdefault("accounts", {})[key] = t
        if data.get("default") not in data["accounts"]:
            data["default"] = key
    store.update("tiktok_accounts", _ACCOUNTS_DEFAULT, fn)


def accounts() -> list:
    """[{id, display_name, connected, default}] for every stored account."""
    data = _load()
    return [{"id": key, "display_name": t.get("display_name") or "TikTok account", "connected": _alive(t),
             "default": key == data.get("default")} for key, t in data["accounts"].items()]


def account_for(kind: str) -> str | None:
    """The account last chosen for this kind of video ("rankings",
    "review", ...), else the default account."""
    data = _load()
    key = data["by_kind"].get(kind)
    return key if key in data["accounts"] else data.get("default")


def remember(kind: str, account: str):
    key = resolve(account)
    if key:
        store.update("tiktok_accounts", _ACCOUNTS_DEFAULT,
                     lambda data: data.setdefault("by_kind", {}).__setitem__(kind, key))


def is_connected(account: str | None = None) -> bool:
    return _alive(tokens(account))


def status() -> dict:
    accts = accounts()
    live = [a for a in accts if a["connected"]]
    if not is_configured():
        return {"configured": False, "connected": False, "accounts": accts,
                "message": "TikTok not connected - add TIKTOK_CLIENT_KEY / TIKTOK_CLIENT_SECRET to .env "
                           "(see SETUP_TIKTOK.md)"}
    if not live:
        return {"configured": True, "connected": False, "accounts": accts,
                "message": "TikTok not connected - click Connect TikTok",
                "redirect_uri": config()["redirect_uri"]}
    t = tokens()
    names = ", ".join(a["display_name"] for a in live)
    return {"configured": True, "connected": True, "accounts": accts, "display_name": t.get("display_name") or "",
            "open_id": t.get("open_id"), "scope": t.get("scope"),
            "message": f"Connected to TikTok as {names}"}


# ------------------------------------------------------------------ http
def _http(method: str, url: str, headers: dict | None = None, body: bytes | None = None,
          timeout: float = 120.0) -> tuple:
    """Returns (status_code, headers_dict, body_bytes). Never raises on
    HTTP error statuses. Tests replace this function to mock TikTok."""
    req = urllib.request.Request(url, data=body, method=method, headers=headers or {})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return resp.status, dict(resp.headers), resp.read()
    except urllib.error.HTTPError as e:
        return e.code, dict(e.headers or {}), e.read()


def _json_call(method: str, url: str, headers: dict, payload, form: bool = False) -> dict:
    if form:
        body = urllib.parse.urlencode(payload).encode()
        headers = {**headers, "Content-Type": "application/x-www-form-urlencoded"}
    elif payload is None:  # a GET with no body
        body = None
    else:
        body = json.dumps(payload).encode()
        headers = {**headers, "Content-Type": "application/json; charset=UTF-8"}
    code, _, raw = _http(method, url, headers, body)
    try:
        data = json.loads(raw or b"{}")
    except json.JSONDecodeError:
        raise TikTokError(f"TikTok returned HTTP {code} with a non-JSON body: {raw[:200]!r}")
    # Content Posting endpoints: {"data": ..., "error": {"code": "ok", ...}}
    err = data.get("error")
    if isinstance(err, dict) and err.get("code") not in (None, "ok"):
        raise TikTokError(f"{err.get('code')}: {err.get('message', '')} (HTTP {code}, log id "
                          f"{err.get('log_id') or err.get('logid') or '-'})", code=err.get("code"), http_status=code)
    # OAuth endpoint: {"error": "invalid_grant", "error_description": ...}
    if isinstance(err, str) and err:
        raise TikTokError(f"{err}: {data.get('error_description', '')} (HTTP {code})", code=err, http_status=code)
    if code >= 400:
        raise TikTokError(f"TikTok returned HTTP {code}: {str(data)[:300]}", http_status=code)
    return data


def _authed_call(method: str, url: str, payload, account: str | None = None) -> dict:
    """A Content Posting API call with the user's token. If TikTok says the
    token is invalid (e.g. revoked early or clock skew), refresh once and
    retry; on rate limits or TikTok server errors, wait and retry twice."""
    for attempt in range(3):
        try:
            return _json_call(method, url, {"Authorization": f"Bearer {access_token(account)}"}, payload)
        except TikTokError as e:
            if e.code == "access_token_invalid" and attempt == 0:
                with _token_lock:
                    refresh(account)
                continue
            if (e.code in ("rate_limit_exceeded", "internal_error") or (e.http_status or 0) >= 500) and attempt < 2:
                time.sleep(15 * (attempt + 1))
                continue
            raise
    raise TikTokError("TikTok call failed after retries")


def stats(account: str | None = None, max_videos: int = 60) -> dict:
    """Read-only numbers for one account: profile counts plus views/likes/comments/shares of its
    newest videos. Needs the user.info.stats and video.list scopes (reconnect after adding them)."""
    user = _authed_call("GET", STATS_USER_URL, None, account).get("data", {}).get("user", {})
    videos, cursor = [], None
    while len(videos) < max_videos:
        body = {"max_count": 20, **({"cursor": cursor} if cursor else {})}
        d = _authed_call("POST", VIDEO_LIST_URL, body, account).get("data", {})
        videos += d.get("videos") or []
        if not d.get("has_more") or not d.get("cursor"):
            break
        cursor = d["cursor"]
    return {"user": user, "videos": videos[:max_videos]}


# ----------------------------------------------------------------- oauth
def build_auth_url() -> str:
    c = config()
    if not is_configured():
        raise TikTokError("TIKTOK_CLIENT_KEY / TIKTOK_CLIENT_SECRET missing from .env")
    state = secrets.token_urlsafe(24)
    verifier = secrets.token_urlsafe(48)[:64]  # 43-128 chars of [A-Za-z0-9-._~]
    challenge = hashlib.sha256(verifier.encode()).hexdigest()  # TikTok desktop: HEX sha256
    now = time.time()
    for s in [s for s, v in _pending_auth.items() if now - v["created"] > 900]:
        _pending_auth.pop(s, None)
    _pending_auth[state] = {"verifier": verifier, "created": now}
    params = {
        "client_key": c["client_key"],
        "scope": SCOPES,
        "response_type": "code",
        "redirect_uri": c["redirect_uri"],
        "state": state,
        "code_challenge": challenge,
        "code_challenge_method": "S256",
    }
    return AUTHORIZE_URL + "?" + urllib.parse.urlencode(params)


def _save_token_response(data: dict, key: str | None = None) -> dict:
    """key: the account being refreshed; None for a new login (stored
    under the open_id TikTok returns, so a second login adds an account)."""
    now = time.time()
    key = key or data.get("open_id") or "default"
    t = dict(_load()["accounts"].get(key) or {})
    t.update({
        "access_token": data["access_token"],
        "refresh_token": data["refresh_token"],  # rotated on every refresh - always replace
        "open_id": data.get("open_id", t.get("open_id")),
        "scope": data.get("scope", t.get("scope")),
        "expires_at": now + int(data.get("expires_in", 7200)),
        "refresh_expires_at": now + int(data.get("refresh_expires_in", 180 * 86400)),
        "updated": time.strftime("%Y-%m-%dT%H:%M:%S"),
    })
    _save_tokens(key, t)
    return t


def exchange_code(code: str, state: str) -> dict:
    pending = _pending_auth.pop(state, None)
    if not pending:
        raise TikTokError("Login session expired or didn't start here - click Connect TikTok again")
    c = config()
    data = _json_call("POST", TOKEN_URL, {}, {
        "client_key": c["client_key"],
        "client_secret": c["client_secret"],
        "code": code,
        "grant_type": "authorization_code",
        "redirect_uri": c["redirect_uri"],
        "code_verifier": pending["verifier"],
    }, form=True)
    if "access_token" not in data:
        raise TikTokError(f"Token response had no access_token: {str(data)[:300]}")
    t = _save_token_response(data)
    _try_fetch_display_name(t.get("open_id") or "default")
    return tokens(t.get("open_id") or "default")


def refresh(account: str | None = None) -> dict:
    key = resolve(account)
    t = tokens(key)
    if not t.get("refresh_token"):
        raise TikTokError("Not connected to TikTok")
    c = config()
    data = _json_call("POST", TOKEN_URL, {}, {
        "client_key": c["client_key"],
        "client_secret": c["client_secret"],
        "grant_type": "refresh_token",
        "refresh_token": t["refresh_token"],
    }, form=True)
    if "access_token" not in data:
        raise TikTokError(f"Refresh response had no access_token: {str(data)[:300]}")
    return _save_token_response(data, key)


def access_token(account: str | None = None) -> str:
    """A valid access token, refreshing first if it's (nearly) expired."""
    with _token_lock:
        t = tokens(account)
        if not t.get("refresh_token"):
            raise TikTokError("TikTok not connected" + (f" (account {account})" if account else ""))
        if t.get("refresh_expires_at", 0) <= time.time():
            raise TikTokError("TikTok login expired (180 days) - click Connect TikTok again")
        if t.get("expires_at", 0) - REFRESH_MARGIN_S <= time.time():
            t = refresh(account)
        return t["access_token"]


def disconnect(account: str | None = None):
    """Forgets one account (the default if none given)."""
    key = resolve(account)
    store.save("tiktok_tokens", {})

    def fn(data):
        data.setdefault("accounts", {}).pop(key, None)
        data["by_kind"] = {k: v for k, v in data.get("by_kind", {}).items() if v != key}
        if data.get("default") not in data["accounts"]:
            data["default"] = next(iter(data["accounts"]), None)
    store.update("tiktok_accounts", _ACCOUNTS_DEFAULT, fn)


def _try_fetch_display_name(key: str):
    try:
        code, _, raw = _http("GET", USER_INFO_URL, {"Authorization": f"Bearer {access_token(key)}"})
        user = (json.loads(raw or b"{}").get("data") or {}).get("user") or {}
        if user.get("display_name"):
            t = tokens(key)
            t["display_name"] = user["display_name"]
            _save_tokens(key, t)
    except Exception:
        pass  # cosmetic only


# ---------------------------------------------------------------- upload
def plan_chunks(video_size: int, chunk_size: int = CHUNK_SIZE) -> tuple:
    """Returns (chunk_size, total_chunk_count, [(first, last), ...]) per
    TikTok's media transfer rules: total = floor(size / chunk_size), and
    the trailing remainder rides on the final chunk. Files smaller than
    two chunks are sent as a single chunk (always valid: < 5 MB is the
    documented whole-file case, and 5-20 MB is within the 64 MB limit)."""
    if video_size <= 0:
        raise TikTokError("Video file is empty")
    if video_size < 2 * chunk_size:
        return video_size, 1, [(0, video_size - 1)]
    total = video_size // chunk_size
    ranges = []
    for i in range(total):
        first = i * chunk_size
        last = (video_size - 1) if i == total - 1 else (first + chunk_size - 1)
        ranges.append((first, last))
    return chunk_size, total, ranges


def upload_to_inbox(video_path: Path, on_progress=None, account: str | None = None) -> str:
    """Uploads one video to a connected account's TikTok inbox (default
    account if none given). Returns the publish_id (poll fetch_status with
    it, same account)."""
    video_path = Path(video_path)
    size = video_path.stat().st_size
    chunk_size, total, ranges = plan_chunks(size)
    data = _authed_call("POST", INBOX_INIT_URL, {
        "source_info": {"source": "FILE_UPLOAD", "video_size": size,
                        "chunk_size": chunk_size, "total_chunk_count": total},
    }, account)
    d = data.get("data") or {}
    publish_id, upload_url = d.get("publish_id"), d.get("upload_url")
    if not publish_id or not upload_url:
        raise TikTokError(f"Upload init response missing publish_id/upload_url: {str(data)[:300]}")

    ctype = {".mov": "video/quicktime", ".webm": "video/webm"}.get(video_path.suffix.lower(), "video/mp4")
    with open(video_path, "rb") as f:
        for i, (first, last) in enumerate(ranges, 1):
            f.seek(first)
            chunk = f.read(last - first + 1)
            for attempt in range(3):  # 5xx: retry this chunk
                code, _, raw = _http("PUT", upload_url, {
                    "Content-Type": ctype,
                    "Content-Length": str(len(chunk)),
                    "Content-Range": f"bytes {first}-{last}/{size}",
                }, chunk, timeout=600)
                if code < 500:
                    break
                time.sleep(2 * (attempt + 1))
            expected = 201 if i == total else 206
            if code not in (expected, 201, 206):
                raise TikTokError(f"Chunk {i}/{total} upload failed with HTTP {code}: {raw[:200]!r}")
            if on_progress:
                on_progress(i, total)
    return publish_id


def fetch_status(publish_id: str, account: str | None = None) -> dict:
    """Returns TikTok's status dict: {"status": PROCESSING_UPLOAD |
    SEND_TO_USER_INBOX | PUBLISH_COMPLETE | FAILED, "fail_reason": ...}."""
    data = _authed_call("POST", STATUS_URL, {"publish_id": publish_id}, account)
    return data.get("data") or {}


FRIENDLY_STATUS = {
    "PROCESSING_UPLOAD": "TikTok is processing the upload",
    "PROCESSING_DOWNLOAD": "TikTok is processing the upload",
    "SEND_TO_USER_INBOX": "In your TikTok inbox - open TikTok to finish the post",
    "PUBLISH_COMPLETE": "Posted from your TikTok inbox",
    "FAILED": "TikTok rejected the upload",
}
