"""The reduction and three exact solvers on 0/1 matrices, for instances too large for `core.Instance`.

`a[i, u]` says that pair i covers element u, and `b[i, r]` that it needs reason r. tests/test_matrix.py checks both
against `reduce_instance` and against enumeration.
"""

from __future__ import annotations

import io

import numpy as np


def load(blob: bytes):
    f = np.load(io.BytesIO(blob))
    u, r, _ = f["shape"]
    return np.unpackbits(f["A"], axis=1, count=u).astype(bool), np.unpackbits(f["B"], axis=1, count=r).astype(bool)


def dominated(a: np.ndarray, b: np.ndarray, block: int = 256) -> np.ndarray:
    """Pairs j for which some pair i has A_i containing A_j and R_i inside R_j. One of two equal pairs stays."""
    na, nb = a.sum(1), b.sum(1)
    order = np.lexsort((nb, -na))            # anything that dominates j comes before j in this order
    af, bf, na, nb = a[order].astype(np.float32), b[order].astype(np.float32), na[order], nb[order]
    out = np.zeros(len(a), bool)
    for s in range(0, len(a), block):
        e = min(s + block, len(a))
        dom = (af[:e] @ af[s:e].T == na[s:e]) & (bf[:e] @ bf[s:e].T == nb[:e, None])
        out[order[s:e]] = (dom & (np.arange(e)[:, None] < np.arange(s, e))).any(0)
    return out


def reduce(a: np.ndarray, b: np.ndarray):
    """Rules 1 and 2 as the paper states them, repeated until neither applies."""
    fixed, live, fired = np.zeros(b.shape[1], bool), np.ones(a.shape[1], bool), 0

    def settle(a, b):
        b = b & ~fixed
        free = ~b.any(1)
        live[a[free].any(0)] = False
        a = a & live
        keep = ~free & a.any(1)
        return a[keep], b[keep]

    a, b = settle(a, b)
    while True:
        changed = False
        while len(a):
            forced = a[:, a.sum(0) == 1].any(1)
            if not forced.any():
                break
            fired += int(forced.sum())
            fixed |= b[forced].any(0)
            a, b = settle(a, b)
            changed = True
        gone = dominated(a, b)
        if gone.any():
            a, b, changed = a[~gone], b[~gone], True
        if not changed:
            return a[:, live], b, fixed, fired


def integer_program(a, b, limit):
    import highspy
    n, r = b.shape
    ju, iu = np.nonzero(a.T)                 # covering rows: element ju, pair iu
    ip, jr = np.nonzero(b)                   # linking rows: y_r - u_i >= 0
    m1, m2 = a.shape[1], len(ip)
    lp = highspy.HighsLp()
    lp.num_col_, lp.num_row_ = r + n, m1 + m2
    lp.col_cost_ = np.r_[np.ones(r), np.zeros(n)]
    lp.col_lower_, lp.col_upper_ = np.zeros(r + n), np.ones(r + n)
    lp.row_lower_, lp.row_upper_ = np.r_[np.ones(m1), np.zeros(m2)], np.full(m1 + m2, highspy.kHighsInf)
    lp.integrality_ = [highspy.HighsVarType.kInteger] * (r + n)
    link = np.empty(2 * m2, np.int64)
    link[0::2], link[1::2] = jr, r + ip
    lp.a_matrix_.format_ = highspy.MatrixFormat.kRowwise
    lp.a_matrix_.start_ = np.r_[0, np.cumsum(np.bincount(ju, minlength=m1)), len(ju) + 2 * np.arange(1, m2 + 1)]
    lp.a_matrix_.index_ = np.r_[r + iu, link]
    lp.a_matrix_.value_ = np.r_[np.ones(len(iu)), np.tile([1.0, -1.0], m2)]
    h = highspy.Highs()
    for k, v in (("output_flag", False), ("threads", 1), ("random_seed", 1), ("mip_rel_gap", 0.0),
                 ("mip_abs_gap", 0.0), ("time_limit", float(limit))):
        h.setOptionValue(k, v)
    h.passModel(lp)
    h.run()
    if h.getModelStatus() != highspy.HighsModelStatus.kOptimal:
        return None
    return np.asarray(h.getSolution().col_value)[:r] > 0.5


def _formula(a, b, s):
    import z3
    y = [z3.Bool(f"y{k}") for k in range(b.shape[1])]
    ands = [z3.And([y[k] for k in np.nonzero(row)[0]]) for row in b]
    for col in a.T:
        s.add(z3.Or([ands[i] for i in np.nonzero(col)[0]]))
    return y


def _chosen(m, y):
    import z3
    return np.array([z3.is_true(m.eval(v)) for v in y], bool)


def sat(a, b, limit):
    import z3
    s = z3.Solver()
    y = _formula(a, b, s)
    for k in range(len(y) + 1):
        s.push()
        s.add(z3.AtMost(*y, k))
        if s.check() == z3.sat:
            return _chosen(s.model(), y)
        s.pop()


def maxsat(a, b, limit):
    import z3
    s = z3.Optimize()
    y = _formula(a, b, s)
    for v in y:
        s.add_soft(z3.Not(v))
    return _chosen(s.model(), y) if s.check() == z3.sat else None


SOLVERS = {"Integer program": integer_program, "SAT": sat, "Partial MaxSAT": maxsat}
