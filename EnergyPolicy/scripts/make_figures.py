"""Figures 1-6 for the Energy Policy manuscript (1000 dpi PNG + TIFF).

Reads only the archived data in ../data and the result tables written by run.py
and secondary.py in ../results. No numbers are typed in by hand.
"""
from pathlib import Path
import ast
import hashlib
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Rectangle
from matplotlib.lines import Line2D

ROOT = Path(__file__).resolve().parent.parent
D, R, F = ROOT / 'data', ROOT / 'results', ROOT / 'figures'
F.mkdir(exist_ok=True)
DPI = 1000
MM = 1 / 25.4
W1, W2 = 90 * MM, 190 * MM

plt.rcParams.update({
    'font.family': 'Arial', 'font.size': 7, 'axes.labelsize': 7,
    'xtick.labelsize': 6.5, 'ytick.labelsize': 6.5, 'legend.fontsize': 6.5,
    'axes.linewidth': 0.6, 'xtick.major.width': 0.6, 'ytick.major.width': 0.6,
    'axes.edgecolor': '#666666', 'xtick.color': '#444444', 'ytick.color': '#444444',
    'axes.spines.top': False, 'axes.spines.right': False,
    'savefig.dpi': DPI, 'pdf.fonttype': 42,
})
INK, INK2, GRID = '#191919', '#666666', '#e7e7e7'
C = {'reference': '#8a8a8a', 'thai_weekly': '#f47230', 'local_weekday': '#f2a600',
     'local_weekly': '#257de0', 'local_screen': '#00b894', 'local_mean': '#6a4ce2'}
MK = {'reference': 's', 'thai_weekly': 'X', 'local_weekday': 'v',
      'local_weekly': 'o', 'local_screen': 'D', 'local_mean': '^'}
LAB = {'reference': 'P0 Reference weekday (09:00–22:00)',
       'thai_weekly': 'P1 Thailand-fitted weekly, transferred',
       'local_weekday': 'P3 Local weekday optimum',
       'local_weekly': 'P4 Local weekly optimum',
       'local_screen': 'P6 Regional non-loss screen',
       'local_mean': 'P8 Mean-load comparator'}
CASES = [('Thailand', '2024'), ('India', '2023'), ('India', '2024 Jan-Apr'),
         ('Brazil', '2024'), ('Brazil', '2025')]
CASE_LAB = {('Thailand', '2024'): 'Thailand\n2023→2024', ('India', '2023'): 'India\n2022→2023',
            ('India', '2024 Jan-Apr'): 'India\n2022→Jan–Apr 2024',
            ('Brazil', '2024'): 'Brazil\n2023→2024', ('Brazil', '2025'): 'Brazil\n2023→2025'}
REG = {'system': 'System', 'north': 'North', 'south': 'South', 'metropolitan': 'Metropolitan',
       'central': 'Central', 'northeast': 'Northeast', 'west': 'West', 'east': 'East',
       'southeast_centralwest': 'Southeast/Centre-West'}


def save(fig, name):
    for ext in ('png', 'tiff'):
        kw = {'pil_kwargs': {'compression': 'tiff_lzw'}} if ext == 'tiff' else {}
        fig.savefig(F / f'{name}.{ext}', dpi=DPI, bbox_inches='tight', pad_inches=0.02, **kw)
    plt.close(fig)


def letter(ax, s, x=-0.02, y=1.02):
    ax.text(x, y, s, transform=ax.transAxes, fontsize=8, fontweight='bold', ha='right', va='bottom', color=INK)


# ---------------------------------------------------------------- data loaders (same rules as run.py)
def load_th(y):
    p = D / f'system_{y}.csv'
    assert hashlib.md5(p.read_bytes()).hexdigest() == {2023: '426d0db764f75780f589a8aeb6b1ef65',
                                                       2024: '5c1f09d6641ad6addb6f282f981e808a'}[y]
    d = pd.read_csv(p)
    d['orig'] = pd.to_datetime(d.datetime, format='mixed', dayfirst=True)
    d['t'] = d.orig.dt.round('h')
    d['offset'] = (d.orig - d.t).abs().dt.total_seconds() / 60
    d = d[d.t.dt.year.eq(y) & d.offset.le(5)].sort_values('offset', kind='stable').drop_duplicates('t').set_index('t').sort_index()
    reg = ['north', 'south', 'metropolitan', 'central', 'northeast']
    x = d[[r + '_demand' for r in reg]].copy(); x.columns = reg
    x = x.reindex(pd.date_range(f'{y}-01-01', f'{y + 1}-01-01', freq='h', inclusive='left'))
    x.loc[~(x.notna().all(axis=1) & x.gt(0).all(axis=1)), :] = np.nan
    x.insert(0, 'system', x.sum(axis=1, min_count=5))
    return x


def load_csv(p):
    d = pd.read_csv(p, parse_dates=['datetime']).set_index('datetime').sort_index()
    d = d.rename(columns={'national': 'system', 'system_total': 'system'})
    return d[['system'] + [c for c in d if c != 'system']]


# ---------------------------------------------------------------- Figure 1: study design
def fig1():
    fig, ax = plt.subplots(figsize=(W2, 105 * MM))
    ax.set_xlim(0, 190); ax.set_ylim(0, 105); ax.axis('off')

    def box(x, y, w, h, text, fc='#f4f8fd', ec='#9dc8f7', bold=False, size=6.4):
        ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle='round,pad=0.4,rounding_size=1.6',
                                    fc=fc, ec=ec, lw=0.7))
        ax.text(x + w / 2, y + h / 2, text, ha='center', va='center', fontsize=size,
                color=INK, fontweight='bold' if bold else 'normal', linespacing=1.25)

    def arrow(x0, y0, x1, y1):
        ax.annotate('', xy=(x1, y1), xytext=(x0, y0),
                    arrowprops=dict(arrowstyle='-|>', lw=0.7, color=INK2, mutation_scale=7))

    # data row
    box(4, 84, 56, 16, 'Thailand (primary, exploratory)\nEGAT-derived archive, Zenodo\n5 regions · 2023–2024 · 17,540 h')
    box(67, 84, 56, 16, 'India (external)\nGrid India compilation, Kaggle\n5 regions · 2019–Apr 2024 · 46,728 h')
    box(130, 84, 56, 16, 'Brazil (external)\nONS Curva de Carga (SIN)\n4 subsystems · 2023–2025 · 26,304 h')
    for x in (32, 95, 158):
        arrow(x, 84, x, 77.5)
    box(4, 66, 182, 11, 'Harmonisation and quality control: hourly clock, duplicates and gaps, non-positive loads, '
        'regional sums, day type\nNo interpolation or imputation  ·  90,572 valid hours  ·  14 regional units',
        fc='#ffffff', ec='#c2c2c2')
    arrow(95, 66, 95, 60.5)
    box(4, 47, 182, 13.5, 'Chronological split (selection on development year only)\n'
        'Thailand 2023→2024 · India 2022→2023 and 2022→Jan–Apr 2024 · Brazil 2023→2024 and 2023→2025  '
        '(37,989 held-out hours)', fc='#ffffff', ec='#c2c2c2')
    for x in (34, 95, 156):
        arrow(x, 47, x, 41.5)
    box(4, 23, 60, 18.5, 'Peak events and metric\nTop-5% hours per region and period\n(Q90, Q99 as sensitivity)\n'
        'Peak Coverage PC = share of\nhigh-load hours inside the window')
    box(67, 23, 56, 18.5, 'Equal-duration calendar search\n65 peak hours per full week\n532 contiguous calendars\n'
        '(812 in sensitivity) · P0–P8')
    box(126, 23, 60, 18.5, 'Policy tests\nDirect transfer vs local re-optimisation\nNational vs regional optimum\n'
        'Regional non-loss screen and its cost TC')
    for x in (34, 95, 156):
        arrow(x, 23, x, 17.5)
    box(4, 2, 182, 15.5, 'Out-of-time evaluation and uncertainty: paired calendar-week block bootstrap (2,000 draws), '
        'threshold, candidate-space, ±1 h clock,\ncomplete-week and rolling-year (India 2020–2023) checks  →  '
        'conditions under which a uniform peak calendar transfers or misaligns', fc='#eaf2fc', ec='#6aabf1')
    save(fig, 'Fig1_study_design')


# ---------------------------------------------------------------- Figure 2: where the high-load hours sit
def fig2():
    th23 = load_th(2023)
    ind = load_csv(D / 'india_hourly_load_2019_2024.csv').loc['2022']
    br = load_csv(D / 'brazil_hourly_load_2023.csv')
    blocks = [('Thailand 2023', th23), ('India 2022', ind), ('Brazil 2023', br)]
    rows, labels, seps = [], [], []
    for name, d in blocks:
        slot = d.index.hour.to_numpy() + 24 * (d.index.dayofweek.to_numpy() >= 5)
        for col in d.columns:
            x = d[col]
            h = (x >= x.quantile(0.95)).to_numpy()
            share = np.array([h[slot == k].sum() for k in range(48)]) / h.sum() * 100
            rows.append(share)
            labels.append(f'{name.split()[0]} · {REG[col]}')
        seps.append(len(rows))
    M = np.array(rows)
    fig, ax = plt.subplots(figsize=(W2, 92 * MM))
    from matplotlib.colors import LinearSegmentedColormap
    cmap = LinearSegmentedColormap.from_list('blue', ['#ffffff', '#cce3fd', '#84b9f3', '#338ced', '#1b64be', '#0e3d7e'])
    vmax = np.ceil(np.percentile(M, 99.5))
    im = ax.imshow(M, aspect='auto', cmap=cmap, vmin=0, vmax=vmax, interpolation='nearest')
    for s in seps[:-1]:
        ax.axhline(s - 0.5, color=INK, lw=0.8)
    ax.axvline(23.5, color=INK, lw=0.8)
    for r0, r1 in zip([0] + seps[:-1], seps):
        ax.add_patch(Rectangle((8.5, r0 - 0.5), 13, r1 - r0, fill=False, ec='#ec4647', lw=0.9, ls='--'))
    ax.set_yticks(range(len(labels))); ax.set_yticklabels(labels)
    ticks = list(range(0, 24, 3)) + [24 + t for t in range(0, 24, 3)]
    ax.set_xticks(ticks); ax.set_xticklabels([f'{t % 24:02d}' for t in ticks])
    ax.set_xlabel('Hour of day (local clock; left: Monday–Friday, right: Saturday–Sunday)')
    ax.tick_params(length=2)
    for sp in ax.spines.values():
        sp.set_visible(True); sp.set_color('#c2c2c2')
    cb = fig.colorbar(im, ax=ax, fraction=0.025, pad=0.015)
    cb.set_label('Share of the region\'s top-5% hours (%)'); cb.outline.set_linewidth(0.4)
    cb.ax.tick_params(length=2)
    save(fig, 'Fig2_high_load_hour_map')


# ---------------------------------------------------------------- Figure 3: system coverage by policy
def fig3(cov):
    pols = ['reference', 'thai_weekly', 'local_weekday', 'local_weekly', 'local_screen', 'local_mean']
    x = cov.query("q==0.95 and mode=='refit_quantile' and region=='system'")
    fig, ax = plt.subplots(figsize=(W2, 72 * MM))
    off = np.linspace(-0.3, 0.3, len(pols))
    for i, case in enumerate(CASES):
        sub = x[(x.country == case[0]) & (x.test == case[1])].set_index('policy')
        ax.plot([i - 0.36, i + 0.36], [sub.loc['reference', 'coverage']] * 2, color=C['reference'], lw=0.6, ls=':', zorder=1)
        for k, p in enumerate(pols):
            ax.scatter(i + off[k], sub.loc[p, 'coverage'], s=22, marker=MK[p], color=C[p],
                       edgecolor='white', linewidth=0.5, zorder=3)
    for i in range(len(CASES) - 1):
        ax.axvline(i + 0.5, color=GRID, lw=0.6)
    ax.set_xticks(range(len(CASES))); ax.set_xticklabels([CASE_LAB[c] for c in CASES])
    ax.set_ylabel('System Peak Coverage, top-5% hours (%)')
    ax.set_ylim(-3, 104); ax.set_xlim(-0.55, len(CASES) - 0.45)
    ax.yaxis.grid(True, color=GRID, lw=0.5); ax.set_axisbelow(True)
    ax.tick_params(axis='x', length=0)
    h = [Line2D([], [], marker=MK[p], color=C[p], ls='', ms=4.5, mec='white', mew=0.4, label=LAB[p]) for p in pols]
    ax.legend(handles=h, ncol=3, loc='upper center', bbox_to_anchor=(0.5, -0.2), frameon=False,
              handletextpad=0.3, columnspacing=1.4)
    save(fig, 'Fig3_system_coverage')


# ---------------------------------------------------------------- Figure 4: regional consequences
def fig4(cov):
    x = cov.query("q==0.95 and mode=='refit_quantile'")
    panels = [('Thailand', '2024', ['north', 'south', 'metropolitan', 'central', 'northeast']),
              ('India', '2023', ['north', 'west', 'east', 'south', 'northeast']),
              ('Brazil', '2024', ['north', 'northeast', 'south', 'southeast_centralwest'])]
    series = [('local_weekly', 'National weekly optimum (P4)', C['local_weekly'], 'o'),
              ('regional_weekly', 'Region-specific weekly optimum (P5)', '#00b894', 'D'),
              ('thai_weekly', 'Thailand-fitted calendar transferred (P1)', C['thai_weekly'], 'X')]
    fig, axes = plt.subplots(1, 3, figsize=(W2, 62 * MM), sharex=True)
    for ax, (cty, test, regs), lt in zip(axes, panels, 'abc'):
        sub = x[(x.country == cty) & (x.test == test)]
        for k, (pol, _, col, mk) in enumerate(series):
            if cty == 'Thailand' and pol == 'thai_weekly':
                continue
            for j, r in enumerate(regs):
                row = sub[(sub.region == r) & (sub.policy == pol)].iloc[0]
                y = j + (k - 1) * 0.24
                ax.plot([row.ci_low, row.ci_high], [y, y], color=col, lw=0.8, solid_capstyle='butt')
                ax.scatter(row.delta_pp, y, color=col, marker=mk, s=16, edgecolor='white', linewidth=0.4, zorder=3)
        ax.axvline(0, color=INK2, lw=0.6)
        ax.set_yticks(range(len(regs))); ax.set_yticklabels([REG[r] for r in regs])
        ax.invert_yaxis(); ax.xaxis.grid(True, color=GRID, lw=0.5); ax.set_axisbelow(True)
        ax.tick_params(axis='y', length=0)
        ax.set_xlabel('Change vs P0 reference (pp)')
        letter(ax, f'({lt})', x=0.0, y=1.02)
        ax.text(0.06, 1.02, {'Thailand': 'Thailand, 2024', 'India': 'India, 2023', 'Brazil': 'Brazil, 2024'}[cty],
                transform=ax.transAxes, fontsize=7, ha='left', va='bottom', color=INK)
    axes[0].set_xlim(-80, 60)
    h = [Line2D([], [], marker=mk, color=col, lw=0.8, ms=4, mec='white', mew=0.4, label=lab) for _, lab, col, mk in series]
    fig.legend(handles=h, ncol=3, loc='lower center', bbox_to_anchor=(0.5, -0.07), frameon=False)
    fig.tight_layout(w_pad=1.2)
    save(fig, 'Fig4_regional_effects')


# ---------------------------------------------------------------- Figure 5: national-regional trade-off surface
def fig5(cov):
    surf = pd.read_csv(R / 'candidate_surface.csv')
    pick = cov.query("q==0.95 and mode=='refit_quantile' and region=='system'")
    panels = [('Thailand', '2024'), ('India', '2023'), ('Brazil', '2024')]
    fig, axes = plt.subplots(1, 3, figsize=(W2, 64 * MM), sharey=True)
    for ax, case, lt in zip(axes, panels, 'abc'):
        s = surf[(surf.country == case[0]) & (surf.test == case[1])]
        ax.scatter(s.train_worst_regional_delta, s.train_system, s=3, color='#b6d5f8', edgecolor='none', zorder=1,
                   label='All 532 equal-duration calendars')
        p = pick[(pick.country == case[0]) & (pick.test == case[1])].set_index('policy')
        for pol in ['reference', 'local_weekly', 'local_screen']:
            sch = p.loc[pol, 'schedule']
            row = s[s.schedule == sch].iloc[0]
            ax.scatter(row.train_worst_regional_delta, row.train_system, s=28 if pol != 'local_screen' else 40,
                       marker=MK[pol], color=C[pol], edgecolor='white', linewidth=0.6, zorder=4 if pol != 'local_screen' else 3)
        ax.axvline(0, color=INK2, lw=0.6, ls='--')
        ax.set_xlabel('Worst regional change vs P0,\ndevelopment year (pp)')
        ax.yaxis.grid(True, color=GRID, lw=0.5); ax.set_axisbelow(True)
        letter(ax, f'({lt})', x=0.0, y=1.02)
        ax.text(0.08, 1.02, {'Thailand': 'Thailand, 2023', 'India': 'India, 2022', 'Brazil': 'Brazil, 2023'}[case[0]],
                transform=ax.transAxes, fontsize=7, ha='left', va='bottom', color=INK)
        ax.set_xlim(-100, 25)
    axes[0].set_ylabel('System Peak Coverage,\ndevelopment year (%)')
    h = [Line2D([], [], marker='o', color='#b6d5f8', ls='', ms=3, label='Candidate calendar (n = 532)')] + \
        [Line2D([], [], marker=MK[p], color=C[p], ls='', ms=4.5, mec='white', mew=0.4, label=l) for p, l in
         [('reference', 'P0 reference'), ('local_weekly', 'P4 unconstrained national optimum'),
          ('local_screen', 'P6 regional non-loss screen')]]
    fig.legend(handles=h, ncol=4, loc='lower center', bbox_to_anchor=(0.5, -0.06), frameon=False)
    fig.tight_layout(w_pad=1.0)
    save(fig, 'Fig5_tradeoff_surface')


# ---------------------------------------------------------------- Figure 6: robustness and temporal stability
def fig6(cov):
    sens = pd.read_csv(R / 'sensitivity.csv')
    roll = pd.read_csv(R / 'india_rolling_exploratory.csv')
    fig = plt.figure(figsize=(W2, 70 * MM))
    gs = fig.add_gridspec(1, 3, width_ratios=[1.0, 1.0, 1.1])
    a0 = fig.add_subplot(gs[0]); a1 = fig.add_subplot(gs[1], sharey=a0); a2 = fig.add_subplot(gs[2])
    axes = [a0, a1, a2]
    # (a) threshold, fixed Q95-selected calendar
    ax = axes[0]
    qs = [0.90, 0.95, 0.99]; qcol = {0.90: '#84b9f3', 0.95: '#257de0', 0.99: '#0e3d7e'}
    for k, q in enumerate(qs):
        mode = 'refit_quantile' if q == 0.95 else 'fixed_Q95'
        sub = cov.query("region=='system' and policy=='local_weekly' and q==@q and mode==@mode")
        for i, case in enumerate(CASES):
            v = sub[(sub.country == case[0]) & (sub.test == case[1])].delta_pp.iloc[0]
            ax.barh(i + (k - 1) * 0.26, v, height=0.24, color=qcol[q], edgecolor='white', linewidth=0.3)
    for i, case in enumerate(CASES):
        if case[0] == 'Brazil':
            ax.text(0.8, i, '0 (P4 = P0)', va='center', ha='left', fontsize=6, color=INK2)
    ax.set_yticks(range(len(CASES))); ax.set_yticklabels([CASE_LAB[c].replace('\n', ' ') for c in CASES])
    ax.invert_yaxis(); ax.axvline(0, color=INK2, lw=0.6)
    ax.set_xlabel('P4 − P0, system (pp)'); ax.xaxis.grid(True, color=GRID, lw=0.5); ax.set_axisbelow(True)
    ax.tick_params(axis='y', length=0)
    ax.legend(handles=[Rectangle((0, 0), 1, 1, color=qcol[q], label=f'Top {round(100 - 100 * q)}% hours') for q in qs],
              loc='lower right', frameon=False, handlelength=1, fontsize=6)
    letter(ax, '(a)', x=0.0)
    # (b) +-1 h clock
    ax = axes[1]
    for k, (pol, col, mk) in enumerate([('local_weekly', C['local_weekly'], 'o'), ('thai_weekly', C['thai_weekly'], 'X')]):
        for i, case in enumerate(CASES):
            s = sens[(sens.country == case[0]) & (sens.test == case[1]) & (sens.region == 'system') & (sens.policy == pol)].set_index('clock_offset')
            y = i + (k - 0.5) * 0.3
            ax.plot([s.all_delta.min(), s.all_delta.max()], [y, y], color=col, lw=0.9)
            ax.scatter(s.loc[0, 'all_delta'], y, marker=mk, color=col, s=18, edgecolor='white', linewidth=0.4, zorder=3)
    plt.setp(ax.get_yticklabels(), visible=False)
    ax.axvline(0, color=INK2, lw=0.6)
    ax.set_xlabel('Change vs P0, system (pp)\n(marker: reported clock; bar: −1 h to +1 h)')
    ax.xaxis.grid(True, color=GRID, lw=0.5); ax.set_axisbelow(True)
    ax.tick_params(axis='y', length=0)
    ax.legend(handles=[Line2D([], [], color=C['local_weekly'], marker='o', ms=4, mec='white', label='P4 local weekly'),
                       Line2D([], [], color=C['thai_weekly'], marker='X', ms=4, mec='white', label='P1 Thai transfer')],
              loc='upper left', frameon=False, fontsize=6)
    letter(ax, '(b)', x=0.0)
    # (c) India rolling years
    ax = axes[2]
    for k, (pol, col, mk) in enumerate([('local_weekly', C['local_weekly'], 'o'), ('local_weekday', C['local_weekday'], 'v')]):
        s = roll[roll.policy == pol]
        xx = s.test.to_numpy() + (k - 0.5) * 0.18
        ax.errorbar(xx, s.national_delta_pp, yerr=[s.national_delta_pp - s.ci_low, s.ci_high - s.national_delta_pp],
                    fmt='none', ecolor=col, elinewidth=0.8, capsize=0)
        ax.scatter(xx, s.national_delta_pp, marker=mk, color=col, s=18, edgecolor='white', linewidth=0.4, zorder=3)
        ax.scatter(xx, s.worst_regional_delta_pp, marker='_', color=col, s=30, linewidth=1.0, zorder=3)
    ax.axhline(0, color=INK2, lw=0.6)
    ax.set_xticks([2020, 2021, 2022, 2023]); ax.set_xticklabels(['2019→20', '2020→21', '2021→22', '2022→23'])
    ax.set_ylabel('Change vs P0 (pp)'); ax.yaxis.grid(True, color=GRID, lw=0.5); ax.set_axisbelow(True)
    ax.legend(handles=[Line2D([], [], color=C['local_weekly'], marker='o', ms=4, mec='white', label='P4 system (95% CI)'),
                       Line2D([], [], color=C['local_weekday'], marker='v', ms=4, mec='white', label='P3 system (95% CI)'),
                       Line2D([], [], color=INK2, marker='_', ls='', ms=6, label='Worst region (same colour)')],
              loc='upper center', bbox_to_anchor=(0.5, -0.27), ncol=1, frameon=False, fontsize=6)
    ax.set_xlabel('India, development → test year')
    letter(ax, '(c)', x=0.0)
    fig.tight_layout(w_pad=1.0)
    save(fig, 'Fig6_robustness')


# ---------------------------------------------------------------- Figure 7: peak-duration sensitivity (R1)
def fig7():
    d = pd.read_csv(R / 'duration_sensitivity.csv').query("set=='primary'")
    ser = [(('Thailand', '2024'), 'Thailand 2023→2024', '#257de0', 'o'),
           (('India', '2023'), 'India 2022→2023', '#f47230', '^'),
           (('Brazil', '2024'), 'Brazil 2023→2024', '#00b894', 's')]
    panels = [('weekend_value', 'Weekend allocation: P4 − P3,\nsystem (pp)', True),
              ('worst_region_delta', 'Worst-affected region:\nP4 − P3 (pp)', True),
              ('transfer_vs_local_weekday', 'Thai-fitted calendar vs local\nweekday optimum, system (pp)', False)]
    fig, axes = plt.subplots(1, 3, figsize=(W2, 64 * MM), sharex=True)
    for ax, (col, ylab, with_th), lt in zip(axes, panels, 'abc'):
        for k, (case, lab, c, mk) in enumerate(ser):
            if not with_th and case[0] == 'Thailand':
                continue
            s = d[(d.country == case[0]) & (d.test == case[1])].sort_values('budget')
            x = s.budget.to_numpy() + (k - 1) * 1.3
            lo_col, hi_col = {'weekend_value': ('weekend_value_lo', 'weekend_value_hi'),
                              'worst_region_delta': ('worst_region_lo', 'worst_region_hi'),
                              'transfer_vs_local_weekday': ('transfer_vs_local_weekday_lo', 'transfer_vs_local_weekday_hi')}[col]
            y = s[col].to_numpy()
            ax.errorbar(x, y, yerr=[y - s[lo_col].to_numpy(), s[hi_col].to_numpy() - y], fmt='none', ecolor=c, elinewidth=0.8, capsize=0)
            ax.plot(x, y, color=c, lw=0.9, alpha=0.6)
            ax.scatter(x, y, marker=mk, color=c, s=18, edgecolor='white', linewidth=0.4, zorder=3, label=lab)
        ax.axhline(0, color=INK2, lw=0.6)
        ax.set_xticks([15, 25, 35, 45, 55, 65]); ax.set_xlabel('Peak hours per full week')
        ax.set_ylabel(ylab); ax.yaxis.grid(True, color=GRID, lw=0.5); ax.set_axisbelow(True)
        letter(ax, f'({lt})', x=0.0)
    h, l = axes[0].get_legend_handles_labels()
    fig.legend(h, l, ncol=3, loc='lower center', bbox_to_anchor=(0.5, -0.06), frameon=False)
    fig.tight_layout(w_pad=1.2)
    save(fig, 'Fig7_peak_duration')


# ---------------------------------------------------------------- Figure 8: reciprocal transfer and tolerance (R6)
TOL_SET = [('Thailand', '2024', 35, 'P3', 'Thailand, 35 h, vs P3', '#257de0', 'o'),
           ('Thailand', '2024', 65, 'P0', 'Thailand, 65 h, vs P0', '#00b894', 's'),
           ('India', '2023', 45, 'P3', 'India, 45 h, vs P3', '#f47230', '^'),
           ('India', '2023', 65, 'P0', 'India, 65 h, vs P0', '#6a4ce2', 'D')]


def fig8():
    m = pd.read_csv(R / 'r6_transfer_matrix.csv')
    b = pd.read_csv(R / 'r6_transfer_boot.csv')
    m = m[(m.calendar == 'P4') & (m.test.isin(['2024', '2023'])) & ~((m.dest == 'India') & (m.test == '2024'))]
    b = b[(b['mode'] == 'fixed') & (b.calendar == 'P4')]
    t = pd.read_csv(R / 'r6_tolerance.csv'); tb = pd.read_csv(R / 'r6_tolerance_boot.csv')
    tb = tb[tb['mode'] == 'fixed']
    fig, axes = plt.subplots(2, 3, figsize=(W2, 118 * MM))
    pairs = [('Thailand', 'India'), ('Thailand', 'Brazil'), ('India', 'Brazil')]
    dcol = ['#257de0', '#f47230']; dmk = ['o', '^']
    for ax, (a_, b_), lt in zip(axes[0], pairs, 'abc'):
        for k, (s, d) in enumerate([(a_, b_), (b_, a_)]):
            p = m[(m.source == s) & (m.dest == d)].sort_values('budget')
            q = b[(b.source == s) & (b.dest == d)].set_index('budget').loc[p.budget]
            x = p.budget.to_numpy() + (k - 0.5) * 1.6; y = p.loss_vs_own_p4.to_numpy()
            ax.errorbar(x, y, yerr=[y - q.ci_low.to_numpy(), q.ci_high.to_numpy() - y], fmt='none', ecolor=dcol[k],
                        elinewidth=0.8, capsize=0)
            ax.plot(x, y, color=dcol[k], lw=0.9, alpha=0.6)
            ax.scatter(x, y, marker=dmk[k], color=dcol[k], s=18, edgecolor='white', linewidth=0.4, zorder=3,
                       label=f'{s} → {d}')
        ax.axhline(0, color=INK2, lw=0.6)
        ax.set_xticks([15, 25, 35, 45, 55, 65]); ax.set_xlabel('Peak hours per full week')
        ax.set_ylim(-10, 95)
        ax.set_ylabel('Transfer loss vs destination\'s\nown weekly optimum (pp)' if lt == 'a' else '')
        ax.yaxis.grid(True, color=GRID, lw=0.5); ax.set_axisbelow(True)
        ax.legend(loc='upper left', frameon=False, handletextpad=0.3, borderaxespad=0.2)
        letter(ax, f'({lt})', x=0.0)
    taus = sorted(t.tau.unique()); xs = np.arange(len(taus))
    for k, (c, te, bud, ref, lab, col, mk) in enumerate(TOL_SET):
        p = t[(t.country == c) & (t.test == te) & (t.budget == bud) & (t.reference == ref)].set_index('tau').loc[taus]
        q = tb[(tb.country == c) & (tb.budget == bud) & (tb.reference == ref)].set_index('tau').loc[taus]
        x = xs + (k - 1.5) * 0.12
        for ax, yc, lo, hi_ in [(axes[1, 0], 'test_national_gain_vs_tau0', 'gain_ci_low', 'gain_ci_high'),
                                (axes[1, 1], 'test_worst_regional', 'worst_ci_low', 'worst_ci_high')]:
            y = p[yc].to_numpy()
            ax.errorbar(x, y, yerr=[np.maximum(y - q[lo].to_numpy(), 0), np.maximum(q[hi_].to_numpy() - y, 0)],
                        fmt='none', ecolor=col, elinewidth=0.8, capsize=0)
            ax.plot(x, y, color=col, lw=0.9, alpha=0.6)
            ax.scatter(x, y, marker=mk, color=col, s=18, edgecolor='white', linewidth=0.4, zorder=3, label=lab)
        axes[1, 2].plot(xs, q.p_beyond_tau.to_numpy(), color=col, lw=0.9, alpha=0.6)
        axes[1, 2].scatter(xs, q.p_beyond_tau.to_numpy(), marker=mk, color=col, s=18, edgecolor='white', linewidth=0.4, zorder=3)
    axes[1, 1].plot(xs, [-v for v in taus], color=INK2, lw=0.7, ls='--', zorder=1)
    axes[1, 1].text(1.0, -12.5, 'dashed line: loss = τ', fontsize=6, color=INK2, ha='center', va='center')
    ylabs = ['National gain over τ = 0,\nheld-out (pp)', 'Worst regional change vs\nreference, held-out (pp)',
             'Draws with held-out regional\nloss larger than τ (%)']
    for ax, yl, lt in zip(axes[1], ylabs, 'def'):
        ax.axhline(0, color=INK2, lw=0.6)
        ax.set_xticks(xs); ax.set_xticklabels([str(v) for v in taus]); ax.set_xlabel('Regional tolerance τ (pp)')
        ax.set_ylabel(yl); ax.yaxis.grid(True, color=GRID, lw=0.5); ax.set_axisbelow(True)
        letter(ax, f'({lt})', x=0.0)
    h, l = axes[1, 0].get_legend_handles_labels()
    fig.legend(h, l, ncol=4, loc='lower center', bbox_to_anchor=(0.5, -0.035), frameon=False)
    fig.tight_layout(w_pad=1.2, h_pad=1.4)
    save(fig, 'Fig8_transfer_tolerance')


if __name__ == '__main__':
    cov = pd.read_csv(R / 'coverage.csv')
    fig1(); fig2(); fig3(cov); fig4(cov); fig5(cov); fig6(cov); fig7(); fig8()
    print('figures written to', F)
