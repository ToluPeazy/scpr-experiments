"""The slow, obvious solver every other one is tested against."""

from itertools import combinations


def brute_force(instance) -> int | None:
    reasons = sorted(instance.reasons, key=str)
    for k in range(len(reasons) + 1):
        for c in combinations(reasons, k):
            chosen = set(c)
            got = set()
            for p in instance.pairs:
                if p.reasons <= chosen:
                    got |= p.covers
            if got >= instance.universe:
                return k
    return None
