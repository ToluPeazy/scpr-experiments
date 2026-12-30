"""Chained integer program from the thesis: a product of reasons is built one factor at a time.

Every prefix of two or more reasons gets a variable w with w <= a, w <= b and a + b - w <= 1. Prefixes are
shared between pairs. This is an integer program; the thesis calls it a linear program.
"""

from __future__ import annotations

from ..core import Answer, Instance
from ._milp import Rows, minimise


def solve(instance: Instance, seed=None, time_limit: float | None = None) -> Answer:
    reasons = sorted(instance.reasons, key=str)
    col = {(r,): k for k, r in enumerate(reasons)}
    rows, last = Rows(), []
    for p in instance.pairs:
        chain = tuple(sorted(p.reasons, key=str))
        for k in range(2, len(chain) + 1):
            if chain[:k] not in col:
                w = col[chain[:k]] = len(col)
                a, b = col[chain[:k - 1]], col[(chain[k - 1],)]
                rows.add([(a, 1), (w, -1)], 0)
                rows.add([(b, 1), (w, -1)], 0)
                rows.add([(w, 1), (a, -1), (b, -1)], -1)
        last.append(col.get(chain))
    free = {e for p in instance.pairs if not p.reasons for e in p.covers}
    for e in sorted(instance.universe - free, key=str):
        rows.add([(c, 1) for c in {last[i] for i, p in enumerate(instance.pairs) if e in p.covers}], 1)
    cost = [instance.costs.get(r, 1) for r in reasons] + [0] * (len(col) - len(reasons))
    return minimise(cost, rows, [1] * len(col), reasons, time_limit)
