"""Voices (Kokoro, free/local) + synthesized sound effects -> public/quill/mix.wav, src/quill/timing.json
Run from horror-kit: python3 tools/quill_audio.py <folder with kokoro-v1.0.int8.onnx and voices-v1.0.bin> .
Needs: pip install kokoro-onnx soundfile scipy"""
import json, sys, numpy as np, soundfile as sf
from scipy.signal import resample, butter, sosfilt
from kokoro_onnx import Kokoro
SR=48000; FPS=30; DUR=13.6
T=sys.argv[1]; OUT=sys.argv[2]
k=Kokoro(f"{T}/kokoro-v1.0.int8.onnx",f"{T}/voices-v1.0.bin")
rng=np.random.default_rng(4)
# speaker, text, voice, speed, pitch (<1 = deeper), start seconds
LINES=[("mom","Your tutor's here! She works for free!","af_heart",1.08,1.0,0.25),
 ("quill","One rule. Never leave a blank.","bf_emma",0.84,0.80,3.35),
 ("kid","Wait... who's behind me?","af_nicole",1.0,1.22,7.0),
 ("quill","Time's up.","bf_emma",0.72,0.74,11.1)]
mix=np.zeros(int(SR*DUR)); jaw={}; meta=[]
def put(a,t,g=1.0):
    i=int(t*SR); a=a[:max(0,len(mix)-i)]; mix[i:i+len(a)]+=a*g
def filt(a,f,kind): return sosfilt(butter(3,f,kind,fs=SR,output='sos'),a)
env=np.zeros(int(FPS*DUR))
for s,txt,v,sp,p,t in LINES:
    a,r=k.create(txt,voice=v,speed=sp,lang="en-gb" if v[0]=="b" else "en-us")
    a=resample(a,int(len(a)*SR/r/p)); a/=np.abs(a).max()
    if s=="quill":
        low=np.interp(np.arange(len(a))*0.985,np.arange(len(a)),a); a=a*.8+low*.35
        d=int(.09*SR); e=np.zeros(len(a)+4*d); e[:len(a)]=a
        for n in range(1,5): e[n*d:n*d+len(a)]+=a*.22/n
        a=e
    put(a,t,.62); end=t+len(a)/SR; meta.append(dict(speaker=s,text=txt,start=t,end=round(end,2)))
    if s=="quill":
        for f in range(len(env)):
            i=int((f/FPS-t)*SR)
            if 0<=i<len(a): env[f]=max(env[f],np.sqrt((a[i:i+1600]**2).mean()))
env=np.clip(env/(env.max()+1e-6)*1.25,0,1)
n=len(mix); t=np.arange(n)/SR
# low drone, swelling to the end
dr=sum(np.sin(2*np.pi*f*t+np.sin(2*np.pi*.13*t+f))*g for f,g in((49,.5),(51.4,.4),(73.6,.22),(98.7,.1)))
mix+=dr*.075*np.interp(t,[0,1,3,9.4,9.7,10.4,13.6],[0,.5,.9,1.4,.15,1.6,.4])
mix+=filt(rng.normal(size=n),350,'low')*.05
def creak(d,f0,f1):
    m=int(d*SR); x=np.arange(m)/SR; f=np.interp(x,[0,d],[f0,f1])*(1+.12*np.sin(2*np.pi*3.1*x))
    pulse=(np.sin(np.cumsum(2*np.pi*f/SR))>.93)*rng.normal(1,.4,m)
    return filt(pulse,[350,2600],'band')*np.sin(np.pi*x/d)**.6
put(creak(1.5,34,70),.0,.35); put(creak(.7,60,38),2.3,.25)
def tap():
    m=int(.09*SR); x=np.arange(m)/SR
    return (np.sin(2*np.pi*900*x)*.4+np.sin(2*np.pi*310*x)+rng.normal(size=m)*.3)*np.exp(-x*70)
for i,tt in enumerate((5.55,5.63,5.71,5.79, 8.62,8.92,9.22)): put(tap(),tt,.33 if i<4 else .5)
def scratch(d):
    m=int(d*SR); return filt(rng.normal(size=m),[2200,6500],'band')*np.abs(np.sin(np.linspace(0,np.pi*d*9,m)))
put(scratch(.7),6.62,.12)
# stinger as she rises
m=int(1.7*SR); x=np.arange(m)/SR
st=sum(np.sin(2*np.pi*f*x*(1+.012*x)+3*np.sin(2*np.pi*7*x)*.2) for f in(311,329,466,494,740,784))*np.exp(-x*2.1)
st=np.tanh(st*.7)+np.sin(2*np.pi*55*x*np.exp(-x*.5))*np.exp(-x*3)*1.6
put(st,10.27,.36)
put(filt(rng.normal(size=int(.35*SR)),[300,2500],'band')*np.linspace(0,1,int(.35*SR))**2,9.95,.3)
mix=np.tanh(mix*1.25)*.85; f=int(.25*SR); mix[-f:]*=np.linspace(1,0,f)
sf.write(f"{OUT}/public/quill/mix.wav",mix,SR)
json.dump(dict(lines=meta,jaw=[round(float(v),3) for v in env]),open(f"{OUT}/src/quill/timing.json","w"))
for m in meta: print(m)
print("peak",abs(mix).max())
