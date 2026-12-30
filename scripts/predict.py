"""Expected goals from pre-match features (Poisson regression), then a Dixon-Coles score grid."""
import numpy as np
from scipy.optimize import minimize
from scipy.stats import poisson
RHO=-.08;ALPHA=.02;STRONG=.6;MODEL_SHARE=.2
def fit_poisson(X,y):
    """Ridge Poisson regression by Newton steps on standardised features."""
    m,s=X.mean(0),X.std(0);s[s==0]=1;Z=np.c_[np.ones(len(X)),(X-m)/s];b=np.zeros(Z.shape[1]);b[0]=np.log(y.mean());pen=np.r_[0,np.full(X.shape[1],ALPHA)]
    for _ in range(25):
        mu=np.exp(np.clip(Z@b,-4,3));st=np.linalg.solve((Z*mu[:,None]).T@Z/len(y)+np.diag(pen+1e-10),Z.T@(y-mu)/len(y)-pen*b);b+=st
        if abs(st).max()<1e-8:break
    return m,s,b
def goals(c,X):
    m,s,b=c;return np.exp(np.clip(b[0]+((X-m)/s)@b[1:],-4,3))
def grids(lh,la,N=11):
    k=np.arange(N);P=poisson.pmf(k[None],lh[:,None])[:,:,None]*poisson.pmf(k[None],la[:,None])[:,None,:]
    P[:,0,0]*=1-lh*la*RHO;P[:,0,1]*=1+lh*RHO;P[:,1,0]*=1+la*RHO;P[:,1,1]*=1-RHO
    return P/P.sum((1,2),keepdims=True)
TL=np.tril(np.ones((11,11)),-1);DG=np.eye(11);PARTS=np.stack([TL,DG,TL.T])
def wdl(G):return np.stack([(G*p).sum((1,2)) for p in PARTS],1)
def pick(G,w):
    """Most likely score within the most likely result."""
    j=(PARTS[w.argmax(1)]*G).reshape(len(G),-1).argmax(1);return j//11,j%11
def walk(R,X,seasons):
    """Predict each season with a model trained only on earlier seasons."""
    S=np.array([r['s'] for r in R]);hg=np.array([r['hg'] for r in R]);ag=np.array([r['ag'] for r in R]);I=[];A=[];B=[]
    for q in seasons:
        tr=(S<q)&(S>='1314');te=np.where(S==q)[0];I.append(te);A.append(goals(fit_poisson(X[tr],hg[tr]),X[te]));B.append(goals(fit_poisson(X[tr],ag[tr]),X[te]))
    lh,la=np.concatenate(A),np.concatenate(B);G=grids(lh,la);w=wdl(G);return np.concatenate(I),w,*pick(G,w)
def blend(stats,market):
    """Weighted geometric mean of the statistics model and the bookmakers' chances; weight chosen on 2019-2024."""
    p=np.asarray(stats)**MODEL_SHARE*np.asarray(market)**(1-MODEL_SHARE);return p/p.sum()
def solve(p,total):
    """Expected goals (home, away) whose score grid gives these result chances."""
    f=lambda v:((wdl(grids(np.exp(v[:1]),np.exp(v[1:])))[0]-p)**2).sum()*1e3+.002*(np.exp(v).sum()-total)**2
    s=minimize(f,[np.log(total*(.5+.35*(p[0]-p[2]))),np.log(total*(.5-.35*(p[0]-p[2])))],method='Nelder-Mead',options=dict(xatol=1e-3,fatol=1e-7));return np.exp(s.x)
EDGE=.03;SHARE=.25;CAP=.02
def stake(p,price):
    """Fractional Kelly: a quarter of the Kelly stake, at most 2% of the bankroll, only when the edge is above 3%."""
    e=[p[k]*price[k]-1 for k in range(3)];j=max(range(3),key=lambda k:e[k])
    return j,(min(SHARE*e[j]/(price[j]-1),CAP) if e[j]>EDGE else 0.)
