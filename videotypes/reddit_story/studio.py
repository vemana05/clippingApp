import threading, uuid, logging, re, json
from flask import Flask, request, send_file, abort
from . import generate, ROOT, feeds, voices
from .storyboard import SceneError

app=Flask(__name__)
app.config["MAX_CONTENT_LENGTH"]=2*1024**3
lock=threading.Lock()
jobs={}
output=ROOT/"output"/"stories"

@app.get("/health")
def health():
    from .services import health as check
    return check()

@app.get("/")
def home():
    return send_file("studio.html")

@app.post("/generate")
def start():
    if request.headers.get("X-Story")!="1": abort(403)
    parent=request.form.get("revise","")
    original=request.form.get("original")=="1" and not parent
    changes={}
    sections={}
    if parent:
        if not saved(parent) or not (output/parent/"storyboard.json").exists():abort(404)
        from .shorts import ORDER
        sections={k[4:]:v.strip() for k,v in request.form.items()
                  if k.startswith("sec_") and (k[4:] in ORDER or re.fullmatch(r"s\d\d_[a-z_]+",k[4:])) and v.strip()}  # tales name their own sections
        changes={int(k[5:]):v.strip() for k,v in request.form.items()
                 if re.fullmatch(r"shot_\d{1,4}",k) and v.strip()}
        if sections:
            if any(len(v)>600 for v in sections.values()):
                return {"error":"Keep each section edit under 600 characters."},400
        elif not changes or any(len(v)>600 for v in changes.values()):
            return {"error":"Enter a new scene description up to 600 characters."},400
    text=request.form.get("story","")
    if not parent and not original and (not text.strip() or len(text)>12000 or "[[" in text):
        return {"error":"Paste a story up to 12,000 characters without [[ speech commands."},400
    style=request.form.get("style","classic")
    voice=request.form.get("voice","Onyx")
    source=request.form.get("source","")
    if not re.fullmatch("[a-z0-9]{3,20}",source):source=""
    level=request.form.get("level",0,type=int)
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
                def progress(message):
                    jobs[key]={"stage":message}
                if original:
                    from .episodes import next_episode
                    next_episode(folder,progress)
                elif parent and sections and json.loads((output/parent/"storyboard.json").read_text()).get("engine")=="screenplay":
                    from .screenplay import revise as edit_screenplay
                    edit_screenplay(output/parent,folder,sections,progress)
                elif parent and sections:
                    from .shorts import revise as edit_sections
                    edit_sections(output/parent,folder,sections,progress)
                elif parent:
                    from .revision import revise
                    revise(output/parent,folder,changes,progress)
                else:
                    generate(dict(story=text,style=style,voice=voice,background=bg,source=source,level=level),folder,progress)
                    feeds.mark_used(source)
                jobs[key]={"video":request_prefix+key}
            except SceneError as exc:
                logging.exception("Scene creation failed")
                jobs[key]={"error":str(exc)}
            except ValueError as exc:
                jobs[key]={"error":"Check the story text or narrator and try again."}
            except Exception:
                logging.exception("Render failed")
                jobs[key]={"error":"Couldn’t render. Check the selected voice and background file."}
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

def title(folder):
    try:
        meta=json.loads((folder/"story.json").read_text())
        if meta.get('title'):return meta['title']
        script=" ".join(meta["script"].split())
        return script[:66]+("…" if len(script)>66 else "")
    except (KeyError,ValueError,OSError):return "Saved video"

@app.get("/board/<key>")
def board(key):
    if not saved(key):abort(404)
    path=output/key/'storyboard.json'
    if not path.is_file():abort(404)
    data=json.loads(path.read_text())
    try:
        meta=json.loads((output/key/'story.json').read_text())
        data["edit_requests"]=meta.get("edit_requests") or {}
        data["edit_results"]=meta.get("edit_results") or {}
    except (OSError,ValueError):pass
    return data

@app.get("/recent")
def recent():
    files=sorted((p for p in output.glob("*/story.mp4") if saved(p.parent.name)),
                 key=lambda p:p.stat().st_mtime,reverse=True)
    return {"videos":[{"url":request.script_root+"/video/"+p.parent.name,"title":title(p.parent),"key":p.parent.name,
                       "scenes":len(list((p.parent/"illustrations").glob("scene*.png"))),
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

@app.get("/illustrations/<key>/<int:index>")
def illustration(key,index):
    if not saved(key):abort(404)
    folder=output/key
    path=folder/"illustrations"/f"scene{index:04}.png"
    if not path.is_file() or not path.resolve().is_relative_to(folder):abort(404)
    return send_file(path)
