"""Revision analyses (R1): peak-duration sensitivity, bootstrap block length, selection-aware bootstrap.

Uses the same data, slot definition, high-load rule and tie-breaking rules as run.py.
Writes results/duration_sensitivity.csv, results/block_length.csv, results/selection_aware.csv
and results/complete_week_regional.csv.
"""
from pathlib import Path
import numpy as np
import pandas as pd
from make_figures import load_th, load_csv

ROOT = Path(__file__).resolve().parent.parent
D, R = ROOT / 'data', ROOT / 'results'
NB = 2000          # conditional bootstrap draws (as in run.py)
NSEL = 1000        # selection-aware draws
SLOTS = np.arange(48)
BASE = (9, 13, 0, 0)


def slot(i):
    return i.hour.to_numpy() + 24 * (i.dayofweek.to_numpy() >= 5)


def sched(s):
    ws, wl, es, el = s
    return ((SLOTS >= ws) & (SLOTS < ws + wl)) | ((SLOTS >= 24 + es) & (SLOTS < 24 + es + el))


def candidates(budget, weekend_lengths):
    out = []
    for el in weekend_lengths:
        if (budget - 2 * el) % 5:
            continue
        wl = (budget - 2 * el) // 5
        if not (1 <= wl <= 24 and el <= 24):
            continue
        for ws in range(25 - wl):
            for es in (range(25 - el) if el else [0]):
                out.append((ws, wl, es, el))
    return out


def hi(d, q=0.95):
    return (d >= d.quantile(q)).to_numpy()


def counts(h, idx):
    s = slot(idx)
    return np.stack([h[s == k].sum(axis=0) for k in SLOTS])


def pick(C, cands, eligible):
    return max(eligible, key=lambda i: (C[i], -abs(cands[i][0] - 9), -cands[i][3], -cands[i][2], cands[i]))


def pick_constrained(C, cands, eligible):
    return max(eligible, key=lambda i: (C[i, 0], -abs(cands[i][0] - 9), -cands[i][3]))


def week_groups(idx, block):
    if block == '1d':
        return idx.normalize()
    w = idx.to_period('W')
    if block == '1w':
        return w
    k = {'2w': 2, '4w': 4}[block]
    o = w.asi8
    return pd.Index((o - o.min()) // k)


def boot_ci(h, a, b, idx, rng, block='1w'):
    """Paired block-bootstrap percentile interval for 100*(sum h*a - sum h*b)/sum h, calendars fixed."""
    f = pd.DataFrame({'n': h.astype(int), 'd': h.astype(int) * (a.astype(int) - b.astype(int))}, index=idx)
    blk = f.groupby(week_groups(idx, block)).sum().to_numpy()
    ind = rng.integers(len(blk), size=(NB, len(blk)))
    z = blk[ind].sum(axis=1)
    x = 100 * z[:, 1] / np.where(z[:, 0] > 0, z[:, 0], np.nan)
    return np.nanquantile(x, [0.025, 0.975])


th = {y: load_th(y) for y in (2023, 2024)}
ind = load_csv(D / 'india_hourly_load_2019_2024.csv')
br = {y: load_csv(D / f'brazil_hourly_load_{y}.csv') for y in (2023, 2024, 2025)}
CASES = [('Thailand', '2024', th[2023], th[2024]), ('India', '2023', ind.loc['2022'], ind.loc['2023']),
         ('India', '2024 Jan-Apr', ind.loc['2022'], ind.loc['2024']), ('Brazil', '2024', br[2023], br[2024]),
         ('Brazil', '2025', br[2023], br[2025])]


# ------------------------------------------------------------------ 1. peak-duration sensitivity
def duration_sensitivity():
    rng = np.random.default_rng(42)
    rows = []
    for set_name, wk in [('primary', (0, 5, 10)), ('extended', (0, 5, 10, 15, 20))]:
        for budget in (15, 25, 35, 45, 55, 65):
            cands = candidates(budget, wk)
            A = np.array([sched(s) for s in cands], dtype=int)
            wd = [i for i, s in enumerate(cands) if s[3] == 0]
            Cth = A @ counts(hi(th[2023]), th[2023].index)
            thai_p4 = pick(Cth[:, 0], cands, range(len(cands)))
            for country, test, tr, te in CASES:
                Ctr = A @ counts(hi(tr), tr.index)
                Hte = hi(te); Cte = A @ counts(Hte, te.index); den = Hte.sum(axis=0)
                p3 = pick(Ctr[:, 0], cands, wd)
                p4 = pick(Ctr[:, 0], cands, range(len(cands)))
                elig = np.flatnonzero((Ctr[:, 1:] >= Ctr[p3, 1:]).all(axis=1))
                nl = pick_constrained(Ctr, cands, elig)
                p1 = thai_p4
                st = slot(te.index)
                m = {k: A[v, st].astype(bool) for k, v in dict(p3=p3, p4=p4, nl=nl, p1=p1).items()}
                reg_delta = 100 * (Cte[p4, 1:] - Cte[p3, 1:]) / den[1:]
                j = int(np.argmin(reg_delta)) + 1
                row = dict(set=set_name, budget=budget, country=country, test=test, n_candidates=len(cands),
                           p3=str(cands[p3]), p4=str(cands[p4]), nl=str(cands[nl]), thai_p4=str(cands[p1]),
                           n_feasible=len(elig),
                           cov_p3=100 * Cte[p3, 0] / den[0], cov_p4=100 * Cte[p4, 0] / den[0],
                           cov_nl=100 * Cte[nl, 0] / den[0], cov_p1=100 * Cte[p1, 0] / den[0],
                           weekend_value=100 * (Cte[p4, 0] - Cte[p3, 0]) / den[0],
                           transfer_vs_local_weekday=100 * (Cte[p1, 0] - Cte[p3, 0]) / den[0],
                           tc=100 * (Cte[p4, 0] - Cte[nl, 0]) / den[0],
                           worst_region=te.columns[j], worst_region_delta=reg_delta[j - 1],
                           regions_negative=int((reg_delta < -1e-9).sum()))
                if set_name == 'primary':
                    h0 = Hte[:, 0]
                    for key, a, b in [('weekend_value', 'p4', 'p3'), ('transfer_vs_local_weekday', 'p1', 'p3'), ('tc', 'p4', 'nl')]:
                        lo, hi_ = boot_ci(h0, m[a], m[b], te.index, rng)
                        row[key + '_lo'], row[key + '_hi'] = lo, hi_
                    lo, hi_ = boot_ci(Hte[:, j], m['p4'], m['p3'], te.index, rng)
                    row['worst_region_lo'], row['worst_region_hi'] = lo, hi_
                rows.append(row)
    out = pd.DataFrame(rows)
    out.to_csv(R / 'duration_sensitivity.csv', index=False)
    return out


# ------------------------------------------------------------------ 2. block length and 3. selection-aware bootstrap
CANDS = candidates(65, (0, 5, 10))
assert len(CANDS) == 532
A65 = np.array([sched(s) for s in CANDS], dtype=int)
WD = [i for i, s in enumerate(CANDS) if s[3] == 0]
I0 = CANDS.index(BASE)


def select(C):
    """Returns P3, P4, P6 (non-loss vs P0) for a candidate-by-unit count matrix C."""
    p3 = pick(C[:, 0], CANDS, WD)
    p4 = pick(C[:, 0], CANDS, range(len(CANDS)))
    elig = np.flatnonzero((C[:, 1:] >= C[I0, 1:]).all(axis=1))
    return p3, p4, pick_constrained(C, CANDS, elig)


def weekly_counts(d):
    """Per calendar week: slot-by-unit counts of high-load hours (threshold on the whole period)."""
    h = hi(d); s = slot(d.index); w = d.index.to_period('W')
    keys = w.unique()
    arr = np.zeros((len(keys), 48, d.shape[1]), dtype=np.int32)
    pos = pd.Index(keys).get_indexer(w)
    np.add.at(arr, (pos, s), h.astype(np.int32))
    return arr


def block_length_and_selection():
    rng = np.random.default_rng(42)
    rows_b, rows_s = [], []
    th_w = weekly_counts(th[2023])
    p4_thai = select((A65 @ th_w.sum(axis=0)))[1]
    for country, test, tr, te in CASES:
        Ctr = A65 @ counts(hi(tr), tr.index)
        p3, p4, p6 = select(Ctr)
        p1 = p4_thai
        h = hi(te)[:, 0]; st = slot(te.index)
        m = {k: A65[v, st].astype(bool) for k, v in dict(p0=I0, p1=p1, p3=p3, p4=p4, p6=p6).items()}
        contrasts = [('P4 - P0', 'p4', 'p0'), ('P4 - P3', 'p4', 'p3'), ('P1 - P0', 'p1', 'p0'), ('TC = P4 - P6', 'p4', 'p6')]
        for name, a, b in contrasts:
            est = 100 * ((h & m[a]).sum() - (h & m[b]).sum()) / h.sum()
            for block in ('1d', '1w', '2w', '4w'):
                lo, hi_ = boot_ci(h, m[a], m[b], te.index, rng, block)
                rows_b.append(dict(country=country, test=test, contrast=name, block=block, delta_pp=est, ci_low=lo, ci_high=hi_))
        # selection-aware: resample development weeks (re-select every calendar, including the Thai one
        # that is transferred) and test weeks (re-evaluate); thresholds stay those of the full periods
        dev_w, te_w = weekly_counts(tr), weekly_counts(te)
        vals = {n: [] for n, _, _ in contrasts}
        same_p4 = same_p3 = 0
        for _ in range(NSEL):
            q3, q4, q6 = select(A65 @ dev_w[rng.integers(len(dev_w), size=len(dev_w))].sum(axis=0))
            q1 = select(A65 @ th_w[rng.integers(len(th_w), size=len(th_w))].sum(axis=0))[1] if country != 'Thailand' else q4
            tw = te_w[rng.integers(len(te_w), size=len(te_w))].sum(axis=0)
            ct, den = A65 @ tw, tw[:, 0].sum()
            sel = dict(p0=I0, p1=q1, p3=q3, p4=q4, p6=q6)
            for n, a, b in contrasts:
                vals[n].append(100 * (ct[sel[a], 0] - ct[sel[b], 0]) / den)
            same_p4 += int(q4 == p4); same_p3 += int(q3 == p3)
        for n, a, b in contrasts:
            est = 100 * ((h & m[a]).sum() - (h & m[b]).sum()) / h.sum()
            v = np.array(vals[n])
            rows_s.append(dict(country=country, test=test, contrast=n, delta_pp=est,
                               sel_ci_low=np.quantile(v, 0.025), sel_ci_high=np.quantile(v, 0.975),
                               share_positive=100 * (v > 0).mean(), share_negative=100 * (v < 0).mean(),
                               p4_same_as_original_pct=100 * same_p4 / NSEL, p3_same_as_original_pct=100 * same_p3 / NSEL))
    pd.DataFrame(rows_b).to_csv(R / 'block_length.csv', index=False)
    pd.DataFrame(rows_s).to_csv(R / 'selection_aware.csv', index=False)


# ------------------------------------------------------------------ 4. complete-week check at regional level
def complete_week_regional():
    s = pd.read_csv(R / 'sensitivity.csv').query('clock_offset == 0').copy()
    s['abs_diff'] = (s.complete_week_delta - s.all_delta).abs()
    s.sort_values('abs_diff', ascending=False).to_csv(R / 'complete_week_regional.csv', index=False)
    return s


if __name__ == '__main__':
    d = duration_sensitivity()
    block_length_and_selection()
    s = complete_week_regional()
    pd.set_option('display.width', 250)
    print(d.query("set=='primary'")[['budget', 'country', 'test', 'p3', 'p4', 'cov_p3', 'cov_p4', 'weekend_value', 'weekend_value_lo',
                                    'weekend_value_hi', 'worst_region', 'worst_region_delta', 'n_feasible', 'tc', 'transfer_vs_local_weekday']].round(2).to_string(index=False))
    print(d.query("set=='extended'")[['budget', 'country', 'test', 'p4', 'weekend_value', 'worst_region_delta', 'tc']].round(2).to_string(index=False))
    print(pd.read_csv(R / 'block_length.csv').round(2).to_string(index=False))
    print(pd.read_csv(R / 'selection_aware.csv').round(2).to_string(index=False))
    print('complete-week max abs diff system:', s.query("region=='system'").abs_diff.max().round(2),
          '| all regions:', s.abs_diff.max().round(2))
    print(s.sort_values('abs_diff', ascending=False).head(6)[['country', 'test', 'region', 'policy', 'all_delta', 'complete_week_delta', 'abs_diff']].round(2).to_string(index=False))
