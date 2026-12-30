"""Quick check. Counts the stored problems and analyses 300 of them again."""

import csv
import gzip
import json
import random
from pathlib import Path

from analyse import row
from scpr.experiment import Check

DATA = Path(__file__).resolve().parents[3] / "data" / "smt" / "cvc5_set"
RESULTS = Path(__file__).resolve().parent / "results"

if __name__ == "__main__":
    c, problems, stored, files = Check(), [], [], []
    for part in ("first", "extension"):
        with gzip.open(DATA / part / "instances.jsonl.gz", "rt") as fh:
            problems += [json.loads(line) for line in fh]
        with open(RESULTS / f"sizes_{part}.csv", newline="") as fh:
            stored += list(csv.reader(fh))[1:]
        files += [json.loads(line) for line in open(DATA / part / "files.jsonl")]
    c.equal("problems, one copy for each file", len(problems), 28829)
    c.equal("problems, one copy overall", len({json.dumps([d["cells"], d["pairs"]]) for d in problems}), 23904)
    c.equal("files tried, files that gave problems", (len(files), sum(f["problems"] > 0 for f in files)), (487, 209))
    c.equal("settled by the reduction", sum(r[11] == "1" for r in stored), 17752)
    sample = random.Random(0).sample(range(len(problems)), 300)
    c.equal("of 300 problems, analysed again with the same result", sum([str(x) for x in row(problems[k])] == stored[k] for k in sample), 300)
    c.done()
