"""Quick check. The instances are built again, and every stored answer is tested against its instance."""

import json
from pathlib import Path

from build_instances import OUT
from scpr import go
from scpr.experiment import Check
from scpr.io import read_instance
from scpr.validate import covered

BEST = {"lung": 1970, "cervical": 4071, "colitis": 1850, "kidney": 1745}

if __name__ == "__main__":
    c, terms = Check(), go.go_terms()
    runs = [json.loads(x) for x in (Path(__file__).resolve().parent / "results" / "runs.jsonl").read_text().splitlines()]
    for name, genes in go.gene_lists().items():
        stored, built = read_instance(OUT / f"{name}.txt"), go.build(set(genes), terms)[0]
        c.equal(f"{name}: instance comes out the same", [(p.covers, p.reasons) for p in built.pairs] ==
                [(p.covers, p.reasons) for p in stored.pairs], True)
        mine = [r for r in runs if r["instance"] == name and r["status"] in ("optimal", "feasible")]
        c.equal(f"{name}: answers that are covers of the stated size",
                sum(covered(stored, frozenset(r["selected"])) == stored.universe and len(r["selected"]) == r["cost"] for r in mine), len(mine))
        c.equal(f"{name}: optimum in every run that proved one", {r["cost"] for r in mine if r["status"] == "optimal"}, {BEST[name]})
    c.tables(__file__, ["make_tables.py", str(OUT / "summary.json")])
    c.done()
