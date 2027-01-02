"""Current ranking under the rule (fresh start, no holdings), plus which stocks drove the backtest since 2013."""
from borsdata_backtest import *
s = Setup(); t = len(idx)-1; e = s.elv[t] & np.isfinite(s.S[t]); n = np.bincount(si[e], minlength=len(IL)); ok = n >= 6
q = sum(pd.Series(np.where(ok, z[t], np.nan)).rank(pct=True) for z in s.zs)/3; q.index = IL
print('signal date', idx[t].date(), 'stocks', e.sum(), 'industries', ok.sum())
nm = L.set_index('t'); nm['dv'] = DV.iloc[-1]/1e6
for k, (i, v) in enumerate(q.dropna().sort_values(ascending=False).head(5).items()):
    c = pd.Series(s.S[t], cols)[e & (si == IL.index(i))].sort_values(ascending=False).head(6); print(f'{k+1}. {i} ({v:.2f}, {n[IL.index(i)]} stocks)')
    for a, b in c.items(): print(f'     {a:6}{b:.2f}  {nm.name[a] if False else nm.loc[a,"name"]:38} cap ${nm.cap[a]/1e3:.1f}bn  ${nm.dv[a]:.0f}m/day  3m {nm.p3[a]:.0f}%  6m {nm.p6[a]:.0f}%  F{nm.f[a]}')
# contribution to log of each pick, averaged over start days
C_ = {}; offs = range(0,21,3)
for o in offs:
    lg = []; backtest(s, offs=[o], log=lg); 
    for (d, _, p), nx in zip(lg, lg[1:]+[(idx[-1],0,0)]):
        if d.year < 2013: continue
        a, b = idx.get_loc(d)+1, min(idx.get_loc(nx[0])+1, len(idx)-1)
        for x in p:
            r = np.prod(1+RV[a+1:b+1, cols.index(x)])-1; C_.setdefault(x, {}).setdefault(d.year, 0); C_[x][d.year] += r/9/len(offs)
c = pd.DataFrame(C_).T; tot = c.sum(axis=1).sort_values(ascending=False); print('sum of contributions 2013-26 (pct pts)', round(tot.sum()*100), '| top 12:', {k: (round(v*100,1), nm.loc[k,'ind'], int(c.loc[k].idxmax())) for k, v in tot.head(12).items()})
v = [(x, y, round(c.loc[x,y]*100,1)) for y in (2013,2020,2021) for x in c[y].sort_values(ascending=False).head(4).index]; print(v)
# remove the 5 and 10 best contributors with hindsight
for k in (5, 10):
    s2 = Setup(only=set(cols)-set(tot.head(k).index)); line(f'without the {k} best stocks', *backtest(s2), s.ew)
