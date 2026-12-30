"""SAT and partial MaxSAT through Z3, following thesis Algorithms 5, 6 and 9.

One change from Algorithm 7: "at most k reasons" is Z3's cardinality constraint, not a listing of every
k-subset. Each k is tried and then withdrawn before the next.
"""

from __future__ import annotations

from ..core import Answer, Instance


def _model(instance: Instance, solver):
    import z3
    y = {r: z3.Bool(f"y{k}") for k, r in enumerate(sorted(instance.reasons, key=str))}
    for e in sorted(instance.universe, key=str):
        solver.add(z3.Or([z3.And([y[r] for r in p.reasons]) for p in instance.pairs if e in p.covers]))
    return y


def _chosen(model, y) -> frozenset:
    import z3
    return frozenset(r for r, v in y.items() if z3.is_true(model.eval(v)))


def _unit_costs(instance: Instance) -> None:
    if any(c != 1 for c in instance.costs.values()):
        raise ValueError("this solver minimises the number of reasons and does not accept costs")


def solve_sat(instance: Instance, seed=None) -> Answer:
    import z3
    _unit_costs(instance)
    s = z3.Solver()
    y = _model(instance, s)
    for k in range(len(y) + 1):
        s.push()
        if y:
            s.add(z3.AtMost(*y.values(), k))
        verdict = s.check()
        if verdict == z3.sat:
            return Answer(_chosen(s.model(), y), proved_optimal=True)
        if verdict == z3.unknown:
            raise RuntimeError(f"Z3 gave up at k = {k}: {s.reason_unknown()}")
        s.pop()
    raise RuntimeError("no cover exists")


def solve_maxsat(instance: Instance, seed=None) -> Answer:
    import z3
    _unit_costs(instance)
    s = z3.Optimize()
    y = _model(instance, s)
    for v in y.values():
        s.add_soft(z3.Not(v))
    verdict = s.check()
    if verdict != z3.sat:
        raise RuntimeError(f"Z3 returned {verdict}")
    return Answer(_chosen(s.model(), y), proved_optimal=True)
