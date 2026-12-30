"""The share of the CDCAC instances that Rules 1 and 2 settle, by size. Usage: python make_figure.py [--out FOLDER]"""

from __future__ import annotations

from collections import defaultdict

import numpy as np
from make_table import cvc5, maple

from scpr import plots, reduce_instance
from scpr.experiment import out_folder

BINS = [(1, 2), (3, 3), (4, 4), (5, 6), (7, 10), (11, 20), (21, 40), (41, 83)]
SETS = {"Maple set": (maple, plots.ORANGE, "s", "--", -.07), "cvc5 set": (cvc5, plots.BLUE, "o", "-", .07)}


def shares(source) -> list[tuple[int, float, float, float] | None]:
    """For each size: instances, per cent settled, and a 95% interval that draws whole files with replacement."""
    found = [defaultdict(list) for _ in BINS]
    for file, inst, _ in source():
        i = next(i for i, (low, high) in enumerate(BINS) if low <= len(inst.pairs) <= high)
        found[i][file].append(not reduce_instance(inst).residual.universe)
    out = []
    for files in found:
        groups = [100 * np.array(v, float) for v in files.values()]
        out.append((sum(map(len, groups)), np.concatenate(groups).mean(), *plots.bootstrap(groups, np.mean, 2000)) if groups else None)
    return out


def draw():
    plots.style()
    fig, ax = plots.plt.subplots(figsize=(6.14, 3.1), layout="constrained")
    for row, (label, (source, colour, marker, dash, shift)) in enumerate(SETS.items()):
        points = [(i, p) for i, p in enumerate(shares(source)) if p]
        x = np.array([i for i, _ in points])
        _, y, low, high = map(np.array, zip(*(p for _, p in points)))
        ax.errorbar(x + shift, y, yerr=[y - low, high - y], color=colour, marker=marker, ls=dash, ms=5, lw=1.4, elinewidth=1, capsize=2, label=label)
        ax.text(-.75, -.27 - .085 * row, f"{label}, n", transform=ax.get_xaxis_transform(), ha="right", va="center", fontsize=7)
        counts = {i: p[0] for i, p in points}
        for i in range(len(BINS)):
            ax.text(i, -.27 - .085 * row, f"{counts[i]:,}" if i in counts else "–", transform=ax.get_xaxis_transform(), ha="center", va="center", fontsize=7)
    ax.set(xlim=(-.5, 7.5), ylim=(-3, 105), ylabel="Settled by Rules 1 and 2 (%)")
    ax.set_xlabel("Pairs in the instance", labelpad=2)
    ax.set_xticks(range(len(BINS)), [str(a) if a == b else f"{a}–{b}" for a, b in BINS])
    ax.set_yticks(range(0, 101, 20))
    ax.legend(loc="lower left")
    return fig


if __name__ == "__main__":
    folder = out_folder(__file__)
    plots.save(draw(), folder / "figure.pdf")
    print("wrote", folder / "figure.pdf")
