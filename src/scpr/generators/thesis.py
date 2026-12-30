"""The generator of the 500 small instances of the thesis.

It follows `SCPR_Data_Generator_3.py` in Zenodo 10.5281/zenodo.15326494 step by step. The thesis drew the three sizes
without a seed: |U| from 10 to 100, |R| from 5 to 20 and |E| from 10 to 150. Everything else is seeded, with the number
of the instance and then with 0, so the sizes and the number give the instance exactly.
"""

from __future__ import annotations

from collections import Counter

import numpy as np


def _subsets(rng, n: int) -> list[list[int]]:
    """n subsets of 1..n. The size of each is uniform on 1..n."""
    sizes = rng.choice(range(1, n + 1), n, replace=True)
    return [sorted(int(j) + 1 for j in rng.choice(range(n), k, replace=False)) for k in sizes]


def _tidy(subsets: list[list[int]], n: int) -> list[list[int]]:
    """Drop one copy of each subset that occurs more than once, then add the elements that are in none as a last subset."""
    for repeated in [s for s, times in Counter(map(tuple, subsets)).items() if times > 1]:
        subsets.remove(list(repeated))
    missing = set(range(1, n + 1)) - set().union(*subsets)
    return [*subsets, sorted(missing)] if missing else subsets


def thesis_instance(number: int, n_universe: int, n_reasons: int, n_pairs: int) -> list[list[list[int]]]:
    """The pairs [A_i, R_i] of instance `number`. Covering sets are taken in turn, reason sets at random."""
    rng = np.random.RandomState(number)
    covers = _subsets(rng, n_universe)
    reasons = _subsets(rng, n_reasons)
    covers, reasons = _tidy(covers, n_universe), _tidy(reasons, n_reasons)
    picked = np.random.RandomState(0).choice(range(len(reasons)), n_pairs, replace=True)
    return [[covers[i % len(covers)], reasons[k]] for i, k in enumerate(picked)]
