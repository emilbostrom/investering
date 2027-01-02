"""How long would you have lagged? 12 broad industries, always invested and with filter, plus blends with the market."""
import sys; sys.argv = ['x', 'none', '12']
from alt_final import *
x = pd.DataFrame({'inv': robust(R, 3).r, 'flt': robust(R, 3, filt(R)).r, 'm': MKT}).dropna()['1930':]; M = (1+x).resample('ME').prod(); L = np.log(M)
for c in ('inv', 'flt'):
    for a in ('1930', '2000'):
        d = (L[c]-L.m)[a:]; o = []
        for y in (1, 3, 5, 10): r = d.rolling(12*y).sum().dropna()/y; o.append(f'{y}y: ahead {np.mean(r>0)*100:.0f}%, worst {(np.exp(r.min())-1)*100:.1f}%/yr')
        q = d.cumsum(); u = (q < q.cummax()); run_ = (u.groupby((~u).cumsum()).cumsum()).max(); print(c, a, '|', ' | '.join(o), '| longest below relative peak', run_, 'months')
per = (('1930','1999'),('2000','2026'),('2013','2026'))
for w in (.3, .5): show(f'{int(w*100)}% sector momentum, rest market', (1-w)*x.m+w*x.inv, per)
show('50% invested version + 50% filter version', .5*x.inv+.5*x.flt, per); show('sector momentum', x.inv, per); show('with filter', x.flt, per); show('market', x.m, per)
