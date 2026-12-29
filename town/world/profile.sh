#!/bin/zsh
# draws the three profile picture options and a preview of them as TikTok circles
cd "${0:a:h}/../.."; O="$PWD/output/town/profile"; mkdir -p "$O"; PATH="$PATH:/Applications/Blender.app/Contents/MacOS"; export TOWN_FONT=Montserrat-900.ttf
for s in rich muddy night; do (blender -b --python town/world/profile.py -- $s "$O/$s.png" --res 1080x1080 --samples 64 > "$O/$s.log" 2>&1; grep -E "RENDERED|^[A-Za-z]*Error:|line [0-9]" "$O/$s.log" | tail -3) & done; wait
venv/bin/python - <<'P'
from PIL import Image,ImageDraw
O='output/town/profile/'; W=Image.new('RGB',(1560,680),'#111')
for i,n in enumerate(('rich','muddy','night')):
    im=Image.open(O+n+'.png').convert('RGB')
    for s,x,y in ((500,10+i*520,10),(96,210+i*520,550)):
        m=Image.new('L',(s*4,s*4)); ImageDraw.Draw(m).ellipse((0,0,s*4,s*4),fill=255); W.paste(im.resize((s,s),Image.LANCZOS),(x,y),m.resize((s,s)))
W.save(O+'compare.jpg',quality=92)
P
