"""Compact integer program: one variable per reason (y) and one per pair (u).

minimise sum c_j y_j, subject to sum of u_i over pairs covering e >= 1 for every element e, and u_i <= y_j for
every reason j of pair i. `relax_u=True` lets u be continuous. The optimal value is the same, but branching
differs, so state which model a timing belongs to.
"""

from __future__ import annotations

from ..core import Answer, Instance
from ._milp import Rows, minimise


def solve(instance: Instance, seed=None, relax_u: bool = False, time_limit: float | None = None) -> Answer:
    reasons = sorted(instance.reasons, key=str)
    y = {r: k for k, r in enumerate(reasons)}
    n, m = len(reasons), len(instance.pairs)
    rows = Rows()
    for e in sorted(instance.universe, key=str):
        rows.add([(n + i, 1) for i, p in enumerate(instance.pairs) if e in p.covers], 1)
    for i, p in enumerate(instance.pairs):
        for r in sorted(p.reasons, key=str):
            rows.add([(y[r], 1), (n + i, -1)], 0)
    cost = [instance.costs.get(r, 1) for r in reasons] + [0] * m
    return minimise(cost, rows, [1] * n + [0 if relax_u else 1] * m, reasons, time_limit)
