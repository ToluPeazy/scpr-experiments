"""Quick check. Counts the stored instances and applies the reduction to each."""

import csv
import json
from pathlib import Path

from scpr import Instance, reduce_instance
from scpr.experiment import Check

DATA = Path(__file__).resolve().parents[3] / "data" / "smt"

if __name__ == "__main__":
    rows = [json.loads(x) for x in (DATA / "maple_set.jsonl").read_text().splitlines()]
    listed = {r["domain"] for r in csv.DictReader(open(DATA / "benchmarks.csv"))}
    c = Check()
    c.equal("distinct instances", len(rows), 2922)
    c.equal("instances recorded", sum(r["count"] for r in rows), 10855)
    c.equal("benchmark files that gave instances", len({r["domain"] for r in rows}), 12)
    c.equal("benchmark files tried", (len(listed), {r["domain"] for r in rows} <= listed), (16, True))
    c.equal("settled by the reduction", sum(not reduce_instance(Instance.build(r["pairs"], r["universe"], r["reasons"])).residual.universe
                                            for r in rows), 2748)
    c.done()
