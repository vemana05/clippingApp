"""Generate one private local image for each shot and animate the camera."""
import json
import secrets
from . import comfy
from .storyboard import FPS, plan, SceneError

def choose(values):
    """FFmpeg expression switching on the input image number."""
    def branch(start,end):
        if end-start==1:return str(values[start])
        mid=(start+end)//2
        return f"if(lt(in,{mid}),{branch(start,mid)},{branch(mid,end)})"
    return branch(0,len(values))

def camera(shots):
    # Each input is held for its own number of frames, with uninterrupted
    # output timestamps. A margin at minimum zoom protects the frame edges.
    length=choose([s["frames"] for s in shots])
    start=choose([s["start_frame"] for s in shots])
    ramp=f"((on-({start}))/max(1,({length})-1))"
    progress=f"(0.5-0.5*cos(PI*{ramp}))"
    direction="(1-2*mod(in,2))"
    energy=choose([{"calm":.5,"tense":2.6,"scary":6.5}[s["intensity"]] for s in shots])
    zoom=f"1.13+{direction}*0.14*({progress}-0.5)"
    x=(f"(iw-iw/zoom)*(0.5+0.30*{direction}*({progress}-0.5))"
       f"+({energy})*(sin(on*1.78)+0.52*sin(on*0.64+in))")
    y=(f"(ih-ih/zoom)*(0.5-0.19*({progress}-0.5))"
       f"+({energy})*(sin(on*2.15+3)+0.54*cos(on*0.82))")
    # Build up tension with a single brief horizontal colour separation.
    peak=next((s for s in reversed(shots) if s['intensity']=='scary'),None)
    glitch=""
    if peak:
        frame=peak['start_frame']+round(peak['frames']*.25)
        glitch=f"rgbashift=rh=7:bh=-7:enable='between(n,{frame},{frame+2})',"
    return ("scale=1728:3072:flags=bicubic,format=yuv444p,"
            f"zoompan=d='{length}':z='{zoom}':x='{x}':y='{y}':s=1080x1920:fps={FPS},"
            "format=yuv420p,vignette=angle=PI/5,"
            "eq=brightness='0.026+0.011*sin(n*0.36)+0.006*sin(n*1.41)':eval=frame,"
            +glitch+"noise=alls=4:allf=t+u,")

def pictures(board, dest, log):
    folder=dest/"illustrations"
    folder.mkdir(exist_ok=True)
    board["model"]=comfy.CHECKPOINT
    board["seed"]=secrets.randbits(31)
    log("Connecting to local ComfyUI")
    comfy.ensure()
    for i,shot in enumerate(board["shots"]):
        log(f"Drawing scene {i+1} of {len(board['shots'])} · {shot['intensity']}")
        path=folder/f"scene{i:04}.png"
        shot['image']=str(path.relative_to(dest))
        shot['seed']=board['seed']+i
        comfy.draw(shot['prompt'],shot['seed'],path)
    (dest/"storyboard.json").write_text(json.dumps(board,indent=2))
    return ["-framerate","1","-i",folder/"scene%04d.png"],camera(board['shots'])

def scenes(cues,duration,dest,log):
    board=plan(cues,duration,log)
    return pictures(board,dest,log)
