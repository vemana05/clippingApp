"""Does the picture hit on the beat? Share of beats with a visible hit.  python beatstory/check_beats.py rani_full_v2.mp4 118.84"""
import cv2,numpy as np,wave,sys,subprocess,os
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); FF=ROOT+"/.bin/ffmpeg"; O=ROOT+"/output/beat_stories/"
name,bpm=sys.argv[1],float(sys.argv[2]); T=60/bpm; FIRST=float(sys.argv[3]) if len(sys.argv)>3 else 0      # second of the first beat
r=subprocess.run([FF,'-v','error','-i',O+name,'-vf','scale=108:192','-f','rawvideo','-pix_fmt','gray','-'],capture_output=True).stdout; g=np.frombuffer(r,'u1').reshape(-1,192,108).astype('f4')
a=np.frombuffer(subprocess.run([FF,'-v','error','-i',O+name,'-vn','-ac','1','-ar','44100','-f','s16le','-'],capture_output=True).stdout,'<i2')/32768.
H=441; S=np.abs(np.fft.rfft(np.lib.stride_tricks.sliding_window_view(a,1764)[::H]*np.hanning(1764),axis=1)); lo=np.log1p(30*S[:,1:6]).sum(1); hi=np.log1p(30*S[:,6:]).sum(1)
w=np.hanning(192*1)[:,None]*np.hanning(108); sh=np.array([cv2.phaseCorrelate(p*w.astype('f4'),q*w.astype('f4'))[0] for p,q in zip(g,g[1:])]); sh=np.vstack([[0,0],sh]); mv=np.hypot(sh[:,0],sh[:,1]).clip(0,8)
d=np.r_[0,np.abs(np.diff(g,axis=0)).mean((1,2))]; L=g.mean((1,2)); cut=d>np.median(d)*5; d=np.minimum(d,np.percentile(d,97)); jerk=np.r_[0,np.maximum(0,np.diff(d))]
def fold(v,dt,n=8):
    t=np.arange(len(v))*dt-FIRST; k=((t/T)%1*n).astype(int); m=np.array([v[k==i].mean() for i in range(n)]); return ' '.join(f'{q:5.2f}' for q in m/m.mean())
print(name); print(' beat phase   ',' '.join(f'{i/8:5.2f}' for i in range(8)))
for n,v,dt in (('bass onset',np.r_[0,np.maximum(0,np.diff(lo))],.01),('high onset',np.r_[0,np.maximum(0,np.diff(hi))],.01),('picture change',d,1/30),('camera shift',mv,1/30),('sudden start',jerk,1/30)): print(f' {n:14s}',fold(v,dt))
# share of beats with a clear visible hit within 3 frames
tb=np.arange(FIRST,len(d)/30-T,T); hit=[]
for b in tb:
    i=int(round(b*30)); hit.append(max(d[max(0,i-1):i+4])>1.35*np.median(d[max(0,i-9):i+10]))
print(' visible hit per beat:',''.join('X' if h else '.' for h in hit),f'{np.mean(hit):.2f}')
