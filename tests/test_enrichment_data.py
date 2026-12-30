"""The committed enrichment instances must follow from the committed source files."""

import sys
from pathlib import Path

import pytest

EXP = Path(__file__).resolve().parents[1] / "experiments"
DIRECT = EXP / "enrichment" / "01_direct_terms"
sys.path.insert(0, str(DIRECT))

import build_instances as b  # noqa: E402

from scpr import go  # noqa: E402
from scpr.io import read_instance  # noqa: E402


@pytest.mark.parametrize("name", ["lung", "cervical", "colitis", "kidney"])
def test_rebuilt_instances_follow_from_the_source(name):
    genes = set(go.gene_lists()[name])
    inst, _ = go.build(genes, go.go_terms())
    stored = read_instance(b.OUT / f"{name}.txt")
    assert [(p.covers, p.reasons) for p in inst.pairs] == [(p.covers, p.reasons) for p in stored.pairs]
    assert not genes & inst.reasons


def test_every_listed_name_is_one_gene():
    assert {k: len(v) for k, v in go.gene_lists().items()} == {"lung": 81, "cervical": 94, "colitis": 56, "kidney": 85}


def test_a_pair_without_reasons_survives_the_file_format(tmp_path):
    from scpr import Instance
    from scpr.io import write_instance
    for pairs in ([({1}, set()), ({2}, {3})], [({2}, {3}), ({1}, set())]):
        write_instance(Instance.build(pairs), tmp_path / "x.txt")
        got = read_instance(tmp_path / "x.txt")
        assert [(set(p.covers), set(p.reasons)) for p in got.pairs] == pairs


def test_stored_answers_on_the_rebuilt_instances():
    import json

    from scpr.validate import covered
    runs = [json.loads(x) for x in (DIRECT / "results" / "runs.jsonl").read_text().splitlines()]
    best = {"lung": 1970, "cervical": 4071, "colitis": 1850, "kidney": 1745}
    seen = {n: 0 for n in best}
    insts = {n: read_instance(b.OUT / f"{n}.txt") for n in best}
    for r in runs:
        if r["status"] not in ("optimal", "feasible"):
            continue
        inst, chosen = insts[r["instance"]], frozenset(r["selected"])
        assert covered(inst, chosen) == inst.universe and len(chosen) == r["cost"]
        assert r["cost"] >= best[r["instance"]]
        if r["status"] == "optimal":
            assert r["cost"] == best[r["instance"]]
            seen[r["instance"]] += 1
    assert min(seen.values()) >= 6          # three exact methods, with and without the reduction


def test_fewest_genes_then_fewest_terms_against_enumeration():
    import itertools
    import random

    import select_terms
    rnd = random.Random(5)
    for _ in range(300):
        n = rnd.randint(1, 5)
        pairs = {i: (frozenset(x for x in range(n) if rnd.random() < .45),
                     frozenset(x for x in range(6) if rnd.random() < .4)) for i in range(rnd.randint(1, 7))}
        pairs, universe = {i: p for i, p in pairs.items() if p[0]}, frozenset(range(n))

        def union(c, side, pairs=pairs):
            return frozenset().union(*(pairs[k][side] for k in c))
        covers = [c for q in range(1, len(pairs) + 1) for c in itertools.combinations(pairs, q)
                  if union(c, 0) == universe]
        got = select_terms.best(pairs, universe) if pairs else None
        assert (got and got[:2]) == (min((len(union(c, 1)), len(c)) for c in covers) if covers else None)
