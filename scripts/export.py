from model import *
import pickle
hl,k,res,tot,cal=pickle.load(open('bt.pkl','rb'))
def nm(l,t):
    if l=='en':
        for s in (' AFC',' FC'):
            t=t.removesuffix(s)
        t=t.removeprefix('AFC ')
    return t
out={'leagues':[],'bt':{'n':tot['n'],'acc':round(float(tot['acc']),4),'home':round(float(tot['home']),4),'exact':round(float(tot['exact']),4),'cal':[[c[0],c[1],c[2],round(c[3],3),round(c[4],3)] for c in cal]}}
now=day('2026-12-30');gap=0
for l,q in L.items():
    ms,fx=load(l);S='2026-27';teams=sorted({x[1] for x in fx if x[3]==S}|{x[2] for x in fx if x[3]==S})
    m=fit(ms,day('2026-09-21'),S,hl,k,teams);n,b=m['n'],m['b'];ix=m['ix']
    tt=[]
    for t in teams:
        i=ix[t];f=[x for x in ms if t in x[1:3]][-5:]
        tt.append([nm(l,t),round(float(b[2+i]),3),round(float(b[2+n+i]),3),round(float(m['S'][2+i,2+i]),4),round(float(m['S'][2+n+i,2+n+i]),4),''.join('D' if x[4]==x[5] else 'W' if (x[4]>x[5])==(x[1]==t) else 'L' for x in f)])
    id={t:i for i,t in enumerate(teams)}
    F=[[x[4],x[5],id[x[1]],id[x[2]],x[6].replace('Matchday ','')] for x in sorted(fx) if x[3]==S and x[0]>=now]
    gap+=sum(x[3]==S and x[0]<now for x in fx)
    r=res[q];out['leagues'].append(dict(id=l,name=q,mu=round(float(b[0]),4),h=round(float(b[1]),4),rho=round(float(m['rho']),4),t=tt,f=F,bt=[r['n'],round(float(r['acc']),3),round(float(r['home']),3),round(float(r['exact']),3)]))
    print(q,len(F),F[0],sorted([(round(x[1]-x[2],2),x[0]) for x in tt])[-3:])
de=out['leagues'][0];nn=[t[0] for t in de['t']];print([f for f in de['f'] if 'Dortmund' in nn[f[2]]+nn[f[3]] and 'Bayern' in nn[f[2]]+nn[f[3]]],nn)
print('gap',gap);out['gap']=gap;json.dump(out,open('data.json','w'),ensure_ascii=False,separators=(',',':'))
