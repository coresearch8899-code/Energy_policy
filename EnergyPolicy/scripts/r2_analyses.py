"""Revision analyses (R2), added after the second internal review.

1. Selection-aware bootstrap with 10,000 draws for the main 65-h contrasts and for every peak budget
   (15-65 h): development weeks are resampled and P3, P4, the non-loss calendar and the Thai-fitted
   calendar are re-selected; test weeks are resampled and the re-selected calendars evaluated.
   Two threshold modes, computed on the same resampled weeks:
     'fixed'      - top-5% thresholds of the full development / test periods (as in R1);
     'requantile' - thresholds re-estimated on each resampled series.
2. Ex-post check on held-out data: weekend-inclusive calendars that would have preserved every region's
   coverage relative to the local weekday optimum, although none did so on development data.

Writes results/selection_aware_r2.csv, results/selection_aware_duration.csv, results/expost_nonloss.csv.
Uses the selection and tie-breaking rules of run.py / duration_inference.py (checked by assertion).
"""
import sys
import time
from pathlib import Path
import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from duration_inference import (CASES, th, candidates, sched, counts, hi, pick, pick_constrained, slot, BASE)

ROOT = Path(__file__).resolve().parent.parent
R = ROOT / 'results'
NSEL = int(__import__('os').environ.get('R2_NSEL', 10000))
SEED = 2026
BUDGETS = (15, 25, 35, 45, 55, 65)


# ------------------------------------------------------------------ vectorised selection (same rules)
class Space:
    def __init__(self, budget):
        self.c = candidates(budget, (0, 5, 10))
        self.A = np.array([sched(s) for s in self.c], dtype=np.int64)
        n = len(self.c)
        self.big = n + 1
        k1 = sorted(range(n), key=lambda i: (-abs(self.c[i][0] - 9), -self.c[i][3], -self.c[i][2], self.c[i]))
        self.prio = np.empty(n, dtype=np.int64); self.prio[k1] = np.arange(n)          # pick()
        k2 = sorted(range(n), key=lambda i: (-abs(self.c[i][0] - 9), -self.c[i][3], -i))
        self.prio_c = np.empty(n, dtype=np.int64); self.prio_c[k2] = np.arange(n)      # pick_constrained()
        self.wd = np.array([s[3] == 0 for s in self.c])
        self.i0 = self.c.index(BASE) if BASE in self.c else None

    def best(self, c0, mask=None, constrained=False):
        s = c0 * self.big + (self.prio_c if constrained else self.prio)
        if mask is not None:
            s = np.where(mask, s, -1)
        return int(np.argmax(s))

    def select(self, cnt):
        """cnt: slot-by-unit counts. Returns p3, p4, non-loss vs P3, non-loss vs P0 (65 h only)."""
        C = self.A @ cnt
        p3 = self.best(C[:, 0], self.wd)
        p4 = self.best(C[:, 0])
        nl3 = self.best(C[:, 0], (C[:, 1:] >= C[p3, 1:]).all(axis=1), True)
        nl0 = self.best(C[:, 0], (C[:, 1:] >= C[self.i0, 1:]).all(axis=1), True) if self.i0 is not None else None
        return p3, p4, nl3, nl0


SP = {b: Space(b) for b in BUDGETS}


def check_equivalence():
    """The vectorised rules must reproduce the original selections on the original data."""
    for b, sp in SP.items():
        for d in [th[2023]] + [c[2] for c in CASES]:
            C = sp.A @ counts(hi(d), d.index)
            wd = [i for i in range(len(sp.c)) if sp.wd[i]]
            p3 = pick(C[:, 0], sp.c, wd); p4 = pick(C[:, 0], sp.c, range(len(sp.c)))
            e3 = np.flatnonzero((C[:, 1:] >= C[p3, 1:]).all(axis=1))
            got = sp.select(counts(hi(d), d.index))
            assert (got[0], got[1], got[2]) == (p3, p4, pick_constrained(C, sp.c, e3)), b
            if sp.i0 is not None:
                e0 = np.flatnonzero((C[:, 1:] >= C[sp.i0, 1:]).all(axis=1))
                assert got[3] == pick_constrained(C, sp.c, e0)
    print('vectorised selection reproduces the original rules')


# ------------------------------------------------------------------ resampling helpers
class Weeks:
    """Calendar-week blocks of one period, for fixed-threshold counts and for re-estimated thresholds."""

    def __init__(self, d):
        self.x = d.to_numpy(float); self.s = slot(d.index)
        w = d.index.to_period('W'); keys = w.unique()
        pos = pd.Index(keys).get_indexer(w)
        self.rows = [np.flatnonzero(pos == k) for k in range(len(keys))]
        h = hi(d).astype(np.int64)
        self.wc = np.zeros((len(keys), 48, d.shape[1]), dtype=np.int64)
        np.add.at(self.wc, (pos, self.s), h)
        self.n = len(keys)

    def fixed(self, ids):
        return self.wc[ids].sum(axis=0)

    def requantile(self, ids):
        r = np.concatenate([self.rows[k] for k in ids])
        X = self.x[r]
        H = (X >= np.nanquantile(X, 0.95, axis=0)).astype(np.int64)   # NaN hours never count, as in hi()
        out = np.zeros((48, X.shape[1]), dtype=np.int64)
        np.add.at(out, self.s[r], H)
        return out


def summarise(v):
    v = np.asarray(v)
    return dict(sel_ci_low=np.quantile(v, 0.025), sel_ci_high=np.quantile(v, 0.975),
                share_positive=100 * (v > 1e-9).mean(), share_negative=100 * (v < -1e-9).mean())


def run():
    rng = np.random.default_rng(SEED)
    TW = Weeks(th[2023])
    rows_main, rows_dur, rows_ex = [], [], []
    for country, test, tr, te in CASES:
        t0 = time.time()
        DW, EW = Weeks(tr), Weeks(te)
        # point estimates and original selections
        orig = {}
        for b, sp in SP.items():
            loc = sp.select(DW.fixed(np.arange(DW.n)))
            thai = sp.select(TW.fixed(np.arange(TW.n)))[1]
            full = EW.fixed(np.arange(EW.n))
            ct = sp.A @ full; den = full[:, 0].sum()
            orig[b] = (loc, thai, ct, den)
            # ---- ex-post non-loss on held-out data (relative to the local weekday optimum)
            p3 = loc[0]
            ok = (ct[:, 1:] >= ct[p3, 1:]).all(axis=1) & ~sp.wd
            Cd = sp.A @ DW.fixed(np.arange(DW.n))
            ok_dev = (Cd[:, 1:] >= Cd[p3, 1:]).all(axis=1) & ~sp.wd
            gain = 100 * (ct[:, 0] - ct[p3, 0]) / den
            best = int(np.flatnonzero(ok)[np.argmax(gain[ok])]) if ok.any() else None
            rows_ex.append(dict(budget=b, country=country, test=test, n_weekend=int((~sp.wd).sum()),
                                n_weekend_nonloss_dev=int(ok_dev.sum()), n_weekend_nonloss_test=int(ok.sum()),
                                n_weekend_nonloss_test_gain=int((ok & (gain > 1e-9)).sum()),
                                best_calendar=str(sp.c[best]) if best is not None else '',
                                best_gain=gain[best] if best is not None else np.nan,
                                best_regional=('; '.join(f'{c}: {100 * (ct[best, j + 1] - ct[p3, j + 1]) / EW.fixed(np.arange(EW.n))[:, j + 1].sum():+.2f}'
                                                         for j, c in enumerate(te.columns[1:])) if best is not None else '')))
        # ---- bootstrap
        acc = {(b, m, k): [] for b in BUDGETS for m in ('fixed', 'requantile') for k in ('wv', 'tr', 'same3', 'same4', 'samet')}
        main = {(m, k): [] for m in ('fixed', 'requantile') for k in ('P4 - P0', 'P4 - P3', 'P1 - P0', 'TC = P4 - P6', 'same4', 'same3')}
        for _ in range(NSEL):
            idd = rng.integers(DW.n, size=DW.n)
            idt = idd if country == 'Thailand' else rng.integers(TW.n, size=TW.n)
            ide = rng.integers(EW.n, size=EW.n)
            for mode in ('fixed', 'requantile'):
                f = getattr(DW, mode); dev = f(idd)
                thc = dev if country == 'Thailand' else getattr(TW, mode)(idt)
                tst = getattr(EW, mode)(ide); den = tst[:, 0].sum()
                for b, sp in SP.items():
                    q3, q4, _, q6 = sp.select(dev)
                    q1 = q4 if country == 'Thailand' else sp.select(thc)[1]
                    ct = sp.A @ tst[:, :1]
                    acc[(b, mode, 'wv')].append(100 * (ct[q4, 0] - ct[q3, 0]) / den)
                    acc[(b, mode, 'tr')].append(100 * (ct[q1, 0] - ct[q3, 0]) / den)
                    acc[(b, mode, 'same3')].append(q3 == orig[b][0][0])
                    acc[(b, mode, 'same4')].append(q4 == orig[b][0][1])
                    acc[(b, mode, 'samet')].append(q1 == orig[b][1])
                    if b == 65:
                        i0 = sp.i0
                        main[(mode, 'P4 - P0')].append(100 * (ct[q4, 0] - ct[i0, 0]) / den)
                        main[(mode, 'P4 - P3')].append(100 * (ct[q4, 0] - ct[q3, 0]) / den)
                        main[(mode, 'P1 - P0')].append(100 * (ct[q1, 0] - ct[i0, 0]) / den)
                        main[(mode, 'TC = P4 - P6')].append(100 * (ct[q4, 0] - ct[q6, 0]) / den)
                        main[(mode, 'same4')].append(q4 == orig[b][0][1]); main[(mode, 'same3')].append(q3 == orig[b][0][0])
        for b in BUDGETS:
            (p3, p4, _, p6), p1, ct, den = orig[b]
            est = {'wv': 100 * (ct[p4, 0] - ct[p3, 0]) / den, 'tr': 100 * (ct[p1, 0] - ct[p3, 0]) / den}
            for mode in ('fixed', 'requantile'):
                for k, name in (('wv', 'weekend_value'), ('tr', 'transfer_vs_local_weekday')):
                    rows_dur.append(dict(budget=b, country=country, test=test, mode=mode, contrast=name, delta_pp=est[k],
                                         **summarise(acc[(b, mode, k)]),
                                         p3_same_pct=100 * np.mean(acc[(b, mode, 'same3')]),
                                         p4_same_pct=100 * np.mean(acc[(b, mode, 'same4')]),
                                         thai_same_pct=100 * np.mean(acc[(b, mode, 'samet')])))
        (p3, p4, _, p6), p1, ct, den = orig[65]
        i0 = SP[65].i0
        est = {'P4 - P0': (p4, i0), 'P4 - P3': (p4, p3), 'P1 - P0': (p1, i0), 'TC = P4 - P6': (p4, p6)}
        for mode in ('fixed', 'requantile'):
            for name, (a, b_) in est.items():
                rows_main.append(dict(country=country, test=test, mode=mode, contrast=name,
                                      delta_pp=100 * (ct[a, 0] - ct[b_, 0]) / den, **summarise(main[(mode, name)]),
                                      p4_same_as_original_pct=100 * np.mean(main[(mode, 'same4')]),
                                      p3_same_as_original_pct=100 * np.mean(main[(mode, 'same3')])))
        print(f'{country} {test}: {time.time() - t0:.0f} s', flush=True)
    pd.DataFrame(rows_main).to_csv(R / 'selection_aware_r2.csv', index=False)
    pd.DataFrame(rows_dur).to_csv(R / 'selection_aware_duration.csv', index=False)
    pd.DataFrame(rows_ex).to_csv(R / 'expost_nonloss.csv', index=False)


if __name__ == '__main__':
    check_equivalence()
    run()
    pd.set_option('display.width', 250)
    print(pd.read_csv(R / 'selection_aware_r2.csv').round(2).to_string(index=False))
    print(pd.read_csv(R / 'selection_aware_duration.csv').round(2).to_string(index=False))
    print(pd.read_csv(R / 'expost_nonloss.csv').drop(columns='best_regional').round(2).to_string(index=False))
