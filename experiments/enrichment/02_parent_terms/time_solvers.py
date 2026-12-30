"""Time CP-SAT and HiGHS on the four enrichment instances, with and without the reduction.

Usage: python time_solvers.py [--repeats 3] [--limit 1800] [--limit-whole 600] [--lists colitis ...]
                              [--out FOLDER]

Writes times.jsonl, one line per run as it ends; started again, it skips the runs that are there. Runs follow one
another, each in a process of its own, so a run that needs too much memory stops alone and is recorded as `died`.
`seconds` covers the reduction, building the model and solving it. The reduction is Rules 1 and 2, the bound and the
merging of genes, as in solve.py. Without it the model has one variable for each other gene, and each run is made once.
Needs ortools.
"""

from __future__ import annotations

import argparse
import json
import multiprocessing as mp
import platform
import time

import solve

from scpr import go
from scpr.experiment import out_folder

SOLVERS = ("CP-SAT", "HiGHS")


def child(conn, name: str, solver: str, reduce: bool, limit: float) -> None:
    (_, inst, _), = solve.instances([name])
    pairs = {i: (p.covers, p.reasons) for i, p in enumerate(inst.pairs)}
    start = time.perf_counter()
    if solver == "CP-SAT":
        status, chosen, _ = solve.cp_sat(pairs, inst.universe, 0, limit, reduce=reduce)
        proved = status == "OPTIMAL"
    else:
        proved, _, _, chosen, _ = go.solve(pairs, inst.universe, limit=limit, reduce=reduce)
    seconds = time.perf_counter() - start
    assert frozenset().union(*(pairs[k][0] for k in chosen)) == inst.universe, "not a cover"
    conn.send({"status": "optimal" if proved else "time limit", "seconds": round(seconds, 2),
               "other_genes": len(frozenset().union(*(pairs[k][1] for k in chosen))), "chosen_terms": len(chosen)})


def run(name: str, solver: str, reduce: bool, limit: float) -> dict:
    here, there = mp.Pipe(duplex=False)
    p = mp.get_context("spawn").Process(target=child, args=(there, name, solver, reduce, limit))
    p.start()
    there.close()
    try:
        out = here.recv() if here.poll(2 * limit + 600) else {"status": "stopped"}
    except EOFError:
        out = {"status": "died"}
    p.kill()
    p.join()
    return out


def main() -> None:
    folder = out_folder(__file__)
    ap = argparse.ArgumentParser()
    ap.add_argument("--repeats", type=int, default=3)
    ap.add_argument("--limit", type=float, default=1800)
    ap.add_argument("--limit-whole", type=float, default=600)
    ap.add_argument("--lists", nargs="*")
    args = ap.parse_args()
    path = folder / "times.jsonl"
    done = [json.loads(ln) for ln in path.read_text().splitlines()] if path.exists() else []
    seen = {(r["list"], r["solver"], r["reduced"], r["repeat"]) for r in done}
    plan = [(True, k, args.limit) for k in range(args.repeats)] + [(False, 0, args.limit_whole)]
    for reduce, repeat, limit in plan:
        for name in args.lists or go.gene_lists():
            for solver in SOLVERS:
                if (name, solver, reduce, repeat) in seen:
                    continue
                row = {"list": name, "solver": solver, "reduced": reduce, "repeat": repeat, "limit": limit,
                       **run(name, solver, reduce, limit), "ended": time.strftime("%Y-%m-%d %H:%M:%S"),
                       "machine": platform.platform()}
                with open(path, "a") as fh:
                    fh.write(json.dumps(row) + "\n")
                print(row, flush=True)


if __name__ == "__main__":
    main()
