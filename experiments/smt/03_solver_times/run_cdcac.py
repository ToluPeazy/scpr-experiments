"""How much does the reduction save each SMT solver on the CDCAC instances?

Usage: python run_cdcac.py [--repeats N] [--out FOLDER]

Each instance gives two queries whose answers prove the optimum: a cover of size k exists, and one of size k - 1
does not. A solver process answers 50 instances and is then restarted, because cvc5 slows down as one process
answers more of them. The time of an empty script is subtracted for each start, and the time of the reduction (in Python) is reported beside it. HiGHS solves each instance directly, model building included.
An answer that differs from the known optimum stops the run.
"""

from __future__ import annotations

import argparse
import json
import tempfile
import time
from pathlib import Path
from statistics import median

from scpr import Instance, engines, reduce_instance, smtlib
from scpr.experiment import out_folder
from scpr.runner import environment
from scpr.solvers import compact_ip

HERE = Path(__file__).resolve().parent
DATA = HERE.parents[2] / "data" / "smt" / "maple_set.jsonl"
CONDITIONS = {"none": None, "rule1": {"rule2": False}, "rule2": {"rule1": False}, "both": {}}


def load() -> list[Instance]:
    rows = [json.loads(ln) for ln in DATA.read_text().splitlines()]
    return [Instance.build(r["pairs"], r["universe"], r["reasons"], name=f"{r['domain']}/{r['file']}") for r in rows]


def main() -> None:
    folder = out_folder(__file__)
    ap = argparse.ArgumentParser()
    ap.add_argument("--repeats", type=int, default=10)
    args = ap.parse_args()
    instances = load()
    best = [len(compact_ip.solve(i).selected) for i in instances]
    out = {"instances": len(instances), "repeats": args.repeats, "batch": engines.BATCH, "environment": environment(),
           "solvers": engines.needed(), "conditions": {}}
    with tempfile.TemporaryDirectory() as tmp:
        empty = Path(tmp) / "empty.smt2"
        empty.write_text(smtlib.batch([]))
        start = {n: median(engines.solve(n, empty, 60)[1] for _ in range(args.repeats)) for n in out["solvers"]}
        for cond, rules in CONDITIONS.items():
            items, reduce_s = [], []
            for _ in range(args.repeats if rules is not None else 0):
                t0 = time.perf_counter()
                for i in instances:
                    reduce_instance(i, **rules)
                reduce_s.append(time.perf_counter() - t0)
            for i, k in zip(instances, best):
                if rules is not None:
                    red = reduce_instance(i, **rules)
                    i, k = red.residual, k - len(red.fixed)
                if i.universe:
                    items.append((i, k))
            row = {"left_to_solve": len(items), "pairs_left": sum(len(i.pairs) for i, _ in items),
                   "reduction_s": median(reduce_s) if reduce_s else 0.0, "solver_s": {}}
            for n in out["solvers"]:
                row["solver_s"][n] = median(engines.prove(n, items, Path(tmp), start[n]) for _ in range(args.repeats))
            seconds = []
            for _ in range(args.repeats):
                t0 = time.perf_counter()
                sizes = [len(compact_ip.solve(i).selected) for i, _ in items]
                seconds.append(time.perf_counter() - t0)
                if sizes != [k for _, k in items]:
                    raise SystemExit(f"HiGHS disagrees with the known optimum under '{cond}'")
            row["solver_s"]["highs"] = median(seconds)
            out["conditions"][cond] = row
            print(cond, json.dumps(row), flush=True)
    (folder / "times.json").write_text(json.dumps(out, indent=1) + "\n")


if __name__ == "__main__":
    main()
