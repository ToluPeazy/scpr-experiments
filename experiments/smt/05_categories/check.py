"""Quick check. The tables are made again from the stored files, and the totals are compared with the two data sets."""

import json
from pathlib import Path

from scpr.experiment import Check

RESULTS = Path(__file__).resolve().parent / "results"

if __name__ == "__main__":
    archive, quality, times = (json.loads((RESULTS / f"by_category_{n}.json").read_text()) for n in ("archive", "quality", "time"))
    c = Check()
    c.equal("stored thesis answers, Maple set", sum(x["instances"] for x in archive.values()), 10855)
    for name, total in (("maple", 2922), ("cvc5", 28829)):
        c.equal(f"instances timed, {name} set", sum(x["instances"] for x in times["sets"][name].values()), total)
        c.equal(f"instances with greedy and MaxSAT answers, {name} set", sum(x["instances"] for x in quality[name].values()), total)
    c.equal("MaxSAT answers that are not optimal", sum(x["instances"] - x["maxsat"].get("optimal", 0) for s in quality.values() for x in s.values()), 0)
    c.tables(__file__, ["category_tables.py"], also=(".tex", ".csv"))
    c.done()
