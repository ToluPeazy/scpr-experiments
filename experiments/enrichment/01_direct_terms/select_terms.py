"""The GO terms behind each optimum: fewest other genes first, then fewest terms.

    python select_terms.py            # writes selected_terms.csv, about a minute
    python select_terms.py --ties     # also tests each term, about an hour

Several term sets can tie. With --ties the script finds out whether every such set needs a term: it deletes the
term, solves again, and compares both numbers. Without it, that column is filled in only for terms that are the
only one for some gene.

The model is made smaller first, in ways that keep the best pair (other genes, terms):
  - a term is dropped if another covers all its listed genes and brings no gene outside the first term's own;
  - a term that is the only one left for some gene is fixed;
  - other genes that occur in exactly the same terms are merged into one with their number as its cost.
HiGHS then solves both steps to a zero gap.
"""

from __future__ import annotations

import csv
import sys
from collections import Counter, defaultdict

import numpy as np
from scipy.optimize import Bounds, LinearConstraint, milp
from scipy.sparse import csr_matrix

from scpr.experiment import out_folder
from scpr.go import build, gene_lists, go_terms


def shrink(pairs: dict[int, tuple[frozenset, frozenset]], universe: frozenset):
    """Fixed terms, their reasons, the genes still open, and the terms left with their open genes and new reasons."""
    fixed: list[int] = []
    paid: frozenset = frozenset()
    left, todo = dict(pairs), set(universe)
    while True:
        open_ = {k: (a & todo, r - paid) for k, (a, r) in left.items() if a & todo}
        keep: dict[int, tuple[frozenset, frozenset]] = {}
        for k, (a, r) in sorted(open_.items(), key=lambda x: (-len(x[1][0]), len(x[1][1]), x[0])):
            if not any(a <= b and s <= r for b, s in keep.values()):
                keep[k] = (a, r)
        count = Counter(g for a, _ in keep.values() for g in a)
        forced = sorted(k for k, (a, _) in keep.items() if any(count[g] == 1 for g in a))
        if not forced:
            return fixed, paid, todo, keep
        for k in forced:
            fixed.append(k)
            paid |= pairs[k][1]
            todo -= pairs[k][0]
        left = {k: pairs[k] for k in keep if k not in forced}


def best(pairs: dict[int, tuple[frozenset, frozenset]], universe: frozenset) -> tuple[int, int, list[int]] | None:
    """(other genes, terms, the terms), or None if the terms do not cover the universe."""
    if frozenset().union(*(a for a, _ in pairs.values())) != universe:
        return None
    fixed, paid, todo, keep = shrink(pairs, universe)
    chosen = list(fixed)
    if todo:
        ks = sorted(keep)
        where = defaultdict(list)
        for j, k in enumerate(ks):
            for r in keep[k][1]:
                where[r].append(j)
        groups = Counter(tuple(v) for v in where.values())          # reasons in exactly the same terms
        n, m = len(groups), len(ks)
        rows, lo = [], []
        for g in sorted(todo):
            rows.append({n + j: 1.0 for j, k in enumerate(ks) if g in keep[k][0]})
            lo.append(1)
        for i, members in enumerate(groups):
            for j in members:
                rows.append({i: 1.0, n + j: -1.0})
                lo.append(0)
        weight = np.r_[np.array(list(groups.values()), float), np.zeros(m)]
        terms = np.r_[np.zeros(n), np.ones(m)]

        def solve(cost, rows, lo):
            a = csr_matrix(([v for r in rows for v in r.values()], [c for r in rows for c in r],
                            np.cumsum([0] + [len(r) for r in rows])), shape=(len(rows), n + m))
            res = milp(cost, constraints=LinearConstraint(a, lo, np.inf), bounds=Bounds(0, 1),
                       integrality=terms, options={"mip_rel_gap": 0.0, "time_limit": 1800})
            if res.status != 0:
                raise RuntimeError(res.message)
            return res

        extra = round(solve(weight, rows, lo).fun)
        cap = {i: -w for i, w in enumerate(weight[:n])}
        second = solve(terms, rows + [cap], lo + [-extra])
        chosen += [ks[j] for j in range(m) if second.x[n + j] > 0.5]
    other = frozenset().union(*(pairs[k][1] for k in chosen))
    assert frozenset().union(*(pairs[k][0] for k in chosen)) == universe
    return len(other), len(chosen), sorted(chosen)


def main(ties: bool = False) -> None:
    folder, terms, out = out_folder(__file__), go_terms(), []
    for name, genes in gene_lists().items():
        inst, used = build(set(genes), terms)
        pairs = {k: (p.covers, p.reasons) for k, p in enumerate(inst.pairs)}
        other, n_terms, chosen = best(pairs, inst.universe)
        single = sum(len(pairs[k][0]) == 1 for k in chosen)
        print(f"{name}: {other} other genes, {n_terms} terms for {len(inst.universe)} listed genes; "
              f"{single} terms cover one gene each", flush=True)
        times = Counter(g for a, _ in pairs.values() for g in a)
        needed = {}
        for k in chosen:
            if any(times[g] == 1 for g in pairs[k][0]):
                needed[k] = "yes"
            elif ties:
                trial = best({j: p for j, p in pairs.items() if j != k}, inst.universe)
                needed[k] = "no" if trial and trial[:2] == (other, n_terms) else "yes"
            else:
                needed[k] = ""
        for k in sorted(chosen, key=lambda k: (-len(pairs[k][0]), len(pairs[k][1]), used[k])):
            a, r = pairs[k]
            out.append([name, used[k], terms[used[k]][0], len(a), len(r), " ".join(sorted(genes[g] for g in a)),
                        needed[k]])
    with open(folder / "selected_terms.csv", "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["dataset", "go_id", "term", "listed_genes", "other_genes", "genes", "in_every_optimal_set"])
        w.writerows(out)


if __name__ == "__main__":
    main("--ties" in sys.argv[1:])
