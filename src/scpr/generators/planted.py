"""Larger instances with a planted cover and a set share of dominated pairs (Stage 4 of the foundational paper).

Ported from experiments/foundations/03_presolve/first_version.py. The same random generator state
gives the same instance as that script.
"""

from __future__ import annotations

import random

from ..core import Instance


def planted(rng: random.Random, n_universe: int, n_reasons: int, n_pairs: int, dominated: float,
            r_min: int = 2, r_max: int = 3) -> Instance:
    universe, reasons = list(range(n_universe)), list(range(n_reasons))
    n_blocks = max(3, min(n_universe // 20, n_reasons // max(1, r_max)))
    order = universe[:]
    rng.shuffle(order)
    width = max(r_max, n_reasons // n_blocks)
    pairs: list[tuple[set, set]] = []
    for b in range(n_blocks):
        block = order[b::n_blocks]
        if block:
            pool = [reasons[(b * width + t) % n_reasons] for t in range(width)]
            k = rng.randint(r_min, min(r_max, len(pool)))
            pairs.append((set(block), set(rng.sample(pool, k))))
    fill = max(0, n_pairs - len(pairs))
    n_dominated = int(fill * dominated)
    for _ in range(fill - n_dominated):
        size = max(1, min(n_universe, int(abs(rng.gauss(n_universe * 0.03, n_universe * 0.02))) + 1))
        covers = set(rng.sample(universe, size))
        k = rng.randint(r_min, r_max)
        pairs.append((covers, set(rng.sample(reasons, min(k, n_reasons)))))
    for _ in range(n_dominated):
        a, r = pairs[rng.randrange(len(pairs))]
        smaller = set(rng.sample(sorted(a), rng.randint(1, len(a)))) if len(a) > 1 else set(a)
        spare = [x for x in reasons if x not in r]
        extra = rng.randint(0, min(2, len(spare)))
        pairs.append((smaller, r | set(rng.sample(spare, extra)) if extra else set(r)))
    rng.shuffle(pairs)
    return Instance.build(pairs, universe=universe, reasons=reasons,
                          name=f"U{n_universe}_R{n_reasons}_E{n_pairs}_d{dominated}")
