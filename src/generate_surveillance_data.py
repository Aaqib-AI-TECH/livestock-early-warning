"""
Generate synthetic livestock health-surveillance time series.

Produces weekly case counts of a health indicator across several regions
over three years. Each region has a seasonal baseline plus random noise,
and a small number of injected outbreaks of two kinds:

  - acute  : a sharp spike (sudden emerging threat)
  - creeping: a slow upward ramp (gradually emerging threat)

The injected outbreaks are recorded as ground truth so the detector can
be evaluated honestly (detection rate, lead time, false alarms).

To use REAL data instead, replace this generator with weekly surveillance
counts from sources such as WOAH/WAHIS, DAERA or APHA, keeping the same
columns: region, week, count.
"""
import os
import numpy as np
import pandas as pd

rng = np.random.default_rng(7)

HERE = os.path.dirname(__file__)
OUT = os.path.abspath(os.path.join(HERE, "..", "outputs"))
os.makedirs(OUT, exist_ok=True)

REGIONS = ["Antrim", "Down", "Armagh", "Tyrone", "Fermanagh", "Derry"]
WEEKS = 156  # 3 years

records = []
truth = []  # ground-truth outbreaks

for region in REGIONS:
    base_level = rng.uniform(8, 16)           # endemic baseline level
    season_amp = rng.uniform(3, 7)            # seasonal swing
    phase = rng.uniform(0, 2 * np.pi)
    t = np.arange(WEEKS)
    seasonal = base_level + season_amp * np.sin(2 * np.pi * t / 52 + phase)
    counts = rng.poisson(np.clip(seasonal, 1, None)).astype(float)

    # inject 0-2 outbreaks per region at random weeks (after a burn-in)
    n_out = rng.integers(0, 3)
    used = []
    for _ in range(n_out):
        start = int(rng.integers(30, WEEKS - 20))
        if any(abs(start - u) < 25 for u in used):
            continue
        used.append(start)
        kind = rng.choice(["acute", "creeping"])
        if kind == "acute":
            peak = start + 2
            height = rng.uniform(25, 45)
            for w in range(start, min(start + 5, WEEKS)):
                shape = np.exp(-0.6 * abs(w - peak))
                counts[w] += height * shape
        else:  # creeping
            length = int(rng.integers(10, 16))
            peak = start + length
            height = rng.uniform(18, 30)
            for i, w in enumerate(range(start, min(start + length + 1, WEEKS))):
                counts[w] += height * (i / length)
        truth.append({"region": region, "kind": kind,
                      "start_week": start, "peak_week": min(peak, WEEKS - 1)})

    for w in range(WEEKS):
        records.append({"region": region, "week": w, "count": float(round(counts[w]))})

df = pd.DataFrame(records)
truth_df = pd.DataFrame(truth).sort_values(["region", "start_week"])

df.to_csv(os.path.join(OUT, "surveillance.csv"), index=False)
truth_df.to_csv(os.path.join(OUT, "ground_truth.csv"), index=False)

print(f"Generated surveillance series: {len(REGIONS)} regions x {WEEKS} weeks")
print(f"Injected outbreaks (ground truth): {len(truth_df)}")
print(truth_df.to_string(index=False))
