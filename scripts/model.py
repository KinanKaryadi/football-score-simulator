import json,numpy as np,datetime as D
from scipy.optimize import minimize,minimize_scalar
from scipy.stats import poisson
L={'de':'Bundesliga','en':'Premier League','es':'La Liga','it':'Serie A','fr':'Ligue 1','nl':'Eredivisie','pt':'Primeira Liga'}
day=lambda s:D.date.fromisoformat(s).toordinal()
def ft(x):
    s=x.get('score'); s=s.get('ft') if isinstance(s,dict) else s
    return s if s and len(s)==2 else None
def load(l):
    out=[];fx=[]
    for s in ('2024-25','2025-26','2026-27'):
        for x in json.load(open(f'data/{s}_{l}.1.json'))['matches']:
            g=ft(x);r=(day(x['date']),x['team1'],x['team2'],s)
            (out.append(r+tuple(g)) if g else fx.append(r+(x['date'],x.get('time',''),x['round'])))
    return sorted(out),fx
def fit(ms,t0,season,hl,k,extra=()):
    ms=[m for m in ms if m[0]<t0]
    T=sorted({m[1] for m in ms}|{m[2] for m in ms}|set(extra));ix={t:i for i,t in enumerate(T)};n=len(T)
    h=np.array([ix[m[1]] for m in ms]);a=np.array([ix[m[2]] for m in ms])
    y=np.array([[m[4],m[5]] for m in ms],float);w=.5**((t0-np.array([m[0] for m in ms]))/hl)
    R=np.arange(len(ms));X=np.zeros((2*len(ms),2*n+2))
    X[R,0]=1;X[R,1]=1;X[R,2+h]=1;X[R,2+n+a]=1
    q=R+len(ms);X[q,0]=1;X[q,2+a]=1;X[q,2+n+h]=1
    Y=np.r_[y[:,0],y[:,1]];W=np.r_[w,w]
    first=min(m[3] for m in ms);seen={}
    for m in ms:
        seen.setdefault(m[1],m[3]);seen.setdefault(m[2],m[3])
    pr=np.zeros(2*n+2)
    for t,i in ix.items():           # clubs promoted after the first season start a bit below average
        if seen.get(t,season)!=first: pr[2+i]=-.18;pr[2+n+i]=.18
    pen=np.r_[0,0,np.full(2*n,k)]
    b=pr.copy();b[0]=.2;b[1]=.2
    for _ in range(12):              # Newton
        lam=np.exp(np.clip(X@b,-4,3));g=X.T@(W*(Y-lam))-pen*(b-pr);H=(X*(W*lam)[:,None]).T@X+np.diag(pen+1e-9)
        st=np.linalg.solve(H,g);b+=st
        if abs(st).max()<1e-7:break
    S=np.linalg.inv(H);lh=np.exp(X[R]@b);la=np.exp(X[q]@b)
    def nl(r):
        tau=np.ones(len(ms));z=y.astype(int);x0,y0=z[:,0],z[:,1]
        tau=np.where((x0==0)&(y0==0),1-lh*la*r,tau);tau=np.where((x0==0)&(y0==1),1+lh*r,tau)
        tau=np.where((x0==1)&(y0==0),1+la*r,tau);tau=np.where((x0==1)&(y0==1),1-r,tau)
        return -(w*np.log(np.clip(tau,1e-6,9))).sum()
    rho=minimize_scalar(nl,bounds=(-.18,.1),method='bounded').x
    return dict(ix=ix,n=n,b=b,S=S,rho=rho)
def grid(m,h,a,N=11):
    i,j,n,b=m['ix'][h],m['ix'][a],m['n'],m['b']
    lh=np.exp(b[0]+b[1]+b[2+i]+b[2+n+j]);la=np.exp(b[0]+b[2+j]+b[2+n+i]);r=m['rho']
    P=np.outer(poisson.pmf(range(N),lh),poisson.pmf(range(N),la))
    P[0,0]*=1-lh*la*r;P[0,1]*=1+lh*r;P[1,0]*=1+la*r;P[1,1]*=1-r
    return P/P.sum(),lh,la
def wdl(P):return np.array([np.tril(P,-1).sum(),np.trace(P),np.triu(P,1).sum()])
def pick(P):
    o=wdl(P).argmax();M=[np.tril(P,-1),np.diag(np.diag(P)),np.triu(P,1)][o]
    return np.unravel_index(M.argmax(),M.shape)
def bt(ms,lo,hi,hl,k):
    out=[];days=sorted({m[0] for m in ms if lo<=m[0]<hi});cur=None;t=None
    for m in [m for m in ms if lo<=m[0]<hi]:
        if t is None or m[0]>=t+7:
            t=m[0];teams={x[1] for x in ms if x[3]==m[3]}|{x[2] for x in ms if x[3]==m[3]};cur=fit(ms,t,m[3],hl,k,teams)
            pre=[x for x in ms if x[0]<t];base=np.array([sum(x[4]>x[5] for x in pre),sum(x[4]==x[5] for x in pre),sum(x[4]<x[5] for x in pre)])/len(pre)
        P,_,_=grid(cur,m[1],m[2]);p=wdl(P);o=0 if m[4]>m[5] else 1 if m[4]==m[5] else 2
        s=pick(P);mo=np.unravel_index(P.argmax(),P.shape)
        out.append((*p,o,s==(m[4],m[5]),mo==(m[4],m[5]),*base))
    return np.array(out,float)
def score(r):
    p=r[:,:3];o=r[:,3].astype(int);R=np.arange(len(r))
    return dict(n=len(r),acc=(p.argmax(1)==o).mean(),home=(o==0).mean(),exact=r[:,4].mean(),modal=r[:,5].mean(),ll=-np.log(p[R,o]).mean(),llb=-np.log(r[R,6+o]).mean())
