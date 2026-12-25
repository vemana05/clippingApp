"""
TikTok uploader test against a MOCKED TikTok API (no network, no real
account). Exercises the real Flask routes end to end:

  Connect TikTok -> OAuth callback -> token stored -> Approve a review clip
  -> inbox init -> chunked PUT upload -> status polling -> "in inbox";
  plus token refresh (with refresh-token rotation), API error handling,
  and the "TikTok not connected" path.

Run:  ./venv/bin/python tests/test_tiktok_mock.py
Uses a temporary state dir, so it never touches your real state/ or .env.
"""
from __future__ import annotations

import hashlib
import json
import os
import sys
import tempfile
import time
import urllib.parse
from pathlib import Path

PROJECT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT))
sys.path.insert(0, str(PROJECT / "webui"))

import store  # noqa: E402

TMP = Path(tempfile.mkdtemp(prefix="clipapp-test-"))
store.STATE_DIR = TMP / "state"
os.environ["TIKTOK_CLIENT_KEY"] = "test_client_key"
os.environ["TIKTOK_CLIENT_SECRET"] = "test_client_secret"

import tiktok  # noqa: E402

tiktok.ENV_PATH = TMP / "no.env"  # ignore any real .env
import server  # noqa: E402

server.UPLOAD_POLL_SECS = 0.01


class FakeTikTok:
    """Records every request and answers like the documented API."""

    def __init__(self):
        self.calls = []
        self.uploaded = bytearray()
        self.expected_size = None
        self.status_sequence = ["PROCESSING_UPLOAD", "SEND_TO_USER_INBOX"]
        self.refresh_counter = 0
        self.fail_init = None
        self.issued_refresh = "refresh-1"
        self.verifier_seen = None

    def __call__(self, method, url, headers=None, body=None, timeout=0):
        headers = headers or {}
        self.calls.append((method, url, dict(headers), len(body or b"")))
        if url == tiktok.TOKEN_URL:
            form = dict(urllib.parse.parse_qsl(body.decode()))
            assert form["client_key"] == "test_client_key" and form["client_secret"] == "test_client_secret"
            if form["grant_type"] == "authorization_code":
                assert form["code"] == "good-code"
                assert form["redirect_uri"] == tiktok.config()["redirect_uri"]
                self.verifier_seen = form["code_verifier"]
                return self._json(200, {"access_token": "access-1", "expires_in": 7200, "open_id": "open-123",
                                        "refresh_token": "refresh-1", "refresh_expires_in": 15552000,
                                        "scope": "user.info.basic,video.upload", "token_type": "Bearer"})
            if form["grant_type"] == "refresh_token":
                if form["refresh_token"] != self.issued_refresh:
                    return self._json(400, {"error": "invalid_grant", "error_description": "stale refresh token"})
                self.refresh_counter += 1
                self.issued_refresh = f"refresh-{self.refresh_counter + 1}"
                return self._json(200, {"access_token": f"access-{self.refresh_counter + 1}", "expires_in": 7200,
                                        "open_id": "open-123", "refresh_token": self.issued_refresh,
                                        "refresh_expires_in": 15552000, "scope": "user.info.basic,video.upload"})
        if url.startswith("https://open.tiktokapis.com/v2/user/info/"):
            return self._json(200, {"data": {"user": {"display_name": "Test Creator"}}, "error": {"code": "ok"}})
        if url == tiktok.INBOX_INIT_URL:
            assert headers["Authorization"].startswith("Bearer access-")
            assert headers["Content-Type"].startswith("application/json")
            if self.fail_init:
                return self._json(403, {"error": {"code": self.fail_init, "message": "too many pending shares",
                                                  "log_id": "L1"}})
            src = json.loads(body)["source_info"]
            assert src["source"] == "FILE_UPLOAD"
            size, cs, n = src["video_size"], src["chunk_size"], src["total_chunk_count"]
            assert n == (1 if cs == size else size // cs), (size, cs, n)
            self.expected_size = size
            self.uploaded = bytearray()
            return self._json(200, {"data": {"publish_id": "v_inbox_file~v2.123", "upload_url":
                                             "https://open-upload.tiktokapis.com/video/?upload_id=1&upload_token=x"},
                                    "error": {"code": "ok", "message": "", "log_id": "L0"}})
        if url.startswith("https://open-upload.tiktokapis.com/video/"):
            assert method == "PUT" and "upload_token=x" in url  # must use the FULL upload_url
            rng = headers["Content-Range"]
            first, rest = rng.replace("bytes ", "").split("-")
            last, total = rest.split("/")
            assert int(first) == len(self.uploaded), "chunks must be sequential and contiguous"
            assert int(headers["Content-Length"]) == len(body) == int(last) - int(first) + 1
            assert headers["Content-Type"] == "video/mp4"
            self.uploaded += body
            done = len(self.uploaded) == int(total)
            return (201 if done else 206), {}, b""
        if url == tiktok.STATUS_URL:
            assert json.loads(body)["publish_id"] == "v_inbox_file~v2.123"
            s = self.status_sequence.pop(0) if len(self.status_sequence) > 1 else self.status_sequence[0]
            data = {"status": s}
            if s == "FAILED":
                data["fail_reason"] = "duration_check_failed"
            return self._json(200, {"data": data, "error": {"code": "ok"}})
        raise AssertionError(f"unexpected request {method} {url}")

    @staticmethod
    def _json(code, obj):
        return code, {"Content-Type": "application/json"}, json.dumps(obj).encode()


def wait_upload_state(client, item_id, states, timeout=10):
    deadline = time.time() + timeout
    while time.time() < deadline:
        it = server._review_item(item_id)
        if (it.get("upload") or {}).get("state") in states:
            return it
        time.sleep(0.05)
    raise AssertionError(f"upload never reached {states}: {server._review_item(item_id)}")


def make_fake_job(size_bytes: int) -> tuple:
    job_id = "test-job"
    out = TMP / "output" / f"job_{job_id}"
    out.mkdir(parents=True, exist_ok=True)
    clip = out / "vid_final_1.mp4"
    clip.write_bytes(os.urandom(size_bytes))
    job = {"id": job_id, "origin": "manual", "url": None, "label": "test", "video": {}, "status": "done",
           "progress": 100, "stage": "Done", "files": [clip.name], "rankings": [100], "captions": ["hi #test"],
           "campaign": None, "chat": {}, "warnings": [], "failures": [], "shortfall": None, "summary": None,
           "output_dir": str(out), "error": None, "log_tail": [], "started_at": time.time(), "created": "now"}
    server._persist_job(job)
    server._add_to_review(job)
    return job, f"{job_id}:{clip.name}", clip


def main():
    fake = FakeTikTok()
    tiktok._http = fake
    c = server.app.test_client()

    # 1. Not connected yet -> approve works, upload is skipped with a clear state
    job, item_id, clip = make_fake_job(23_456_789)  # > 2 chunks -> exercises chunked upload
    assert c.get("/api/tiktok/status").json["connected"] is False
    r = c.post(f"/api/review/{item_id}/approve").json
    assert r["status"] == "approved" and r["upload_started"] is False and r["upload"]["state"] == "not_connected"
    print("1. not connected -> approve ok, upload skipped:", r["upload"]["message"])

    # 2. Connect: redirect has the right params, PKCE hex challenge
    resp = c.get("/tiktok/connect")
    assert resp.status_code == 302
    q = dict(urllib.parse.parse_qsl(urllib.parse.urlparse(resp.location).query))
    assert resp.location.startswith(tiktok.AUTHORIZE_URL)
    assert q["client_key"] == "test_client_key" and q["response_type"] == "code"
    assert q["scope"] == tiktok.SCOPES and "video.upload" in q["scope"] and q["code_challenge_method"] == "S256"
    assert q["redirect_uri"] == "http://127.0.0.1:5050/tiktok/callback/"
    assert len(q["code_challenge"]) == 64 and all(ch in "0123456789abcdef" for ch in q["code_challenge"])
    print("2. connect redirect ok:", resp.location[:90], "...")

    # 3. Callback with a bad state is rejected; with the real state it stores tokens
    bad = c.get("/tiktok/callback/?code=good-code&state=forged")
    assert "tiktok_error" in bad.location
    ok = c.get(f"/tiktok/callback/?code=good-code&state={q['state']}")
    assert "tiktok_connected=1" in ok.location, ok.location
    assert hashlib.sha256(fake.verifier_seen.encode()).hexdigest() == q["code_challenge"]
    st = c.get("/api/tiktok/status").json
    assert st["connected"] and st["display_name"] == "Test Creator"
    assert (store.STATE_DIR / "tiktok_accounts.json").exists()
    print("3. callback ok, tokens stored, PKCE verifier matches challenge; status:", st["message"])

    # 4. Upload the approved clip (it was approved while disconnected)
    r = c.post(f"/api/review/{item_id}/upload").json
    assert r["upload_started"] is True
    it = wait_upload_state(c, item_id, {"in_inbox", "failed"})
    assert it["upload"]["state"] == "in_inbox", it["upload"]
    assert bytes(fake.uploaded) == clip.read_bytes(), "uploaded bytes must equal the file"
    puts = [x for x in fake.calls if x[0] == "PUT"]
    print(f"4. upload ok: {len(puts)} chunk(s), {len(fake.uploaded):,} bytes, state={it['upload']['state']} "
          f"({it['upload']['message']})")

    # 5. Expired access token -> refreshed automatically; refresh token rotates
    t = tiktok.tokens()
    t["expires_at"] = time.time() - 10
    store.save("tiktok_tokens", t)
    tok = tiktok.access_token()
    t2 = tiktok.tokens()
    assert tok == "access-2" and t2["refresh_token"] == "refresh-2" and t2["expires_at"] > time.time() + 3600
    t2["expires_at"] = time.time() - 10
    store.save("tiktok_tokens", t2)
    assert tiktok.access_token() == "access-3" and tiktok.tokens()["refresh_token"] == "refresh-3"
    print("5. auto-refresh ok, refresh token rotated refresh-1 -> refresh-2 -> refresh-3")

    # 6. Approve straight from pending while connected, small file (single chunk)
    job2, item2, clip2 = make_fake_job(3_000_000)
    server._update_review_item(item2, status="pending", upload={"state": "none"})
    fake.status_sequence = ["PROCESSING_UPLOAD", "SEND_TO_USER_INBOX"]
    r = c.post(f"/api/review/{item2}/approve").json
    assert r["upload_started"] is True
    it = wait_upload_state(c, item2, {"in_inbox", "failed"})
    assert it["upload"]["state"] == "in_inbox"
    print("6. approve -> immediate upload ok (single chunk)")

    # 7. TikTok-side failures surface clearly
    server._update_review_item(item2, upload={"state": "none"})
    fake.status_sequence = ["FAILED"]
    c.post(f"/api/review/{item2}/upload")
    it = wait_upload_state(c, item2, {"failed"})
    assert "duration_check_failed" in it["upload"]["message"]
    fake.fail_init = "spam_risk_too_many_pending_share"
    server._update_review_item(item2, upload={"state": "none"})
    c.post(f"/api/review/{item2}/upload")
    it = wait_upload_state(c, item2, {"failed"})
    assert "spam_risk_too_many_pending_share" in it["upload"]["message"]
    print("7. failures surfaced:", it["upload"]["message"][:100])

    # 8. Missing credentials -> app still works, shows "not connected"
    del os.environ["TIKTOK_CLIENT_KEY"]
    st = c.get("/api/tiktok/status").json
    assert st["configured"] is False and "not connected" in st["message"]
    assert c.get("/tiktok/connect").status_code == 302  # back to the UI with an error, no crash
    assert c.get("/api/review").status_code == 200
    print("8. no credentials -> status:", st["message"])

    print("\nALL TIKTOK MOCK TESTS PASSED")


if __name__ == "__main__":
    main()
