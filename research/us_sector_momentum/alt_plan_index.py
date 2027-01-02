"""The full plan (70 rotation / 15 momentum / 15 value) with part of it moved to the S&P 500. SEK, costs included, back to target each March.
python alt_plan_index.py DIR FRENCH    DIR = a copy of Claude/gtaa with its cache built; FRENCH = folder with Kenneth French's Europe_25_Portfolios_ME_{BE-ME,Prior_12_2}.csv
and Europe_25_Portfolios_ME_{BE-ME,Prior_250_20}_Daily.csv. European portfolios stand in for the Swedish share lists (as in gtaa/sleeves.py), less 2 points a year for costs."""
import sys; G, FR = sys.argv[1:3]; sys.argv = ['x', G, 'long']
from alt_index_weights import *
from pathlib import Path
PX = L['USA'].ffill(); usd = PX/w.data.yahoo('VFINX').reindex(L.index).ffill()
def table(f, daily):
    X = (Path(FR)/f).read_text().splitlines(); i = next(k for k, x in enumerate(X) if 'Average Value Weighted Returns -- '+('Daily' if daily else 'Monthly') in x)+2; r = []
    for x in X[i:]:
        p = x.split(',')
        if len(p) != 26 or len(p[0].strip()) != (8 if daily else 6): break
        r.append([p[0].strip()]+[float(v) for v in p[1:]])
    d = pd.DataFrame(r).set_index(0).replace(-99.99, np.nan)/100; d.index = pd.to_datetime(d.index, format='%Y%m%d' if daily else '%Y%m'); d.columns = range(25); return d[[9, 14, 19]].mean(axis=1)  # best fifth in the three middle size groups
def stock(kind, dk):
    """Daily path, shifted so that each month equals the monthly portfolio (the daily momentum portfolio is re-formed every day)."""
    d, m = np.log1p(table(f'Europe_25_Portfolios_ME_{dk}_Daily.csv', True)), np.log1p(table(f'Europe_25_Portfolios_ME_{kind}.csv', False)); k = d.index.to_period('M'); m.index = m.index.to_period('M')
    gap = (m-d.groupby(k).sum())/d.groupby(k).count(); raw = np.exp(d.groupby(k).sum().sum()/(len(d)/261))-1, np.exp(m.sum()/(len(m)/12))-1
    v = np.exp((d+gap.reindex(k).values).cumsum()); print(kind, 'USD %/yr daily file, monthly file, used', np.round([raw[0]*100, raw[1]*100, (v.iloc[-1]**(261/len(d))-1)*100], 1))
    return (v.reindex(v.index.union(L.index)).ffill().reindex(L.index)*usd).pct_change(fill_method=None).fillna(0)
MOM0, VAL0 = stock('Prior_12_2', 'Prior_250_20'), stock('BE-ME', 'BE-ME')
PLANS = {'Plan today: 0/70/15/15': (0, .7, .15, .15), '10/60/15/15': (.1, .6, .15, .15), '20/50/15/15': (.2, .5, .15, .15), '30/40/15/15': (.3, .4, .15, .15), '40/30/15/15': (.4, .3, .15, .15),
         '20 taken evenly: 20/56/12/12': (.2, .56, .12, .12), '20 from shares: 20/70/5/5': (.2, .7, .05, .05), 'S&P 500 only': (1, 0, 0, 0), 'Rotation only': (0, 1, 0, 0), 'Momentum part only': (0, 0, 1, 0), 'Value part only': (0, 0, 0, 1)}
END = '2026-10-30'; PP = (('1997-04', END), ('1997-04', '2012'), ('2013', END))
def run(c, fee=.02, luck=0, rotcut=0, only=None):
    out = {}; rng = np.random.default_rng(1)
    for o, k, n, z in R:
        if k != c: continue
        i = n.index; e = [rng.standard_normal(len(i))*luck/261**.5-luck**2/522 for _ in range(2)]
        p = [IDX[i], n-rotcut/261, z-rotcut/261, MOM0[i]-fee/261+e[0], VAL0[i]-fee/261+e[1]]
        for q, (a, b, m, v) in PLANS.items():
            if only is None or q in only: out.setdefault(q, []).append(mix(p, [a, b/2, b/2, m, v], c)[:END])
    return out
if __name__ == '__main__':
    with ProcessPoolExecutor(4) as ex: R = list(ex.map(rot, [(o, c) for c in (.0025, .004) for o in OFFS]))
    C = run(.004)
    for a, b in PP:
        print(f'\n== {a}..{b}, 0.40%   S&P/rotation/momentum/value: return (range) | vol | ret/vol | worst')
        for k, v in C.items(): q = np.array([st(r[a:b]) for r in v]); print(f'{k:32}{q[:,0].mean():5.1f} ({q[:,0].min():.1f}-{q[:,0].max():.1f})  {q[:,1].mean():5.1f}  {q[:,2].mean():5.2f}  {q[:,3].mean():5.1f}')
    D = pd.DataFrame({k: sum(v)/len(v) for k, v in C.items()}); print('\nfalls and single years')
    for nm, a, b in (('2000-09..2003-03', '2000-09-01', '2003-03-12'), ('2007-10..2009-03', '2007-10-09', '2009-03-09'), ('2020 crash', '2020-02-19', '2020-03-23'), ('2022', '2022-01-03', '2022-12-30')): print(f'{nm:18}', ((1+D[a:b].iloc[1:]).prod()-1).mul(100).round(0).astype(int).to_dict())
    A = np.log((1+D).resample('ME').prod()); T = (np.exp(A.rolling(120).sum()/10)-1).dropna()*100; print('\n10-year periods', len(T)); print(pd.DataFrame({'worst': T.min(), 'median': T.median(), 'best': T.max(), 'beats S&P %': T.gt(T['S&P 500 only'], axis=0).mean()*100, 'beats plan today %': T.gt(T.iloc[:, 0], axis=0).mean()*100}).round(1).to_string())
    print('\nmonthly correlation with S&P', (np.exp(A)-1).corr()['S&P 500 only'].round(2).to_dict())
    Y = ((1+D.iloc[:, [0, 2, 7]]).groupby(D.index.year).prod()-1).mul(100).round(0).astype(int); print(Y.T.to_string())
    two = list(PLANS)[:3:2]; print('\nsensitivity, 1997-2026: return, vol, ret/vol, worst')
    for nm, kw in (('base', {}), ('0.25% cost', dict(c=.0025)), ('share lists earn 3 points less', dict(fee=.05)), ('luck of ten shares, 8.7% a year each', dict(luck=.087)), ('luck 18%', dict(luck=.18)), ('rotation earns 2 points less', dict(rotcut=.02))):
        x = run(**{'c': .004, **kw}, only=two); print(f'{nm:38}', {k[:12]: np.mean([st(r['1997-04':END]) for r in v], axis=0).round(2).tolist() for k, v in x.items()})
