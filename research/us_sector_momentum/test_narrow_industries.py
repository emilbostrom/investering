"""49 industries, top 3 / top 5, two-weekly, gross."""
from french import *
R=load('49_Industry_Portfolios_Daily.csv').loc['1998':]; ew=R.mean(axis=1); rk=lambda x:x.rank(axis=1,pct=True)
sg={'2w+1m+3m':sum(rk(cum(R,l)) for l in(10,21,63))/3,'3+6+12m':sum(rk(cum(R,l)) for l in(63,126,252))/3,'12-1':rk(cum(R,252,21))}
for a in('2000','2013'):
    for k,v in sg.items():
        for n in(3,5):
            z=[run(R,v.values,n,10,a,0,o) for o in(0,5)]; s=sum(q[0] for q in z)/2; d=stats(s,ew.loc[a:]); print(f"49ind top{n} {k} from {a}: gross exEW {d['ex']*100:.1f}% t{d['t']:.1f} sh {d['sh']:.2f} dd {d['mdd']*100:.0f} to {z[0][1]:.1f}x")
