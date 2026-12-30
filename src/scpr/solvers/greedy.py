"""Two greedy heuristics.

`solve` is thesis Algorithm 10: start from the best single R_i, then add one reason at a time while the score
a * covered - |C| improves, with a = |R| + 1. It stops as soon as no single reason completes a pair, so when
reason sets are large it often returns a set that is not a cover.

`solve_pairs` is not in the thesis. It adds a whole pair at a time, the one with the lowest cost of new
reasons per newly covered element, and always returns a cover if one exists.
"""

from __future__ import annotations

from ..core import Answer, Instance
from ..validate import covered, prune


def solve(instance: Instance, seed=None) -> Answer:
    a = len(instance.reasons) + 1

    def score(c: frozenset) -> float:
        return a * len(covered(instance, c)) - len(c)

    best, chosen = 0.0, frozenset()
    for p in instance.pairs:
        s = score(p.reasons)
        if s > best:
            best, chosen = s, p.reasons
    while True:
        # Only a reason that is the last one missing from some pair can raise the score.
        candidates = {next(iter(p.reasons - chosen)) for p in instance.pairs if len(p.reasons - chosen) == 1}
        step = None
        for r in sorted(candidates, key=str):
            s = score(chosen | {r})
            if s > best:
                best, step = s, r
        if step is None:
            return Answer(chosen)
        chosen = chosen | {step}


def solve_pairs(instance: Instance, seed=None) -> Answer:
    chosen: set = set()
    left = set(instance.universe)
    while left:
        options = [(instance.cost(p.reasons - chosen) / len(p.covers & left), len(p.reasons), i)
                   for i, p in enumerate(instance.pairs) if p.covers & left]
        if not options:
            raise RuntimeError("no cover exists")
        p = instance.pairs[min(options)[2]]
        chosen |= p.reasons
        left -= covered(instance, chosen)
    return Answer(_drop_spare_pairs(instance, chosen))


def _drop_spare_pairs(instance: Instance, chosen: set) -> frozenset:
    """Take out one reason at a time, most expensive first, wherever the rest still covers everything."""
    keep = prune(instance, chosen)
    for r in sorted(keep, key=lambda x: (-instance.costs.get(x, 1), str(x))):
        if r in keep:
            trial = prune(instance, keep - {r})
            if covered(instance, trial) >= instance.universe:
                keep = trial
    return keep
