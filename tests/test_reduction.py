import random

from oracle import brute_force
from scpr import Instance, is_cover, reduce_instance
from scpr.generators.small_random import small_random


def test_never_changes_the_optimum():
    rng = random.Random(20261229)
    fired = removed = 0
    for _ in range(1500):
        inst = small_random(rng, max_reasons=7)
        for rules in ({}, {"rule2": False}, {"rule1": False}):
            red = reduce_instance(inst, **rules)
            assert len(red.fixed) + brute_force(red.residual) == brute_force(inst)
        fired, removed = fired + red.rule1_firings, removed + red.rule2_removed
    assert removed > 0


def test_fixed_reasons_are_subtracted_everywhere():
    rng = random.Random(7)
    for _ in range(300):
        red = reduce_instance(small_random(rng))
        assert not red.fixed & red.residual.reasons
        assert all(p.reasons and p.covers for p in red.residual.pairs)


def test_pairs_settled_by_fixed_reasons_cover_their_elements():
    # Element 1 forces reasons 1 and 2, which already cover element 2.
    inst = Instance.build([({1}, {1, 2}), ({2}, {1}), ({2}, {3})])
    red = reduce_instance(inst)
    assert red.fixed == {1, 2} and red.residual.sizes == (0, 0, 0)
    assert is_cover(inst, red.lift(()))


def test_one_of_two_identical_pairs_survives():
    inst = Instance.build([({1, 2}, {1}), ({1, 2}, {1}), ({1}, {2}), ({2}, {2})])
    red = reduce_instance(inst, rule1=False)
    assert sum(p.covers == {1, 2} for p in red.residual.pairs) == 1


def test_leaving_fixed_reasons_in_place_can_cost_more():
    """The accounting trap (Remark 6). Reason 1 is fixed, so {1, 2, 3} really costs two more, not three."""
    pairs = [({1}, {1}), ({2}, {1, 2, 3}), ({2}, {4, 5, 6})]
    inst = Instance.build(pairs)
    red = reduce_instance(inst)
    assert red.fixed == {1} and brute_force(red.residual) == 2 and brute_force(inst) == 3
    untouched = Instance.build(pairs[1:])
    assert brute_force(untouched) == 3          # a solver may now choose {4, 5, 6}, a total of 4
