"""Night exteriors and interiors drawn locally for story beats."""
import math, random
import numpy as np
from PIL import Image, ImageDraw

THEMES = {
    "monitor": "screen computer laptop ai recording audio video message phone tape call email online monitor",
    "cabin": "house home door room basement attic apartment kitchen family mother dad",
    "woods": "lost trees forest ran woods camping mountain trail dark shadow",
    "window": "saw night window sleep woke bed watch rain outside",
    "city": "city street car building office work school college police road",
}

def paint(theme, seed):
    r=random.Random(seed)
    Y,X=np.mgrid[:960,:540].astype('f')
    mx,my=r.choice([146,380]),r.randint(175,290)
    amber=seed%3==1
    horizon=np.array((224,127,69) if amber else (73,168,184))
    mist=np.exp(-((Y-530)/260)**2)
    halo=np.exp(-((X-mx)**2+(Y-my)**2)/17500)
    sky=[9,15,33]+mist[:,:,None]*horizon+halo[:,:,None]*[98,118,120]
    im=Image.fromarray(sky.clip(0,255).astype('uint8'))
    d=ImageDraw.Draw(im)
    ink='#070c18'
    for _ in range(185):
        x,y=r.randrange(540),r.randrange(350)
        d.point((x,y),'#ffe6bd')
    d.ellipse((mx-51,my-51,mx+51,my+51),'#fbe6bf')
    for _ in range(35):
        x,y=r.randrange(-100,540),r.randrange(80,415)
        d.polygon([(x,y),(x+75,y-6),(x+110,y-5),(x+180,y+1)],'#273953')
    for layer in range(3):
        y=425+layer*70
        color=['#345267','#203447','#132238'][layer]
        d.polygon([(x,y+r.randint(-28,28)) for x in range(0,571,30)]+[(560,960),(0,960)],color)
        if theme in ('woods','cabin'):
            for x in range(-10,560,13):
                h=r.randrange(50,180)
                for k in range(5):
                    a=y-h+k*h//6
                    w=(k+2)*h//36
                    d.polygon([(x,a),(x-w,a+h//3),(x+w,a+h//3)],color)
        else:
            for x in range(-15,550,48):
                top=y-r.randint(12,165)
                d.rectangle((x,top,x+46,y+40),color)
                d.line((x+12,top,x+12,top-24),color,2)
                for u in range(x+5,x+42,10):
                    for v in range(top+8,y,16):
                        if r.random()<.22:d.rectangle((u,v,u+4,v+6),r.choice(['#fac885','#7d9ca6']))
    d.rectangle((0,600,540,960),ink)
    for _ in range(250):
        x,y=r.randrange(540),r.randrange(600,960)
        d.line((x,y,x+r.randint(4,62),y),r.choice(['#142339','#233249','#364051']))
    if theme=='cabin':
        d.rectangle((78,390,452,608),'#161729')
        for y in range(405,608,13):d.line((78,y,452,y),'#313144',2)
        d.rectangle((340,260,382,368),ink)
        d.polygon([(42,398),(257,200),(490,398)],ink)
        d.line([(42,398),(257,200),(490,398)],'#ae8971',5)
        d.rectangle((225,462,301,609),ink)
        for x,y in [(110,452),(350,452),(231,311)]:
            d.rectangle((x,y,x+58,y+74),'#ffd38b',ink,5)
            d.line((x+29,y,x+29,y+74),ink,4)
            d.line((x,y+35,x+58,y+35),ink,4)
    if theme in ('window','monitor'):
        for x in [0,250,515]:d.rectangle((x,0,x+25,635),ink)
        for y in [0,315,610]:d.rectangle((0,y,540,y+32),ink)
        for _ in range(240):
            x,y=r.randrange(540),r.randrange(610)
            d.line((x,y,x-3,y+r.randrange(4,22)),'#7c9cae')
    if theme=='monitor':
        d.rounded_rectangle((35,265,510,677),13,ink,'#8296a0',4)
        d.rectangle((50,285,495,640),'#0e2734')
        for i in range(60,490,3):
            h=int(r.uniform(3,70)*(1+math.sin(i/14))*.7)
            d.line((i,382-h,i,382+h),'#61e9d3',2)
        for i in range(8):
            d.line((71,540+i*10,r.randint(150,450),540+i*10),'#388b94',3)
        d.ellipse((253,651,260,658),'#ff6732')
    if theme in ('woods','city','cabin'):
        for x in [10,514]:
            d.polygon([(x-28,835),(x+22,835),(x+13,0),(x-11,0)],ink)
            for y in [10,143,305]:
                a=1 if x<100 else -1
                d.polygon([(x,y+90),(x+a*86,y),(x+a*175,y-36),(x+a*86,y+19),(x,y+139)],ink)
    # Rim-lit figure facing the scene.
    x=r.choice([164,340]) if theme!='monitor' else 110
    y=598 if theme!='monitor' else 502
    d.polygon([(x-37,y+70),(x+32,y+70),(x+40,y+144),(x-44,y+145)],ink)
    d.ellipse((x-64,y-65,x+64,y+101),ink,'#3b4552',1)
    for i in range(-60,61,8):
        top=y-int(math.sqrt(4250-i*i))
        d.polygon([(x+i-12,top+24),(x+i+r.randrange(-18,14),top-r.randrange(8,32)),(x+i+17,top+23)],ink)
    d.polygon([(x-181,960),(x-146,y+172),(x-66,y+116),(x+63,y+116),(x+143,y+169),(x+188,960)],'#111928')
    d.line([(x-150,932),(x-140,y+173),(x-70,y+126),(x+71,y+126),(x+141,y+174)],'#61727c',4)
    d.polygon([(x-105,y+154),(x-60,y+100),(x+60,y+100),(x+105,y+154),(x,y+235)],ink)
    d.line([(x-105,y+154),(x,y+215),(x+105,y+154)],'#263449',6)
    vignette=np.clip(1-.32*((X-270)/270)**2-.32*((Y-480)/480)**2,.3,1)
    grain=np.random.default_rng(seed).normal(0,4,X.shape)
    return Image.fromarray((np.asarray(im)*vignette[:,:,None]+grain[:,:,None]).clip(0,255).astype('uint8'))

def scenes(cues,duration,folder):
    count=max(1,round(duration/5))
    frames=math.ceil(duration*30/count)
    last=None
    for i in range(count):
        terms=[w.lower().strip('.,!?') for t,w in cues if i*frames<=30*t<(i+1)*frames]
        scores={k:sum(1/(1+j/4) for j,w in enumerate(terms) if w in v.split()) for k,v in THEMES.items() if k!=last}
        theme=max(scores,key=scores.get)
        if not scores[theme]:theme=random.choice(list(scores))
        paint(theme,random.randrange(2**32)).save(folder/f'scene{i:04}.jpg',quality=95)
        last=theme
    return ['-framerate','1','-i','scene%04d.jpg'],(
        f"scale=2160:3840,zoompan=z='1.001+0.10*mod(on,{frames})/{frames}':"
        f"x='iw/2-iw/zoom/2':y='ih/2-ih/zoom/2':d={frames}:s=1080x1920:fps=30,")
