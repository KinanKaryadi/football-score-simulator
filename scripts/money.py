"""Would staking on these predictions have made money? Practice bankroll of 100 at average bookmaker prices, 2019/20 to 2025/26.
Run by hand when the model changes; writes money.json, including how well stated chances matched reality."""
import json,os,datetime as D
os.chdir(os.path.dirname(os.path.abspath(__file__)))
from sources import fetch_files
from feats import *
from predict import *
if not os.path.exists('hist'):fetch_files()
from archive import fair,O
R=rows();_,X=build(R);S=np.array([r['s'] for r in R]);hg=np.array([r['hg'] for r in R]);ag=np.array([r['ag'] for r in R]);T=[]
for q in('1920','2021','2122','2223','2324','2425','2526'):
    tr=(S<q)&(S>='1314');te=np.where(S==q)[0];w=wdl(grids(goals(fit_poisson(X[tr],hg[tr]),X[te]),goals(fit_poisson(X[tr],ag[tr]),X[te])))
    for n,i in enumerate(te):
        r=R[i];v=next((O[k] for d in(0,1,-1) if (k:=(r['l'],r['d']+d,r['h'],r['a'])) in O),None)
        if v and v[1:]==(r['hg'],r['ag']) and min(v[0])>1:T.append((r['d'],w[n],blend(w[n],fair(v[0])),v[0],0 if r['hg']>r['ag'] else 1 if r['hg']==r['ag'] else 2))
T.sort(key=lambda t:t[0]);out={'n':len(T)}
P=np.array([t[2] for t in T]).ravel();Y=np.array([[k==t[4] for k in range(3)] for t in T]).ravel();out['cal']=[]
for a in np.arange(0,1,.1):
    k=(P>=a)&(P<a+.1)
    if k.sum()>=50:out['cal'].append([round(float(P[k].mean()),3),round(float(Y[k].mean()),3),int(k.sum())])
def run(name,rule):
    bank=100.;pts=[];m=None;n=0;st=0;pr=0
    for d,s,b,o,y in T:
        j,f=rule(s,b,o,bank)
        month=str(D.date.fromordinal(d))[:7]
        if month!=m:pts.append([month,round(bank,1)]);m=month
        if f>0:
            x=o[j]-1 if j==y else -1;bank+=f*x;n+=1;st+=f;pr+=f*x
    pts.append(['2026-06',round(bank,1)]);out[name]=dict(p=pts,bets=n,roi=round(pr/st,4) if st else 0,end=round(bank,1));print(name,out[name]['bets'],out[name]['roi'],out[name]['end'],'lowest',min(p[1] for p in pts))
def kelly(which):
    def f(s,b,o,bank):
        p=(s,b)[which];j,x=stake(p,o);return j,x*bank
    return f
run('flat',lambda s,b,o,bank:(int(b.argmax()),1. if b.max()>=STRONG else 0.))
run('mine',kelly(0));run('blend',kelly(1))
json.dump(out,open('money.json','w'));print(out['cal'])
