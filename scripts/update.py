"""Twice-daily update: combine free results, fetch injury news, refit the ratings, rebuild ../index.html.
Needs numpy and scipy. No accounts or keys are needed."""
import json,os,sys,time,math,datetime as D
os.chdir(os.path.dirname(os.path.abspath(__file__)))
from model import *
from sources import *
HL,K=500,10
now=D.datetime.now(D.timezone.utc);today=now.date()
state=json.load(open('state.json')) if os.path.exists('state.json') else {}
for k in('other','dates','news','squads','checked'):state.pop(k,None)
state.setdefault('results',{})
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
bt=json.load(open('backtest.json'));out={'leagues':[],'news':{},'bt':bt['all'],'btn':bt.get('new'),'today':str(today)}
missing=0;last=''
for l,q in {**L,**NEW}.items():
    new=l in NEW;ms,T,fx=(new_league if new else main_league)(l,state,today)
    if not T:print('No data yet:',q);continue
    news=news_for(l,T,fx)
    if not new:last=max(last,str(D.date.fromordinal(ms[-1][0])))
    m=fit(ms,today.toordinal()+1,SEASON,HL,K,T);n,b,S,ix=m['n'],m['b'],m['S'],m['ix'];id={t:i for i,t in enumerate(T)};tt=[]
    for t in T:
        i=ix[t];f=[] if new else [x for x in ms if t in x[1:3]][-5:]
        tt.append([short(l,t),round(float(b[2+i]),3),round(float(b[2+n+i]),3),round(float(S[2+i,2+i]),4),round(float(S[2+n+i,2+n+i]),4),''.join('D' if x[4]==x[5] else 'W' if(x[4]>x[5])==(x[1]==t) else 'L' for x in f)])
    F=[];gone=0
    for (h,a),(d,tm,rd) in fx.items():
        if d<str(today):gone+=1;continue
        F.append([d,tm,id[h],id[a],rd]);v=news.get((h,a))
        if v:out['news'][f'{l}|{id[h]}|{id[a]}']=v
    F.sort();missing+=0 if new else gone
    o=dict(id=l,name=q,mu=round(float(b[0]),4),h=round(float(b[1]),4),rho=round(float(m['rho']),4),t=tt,f=F,bt=bt.get(l),n=sum(x[3]==SEASON for x in ms),noinj=int(l!='en'))
    if new:o['new']=1;o['sched']=int(l in FIXTURES);o['w']=state['wiki'][l][SEASON]['t']
    out['leagues'].append(o);print(q,'this season',o['n'],'upcoming',len(F),'overdue',gone,'top',[x[0] for x in sorted(tt,key=lambda x:x[2]-x[1])[:3]])
out['last']=last;out['missing']=missing
json.dump(state,open('state.json','w'),ensure_ascii=False,separators=(',',':'),sort_keys=True)
js=json.dumps(out,ensure_ascii=False,separators=(',',':')).replace('<','\\u003c').replace('\u2028','').replace('\u2029','')
open('../index.html','w').write(open('page.html').read().replace('/*DATA*/',js))
print('Rebuilt. Last dated result',last,'| still missing',missing,'| matches with news',len(out['news']))
