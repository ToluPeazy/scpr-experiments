"""Small random instances for tests, small enough to solve by enumeration. Not for benchmarks."""

from __future__ import annotations

import random

from ..core import Instance


def small_random(rng: random.Random, max_reasons: int = 8) -> Instance:
    while True:
        u = range(rng.randint(3, 6))
        r = range(rng.randint(3, max_reasons))
        pairs = [(rng.sample(u, rng.randint(1, 3)), rng.sample(r, rng.randint(1, 3)))
                 for _ in range(rng.randint(3, 9))]
        if set().union(*(a for a, _ in pairs)) == set(u):
            return Instance.build(pairs, universe=u, reasons=r, name="small")
