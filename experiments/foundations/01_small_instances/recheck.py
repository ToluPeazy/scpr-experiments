"""Recheck the saved answers for the 500 small instances. No solver benchmark is rerun.

Usage: python recheck.py ARCHIVE_FOLDER [--out FOLDER]

ARCHIVE_FOLDER is the unpacked SCPR_Supplementary_Materials (Zenodo 10.5281/zenodo.15326494). The instances are
stored there as pickles of plain lists; they are written to small500.jsonl, in
data/foundations or in FOLDER. File n belongs to row n + 1 of the results. The optimum of each instance is computed afresh.
"""

from __future__ import annotations

import ast
import csv
import json
import pickle
import pickletools
import sys
from pathlib import Path

from scpr import Instance
from scpr.audit import VERDICTS, tally, verdict
from scpr.experiment import out_folder
from scpr.solvers import compact_ip

HERE = Path(__file__).resolve().parent
DATA = HERE.parents[2] / "data" / "foundations" / "small500.jsonl"
FILES = {"before": "Updated_Initial_Benchmark_Results_Complete_v1.csv",
         "after": "Updated_Initial_Benchmark_Results_Reduced_Complete_v3.csv"}
SOLVERS = {"Linear Programming": "Chained IP (HiGHS)", "SAT Solver": "SAT (Z3)", "Partial MaxSAT": "Partial MaxSAT (Z3)",
           "Greedy Algorithm": "Greedy", "MLSES_CC Algorithm": "MLSES-CC", "Genetic Algorithm": "Genetic algorithm",
           "Simulated Annealing": "Simulated annealing", "Particle Swarm Optimisation": "Particle swarm"}
CODE = {"GLOBAL", "STACK_GLOBAL", "REDUCE", "INST", "OBJ", "NEWOBJ", "BUILD"}


def load(path: Path):
    raw = path.read_bytes()
    if any(op.name in CODE for op, _, _ in pickletools.genops(raw)):
        raise SystemExit(f"{path.name} holds more than plain lists; not loading it")
    return pickle.loads(raw)


def main() -> None:
    given, folder = "--out" in sys.argv, out_folder(__file__)
    root = Path(sys.argv[1]) / "Small_Random_Dataset"
    instances, lines = {}, []
    for n in range(500):
        u, r, pairs = load(root / "Data" / f"SCPR_Data_{n}.pkl")
        instances[n + 1] = Instance.build(pairs, u, r)
        lines.append(json.dumps({"row": n + 1, "universe": len(u), "reasons": len(r), "pairs": [[sorted(a), sorted(q)] for a, q in pairs]}))
    (folder / DATA.name if given else DATA).write_text("\n".join(lines) + "\n")
    best = {n: len(compact_ip.solve(i).selected) for n, i in instances.items()}
    out = {"instances": len(best), "mean_optimum": sum(best.values()) / len(best)}
    for when, name in FILES.items():
        with open(root / "Results" / name, encoding="utf-8-sig", newline="") as fh:
            rows = {int(r["Dataset"].split()[-1]): r for r in csv.DictReader(fh) if r["Dataset"].split()[-1].isdigit()}
        out[when] = {s: tally(verdict(instances[n], ast.literal_eval(rows[n][s]), best[n]) for n in best) for s in SOLVERS}
    (folder / "checked.json").write_text(json.dumps(out, indent=1) + "\n")
    tex = [r"\begin{tabular}{lrrrrrr}", r"\hline", r" & \multicolumn{3}{c}{Before reduction} & \multicolumn{3}{c}{After reduction} \\",
           r"Method & Optimal & Larger & No cover & Optimal & Larger & No cover \\", r"\hline"]
    tex += [" & ".join([label, *(str(out[w][s][v]) for w in FILES for v in VERDICTS[:3])]) + r" \\" for s, label in SOLVERS.items()]
    (folder / "checked.tex").write_text("\n".join([*tex, r"\hline", r"\end{tabular}", ""]))
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
