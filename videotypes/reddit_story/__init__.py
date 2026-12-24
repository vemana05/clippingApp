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

def narrate(text, voice, folder, mystery=False, level=0, beats=None):
    import whisper, numpy as np
    from whisper.timing import find_alignment, merge_punctuations
    from whisper.tokenizer import get_tokenizer
    tok=get_tokenizer(True,language="en",task="transcribe")
    groups=[]
    for sentence in re.split(r'(?<=[.!?])\s+',text):
        words=sentence.split()
        while words:
            n=min(len(words),44)
            if len(words)>44:
                n=next((i for i in range(44,16,-1) if words[i-1].endswith((",",":",";","—"))),40)
            if not groups or len(groups[-1])+n>44:
                groups.append([])
            groups[-1].extend(words[:n])
            words=words[n:]
    if beats:
        groups=[]
        chunks=[]
        for i,(_,line) in enumerate(beats):
            if not groups or len(groups[-1])+len(line.split())>36:
                groups.append([])
                chunks.append([])
            groups[-1].extend(line.split())
            pause=2.45 if i==len(beats)-1 else .78 if i==len(beats)-2 else .48 if i==0 else .24
            chunks[-1].append((line,pause))
    spans=list(re.finditer(r"\S+",text))
    position=0
    cues=[]
    boundaries=[]
    with wave.open(str(folder/"voice.wav"),"wb") as out:
        out.setparams((1,2,24000,0,"NONE",""))
        for index,group in enumerate(groups):
            first=spans[position].start()
            position+=len(group)
            line=text[first:spans[position-1].end()]
            from .voices import speak
            clips=[]
            for phrase,pause in (chunks[index] if beats else [(line,0)]):
                speak(phrase,voice,folder,level)
                pcm=(folder/"master.raw").read_bytes()
                if beats:
                    # Keep the speaker's pitch. Stretch only unusually quick lines.
                    tempo=max(.78,min(1.0,len(pcm)/48000*170/(60*len(phrase.split()))))
                    if tempo<.99:
                        ffmpeg("-f","s16le","-ar","24000","-ac","1","-i",folder/"master.raw",
                               "-af",f"atempo={tempo}","-f","s16le",folder/"paced.raw")
                        pcm=(folder/"paced.raw").read_bytes()
                boundaries.append((out.tell()+sum(map(len,clips))/2)/24000)
                clips.append(pcm+bytes(2*round(pause*24000)))
            master=b"".join(clips)
            if beats:
                (folder/"master.raw").write_bytes(master)
                ffmpeg("-f","s16le","-ar","24000","-ac","1","-i",folder/"master.raw",
                       "-ar","16000","-f","s16le",folder/"audio.raw")
            raw=(folder/"audio.raw").read_bytes()
            audio=np.frombuffer(raw,dtype="<i2").astype("float32")/32768
            if out.tell() and not beats:
                out.writeframes(bytes(2*4800))
            offset=out.tell()/24000
            out.writeframes((folder/"master.raw").read_bytes())
            mel=whisper.log_mel_spectrogram(whisper.pad_or_trim(audio))
            words=find_alignment(model(),tok,tok.encode(" "+line,allowed_special=set(),disallowed_special=()),mel,min(3000,len(audio)//160))
            merge_punctuations(words, "“([{", ".,!?;:…’”)]}")
            for word in words:
                if word.word.strip():
                    cues.append((offset+word.start,word.word.strip()))
    with wave.open(str(folder/"voice.wav"),"rb") as recording:
        duration=recording.getnframes()/recording.getframerate()
    if beats:
        import json
        (folder/"beats.json").write_text(json.dumps(boundaries))
    return cues,duration

def stamp(t):
    n=round(t*100)
    return f"{n//360000}:{n//6000%60:02}:{n//100%60:02}.{n%100:02}"

def subtitles(cues,duration,path,mystery=False,big=False):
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
        if mystery:
            # Karaoke lines like horror story shorts: the whole phrase stays on
            # screen, the spoken word turns yellow, upcoming words are grey.
            chunks,current=[],[]
            for i,(start,word) in enumerate(cues):
                clean=re.sub(r'[{}\\]','',word).strip()
                if not clean.strip('.,!?;:“”"'):continue
                if clean[0] in ":’'" and (current or chunks):
                    # Rejoin split tokens like 3 / :12 and don't / 't.
                    last=current if current else chunks[-1]
                    last[-1]=(last[-1][0],last[-1][1]+clean)
                    continue
                current.append((start,clean))
                # A sentence end always closes the phrase, so words from the next line never
                # appear over this line's picture. Phrases are split evenly (2+2, not 3+1).
                bare=clean.rstrip('”"’)')
                end_mark=bare[-1:] if bare else ''
                if end_mark in '.!?…' or end_mark in ',;:' and len(current)>=2:
                    size=3 if big else 5
                    parts=-(-len(current)//size)
                    for p_ in range(parts):
                        a,b=len(current)*p_//parts,len(current)*(p_+1)//parts
                        chunks.append(current[a:b])
                    current=[]
            while current:
                chunks.append(current[:3 if big else 5]);current=current[3 if big else 5:]
            for n,chunk in enumerate(chunks):
                end=chunks[n+1][0][0] if n+1<len(chunks) else duration
                for k,(start,_) in enumerate(chunk):
                    stop=chunk[k+1][0] if k+1<len(chunk) else end
                    begin=0 if n==0 and k==0 else start
                    words=[]
                    for j,(_,w) in enumerate(chunk):
                        colour='&H00D7FF&' if j==k else '&HFFFFFF&' if j<k else '&HB4B4B4&'
                        words.append(r'{\c'+colour+'}'+w)
                    pop=r'{\fscx94\fscy94\t(0,80,\fscx100\fscy100)}' if k==0 else ''
                    f.write(f"Dialogue: 0,{stamp(begin)},{stamp(stop)},Main,,0,0,0,,{pop}{{\\fs{104 if big else 70}}}{' '.join(words)}\n")
            return
        for i,(start,word) in enumerate(cues):
            stop=cues[i+1][0] if i+1<len(cues) else duration
            block=[]
            for j in range(i//3*3,min(len(cues),i//3*3+3)):
                w=re.sub(r'[{}\\]','',cues[j][1]).upper()
                block.append(r'{\c&H42DDFF&}'+w+r'{\r}' if j==i else w)
            f.write(f"Dialogue: 0,{stamp(start if i else 0)},{stamp(stop)},Main,,0,0,0,,{' '.join(block)}\n")

def generate(settings,out_dir,log=print):
    text=settings["story"]
    if not text.strip() or len(text)>12000 or "[[" in text:
        raise ValueError("Enter 1–12,000 characters without speech commands.")
    mystery=settings.get("style")=="mystery"
    voice=settings.get("voice","Michael")
    from .voices import ALL
    level=max(0,min(2,int(settings.get("level",0))))
    if voice not in ALL: raise ValueError("Unknown voice")
    dest=Path(out_dir).resolve()
    dest.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dest) as tmp:
        d=Path(tmp)
        from .short import score
        log("Recording your full script and timing captions")
        if settings.get("beats") and settings["beats"][0][0].startswith("lib_"):
            from .performance import track
            from .shorts import speakers
            cues,duration,_=track(settings["beats"],settings["paintings"][0]["story"],d,speakers,log)
        else:
            cues,duration=narrate(text,voice,d,mystery,level,settings["beats"]) if settings.get("beats") else narrate(text,voice,d,mystery,level)
        boundaries=None
        if settings.get("beats"):
            import json
            from .sound import soundtrack
            boundaries=json.loads((d/"beats.json").read_text())
            log("Mixing dialogue, ambience and scene effects")
            library=settings["beats"][0][0].startswith("lib_")
            if library: shutil.copy(d/"voice.wav",d/"dialogue.wav")  # clean dialogue drives the characters' jaws
            picks=dict(settings["paintings"][0]["story"],_words=cues) if library else [(x or {}).get("anim") for x in settings.get("paintings") or []] or None
            effects=soundtrack(d/"voice.wav",settings["beats"],boundaries,picks)
        elif mystery:score(d/"voice.wav")
        if not cues: raise ValueError("Please include spoken words.")
        if boundaries:
            # Whisper may separate quotes and punctuation from the word they follow.
            cues=[(t,w) for t,w in cues if any(c.isalnum() for c in w)]
        library=bool(settings.get("beats")) and settings["beats"][0][0].startswith("lib_")
        subtitles(cues,duration-2.25 if boundaries else duration,d/"words.ass",mystery,library)
        if settings.get("beats"):
            captions=d/"words.ass"
            captions.write_text(captions.read_text().replace("1,7,4,5,95,125,0,1","1,7,4,2,112,154,250,1"))
            from . import kit
            if library and kit.available():
                # The horror kit draws its own captions, colored by speaker.
                captions.write_text("".join(l for l in captions.read_text().splitlines(True) if not l.startswith("Dialogue:")))
        shutil.copy(ROOT/"fonts/Montserrat-Black.ttf",d)
        bg=settings.get("background")
        motion=""
        if not bg and not mystery:
            choices=list((ROOT/"gameplay").glob("*.mp4"))
            bg=random.choice(choices) if choices else None
        if bg:
            inputs=["-stream_loop","-1","-i",Path(bg).resolve()]
        elif settings.get("beats"):
            from .cartoon import scenes
            paintings=settings.get("paintings")
            if library and paintings:
                paintings=[dict(paintings[0],story=dict(paintings[0]["story"],_dir=str(d)))]+list(paintings[1:])
            inputs,motion=scenes(settings["beats"],cues,duration,dest,log,boundaries,paintings)
        elif mystery:
            from .illustrate import scenes
            inputs,motion=scenes(cues,duration,dest,log)
        else:
            inputs=["-f","lavfi","-i","gradients=s=540x960:r=30:c0=0x120d32:c1=0x5045bc:c2=0x112345:c3=0x167c89:n=4:speed=0.035:type=spiral"]
        target=dest/"story.mp4"
        log("Rendering vertical video")
        finish=",fade=t=out:st=%.4f:d=1.45"%(duration-1.45) if boundaries else ""
        from . import kit
        kit_drawn=library and kit.available()  # the kit already draws dark; dimming again hides its detail
        if boundaries and settings["beats"][0][0].startswith("lib_"):
            finish=",fade=t=out:st=%.4f:d=0.4"%(duration-0.4)
        export=ffmpeg
        if boundaries:
            from .services import encode
            export=functools.partial(encode,duration=duration,log=log)
        export(*inputs,"-i","voice.wav","-map","0:v:0","-map","1:a:0","-t",str(duration),
               "-vf",motion+"fps=30,scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,setsar=1,"+("" if kit_drawn else "eq=brightness=-0.08,")+"ass=words.ass:fontsdir=."+finish,
               "-af","loudnorm=I=-14:TP=-1.5:LRA=11","-ar","48000","-c:v","libx264","-preset","veryfast","-crf","17" if boundaries else "19","-pix_fmt","yuv420p","-c:a","aac","-b:a","192k","-movflags","+faststart",d/"finished.mp4",cwd=d)
        import json,datetime
        meta=dict(video_type=TYPE_ID,source=settings.get("source") or "pasted",hook_text=re.split(r'(?<=[.!?])\s+',text)[0],
                  hook_version="local-placeholder",duration_seconds=duration,created_at=datetime.datetime.now().astimezone().isoformat(),
                  ai_generated=True,voice=voice,voice_effect=level,style=settings.get("style","classic"),
                  rewritten=False,script=text,timing=[dict(start=float(t),word=w) for t,w in cues])
        if mystery and not bg:
            meta.update(storyboard="storyboard.json",art="DreamShaper 8 LCM",effects="horror")
        if settings.get("beats"):
            meta.update(title=settings["title"],art="DreamShaper illustrated" if settings.get("paintings") else "Painted comic" if settings["beats"][0][0]=="booth00" else "Original vector cartoon",hook_version="original",sound_events=effects,beat_times=boundaries)
            log("Rendering · Checking audio and video duration")
            from .sound import verify
            verify(d/"finished.mp4",duration)
        (dest/"story.json").write_text(json.dumps(meta,indent=2))
        (d/"finished.mp4").replace(target)
    return [dict(path=target,caption=text[:120],hashtags=["#storytime"],ai_generated=True,part=None,meta={"seconds":duration})]
