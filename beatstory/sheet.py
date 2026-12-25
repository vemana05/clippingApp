"""Puts many frames in one picture so they can be looked at together.  sheet.py out.jpg <columns> <height of each> files..."""
import sys,cv2,numpy as np
o,c,h=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]); L=[]
for p in sys.argv[4:]:
    x=cv2.imread(p); x=cv2.resize(x,(int(h*9/16),h),interpolation=cv2.INTER_AREA); cv2.putText(x,'/'.join(p.split('/')[-2:])[:-4],(5,18),0,.45,(255,255,255),1,cv2.LINE_AA); L.append(x)
while len(L)%c: L.append(L[0]*0)
cv2.imwrite(o,np.vstack([np.hstack(L[i:i+c]) for i in range(0,len(L),c)]),[1,88])
