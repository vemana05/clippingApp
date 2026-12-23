from functools import lru_cache
import wave, tempfile, sys, threading
from pathlib import Path
from . import ROOT, ffmpeg, run

DIR=ROOT/'.bin'/'voices'
NAMES=dict(Michael='am_michael',George='bm_george',Lewis='bm_lewis',Fable='bm_fable',DanielUK='bm_daniel',Onyx='am_onyx',Fenrir='am_fenrir',Blend='blend')
ALL=[*NAMES,'Ryan','Samantha','Daniel']
SAMPLE="Every night at three, someone knocked on my bedroom door. Last night, I finally opened it. The knocking came from inside the room."

@lru_cache(maxsize=1)
def engine():
    from kokoro_onnx import Kokoro
    return Kokoro(str(DIR/'kokoro.onnx'),str(DIR/'voices.bin'))

def speak(line,name,d,level):
    (d/'text').write_text(line)
    src='speech.wav'
    if name in NAMES:
        k=engine()
        voice=NAMES[name]
        if voice=='blend':
            voice=k.get_voice_style('bm_george')*.7+k.get_voice_style('am_onyx')*.3
        samples,rate=k.create(line,voice=voice,lang='en-gb' if name in ('George','Lewis','Fable','DanielUK','Blend') else 'en-us',speed=.90 if name=='Onyx' else 1.0 if name=='Michael' else 1.03,sentence_pause=.30 if name=='Michael' else .17+.1*level)
        with wave.open(str(d/src),'wb') as out:
            out.setparams((1,2,rate,0,'NONE',''))
            out.writeframes((samples.clip(-1,1)*32767).astype('<i2').tobytes())
    elif name=='Ryan':
        run(sys.executable,'-m','piper','-m',DIR/'en_US-ryan-medium.onnx','-i','text','-f',src,'--length-scale','1.14',cwd=d)
    elif name in ('Daniel','Samantha'):
        src='speech.aiff'
        run('say','-v',name,'-r','176','-f','text','-o',src,cwd=d)
    else:raise ValueError('Unknown voice')
    filters='aresample=24000'
    if level:
        filters+=f',asetrate={round(24000*(1-level*.045))},aresample=24000,highpass=f=65,aecho=0.96:0.98:48:{.025*level}'
    ffmpeg('-i',src,'-af',filters if level else 'anull','-ac','1','-ar','24000','-f','s16le','master.raw',cwd=d)
    ffmpeg('-f','s16le','-ar','24000','-ac','1','-i','master.raw','-af','anull','-ac','1','-ar','16000','-f','s16le','audio.raw',cwd=d)

def speak_as(line,voice,d,speed=1.0,pitch=1.0,echo=0.0):
    """One character's line in a Kokoro voice, optionally pitched and echoed; writes master.raw."""
    samples,rate=engine().create(line,voice=voice,lang='en-gb' if voice[:1]=='b' else 'en-us',speed=speed)
    with wave.open(str(d/'speech.wav'),'wb') as out:
        out.setparams((1,2,rate,0,'NONE',''))
        out.writeframes((samples.clip(-1,1)*32767).astype('<i2').tobytes())
    filters='aresample=24000'
    if pitch!=1:filters+=f',asetrate={round(24000*pitch)},aresample=24000'
    if echo:filters+=f',aecho=0.9:0.9:70|140:{echo}|{echo*.6}'
    ffmpeg('-i','speech.wav','-af',filters,'-ac','1','-ar','24000','-f','s16le','master.raw',cwd=d)

QWEN_PY=ROOT/'.bin'/'tts-venv'/'bin'/'python'
QWEN_CACHE=Path.home()/'.cache'/'huggingface'/'hub'/'models--mlx-community--Qwen3-TTS-12Hz-1.7B-VoiceDesign-bf16'

def qwen_ready():
    return QWEN_PY.exists() and QWEN_CACHE.exists()

def BACKEND():
    """Which engine voices the drawn shorts; part of the voice cache key."""
    return 'qwen-design-1' if qwen_ready() else 'kokoro-1'

class _Qwen:
    """One long-lived voice server process (it exits by itself when idle)."""
    def __init__(self):
        self.proc=None;self.lock=threading.Lock()
    def _start(self):
        import subprocess,json
        self.proc=subprocess.Popen([str(QWEN_PY),str(Path(__file__).with_name('tts_server.py'))],
                                   stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,text=True,bufsize=1)
        first=self.proc.stdout.readline()
        if not first or not json.loads(first).get('ready'):
            self.proc.kill();self.proc=None
            raise RuntimeError('voice server did not start')
    def say(self,text,instruct,seed,out):
        import json
        with self.lock:
            for attempt in range(2):
                if self.proc is None or self.proc.poll() is not None:self._start()
                try:
                    self.proc.stdin.write(json.dumps(dict(text=text,instruct=instruct,seed=seed,out=str(out)))+'\n')
                    self.proc.stdin.flush()
                    reply=self.proc.stdout.readline()
                    if reply:break
                except (BrokenPipeError,OSError):pass
                self.proc=None
            else:raise RuntimeError('voice server stopped')
            got=json.loads(reply)
            if 'error' in got:raise RuntimeError(got['error'])

QWEN=_Qwen()

def _instruct(speaker):
    words=speaker.get('design','')
    mood=speaker.get('mood')
    if mood:words+=f' Delivery: {mood}.'
    if speaker.get('whisper'):words+=' Whispering, very quietly.'
    return words

def _kokoro(text,speaker):
    import numpy as np
    k=speaker['kokoro']
    samples,rate=engine().create(text,voice=k['voice'],lang='en-gb' if k['voice'][:1]=='b' else 'en-us',speed=k.get('speed',1.0))
    x=np.asarray(samples,dtype='float32')
    if rate!=24000:x=np.interp(np.arange(0,len(x),rate/24000),np.arange(len(x)),x).astype('float32')
    if k.get('pitch',1)!=1:
        # Lower the pitch by playing it slower, like a tape.
        x=np.interp(np.arange(0,len(x),k['pitch']),np.arange(len(x)),x).astype('float32')
    return x

def perform(text,speaker,folder):
    """Float samples at 24 kHz of one speaker saying text."""
    import numpy as np,zlib,soundfile
    if qwen_ready():
        out=Path(folder)/'qwen_part.wav'
        # Same seed for the same character keeps their voice steady across lines.
        seed=zlib.crc32(speaker.get('id','narrator').split('_')[0].encode())
        try:
            QWEN.say(text,_instruct(speaker),seed,out)
            x,rate=soundfile.read(str(out),dtype='float32')
            if x.ndim>1:x=x.mean(axis=1)
            if rate!=24000:x=np.interp(np.arange(0,len(x),rate/24000),np.arange(len(x)),x).astype('float32')
            return x
        except Exception as exc:
            print('Voice server failed, using the basic voice:',exc,file=sys.stderr)
    return _kokoro(text,speaker)

if __name__=='__main__':
    with tempfile.TemporaryDirectory() as folder:
        from pathlib import Path
        d=Path(folder)
        for name in ALL:
            for level in (0,2):
                target=DIR/f'{name}-{level}.mp3'
                if target.exists():continue
                speak(SAMPLE,name,d,level)
                ffmpeg('-f','s16le','-ar','16000','-ac','1','-i','audio.raw','-af','loudnorm=I=-16','-ar','24000',target,cwd=d)
                print(target.name,flush=True)
