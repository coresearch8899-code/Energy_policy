"""R4: monthly maxima of the Indian national hourly series (Apr 2023 - Apr 2024) and the annual maxima,
for comparison with official peak-met statistics (Supplementary Table S1, Indian part).
Writes ../results/india_monthly_max.csv."""
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
d = pd.read_csv(ROOT / 'data' / 'india_hourly_load_2019_2024.csv', parse_dates=['datetime'])
d = d.set_index('datetime')['national']
sub = d['2023-04-01':'2024-04-30 23:00']
rows = []
for per, s in sub.groupby(sub.index.to_period('M')):
    t = s.idxmax()
    rows.append(dict(month=str(per), max_mw=round(float(s.max()), 2), stamp=t.strftime('%Y-%m-%d %H:%M')))
out = pd.DataFrame(rows)
out.to_csv(ROOT / 'results' / 'india_monthly_max.csv', index=False)
print(out.to_string(index=False))
for y, a, b in [(2022, '2022-01-01', '2022-12-31 23:00'), (2023, '2023-01-01', '2023-12-31 23:00'),
                (2024, '2024-01-01', '2024-04-30 23:00')]:
    s = d[a:b]
    print(y, s.idxmax(), round(float(s.max()), 2))
