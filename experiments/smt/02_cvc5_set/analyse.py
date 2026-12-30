"""Compare what the solver used, simple pruning and the exact optimum on recorded problems.

Usage: python analyse.py INSTANCES.jsonl.gz NAME.csv [--out FOLDER]

Columns: all = reasons in the problem; own = reasons cvc5 used; pruned = start from all reasons and drop them one
at a time, last label first, while a cover remains; optimum = exact, by the reduction and then HiGHS.
"""

from __future__ import annotations

import csv
import gzip
import json
import sys

import numpy as np

from scpr import matrix as g
from scpr.experiment import out_folder


def matrices(cells: int, pairs):
    n = max(r for _, _, q in pairs for r in q)
    a, b = np.zeros((len(pairs), cells), bool), np.zeros((len(pairs), n), bool)
    for i, (lo, hi, q) in enumerate(pairs):
        a[i, lo:hi + 1] = True
        b[i, [r - 1 for r in q]] = True
    return a, b


def covers(a, b, c) -> bool:
    return bool(a[~(b & ~c).any(1)].any(0).all())


def pruned(a, b) -> int:
    c = np.ones(b.shape[1], bool)
    for r in range(b.shape[1] - 1, -1, -1):
        c[r] = False
        if not covers(a, b, c):
            c[r] = True
    return int(c.sum())


def row(d: dict) -> list:
    a, b = matrices(d["cells"], d["pairs"])
    assert a.any(0).all()
    aa, bb, fixed, _ = g.reduce(a, b)
    opt, used = int(fixed.sum()), bb.any(0)
    if aa.shape[1]:
        x = g.integer_program(aa, bb[:, used], 60)
        opt = opt + int(x.sum()) if x is not None else ""
    return [d["file"], d["count"], d["level"], d["vars"], d["cells"], len(a), b.shape[1], int(b.sum(1).max()),
            d["own"], pruned(a, b), opt, int(aa.shape[1] == 0), len(bb)]


def main() -> None:
    folder = out_folder(__file__)
    source, name = sys.argv[1:3]
    with gzip.open(source, "rt") as problems, open(folder / name, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow("file count level vars cells pairs all largest_set own pruned optimum settled pairs_left".split())
        w.writerows(row(json.loads(line)) for line in problems)


if __name__ == "__main__":
    main()
