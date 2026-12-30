"""SMT solvers and HiGHS on larger generated instances, with and without the reduction.

Usage: python run_scaling.py [--reps N] [--limit SECONDS] [--out FOLDER]

Nobody is told the optimum. HiGHS solves the compact integer program. Each SMT solver starts from a greedy cover
and asks for one reason fewer until the answer is unsat, which proves the last cover optimal. Times include the
reduction, the greedy start and every solver start-up. These instances are generated; they are not CDCAC data.
"""

from __future__ import annotations

import argparse
import json
import random
import tempfile
import time
from pathlib import Path

from scpr import Instance, engines, reduce_instance, run, smtlib
from scpr.experiment import out_folder
from scpr.generators.planted import planted
from scpr.runner import environment
from scpr.solvers.greedy import solve_pairs

SIZES = ((80, 28, 220), (100, 32, 260), (120, 35, 300), (140, 38, 360))
DOMINATED = 0.35


def descend(name: str, inst: Instance, limit_s: float, folder: Path) -> tuple[int | None, float, int]:
    """Optimum (None at the limit), seconds, number of queries."""
    start = time.perf_counter()
    k, asked = len(solve_pairs(inst).selected), 0
    while (left := limit_s - (time.perf_counter() - start)) > 0:
        path = folder / f"{name}.smt2"
        path.write_text(smtlib.query(inst, k - 1, "unknown"))
        answer, _ = engines.solve(name, path, left)
        asked += 1
        if answer == ["unsat"]:
            return k, time.perf_counter() - start, asked
        if answer != ["sat"]:
            break
        k -= 1
    return None, limit_s, asked


def main() -> None:
    folder = out_folder(__file__)
    ap = argparse.ArgumentParser()
    ap.add_argument("--reps", type=int, default=5)
    ap.add_argument("--limit", type=float, default=60.0)
    args = ap.parse_args()
    out = folder / "scaling.jsonl"
    done = set()          # an interrupted run carries on where it stopped
    if out.exists():
        done = {(tuple(r["size"]), r["rep"], r["reduced"]) for r in map(json.loads, out.read_text().splitlines())
                if r["engine"] == list(engines.needed())[-1]}
    with tempfile.TemporaryDirectory() as tmp:
        for size in SIZES:
            for rep in range(args.reps):
                inst = planted(random.Random(f"{size}-{rep}"), *size, DOMINATED)
                found = set()
                for reduced in (False, True):
                    if (size, rep, reduced) in done:
                        continue
                    t0 = time.perf_counter()
                    red = reduce_instance(inst) if reduced else None
                    spent = time.perf_counter() - t0
                    target, fixed = (red.residual, len(red.fixed)) if red else (inst, 0)
                    rows = []
                    rec = run(target, "compact_ip", limit_s=args.limit)
                    ok = rec.status == "optimal"
                    rows.append(("highs", int(rec.cost) if ok else None, rec.solve_s if ok else args.limit, 1))
                    rows += [(n, *descend(n, target, args.limit, Path(tmp))) for n in engines.needed()]
                    for name, k, seconds, asked in rows:
                        best = None if k is None else k + fixed
                        found.add(best)
                        row = {"size": size, "rep": rep, "engine": name, "reduced": reduced, "optimum": best,
                               "seconds": round(seconds + spent, 4), "queries": asked, "pairs": len(target.pairs),
                               "limit_s": args.limit, "environment": environment(), "solvers": engines.needed()}
                        with open(out, "a") as fh:
                            fh.write(json.dumps(row) + "\n")
                        print(size, rep, name, "reduced" if reduced else "whole", best, row["seconds"], flush=True)
                if len(found - {None}) > 1:
                    raise SystemExit(f"solvers disagree on {size} rep {rep}: {found}")


if __name__ == "__main__":
    main()
