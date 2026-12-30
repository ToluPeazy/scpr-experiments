import importlib
import random

import pytest

from oracle import brute_force
from scpr import Instance, is_cover, reduce_instance
from scpr.generators.small_random import small_random
from scpr.solvers import SOLVERS

EXACT = ("compact_ip", "chained_ip", "sat", "maxsat")


def load(name):
    if name in ("sat", "maxsat"):
        pytest.importorskip("z3")
    module, func = SOLVERS[name].split(":")
    return getattr(importlib.import_module(module), func)


@pytest.mark.parametrize("name", EXACT)
def test_exact_solvers_match_enumeration(name):
    solve, rng = load(name), random.Random(99)
    for _ in range(150):
        inst = small_random(rng)
        answer = solve(inst)
        assert answer.proved_optimal and is_cover(inst, answer.selected)
        assert len(answer.selected) == brute_force(inst)


@pytest.mark.parametrize("name", EXACT)
def test_exact_solvers_after_reduction(name):
    solve, rng = load(name), random.Random(5)
    for _ in range(100):
        inst = small_random(rng)
        red = reduce_instance(inst)
        chosen = red.lift(solve(red.residual).selected if red.residual.universe else ())
        assert is_cover(inst, chosen) and len(chosen) == brute_force(inst)


def test_relaxing_u_keeps_the_optimum():
    solve, rng = load("compact_ip"), random.Random(3)
    for _ in range(150):
        inst = small_random(rng)
        assert len(solve(inst, relax_u=True).selected) == brute_force(inst)


@pytest.mark.parametrize("name", ("compact_ip", "chained_ip"))
def test_costs_are_used(name):
    inst = Instance.build([({1}, {1, 2}), ({1}, {3})], costs={1: 1, 2: 1, 3: 5})
    assert load(name)(inst).selected == {1, 2}


@pytest.mark.parametrize("name", ("sat", "maxsat"))
def test_costs_are_refused_where_unsupported(name):
    inst = Instance.build([({1}, {1})], costs={1: 2})
    with pytest.raises(ValueError, match="costs"):
        load(name)(inst)


def test_greedy_by_pairs_always_covers():
    solve, rng = load("greedy_pairs"), random.Random(11)
    for _ in range(500):
        inst = small_random(rng)
        chosen = solve(inst).selected
        assert is_cover(inst, chosen) and len(chosen) >= brute_force(inst)


def test_thesis_greedy_can_stop_short():
    """No single reason completes the second pair, so Algorithm 10 stops with element 2 uncovered."""
    inst = Instance.build([({1}, {1}), ({2}, {2, 3})])
    assert not is_cover(inst, load("greedy")(inst).selected)
