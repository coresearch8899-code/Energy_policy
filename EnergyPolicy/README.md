# Peak-calendar coverage analysis: Thailand, India and Brazil

Code, analysis-ready data and results for the article
"When do uniform peak-period calendars misalign with electricity demand? Evidence on policy transferability
and regional trade-offs from Thailand, India and Brazil" (submitted to *Energy Policy*).

## Contents
| Folder / file | Content |
|---|---|
| data/ | Hourly demand used in the analysis (see DATA_PROVENANCE.md; all CC BY 4.0) |
| scripts/ | Analysis scripts (Python) |
| results/ | Result tables (CSV) and logs as produced for the article |
| figures/ | Figures 1–7 (PNG and TIFF, 1000 dpi) |
| run_all.py | Runs every script in order |
| requirements.txt | Package versions used |

## Reproduce
```
python -m venv .venv
.venv\Scripts\activate        (Linux/macOS: source .venv/bin/activate)
pip install -r requirements.txt
python run_all.py
```
Runtime is about 25 minutes on a laptop; r2_analyses.py (10,000 selection-aware draws per case) and
r3_seed_check.py take most of it. Outputs are written to results/ and figures/, overwriting the archived copies.

## Scripts
| Script | Produces | Random seed |
|---|---|---|
| run.py | calendar selection, out-of-time evaluation, conditional block bootstrap (Tables 2–5, 7) | 42 |
| secondary.py | decomposition, extended candidate set, rolling-year evaluation for India (Table 6) | 42 |
| duration_inference.py | peak-duration sensitivity 15–65 h, block-length sensitivity (Fig. 7, Tables S3, S5, S6) | 42 |
| r2_analyses.py | selection-aware bootstrap, fixed and re-estimated thresholds; ex-post non-loss check (Tables 7, S4, S7, S8) | 2026 |
| r3_seed_check.py | seed check for Brazil 2023→2024 at 65 h (note to Table S4) | 7, 11, 2027 |
| r4_india_check.py | monthly maxima of the Indian national series (Table S1, continued) | – |
| make_figures.py | Figures 1–7 | – |

Preprocessing: Thai regional demand is summed to a system total; Indian and Brazilian files are the published
series with standardised column names (no values altered, no interpolation). Timestamps are the published local
clocks (hour-beginning assumed; see the article, Section 2.3). run.py checks the Thai input files against the MD5
checksums of the Zenodo record.

## Verification
On 18 December 2026 the zip was unpacked into an empty folder, results/ was emptied, and run_all.py was run in a
new virtual environment created from requirements.txt (Python 3.13, Windows 11; 22.5 min). All 19 regenerated
CSV files were identical to the archived results (relative and absolute tolerance 1e-9); the logs differed only
in run times and a byte-order mark.

## Licence
Code: [[licence to be chosen by the authors, e.g. MIT]]. Data: CC BY 4.0, as licensed by the original publishers;
cite the original sources listed in DATA_PROVENANCE.md.
