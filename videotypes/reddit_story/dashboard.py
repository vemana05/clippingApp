"""Mount the story editor in the existing dashboard without changing shared files."""
import os
from pathlib import Path
from werkzeug.middleware.dispatcher import DispatcherMiddleware
from webui import server
from .studio import app as studio

if os.environ.get("CLIPPING_SHARED_HOME"):
    home = Path(os.environ["CLIPPING_SHARED_HOME"]).resolve()
    if home == server.PROJECT_DIR.parent:
        server.store.STATE_DIR = home / "state"
        server.tiktok.ENV_PATH = home / ".env"
        server.VENV_PYTHON = home / "venv/bin/python"

app=server.app
app.wsgi_app=DispatcherMiddleware(app.wsgi_app,{"/stories":studio})

def dashboard():
    page=Path(server.__file__).with_name("index.html").read_text()
    page=page.replace('<button data-tab="review">','<button data-tab="stories">Reddit Stories</button>\n    <button data-tab="review">',1)
    page=page.replace("const tabs = ['generate',","const tabs = ['generate', 'stories',",1)
    return page.replace('<section id="tab-generate">','''<section id="tab-stories" hidden>
    <iframe title="Reddit Stories" src="/stories/" style="width:100%;height:780px;border:none"
      onload="new ResizeObserver(()=>{this.style.height=(this.contentDocument.querySelector('main').offsetHeight+80)+'px'}).observe(this.contentDocument.querySelector('main'))"></iframe>
    </section>
    <section id="tab-generate">''',1)

app.view_functions["index"]=dashboard

if __name__=="__main__":
    server.OUTPUT_DIR.mkdir(exist_ok=True)
    server.start_background()
    app.run(host="127.0.0.1",port=5050,threaded=True)
