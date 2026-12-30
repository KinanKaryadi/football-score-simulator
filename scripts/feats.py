"""Pre-match features built strictly from earlier matches."""
import csv,glob,math,collections,numpy as np,datetime as D
LG={'premier-league':'en','la-liga':'es','bundesliga':'de'}
def rows(folder='hist'):
    out=[]
    for n,l in LG.items():
        for f in sorted(glob.glob(f'{folder}/{n}_*.csv')):
            s=f[-8:-4]
            for r in csv.DictReader(open(f,encoding='utf-8-sig')):
                if not r.get('FTHG') or not r.get('FTAG'):continue
                g=lambda k:float(r[k]) if r.get(k) not in(None,'') else None
                out.append(dict(l=l,s=s,d=D.date.fromisoformat(r['Date']).toordinal(),h=r['HomeTeam'],a=r['AwayTeam'],hg=g('FTHG'),ag=g('FTAG'),hs=g('HS'),as_=g('AS'),ht=g('HST'),at=g('AST'),hc=g('HC'),ac=g('AC'),hr=g('HR') or 0,ar=g('AR') or 0))
    return sorted(out,key=lambda r:(r['d'],r['l'],r['h']))
STATS=[('g','hg','ag'),('x',None,None),('t','ht','at'),('s','hs','as_'),('c','hc','ac')]
KS={'g':(.0525,.027),'x':(.09,.045),'t':(.075,.0375),'s':(.075,.0375),'c':(.06,.03)}
class State:
    def __init__(z,ks=KS,carry=.85):
        z.ks=ks;z.carry=carry;z.r=collections.defaultdict(lambda:[0.,0.]);z.mu={};z.elo=collections.defaultdict(lambda:1500.);z.last={};z.path=collections.defaultdict(list);z.pts=collections.defaultdict(list);z.gd=collections.defaultdict(list);z.xd=collections.defaultdict(list);z.sea={};z.teams={};z.n=collections.Counter();z.venue=collections.defaultdict(lambda:0.);z.h2h=collections.defaultdict(list)
    def season(z,l,s,T):
        """New season: pull everyone toward the middle; promoted clubs start where relegated ones left off."""
        old=z.teams.get(l,set());z.sea[l]=s;z.teams[l]=set(T);gone=old-set(T);new=set(T)-old
        for k in z.ks:
            for t in T:
                for j in(0,1):z.r[l,k,0,t][j]*=z.carry;z.r[l,k,1,t][j]*=z.carry
            if gone:
                for hl in(0,1):
                    m=[np.mean([z.r[l,k,hl,t][j] for t in gone])*z.carry for j in(0,1)]
                    for t in new:z.r[l,k,hl,t]=list(m)
        for t in T:z.elo[l,t]=1500+.85*(z.elo[l,t]-1500)
        if gone:
            m=np.mean([z.elo[l,t] for t in gone])
            for t in new:z.elo[l,t]=1500+.85*(m-1500)
        for t in T:z.n[l,t]=0;z.path[l,t]=[(None,z.elo[l,t])]
        for t in new:z.pts[l,t]=[];z.gd[l,t]=[];z.xd[l,t]=[]
    def exp(z,l,k,hl,h,a):
        mh,ma=z.mu.get((l,k),{'g':(1.5,1.2),'x':(1.5,1.2),'t':(4.8,3.9),'s':(14,11.5),'c':(5.5,4.5)}[k]);H,A=z.r[l,k,hl,h],z.r[l,k,hl,a]
        return mh*math.exp(H[0]-A[1]),ma*math.exp(A[0]-H[1])
    def feat(z,l,h,a,d):
        f=[]
        for k in z.ks:
            for hl in(0,1):x,y=z.exp(l,k,hl,h,a);f+=[math.log(x),math.log(y)]
        eh,ea=z.elo[l,h],z.elo[l,a];f+=[(eh-ea)/100,abs(eh-ea)/100]
        av=lambda v,n,df:np.mean(v[-n:]) if v else df
        f+=[av(z.pts[l,h],5,1.1)-av(z.pts[l,a],5,1.1),av(z.gd[l,h],10,-.3)-av(z.gd[l,a],10,-.3),av(z.xd[l,h],5,-.3)-av(z.xd[l,a],5,-.3)]
        R=lambda t:min(14,d-z.last.get((l,t),d-14));f+=[R(h)-R(a),float(R(h)<4),float(R(a)<4)]
        f+=[z.venue[l,h],z.venue[l,a],min(z.n[l,h],38)/38,av(z.h2h[l,h,a],6,0.)]
        return f+[float(l=='es'),float(l=='de')]
    def update(z,r):
        l,h,a=r['l'],r['h'],r['a'];xh=xa=None
        if r['ht'] is not None and r['hs'] is not None:xh=.24*r['ht']+.035*(r['hs']-r['ht'])+.05;xa=.24*r['at']+.035*(r['as_']-r['at'])+.05
        val={'g':(r['hg'],r['ag']),'x':(xh,xa),'t':(r['ht'],r['at']),'s':(r['hs'],r['as_']),'c':(r['hc'],r['ac'])}
        eg=z.exp(l,'g',1,h,a)
        for k in z.ks:
            oh,oa=val[k]
            if oh is None or oa is None:continue
            for hl in(0,1):
                eh,ea=z.exp(l,k,hl,h,a);K=z.ks[k][hl];uh=max(-2.5,min(2.5,(oh-eh)/max(eh**.5*.0+eh,.5)));ua=max(-2.5,min(2.5,(oa-ea)/max(ea,.5)))
                z.r[l,k,hl,h][0]+=K*uh;z.r[l,k,hl,a][1]-=K*uh;z.r[l,k,hl,a][0]+=K*ua;z.r[l,k,hl,h][1]-=K*ua
            m=z.mu.get((l,k),z_mu0[k]);z.mu[l,k]=(m[0]+.004*(oh-m[0]),m[1]+.004*(oa-m[1]))
        gd=r['hg']-r['ag'];eh,ea=z.elo[l,h],z.elo[l,a];p=1/(1+10**(-(eh+60-ea)/400));w=(gd>0)+.5*(gd==0);c=18*(1+math.log1p(abs(gd))*.6)*(w-p);z.elo[l,h]+=c;z.elo[l,a]-=c;z.path[l,h].append((r['d'],z.elo[l,h]));z.path[l,a].append((r['d'],z.elo[l,a]))
        z.pts[l,h].append(3*(gd>0)+(gd==0));z.pts[l,a].append(3*(gd<0)+(gd==0));z.gd[l,h].append(gd);z.gd[l,a].append(-gd)
        if xh is not None:z.xd[l,h].append(xh-xa);z.xd[l,a].append(xa-xh)
        res=max(-3,min(3,gd-(eg[0]-eg[1])));z.venue[l,h]+=.03*(res-z.venue[l,h]);z.venue[l,a]-=.03*(res+z.venue[l,a])
        z.h2h[l,h,a].append(gd);z.h2h[l,a,h].append(-gd);z.last[l,h]=z.last[l,a]=r['d'];z.n[l,h]+=1;z.n[l,a]+=1
z_mu0={'g':(1.5,1.2),'x':(1.5,1.2),'t':(4.8,3.9),'s':(14,11.5),'c':(5.5,4.5)}
def build(R,**kw):
    z=State(**kw);T=collections.defaultdict(set)
    for r in R:T[r['l'],r['s']]|={r['h'],r['a']}
    X=[]
    for r in R:
        if z.sea.get(r['l'])!=r['s']:z.season(r['l'],r['s'],T[r['l'],r['s']])
        X.append(z.feat(r['l'],r['h'],r['a'],r['d']))
        z.update(r)
    return z,np.array(X)
