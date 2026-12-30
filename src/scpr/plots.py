"""Settings and small helpers shared by the figure scripts. Needs matplotlib."""

from __future__ import annotations

import matplotlib as mpl
import matplotlib.pyplot as plt
import numpy as np

BLUE, ORANGE, GREY, PALE = "#1F5C99", "#E08214", "#6B6B6B", "#DADADA"


def style() -> None:
    """Text of 9, 8 and 7 points at the printed size, open axes, and fonts that journals accept in a PDF."""
    plt.rcParams.update({
        "font.family": "DejaVu Sans", "font.size": 9, "axes.titlesize": 9, "axes.labelsize": 9, "legend.fontsize": 8,
        "xtick.labelsize": 7, "ytick.labelsize": 7, "axes.spines.top": False, "axes.spines.right": False,
        "axes.linewidth": 0.8, "legend.frameon": False, "pdf.fonttype": 42, "axes.titlelocation": "left"})


def save(fig, path) -> None:
    fig.savefig(path, bbox_inches="tight", pad_inches=0.02, metadata={"CreationDate": None})


def spread(n: int, width: float) -> np.ndarray:
    """Even offsets for n points around zero, so that each can be counted."""
    return np.zeros(1) if n == 1 else np.linspace(-width, width, n)


def bootstrap(groups: list[np.ndarray], statistic, repeats: int = 5000, seed: int = 1) -> tuple[float, float]:
    """A 95% interval for a statistic of the pooled values, drawing whole groups with replacement."""
    rng = np.random.default_rng(seed)
    draws = [statistic(np.concatenate([groups[i] for i in rng.integers(0, len(groups), len(groups))])) for _ in range(repeats)]
    return tuple(np.percentile(draws, [2.5, 97.5]))


__all__ = ["BLUE", "ORANGE", "GREY", "PALE", "bootstrap", "mpl", "plt", "save", "spread", "style"]
