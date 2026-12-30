"""What Rules 1 and 2 settle on the instances from CDCAC, and how far cheap pruning is from the optimum.

Usage: python make_table.py [--out FOLDER]

Reads the Maple set and the first cvc5 set: ten files drawn from each SMT-LIB family, 158 in all, the largest sample with
the same number of files for each family. Writes counts.json, with every number in the table and the text, and table.tex.
The reasons used by cvc5, pruned and optimal come from smt/02_cvc5_set, step 5; for the Maple set they are computed here.
"""

from __future__ import annotations

import csv
import gzip
import json
from collections import defaultdict
from pathlib import Path

import numpy as np

from scpr import Instance, matrix, reduce_instance
from scpr.experiment import out_folder

HERE = Path(__file__).resolve().parent
DATA = HERE.parents[2] / "data" / "smt"
SIZES = HERE.parents[1] / "smt" / "02_cvc5_set" / "results" / "sizes_first.csv"


def prune(inst: Instance) -> int:
    """Start from all reasons and drop them one at a time, the last to appear first, while a cover remains."""
    chosen = set(inst.reasons)
    for r in reversed(dict.fromkeys(r for p in inst.pairs for r in sorted(p.reasons))):
        left = chosen - {r}
        if frozenset().union(*(p.covers for p in inst.pairs if p.reasons <= left)) >= inst.universe:
            chosen = left
    return len(chosen)


def optimum(inst: Instance) -> int:
    u, q = sorted(inst.universe), sorted(inst.reasons)
    a = np.array([[x in p.covers for x in u] for p in inst.pairs])
    b = np.array([[x in p.reasons for x in q] for p in inst.pairs])
    a, b, fixed, _ = matrix.reduce(a, b)
    if not a.shape[1]:
        return int(fixed.sum())
    x = matrix.integer_program(a, b[:, b.any(0)], 60)
    return int(fixed.sum()) + int(x.sum())


def maple():
    for line in open(DATA / "maple_set.jsonl", encoding="utf-8"):
        d = json.loads(line)
        inst = Instance.build([(set(a), set(r)) for a, r in d["pairs"]], universe=set(d["universe"]))
        yield d["domain"], inst, {"pruned": prune(inst), "optimum": optimum(inst)}


def cvc5():
    with gzip.open(DATA / "cvc5_set" / "first" / "instances.jsonl.gz", "rt") as problems, open(SIZES, newline="") as sizes:
        for line, size in zip(problems, csv.DictReader(sizes), strict=True):
            d = json.loads(line)
            assert d["file"] == size["file"] and len(d["pairs"]) == int(size["pairs"])
            inst = Instance.build([(set(range(lo, hi + 1)), set(r)) for lo, hi, r in d["pairs"]], universe=set(range(d["cells"])))
            yield d["file"], inst, {k: int(size[k]) for k in ("own", "pruned", "optimum")}


def row(file: str, inst: Instance, sizes: dict) -> dict:
    out = {"file": file, "pairs": len(inst.pairs), "reasons": len(inst.reasons), **sizes,
           "conjunctive": any(len(p.reasons) > 1 for p in inst.pairs)}
    for name, r1, r2 in (("rule1", True, False), ("rule2", False, True), ("both", True, True)):
        left = reduce_instance(inst, rule1=r1, rule2=r2)
        out[name] = not left.residual.universe
        if name == "rule2":
            out["removed"] = left.rule2_removed
    return out


def mean(values) -> float:
    values = list(values)
    return sum(values) / len(values)


def summary(rows: list[dict]) -> dict:
    files = defaultdict(list)
    for r in rows:
        files[r["file"]].append(r)

    def share(test) -> dict:
        """Per cent of the instances, and the mean over files of the per cent in each file."""
        return {"instances": round(100 * mean(map(test, rows)), 3),
                "files": round(mean(100 * mean(map(test, f)) for f in files.values()), 3)}
    out = {"instances": len(rows), "files": len(files)}
    for k in ("pairs", "reasons"):
        out[k] = {"mean": round(mean(r[k] for r in rows), 3), "largest": max(r[k] for r in rows)}
    for k in ("conjunctive", "rule1", "rule2", "both"):
        out[k] = share(lambda r, k=k: r[k])
    out["pairs removed by rule 2"] = round(100 * sum(r["removed"] for r in rows) / sum(r["pairs"] for r in rows), 3)
    for k in ("own", "pruned", "optimum"):
        if k in rows[0]:
            out[k] = round(mean(r[k] for r in rows), 3)
    for k in ("own", "pruned"):
        if k in rows[0]:
            above = [r for r in rows if r[k] > r["optimum"]]
            out[k + " above"] = {**share(lambda r, k=k: r[k] > r["optimum"]), "in files": len({r["file"] for r in above}),
                                 "saving": round(100 * (1 - sum(r["optimum"] for r in above) / sum(r[k] for r in above)), 1)}
    return out


def table(m: dict, c: dict) -> str:
    def count(d):
        return "$" + f"{d['instances']:,}".replace(",", "{,}") + "$"

    def size(key):
        return lambda d: f"${d[key]['mean']:.1f}$ (${d[key]['largest']}$)"

    def pct(value):
        return lambda d: "$0$" if not value(d) else f"${value(d):.{2 if value(d) < 0.05 else 1}f}\\%$"

    def line(label, f, maple=True):
        return f"{label} & {f(m) if maple else ''} & {f(c)} \\\\"
    return "\n".join([
        r"\begin{tabular}{lrr}", r"\toprule", r" & Maple set & cvc5 set \\", r"\midrule",
        line("Distinct instances", count),
        line("Files they come from", lambda d: f"${d['files']}$"),
        line("Pairs, mean (largest)", size("pairs")),
        line("Reasons, mean (largest)", size("reasons")),
        line("Some reason set has two or more reasons", pct(lambda d: d["conjunctive"]["instances"])),
        r"\midrule",
        line("Settled by Rule 1 alone", pct(lambda d: d["rule1"]["instances"])),
        line("Settled by Rule 2 alone", pct(lambda d: d["rule2"]["instances"])),
        line("Settled by both rules", pct(lambda d: d["both"]["instances"])),
        line("Pairs removed by Rule 2 alone", pct(lambda d: d["pairs removed by rule 2"])),
        r"\midrule",
        line("Mean reasons used by cvc5", lambda d: f"${d['own']:.3f}$", maple=False),
        line("Mean reasons, pruned", lambda d: f"${d['pruned']:.3f}$"),
        line("Mean reasons, optimal", lambda d: f"${d['optimum']:.3f}$"),
        line("Instances where cvc5 is above the optimum", pct(lambda d: d["own above"]["instances"]), maple=False),
        line("Instances where pruning is above the optimum", pct(lambda d: d["pruned above"]["instances"])),
        r"\bottomrule", r"\end{tabular}", ""])


def main() -> None:
    folder = out_folder(__file__)
    counts = {name: summary([row(*x) for x in source()]) for name, source in (("maple", maple), ("cvc5", cvc5))}
    (folder / "counts.json").write_text(json.dumps(counts, indent=1) + "\n", encoding="utf-8")
    (folder / "table.tex").write_text(table(counts["maple"], counts["cvc5"]), encoding="utf-8")
    print(json.dumps(counts, indent=1))
    print((folder / "table.tex").read_text())


if __name__ == "__main__":
    main()
