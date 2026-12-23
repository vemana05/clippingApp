"""Audio finishing for verbatim story narration."""

def score(path):
    """Mix a quiet original suspense cue beneath the already aligned voice."""
    import numpy as np, wave
    with wave.open(str(path),'rb') as src:
        params=src.getparams()
        voice=np.frombuffer(src.readframes(src.getnframes()),dtype='<i2').astype(float)
    t=np.arange(len(voice))/params.framerate
    phase=2*np.pi*t
    bed=.42*np.sin(55*phase)+.23*np.sin(82.4*phase)+.18*np.sin(110.15*phase)
    for i,note in enumerate([330,392,311,247,294,262,247,220]):
        u=(t-1.7*i)%13.6
        bed+=np.exp(-1.7*u)*np.minimum(1,u*8)*np.sin(2*np.pi*note*u)
    fade=np.clip(np.minimum(t*2,(t[-1]-t)*1.4),0,1)
    mix=voice+bed*fade*np.sqrt(np.mean(voice**2))*.22
    with wave.open(str(path),'wb') as out:
        out.setparams(params)
        out.writeframes(mix.clip(-32767,32767).astype('<i2').tobytes())
