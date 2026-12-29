"""Accuracy test, run by hand when the model changes. Uses state.json and data/. Writes backtest.json."""
import json,os,datetime as D
os.chdir(os.path.dirname(os.path.abspath(__file__)))
from model import *
from sources import *
st=json.load(open('state.json'));t=D.date.today();r=lambda x:round(float(x),4);o={};R=[]
for l,q in L.items():
    x=bt(main_league(l,st,t)[0],day('2026-01-01'),t.toordinal(),500,10);R.append(x);s=score(x);o[l]=[s['n'],r(s['acc']),r(s['home']),r(s['exact'])]
al=np.vstack(R);s=score(al);p=al[:,:3].max(1);hit=al[:,:3].argmax(1)==al[:,3];cal=[]
for lo,hi in((.33,.4),(.4,.5),(.5,.6),(.6,.7),(.7,1.01)):
    q=(p>=lo)&(p<hi);cal.append([lo,hi,int(q.sum()),r(p[q].mean()),r(hit[q].mean())])
o['all']=dict(n=s['n'],acc=r(s['acc']),home=r(s['home']),exact=r(s['exact']),cal=cal)
# Undated leagues: predict this whole season from the two before it. Harder than the test above.
R=[]
for l in NEW:
    ms,T,_=new_league(l,st,t)
    if not T:continue
    m=fit([x for x in ms if x[3]!=SEASON],day('2026-09-01'),SEASON,500,10,T);w=[]
    for x in ms:
        if x[3]!=SEASON:continue
        P,_,_=grid(m,x[1],x[2]);e=0 if x[4]>x[5] else 1 if x[4]==x[5] else 2;w.append((*wdl(P),e,tuple(pick(P))==x[4:6],0,1/3,1/3,1/3))
    w=np.array(w,float);R.append(w);s=score(w);o[l]=[s['n'],r(s['acc']),r(s['home']),r(s['exact'])]
if R:s=score(np.vstack(R));o['new']=dict(n=s['n'],acc=r(s['acc']),home=r(s['home']),exact=r(s['exact']))
json.dump(o,open('backtest.json','w'));print(json.dumps(o,indent=0))
