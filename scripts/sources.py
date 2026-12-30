"""Free sources: fixtures and results for this season, past match statistics, and Premier League injury news.
openfootball and datasets/football-datasets (public domain), Wikipedia (CC BY-SA 4.0), olbauday/FPL-Core-Insights, oladeeayo/open-matchday (non-commercial use): latest results and bookmaker odds."""
import csv,io,json,os,re,time,unicodedata,urllib.parse,urllib.request,datetime as D
L={'de':'Bundesliga','en':'Premier League','es':'La Liga'}
day=lambda s:D.date.fromisoformat(s).toordinal()
def ft(x):
    s=x.get('score');s=s.get('ft') if isinstance(s,dict) else s
    return s if s and len(s)==2 else None
SEASON='2026-27';SEASONS=(SEASON,)
WIKI=L
DATASET={'en':'premier-league','es':'la-liga','de':'bundesliga'}
OPEN={'en':'ENG_1_premier-league','es':'ESP_1_la-liga','de':'GER_1_bundesliga'}
PAST='1213 1314 1415 1516 1617 1718 1819 1920 2021 2122 2223 2324 2425 2526'.split();NOW='2627'
FPL='https://raw.githubusercontent.com/olbauday/FPL-Core-Insights/main/data/2026-2027/'
UA='football-score-simulator/1.0 (https://github.com/KinanKaryadi/football-score-simulator)'
def raw(url,h={}):
    for n in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':UA,**h}),timeout=60) as r:return r.read().decode()
        except OSError:
            if n==2:raise
            time.sleep(5)
ALIAS={'RC Deportivo':'RC Deportivo La Coruña','Wolves':'Wolverhampton Wanderers FC','Inter':'FC Internazionale Milano','Inter Milan':'FC Internazionale Milano','Milan':'AC Milan','Lyon':'Olympique Lyonnais','Marseille':'Olympique de Marseille','Rennes':'Stade Rennais FC 1901','Brest':'Stade Brestois 29',
 'Benfica':'Sport Lisboa e Benfica','Sporting CP':'Sporting Clube de Portugal','SC Braga':'Sporting Clube de Braga','Braga':'Sporting Clube de Braga','Vitória SC':'Vitória Guimarães','Guimaraes':'Vitória Guimarães','Waalwijk':'RKC Waalwijk',
 'PSV Eindhoven':'PSV','NEC Nijmegen':'NEC','AZ Alkmaar':'AZ','Union Berlin':'1. FC Union Berlin','1899 Hoffenheim':'TSG 1899 Hoffenheim','Manchester City':'Manchester City FC','Manchester United':'Manchester United FC','Man City':'Manchester City FC','Man United':'Manchester United FC','Man Utd':'Manchester United FC','Spurs':'Tottenham Hotspur FC',"Nott'm Forest":'Nottingham Forest FC',
 'Paris Saint Germain':'Paris Saint-Germain FC','Paris Saint-Germain':'Paris Saint-Germain FC','Paris SG':'Paris Saint-Germain FC','Atletico Madrid':'Club Atlético de Madrid','Atlético Madrid':'Club Atlético de Madrid','Ath Madrid':'Club Atlético de Madrid','Ath Bilbao':'Athletic Club','Athletic Bilbao':'Athletic Club','Real Madrid':'Real Madrid CF','Real Sociedad':'Real Sociedad de Fútbol','Sociedad':'Real Sociedad de Fútbol',
 'Espanol':'RCD Espanyol de Barcelona','Barcelona':'FC Barcelona','Celta':'RC Celta de Vigo','Vallecano':'Rayo Vallecano de Madrid','Santander':'Real Racing Club de Santander','Bayern Munich':'FC Bayern München','Ein Frankfurt':'Eintracht Frankfurt',"M'gladbach":'Borussia Mönchengladbach','Hamburg':'Hamburger SV','FC Koln':'1. FC Köln','Dortmund':'Borussia Dortmund','Leverkusen':'Bayer 04 Leverkusen'}
STOP=set('fc f c afc cf sc sv cd ca ac as us ud rc rcd ss ssc acf cfc ogc aj gd cs vfb vfl tsg bc club de do da la le calcio w women femenino fem 1 04 05 07 1909 1907 1910 1913 1846 1848 1901 1899 65 1963 29 osc hsc sco'.split())
def tok(s):
    s=unicodedata.normalize('NFKD',s.replace('đ','d').replace('Đ','D')).encode('ascii','ignore').decode().lower();t=re.findall(r'[a-z0-9]+',s)
    return {x for x in t if x not in STOP} or set(t)
def match(name,teams,quiet=False):
    if name in teams:return name
    if ALIAS.get(name) in teams:return ALIAS[name]
    a=tok(name);best=sorted(((len(a&tok(t))/len(a|tok(t)),t) for t in teams),reverse=True)
    if best and best[0][0]>0 and(len(best)==1 or best[0][0]>best[1][0]):return best[0][1]
    if not quiet:print('NAME NOT MATCHED:',name)
def plain(v):
    v=re.sub(r'<!--.*?-->|<ref[^>]*/>|<ref.*?</ref>','',v)
    v=re.sub(r'\[\[(?:[^\]|]*\|)?([^\]]*)\]\]',r'\1',v);v=re.sub(r'\{\{\s*(?:nowrap|nobr|small)\s*\|','',v,flags=re.I)
    return re.sub(r"\{\{[^}]*\}\}|<[^>]*>|[{}']{2,}",'',v).strip()
def parse(x):
    names={};m={}
    for c,v in re.findall(r'\|\s*name_([^=\s|]+)\s*=\s*([^\n]*)',x):
        n=plain(v)
        if n:names[c]=n
    for a,b,v in re.findall(r'\|\s*match_([^_=\s|]+)_([^=\s|]+)\s*=([^\n]*)',x):
        v=re.sub(r'https?://\S+','',re.sub(r'<!--.*?-->|<ref.*','',v));s=re.search(r'(?<!\d)(\d{1,2})\s*(?:[–−-]|&ndash;)\s*(\d{1,2})(?!\d)',v)
        if s and int(s[1])<=15 and int(s[2])<=15:m[a+'_'+b]=[int(s[1]),int(s[2])]
    return names,m
def wiki_update(st):
    """Current season every time; finished seasons once."""
    w=st.setdefault('wiki',{});want={}
    for l,t in WIKI.items():
        for s in((SEASON,) if l in L else SEASONS):
            if s==SEASON or s not in w.get(l,{}):want[s.replace('-','–')+' '+t]=(l,s)
    def fetch(titles):
        out={}
        for i in range(0,len(titles),8):
            u='https://en.wikipedia.org/w/api.php?'+urllib.parse.urlencode(dict(action='query',redirects=1,prop='revisions',rvprop='content|timestamp',rvslots='main',format='json',formatversion=2,titles='|'.join(titles[i:i+8])))
            q=json.loads(raw(u))['query'];back={r['to']:r['from'] for r in q.get('redirects',[])}
            for p in q['pages']:
                if 'revisions' in p:r=p['revisions'][0];out[back.get(p['title'],p['title'])]=(r['timestamp'][:10],r['slots']['main']['content'])
            time.sleep(1)
        return out
    got=fetch(list(want));again=[]
    def put(t,ts,x):
        l,s=want[t];n,m=parse(x);old=w.get(l,{}).get(s,{}).get('m',{})
        if not m or len(m)<.9*len(old):return False
        w.setdefault(l,{})[s]=dict(t=ts,n=n,m=m);return True
    for t in want:
        if t not in got or not put(t,*got[t]):again.append(t)
    if again:
        g2=fetch(['Template:'+t+' table' for t in again])
        for t in again:
            k='Template:'+t+' table'
            if k not in g2 or not put(t,*g2[k]):print('WIKIPEDIA: no results table for',t)
    print('Wikipedia:',{l:{s:len(v['m']) for s,v in y.items()} for l,y in w.items()})
def fetch_files():
    os.makedirs('data',exist_ok=True)
    for s in SEASONS:
        for l in L:
            p=f'data/{s}_{l}.1.json'
            if s==SEASON or not os.path.exists(p):open(p,'w').write(raw(f'https://raw.githubusercontent.com/openfootball/football.json/master/{s}/{l}.1.json'))
    os.makedirs('hist',exist_ok=True)
    for l,n in DATASET.items():
        for y in PAST+[NOW]:
            p=f'hist/{n}_{y}.csv'
            if y==NOW or not os.path.exists(p):open(p,'w').write(raw(f'https://raw.githubusercontent.com/datasets/football-datasets/main/datasets/{n}/season-{y}.csv'))
    # Optional extras: a failure here must not stop the update
    for p,u in [(f'om_{k}_{l}.csv',f'https://raw.githubusercontent.com/oladeeayo/open-matchday/master/data/{n}/{k}_2627.csv') for l,n in OPEN.items() for k in('results','fixtures','odds_fixtures','odds_1x2')]+[('fpl_'+f,FPL+f) for f in('playerstats.csv','players.csv','teams.csv')]:
        try:open('data/'+p,'w').write(raw(u))
        except OSError as e:
            if os.path.exists('data/'+p) and 'odds' in p:os.remove('data/'+p)
            print('not available:',u.split('/')[-2:],e)
def main_league(l,st,today):
    """Matches (day,home,away,season,goals,goals), clubs, and fixtures still to play."""
    ms=[];fx={}
    for s in SEASONS:
        for x in json.load(open(f'data/{s}_{l}.1.json'))['matches']:
            g=ft(x);h,a=x['team1'],x['team2']
            if s==SEASON:fx[h,a]=[x['date'],x.get('time',''),x['round'].replace('Matchday ','')]
            if g:ms.append((day(x['date']),h,a,s)+tuple(g))
    T=sorted({h for h,_ in fx}|{a for _,a in fx});have={(m[1],m[2]):m[4:] for m in ms if m[3]==SEASON};bad=0
    def add(h,a,d,g):
        nonlocal bad
        if not h or not a or(h,a) not in fx:return
        if(h,a) in have:bad+=tuple(have[h,a])!=tuple(g);return
        have[h,a]=tuple(g);ms.append((min(day(d),today.toordinal()),h,a,SEASON)+tuple(g))
    if l in DATASET:
        for r in csv.DictReader(open(f'hist/{DATASET[l]}_{NOW}.csv')):
            if r['FTHG'] and r['FTAG']:add(match(r['HomeTeam'],T),match(r['AwayTeam'],T),r['Date'],(int(float(r['FTHG'])),int(float(r['FTAG']))))
    if os.path.exists(f'data/om_results_{l}.csv'):
        for r in csv.DictReader(open(f'data/om_results_{l}.csv')):
            if r['ft_home'] and r['ft_away']:add(match(r['home'],T),match(r['away'],T),r['date'],(int(float(r['ft_home'])),int(float(r['ft_away']))))
    for k,(d,x,y) in st['results'].items():
        s,h,a=k.split('|')
        if s==l:add(h,a,d,(x,y))
    w=st.get('wiki',{}).get(l,{}).get(SEASON)
    if w:
        nm={c:match(n,T) for c,n in w['n'].items()}
        for k,g in w['m'].items():
            h,a=(nm.get(c) for c in k.split('_',1))
            if h and a and(h,a) in fx:add(h,a,fx[h,a][0],g)
    if bad:print(l,'scores that differ between sources:',bad)
    return sorted(ms),T,{k:v for k,v in fx.items() if k not in have}
def kickoffs(l,T,fx):
    """Latest dates and kick-off times. The source writes times in UTC+1 all year; they are stored here in UTC."""
    for v in fx.values():v[1]=''
    p=f'data/om_fixtures_{l}.csv'
    if not os.path.exists(p):return
    n=0
    for r in csv.DictReader(open(p)):
        k=match(r['home'],T),match(r['away'],T)
        if k in fx:
            n+=fx[k][0]!=r['date'];fx[k][0]=r['date']
            if r['time']:fx[k][1]=(D.datetime.fromisoformat(r['date']+'T'+r['time'])-D.timedelta(hours=1)).strftime('%Y-%m-%dT%H:%MZ')
    print(l,'dates corrected',n,'with kick-off time',sum(bool(v[1]) for v in fx.values()),'of',len(fx))
def odds(l,T,fx):
    """Result chances from the average current price of all bookmakers, for matches still to play,
    with the average and best prices: {(home, away): (chances, average, best)}"""
    a,b=(f'data/om_{k}_{l}.csv' for k in('odds_fixtures','odds_1x2'));out={}
    if not(os.path.exists(a) and os.path.exists(b)):return out
    pr={}
    for r in csv.DictReader(open(b)):
        try:q=[float(r[k]) for k in('home','draw','away')]
        except (ValueError,KeyError):continue
        if min(q)>1 and 1<=sum(1/x for x in q)<1.25:pr.setdefault(r['match_id'],[]).append(q)
    for r in csv.DictReader(open(a)):
        q=pr.get(r['match_id'],[]);h,w=match(r['home'],T),match(r['away'],T)
        if len(q)>=3 and h and w and(h,w) in fx and abs(day(r['date'])-day(fx[h,w][0]))<=3:
            v=[1/(sum(x[i] for x in q)/len(q)) for i in range(3)];lo,hi=.5,3
            for _ in range(40):
                k=(lo+hi)/2
                if sum(x**k for x in v)>1:lo=k
                else:hi=k
            t=sum(x**k for x in v);out[h,w]=([x**k/t for x in v],[round(1/x,3) for x in v],[max(x[i] for x in q) for i in range(3)])
    return out
