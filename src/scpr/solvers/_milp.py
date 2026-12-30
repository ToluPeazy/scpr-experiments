"""Shared call to HiGHS through SciPy, with a sparse matrix."""

from __future__ import annotations

import numpy as np
from scipy.optimize import Bounds, LinearConstraint, milp
from scipy.sparse import coo_matrix

from ..core import Answer


class Rows:
    """Collects constraints of the form sum(coef * x) >= rhs."""

    def __init__(self) -> None:
        self.i: list[int] = []
        self.j: list[int] = []
        self.v: list[float] = []
        self.rhs: list[float] = []

    def add(self, terms, rhs: float) -> None:
        row = len(self.rhs)
        for col, coef in terms:
            self.i.append(row)
            self.j.append(col)
            self.v.append(coef)
        self.rhs.append(rhs)


def minimise(cost, rows: Rows, integral, reasons: list, time_limit: float | None = None) -> Answer:
    """The first len(reasons) variables are the reasons. Solves to a zero gap."""
    a = coo_matrix((rows.v, (rows.i, rows.j)), shape=(len(rows.rhs), len(cost))).tocsr()
    options = {"mip_rel_gap": 0.0}
    if time_limit:
        options["time_limit"] = time_limit
    res = milp(np.asarray(cost, float), constraints=LinearConstraint(a, rows.rhs, np.inf),
               bounds=Bounds(0, 1), integrality=np.asarray(integral), options=options)
    if res.x is None:
        raise RuntimeError(f"HiGHS returned no solution: {res.message}")
    return Answer(frozenset(r for r, x in zip(reasons, res.x) if x > 0.5), proved_optimal=res.status == 0)
