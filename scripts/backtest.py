"""Accuracy test, run by hand when the model changes; writes backtest.json.
Each season is predicted by a model trained only on earlier seasons. The blend weight and confidence levels were chosen on 2019-2024."""
import csv,json,os,datetime as D
os.chdir(os.path.dirname(os.path.abspath(__file__)))
from sources import raw,fetch_files
from feats import *
from predict import *
from archive import fair,O
if not os.path.exists('hist'):fetch_files()
R=rows();_,X=build(R);S=np.array([r['s'] for r in R]);hg=np.array([r['hg'] for r in R]);ag=np.array([r['ag'] for r in R]);res=np.where(hg>ag,0,np.where(hg==ag,1,2))
I=[];W=[];M=[];P=[];V=[]
for q in('2425','2526'):
    tr=(S<q)&(S>='1314');te=np.where(S==q)[0];a=goals(fit_poisson(X[tr],hg[tr]),X[te]);b=goals(fit_poisson(X[tr],ag[tr]),X[te]);w=wdl(grids(a,b))
    for n,i in enumerate(te):
        r=R[i];v=next((O[k] for d in(0,1,-1) if (k:=(r['l'],r['d']+d,r['h'],r['a'])) in O),None)
        if v is None or v[1:]!=(r['hg'],r['ag']) or min(v[0])<=1:continue
        m=fair(v[0]);p=blend(w[n],m);I.append(i);W.append(w[n]);M.append(m);P.append(p);V.append(solve(p,a[n]+b[n]))
I,W,M,P,V=map(np.array,(I,W,M,P,V));G=grids(V[:,0],V[:,1]);p=wdl(G);y=res[I];l=np.array([R[i]['l'] for i in I]);c=p.max(1);ok=p.argmax(1)==y;ph,pa=pick(G,p);ex=(ph==hg[I])&(pa==ag[I]);r=lambda x:round(float(x),4)
side=np.where(p[:,0]>=p[:,2],0,2);safe=(y==side)|(y==1)  # the favourite wins or draws
def f(k):s=k&(c>=STRONG);return dict(n=int(k.sum()),acc=r(ok[k].mean()),exact=r(ex[k].mean()),dc=r(safe[k].mean()),home=r((y[k]==0).mean()),sn=int(s.sum()),sacc=r(ok[s].mean()))
o=dict(all=f(c>0),**{q:f(l==q) for q in('de','en','es')});o['bands']=[[a,z,int(((c>=a)&(c<z)).sum()),r(ok[(c>=a)&(c<z)].mean())] for a,z in((0,.45),(.45,.6),(.6,.7),(.7,1.01))]
o['stats']=r((W.argmax(1)==y).mean());o['odds']=r((M.argmax(1)==y).mean())
json.dump(o,open('backtest.json','w'));print(json.dumps(o))
