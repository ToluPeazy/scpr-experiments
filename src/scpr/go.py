"""Gene lists, GO annotations and the ESCP: build an instance, pass annotations up to parent terms, solve exactly.

A gene annotated to a term is also annotated to every term above it along `is_a` and `part_of`. Each GO term is
still a set of genes, so the instance is an ordinary ESCP instance and the map to the SCPR is unchanged.

A charge of k per term stays inside the SCPR as defined: give term i k reasons of its own, so R_i becomes R_i
plus k private reasons. Choosing the term then costs k more, whatever else is chosen.
"""

from __future__ import annotations

import csv
import gzip
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from scipy.optimize import Bounds, LinearConstraint, milp
from scipy.sparse import csr_matrix

from .core import Instance

SOURCE = Path(__file__).resolve().parents[2] / "data" / "enrichment" / "source"
GRAPH = SOURCE / "go_bp_graph_2026-11-13.obo.gz"

BP = ["biological_process"]


def gene_lists(source: Path = SOURCE) -> dict[str, dict[int, str]]:
    """{dataset: {entrez_id: listed symbol}}"""
    out: dict[str, dict[int, str]] = {}
    with open(source / "gene_ids.csv", newline="") as fh:
        for row in csv.DictReader(fh):
            out.setdefault(row["dataset"], {})[int(row["entrez_id"])] = row["listed_symbol"]
    return out


def go_terms(source: Path = SOURCE) -> dict[str, tuple[str, frozenset[int]]]:
    """{GO id: (name, genes)}"""
    with gzip.open(source / "go_bp_ensembl116.tsv.gz", "rt") as fh:
        next(fh)
        rows = (line.rstrip("\n").split("\t") for line in fh)
        return {go: (name, frozenset(map(int, ids.split()))) for go, name, ids in rows}


def build(active: set[int], terms: dict) -> tuple[Instance, list[str]]:
    """The instance, and the GO id behind each pair in the same order."""
    used = [go for go, (_, genes) in sorted(terms.items()) if genes & active]
    pairs = [(terms[go][1] & active, terms[go][1] - active) for go in used]
    return Instance.build(pairs), used


def read_obo(path: Path) -> dict[str, dict[str, list[str]]]:
    terms: dict[str, dict[str, list[str]]] = {}
    cur: dict[str, list[str]] | None = None
    opener = gzip.open if str(path).endswith(".gz") else open
    for line in opener(path, "rt", encoding="utf-8"):
        line = line.rstrip("\n")
        if line.startswith("["):
            cur = {} if line == "[Term]" else None
        elif cur is not None and ": " in line:
            key, value = line.split(": ", 1)
            if key == "id":
                terms[value] = cur
            cur.setdefault(key, []).append(value)
    return terms


def live(terms: dict) -> set[str]:
    return {t for t, v in terms.items() if v.get("is_obsolete") != ["true"] and v["namespace"] == BP}


def update_ids(direct: dict[str, tuple[str, frozenset[int]]], terms: dict) -> tuple[dict[str, set[int]], list[str]]:
    """Move annotations of obsolete terms to their stated replacement. Terms with none are returned as dropped."""
    ok, out, dropped = live(terms), defaultdict(set), []
    for t, (_, genes) in direct.items():
        if t in ok:
            out[t] |= genes
            continue
        new = [x.split(" ")[0] for x in terms.get(t, {}).get("replaced_by", [])]
        new = [x for x in new if x in ok]
        if new:
            out[new[0]] |= genes
        else:
            dropped.append(t)
    return dict(out), dropped


def propagate(direct: dict[str, set[int]], terms: dict, relations=("part_of",)) -> dict[str, tuple[str, frozenset]]:
    ok = live(terms)
    parents = {t: {x.split(" ")[0] for x in terms[t].get("is_a", [])}
               | {x.split(" ")[1] for x in terms[t].get("relationship", []) if x.split(" ")[0] in relations}
               for t in ok}
    above: dict[str, frozenset] = {}

    def ancestors(t: str) -> frozenset:
        if t not in above:
            ps = [p for p in parents[t] if p in ok]
            above[t] = frozenset(ps).union(*(ancestors(p) for p in ps))
        return above[t]

    out = defaultdict(set)
    for t, genes in direct.items():
        for a in ancestors(t) | {t}:
            out[a] |= genes
    return {t: (terms[t]["name"][0], frozenset(g)) for t, g in out.items()}


Pairs = dict[int, tuple[frozenset, frozenset]]


def greedy(pairs: Pairs, universe: frozenset, charge: float) -> list[int]:
    todo, paid, chosen = set(universe), set(), []
    while todo:
        k = min((k for k in pairs if pairs[k][0] & todo),
                key=lambda k: ((len(pairs[k][1] - paid) + charge) / len(pairs[k][0] & todo), k))
        chosen.append(k)
        todo -= pairs[k][0]
        paid |= pairs[k][1]
    for k in sorted(chosen, key=lambda k: -len(pairs[k][1])):       # drop terms that turned out spare
        rest = [j for j in chosen if j != k]
        if frozenset().union(*(pairs[j][0] for j in rest)) == universe:
            chosen = rest
    return chosen


def value(pairs: Pairs, chosen, charge: float) -> float:
    return len(frozenset().union(*(pairs[k][1] for k in chosen))) + charge * len(chosen)


def shrink(pairs: Pairs, universe: frozenset, charge: float):
    """Safe steps only: terms dearer than a known cover, dominated terms, and terms that some gene needs."""
    best = greedy(pairs, universe, charge)
    bound = value(pairs, best, charge) + 1e-9          # charges can be fractions, and their sums round
    fixed, paid, todo = [], frozenset(), frozenset(universe)
    left = {k: p for k, p in pairs.items() if len(p[1]) + charge <= bound}
    while True:
        spent = len(paid) + charge * len(fixed)
        now = {k: (left[k][0] & todo, left[k][1] - paid) for k in left}
        now = {k: (a, r) for k, (a, r) in now.items() if a and spent + len(r) + charge <= bound}
        keep: Pairs = {}
        for k, (a, r) in sorted(now.items(), key=lambda x: (-len(x[1][0]), len(x[1][1]), x[0])):
            if not any(a <= b and len(s) <= len(r) and s <= r for b, s in keep.values()):
                keep[k] = (a, r)
        count = Counter(g for a, _ in keep.values() for g in a)
        forced = sorted(k for k, (a, _) in keep.items() if any(count[g] == 1 for g in a))
        if not forced:
            return best, fixed, paid, todo, keep
        for k in forced:
            fixed.append(k)
            paid |= pairs[k][1]
            todo -= pairs[k][0]
        left = {k: pairs[k] for k in keep if k not in forced}


def whole(pairs: Pairs, universe: frozenset, charge: float):
    """The same as `shrink` without any reduction."""
    return greedy(pairs, universe, charge), [], frozenset(), frozenset(universe), dict(pairs)


def gene_groups(keep: Pairs, merge: bool = True) -> list[tuple[tuple[int, ...], int]]:
    """(positions of the terms, number of other genes that lie in exactly these terms); without `merge` one gene each."""
    where = defaultdict(list)
    for j, k in enumerate(sorted(keep)):
        for r in keep[k][1]:
            where[r].append(j)
    each = [tuple(v) for v in where.values()]
    return list(Counter(each).items()) if merge else [(v, 1) for v in each]


def solve(pairs: Pairs, universe: frozenset, charge: float = 1e-3, limit: float = 900.0, reduce: bool = True):
    """(proved optimal, other genes, terms, chosen, size of the reduced problem), with HiGHS.

    A charge below 1/(number of terms) breaks ties: fewest other genes first, then fewest terms.
    """
    best, fixed, paid, todo, keep = (shrink if reduce else whole)(pairs, universe, charge)
    chosen, proved = list(fixed), True
    if todo:
        ks = sorted(keep)
        groups = gene_groups(keep, reduce)
        n, m = len(groups), len(ks)
        rows, lo = [], []
        for g in sorted(todo):
            rows.append({n + j: 1.0 for j, k in enumerate(ks) if g in keep[k][0]})
            lo.append(1.0)
        for i, (members, _) in enumerate(groups):
            for j in members:
                rows.append({i: 1.0, n + j: -1.0})
                lo.append(0.0)
        a = csr_matrix(([v for r in rows for v in r.values()], [c for r in rows for c in r],
                        np.cumsum([0] + [len(r) for r in rows])), shape=(len(rows), n + m))
        cost = np.r_[np.array([count for _, count in groups], float), np.full(m, float(charge))]
        res = milp(cost, constraints=LinearConstraint(a, lo, np.inf), bounds=Bounds(0, 1),
                   integrality=np.r_[np.zeros(n), np.ones(m)],
                   options={"mip_rel_gap": 0.0, "time_limit": limit})
        proved = res.status == 0
        chosen = chosen + [ks[j] for j in range(m) if res.x[n + j] > 0.5] if res.x is not None else best
    if value(pairs, best, charge) < value(pairs, chosen, charge):
        chosen = best
    assert frozenset().union(*(pairs[k][0] for k in chosen)) == universe
    other = len(frozenset().union(*(pairs[k][1] for k in chosen)))
    return proved, other, len(chosen), sorted(chosen), (len(fixed), len(todo), len(keep))
