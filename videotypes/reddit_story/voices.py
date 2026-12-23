from functools import lru_cache
import wave, tempfile, sys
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
