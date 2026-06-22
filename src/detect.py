"""
Early-warning detection on surveillance time series.

Two transparent, well-established surveillance methods are implemented,
both run prospectively (each week uses only data available up to that
week, never the future):

  1. EWMA control chart - an exponentially weighted moving average with
     control limits estimated from a trailing baseline window. Good at
     catching sudden spikes early while smoothing routine noise.

  2. CUSUM - a cumulative-sum detector that accumulates small excesses
     above the expected baseline. Good at catching slow, creeping
     increases that a simple threshold would miss until too late.

Both are compared against a naive fixed-threshold baseline. Every method
is evaluated against the injected ground-truth outbreaks on three
measures that matter for surveillance: detection rate (did we catch it),
mean lead time in weeks (how early, relative to the outbreak peak), and
false-alarm rate (how often we cried wolf).
"""
import os
import numpy as np
import pandas as pd

HERE = os.path.dirname(__file__)
OUT = os.path.abspath(os.path.join(HERE, "..", "outputs"))

BASELINE_WIN = 12     # trailing weeks used to estimate expected level
WARMUP = BASELINE_WIN + 2


def _trailing_stats(x, i, win):
    lo = max(0, i - win)
    hist = x[lo:i]
    if len(hist) < 4:
        return None, None
    return float(np.mean(hist)), float(np.std(hist) + 1e-6)


def detect_naive(x, k=3.0):
    """Fixed-threshold baseline: flag if count exceeds global mean + k*std."""
    mu, sd = np.mean(x), np.std(x) + 1e-6
    return x > mu + k * sd


def detect_ewma(x, lam=0.3, k=3.0):
    """Prospective EWMA control chart against a trailing baseline."""
    alarms = np.zeros(len(x), dtype=bool)
    z = x[0]
    for i in range(len(x)):
        z = lam * x[i] + (1 - lam) * z
        if i < WARMUP:
            continue
        mu, sd = _trailing_stats(x, i, BASELINE_WIN)
        if mu is None:
            continue
        sigma_z = sd * np.sqrt(lam / (2 - lam))
        if z > mu + k * sigma_z:
            alarms[i] = True
    return alarms


def detect_cusum(x, k_slack=0.5, h=5.0):
    """Prospective one-sided CUSUM for creeping increases."""
    alarms = np.zeros(len(x), dtype=bool)
    s = 0.0
    for i in range(len(x)):
        if i < WARMUP:
            continue
        mu, sd = _trailing_stats(x, i, BASELINE_WIN)
        if mu is None:
            continue
        std_excess = (x[i] - mu) / sd - k_slack
        s = max(0.0, s + std_excess)
        if s > h:
            alarms[i] = True
            s = 0.0  # reset after signalling
    return alarms


def evaluate(truth_region, alarms, weeks, win_before=8, win_after=3):
    """Match alarms to ground-truth outbreaks for one region.

    An outbreak counts as detected if any alarm falls between win_before
    weeks ahead of its peak and win_after weeks after. Lead time is the
    weeks between the first such alarm and the peak (positive = early).
    Alarms outside any outbreak window are false alarms.
    """
    detected, lead_times = 0, []
    covered = np.zeros(len(weeks), dtype=bool)
    for _, ob in truth_region.iterrows():
        peak = ob["peak_week"]
        lo, hi = peak - win_before, peak + win_after
        idx = [i for i, w in enumerate(weeks) if lo <= w <= hi]
        for i in idx:
            covered[i] = True
        fired = [weeks[i] for i in idx if alarms[i]]
        if fired:
            detected += 1
            lead_times.append(peak - min(fired))
    false_alarms = int(np.sum(alarms & ~covered))
    return detected, lead_times, false_alarms


def run():
    df = pd.read_csv(os.path.join(OUT, "surveillance.csv"))
    truth = pd.read_csv(os.path.join(OUT, "ground_truth.csv"))

    methods = {"Naive threshold": detect_naive,
               "EWMA control chart": detect_ewma,
               "CUSUM": detect_cusum}

    summary = []
    per_method_alarms = {}
    for name, fn in methods.items():
        tot_det, tot_out, leads, tot_fa, tot_points = 0, 0, [], 0, 0
        alarms_by_region = {}
        for region, g in df.groupby("region"):
            g = g.sort_values("week")
            x = g["count"].to_numpy()
            weeks = g["week"].to_numpy()
            alarms = fn(x)
            alarms_by_region[region] = (weeks, x, alarms)
            tr = truth[truth["region"] == region]
            det, lt, fa = evaluate(tr, alarms, weeks)
            tot_det += det
            tot_out += len(tr)
            leads += lt
            tot_fa += fa
            tot_points += len(x)
        per_method_alarms[name] = alarms_by_region
        summary.append({
            "method": name,
            "outbreaks": tot_out,
            "detected": tot_det,
            "detection_rate": round(tot_det / tot_out, 2) if tot_out else 0.0,
            "mean_lead_weeks": round(float(np.mean(leads)), 1) if leads else 0.0,
            "false_alarms": tot_fa,
            "false_alarm_rate_pct": round(100 * tot_fa / tot_points, 1),
        })

    sdf = pd.DataFrame(summary)
    sdf.to_csv(os.path.join(OUT, "detection_results.csv"), index=False)
    print("\nEARLY-WARNING DETECTION RESULTS")
    print("=" * 70)
    print(sdf.to_string(index=False))
    print("\nLead time is weeks before the outbreak peak (higher = earlier warning).")
    return per_method_alarms


if __name__ == "__main__":
    run()
