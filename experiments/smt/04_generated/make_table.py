"""Table of the generated instances. Usage: python make_table.py [--out FOLDER]"""

from __future__ import annotations

import json
from collections import defaultdict
from math import exp, log
from statistics import mean, median

from scpr.experiment import out_folder

RESULTS = out_folder(__file__)
LABEL = {"highs": "HiGHS (integer program)", "cvc5": "cvc5", "yices2": "Yices 2", "z3": "Z3", "mathsat": "MathSAT 5"}


def table(columns: str, lines: list[str]) -> str:
    return "\n".join([rf"\begin{{tabular}}{{{columns}}}", r"\hline", *lines, r"\hline", r"\end{tabular}", ""])


def scaling() -> str:
    runs = [json.loads(ln) for ln in (RESULTS / "scaling.jsonl").read_text().splitlines()]
    cell = defaultdict(dict)
    for r in runs:
        cell[tuple(r["size"]), r["engine"], r["reduced"]][r["rep"]] = (r["seconds"], r["optimum"] is not None)
    sizes = list(dict.fromkeys(tuple(r["size"]) for r in runs))
    lines = [r"$|U|,|R|,|E|$ & Solver & \multicolumn{2}{c}{Solved} & \multicolumn{2}{c}{Median time (s)} & Ratio \\",
             r" & & whole & reduced & whole & reduced & \\", r"\hline"]
    for size in sizes:
        for n in LABEL:
            a, b = cell[size, n, False], cell[size, n, True]
            if not a or set(a) != set(b):
                continue
            both = [i for i in a if a[i][1] and b[i][1]]
            ratio = f"{exp(mean(log(a[i][0] / b[i][0]) for i in both)):.2f}" if len(both) == len(a) else "--"
            shown = [f"{median(x[i][0] for i in x):.2f}" if sum(x[i][1] for i in x) * 2 > len(x) else "limit" for x in (a, b)]
            lines.append(" & ".join([", ".join(map(str, size)), LABEL[n], f"{sum(v[1] for v in a.values())}/{len(a)}",
                                     f"{sum(v[1] for v in b.values())}/{len(b)}", *shown, ratio]) + r" \\")
        lines.append(r"\hline")
    return table("llrrrrr", lines[:-1])


if __name__ == "__main__":
    (RESULTS / "scaling.tex").write_text(scaling())
    print("wrote results/scaling.tex")
