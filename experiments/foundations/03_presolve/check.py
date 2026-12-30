"""Quick check. Four of the 720 runs are made again; the rest is read from the stored file."""

import csv
from collections import defaultdict
from pathlib import Path

import run_presolve as p
from scpr.experiment import Check

if __name__ == "__main__":
    rows = list(csv.DictReader(open(Path(__file__).resolve().parent / "results" / "runs.csv")))
    value, time = defaultdict(set), {}
    for r in rows:
        key = r["nU"], r["d"], r["rep"]
        value[key].add(r["obj"])
        time[(*key, r["seed"], r["cond"])] = float(r["total_s"])
    c = Check()
    c.equal("runs", len(rows), 720)
    c.equal("runs that proved an optimum", sum(r["status"] == "optimal" for r in rows), 720)
    c.equal("instances", len(value), 60)
    c.equal("instances with more than one optimum", sum(len(v) > 1 for v in value.values()), 0)
    c.equal("comparisons in which Rule 2 saved time", sum(time[(*k[:4], "presolve")] > t for k, t in time.items() if k[4] == "rule2"), 180)
    universe, pairs = p.instance(p.SETTINGS[2], 0)
    for cond in p.CONDITIONS:
        got = p.run(universe, pairs, cond, 1)
        old, = (r for r in rows if (r["nU"], r["d"], r["rep"], r["seed"], r["cond"]) == ("120", "0.55", "0", "1", cond))
        c.equal(f"run again, {cond}: optimum, pairs left, Rule 1 firings", [str(got[k]) for k in ("obj", "pairs", "fired")],
                [old[k] for k in ("obj", "pairs", "fired")])
    c.done()
