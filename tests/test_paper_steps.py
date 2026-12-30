"""The steps that rebuild each paper's data give the stored results."""

import csv
import importlib.util
import json
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
FOUNDATIONS = ROOT / "experiments" / "foundations"
sys.path[:0] = [str(FOUNDATIONS / "02_size_grid"), str(FOUNDATIONS / "03_presolve")]


def parent_terms():
    """`solve.py` of the enrichment paper, loaded by path because the name is common."""
    spec = importlib.util.spec_from_file_location("parent_terms", ROOT / "experiments/enrichment/02_parent_terms/solve.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def needs(name):
    return pytest.mark.skipif(importlib.util.find_spec(name) is None, reason=f"{name} is not installed")


def test_grid_packer_reads_the_archive_format(tmp_path):
    import zipfile

    import pack_grid

    from scpr import matrix
    name = "SCPR_Data_U3_R2_E2"
    with zipfile.ZipFile(tmp_path / "a.zip", "w") as z:
        z.writestr(f"x/{name}.txt", "3 2 2\n2 1 2\n1 1\n1 2\n2 1 2\n")
    pack_grid.main(tmp_path / "a.zip", tmp_path / "out")
    assert json.loads((tmp_path / "out" / "info.json").read_text())[name]["uncovered"] == 1
    a, b = matrix.load(zipfile.ZipFile(tmp_path / "out" / "part_01.zip").read(name + ".npz"))
    assert np.array_equal(a, [[1, 1, 0], [0, 1, 0]]) and np.array_equal(b, [[1, 0], [1, 1]])


@needs("highspy")
def test_presolve_instance_gives_the_stored_optimum():
    import run_presolve as p
    setting, rep = p.SETTINGS[2], 0
    stored = {r["cond"]: r for r in csv.DictReader(open(FOUNDATIONS / "03_presolve" / "results" / "runs.csv"))
              if (r["model"], r["nU"], r["d"], r["rep"], r["seed"]) == ("binary_u", "120", "0.55", "0", "1")}
    universe, pairs = p.instance(setting, rep)
    for c in p.CONDITIONS:
        got = p.run(universe, pairs, c, 1)
        assert (str(got["obj"]), str(got["pairs"]), str(got["fired"])) == tuple(stored[c][k] for k in ("obj", "pairs", "fired"))


def test_parent_term_instances_have_the_sizes_in_the_paper():
    r = parent_terms()
    want = {"lung": (79, 17288, 1692), "cervical": (94, 17273, 1678), "colitis": (56, 17311, 1390), "kidney": (82, 17285, 1869)}
    after = {"lung": (622, 596, 11366, 3937), "cervical": (766, 690, 10639, 5796), "colitis": (507, 232, 6562, 3302),
             "kidney": (616, 575, 10789, 2792)}
    for name, i, _ in r.instances():
        assert (len(i.universe), len(i.reasons), len(i.pairs)) == want[name]
        assert tuple(r.sizes(i).values()) == after[name]


@needs("ortools")
def test_colitis_optimum():
    r = parent_terms()
    (_, inst, used), = r.instances(["colitis"])
    pairs = {i: (p.covers, p.reasons) for i, p in enumerate(inst.pairs)}
    status, chosen, _ = r.cp_sat(pairs, inst.universe, 0, 120)
    assert status == "OPTIMAL" and len(chosen) == 40
    assert len(frozenset().union(*(pairs[k][1] for k in chosen))) == 3297


def test_enrichment_solvers_agree_with_and_without_the_reduction():
    pytest.importorskip("ortools")
    import random

    from scpr import go
    r, rnd = parent_terms(), random.Random(3)
    for _ in range(150):
        n = rnd.randint(2, 6)
        pairs = {i: (frozenset(x for x in range(n) if rnd.random() < .5) | {i % n},
                     frozenset(x for x in range(9) if rnd.random() < .4)) for i in range(rnd.randint(n, 9))}
        universe, best = frozenset(range(n)), set()
        for charge in (0, 2):
            for reduce in (True, False):
                status, chosen, shape = r.cp_sat(pairs, universe, charge, 30, reduce=reduce)
                proved, other, terms, _, _ = go.solve(pairs, universe, charge or 1e-3, 30, reduce)
                mine = len(frozenset().union(*(pairs[k][1] for k in chosen)))
                assert status == "OPTIMAL" and proved
                assert mine + charge * len(chosen) == other + charge * terms
                assert shape["lower_bound"] <= mine + charge * len(chosen) + (0 if charge else 1e-3 * len(chosen)) + 1e-6
                best.add((charge, mine + charge * len(chosen)))
        assert len(best) == 2
