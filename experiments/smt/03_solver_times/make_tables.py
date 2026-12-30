"""Tables of the total time per solver and of what the reduction does to each benchmark. Usage: python make_tables.py [--out FOLDER]"""

from __future__ import annotations

import json
from collections import defaultdict
from pathlib import Path
from statistics import mean

from scpr import Instance, reduce_instance
from scpr.experiment import out_folder

HERE = Path(__file__).resolve().parent
RESULTS = out_folder(__file__)
DATA = HERE.parents[2] / "data" / "smt" / "maple_set.jsonl"
LABEL = {"highs": "HiGHS (integer program)", "cvc5": "cvc5", "yices2": "Yices 2", "z3": "Z3", "mathsat": "MathSAT 5"}


def table(columns: str, lines: list[str]) -> str:
    return "\n".join([rf"\begin{{tabular}}{{{columns}}}", r"\hline", *lines, r"\hline", r"\end{tabular}", ""])


def cdcac() -> str:
    got = json.loads((RESULTS / "times.json").read_text())
    cond = got["conditions"]
    lines = [r" & No reduction & Rule 1 & Rule 2 & Both \\", r"\hline",
             " & ".join(["Instances left to solve", *(f"{cond[c]['left_to_solve']:,}".replace(",", "{,}") for c in cond)]) + r" \\",
             " & ".join(["Time for the reduction (s)", *(f"{cond[c]['reduction_s']:.3f}" for c in cond)]) + r" \\", r"\hline"]
    for n in LABEL:
        if n in cond["none"]["solver_s"]:
            total = [cond[c]["solver_s"][n] + cond[c]["reduction_s"] for c in cond]
            lines.append(" & ".join([LABEL[n], *(f"{t:.3f}" for t in total)]) + r" \\")
    return table("lrrrr", lines)


def domains() -> str:
    """What the reduction does to the distinct instances of each benchmark, with all rules to a fixed point."""
    rows = [json.loads(ln) for ln in DATA.read_text().splitlines()]
    by = defaultdict(list)
    for r in rows:
        red = reduce_instance(Instance.build(r["pairs"], r["universe"], r["reasons"]))
        by[r["domain"]].append((r, red))
    lines = [r"Benchmark & Files & Distinct & Settled & Left & Composite \\", r"\hline"]
    order = sorted(by, key=lambda d: int(d.split("_")[-1]))

    def line(name: str, got: list) -> str:
        settled = sum(not red.residual.universe for _, red in got)
        composite = sum(any(len(q) > 1 for _, q in r["pairs"]) for r, _ in got)
        cells = [name, sum(r["count"] for r, _ in got), len(got), settled, len(got) - settled, composite]
        return " & ".join(f"{c:,}".replace(",", "{,}") if isinstance(c, int) else c for c in cells) + r" \\"

    lines += [line(d.replace("_", r"\_"), by[d]) for d in order]
    every = [x for d in order for x in by[d]]
    left = [(len(r["pairs"]), len(red.residual.pairs)) for r, red in every if red.residual.universe]
    whole = [r for r, _ in every]
    print(f"left to solve: {len(left)}, pairs {sum(a for a, _ in left)} -> {sum(b for _, b in left)}; mean sizes of distinct "
          f"instances {mean(len(r['universe']) for r in whole):.2f}, {mean(len(r['reasons']) for r in whole):.2f}, "
          f"{mean(len(r['pairs']) for r in whole):.2f}; largest {max(len(r['universe']) for r in whole)}, "
          f"{max(len(r['reasons']) for r in whole)}, {max(len(r['pairs']) for r in whole)}")
    return table("lrrrrr", [*lines, r"\hline", line("Total", every)])


def main() -> None:
    for name, make in (("domains", domains), ("cdcac", cdcac)):
        (RESULTS / f"{name}.tex").write_text(make())
    print("wrote results/domains.tex and results/cdcac.tex")


if __name__ == "__main__":
    main()
