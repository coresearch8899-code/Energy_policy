"""R6 analyses on the existing data (no new data, no new selection rules).

A. Reciprocal cross-country transfer. The national weekly optimum (P4) and weekday optimum (P3) selected on
   each country's development year are applied unchanged in every other country's held-out period.
   Transfer loss L(s -> d) = PC_d(own P4 of d) - PC_d(P4 of s), system level, in pp; asymmetry
   L(s -> d) - L(d -> s). Selection-aware bootstrap: development and test weeks of all three countries are
   resampled independently, every calendar is re-selected, and the matrix is recomputed.

B. Regional coverage-loss tolerance. The non-loss rule is relaxed so that every region may lose up to tau pp
   relative to the reference calendar on development data (tau = 0, 1, 2, 3, 5 and 10 pp):
       max PC_c(W)  s.t.  PC_{c,r}(W) >= PC_{c,r}(W_ref) - tau   for all r.
   Two references as in the paper: P0 at 65 h, and the local weekday optimum P3 at every budget.
   Held-out results: national gain over tau = 0, remaining coverage opportunity cost, realised worst regional
   change, and whether the realised loss exceeded tau. Selection-aware bootstrap as in A.

Thresholds: full-period top-5% (as in the main analysis); 65-h results repeated with re-estimated thresholds.
Writes results/r6_transfer_matrix.csv, results/r6_transfer_boot.csv, results/r6_tolerance.csv,
results/r6_tolerance_boot.csv.
"""
import os
import sys
import time
from pathlib import Path
import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from duration_inference import CASES, th, ind, br, BASE                           # noqa: E402
from r2_analyses import SP, BUDGETS, Weeks                                         # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
R = ROOT / 'results'
NSEL = int(os.environ.get('R6_NSEL', 10000))
SEED = 2026
TAUS = (0, 1, 2, 3, 5, 10)

# development and held-out periods per country (as in the main analysis)
DEV = {'Thailand': th[2023], 'India': ind.loc['2022'], 'Brazil': br[2023]}
TEST = {('Thailand', '2024'): th[2024], ('India', '2023'): ind.loc['2023'], ('India', '2024 Jan-Apr'): ind.loc['2024'],
        ('Brazil', '2024'): br[2024], ('Brazil', '2025'): br[2025]}
PRIMARY = [('Thailand', '2024'), ('India', '2023'), ('Brazil', '2024')]
COUNTRIES = ('Thailand', 'India', 'Brazil')


def sel_tol(sp, C, ref, tau, dden):
    """Constrained national optimum; every region may lose up to tau pp of its development coverage vs ref."""
    slack = tau * dden[1:] / 100.0
    ok = (C[:, 1:] - C[ref, 1:] >= -slack - 1e-9).all(axis=1)
    return sp.best(C[:, 0], ok, True)


def evaluate(sp, dev_cnt, tst):
    """Selections for one country at one budget from slot counts; returns dict of indices."""
    C = sp.A @ dev_cnt
    p3 = sp.best(C[:, 0], sp.wd); p4 = sp.best(C[:, 0])
    dden = dev_cnt.sum(axis=0)
    out = dict(p3=p3, p4=p4)
    for tau in TAUS:
        out[('nl3', tau)] = sel_tol(sp, C, p3, tau, dden)
        if sp.i0 is not None:
            out[('nl0', tau)] = sel_tol(sp, C, sp.i0, tau, dden)
    return out


def pc(ct, den, i, j=0):
    return 100.0 * ct[i, j] / den[j]


def run_point():
    rows_m, rows_t = [], []
    devw = {c: Weeks(DEV[c]) for c in COUNTRIES}
    tstw = {k: Weeks(v) for k, v in TEST.items()}
    for b, sp in SP.items():
        sel = {c: evaluate(sp, devw[c].fixed(np.arange(devw[c].n)), None) for c in COUNTRIES}
        for (dc, dt), W in tstw.items():
            full = W.fixed(np.arange(W.n)); ct = sp.A @ full; den = full.sum(axis=0)
            own4, own3 = sel[dc]['p4'], sel[dc]['p3']
            for sc in COUNTRIES:
                for cal in ('p4', 'p3'):
                    k = sel[sc][cal]
                    reg = 100.0 * (ct[k, 1:] - ct[own3, 1:]) / den[1:]
                    rows_m.append(dict(budget=b, source=sc, dest=dc, test=dt, calendar=cal.upper(),
                                       schedule=str(sp.c[k]), pc=pc(ct, den, k),
                                       loss_vs_own_p4=pc(ct, den, own4) - pc(ct, den, k),
                                       loss_vs_own_p3=pc(ct, den, own3) - pc(ct, den, k),
                                       worst_regional_vs_own_p3=reg.min(),
                                       regions_below_own_p3=int((reg < -1e-9).sum())))
            # tolerance
            dfull = devw[dc].fixed(np.arange(devw[dc].n)); dden = dfull.sum(axis=0); Cd = sp.A @ dfull
            for refname in ('nl3', 'nl0'):
                if refname == 'nl0' and sp.i0 is None:
                    continue
                ref = own3 if refname == 'nl3' else sp.i0
                base = sel[dc][(refname, 0)]
                for tau in TAUS:
                    k = sel[dc][(refname, tau)]
                    reg_te = 100.0 * (ct[k, 1:] - ct[ref, 1:]) / den[1:]
                    reg_dev = 100.0 * (Cd[k, 1:] - Cd[ref, 1:]) / dden[1:]
                    rows_t.append(dict(budget=b, country=dc, test=dt, reference='P3' if refname == 'nl3' else 'P0',
                                       tau=tau, schedule=str(sp.c[k]), weekend=sp.c[k][3] > 0,
                                       dev_national_gain_vs_tau0=100.0 * (Cd[k, 0] - Cd[base, 0]) / dden[0],
                                       dev_tc=100.0 * (Cd[own4, 0] - Cd[k, 0]) / dden[0],
                                       dev_worst_regional=reg_dev.min(),
                                       test_pc=pc(ct, den, k),
                                       test_national_gain_vs_tau0=pc(ct, den, k) - pc(ct, den, base),
                                       test_national_vs_ref=pc(ct, den, k) - pc(ct, den, ref),
                                       test_tc=pc(ct, den, own4) - pc(ct, den, k),
                                       test_worst_regional=reg_te.min(),
                                       test_worst_region=TEST[(dc, dt)].columns[1 + int(np.argmin(reg_te))],
                                       test_regions_beyond_tau=int((reg_te < -tau - 1e-9).sum())))
    m = pd.DataFrame(rows_m); t = pd.DataFrame(rows_t)
    m.to_csv(R / 'r6_transfer_matrix.csv', index=False); t.to_csv(R / 'r6_tolerance.csv', index=False)
    return m, t


def q(v):
    v = np.asarray(v, float)
    return dict(ci_low=np.quantile(v, 0.025), ci_high=np.quantile(v, 0.975),
                share_pos=100 * (v > 1e-9).mean(), share_neg=100 * (v < -1e-9).mean())


def run_boot():
    rng = np.random.default_rng(SEED)
    devw = {c: Weeks(DEV[c]) for c in COUNTRIES}
    tstw = {k: Weeks(TEST[k]) for k in PRIMARY}
    acc_m, acc_t = {}, {}
    t0 = time.time()
    modes = ('fixed', 'requantile')
    for it in range(NSEL):
        idd = {c: rng.integers(devw[c].n, size=devw[c].n) for c in COUNTRIES}
        idt = {k: rng.integers(tstw[k].n, size=tstw[k].n) for k in PRIMARY}
        for mode in modes:
            budgets = BUDGETS if mode == 'fixed' else (65,)
            dev = {c: getattr(devw[c], mode)(idd[c]) for c in COUNTRIES}
            tst = {k: getattr(tstw[k], mode)(idt[k]) for k in PRIMARY}
            for b in budgets:
                sp = SP[b]
                sel = {c: evaluate(sp, dev[c], None) for c in COUNTRIES}
                for (dc, dt) in PRIMARY:
                    ct = sp.A @ tst[(dc, dt)]; den = tst[(dc, dt)].sum(axis=0)
                    for sc in COUNTRIES:
                        if sc == dc:
                            continue
                        for cal in ('p4', 'p3'):
                            v = pc(ct, den, sel[dc]['p4']) - pc(ct, den, sel[sc][cal])
                            acc_m.setdefault((mode, b, sc, dc, cal.upper()), []).append(v)
                    own3 = sel[dc]['p3']
                    for refname in ('nl3', 'nl0'):
                        if refname == 'nl0' and sp.i0 is None:
                            continue
                        ref = own3 if refname == 'nl3' else sp.i0
                        base = sel[dc][(refname, 0)]
                        for tau in TAUS:
                            k = sel[dc][(refname, tau)]
                            reg = 100.0 * (ct[k, 1:] - ct[ref, 1:]) / den[1:]
                            key = (mode, b, dc, 'P3' if refname == 'nl3' else 'P0', tau)
                            a = acc_t.setdefault(key, {'gain': [], 'tc': [], 'worst': [], 'beyond': []})
                            a['gain'].append(pc(ct, den, k) - pc(ct, den, base))
                            a['tc'].append(pc(ct, den, sel[dc]['p4']) - pc(ct, den, k))
                            a['worst'].append(reg.min())
                            a['beyond'].append(reg.min() < -tau - 1e-9)
        if it in (99, 999):
            print(f'{it + 1} draws: {time.time() - t0:.0f} s', flush=True)
    rows = []
    for (mode, b, sc, dc, cal), v in acc_m.items():
        rows.append(dict(mode=mode, budget=b, source=sc, dest=dc, calendar=cal, **q(v)))
    # asymmetry on paired draws
    for mode in modes:
        for b in (BUDGETS if mode == 'fixed' else (65,)):
            for i, a_ in enumerate(COUNTRIES):
                for b_ in COUNTRIES[i + 1:]:
                    for cal in ('P4', 'P3'):
                        v = np.array(acc_m[(mode, b, a_, b_, cal)]) - np.array(acc_m[(mode, b, b_, a_, cal)])
                        rows.append(dict(mode=mode, budget=b, source=a_, dest=b_, calendar=cal + ' asymmetry', **q(v)))
    pd.DataFrame(rows).to_csv(R / 'r6_transfer_boot.csv', index=False)
    rows = []
    for (mode, b, dc, ref, tau), a in acc_t.items():
        g, tc, w = (np.array(a[x], float) for x in ('gain', 'tc', 'worst'))
        rows.append(dict(mode=mode, budget=b, country=dc, reference=ref, tau=tau,
                         gain_ci_low=np.quantile(g, .025), gain_ci_high=np.quantile(g, .975), gain_share_pos=100 * (g > 1e-9).mean(),
                         gain_median=np.median(g),
                         tc_ci_low=np.quantile(tc, .025), tc_ci_high=np.quantile(tc, .975),
                         worst_ci_low=np.quantile(w, .025), worst_ci_high=np.quantile(w, .975),
                         p_beyond_tau=100 * np.mean(a['beyond'])))
    pd.DataFrame(rows).to_csv(R / 'r6_tolerance_boot.csv', index=False)


if __name__ == '__main__':
    pd.set_option('display.width', 250); pd.set_option('display.max_rows', 500)
    m, t = run_point()
    print(m.query('budget == 65').round(2).to_string(index=False))
    print(t.query('reference == "P3" and test in ["2024", "2023"]').drop(columns=['test_worst_region']).round(2).to_string(index=False))
    print(t.query('reference == "P0"').round(2).to_string(index=False))
    if NSEL:
        run_boot()
        print(pd.read_csv(R / 'r6_transfer_boot.csv').query('budget == 65').round(2).to_string(index=False))
        print(pd.read_csv(R / 'r6_tolerance_boot.csv').round(2).to_string(index=False))
