"""Past matches with bookmakers' prices (Club Football Match Data, MIT)."""
import csv,os,datetime as D
import numpy as np
from sources import raw
if not os.path.exists('data/Matches.csv'):os.makedirs('data',exist_ok=True);open('data/Matches.csv','w').write(raw('https://raw.githubusercontent.com/xgabora/Club-Football-Match-Data-2000-2025/main/data/Matches.csv'))
def fair(q):
    q=1/np.array(q);lo,hi=.5,3
    for _ in range(40):
        k=(lo+hi)/2
        if (q**k).sum()>1:lo=k
        else:hi=k
    return q**k/(q**k).sum()
NAME={'Nottm Forest':"Nott'm Forest",'MGladbach':"M'gladbach"};DIV={'E0':'en','SP1':'es','D1':'de'};O={}
for r in csv.DictReader(open('data/Matches.csv')):
    if r['Division'] in DIV and r['MatchDate']>='2012-07' and r['OddHome'] and r['OddDraw'] and r['OddAway'] and r['FTHome']:
        O[DIV[r['Division']],D.date.fromisoformat(r['MatchDate'][:10]).toordinal(),NAME.get(r['HomeTeam'],r['HomeTeam']),NAME.get(r['AwayTeam'],r['AwayTeam'])]=([float(r[k]) for k in('OddHome','OddDraw','OddAway')],float(r['FTHome']),float(r['FTAway']))
