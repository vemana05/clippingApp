"""Rebuild a story from approved images and its unchanged voice track."""
from pathlib import Path
import json, shutil, secrets, tempfile, datetime
from . import ROOT, subtitles, ffmpeg, comfy
from .illustrate import camera
from .storyboard import LOOK

def compose(dest,board,meta,audio,log=print,copy_audio=False):
    dest=dest.resolve()
    duration=meta['duration_seconds']
    cues=[(c['start'],c['word']) for c in meta['timing']]
    log("Rendering all scenes and captions")
    with tempfile.TemporaryDirectory(dir=dest) as work:
        work=Path(work)
        subtitles(cues,duration,work/'words.ass',True)
        shutil.copy(ROOT/'fonts/Montserrat-Black.ttf',work)
        opts=['-c:a','copy'] if copy_audio else ['-af','loudnorm=I=-14:TP=-1.5:LRA=11','-ar','48000','-c:a','aac']
        ffmpeg('-framerate','1','-i',dest/'illustrations/scene%04d.png','-i',audio.resolve(),
               '-map','0:v:0','-map','1:a:0','-t',str(duration),
               '-vf',camera(board['shots'])+'setsar=1,ass=words.ass:fontsdir=.',
               *opts,'-c:v','libx264','-preset','veryfast','-crf','19','-pix_fmt','yuv420p',
               '-movflags','+faststart',work/'finished.mp4',cwd=work)
        meta['created_at']=datetime.datetime.now().astimezone().isoformat()
        (dest/'storyboard.json').write_text(json.dumps(board,indent=2))
        (dest/'story.json').write_text(json.dumps(meta,indent=2))
        (work/'finished.mp4').replace(dest/'story.mp4')

def revise(original,dest,changes,log):
    board=json.loads((original/'storyboard.json').read_text())
    meta=json.loads((original/'story.json').read_text())
    shots=board['shots']
    if not changes or not set(changes)<=set(range(len(shots))):
        raise ValueError('Unknown scene')
    (dest/'illustrations').mkdir()
    comfy.ensure()
    n=0
    for index,shot in enumerate(shots):
        name=f'illustrations/scene{index:04}.png'
        if index not in changes:
            shutil.copyfile(original/name,dest/name)
            continue
        n+=1
        log(f"Redrawing scene {index+1} ({n} of {len(changes)})")
        desc=changes[index]
        shot.update(picture=desc,prompt=f"{desc}. {LOOK}",seed=secrets.randbits(31))
        for key in ('steps','cfg','subject'):
            shot.pop(key,None)
        comfy.draw(shot['prompt'],shot['seed'],dest/name)
    meta['revised_from']=original.name
    compose(dest,board,meta,original/'story.mp4',log,copy_audio=True)
