"""
publisher.py against a mocked TikTok: daily draft limit, ready-to-paste
text, send log, plain-English errors, token retry. No network.
Run: ./venv/bin/python tests/test_publisher.py
"""
import json
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import store  # noqa: E402

TMP = Path(tempfile.mkdtemp())
store.STATE_DIR = TMP / "state"

import publisher  # noqa: E402
import tiktok  # noqa: E402

tiktok.load_env = lambda: {"TIKTOK_CLIENT_KEY": "k", "TIKTOK_CLIENT_SECRET": "s"}
VIDEO = TMP / "v.mp4"
VIDEO.write_bytes(b"x" * 1000)


def connect():
    store.save("tiktok_tokens", {"access_token": "a1", "refresh_token": "r1", "expires_at": time.time() + 3600,
                                 "refresh_expires_at": time.time() + 86400, "display_name": "Tester"})


class Fake:
    def __init__(self, status="SEND_TO_USER_INBOX", init_errors=()):
        self.status, self.init_errors, self.calls = status, list(init_errors), []

    def __call__(self, method, url, headers=None, body=None, timeout=0):
        self.calls.append(url)
        if url == tiktok.INBOX_INIT_URL:
            if self.init_errors:
                code, http = self.init_errors.pop(0)
                return http, {}, json.dumps({"error": {"code": code, "message": "x"}}).encode()
            return 200, {}, json.dumps({"data": {"publish_id": f"p{len(self.calls)}", "upload_url": "https://u"},
                                        "error": {"code": "ok"}}).encode()
        if url == "https://u":
            return 201, {}, b""
        if url == tiktok.STATUS_URL:
            return 200, {}, json.dumps({"data": {"status": self.status}, "error": {"code": "ok"}}).encode()
        if url == tiktok.TOKEN_URL:
            return 200, {}, json.dumps({"access_token": "a2", "refresh_token": "r2", "expires_in": 86400,
                                        "refresh_expires_in": 86400 * 300}).encode()
        raise AssertionError(url)


def send(**kw):
    return publisher.send_to_drafts(VIDEO, poll_secs=0, poll_max=2, **kw)


def main():
    # 1. ready-to-paste text: hashtags normalised, no repeats, max 5 in total
    t = publisher.post_text("So true #story", ["story", "#AITA", "reddit stories", "#a", "b", "c"])
    assert t == "So true #story #AITA #redditstories #a #b", t
    print("1. post_text ok:", t)

    # 2. not connected -> blocked, logged, nothing sent
    store.save("tiktok_tokens", {})
    r = send(caption="hi")
    assert r["state"] == "blocked" and publisher.sends()[0]["state"] == "blocked"
    print("2. not connected -> blocked:", r["message"])

    # 3. five sends fill the quota; the sixth is blocked before TikTok is called
    connect()
    fake = Fake()
    tiktok._http = fake
    for i in range(5):
        r = send(caption=f"c{i}", hashtags=["x"], ai_generated=(i == 0), video_type="reddit_story")
        assert r["state"] == "in_inbox", r
    assert "AI-generated" in publisher.sends()[4]["message"]  # first send (oldest) asked for the AI label
    assert publisher.quota()["remaining"] == 0
    before = len(fake.calls)
    r = send(caption="sixth")
    assert r["state"] == "blocked" and r["error"] == "daily_limit", r
    assert fake.calls[before:] == [tiktok.STATUS_URL] * 5  # only status refreshes, no upload
    print("3. daily limit:", r["message"])

    # 4. drafts that were posted free their slot
    fake.status = "PUBLISH_COMPLETE"
    q = publisher.quota(refresh=True)
    assert q["remaining"] == 5, q
    print("4. posted drafts free slots:", q["message"])

    # 5. TikTok says the token is invalid -> refresh once and retry
    fake = Fake(init_errors=[("access_token_invalid", 401)])
    tiktok._http = fake
    r = send(caption="retry")
    assert r["state"] == "in_inbox" and tiktok.TOKEN_URL in fake.calls, r
    print("5. invalid token -> refreshed and retried ok")

    # 6. TikTok error -> plain English with the code kept
    tiktok._http = Fake(init_errors=[("spam_risk_user_banned_from_posting", 403)])
    r = send(caption="x")
    assert r["state"] == "failed" and "don't retry" in r["message"] and "spam_risk_user_banned" in r["message"]
    print("6. error explained:", r["message"])

    # 7. log keeps one latest record per send
    ids = [s["send_id"] for s in publisher.sends()]
    assert len(ids) == len(set(ids)) == 9, len(ids)
    print("7. send log ok:", len(ids), "sends")
    print("\nALL PUBLISHER TESTS PASSED")


if __name__ == "__main__":
    main()
