"""Daily update: fetch free results and injury news, refit the ratings, rebuild ../index.html.
Needs numpy and scipy. API_FOOTBALL_KEY is read from the environment; without it only openfootball is used."""
import json,os,re,time,unicodedata,datetime as D,urllib.request,math,sys
os.chdir(os.path.dirname(os.path.abspath(__file__)))
from model import *
SEASON='2026-27';HL,K=500,10
API={78:'de',39:'en',140:'es',135:'it',61:'fr',88:'nl',94:'pt'}
OTHER={44:"Women's Super League",142:'Liga F',82:'Frauen-Bundesliga',274:'Indonesia Super League',296:'Thai League 1',278:'Malaysia Super League',340:'V.League 1'}
KEY=os.environ.get('API_FOOTBALL_KEY','').strip()
now=D.datetime.now(D.timezone.utc);today=now.date()
state=json.load(open('state.json')) if os.path.exists('state.json') else {}
for k in('results','dates','news','squads','other'):state.setdefault(k,{})

def get(url,h={}):
    with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'football-score-simulator',**h}),timeout=40) as r:return json.load(r)
calls=0
def api(path):
    """One API-Football request. Free plan: 100 a day and 10 a minute."""
    global calls
    if calls:time.sleep(7)
    calls+=1
    j=get('https://v3.football.api-sports.io/'+path,{'x-apisports-key':KEY})
    if j.get('errors'):raise RuntimeError(str(j['errors']))
    return j['response']

# ---- club names -------------------------------------------------------------
ALIAS={'Wolves':'Wolverhampton Wanderers FC','Inter':'FC Internazionale Milano','Lyon':'Olympique Lyonnais','Marseille':'Olympique de Marseille','Rennes':'Stade Rennais FC 1901',
 'Benfica':'Sport Lisboa e Benfica','Sporting CP':'Sporting Clube de Portugal','SC Braga':'Sporting Clube de Braga','Vitória SC':'Vitória Guimarães','Guimaraes':'Vitória Guimarães','Waalwijk':'RKC Waalwijk',
 'PSV Eindhoven':'PSV','NEC Nijmegen':'NEC','AZ Alkmaar':'AZ','Union Berlin':'1. FC Union Berlin','1899 Hoffenheim':'TSG 1899 Hoffenheim','Manchester City':'Manchester City FC','Manchester United':'Manchester United FC',
 'Paris Saint Germain':'Paris Saint-Germain FC','Paris FC':'Paris FC','Athletic Club':'Athletic Club','Atletico Madrid':'Club Atlético de Madrid','Real Madrid':'Real Madrid CF','Real Sociedad':'Real Sociedad de Fútbol'}
STOP=set('fc afc cf sc sv cd ca ac as us ud rc rcd ss ssc acf cfc ogc aj gd cs vfb vfl tsg bc club de do da la le calcio 1 04 05 07 1909 1907 1910 1913 1846 1848 1901 1899 65 1963 29 osc hsc sco'.split())
def tok(s):
    s=unicodedata.normalize('NFKD',s).encode('ascii','ignore').decode().lower();t=re.findall(r'[a-z0-9]+',s)
    return {x for x in t if x not in STOP} or set(t)
def match(name,teams):
    if name in teams:return name
    if ALIAS.get(name) in teams:return ALIAS[name]
    a=tok(name);best=[]
    for t in teams:
        b=tok(t);c=len(a&b)
        if c:best.append((c/len(a|b),t))
    best.sort(reverse=True)
    if best and (len(best)==1 or best[0][0]>best[1][0]):return best[0][1]
    print('NAME NOT MATCHED:',name);return None
def short(l,t):
    if l=='en':t=t.removesuffix(' AFC').removesuffix(' FC').removeprefix('AFC ')
    return t

# ---- downloads --------------------------------------------------------------
os.makedirs('data',exist_ok=True)
for s in('2024-25','2025-26','2026-27'):
    for l in L:
        p=f'data/{s}_{l}.1.json'
        if os.environ.get('OFFLINE') or(s!=SEASON and os.path.exists(p)):continue
        json.dump(get(f'https://raw.githubusercontent.com/openfootball/football.json/master/{s}/{l}.1.json'),open(p,'w'))
base={l:load(l) for l in L}
clubs={l:sorted({x[1] for x in m+f if x[3]==SEASON}|{x[2] for x in m+f if x[3]==SEASON}) for l,(m,f) in base.items()}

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
        lid=x['league']['id'];ft_=x['score']['fulltime'];done=x['fixture']['status']['short'] in('FT','AET','PEN') and ft_['home'] is not None
        d=x['fixture']['date'][:10];hn,an=x['teams']['home']['name'],x['teams']['away']['name']
        if lid in API:
            l=API[lid];h,a=match(hn,clubs[l]),match(an,clubs[l])
            if not h or not a:continue
            k=f'{l}|{h}|{a}';ids[i]=(k,x);state['dates'][k]=d
            if done:state['results'][k]=[d,ft_['home'],ft_['away']]
        elif lid in OTHER and done:state['other'][str(i)]=[lid,d,hn,an,ft_['home'],ft_['away']]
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
else:print('No API_FOOTBALL_KEY: results from openfootball only, no injury news')
state['news']={k:v for k,v in state['news'].items() if v['d']>=str(today-D.timedelta(1))}

# ---- ratings and page -------------------------------------------------------
bt=json.load(open('backtest.json'));out={'leagues':[],'news':{},'bt':bt['all'],'checked':state.get('checked',''),'other':len(state['other']),'today':str(today)}
missing=0;last=''
for l,q in L.items():
    ms,fx=base[l];have={(x[1],x[2]) for x in ms if x[3]==SEASON}
    for k,(d,gh,ga) in state['results'].items():
        s,h,a=k.split('|')
        if s==l and(h,a) not in have:ms.append((day(d),h,a,SEASON,gh,ga));have.add((h,a))
    ms.sort();last=max(last,str(D.date.fromordinal(ms[-1][0])))
    T=clubs[l];m=fit(ms,today.toordinal()+1,SEASON,HL,K,T);n,b,S,ix=m['n'],m['b'],m['S'],m['ix'];id={t:i for i,t in enumerate(T)};tt=[]
    for t in T:
        i=ix[t];f=[x for x in ms if t in x[1:3]][-5:]
        tt.append([short(l,t),round(float(b[2+i]),3),round(float(b[2+n+i]),3),round(float(S[2+i,2+i]),4),round(float(S[2+n+i,2+n+i]),4),''.join('D' if x[4]==x[5] else 'W' if(x[4]>x[5])==(x[1]==t) else 'L' for x in f)])
    F=[]
    for x in fx:
        if x[3]!=SEASON or(x[1],x[2]) in have:continue
        k=f'{l}|{x[1]}|{x[2]}';d=state['dates'].get(k,x[4])
        if d<str(today):missing+=1;continue
        F.append([d,x[5] if d==x[4] else '',id[x[1]],id[x[2]],x[6].replace('Matchday ','')])
        v=state['news'].get(k)
        if v and(v['h'] or v['a']):out['news'][f'{l}|{id[x[1]]}|{id[x[2]]}']={'h':v['h'],'a':v['a'],'f':effect(v['h'],v['a'])}
    F.sort()
    out['leagues'].append(dict(id=l,name=q,mu=round(float(b[0]),4),h=round(float(b[1]),4),rho=round(float(m['rho']),4),t=tt,f=F,bt=bt[l]))
out['last']=last;out['missing']=missing
json.dump(state,open('state.json','w'),ensure_ascii=False,separators=(',',':'),sort_keys=True)
js=json.dumps(out,ensure_ascii=False,separators=(',',':')).replace('<','\\u003c').replace('\u2028','').replace('\u2029','')
open('../index.html','w').write(open('page.html').read().replace('/*DATA*/',js))
print('Rebuilt. Last result',last,'| played but missing',missing,'| matches with news',len(out['news']))
