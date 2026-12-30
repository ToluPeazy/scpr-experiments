"""The SMT-LIB files say what they should: solvers agree with enumeration on both queries."""

import random

import pytest

from oracle import brute_force
from scpr import Instance, engines, reduce_instance, smtlib
from scpr.audit import verdict
from scpr.generators.small_random import small_random


@pytest.mark.parametrize("name", ("cvc5", "yices2", "z3"))
def test_solvers_prove_the_optimum(name, tmp_path):
    if name not in engines.available():
        pytest.skip(f"{name} is not installed")
    rng, items = random.Random(42), []
    for _ in range(60):
        inst = small_random(rng)
        k, red = brute_force(inst), reduce_instance(inst)
        items += [(inst, k), (inst, k - 1), (red.residual, k - len(red.fixed)), (red.residual, k - len(red.fixed) - 1)]
    path = tmp_path / "batch.smt2"
    path.write_text(smtlib.batch(items))
    assert engines.solve(name, path, 120)[0] == ["sat", "unsat"] * (len(items) // 2)


def test_saved_answers_are_judged_correctly():
    inst = Instance.build([({1}, {1}), ({2}, {1, 2}), ({2}, {3, 4})])
    assert [verdict(inst, a, 2) for a in ((2, [1, 2]), (3, [1, 3, 4]), (1, [1]), (None, None), "")] == \
        ["optimal", "larger", "not_a_cover", "none", "none"]


def test_a_missing_solver_stops_the_run(monkeypatch):
    monkeypatch.setitem(engines.COMMANDS, "z3", lambda: None)
    with pytest.raises(SystemExit, match="z3"):
        engines.needed()


def test_programs_are_found_beside_python(monkeypatch, tmp_path):
    monkeypatch.setenv("PATH", str(tmp_path))
    if not engines._program("yices-smt2"):
        pytest.skip("yices is not installed")
    assert engines._program("z3")
