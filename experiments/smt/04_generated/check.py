"""Quick check. The five smallest instances are generated and solved again with HiGHS; the rest is read from the file."""

import json
import random
from collections import defaultdict
from pathlib import Path

from run_scaling import DOMINATED, SIZES
from scpr.experiment import Check
from scpr.generators.planted import planted
from scpr.solvers import compact_ip

if __name__ == "__main__":
    rows = [json.loads(x) for x in (Path(__file__).resolve().parent / "results" / "scaling.jsonl").read_text().splitlines()]
    value = defaultdict(set)
    for r in rows:
        if r["optimum"] is not None:
            value[tuple(r["size"]), r["rep"]].add(r["optimum"])
    c, size = Check(), SIZES[0]
    c.equal("instances on which two solvers prove different optima", sum(len(v) > 1 for v in value.values()), 0)
    got = [len(compact_ip.solve(planted(random.Random(f"{size}-{rep}"), *size, DOMINATED)).selected) for rep in range(5)]
    c.equal(f"optima of the five instances of size {size}", got, [min(value[size, rep]) for rep in range(5)])
    c.tables(__file__, ["make_table.py"])
    c.done()
