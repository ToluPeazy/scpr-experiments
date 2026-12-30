"""Solver performance for each SMT-LIB category.

Usage: python by_category.py archive ARCHIVE_FOLDER     (eight original solvers, saved answers and times)
       python by_category.py time [REPEATS] [SET:FAMILY ...]   (HiGHS and the SMT solvers)
       python by_category.py quality [SET:FAMILY ...]          (greedy, repaired greedy and MaxSAT)

SET is maple or cvc5. Each mode writes by_category_MODE.json to results/, or to FOLDER with `--out FOLDER`; naming families replaces only those rows.
"""

from __future__ import annotations

import ast
import csv
import gzip
import json
import random
import sys
import tempfile
import time
from collections import Counter, defaultdict
from pathlib import Path
from statistics import median

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(HERE.parent / "01_maple_set"))

from prepare import field  # noqa: E402

from scpr import Instance, engines, reduce_instance, smtlib  # noqa: E402
from scpr.audit import verdict  # noqa: E402
from scpr.experiment import out_folder  # noqa: E402
from scpr.runner import environment  # noqa: E402
from scpr.solvers import compact_ip, greedy, z3_solvers  # noqa: E402

FAMILY = {f"QF_NRA_{k}": v for k, v in {
    1: "UltimateAutomizer", 2: "zankl", 3: "meti-tarski", 4: "LassoRanker", 5: "kissing", 6: "hycomp", 7: "hong",
    8: "20240407-pPDA-Chiari-Pontiggia-Winkler", 9: "20220314-Uncu", 10: "20211101-Geogebra", 11: "20200911-Pine",
    12: "20180501-Economics-Mulligan", 13: "20170501-Heizmann-UltimateInvariantSynthesis", 14: "20161105-Sturm-MGC",
    15: "20161105-Sturm-MBO", 16: "2019-ezsmt"}.items()}


def maple() -> dict[str, list[Instance]]:
    out = defaultdict(list)
    for line in open(ROOT / "data" / "smt" / "maple_set.jsonl"):
        r = json.loads(line)
        out[FAMILY[r["domain"]]].append(Instance.build(r["pairs"], r["universe"], r["reasons"]))
    return out


def recorded() -> dict[str, list[Instance]]:
    """The first ten files of each family, and the extension to up to 100 files in the families that gave little."""
    out = defaultdict(list)
    for name in ("first/instances.jsonl.gz", "extension/instances.jsonl.gz"):
        path = ROOT / "data" / "smt" / "cvc5_set" / name
        if path.exists():
            with gzip.open(path, "rt") as f:
                for line in f:
                    r = json.loads(line)
                    out[r["file"].split("/")[0]].append(Instance.build([(range(a, b + 1), q) for a, b, q in r["pairs"]]))
    return out


def archive(folder: str) -> None:
    root = Path(folder) / "CDCAC"
    out, known = {}, {}
    for d in sorted((root / "Data" / "CDCAC_SCPR_Files").iterdir(), key=lambda p: p.parts):
        saved = root / "Results" / "CDCAC_SCPR_Results" / "Initial Results" / f"CDCAC_SCPR_Benchmark_{d.name}.csv"
        with open(saved, encoding="utf-8-sig", newline="") as fh:
            rows = [r for r in csv.DictReader(fh) if r["Dataset"].startswith("SCPR Data")]
        solvers = {c: c.replace(" Algorithm", "") + " Time" if c in ("Greedy Algorithm", "MLSES_CC Algorithm") else c + " Time"
                   for c in ("Linear Programming", "SAT Solver", "Partial MaxSAT", "Greedy Algorithm", "MLSES_CC Algorithm",
                             "Genetic Algorithm", "Simulated Annealing", "Particle Swarm Optimisation")}
        seen, secs = defaultdict(Counter), defaultdict(list)
        for path, row in zip(sorted(d.glob("*.txt"), key=lambda p: p.parts), rows, strict=True):
            u, r, e = (field(path.read_text(), n) for n in "URE")
            inst = Instance.build(e, u, r)
            key = (frozenset(u), frozenset(r), frozenset((frozenset(a), frozenset(q)) for a, q in e))
            if key not in known:
                known[key] = len(compact_ip.solve(inst).selected)
            for s in solvers:
                seen[s][verdict(inst, ast.literal_eval(row[s]), known[key])] += 1
                secs[s].append(float(row[solvers[s]]))
        out[FAMILY[d.name]] = {"instances": len(rows), "solvers": {
            s: {**seen[s], "mean_s": sum(secs[s]) / len(rows), "median_s": median(secs[s])} for s in solvers}}
    (RESULTS / "by_category_archive.json").write_text(json.dumps(out, indent=1) + "\n")


def saved(name: str, start: dict) -> dict:
    path = RESULTS / f"by_category_{name}.json"
    return json.loads(path.read_text()) if path.exists() else start


def quality(only=()) -> None:
    methods = {"greedy": greedy.solve, "greedy_repaired": greedy.solve_pairs, "maxsat": z3_solvers.solve_maxsat}
    out = saved("quality", {})
    for name, load in (("maple", maple), ("cvc5", recorded)):
        out.setdefault(name, {})
        for fam, instances in sorted(load().items(), key=lambda x: len(x[1])):
            if only and f"{name}:{fam}" not in only:
                continue
            row = {m: Counter(seconds=0.0, excess=0) for m in methods}
            for i in instances:
                red = reduce_instance(i)
                best = len(red.fixed) + (len(compact_ip.solve(red.residual).selected) if red.residual.universe else 0)
                for m, solve in methods.items():
                    t = time.perf_counter()
                    answer = solve(i).selected
                    row[m]["seconds"] += time.perf_counter() - t
                    v = verdict(i, (len(answer), answer), best)
                    row[m][v] += 1
                    if v == "larger":
                        row[m]["excess"] += len(answer) - best
            out[name][fam] = {"instances": len(instances), **row}
            print(name, fam, json.dumps(out[name][fam]), flush=True)
            (RESULTS / "by_category_quality.json").write_text(json.dumps(out, indent=1) + "\n")


def timing(repeats: int, only=()) -> None:
    target = RESULTS / "by_category_time.json"
    out = saved("time", {"environment": environment(), "solvers": engines.needed(), "repeats": repeats, "batch": engines.BATCH, "sets": {}})
    with tempfile.TemporaryDirectory() as tmp:
        empty = Path(tmp) / "empty.smt2"
        empty.write_text(smtlib.batch([]))
        start = {n: median(engines.solve(n, empty, 60)[1] for _ in range(7)) for n in out["solvers"]}
        for name, load in (("maple", maple), ("cvc5", recorded)):
            sets = out["sets"].setdefault(name, {})
            for fam, instances in sorted(load().items(), key=lambda x: len(x[1])):
                random.Random(1).shuffle(instances)
                if only and f"{name}:{fam}" not in only:
                    continue
                row = sets[fam] = {"instances": len(instances)}
                seconds = []
                for _ in range(repeats):
                    t = time.perf_counter()
                    red = [reduce_instance(i) for i in instances]
                    seconds.append(time.perf_counter() - t)
                row["reduction_s"] = median(seconds)
                row["settled"] = sum(not r.residual.universe for r in red)
                best = [len(compact_ip.solve(i).selected) for i in instances]
                for cond in ("none", "both"):
                    items = list(zip(instances, best)) if cond == "none" else [
                        (r.residual, k - len(r.fixed)) for r, k in zip(red, best) if r.residual.universe]
                    res = {n: median(engines.prove(n, items, Path(tmp), start[n]) for _ in range(repeats)) if items else 0.0
                           for n in out["solvers"]}
                    seconds = []
                    for _ in range(repeats if items else 0):
                        t = time.perf_counter()
                        sizes = [len(compact_ip.solve(i).selected) for i, _ in items]
                        seconds.append(time.perf_counter() - t)
                        assert sizes == [k for _, k in items]
                    res["highs"] = median(seconds) if items else 0.0
                    row[cond] = res
                print(name, fam, json.dumps(row), flush=True)
                target.write_text(json.dumps(out, indent=1) + "\n")


if __name__ == "__main__":
    RESULTS = out_folder(__file__)
    mode = sys.argv[1]
    if mode == "archive":
        archive(sys.argv[2])
    elif mode == "quality":
        quality(sys.argv[2:])
    else:
        timing(int(sys.argv[2]) if len(sys.argv) > 2 else 3, sys.argv[3:])
