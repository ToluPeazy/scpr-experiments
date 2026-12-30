"""The faults that produced the wrong enrichment tables, kept here so they cannot come back."""

import json
import time

import pytest

from scpr import Instance, run
from scpr.runner import append

# Element 1 forces reason 1. Everything else is left for the solver.
INST = Instance.build([({1}, {1}), ({2}, {1, 2}), ({2}, {3, 4}), ({3}, {2, 5}), ({3}, {4, 6})], name="t")


@pytest.mark.parametrize("solver, status", [("fake_solvers:fails", "error"), ("fake_solvers:dies", "error"),
                                            ("fake_solvers:sleeps", "timeout")])
def test_a_solver_without_an_answer_is_not_credited_with_the_fixed_reasons(solver, status):
    rec = run(INST, solver, limit_s=4, reduce=True)
    assert rec.status == status and rec.cost is None and rec.selected is None


def test_the_reason_for_a_failure_is_kept():
    assert "MemoryError" in run(INST, "fake_solvers:fails", limit_s=20).detail


def test_a_set_that_is_not_a_cover_gets_no_cost():
    rec = run(INST, "fake_solvers:returns_nothing_useful", limit_s=20, reduce=True)
    assert rec.status == "not_a_cover" and rec.cost is None and rec.elements_covered == 1


def test_one_solver_cannot_affect_the_next():
    before = run(INST, "greedy", limit_s=20, reduce=True)
    good = run(INST, "compact_ip", limit_s=20, reduce=True)
    assert good.status == "optimal" and good.cost == 3
    assert run(INST, "fake_solvers:sleeps", limit_s=2, reduce=True).selected is None
    after = run(INST, "greedy", limit_s=20, reduce=True)
    assert (before.status, before.selected) == (after.status, after.selected)


def test_the_limit_is_enforced():
    t0 = time.perf_counter()
    run(INST, "fake_solvers:sleeps", limit_s=2)
    assert time.perf_counter() - t0 < 15


def test_results_file_holds_the_answer(tmp_path):
    append(tmp_path / "r.jsonl", run(INST, "compact_ip", limit_s=20), commit="abc")
    row = json.loads((tmp_path / "r.jsonl").read_text())
    assert row["selected"] == [1, 2, 5] and row["commit"] == "abc" and row["params"] == {}
