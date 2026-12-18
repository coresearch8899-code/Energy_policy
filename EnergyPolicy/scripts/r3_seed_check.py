"""R3 check: Monte Carlo stability of the selection-aware intervals for Brazil 2024 at 65 h.

Re-runs the R2 selection-aware bootstrap for this case only with three further seeds (10,000 draws each)
and reports the 95% interval of the Thai-fitted calendar relative to P3 and to P0, for both threshold forms.
Also reports how often the Thai calendar or the Brazilian P3 differ from the original selection, since a
re-selected Thai calendar is the only way to obtain much larger losses.
Writes results/r3_seed_check.csv.
"""
import sys
from pathlib import Path
import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from r2_analyses import SP, Weeks, th, CASES, R

sp = SP[65]
_, _, tr, te = [c for c in CASES if c[0] == 'Brazil' and c[1] == '2024'][0]
TW, DW, EW = Weeks(th[2023]), Weeks(tr), Weeks(te)
orig_thai = sp.select(TW.fixed(np.arange(TW.n)))[1]
orig_p3 = sp.select(DW.fixed(np.arange(DW.n)))[0]
rows = []
for seed in (7, 11, 2027):
    rng = np.random.default_rng(seed)
    v = {m: {'P1-P3': [], 'P1-P0': [], 'thai_changed': 0, 'p3_changed': 0} for m in ('fixed', 'requantile')}
    for _ in range(10000):
        idd = rng.integers(DW.n, size=DW.n); idt = rng.integers(TW.n, size=TW.n); ide = rng.integers(EW.n, size=EW.n)
        for m in ('fixed', 'requantile'):
            q3 = sp.select(getattr(DW, m)(idd))[0]
            q1 = sp.select(getattr(TW, m)(idt))[1]
            tst = getattr(EW, m)(ide); den = tst[:, 0].sum(); ct = sp.A @ tst[:, :1]
            v[m]['P1-P3'].append(100 * (ct[q1, 0] - ct[q3, 0]) / den)
            v[m]['P1-P0'].append(100 * (ct[q1, 0] - ct[sp.i0, 0]) / den)
            v[m]['thai_changed'] += int(q1 != orig_thai); v[m]['p3_changed'] += int(q3 != orig_p3)
    for m in v:
        for k in ('P1-P3', 'P1-P0'):
            a = np.array(v[m][k])
            rows.append(dict(seed=seed, mode=m, contrast=k, ci_low=np.quantile(a, 0.025), ci_high=np.quantile(a, 0.975),
                             min=a.min(), thai_changed_pct=v[m]['thai_changed'] / 100, p3_changed_pct=v[m]['p3_changed'] / 100))
out = pd.DataFrame(rows)
out.to_csv(R / 'r3_seed_check.csv', index=False)
print(out.round(2).to_string(index=False))
