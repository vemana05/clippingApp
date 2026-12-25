"""Lists the stretches of each film that have no words on screen.  python beatstory/check_captions.py"""
import re,sys
import os; B=os.path.dirname(os.path.abspath(__file__))+"/"
for n,e in (('pratap',92),('rani',117),('udham',100)):
    s=open(B+f'finish_{n}.py').read(); s=s[s.index('CAPS = ['):]; s=s[:s.index('RAYS')]
    c=sorted((int(a),int(b)) for a,b in re.findall(r'\((\d+), (\d+), \.\d+, \[',s)); t=0; g=[]
    for a,b in c:
        if a>t: g.append((t,a))
        t=max(t,b)
    print(n,'no words at beats',g,'ends',t,'of',e)
import captions; captions.check()
