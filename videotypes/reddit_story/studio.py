import threading, uuid, logging, re
from flask import Flask, request, send_file, abort
from . import generate, ROOT, feeds, voices, short

app=Flask(__name__)
app.config["MAX_CONTENT_LENGTH"]=2*1024**3
lock=threading.Lock()
jobs={}
output=ROOT/"output"/"stories"

@app.get("/")
def home():
    return send_file("studio.html")

@app.post("/generate")
def start():
    if request.headers.get("X-Story")!="1": abort(403)
    text=request.form["story"].strip()
    if not text or len(text)>12000 or "[[" in text:
        return {"error":"Paste a story up to 12,000 characters without [[ speech commands."},400
    style=request.form.get("style","classic")
    voice=request.form["voice"]
    source=request.form.get("source","")
    if not re.fullmatch("[a-z0-9]{3,20}",source):source=""
    level=request.form.get("level",0,type=int)
    rewrite=request.form.get("rewrite")=="on"
    upload=request.files.get("video")
    if not lock.acquire(False): return {"error":"Another story is rendering. Please wait."},409
    request_prefix=request.script_root+"/video/"
    key=uuid.uuid4().hex
    folder=output/key
    bg=None
    try:
        folder.mkdir(parents=True)
        if upload:
            bg=folder/"background"
            upload.save(bg)
        jobs[key]={"stage":"Starting"}
        def work():
            try:
                generate(dict(story=text,style=style,voice=voice,background=bg,source=source,level=level,rewrite=rewrite),folder,lambda s: jobs.update({key:{"stage":s}}))
                feeds.mark_used(source)
                jobs[key]={"video":request_prefix+key}
            except ValueError as exc:
                jobs[key]={"error":str(exc) if str(exc).startswith(("Local rewrite","Narration too long")) else "Check the story text or narrator and try again."}
            except Exception:
                logging.exception("Render failed")
                jobs[key]={"error":"Couldn’t render. Try a shorter English story or a different background file."}
            finally:
                lock.release()
                if bg: bg.unlink(missing_ok=True)
        threading.Thread(target=work,daemon=True).start()
    except Exception:
        lock.release()
        if bg: bg.unlink(missing_ok=True)
        raise
    return {"id":key}

def saved(key):
    if not re.fullmatch("[0-9a-f]{32}",key): return False
    path=output/key/"story.mp4"
    return path.is_file() and not path.is_symlink() and path.resolve().parent.parent==output.resolve()

@app.get("/status/<key>")
def status(key):
    if key in jobs: return jobs[key]
    if saved(key): return {"video":request.script_root+"/video/"+key}
    abort(404)

from functools import lru_cache
@lru_cache(maxsize=100)
def seconds(path,modified):
    import cv2,math
    capture=cv2.VideoCapture(str(path))
    try:
        fps=capture.get(cv2.CAP_PROP_FPS)
        return math.ceil(capture.get(cv2.CAP_PROP_FRAME_COUNT)/fps) if fps else None
    finally:
        capture.release()

@app.get("/recent")
def recent():
    files=sorted((p for p in output.glob("*/story.mp4") if saved(p.parent.name)),
                 key=lambda p:p.stat().st_mtime,reverse=True)
    return {"videos":[{"url":request.script_root+"/video/"+p.parent.name,
                       "time":p.stat().st_mtime,"seconds":seconds(p,p.stat().st_mtime_ns)} for p in files[:12]],
            "active":next((k for k,v in jobs.copy().items() if "stage" in v),None)}

@app.get("/video/<key>")
def video(key):
    if not saved(key): abort(404)
    return send_file(output/key/"story.mp4")

@app.get("/sample/<name>/<int:level>")
def sample(name,level):
    if name not in voices.ALL or level not in (0,2):abort(404)
    return send_file(voices.DIR/f"{name}-{level}.mp3")

@app.post("/find")
def discover():
    if request.headers.get("X-Story")!="1":abort(403)
    try:return {"items":feeds.find(request.form.get("sub",""))}
    except ValueError as exc:return {"error":str(exc)},400

@app.post("/rewrite")
def edit():
    if request.headers.get("X-Story")!="1":abort(403)
    story=request.form.get("story","").strip()
    if not 1<=len(story)<=12000:return {"error":"Paste a story first."},400
    try:return {"script":short.condense(story,force=True)}
    except ValueError as exc:return {"error":str(exc)},503
