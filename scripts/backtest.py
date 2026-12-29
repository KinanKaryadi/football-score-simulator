"""Accuracy test, run by hand when the model changes. Writes backtest.json."""
from model import *
A={l:load(l) for l in L}
for l,(m,f) in A.items():
    s=[{x[1] for x in m+f if x[3]==q} for q in ('2024-25','2025-26','2026-27')]
    print(l,'new26',sorted(s[2]-s[1]),'new25',sorted(s[1]-s[0]))
best=[]
for hl in (150,300,500):
    for k in (2,5,10):
        r=np.vstack([bt(m,day('2025-08-01'),day('2026-01-01'),hl,k) for m,_ in A.values()]);s=score(r);best.append((s['ll'],hl,k));print(hl,k,s)
_,hl,k=min(best);print('chosen',hl,k)
T={l:bt(m,day('2026-01-01'),day('2026-12-31'),hl,k) for l,(m,_) in A.items()}
res={L[l]:score(r) for l,r in T.items()}
for q,v in res.items():print(q,{a:round(float(b),3) for a,b in v.items()})
al=np.vstack(list(T.values()));tot=score(al);print('ALL',tot)
p=al[:,:3].max(1);hit=al[:,:3].argmax(1)==al[:,3]
cal=[]
for lo,hi in((.33,.4),(.4,.5),(.5,.6),(.6,.7),(.7,1)):
    q=(p>=lo)&(p<hi);cal.append([lo,hi,int(q.sum()),float(p[q].mean()),float(hit[q].mean())]);print(cal[-1])
import json
r=lambda x:round(float(x),4)
o={'all':dict(n=tot['n'],acc=r(tot['acc']),home=r(tot['home']),exact=r(tot['exact']),cal=[[c[0],c[1],c[2],r(c[3]),r(c[4])] for c in cal])}
for l,q in L.items():o[l]=[res[q]['n'],r(res[q]['acc']),r(res[q]['home']),r(res[q]['exact'])]
json.dump(o,open('backtest.json','w'))
