"""How lively is a finished film: movement, fire, scene changes a minute, bass through the song.  energy.py film.mp4 (good films: 25+ scene changes a minute, bass quiet-loud-quiet)"""
import sys,subprocess,numpy as np
f=sys.argv[1]; FF=__import__('os').path.join(__import__('os').path.dirname(__import__('os').path.abspath(__file__)),'../.bin/ffmpeg')
r=np.frombuffer(subprocess.run([FF,'-v','error','-i',f,'-vf','scale=54:96','-pix_fmt','rgb24','-f','rawvideo','-'],capture_output=True).stdout,np.uint8).reshape(-1,96,54,3).astype('f4')
a=np.frombuffer(subprocess.run([FF,'-v','error','-i',f,'-ac','1','-ar','11025','-f','f32le','-'],capture_output=True).stdout,'f4')
d=np.abs(np.diff(r,axis=0)).mean((1,2,3)); R,G,B=r[...,0],r[...,1],r[...,2]
fire=((R>215)&(G>110)&(B<130)).mean((1,2)); n=len(r)/30
h=np.stack([np.histogramdd(x.reshape(-1,3),bins=(6,6,6),range=[(0,256)]*3)[0].ravel()/5184 for x in r[::3]])
cut=np.abs(h[4:]-h[:-4]).sum(1); c=[i for i in range(1,len(cut)-1) if cut[i]>.9 and cut[i]==cut[max(0,i-5):i+6].max()]
fr=np.abs(np.fft.rfft(a[:len(a)//2048*2048].reshape(-1,2048),axis=1)); hz=np.fft.rfftfreq(2048,1/11025); bass=np.sqrt((fr[:,(hz>30)&(hz<150)]**2).mean(1)); L=np.sqrt((a[:len(a)//2048*2048].reshape(-1,2048)**2).mean(1))
s=lambda x,k:' '.join('%4.1f'%v for v in [x[int(len(x)*i/k):int(len(x)*(i+1)/k)].mean() for i in range(k)])
print(f"{f}: {n:.0f}s motion {d.mean():.1f} first3s {d[:90].mean():.1f} fiery-pixels {100*fire.mean():.1f}% big scene changes/min {len(c)/n*60:.0f} loudness {L.mean():.3f} bass {bass.mean():.1f}\n  motion by tenth {s(d,10)}\n  bass by tenth   {s(bass,10)}")
