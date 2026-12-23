"""
Two TikTok accounts connected at once (e.g. one for rankings, one for
stories): each send goes out with the chosen account's login, daily draft
limits are counted per account, the "Post to" pick is remembered per page,
an old single-account tokens file is moved in, and disconnecting one
account leaves the other. Mocked TikTok, no network.
Run: ./venv/bin/python tests/test_tiktok_accounts.py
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


class Fake:
    """Logs in as whichever account `next_login` names; records the bearer
    token on every upload/status call."""

    def __init__(self):
        self.next_login, self.bearers, self.n = None, [], 0

    def __call__(self, method, url, headers=None, body=None, timeout=0):
        headers = headers or {}
        if url == tiktok.TOKEN_URL:
            who = self.next_login
            return 200, {}, json.dumps({"access_token": f"tok-{who}", "refresh_token": f"ref-{who}",
                                        "open_id": f"id-{who}", "expires_in": 86400,
                                        "refresh_expires_in": 86400 * 100, "scope": tiktok.SCOPES}).encode()
        if url == tiktok.USER_INFO_URL:
            who = headers["Authorization"].split("tok-")[1]
            return 200, {}, json.dumps({"data": {"user": {"display_name": who}}}).encode()
        if url == tiktok.INBOX_INIT_URL:
            self.n += 1
            self.bearers.append(headers["Authorization"])
            return 200, {}, json.dumps({"data": {"publish_id": f"p{self.n}", "upload_url": "https://u"},
                                        "error": {"code": "ok"}}).encode()
        if url == "https://u":
            return 201, {}, b""
        if url == tiktok.STATUS_URL:
            return 200, {}, json.dumps({"data": {"status": "SEND_TO_USER_INBOX"}, "error": {"code": "ok"}}).encode()
        raise AssertionError(url)


def login(fake, who):
    fake.next_login = who
    from urllib.parse import parse_qs, urlparse
    state = parse_qs(urlparse(tiktok.build_auth_url()).query)["state"][0]
    tiktok.exchange_code("code", state)


def send(account=None):
    return publisher.send_to_drafts(VIDEO, poll_secs=0, poll_max=2, account=account)


def main():
    fake = Fake()
    tiktok._http = fake

    # 1. An old single-account file is moved in as the default account
    store.save("tiktok_tokens", {"access_token": "tok-HotTaker", "refresh_token": "ref-HotTaker",
                                 "open_id": "id-HotTaker", "display_name": "HotTaker",
                                 "expires_at": time.time() + 3600, "refresh_expires_at": time.time() + 86400})
    accts = tiktok.accounts()
    assert [a["display_name"] for a in accts] == ["HotTaker"] and accts[0]["default"] and accts[0]["connected"]
    assert not store.load("tiktok_tokens", {}).get("refresh_token")
    print("1. old single-account login moved in:", accts)

    # 2. Logging in as a second account adds it; the first stays default
    login(fake, "HorrorTales")
    names = {a["display_name"]: a for a in tiktok.accounts()}
    assert set(names) == {"HotTaker", "HorrorTales"} and names["HotTaker"]["default"]
    assert tiktok.status()["message"] == "Connected to TikTok as HotTaker, HorrorTales"
    print("2. second account added:", tiktok.status()["message"])

    # 3. Each send uses the chosen account's token, by id or by name
    assert send("id-HorrorTales")["state"] == "in_inbox" and fake.bearers[-1] == "Bearer tok-HorrorTales"
    r = send("hottaker")
    assert r["state"] == "in_inbox" and fake.bearers[-1] == "Bearer tok-HotTaker", fake.bearers
    assert r["account"] == "HotTaker" and r["account_id"] == "id-HotTaker" and "HotTaker's" in r["message"]
    assert send()["account_id"] == "id-HotTaker"  # no pick -> default
    print("3. uploads used the right login:", fake.bearers)

    # 4. Daily limit is per account: fill HorrorTales, HotTaker still has room
    for _ in range(4):
        assert send("HorrorTales")["state"] == "in_inbox"
    blocked = send("HorrorTales")
    assert blocked["state"] == "blocked" and blocked["error"] == "daily_limit"
    assert publisher.quota(account="HorrorTales")["remaining"] == 0
    assert publisher.quota(account="HotTaker")["remaining"] == 3
    assert send("HotTaker")["state"] == "in_inbox"
    print("4. per-account limits:", publisher.quota(account="HotTaker")["message"])

    # 5. Unknown account is refused, never silently sent to the default
    before = len(fake.bearers)
    r = send("NoSuchAccount")
    assert r["state"] == "blocked" and len(fake.bearers) == before, r
    print("5. unknown account blocked:", r["message"])

    # 6. Picks are remembered per page
    assert tiktok.account_for("rankings") == "id-HotTaker"  # nothing picked yet -> default
    tiktok.remember("review", "HorrorTales")
    assert tiktok.account_for("review") == "id-HorrorTales" and tiktok.account_for("rankings") == "id-HotTaker"
    print("6. per-page pick remembered")

    # 7. Expired token on the second account refreshes that account only
    data = store.load("tiktok_accounts", {})
    data["accounts"]["id-HorrorTales"]["expires_at"] = time.time() - 10
    store.save("tiktok_accounts", data)
    fake.next_login = "HorrorTales"
    assert tiktok.access_token("HorrorTales") == "tok-HorrorTales"
    assert tiktok.tokens("HotTaker")["refresh_token"] == "ref-HotTaker"
    print("7. refresh stays on its own account")

    # 8. Disconnecting one leaves the other; remembered pick falls back
    tiktok.disconnect("HorrorTales")
    assert [a["display_name"] for a in tiktok.accounts()] == ["HotTaker"]
    assert tiktok.account_for("review") == "id-HotTaker"
    tiktok.disconnect("HotTaker")
    assert tiktok.accounts() == [] and not tiktok.status()["connected"]
    print("8. disconnect one at a time ok")

    print("\nALL TIKTOK ACCOUNT TESTS PASSED")


if __name__ == "__main__":
    main()
