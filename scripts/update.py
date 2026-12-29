"""Twice-daily update: combine free results, fetch injury news, refit the ratings, rebuild ../index.html.
Needs numpy and scipy. Without API_FOOTBALL_KEY everything still works except injury news and the newest results."""
import json,os,sys,time,math,datetime as D
os.chdir(os.path.dirname(os.path.abspath(__file__)))
from model import *
from sources import *
HL,K=500,10
API={78:'de',39:'en',140:'es',135:'it',61:'fr',88:'nl',94:'pt',44:'wsl',142:'ligaf',82:'fbl',274:'idn',296:'tha',278:'mys',340:'vnm'}
NOINJ={'pt',*NEW}
KEY=os.environ.get('API_FOOTBALL_KEY','').strip()
now=D.datetime.now(D.timezone.utc);today=now.date()
state=json.load(open('state.json')) if os.path.exists('state.json') else {}
state.pop('other',None)
for k in('results','dates','news','squads'):state.setdefault(k,{})
calls=0
def api(path):
    """One API-Football request. Free plan: 100 a day and 10 a minute."""
    global calls
    if calls:time.sleep(7)
    calls+=1
    j=json.loads(raw('https://v3.football.api-sports.io/'+path,{'x-apisports-key':KEY}))
    if j.get('errors'):raise RuntimeError(str(j['errors']))
    return j['response']
if not os.environ.get('OFFLINE'):
    fetch_files()
    try:wiki_update(state)
    except Exception as e:print('::warning::Wikipedia not read:',e)
clubs={l:main_league(l,state,today)[1] for l in L}|{l:new_league(l,state,today)[1] for l in NEW}

POS={'Goalkeeper':'G','Defender':'D','Midfielder':'M','Attacker':'A'}
PRIVATE=('illness','personal','suspicion','family')
def reason(r):
    r=(r or '').strip();x=r.lower()
    if 'card' in x or 'suspen' in x:return 'Suspended'
    if not r or any(p in x for p in PRIVATE):return 'Unavailable'
    return r[0].upper()+r[1:].lower().replace('acl','ACL')
def absent(rows):
    """Weighted players missing from attack and defence; doubtful counts half, midfielders are split."""
    a=d=0
    for n,r,p,q in rows:
        w=.5 if q else 1;a+=w*{'A':1,'M':.5}.get(p,0 if p else .4);d+=w*{'D':1,'G':1,'M':.5}.get(p,0 if p else .4)
    return a,d
def effect(h,a):
    """3% per player above or below the two a side usually lacks, limited to 9%. An assumption, not a fitted value."""
    f=lambda x:max(-3,min(3,x-2))*.03
    (ha,hd),(aa,ad)=absent(h),absent(a)
    return [round(math.exp(f(ad)-f(ha)),4),round(math.exp(f(hd)-f(aa)),4)]
if KEY:
    fx={};ok=False
    for off in(-1,0,1):
        try:
            for x in api('fixtures?date='+str(today+D.timedelta(off))):fx[x['fixture']['id']]=x
            ok=True
        except Exception as e:print('fixtures',off,e)
    ids={}
    for i,x in fx.items():
        l=API.get(x['league']['id'])
        if not l or not clubs[l]:continue
        g=x['score']['fulltime'];hn,an=x['teams']['home']['name'],x['teams']['away']['name'];h,a=match(hn,clubs[l]),match(an,clubs[l])
        if not h or not a or h==a:print('SKIPPED',l,hn,an);continue
        k=f'{l}|{h}|{a}';ids[i]=(k,x);state['dates'][k]=x['fixture']['date'][:10]
        if x['fixture']['status']['short'] in('FT','AET','PEN') and g['home'] is not None:state['results'][k]=[x['fixture']['date'][:10],g['home'],g['away']]
        if l in NEW:print('matched',l,hn,'>',h,'|',an,'>',a)
    inj={}
    for off in(0,1):
        try:
            for r in api('injuries?date='+str(today+D.timedelta(off))):
                if r['fixture']['id'] in ids:inj.setdefault(r['fixture']['id'],{})[(r['team']['id'],r['player']['id'])]=r
        except Exception as e:print('injuries',off,e)
    need=[]
    for i,rs in inj.items():
        for t,_ in rs:
            c=state['squads'].get(str(t))
            if t not in need and(not c or(today-D.date.fromisoformat(c[0])).days>30):need.append(t)
    for t in need[:25]:
        try:
            r=api(f'players/squads?team={t}')
            if r:state['squads'][str(t)]=[str(today),{str(p['id']):POS.get(p['position'],'') for p in r[0]['players']}]
        except Exception as e:print('squad',t,e);break
    for i,rs in inj.items():
        k,x=ids[i];side={x['teams']['home']['id']:[],x['teams']['away']['id']:[]}
        for (t,p),r in rs.items():
            if t in side:side[t].append([r['player']['name'],reason(r['player'].get('reason')),state['squads'].get(str(t),['',{}])[1].get(str(p),''),int(r['player'].get('type')=='Questionable')])
        h,a=(sorted(v,key=lambda r:('GDMA'.find(r[2]) if r[2] else 9,r[0])) for v in side.values())
        state['news'][k]={'d':x['fixture']['date'][:10],'h':h,'a':a}
    if ok:state['checked']=now.strftime('%Y-%m-%dT%H:%MZ')
    print('API calls',calls,'fixtures',len(ids),'injury lists',len(inj))
    if not ok:print('::warning::API-Football could not be reached or refused the key')
else:print('No API_FOOTBALL_KEY: no injury news')
state['news']={k:v for k,v in state['news'].items() if v['d']>=str(today-D.timedelta(1))}

def short(l,t):
    if l=='en':t=t.removesuffix(' AFC').removesuffix(' FC').removeprefix('AFC ')
    return t
bt=json.load(open('backtest.json'));out={'leagues':[],'news':{},'bt':bt['all'],'btn':bt.get('new'),'checked':state.get('checked',''),'today':str(today)}
missing=0;last=''
for l,q in {**L,**NEW}.items():
    new=l in NEW;ms,T,fx=(new_league if new else main_league)(l,state,today)
    if not T:print('No data yet:',q);continue
    for k,d in state['dates'].items():
        s,h,a=k.split('|')
        if s==l and(h,a) in fx:fx[h,a][0]=d
    if not new:last=max(last,str(D.date.fromordinal(ms[-1][0])))
    m=fit(ms,today.toordinal()+1,SEASON,HL,K,T);n,b,S,ix=m['n'],m['b'],m['S'],m['ix'];id={t:i for i,t in enumerate(T)};tt=[]
    for t in T:
        i=ix[t];f=[] if new else [x for x in ms if t in x[1:3]][-5:]
        tt.append([short(l,t),round(float(b[2+i]),3),round(float(b[2+n+i]),3),round(float(S[2+i,2+i]),4),round(float(S[2+n+i,2+n+i]),4),''.join('D' if x[4]==x[5] else 'W' if(x[4]>x[5])==(x[1]==t) else 'L' for x in f)])
    F=[];gone=0
    for (h,a),(d,tm,rd) in fx.items():
        if d<str(today):gone+=1;continue
        F.append([d,tm,id[h],id[a],rd]);v=state['news'].get(f'{l}|{h}|{a}')
        if v and(v['h'] or v['a']):out['news'][f'{l}|{id[h]}|{id[a]}']={'h':v['h'],'a':v['a'],'f':effect(v['h'],v['a'])}
    F.sort();missing+=0 if new else gone
    o=dict(id=l,name=q,mu=round(float(b[0]),4),h=round(float(b[1]),4),rho=round(float(m['rho']),4),t=tt,f=F,bt=bt.get(l),n=sum(x[3]==SEASON for x in ms),noinj=int(l in NOINJ))
    if new:o['new']=1;o['w']=state['wiki'][l][SEASON]['t']
    out['leagues'].append(o);print(q,'this season',o['n'],'upcoming',len(F),'overdue',gone,'top',[x[0] for x in sorted(tt,key=lambda x:x[2]-x[1])[:3]])
out['last']=last;out['missing']=missing
json.dump(state,open('state.json','w'),ensure_ascii=False,separators=(',',':'),sort_keys=True)
js=json.dumps(out,ensure_ascii=False,separators=(',',':')).replace('<','\\u003c').replace('\u2028','').replace('\u2029','')
open('../index.html','w').write(open('page.html').read().replace('/*DATA*/',js))
print('Rebuilt. Last dated result',last,'| still missing',missing,'| matches with news',len(out['news']))
