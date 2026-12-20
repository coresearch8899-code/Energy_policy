"""Runs the full analysis in order. Usage: python run_all.py"""
import subprocess, sys, time
from pathlib import Path

S = Path(__file__).resolve().parent / 'scripts'
R = Path(__file__).resolve().parent / 'results'
STEPS = [('run.py', 'run.log'), ('secondary.py', 'secondary.log'), ('duration_inference.py', 'duration_inference.log'),
         ('r2_analyses.py', 'r2_analyses.log'), ('r3_seed_check.py', None), ('r4_india_check.py', None),
         ('r6_novelty.py', 'r6_novelty.log'), ('make_figures.py', None)]
for script, log in STEPS:
    t = time.time()
    out = subprocess.run([sys.executable, str(S / script)], cwd=S, capture_output=True, text=True)
    if out.returncode:
        sys.exit(f'{script} failed:\n{out.stderr}')
    if log:
        (R / log).write_text(out.stdout, encoding='utf-8')
    print(f'{script}: ok ({time.time() - t:.0f} s)')
