"""Recheck the saved answers for the 10,855 CDCAC instances. No solver benchmark is rerun.

Usage: python recheck.py ARCHIVE_FOLDER [--out FOLDER]      (Zenodo 10.5281/zenodo.15326494, unpacked)
"""

from __future__ import annotations

import ast
import csv
import json
import sys
from collections import defaultdict
from pathlib import Path

from prepare import field
from scpr import Instance
from scpr.audit import tally, verdict
from scpr.experiment import out_folder
from scpr.solvers import compact_ip

SOLVERS = {"Linear Programming": "Chained IP (HiGHS)", "SAT Solver": "SAT (Z3)", "Partial MaxSAT": "Partial MaxSAT (Z3)",
           "Greedy Algorithm": "Greedy", "MLSES_CC Algorithm": "MLSES-CC", "Genetic Algorithm": "Genetic algorithm",
           "Simulated Annealing": "Simulated annealing", "Particle Swarm Optimisation": "Particle swarm"}


def main() -> None:
    folder_out = out_folder(__file__)
    root = Path(sys.argv[1]) / "CDCAC"
    saved = root / "Results" / "CDCAC_SCPR_Results" / "Initial Results"
    every, distinct, known = defaultdict(list), defaultdict(dict), {}
    for folder in sorted((root / "Data" / "CDCAC_SCPR_Files").iterdir(), key=lambda p: p.parts):
        with open(saved / f"CDCAC_SCPR_Benchmark_{folder.name}.csv", encoding="utf-8-sig", newline="") as fh:
            rows = [r for r in csv.DictReader(fh) if r["Dataset"].startswith("SCPR Data")]
        for path, row in zip(sorted(folder.glob("*.txt"), key=lambda p: p.parts), rows, strict=True):
            u, r, e = (field(path.read_text(), n) for n in "URE")
            key = (frozenset(u), frozenset(r), frozenset((frozenset(a), frozenset(q)) for a, q in e))
            inst = Instance.build(e, u, r)
            if key not in known:
                known[key] = len(compact_ip.solve(inst).selected)
            for s in SOLVERS:
                v = verdict(inst, ast.literal_eval(row[s]), known[key])
                every[s].append(v)
                distinct[s].setdefault((folder.name, key), v)
    out = {"all": {s: tally(v) for s, v in every.items()}, "distinct": {s: tally(v.values()) for s, v in distinct.items()}}
    (folder_out / "checked.json").write_text(json.dumps(out, indent=1) + "\n")
    n, d = len(every["SAT Solver"]), len(distinct["SAT Solver"])
    tex = [r"\begin{tabular}{lrrrr}", r"\hline",
           rf" & \multicolumn{{3}}{{c}}{{All {n:,} instances}} & Distinct ({d:,}) \\".replace(",", "{,}"),
           r"Method & Optimal & Larger & No cover & Optimal \\", r"\hline"]
    for s, label in SOLVERS.items():
        a, b = out["all"][s], out["distinct"][s]
        tex.append(f"{label} & {100 * a['optimal'] / n:.1f}\\% & {a['larger']} & {a['not_a_cover']} & {100 * b['optimal'] / d:.1f}\\% " + r"\\")
    (folder_out / "checked.tex").write_text("\n".join([*tex, r"\hline", r"\end{tabular}", ""]))
    print("\n".join(tex))


if __name__ == "__main__":
    main()
