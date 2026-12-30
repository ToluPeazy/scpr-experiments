"""Does the reduction still help once HiGHS applies its own presolve?

60 generated instances (six settings, ten repetitions), three solver seeds and four conditions: 720 runs. Every
condition is timed in the same way: the reduction, building the model and solving. u is binary, as in the paper.

Usage: python run_presolve.py [REPETITIONS] [--out FOLDER]          writes runs.csv
       python run_presolve.py --summary [--out FOLDER]              reads runs.csv

Repetitions 0 to 2 are the instances of the first version of the paper (first_version.py): `generate` is the same.
"""

from __future__ import annotations

import csv
import math
import random
import sys
import time

import numpy as np

from scpr.experiment import out_folder

SETTINGS = [(120, 35, 300, .15), (120, 35, 300, .35), (120, 35, 300, .55), (150, 40, 400, .35), (150, 40, 400, .55),
            (140, 38, 360, .25)]
CONDITIONS = ["presolve", "rule1", "rule2", "both"]
FIELDS = "model nU nR nE d rep seed cond obj status nodes reduce_s total_s pairs fired".split()


def generate(nu, nr, ne, rmin, rmax, rng, dominated):
    reasons = list(range(nr))
    blocks = max(2, max(3, min(nu // 20, nr // max(1, rmax))))
    order = list(range(nu))
    rng.shuffle(order)
    step, pairs = max(rmax, nr // blocks), []
    for b, block in enumerate(order[i::blocks] for i in range(blocks)):         # a planted cover
        if not block:
            continue
        pool = [reasons[((b * step) % nr + t) % nr] for t in range(step)]
        k = rng.randint(rmin, min(rmax, len(pool)))
        pairs.append((set(block), set(rng.sample(pool, k))))
    fill = max(0, ne - len(pairs))
    n_dom = int(fill * dominated)
    for _ in range(fill - n_dom):
        size = max(1, min(nu, int(abs(rng.gauss(nu * 0.03, nu * 0.02))) + 1))
        a = set(rng.sample(list(range(nu)), size))
        k = rng.randint(rmin, rmax)
        pairs.append((a, set(rng.sample(reasons, min(k, nr)))))
    for _ in range(n_dom):
        a, r = pairs[rng.randrange(len(pairs))]
        a2 = set(rng.sample(sorted(a), rng.randint(1, len(a)))) if len(a) > 1 else set(a)
        extra = [x for x in reasons if x not in r]
        add = rng.randint(0, min(2, len(extra)))
        pairs.append((a2, set(r) | set(rng.sample(extra, add)) if add else set(r)))
    rng.shuffle(pairs)
    return set(range(nu)), pairs


def instance(setting, rep):
    nu, nr, ne, d = setting
    return generate(nu, nr, ne, 2, 3, random.Random(20260809 + hash((nu, d, rep)) % 100000), d)


def rule1(universe, pairs):
    u, pairs, fixed, fired = set(universe), [(set(a), set(r)) for a, r in pairs], set(), 0
    while True:
        where: dict = {}
        for i, (a, _) in enumerate(pairs):
            for x in a:
                where.setdefault(x, []).append(i)
        only = next((v[0] for x, v in where.items() if x in u and len(v) == 1), None)
        if only is None:
            return u, pairs, fixed, fired
        a, r = pairs.pop(only)
        fixed |= r
        u -= a
        fired += 1
        pairs = [(a, r - fixed) for a, r in pairs]
        for a, r in pairs:
            if not r:
                u -= a
        pairs = [(a & u, r) for a, r in pairs if r and a & u]


def rule2(pairs):
    keep: list = []
    for a, r in sorted(pairs, key=lambda p: (-len(p[0]), len(p[1]))):
        if not any(a <= b and s <= r for b, s in keep):
            keep.append((a, r))
    return keep


def solve(universe, pairs, seed, limit=180.0):
    import highspy
    if not universe:
        return 0, "optimal", 0
    names = sorted(set().union(*(r for _, r in pairs)))
    at, nr, ne = {r: k for k, r in enumerate(names)}, len(names), len(pairs)
    n, h = nr + ne, highspy.Highs()
    for key, value in {"output_flag": False, "threads": 1, "random_seed": seed, "time_limit": limit, "mip_rel_gap": 0.0}.items():
        h.setOptionValue(key, value)
    index = np.arange(n, dtype=np.int32)
    h.addVars(n, np.zeros(n), np.ones(n))
    h.changeColsCost(n, index, np.r_[np.ones(nr), np.zeros(ne)])
    h.changeColsIntegrality(n, index, np.array([highspy.HighsVarType.kInteger] * n))
    where: dict = {}
    for i, (a, _) in enumerate(pairs):
        for x in a:
            where.setdefault(x, []).append(i)
    start, cols, vals, low, high = [], [], [], [], []
    for x in sorted(universe):
        start.append(len(cols))
        cols += [nr + i for i in where[x]]
        vals += [1.0] * len(where[x])
        low.append(1.0)
        high.append(highspy.kHighsInf)
    for i, (_, r) in enumerate(pairs):
        for x in sorted(r):
            start.append(len(cols))
            cols += [nr + i, at[x]]
            vals += [1.0, -1.0]
            low.append(-highspy.kHighsInf)
            high.append(0.0)
    h.addRows(len(low), np.array(low), np.array(high), len(cols), np.array(start, dtype=np.int32),
              np.array(cols, dtype=np.int32), np.array(vals))
    h.run()
    done = "Optimal" in str(h.getModelStatus())
    return (round(h.getObjectiveValue()) if done else None), ("optimal" if done else "time limit"), \
        int(h.getInfo().mip_node_count)


def run(universe, pairs, condition, seed):
    t0, u, e, fixed, fired = time.perf_counter(), set(universe), pairs, set(), 0
    if condition in ("rule1", "both"):
        u, e, fixed, fired = rule1(universe, pairs)
    if condition in ("rule2", "both"):
        e = rule2(e)
    t1 = time.perf_counter()
    value, status, nodes = solve(u, e, seed)
    t2 = time.perf_counter()
    return {"obj": None if value is None else value + len(fixed), "status": status, "nodes": nodes,
            "reduce_s": round(t1 - t0, 5), "total_s": round(t2 - t0, 5), "pairs": len(e), "fired": fired}


def main(out: str, reps: int = 10) -> None:
    with open(out, "w", newline="") as fh:
        w = csv.DictWriter(fh, FIELDS)
        w.writeheader()
        for rep in range(reps):
            for nu, nr, ne, d in SETTINGS:
                universe, pairs = instance((nu, nr, ne, d), rep)
                for seed in (1, 2, 3):
                    order = CONDITIONS[:]
                    random.Random(f"binary_u{rep}{nu}{d}{seed}").shuffle(order)
                    for c in order:
                        w.writerow({"model": "binary_u", "nU": nu, "nR": nr, "nE": ne, "d": d, "rep": rep, "seed": seed,
                                    "cond": c, **run(universe, pairs, c, seed)})
                        fh.flush()
            print("repetition", rep, "done", flush=True)


def summary(path: str) -> None:
    rows = [r for r in csv.DictReader(open(path)) if r["model"] == "binary_u"]
    key = lambda r: (r["nU"], r["d"], r["rep"])  # noqa: E731
    time_ = {(*key(r), r["seed"], r["cond"]): float(r["total_s"]) for r in rows}
    values: dict = {}
    for r in rows:
        values.setdefault(key(r), set()).add(r["obj"])
    print(len(rows), "runs,", len(values), "instances,", sum(r["status"] == "optimal" for r in rows), "optimal,",
          sum(len(v) > 1 for v in values.values()), "with more than one optimum")
    for c in CONDITIONS[1:]:
        ratio = [time_[(*k[:-1], "presolve")] / t for k, t in time_.items() if k[-1] == c]
        print(f"{c}: {sum(x > 1 for x in ratio)}/{len(ratio)} faster than presolve alone, geometric mean "
              f"{math.exp(sum(map(math.log, ratio)) / len(ratio)):.2f}, range {min(ratio):.2f} to {max(ratio):.1f}")


if __name__ == "__main__":
    table = str(out_folder(__file__) / "runs.csv")
    if "--summary" in sys.argv:
        summary(table)
    else:
        main(table, *(int(x) for x in sys.argv[1:2]))
