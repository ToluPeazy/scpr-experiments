"""How much each rule saves on top of solver presolve, instance by instance. Usage: python make_figure.py [--out FOLDER]"""

from __future__ import annotations

import csv
import math

import numpy as np
from matplotlib.ticker import FixedLocator, NullLocator

from scpr import plots
from scpr.experiment import out_folder

RESULTS = out_folder(__file__)
SETTINGS = [(120, .15), (120, .35), (120, .55), (140, .25), (150, .35), (150, .55)]
RULES = {"rule1": ("Rule 1, then presolve", plots.GREY, "o", "white", -.2), "rule2": ("Rule 2, then presolve", plots.BLUE, "s", plots.BLUE, .2)}


def speedups() -> dict[tuple[str, int, float], np.ndarray]:
    """Log of the time under presolve alone over the time with the rule: one value for each instance, averaged over three seeds."""
    rows = [r for r in csv.DictReader(open(RESULTS / "runs.csv")) if r["model"] == "binary_u"]
    seconds = {(int(r["nU"]), float(r["d"]), r["rep"], r["seed"], r["cond"]): float(r["total_s"]) for r in rows}
    out = {}
    for rule in RULES:
        for u, d in SETTINGS:
            reps = sorted({k[2] for k in seconds if k[:2] == (u, d)})
            seeds = sorted({k[3] for k in seconds if k[:2] == (u, d)})
            out[rule, u, d] = np.array([np.mean([math.log(seconds[u, d, i, s, "presolve"] / seconds[u, d, i, s, rule]) for s in seeds])
                                        for i in reps])
    return out


def draw():
    plots.style()
    values = speedups()
    fig, ax = plots.plt.subplots(figsize=(6.14, 2.9), layout="constrained")
    ax.axhline(1, color="black", lw=.8, zorder=0)
    ax.set_yscale("log")
    for rule, (label, colour, marker, fill, shift) in RULES.items():
        for x, (u, d) in enumerate(SETTINGS):
            v = np.sort(values[rule, u, d])
            ax.plot(x + shift - .06 + plots.spread(len(v), .1), np.exp(v), marker, ms=3.4, mfc=fill, mec=colour, mew=.7, ls="none",
                    label=label if x == 0 else None)
            low, high = plots.bootstrap([np.array([i]) for i in v], np.mean)
            ax.errorbar(x + shift + .13, math.exp(v.mean()), yerr=[[math.exp(v.mean()) - math.exp(low)], [math.exp(high) - math.exp(v.mean())]],
                        fmt="_", color="black", ms=7, mew=1.6, lw=1, capsize=2)
    ax.set(xlim=(-.55, 5.55), ylim=(.68, 34), ylabel="Speed-up over presolve alone\n(1 = no change)")
    ax.yaxis.set_major_locator(FixedLocator([1, 2, 5, 10, 20]))
    ax.yaxis.set_minor_locator(NullLocator())
    ax.set_yticklabels(["1", "2", "5", "10", "20"])
    ax.set_xticks(range(6), [f"|U| = {u}\nd = {d}" for u, d in SETTINGS])
    ax.legend(loc="upper left", handletextpad=.3, borderaxespad=.2)
    return fig


if __name__ == "__main__":
    plots.save(draw(), RESULTS / "figure.pdf")
    print("wrote", RESULTS / "figure.pdf")
