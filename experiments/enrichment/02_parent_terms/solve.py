"""The enrichment instances of the paper: GO annotations passed up to parent terms, solved exactly.

Usage: python solve.py [--limit SECONDS] [--charges 0 10 25 50 100] [--lists colitis ...] [--out FOLDER]

Sources are in data/enrichment/source: the gene lists, the Ensembl 116 annotations, and the GO graph of release
2026-11-13. CP-SAT solves the problem that is left after `scpr.go.shrink`. Charge 0 minimises the other genes and
breaks ties by fewest terms. A row is `optimal` only if CP-SAT proved it. Every answer is checked against the
instance. Charge 0 alone goes to optimum.jsonl, any other choice to charges.jsonl. Started again, the script skips the
rows that are there. Needs ortools.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import platform
import time
from collections import defaultdict

from scpr import Instance, go
from scpr.experiment import out_folder
from scpr.reduction import reduce_instance



def instances(names=None):
    """(name, instance, GO id behind each pair) for each gene list."""
    terms = go.read_obo(go.GRAPH)
    direct, _ = go.update_ids(go.go_terms(), terms)
    full = go.propagate(direct, terms)
    for name, genes in go.gene_lists().items():
        if not names or name in names:
            yield name, *go.build(set(genes), full)


def checksum(instance, used) -> str:
    text = "\n".join(f"{t}|{sorted(p.covers)}|{sorted(p.reasons)}" for t, p in zip(used, instance.pairs))
    return hashlib.sha256(text.encode()).hexdigest()


def sizes(inst) -> dict:
    """Table 1 of the paper: terms after Rules 1 and 2, terms after the bound, and groups of other genes.

    The bound drops a term that alone costs more than the greedy solution. Both steps repeat until nothing changes.
    """
    pairs = {i: (p.covers, p.reasons) for i, p in enumerate(inst.pairs)}
    bound = go.value(pairs, go.greedy(pairs, inst.universe, 1e-3), 0)
    step = reduce_instance(inst)
    fixed, now, rules = len(step.fixed), step.residual, len(step.residual.pairs)
    while True:
        left = [(p.covers, p.reasons) for p in now.pairs if fixed + len(p.reasons) <= bound]
        step = reduce_instance(Instance.build(left, now.universe))
        done = len(left) == len(now.pairs) and len(step.residual.pairs) == len(left)
        fixed, now = fixed + len(step.fixed), step.residual
        if done:
            break
    where = defaultdict(set)
    for k, p in enumerate(now.pairs):
        for r in p.reasons:
            where[r].add(k)
    return {"after_rules": rules, "after_bound": len(now.pairs), "groups": len(set(map(frozenset, where.values()))),
            "greedy_other_genes": round(bound)}


def cp_sat(pairs, universe, charge: int, limit: float, workers: int = 8, reduce: bool = True):
    from ortools.sat.python import cp_model
    best, fixed, paid, todo, keep = (go.shrink if reduce else go.whole)(pairs, universe, charge or 1e-3)
    ks, groups = sorted(keep), go.gene_groups(keep, reduce)
    gene, term = (1, charge) if charge else (1000, 1)
    m = cp_model.CpModel()
    x, cost = [m.NewBoolVar(f"x{j}") for j in range(len(ks))], []
    for g in sorted(todo):
        m.AddBoolOr([x[j] for j, k in enumerate(ks) if g in keep[k][0]])
    for members, count in groups:
        if len(members) == 1:
            cost.append(count * gene * x[members[0]])
            continue
        y = m.NewBoolVar("")
        for j in members:
            m.AddImplication(x[j], y)
        cost.append(count * gene * y)
    m.Minimize(sum(cost) + term * sum(x))
    for j, k in enumerate(ks):
        m.AddHint(x[j], k in set(best))
    s = cp_model.CpSolver()
    s.parameters.max_time_in_seconds, s.parameters.num_workers, s.parameters.random_seed = limit, workers, 1
    status = s.StatusName(s.Solve(m)) if ks else "OPTIMAL"
    chosen = fixed + [k for j, k in enumerate(ks) if s.Value(x[j])] if ks else fixed
    # what no solution can beat, in the unit of the objective: other genes + charge * terms
    bound = len(paid) + charge * len(fixed) + (s.BestObjectiveBound() / gene if ks else 0)
    return status, sorted(chosen), {"model_terms": len(ks), "model_groups": len(groups), "lower_bound": round(bound, 3)}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=float, default=600)
    ap.add_argument("--charges", type=int, nargs="*", default=[0])
    ap.add_argument("--lists", nargs="*")
    folder = out_folder(__file__)
    args = ap.parse_args()
    import ortools
    path = folder / ("optimum.jsonl" if args.charges == [0] else "charges.jsonl")
    done = [json.loads(ln) for ln in path.read_text().splitlines()] if path.exists() else []
    seen = {(r["list"], r["charge"], r["limit"]) for r in done}
    with open(path, "a") as fh:
        for name, inst, used in instances(args.lists):
            pairs = {i: (p.covers, p.reasons) for i, p in enumerate(inst.pairs)}
            size = {"listed": len(inst.universe), "other_genes": len(inst.reasons), "terms": len(pairs),
                    **sizes(inst), "sha256": checksum(inst, used)}
            for charge in args.charges:
                if (name, charge, args.limit) in seen:
                    continue
                t = time.perf_counter()
                status, chosen, shape = cp_sat(pairs, inst.universe, charge, args.limit)
                seconds = time.perf_counter() - t
                assert frozenset().union(*(pairs[k][0] for k in chosen)) == inst.universe, "not a cover"
                row = {"list": name, **size, **shape, "charge": charge, "status": status.lower(),
                       "optimum_other_genes": len(frozenset().union(*(pairs[k][1] for k in chosen))),
                       "chosen_terms": len(chosen), "single_gene_terms": sum(len(pairs[k][0]) == 1 for k in chosen),
                       "seconds": round(seconds, 2), "limit": args.limit, "go_ids": [used[k] for k in chosen],
                       "ortools": ortools.__version__, "python": platform.python_version(), "machine": platform.platform()}
                fh.write(json.dumps(row) + "\n")
                fh.flush()
                print({k: v for k, v in row.items() if k not in ("go_ids", "sha256", "machine")}, flush=True)


if __name__ == "__main__":
    main()
