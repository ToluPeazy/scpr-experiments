"""Generalised Beasley reduction, as the foundational paper states it.

Rule 1 (unique coverage): if an element lies in exactly one A_i, every reason in R_i is needed. Fix those
reasons, remove A_i from U, and subtract the fixed reasons from R and from every remaining reason set.
Rule 2 (dominance): if A_i contains A_j and R_i lies inside R_j, delete pair j.

Both rules repeat until neither applies. The thesis code made one pass of each rule and did not subtract the fixed
reasons, so its reduced sizes are a little larger. experiments/foundations/01_small_instances compares the two.
"""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass

from .core import Instance, Pair


@dataclass(frozen=True)
class Reduction:
    residual: Instance          # what is left to solve; its reasons exclude the fixed ones
    fixed: frozenset            # C*, needed in every optimal solution
    rule1_firings: int
    rule2_removed: int

    def lift(self, selected) -> frozenset:
        """Turn an answer for the residual instance into an answer for the original one."""
        return self.fixed | frozenset(selected)


def reduce_instance(instance: Instance, rule1: bool = True, rule2: bool = True) -> Reduction:
    universe, fixed = set(instance.universe), set()
    pairs = [(set(p.covers), set(p.reasons)) for p in instance.pairs]
    fired = removed = 0

    def settle() -> None:
        """Apply `fixed` to the pairs: subtract it, and take out whatever is now covered for nothing."""
        nonlocal pairs
        for a, r in pairs:
            r -= fixed
        for a, r in pairs:
            if not r:
                universe.difference_update(a)
        pairs = [(a & universe, r) for a, r in pairs if r and a & universe]

    settle()
    changed = True
    while changed:
        changed = False
        while rule1:
            where = defaultdict(list)
            for i, (a, _) in enumerate(pairs):
                for u in a:
                    where[u].append(i)
            forced = {idx[0] for idx in where.values() if len(idx) == 1}
            if not forced:
                break
            fired += len(forced)
            for i in forced:
                fixed |= pairs[i][1]
            settle()
            changed = True
        if rule2:
            keep: list[tuple[set, set]] = []
            # Larger covers and smaller reason sets first, so that only kept pairs can dominate later ones.
            for a, r in sorted(pairs, key=lambda p: (-len(p[0]), len(p[1]))):
                if not any(a <= b and s <= r for b, s in keep):
                    keep.append((a, r))
            if len(keep) < len(pairs):
                removed += len(pairs) - len(keep)
                pairs, changed = keep, True

    left = tuple(Pair(frozenset(a), frozenset(r)) for a, r in pairs)
    reasons = frozenset().union(*(p.reasons for p in left))
    costs = {r: c for r, c in instance.costs.items() if r in reasons}
    return Reduction(Instance(frozenset(universe), reasons, left, costs, instance.name + "'"),
                     frozenset(fixed), fired, removed)
