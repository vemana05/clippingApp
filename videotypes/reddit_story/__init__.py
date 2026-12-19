"""Local story narration and vertical video rendering on macOS."""
import sys, functools, random, re, shutil, subprocess, tempfile, wave
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
NAME, TYPE_ID = "Reddit story", "reddit_story"

def default_settings():
    return dict(story="", voice="Samantha", background=None)

def run(*args, cwd=None):
    subprocess.run(list(map(str,args)), cwd=cwd, check=True, stdin=subprocess.DEVNULL)

def ffmpeg(*args, cwd=None):
    import imageio_ffmpeg
    run(imageio_ffmpeg.get_ffmpeg_exe(), "-nostdin","-loglevel","error","-y",*args,cwd=cwd)

@functools.lru_cache(maxsize=1)
def model():
    import torch, whisper
    torch.set_num_threads(4)
    return whisper.load_model("small",device="cpu")

def narrate(text, voice, folder, mystery=False):
    import whisper, numpy as np
    from whisper.timing import find_alignment, merge_punctuations
    from whisper.tokenizer import get_tokenizer
    tok=get_tokenizer(True,language="en",task="transcribe")
    groups=[]
    for w in text.split():
        if not groups or len(groups[-1])>=44 or (len(groups[-1])>=24 and groups[-1][-1].endswith((".","?","!"))):
            groups.append([])
        groups[-1].append(w)
    cues=[]
    with wave.open(str(folder/"voice.wav"),"wb") as out:
        out.setparams((1,2,16000,0,"NONE",""))
        for group in groups:
            line=" ".join(group)
            (folder/"text").write_text(line)
            if voice=="Ryan":
                run(sys.executable,"-m","piper","-m",ROOT/".bin/voices/en_US-ryan-medium.onnx",
                    "-i","text","-f","speech.wav","--length-scale","1.14",cwd=folder)
            else:
                run("say","-v",voice,"-r","185" if mystery else "176","-f","text","-o","speech.aiff",cwd=folder)
            ffmpeg("-i","speech.wav" if voice=="Ryan" else "speech.aiff","-ac","1","-ar","16000","-f","s16le","audio.raw",cwd=folder)
            raw=(folder/"audio.raw").read_bytes()
            audio=np.frombuffer(raw,dtype="<i2").astype("float32")/32768
            offset=out.tell()/16000
            out.writeframes(raw)
            mel=whisper.log_mel_spectrogram(whisper.pad_or_trim(audio))
            words=find_alignment(model(),tok,tok.encode(" "+line,allowed_special=set(),disallowed_special=()),mel,min(3000,len(audio)//160))
            merge_punctuations(words, "“([{", ".,!?;:…’”)]}")
            for word in words:
                if word.word.strip():
                    cues.append((offset+word.start,word.word.strip()))
    return cues,offset+len(audio)/16000

def stamp(t):
    n=round(t*100)
    return f"{n//360000}:{n//6000%60:02}:{n//100%60:02}.{n%100:02}"

def subtitles(cues,duration,path,mystery=False):
    with path.open("w") as f:
        f.write("""[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 0
[V4+ Styles]
Format: Name,Fontname,Fontsize,PrimaryColour,SecondaryColour,OutlineColour,BackColour,Bold,Italic,Underline,StrikeOut,ScaleX,ScaleY,Spacing,Angle,BorderStyle,Outline,Shadow,Alignment,MarginL,MarginR,MarginV,Encoding
Style: Main,Montserrat Black,86,&H00FFFFFF,&H00FFFFFF,&H00120810,&H70000000,0,0,0,0,100,100,0,0,1,7,4,5,95,125,0,1
[Events]
Format: Layer,Start,End,Style,Name,MarginL,MarginR,MarginV,Effect,Text
""")
        for i,(start,word) in enumerate(cues):
            stop=cues[i+1][0] if i+1<len(cues) else duration
            if mystery:
                clean=re.sub(r'[{}\\]','',word).strip('.,!?;:“”"').upper()
                if not clean:continue
                size=min(82, int(1260/max(1,len(clean))))
                caption=r"{\i1\fs"+str(size)+r"\fscx92\fscy92\t(0,65,\fscx100\fscy100)}"+clean
                f.write(f"Dialogue: 0,{stamp(start if i else 0)},{stamp(stop)},Main,,0,0,0,,{caption}\n")
                continue
            block=[]
            for j in range(i//3*3,min(len(cues),i//3*3+3)):
                w=re.sub(r'[{}\\]','',cues[j][1]).upper()
                block.append(r'{\c&H42DDFF&}'+w+r'{\r}' if j==i else w)
            f.write(f"Dialogue: 0,{stamp(start if i else 0)},{stamp(stop)},Main,,0,0,0,,{' '.join(block)}\n")

def generate(settings,out_dir,log=print):
    text=" ".join(settings["story"].split())
    if not text or len(text)>12000 or "[[" in text:
        raise ValueError("Enter 1–12,000 characters without speech commands.")
    mystery=settings.get("style")=="mystery"
    voice=settings.get("voice","Samantha")
    if voice not in ("Samantha","Daniel","Ryan"): raise ValueError("Unknown voice")
    dest=Path(out_dir).resolve()
    dest.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dest) as tmp:
        d=Path(tmp)
        log("Recording narration and timing captions")
        cues,duration=narrate(text,voice,d,mystery)
        if not cues: raise ValueError("Please include spoken words.")
        subtitles(cues,duration,d/"words.ass",mystery)
        shutil.copy(ROOT/"fonts/Montserrat-Black.ttf",d)
        bg=settings.get("background")
        motion=""
        if not bg and not mystery:
            choices=list((ROOT/"gameplay").glob("*.mp4"))
            bg=random.choice(choices) if choices else None
        if bg:
            inputs=["-stream_loop","-1","-i",Path(bg).resolve()]
        elif mystery:
            from .noir import scenes
            log("Illustrating the story")
            inputs,motion=scenes(cues,duration,d)
        else:
            inputs=["-f","lavfi","-i","gradients=s=540x960:r=30:c0=0x120d32:c1=0x5045bc:c2=0x112345:c3=0x167c89:n=4:speed=0.035:type=spiral"]
        target=dest/"story.mp4"
        log("Rendering vertical video")
        ffmpeg(*inputs,"-i","voice.wav","-map","0:v:0","-map","1:a:0","-t",str(duration),
               "-vf",motion+"fps=30,scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,setsar=1,eq=brightness=-0.08,ass=words.ass:fontsdir=.",
               "-af","loudnorm=I=-14:TP=-1.5:LRA=11","-ar","48000","-c:v","libx264","-preset","veryfast","-crf","19","-pix_fmt","yuv420p","-c:a","aac","-movflags","+faststart",d/"finished.mp4",cwd=d)
        (d/"finished.mp4").replace(target)
    return [dict(path=target,caption=text[:120],hashtags=["#storytime"],ai_generated=True,part=None,meta={"seconds":duration})]
