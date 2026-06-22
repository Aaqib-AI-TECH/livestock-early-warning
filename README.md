# Livestock Early-Warning Surveillance

Detecting emerging health threats in livestock surveillance time series, early.

## Problem

Effective surveillance is not just about counting cases, it is about
noticing when something is starting to go wrong **before** it peaks. A
naive fixed threshold only fires once numbers are already high, by which
point an outbreak may be well underway. This project builds and evaluates
prospective early-warning detectors that flag both sudden spikes and slow,
creeping increases as early as possible, while keeping false alarms in
check.

This is the core idea behind surveillance-and-early-warning systems for
emerging livestock threats.

## Data

`src/generate_surveillance_data.py` produces weekly case counts across six
regions over three years, with a seasonal baseline plus noise, and a small
number of **injected outbreaks of two kinds**:

- **acute**: a sharp spike (sudden emerging threat)
- **creeping**: a slow upward ramp (gradually emerging threat)

The injected outbreaks are saved as ground truth (`outputs/ground_truth.csv`)
so detection can be measured honestly rather than judged by eye.

To use **real data**, replace the generator with weekly surveillance counts
from sources such as WOAH/WAHIS, DAERA or APHA, keeping the columns
`region, week, count`. The detection and evaluation code runs unchanged.

## Approach

Two transparent, well-established surveillance methods are implemented in
`src/detect.py`, both run **prospectively** (each week uses only data up to
that week, never the future):

1. **EWMA control chart** — an exponentially weighted moving average with
   control limits from a trailing baseline window. Catches sudden spikes
   early while smoothing routine noise.
2. **CUSUM** — a cumulative-sum detector that accumulates small excesses
   above the expected level. Catches slow, creeping increases that a fixed
   threshold misses until too late.

Both are compared against a **naive fixed-threshold baseline**, and all
three are scored against the ground-truth outbreaks on the measures that
matter for surveillance.

## Results

A representative run (`python run.py`):

| method | detection rate | mean lead (weeks) | false-alarm rate |
|---|---|---|---|
| Naive threshold | 0.60 | 1.7 | 0.1% |
| EWMA control chart | 1.00 | 6.0 | 1.8% |
| CUSUM | 1.00 | 6.4 | 2.7% |

The control-chart and CUSUM detectors caught every injected outbreak and
warned around **six weeks before the peak**, against under two weeks for the
naive threshold which also missed two outbreaks entirely. The cost is a
higher false-alarm rate, which is the central, honest trade-off in early
warning: earlier detection means tolerating more alerts. Figures
regenerate each run, so exact numbers vary slightly.

The output figure `outputs/early_warning.png` shows each region's series
with alarms marked and injected outbreak peaks dashed, so the lead time is
visible directly.

![early warning example](outputs/early_warning.png)

## Run it

```bash
pip install -r requirements.txt
python run.py
```

Outputs in `outputs/`: `surveillance.csv`, `ground_truth.csv`,
`detection_results.csv`, and `early_warning.png`.

## Project structure

```
livestock-early-warning/
├── run.py                            # generate -> detect -> evaluate -> plot
├── requirements.txt
├── src/
│   ├── generate_surveillance_data.py # series + injected outbreaks (ground truth)
│   ├── detect.py                     # EWMA, CUSUM, naive + evaluation
│   └── plot.py                       # alarm visualisation
└── outputs/                          # data, results, figure
```

## Notes

The sample data is synthetic so the repository is self-contained, and the
injected outbreaks give an objective ground truth for evaluation. The
transferable part is the prospective detection and evaluation methodology,
which applies directly to real livestock surveillance feeds.
