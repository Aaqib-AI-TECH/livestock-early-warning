"""
Plot the surveillance series for each region with the EWMA early-warning
alarms marked, and the injected outbreak peaks shown for reference.
Saves a single figure to outputs/early_warning.png.
"""
import os
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from detect import detect_ewma

HERE = os.path.dirname(__file__)
OUT = os.path.abspath(os.path.join(HERE, "..", "outputs"))


def run():
    df = pd.read_csv(os.path.join(OUT, "surveillance.csv"))
    truth = pd.read_csv(os.path.join(OUT, "ground_truth.csv"))
    regions = sorted(df["region"].unique())

    fig, axes = plt.subplots(len(regions), 1, figsize=(11, 2.0 * len(regions)),
                             sharex=True)
    if len(regions) == 1:
        axes = [axes]

    for ax, region in zip(axes, regions):
        g = df[df["region"] == region].sort_values("week")
        weeks = g["week"].to_numpy()
        x = g["count"].to_numpy()
        alarms = detect_ewma(x)

        ax.plot(weeks, x, color="#3b6ea5", lw=1.2, label="weekly count")
        ax.scatter(weeks[alarms], x[alarms], color="#d1495b", s=28, zorder=5,
                   label="early-warning alarm")
        for _, ob in truth[truth["region"] == region].iterrows():
            ax.axvline(ob["peak_week"], color="#999999", ls="--", lw=0.9)
        ax.set_ylabel(region, fontsize=9)
        ax.margins(x=0.01)

    axes[0].legend(loc="upper right", fontsize=8, framealpha=0.9)
    axes[-1].set_xlabel("week")
    fig.suptitle("Livestock surveillance: early-warning alarms (EWMA) vs injected outbreaks (dashed)",
                 fontsize=11)
    fig.tight_layout(rect=[0, 0, 1, 0.98])
    path = os.path.join(OUT, "early_warning.png")
    fig.savefig(path, dpi=130)
    print(f"Figure written to {path}")


if __name__ == "__main__":
    run()
