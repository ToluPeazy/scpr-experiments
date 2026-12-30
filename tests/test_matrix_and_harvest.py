"""Matrix version of the reduction and solvers, and the reader for problems recorded from cvc5."""

import itertools
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "experiments" / "smt" / "02_cvc5_set"))
import analyse  # noqa: E402
import harvest  # noqa: E402

from scpr import matrix as g  # noqa: E402
from scpr.core import Instance  # noqa: E402
from scpr.reduction import reduce_instance  # noqa: E402


def random_cases(n):
    rnd = np.random.default_rng(5)
    while n:
        u, r, e = rnd.integers(1, 7), rnd.integers(1, 7), rnd.integers(1, 9)
        a, b = rnd.random((e, u)) < rnd.uniform(.2, .7), rnd.random((e, r)) < rnd.uniform(.2, .7)
        a[~a.any(1), 0] = b[~b.any(1), 0] = True
        if a.any(0).all():
            n -= 1
            yield a, b


def test_matrix_reduction_and_solvers_against_enumeration():
    for a, b in random_cases(150):
        r = b.shape[1]
        best = min(sum(c) for c in itertools.product((0, 1), repeat=r) if analyse.covers(a, b, np.array(c, bool)))
        ref = reduce_instance(Instance.build([(set(np.nonzero(x)[0]), set(np.nonzero(y)[0])) for x, y in zip(a, b)]))
        aa, bb, fixed, _ = g.reduce(a, b)
        assert (len(ref.residual.universe), len(ref.residual.pairs), len(ref.fixed)) == (aa.shape[1], len(bb), fixed.sum())
        for solve in g.SOLVERS.values():
            c, used = fixed.copy(), bb.any(0)
            if aa.shape[1]:
                c[np.nonzero(used)[0][solve(aa, bb[:, used], 30)]] = True
            assert analyse.covers(a, b, c) and c.sum() == best
        assert best <= analyse.pruned(a, b) <= r


def test_recorded_problem_is_put_in_canonical_form():
    # Seven cells; cells 1 and 2 lie in the same intervals and are merged. Labels 40 and 7 become 1 and 2.
    d = {"cells": 7, "E": [[0, 2, [40]], [1, 6, [40, 7]]]}
    cells, pairs = harvest.canonical(d)
    assert cells == 3 and pairs == ((0, 1, (1,)), (1, 2, (1, 2)))
    a, b = analyse.matrices(cells, pairs)
    assert a.any(0).all() and analyse.pruned(a, b) == 2
