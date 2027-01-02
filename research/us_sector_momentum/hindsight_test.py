"""How much does using today's F-Score >= 5 list inflate results? Same rule on point-in-time S&P 500 members,
all of them vs only those on today's Borsdata list (11 GICS sectors)."""
import engine as e
from engine import *
B = pd.read_csv(DATA+'borsdata_list.csv', sep=';', keep_default_na=False)['Info - Yahoo'].str.replace('-', '.')
on = np.array([c in set(B) for c in cols]); base = e.elig.copy()
print('S&P members in 2013-26 on the list:', round((base['2013':] if False else base[idx.searchsorted(pd.Timestamp('2013')):])[:, on].sum()/base[idx.searchsorted(pd.Timestamp('2013')):].sum(), 2))
for n, mask in (('all members', base), ('only on today\'s list', base & on), ('only NOT on today\'s list', base & ~on)):
    e.elig = mask; r = lambda x: x.where(mask).rank(axis=1, pct=True)
    S_ = sum(r(rs(E2, l)) for l in (42,84,126))/3
    Q = pd.DataFrame({s: RM.where(mask).loc[:, sec == s].mean(axis=1) for s in SL})
    q = sum(srk(lsum(Q, l)) for l in (42,84,126))/3
    ew = R.where(pd.DataFrame(mask, idx, cols).shift(1, fill_value=False)).mean(axis=1).fillna(0)
    line(f'{n}: equal weight', ew['2000':], 0); line(f'{n}: 3x3 2+4+6m monthly+buffer', *bt(S_, q, hold=21, buf=3, sbuf=2))
