"""Rerun of the grid-search study on the archived instances with exact solvers.

For each archived instance: compact integer program (HiGHS), SAT and partial MaxSAT (Z3), each with and without
the reduction. One process per run, stopped 60 seconds after the instance is in memory, so the limit covers the
reduction, building the model and solving. A run counts as solved only if the solver proves optimality inside
the limit and the reasons it returns cover every element of the original instance.

Usage: python run_grid.py GRID_FOLDER [--repeat-killed] [--limit SECONDS] [--out FOLDER]

GRID_FOLDER is what pack_grid.py wrote. Results go to runs.csv, one line per run as it ends; started again, the script
skips the runs that are already there. Several runs share the memory, so a large one can be killed. --repeat-killed
runs those again, one at a time, and writes repeats.csv.
"""

from __future__ import annotations

import argparse
import csv
import json
import multiprocessing as mp
import os
import time
import zipfile

for v in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(v, "1")
import numpy as np  # noqa: E402

from scpr.experiment import out_folder  # noqa: E402
from scpr.matrix import SOLVERS, load, reduce  # noqa: E402

FIELDS = ["name", "published", "U", "R", "E", "solver", "reduced", "status", "value", "covers", "seconds",
          "reduce_seconds", "U_left", "R_left", "E_left", "fixed", "rule1_fired"]


def child(conn, blob, solver, reduced, limit):
    a, b = load(blob)
    conn.send("go")
    t, out = time.perf_counter(), {}
    aa, bb, fixed = a, b, np.zeros(b.shape[1], bool)
    if reduced:
        aa, bb, fixed, out["rule1_fired"] = reduce(a, b)
        out["reduce_seconds"] = round(time.perf_counter() - t, 4)
    used = bb.any(0)
    out.update(U_left=aa.shape[1], R_left=int(used.sum()), E_left=len(bb), fixed=int(fixed.sum()))
    chosen = fixed.copy()
    if aa.shape[1]:
        x = SOLVERS[solver](aa, bb[:, used], limit - (time.perf_counter() - t))
        if x is None:
            conn.send({**out, "status": "not solved", "seconds": round(time.perf_counter() - t, 4)})
            return
        chosen[np.nonzero(used)[0][x]] = True
    out["seconds"] = round(time.perf_counter() - t, 4)
    covers = bool(a[~(b & ~chosen).any(1)].any(0).all())
    conn.send({**out, "status": "solved" if covers else "wrong", "covers": covers, "value": int(chosen.sum())})


def run(blob, solver, reduced, limit):
    here, there = mp.Pipe()
    p = mp.Process(target=child, args=(there, blob, solver, reduced, limit))
    p.start()
    there.close()
    try:
        here.recv()
        out = here.recv() if here.poll(limit + 0.5) else {"status": "timeout"}
    except EOFError:
        out = {"status": "died"}
    p.kill()
    p.join()
    if out["status"] == "solved" and out["seconds"] > limit:
        out["status"] = "timeout"
    return out


def job(args):
    name, blob, meta, solver, reduced, limit = args
    return {"name": name, "published": meta["published"], **dict(zip("URE", meta["header"])), "solver": solver,
            "reduced": reduced, **run(blob, solver, reduced, limit)}


def instances(folder: str):
    info = json.load(open(os.path.join(folder, "info.json")))
    where = {}
    for f in sorted(os.listdir(folder)):
        if f.endswith(".zip"):
            z = zipfile.ZipFile(os.path.join(folder, f))
            where.update({n[:-4]: z for n in z.namelist()})
    return info, where


def repeat_killed(folder: str, results: str, runs: str, limit: float = 60.0) -> None:
    info, where = instances(folder)
    if not os.path.exists(results):
        csv.DictWriter(open(results, "w", newline=""), FIELDS).writeheader()
    done = {(r["name"], r["solver"], r["reduced"]) for r in csv.DictReader(open(results))}
    for r in csv.DictReader(open(runs)):
        n = r["name"]
        if r["status"] == "died" and (n, r["solver"], r["reduced"]) not in done:
            _write(results, [job((n, where[n].read(n + ".npz"), info[n], r["solver"], r["reduced"] == "True", limit))])


def main(folder: str, results: str, limit: float = 60.0, small: int = 4_000_000, workers: int = 2) -> None:
    from concurrent.futures import ThreadPoolExecutor
    info, where = instances(folder)
    done = set()
    if os.path.exists(results):
        done = {(r["name"], r["solver"], r["reduced"]) for r in csv.DictReader(open(results))}
    else:
        csv.DictWriter(open(results, "w", newline=""), FIELDS).writeheader()
    cells = {n: (lambda h: h[2] * (h[0] + h[1]))(info[n]["header"]) for n in info}
    for published in (True, False):
        names = sorted((n for n in info if info[n]["published"] == published and not info[n]["uncovered"]),
                       key=lambda n: (cells[n], n))
        for big in (False, True):
            todo = [(n, s, r) for n in names if (cells[n] > small) == big for s in SOLVERS for r in (False, True)
                    if (n, s, str(r)) not in done]
            jobs = ((n, where[n].read(n + ".npz"), info[n], s, r, limit) for n, s, r in todo)
            with ThreadPoolExecutor(1 if big else workers) as pool:
                batch, k = [], 0
                for j in jobs:
                    batch.append(j)
                    if len(batch) == 12:
                        k += _write(results, pool.map(job, batch))
                        batch = []
                k += _write(results, pool.map(job, batch))
            print("published" if published else "rest", "large" if big else "small", "runs", k,
                  time.strftime("%H:%M"), flush=True)


def _write(results, rows) -> int:
    k = 0
    for r in rows:
        with open(results, "a", newline="") as f:
            csv.DictWriter(f, FIELDS).writerow(r)
        k += 1
    return k


if __name__ == "__main__":
    folder = out_folder(__file__)
    ap = argparse.ArgumentParser()
    ap.add_argument("grid")
    ap.add_argument("--repeat-killed", action="store_true")
    ap.add_argument("--limit", type=float, default=60.0)
    args = ap.parse_args()
    if args.repeat_killed:
        repeat_killed(args.grid, str(folder / "repeats.csv"), str(folder / "runs.csv"), args.limit)
    else:
        main(args.grid, str(folder / "runs.csv"), args.limit)
