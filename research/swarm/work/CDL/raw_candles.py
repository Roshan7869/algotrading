#!/usr/bin/env python
"""CDL part 4: independent test on RAW 1h candles.
Does a candlestick pattern that CLOSES on bar t predict the return over
t+1..t+h (h=1,4,12), versus the unconditional distribution?
Data: SOL/XRP/SUI 1h futures, last 90 days. SIMULATION ONLY (read-only).
"""
import numpy as np, pandas as pd, talib
from scipy import stats

BASE = 'user_data/data/binance/futures/'
SYMS = ['SOL', 'XRP', 'SUI']
PAT = {  # name -> talib fn, sign of bullishness for the directional test
    'engulfing': (talib.CDLENGULFING, 1), 'hammer': (talib.CDLHAMMER, 1),
    'shootingstar': (talib.CDLSHOOTINGSTAR, -1), 'doji': (talib.CDLDOJI, 0),
    'harami': (talib.CDLHARAMI, 1), 'morningstar': (talib.CDLMORNINGSTAR, 1),
    'eveningstar': (talib.CDLEVENINGSTAR, -1), '3blackcrows': (talib.CDL3BLACKCROWS, -1),
    '3whitesoldiers': (talib.CDL3WHITESOLDIERS, 1), 'invertedhammer': (talib.CDLINVERTEDHAMMER, 1),
    'hangingman': (talib.CDLHANGINGMAN, -1), 'marubozu': (talib.CDLMARUBOZU, 1),
    'spinningtop': (talib.CDLSPINNINGTOP, 0), 'darkcloudcover': (talib.CDLDARKCLOUDCOVER, -1),
    'piercing': (talib.CDLPIERCING, 1), 'belthold': (talib.CDLBELTHOLD, 0),
    'longline': (talib.CDLLONGLINE, 0), 'shortline': (talib.CDLSHORTLINE, 0),
}
LOOKBACK_DAYS = 90
HS = [1, 4, 12]


def load(sym):
    f = pd.read_feather(BASE + f'{sym}_USDT_USDT-1h-futures.feather')
    f['date'] = pd.to_datetime(f['date'], utc=True)
    end = f.date.max()
    f = f[f.date > end - pd.Timedelta(days=LOOKBACK_DAYS)].reset_index(drop=True)
    return f, end


def bh(p, q=0.10):
    p = np.asarray(p, float); ok = ~np.isnan(p); idx = np.where(ok)[0]
    rej = np.zeros(len(p), bool)
    if not len(idx): return rej
    ps = p[idx]; order = np.argsort(ps); m = len(ps)
    passed = ps[order] <= q*np.arange(1, m+1)/m
    if passed.any():
        kmax = np.max(np.where(passed)[0]); rej[idx[order[:kmax+1]]] = True
    return rej


def run():
    frames = {}
    for s in SYMS:
        f, end = load(s)
        frames[s] = f
        print(f'{s}: {len(f)} bars, {f.date.min()} -> {f.date.max()} (end={end})')
    # pool
    rows = []
    for s, f in frames.items():
        o, h, l, c, v = (f[x].values.astype(float) for x in ['open', 'high', 'low', 'close', 'volume'])
        d = dict(sym=s, date=f.date.values, open=o, high=h, low=l, close=c, volume=v)
        for n, (fn, sgn) in PAT.items():
            d[n] = fn(o, h, l, c)
        d['body_frac'] = np.abs(c-o)/np.maximum(h-l, 1e-12)
        d['vol_z'] = (v - pd.Series(v).rolling(20).mean().values)/pd.Series(v).rolling(20).std().values
        d['bar_dir'] = np.sign(c-o)
        rows.append(pd.DataFrame(d))
    P = pd.concat(rows, ignore_index=True).sort_values('date').reset_index(drop=True)
    print('pooled bars:', len(P))

    res = []
    print('\n=== unconditional forward returns (all bars, overlapping) ===')
    for h in HS:
        fwd = P.groupby('sym').close.shift(-h)/P.close - 1
        print('h=%2dh  n=%5d mean=%+.6f%%  std=%.4f%%  p(up)=%.3f' % (
            h, fwd.notna().sum(), 100*fwd.mean(), 100*fwd.std(), (fwd.dropna() > 0).mean()))

    print('\n=== pattern -> forward return tests (non-overlapping samples) ===')
    print('%-15s %2s %5s %8s %8s %8s %7s %7s' % (
        'pattern', 'h', 'n', 'ret%', 'base%', 'diff%', 'p', 'dirp'))
    for n in PAT:
        for h in HS:
            fwd = P.groupby('sym').close.shift(-h)/P.close - 1
            m = P[n].ne(0) & fwd.notna()
            # non-overlapping: keep every h-th row of each symbol
            idx = P.index[m]
            keep = [i for i in idx if P.loc[i, 'date'].hour % h == 0] if h > 1 else list(idx)
            a = fwd.loc[keep].dropna()
            rest = fwd[~(m) & fwd.notna()]
            if h > 1:
                rest = rest[[i for i in rest.index if pd.Timestamp(P.loc[i, 'date']).hour % h == 0]]
            if len(a) < 12:
                continue
            sgn = PAT[n][1]
            if sgn != 0:
                dirp = stats.ttest_1samp(sgn*a.values, 0).pvalue
            else:
                dirp = np.nan
            pv = stats.ttest_ind(a.values, rest.values, equal_var=False).pvalue if len(rest) > 20 else np.nan
            res.append(dict(pattern=n, h=h, n=len(a), ret=a.mean()*100,
                            base=rest.mean()*100, diff=(a.mean()-rest.mean())*100,
                            p=pv, dirp=dirp, sgn=sgn))
            print('%-15s %2d %5d %+8.4f %+8.4f %+8.4f %7.4f %7.4f' % (
                n, h, len(a), a.mean()*100, rest.mean()*100,
                (a.mean()-rest.mean())*100, np.nan_to_num(pv, nan=1),
                np.nan_to_num(dirp, nan=1)))

    # family = all pattern tests; BH on the two-sided p
    pv = [np.nan if not np.isfinite(r['p']) else r['p'] for r in res]
    rej = bh(pv, 0.10)
    for r, b in zip(res, rej):
        r['bh10'] = bool(b)
    print('\npatterns tested: %d  (>=12 fires at some horizon); BH survivors q=0.10: %d'
          % (len(set(r['pattern'] for r in res)), sum(rej)))
    print('tests in raw-candle family:', len(res), ' survived:', int(sum(rej)))
    if sum(rej):
        for r in res:
            if r['bh10']:
                print('  SURVIVOR', r)

    # shape features as a small separate family
    print('\n=== shape features on raw candles (top decile vs rest, non-overlapping h=1) ===')
    fwd = P.groupby('sym').close.shift(-1)/P.close - 1
    for feat in ['body_frac', 'vol_z']:
        x = P[feat]
        hi = x >= x.quantile(0.9); lo = x <= x.quantile(0.1)
        a = fwd[hi & fwd.notna()]; b = fwd[lo & fwd.notna()]
        print('%-10s top10 n=%4d ret=%+.5f%%  bottom10 n=%4d ret=%+.5f%%  p=%.4f' % (
            feat, len(a), 100*a.mean(), len(b), 100*b.mean(),
            stats.ttest_ind(a, b, equal_var=False).pvalue))
    a = fwd[(P.bar_dir > 0) & fwd.notna()]; b = fwd[(P.bar_dir < 0) & fwd.notna()]
    print('%-10s bull n=%4d ret=%+.5f%%  bear n=%4d ret=%+.5f%%  p=%.4f' % (
        'bar_dir', len(a), 100*a.mean(), len(b), 100*b.mean(),
        stats.ttest_ind(a, b, equal_var=False).pvalue))
    pd.DataFrame(res).to_csv('research/swarm/work/CDL/raw_candle_tests.csv', index=False)


if __name__ == '__main__':
    run()
