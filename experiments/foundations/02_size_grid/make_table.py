"""How many grid instances each solver settles in 60 seconds. Usage: python make_table.py [--out FOLDER]"""

from __future__ import annotations

import csv

from scpr.experiment import out_folder

RESULTS = out_folder(__file__)
SOLVERS = {"Integer program": "Integer program (compact)", "SAT": "SAT", "Partial MaxSAT": "Partial MaxSAT"}


def load() -> list[dict]:
    """The runs, with each run that was killed for lack of memory replaced by its repeat."""
    def key(r):
        return r["name"], r["solver"], r["reduced"]
    repeats = {key(r): r for r in csv.DictReader(open(RESULTS / "repeats.csv"))}
    return [repeats.get(key(r), r) for r in csv.DictReader(open(RESULTS / "runs.csv"))]


def counts(rows: list[dict], solver: str) -> tuple[int, int, int, int]:
    """Solved without the reduction, with it, only with it, only without it."""
    whole, reduced = ({r["name"] for r in rows if r["solver"] == solver and r["reduced"] == flag and r["status"] == "solved"}
                      for flag in ("False", "True"))
    return len(whole), len(reduced), len(reduced - whole), len(whole - reduced)


def main() -> None:
    rows = load()
    first = [r for r in rows if r["published"] == "True"]
    lines = [r"\begin{tabular}{lrrrr}", r"\toprule",
             r"Solver & No reduction & With reduction & Only with & Only without \\"]
    for title, part in (("All feasible instances", rows), ("Those of the first version", first)):
        lines += [r"\midrule", rf"\multicolumn{{5}}{{l}}{{\emph{{{title} ({len({r['name'] for r in part})})}}}} \\"]
        lines += [" & ".join([label, *map(str, counts(part, s))]) + r" \\" for s, label in SOLVERS.items()]
    (RESULTS / "table.tex").write_text("\n".join([*lines, r"\bottomrule", r"\end{tabular}", ""]))
    print((RESULTS / "table.tex").read_text())


if __name__ == "__main__":
    main()
