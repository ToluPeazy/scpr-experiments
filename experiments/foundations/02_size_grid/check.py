"""Quick check of the stored runs. It solves nothing: the instances are not in this repository."""

import csv
from collections import defaultdict
from pathlib import Path

from make_table import load
from scpr.experiment import Check

RESULTS = Path(__file__).resolve().parent / "results"

if __name__ == "__main__":
    rows, value = load(), defaultdict(set)
    for r in rows:
        if r["status"] == "solved":
            value[r["name"]].add(r["value"])
    c = Check()
    c.equal("runs", len(rows), 1932)
    c.equal("feasible instances", len({r["name"] for r in rows}), 322)
    c.equal("runs killed for lack of memory", sum(r["status"] == "died" for r in csv.DictReader(open(RESULTS / "runs.csv"))), 25)
    c.equal("of these still without a repeat", sum(r["status"] == "died" for r in rows), 0)
    c.equal("solved runs whose answer is not a cover", sum(r["covers"] != "True" for r in rows if r["status"] == "solved"), 0)
    c.equal("instances on which two solvers prove different optima", sum(len(v) > 1 for v in value.values()), 0)
    c.tables(__file__, ["make_table.py"])
    c.done()
