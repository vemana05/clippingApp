"""HQ: one page for every output across every channel, plus the AI workers that run them.

    python -m hq        ->  http://127.0.0.1:5070
"""
from __future__ import annotations

import threading
from pathlib import Path

from flask import Flask, abort, request, send_file

from . import agents, data, stats

import publisher

app = Flask(__name__)
HERE = Path(__file__).parent


def _guard():
    if request.headers.get("X-HQ") != "1":  # same-page requests only
        abort(403)


@app.get("/")
def home():
    return send_file(HERE / "index.html")


@app.get("/api/overview")
def overview():
    outs = data.outputs()
    return dict(outputs=[{k: v for k, v in o.items() if k not in ("path", "thumb")} | dict(has_thumb=bool(o["thumb"]))
                         for o in outs],
                accounts=data.accounts(), agents=agents.roster(), brain=agents.brain_status(), model=agents.MODEL,
                approvals=data.items("approvals")[::-1], tasks=data.items("tasks")[::-1], notes=data.items("notes")[::-1])


@app.get("/api/stats")
def get_stats():
    return dict(accounts=stats.summary())


@app.post("/api/stats/refresh")
def refresh_stats():
    _guard()
    stats.collect()
    return dict(accounts=stats.summary())


@app.get("/video/<oid>")
def video(oid):
    o = data.output(oid) or abort(404)
    return send_file(o["path"])


@app.get("/thumb/<oid>")
def thumb(oid):
    o = data.output(oid)
    if not o or not o["thumb"]:
        abort(404)
    return send_file(o["thumb"])


@app.get("/api/chat/<aid>")
def chat(aid):
    return dict(messages=data.chat(aid))


@app.post("/api/chat/<aid>")
def say(aid):
    _guard()
    text = (request.json or {}).get("text", "").strip()
    if not text:
        return {"error": "Write a message first."}, 400
    if agents.brain_status() != "ready":
        return {"error": f"The local AI ({agents.MODEL}) isn't ready: {agents.brain_status()}."}, 503
    try:
        return dict(new=agents.talk(aid, text))
    except KeyError:
        abort(404)
    except OSError as exc:
        return {"error": f"The local AI didn't answer: {exc}"}, 502


@app.post("/api/agents")
def new_agent():
    _guard()
    b = request.json or {}
    if b.get("role") not in agents.ROLES or not b.get("name", "").strip():
        return {"error": "Give the agent a name and a role."}, 400
    acc = data.account(b.get("account")) if b.get("role") == "account" else None
    if b.get("role") == "account" and not acc:
        return {"error": "Pick a connected account for an account manager."}, 400
    return data.add("agents", dict(name=b["name"].strip()[:40], role=b["role"], account=acc and acc["id"],
                                   notes=b.get("notes", "").strip()[:1500]))


@app.patch("/api/agents/<aid>")
def edit_agent(aid):
    _guard()
    b = request.json or {}
    fields = {k: str(b[k]).strip()[:1500] for k in ("name", "notes") if k in b}
    return data.change("agents", aid, **fields) or abort(404)


@app.delete("/api/agents/<aid>")
def drop_agent(aid):
    _guard()
    data.remove("agents", aid)
    return {}


@app.post("/api/approvals/<pid>/<decision>")
def decide(pid, decision):
    """A person's decision. Approve is the only way anything reaches an account (TikTok drafts)."""
    _guard()
    p = next((x for x in data.items("approvals") if x["id"] == pid), None) or abort(404)
    if p["state"] != "waiting":
        return {"error": "Already decided."}, 409
    if decision == "reject":
        return data.change("approvals", pid, state="rejected")
    if decision != "approve":
        abort(404)
    b = request.json or {}
    caption = str(b.get("caption", p["caption"]))[:300]
    o = data.output(p["output_id"])
    if not o:
        return data.change("approvals", pid, state="failed", message="The video file is gone.")
    data.change("approvals", pid, state="sending", caption=caption)

    def send():
        rec = publisher.send_to_drafts(o["path"], caption=caption, hashtags=p["hashtags"], ai_generated=True,
                                       video_type=o["kind"], account=p["account_id"], ref=f"hq:{pid}")
        data.change("approvals", pid, state=rec["state"], message=rec.get("message"), post_text=rec.get("post_text"))
    threading.Thread(target=send, daemon=True).start()
    return data.change("approvals", pid)


@app.post("/api/tasks")
def add_task():
    _guard()
    title = (request.json or {}).get("title", "").strip()
    return data.add("tasks", dict(title=title[:200], done=False, by="you")) if title else ({"error": "Empty task."}, 400)


@app.patch("/api/tasks/<tid>")
def toggle_task(tid):
    _guard()
    return data.change("tasks", tid, done=bool((request.json or {}).get("done"))) or abort(404)


def main():
    stats.start_background()
    app.run(host="127.0.0.1", port=5070, threaded=True)
