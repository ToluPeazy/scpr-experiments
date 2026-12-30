#!/usr/bin/env python3
"""Beasley reduction versus MIP presolve: a controlled experiment.

This script reproduces the experiment reported in Section 9.3 of the
foundational SCPR paper. It answers the question posed by the Discrete
Optimization reviewer of the SMT manuscript: does the generalised Beasley
reduction do anything that a modern solver's presolve does not already do?

Four conditions are compared per instance:

    (a) presolve       solver presolve alone
    (b) rule1          Rule 1 (unique coverage), then presolve
    (c) rule2          Rule 2 (dominance), then presolve
    (d) both           both rules, then presolve

All timings are wall-clock and INCLUDE the runtime of the reduction itself, so
a rule that costs more than it saves shows up as a loss. Every condition solves
the same lean binary integer program (Proposition 2 of the paper), so any
difference is attributable to the reduction and not to the model.

Usage
-----
    python presolve_vs_beasley.py --quick          # smoke test, ~2 minutes
    python presolve_vs_beasley.py                  # full grid
    python presolve_vs_beasley.py --analyse out.json

Requires: numpy, highspy.  (pip install numpy highspy)
"""

from __future__ import annotations

import argparse
import json
import random
import statistics
import sys
import time
from dataclasses import dataclass

import numpy as np

try:
    import highspy
except ImportError:                                          # pragma: no cover
    sys.exit("highspy is required: pip install highspy")


# =====================================================================
# Instance representation
# =====================================================================

@dataclass
class Instance:
    """An SCPR instance: universe U, reasons R, pairs (A_i, R_i)."""
    U: list
    R: list
    E: list                       # list of (set, set)

    @property
    def sizes(self):
        return len(self.U), len(self.R), len(self.E)


def is_feasible(inst: Instance, chosen) -> bool:
    """Do the pairs activated by `chosen` cover the universe?"""
    chosen = set(chosen)
    covered = set()
    for A_i, R_i in inst.E:
        if R_i <= chosen:
            covered |= A_i
    return set(inst.U) <= covered


# =====================================================================
# Instance generation
# =====================================================================
#
# Two design requirements drove this generator, both learned the hard way.
#
# 1. The optimum must be non-trivial. A first attempt drew covering sets whose
#    sizes were uniform on 1..|U|, giving sets averaging half the universe;
#    two or three pairs then covered everything, optima were 2, and every
#    condition finished in milliseconds. Nothing can be measured there. We
#    therefore plant a cover whose blocks draw reasons from DISJOINT slices of
#    R, so the optimum grows with the number of blocks.
#
# 2. Dominance must actually be present. Uniformly random pairs almost never
#    dominate one another: on a 400-pair instance Rule 2 removed exactly one
#    pair. Real CDCAC-derived instances are not like that -- related cells
#    recur with larger constraint labels. We therefore emit a controlled
#    fraction `dom_frac` of pairs as VARIANTS of existing pairs, with the
#    covering set shrunk and the reason set grown. That is precisely the
#    (A_i superset A_j, R_i subset R_j) shape Rule 2 targets, and sweeping
#    dom_frac lets us report Rule 2's value as a function of how much
#    dominance exists rather than at one arbitrary point.

def generate(nU, nR, nE, rmin, rmax, rng, dom_frac=0.35, nblocks=None) -> Instance:
    U = list(range(nU))
    R = list(range(nR))

    if nblocks is None:
        nblocks = max(3, min(nU // 20, nR // max(1, rmax)))
    nblocks = max(2, nblocks)

    perm = U[:]
    rng.shuffle(perm)
    blocks = [perm[i::nblocks] for i in range(nblocks)]

    slice_size = max(rmax, nR // nblocks)
    E = []
    for b, blk in enumerate(blocks):
        if not blk:
            continue
        lo = (b * slice_size) % nR
        pool = [R[(lo + t) % nR] for t in range(slice_size)]
        k = rng.randint(rmin, min(rmax, len(pool)))
        E.append((set(blk), set(rng.sample(pool, k))))

    n_fill = max(0, nE - len(E))
    n_dom = int(n_fill * dom_frac)

    for _ in range(n_fill - n_dom):
        size = max(1, min(nU, int(abs(rng.gauss(nU * 0.03, nU * 0.02))) + 1))
        A = set(rng.sample(U, size))
        k = rng.randint(rmin, rmax)
        E.append((A, set(rng.sample(R, min(k, nR)))))

    for _ in range(n_dom):
        if not E:
            break
        A, R_i = E[rng.randrange(len(E))]
        A2 = set(rng.sample(sorted(A), rng.randint(1, len(A)))) if len(A) > 1 else set(A)
        extra = [x for x in R if x not in R_i]
        add = rng.randint(0, min(2, len(extra)))
        R2 = set(R_i) | set(rng.sample(extra, add)) if add else set(R_i)
        E.append((A2, R2))

    rng.shuffle(E)
    return Instance(U, R, E)


# =====================================================================
# The generalised Beasley reduction
# =====================================================================

def rule1(inst: Instance):
    """Unique coverage, applied to a fixed point.

    If an element lies in exactly one covering set, that pair must be
    activated, so all of its reasons are forced.

    IMPORTANT -- the accounting trap. Once a reason is fixed it is FREE to
    every remaining pair. It must therefore be subtracted from the remaining
    reason sets and removed from the residual reason universe, or the residual
    solve pays for it a second time. Omitting this produced objectives of 5 and
    32 against true optima of 4 and 17 during development.

    Returns (reduced_instance, fixed_reasons, times_fired).
    """
    U = set(inst.U)
    E = [(set(A), set(R_i)) for A, R_i in inst.E]
    fixed, fired = set(), 0

    changed = True
    while changed:
        changed = False
        cover = {}
        for i, (A, _) in enumerate(E):
            for u in A:
                cover.setdefault(u, []).append(i)
        for u in list(U):
            owners = cover.get(u, [])
            if len(owners) == 1:
                i = owners[0]
                A, R_i = E[i]
                fixed |= R_i
                U -= A
                E.pop(i)
                E = [(A_j - A, R_j - fixed) for A_j, R_j in E]
                E = [(A_j, R_j) for A_j, R_j in E if A_j]
                fired += 1
                changed = True
                break

    R_rem = [x for x in inst.R if x not in fixed]
    return Instance(sorted(U), R_rem, E), fixed, fired


def rule2(inst: Instance):
    """Dominance.

    Pair j is dominated if some pair i has A_i superset of A_j and R_i subset
    of R_j: i covers at least as much for no more reasons. Duplicates are
    handled by keeping the lowest-indexed representative, otherwise mutually
    dominating identical pairs would remove each other.

    Returns (reduced_instance, pairs_removed).
    """
    E = [(set(A), set(R_i)) for A, R_i in inst.E]
    n = len(E)
    order = sorted(range(n), key=lambda i: -len(E[i][0]))
    remove = set()

    for j in order:
        if j in remove:
            continue
        A_j, R_j = E[j]
        for i in order:
            if i == j or i in remove:
                continue
            A_i, R_i = E[i]
            if len(A_i) < len(A_j):
                break                      # ordered by |A| descending
            if A_i >= A_j and R_i <= R_j:
                if A_i == A_j and R_i == R_j and i > j:
                    continue               # keep the first of a duplicate class
                remove.add(j)
                break

    kept = [E[i] for i in range(n) if i not in remove]
    return Instance(inst.U, inst.R, kept), len(remove)


# =====================================================================
# The integer program
# =====================================================================

def solve_ip(inst: Instance, offset=0, presolve=True, time_limit=180.0):
    """Solve the lean binary IP of Proposition 2 with HiGHS.

        min  sum_j y_j
        s.t. sum_{i : alpha in A_i} u_i >= 1     for all alpha in U
             u_i <= y_j                          for all i, j in R_i
             y binary, u continuous in [0,1]

    `offset` is added to the objective to account for reasons already fixed by
    Rule 1. Returns (objective, status, nodes, seconds).
    """
    if not inst.U:
        return offset, "optimal_trivial", 0, 0.0

    R_list = sorted(inst.R)
    idx_of = {r: k for k, r in enumerate(R_list)}
    nR, nE = len(R_list), len(inst.E)
    nvar = nR + nE

    h = highspy.Highs()
    h.setOptionValue("output_flag", False)
    h.setOptionValue("presolve", "on" if presolve else "off")
    h.setOptionValue("time_limit", time_limit)

    inf = highspy.kHighsInf
    h.addVars(nvar, np.zeros(nvar), np.ones(nvar))
    cost = np.zeros(nvar)
    cost[:nR] = 1.0
    h.changeColsCost(nvar, np.arange(nvar, dtype=np.int32), cost)
    integrality = np.array([highspy.HighsVarType.kInteger] * nR +
                           [highspy.HighsVarType.kContinuous] * nE)
    h.changeColsIntegrality(nvar, np.arange(nvar, dtype=np.int32), integrality)

    starts, idxs, vals, lo, up = [], [], [], [], []

    covers = {}
    for i, (A, _) in enumerate(inst.E):
        for u in A:
            covers.setdefault(u, []).append(i)
    for u in inst.U:
        owners = covers.get(u, [])
        if not owners:
            return None, "infeasible", 0, 0.0
        starts.append(len(idxs))
        for i in owners:
            idxs.append(nR + i)
            vals.append(1.0)
        lo.append(1.0)
        up.append(inf)

    for i, (_, R_i) in enumerate(inst.E):
        for r in R_i:
            if r not in idx_of:
                continue
            starts.append(len(idxs))
            idxs.extend([nR + i, idx_of[r]])
            vals.extend([1.0, -1.0])
            lo.append(-inf)
            up.append(0.0)

    h.addRows(len(lo), np.array(lo), np.array(up), len(idxs),
              np.array(starts, dtype=np.int32),
              np.array(idxs, dtype=np.int32), np.array(vals))

    t0 = time.perf_counter()
    h.run()
    elapsed = time.perf_counter() - t0

    status = str(h.getModelStatus())
    nodes = int(getattr(h.getInfo(), "mip_node_count", 0))
    if "Optimal" in status:
        return int(round(h.getObjectiveValue())) + offset, "optimal", nodes, elapsed
    return None, status, nodes, elapsed


# =====================================================================
# Conditions
# =====================================================================

def run_conditions(inst: Instance, time_limit: float) -> dict:
    out = {}

    t0 = time.perf_counter()
    obj, st, nd, solve_s = solve_ip(inst, 0, True, time_limit)
    out["a_presolve"] = dict(obj=obj, status=st, nodes=nd, reduce_s=0.0,
                             solve_s=solve_s, total_s=time.perf_counter() - t0,
                             pairs_after=len(inst.E))

    t0 = time.perf_counter()
    r1, fixed, fired = rule1(inst)
    red_s = time.perf_counter() - t0
    obj, st, nd, solve_s = solve_ip(r1, len(fixed), True, time_limit)
    out["b_rule1"] = dict(obj=obj, status=st, nodes=nd, reduce_s=red_s,
                          solve_s=solve_s, total_s=red_s + solve_s,
                          pairs_after=len(r1.E), rule1_fired=fired,
                          resolved_by_reduction=not r1.U)

    t0 = time.perf_counter()
    r2, removed = rule2(inst)
    red_s = time.perf_counter() - t0
    obj, st, nd, solve_s = solve_ip(r2, 0, True, time_limit)
    out["c_rule2"] = dict(obj=obj, status=st, nodes=nd, reduce_s=red_s,
                          solve_s=solve_s, total_s=red_s + solve_s,
                          pairs_after=len(r2.E), pairs_removed=removed)

    t0 = time.perf_counter()
    rb, fixed_b, fired_b = rule1(inst)
    rb, removed_b = rule2(rb)
    red_s = time.perf_counter() - t0
    obj, st, nd, solve_s = solve_ip(rb, len(fixed_b), True, time_limit)
    out["d_both"] = dict(obj=obj, status=st, nodes=nd, reduce_s=red_s,
                         solve_s=solve_s, total_s=red_s + solve_s,
                         pairs_after=len(rb.E), pairs_removed=removed_b,
                         rule1_fired=fired_b, resolved_by_reduction=not rb.U)
    return out


# =====================================================================
# Experiment driver
# =====================================================================
#
# Regimes sit on the empirically located hardness transition for this family,
# roughly |U| = 120-180. Below it every condition finishes in milliseconds;
# above it every condition exhausts the budget; only in between can the
# conditions be distinguished at all.

FULL_GRID = [
    dict(nU=120, nR=35, nE=300, rmin=2, rmax=3, dom_fracs=(0.15, 0.35, 0.55), reps=3),
    dict(nU=150, nR=40, nE=400, rmin=2, rmax=3, dom_fracs=(0.35, 0.55),       reps=3),
    dict(nU=140, nR=38, nE=360, rmin=2, rmax=3, dom_fracs=(0.25,),            reps=3),
]

QUICK_GRID = [
    dict(nU=120, nR=35, nE=300, rmin=2, rmax=3, dom_fracs=(0.35,), reps=2),
]


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--seed", type=int, default=20260809)
    ap.add_argument("--time-limit", type=float, default=180.0)
    ap.add_argument("--out", default="presolve_vs_beasley_results.json")
    ap.add_argument("--quick", action="store_true", help="short smoke-test grid")
    ap.add_argument("--analyse", metavar="RESULTS.json",
                    help="summarise an existing results file and exit")
    args = ap.parse_args(argv)

    if args.analyse:
        analyse(args.analyse)
        return 0

    grid = QUICK_GRID if args.quick else FULL_GRID
    results = []

    print(f"{'|U|':>4} {'d':>5} {'rep':>3} {'(a)':>8} {'(b)':>8} {'(c)':>8} "
          f"{'(d)':>8} {'rem':>5} {'r1':>3} {'obj':>5} {'agree':>6}", flush=True)

    for spec in grid:
        for d in spec["dom_fracs"]:
            for rep in range(spec["reps"]):
                rng = random.Random(args.seed + hash((spec["nU"], d, rep)) % 100000)
                inst = generate(spec["nU"], spec["nR"], spec["nE"],
                                spec["rmin"], spec["rmax"], rng, dom_frac=d)
                cond = run_conditions(inst, args.time_limit)

                objs = {c["obj"] for c in cond.values() if c["obj"] is not None}
                agree = len(objs) <= 1
                rec = dict(nU=spec["nU"], nR=spec["nR"], nE=spec["nE"],
                           dom_frac=d, rep=rep, pairs=len(inst.E),
                           conditions=cond, agree=agree,
                           objective=(objs.pop() if len(objs) == 1 else None))
                results.append(rec)

                print(f"{spec['nU']:4d} {d:5.2f} {rep:3d} "
                      f"{cond['a_presolve']['total_s']:8.2f} "
                      f"{cond['b_rule1']['total_s']:8.2f} "
                      f"{cond['c_rule2']['total_s']:8.2f} "
                      f"{cond['d_both']['total_s']:8.2f} "
                      f"{cond['c_rule2']['pairs_removed']:5d} "
                      f"{cond['b_rule1']['rule1_fired']:3d} "
                      f"{str(rec['objective']):>5} {str(agree):>6}", flush=True)

                with open(args.out, "w") as fh:
                    json.dump(dict(seed=args.seed, time_limit=args.time_limit,
                                   results=results), fh, indent=1)

    print(f"\nwrote {args.out}")
    analyse(args.out)
    return 0


def analyse(path):
    with open(path) as fh:
        data = json.load(fh)
    rows = data["results"]
    if not rows:
        print("no results")
        return

    print("\n" + "=" * 68)
    print("SUMMARY")
    print("=" * 68)

    done = [r for r in rows
            if r["conditions"]["a_presolve"]["obj"] is not None
            and r["conditions"]["c_rule2"]["obj"] is not None]
    if done:
        sp = [r["conditions"]["a_presolve"]["total_s"] /
              max(r["conditions"]["c_rule2"]["total_s"], 1e-9) for r in done]
        print(f"Rule 2 vs presolve alone   n={len(done)}  "
              f"median {statistics.median(sp):.2f}x  "
              f"range [{min(sp):.2f}, {max(sp):.2f}]")

    done_b = [r for r in rows
              if r["conditions"]["a_presolve"]["obj"] is not None
              and r["conditions"]["b_rule1"]["obj"] is not None]
    if done_b:
        sp = [r["conditions"]["a_presolve"]["total_s"] /
              max(r["conditions"]["b_rule1"]["total_s"], 1e-9) for r in done_b]
        print(f"Rule 1 vs presolve alone   n={len(done_b)}  "
              f"median {statistics.median(sp):.2f}x  (1.00 = no benefit)")

    fired = sum(r["conditions"]["b_rule1"]["rule1_fired"] for r in rows)
    print(f"Rule 1 total firings       {fired}")
    print(f"Objective disagreements    {sum(1 for r in rows if not r['agree'])}"
          f" of {len(rows)}")
    tl = {k: sum(1 for r in rows if r["conditions"][k]["obj"] is None)
          for k in ("a_presolve", "b_rule1", "c_rule2", "d_both")}
    print(f"Time-limit hits            {tl}")


if __name__ == "__main__":
    sys.exit(main())
