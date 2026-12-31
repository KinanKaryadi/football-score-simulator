"""Scheduled update: newest results and injury news, expected goals for every possible match, rebuild ../index.html.
Needs numpy and scipy. No accounts or keys are needed."""
import json,os,math,datetime as D
os.chdir(os.path.dirname(os.path.abspath(__file__)))
from sources import *
from feats import *
from predict import *
now=D.datetime.now(D.timezone.utc);today=now.date();T0=today.toordinal()
state=json.load(open('state.json')) if os.path.exists('state.json') else {}
state={'log':state.get('log',{}),'show':state.get('show',{}),'results':state.get('results',{}),'wiki':{l:{s:v for s,v in w.items() if s==SEASON} for l,w in state.get('wiki',{}).items() if l in L}}
if not os.environ.get('OFFLINE'):
    fetch_files()
    try:wiki_update(state)
    except Exception as e:print('::warning::Wikipedia not read:',e)
POS={'Goalkeeper':'G','Defender':'D','Midfielder':'M','Forward':'A'}
def back(news):
    """Date in "Expected back 2 Jan" or "Suspended until 2 Jan", if any."""
    m=re.search(r'(?:back|until) (\d{1,2} [A-Z][a-z]{2})',news)
    if not m:return None
    try:
        d=D.datetime.strptime(f'{m[1]} {today.year}','%d %b %Y').date();return d.replace(year=d.year+1) if(today-d).days>120 else d
    except ValueError:return None
def absences(T):
    """Premier League players out or doubtful: {club: [[name, reason, position, doubtful, back]]}"""
    rd=lambda f:list(csv.DictReader(open('data/fpl_'+f)))
    team={t['code']:match(t['name'],T) for t in rd('teams.csv')};pl={p['player_id']:p for p in rd('players.csv')};st=rd('playerstats.csv')
    g=max(float(x['gw']) for x in st);out={t:[] for t in team.values() if t}
    for x in st:
        if float(x['gw'])!=g or x['status'] not in('i','d','s') or x['id'] not in pl:continue
        c=team.get(pl[x['id']]['team_code'])
        if not c:continue
        w=x['news'].split(' - ')[0].strip();lo=w.lower()
        w='Suspended' if x['status']=='s' else 'Unavailable' if not w or any(p in lo for p in('ill','personal','unspecified','family')) else w
        out[c].append([x['web_name'],w,POS.get(pl[x['id']]['position'],''),int(x['status']=='d'),back(x['news'])])
    return out
def weigh(rows):
    """Players missing from attack and defence; doubtful counts half, midfielders are split."""
    a=d=0
    for _,_,p,q in rows:
        w=.5 if q else 1;a+=w*{'A':1,'M':.5}.get(p,0);d+=w*{'D':1,'G':1,'M':.5}.get(p,0)
    return a,d
def effect(h,a,ma,md):
    """3% per player above or below the league's average absences, limited to 9%. An assumption, not a fitted value."""
    f=lambda x,m:max(-3,min(3,x-m))*.03
    (ha,hd),(aa,ad)=weigh(h),weigh(a)
    return [round(math.exp(f(ad,md)-f(ha,ma)),4),round(math.exp(f(hd,md)-f(aa,ma)),4)]
def news_for(l,T,fx):
    if l!='en' or not os.path.exists('data/fpl_playerstats.csv'):return {}
    try:ab=absences(T)
    except Exception as e:print('::warning::injury news not read:',e);return {}
    order=lambda v:sorted(v,key=lambda r:('GDMA'.find(r[2]) if r[2] else 9,r[0]));near={}
    for (h,a),v in fx.items():
        if h in ab and a in ab and str(today)<=v[0]<=str(today+D.timedelta(10)):
            pick_=lambda t:order([p[:4] for p in ab[t] if not p[4] or str(p[4])>v[0]]);near[h,a]=(pick_(h),pick_(a))
    if not near:return {}
    W=[weigh(x) for v in near.values() for x in v];ma=sum(w[0] for w in W)/len(W);md=sum(w[1] for w in W)/len(W)
    print('injury news: matches',len(near),'average missing: attack',round(ma,1),'defence',round(md,1))
    return {k:{'h':h,'a':a,'f':effect(h,a,ma,md)} for k,(h,a) in near.items() if h or a}

def short(l,t):
    if l=='en':t=t.removesuffix(' AFC').removesuffix(' FC').removeprefix('AFC ')
    return t
# This season's matches: statistics where published, otherwise the score alone
R=rows();info={}
for l in L:
    ms,T,fx=main_league(l,state,today);src={}
    for r in R:
        if r['l']==l and r['s']==NOW:src[match(r['h'],T)]=r['h'];src[match(r['a'],T)]=r['a']
    assert set(src)==set(T),(l,'club names',set(T)^set(src))
    have={(r['h'],r['a']) for r in R if r['l']==l and r['s']==NOW}
    for d,h,a,s,x,y in ms:
        if (src[h],src[a]) not in have:R.append(dict(l=l,s=NOW,d=d,h=src[h],a=src[a],hg=float(x),ag=float(y),hs=None,as_=None,ht=None,at=None,hc=None,ac=None,hr=0,ar=0))
    info[l]=(ms,T,fx,src)
R.sort(key=lambda r:(r['d'],r['l'],r['h']))
z,X=build(R);S=np.array([r['s'] for r in R]);tr=(S<NOW)&(S>='1314')
ch=fit_poisson(X[tr],np.array([r['hg'] for r in R])[tr]);ca=fit_poisson(X[tr],np.array([r['ag'] for r in R])[tr])
bt=json.load(open('backtest.json'));out={'leagues':[],'news':{},'odds':{},'bt':bt,'today':str(today),'built':now.strftime('%Y-%m-%dT%H:%MZ'),'strong':STRONG,'rho':RHO}
wi,ww,wh,wa=walk(R,X,[NOW]);last=''
for l,q in L.items():
    ms,T,fx,src=info[l];id={t:i for i,t in enumerate(T)};inv={v:k for k,v in src.items()};kickoffs(l,T,fx);news=news_for(l,T,fx);mk=odds(l,T,fx)
    F=[];late=0
    for (h,a),(d,tm,rd) in fx.items():
        if d<str(today-D.timedelta(1)):late+=1;continue
        F.append([d,tm,id[h],id[a],rd]);v=news.get((h,a))
        if v:out['news'][f'{l}|{id[h]}|{id[a]}']=dict(v,f=[1,1]) if (h,a) in mk else v
        if (h,a) in mk:out['odds'][f'{l}|{id[h]}|{id[a]}']=mk[h,a][1:]
    F.sort()
    # Rest days count for matches in the next 10 days; any other pairing is treated as equally rested
    prs=[(h,a) for h in T for a in T if h!=a];far=T0+30
    fe=np.array([z.feat(l,src[h],src[a],day(fx[h,a][0]) if (h,a) in fx and T0<=day(fx[h,a][0])<=T0+10 else far) for h,a in prs]);x,y=goals(ch,fe),goals(ca,fe)
    P=[[0]*len(T) for _ in T];shown={}
    for (h,a),u,v in zip(prs,x,y):
        base=wdl(grids(np.array([u]),np.array([v])))[0];b=None
        if (h,a) in mk:b=blend(base,mk[h,a][0]);u,v=solve(b,u+v)
        P[id[h]][id[a]]=[round(float(u),3),round(float(v),3)]
        # One prediction per match: the page shows exactly what is saved and later scored.
        # It is refreshed until kick-off and never changed afterwards.
        if (h,a) not in fx:continue
        d,ko=fx[h,a][:2];key=f'{l}|{h}|{a}'
        if now.strftime('%Y-%m-%dT%H:%MZ')<ko if ko else d>str(today):
            v0=news.get((h,a)) if b is None else None
            if v0:u,v=u*v0['f'][0],v*v0['f'][1]
            g=grids(np.array([u]),np.array([v]));w=wdl(g);ph,pa=pick(g,w);k=int(w[0].argmax())
            sure=round(float(min(w[0][k],base[k]) if v0 else w[0][k]),3)
            shown[h,a]=[int(ph[0]),int(pa[0]),*[round(float(c),3) for c in w[0]],sure]
            if d<=str(today+D.timedelta(3)):
                state['show'][key]=shown[h,a];state['log'][key]=[now.strftime('%Y-%m-%dT%H:%MZ'),*shown[h,a][:2],sure,int(b is not None)]
                if b is not None:j,s=stake(b,mk[h,a][1]);state['log'][key]+=[j,mk[h,a][1][j],round(float(s),4)]
        elif key in state['show']:shown[h,a]=state['show'][key]
    for f in F:
        if (T[f[2]],T[f[3]]) in shown:f.append(shown[T[f[2]],T[f[3]]])
    state['show']={k:v for k,v in state['show'].items() if k[:len(l)+1]!=l+'|' or tuple(k.split('|')[1:]) in fx}
    rate=lambda t,j:sum(z.r[l,k,1,src[t]][j]/sd for k,sd in(('g',.2),('x',.2)))
    tt=[[short(l,t),round(rate(t,0),3),round(-rate(t,1),3),''.join('W' if p==3 else 'D' if p==1 else 'L' for p in z.pts[l,src[t]][-5:]),round(z.elo[l,src[t]]),[[d,round(e)] for d,e in z.path[l,src[t]]]] for t in T]
    H=[]
    for n,i in enumerate(wi):
        r=R[i]
        if r['l']!=l:continue
        g=state['log'].get(f"{l}|{inv[r['h']]}|{inv[r['a']]}")
        if g:H.append([str(D.date.fromordinal(r['d'])),id[inv[r['h']]],id[inv[r['a']]],g[1],g[2],int(r['hg']),int(r['ag']),g[3],1])
        else:H.append([str(D.date.fromordinal(r['d'])),id[inv[r['h']]],id[inv[r['a']]],int(wh[n]),int(wa[n]),int(r['hg']),int(r['ag']),round(float(ww[n].max()),3)])
    H.sort(key=lambda r:r[0],reverse=True);last=max(last,H[0][0])
    m=z.mu[l,'g'];out['leagues'].append(dict(id=l,name=q,t=tt,P=P,f=F,H=H,adv=round(math.log(m[0]/m[1]),3),noinj=int(l!='en')))
    ok=[((r[3]>r[4])-(r[3]<r[4]))==((r[5]>r[6])-(r[5]<r[6])) for r in H];st=[k for k,r in zip(ok,H) if r[7]>=STRONG]
    print(q,'with odds',len(mk),'played',len(H),'right',round(sum(ok)/len(ok),3),'strong',len(st),round(sum(st)/len(st),3),'upcoming',len(F),'late',late,'top',[x[0] for x in sorted(tt,key=lambda x:-x[4])[:3]])
out['last']=last
# Practice bankroll on predictions that were locked before kick-off
done={(r['l'],r['h'],r['a']):r for r in R if r['s']==NOW};paper=[]
for k,g in state['log'].items():
    l,h,a=k.split('|');r=done.get((l,info[l][3].get(h),info[l][3].get(a)))
    if r and len(g)>=8 and g[7]>0:paper.append((r['d'],g[7]*(g[6]-1 if g[5]==(0 if r['hg']>r['ag'] else 1 if r['hg']==r['ag'] else 2) else -1)))
bank=100.
for d,x in sorted(paper):bank*=1+x
out['paper']=[len(paper),round(bank,1)];out['money']=json.load(open('money.json'));out['rule']=[EDGE,SHARE,CAP]
json.dump(state,open('state.json','w'),ensure_ascii=False,separators=(',',':'),sort_keys=True)
js=json.dumps(out,ensure_ascii=False,separators=(',',':')).replace('<','\\u003c').replace('\u2028','').replace('\u2029','')
open('../index.html','w').write(open('page.html').read().replace('/*DATA*/',js))
print('Rebuilt. Last result',last,'| matches with injury news',len(out['news']))
