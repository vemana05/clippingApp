import argparse, threading, uuid, logging
from flask import Flask, request, send_file, abort
from . import generate, ROOT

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
    voice=request.form["voice"]
    upload=request.files.get("video")
    if not lock.acquire(False): return {"error":"Another story is rendering. Please wait."},409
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
                generate(dict(story=text,voice=voice,background=bg),folder,lambda s: jobs.update({key:{"stage":s}}))
                jobs[key]={"video":"/video/"+key}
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

@app.get("/status/<key>")
def status(key):
    return jobs.get(key) or abort(404)

@app.get("/video/<key>")
def video(key):
    if not jobs.get(key,{}).get("video"): abort(404)
    return send_file(output/key/"story.mp4")

parser=argparse.ArgumentParser(description="Local Reddit story studio")
parser.add_argument("--port",type=int,default=5051)
parser.add_argument("--story-file",type=argparse.FileType("r"))
parser.add_argument("--background")
parser.add_argument("--voice",choices=["Samantha","Daniel"],default="Samantha")
args=parser.parse_args()
if args.story_file:
    print(generate(dict(story=args.story_file.read(),voice=args.voice,background=args.background),output/uuid.uuid4().hex))
else:
    app.run(host="127.0.0.1",port=args.port)
