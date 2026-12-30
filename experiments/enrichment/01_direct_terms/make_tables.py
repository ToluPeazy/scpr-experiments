"""Turn a results file into the LaTeX tables for Overleaf.

    python make_tables.py [SUMMARY.json] [--out FOLDER]       reads and writes FOLDER

SUMMARY.json is what build_instances.py writes. It gives the length of each published list, because the instance
files hold only the genes that a term covers. Nobody edits the tables by hand.
"""

from __future__ import annotations

import json
import sys
from collections import defaultdict
from pathlib import Path
from statistics import median

from scpr.experiment import out_folder

LABEL = {"compact_ip": "Compact IP (HiGHS)", "chained_ip": "Chained IP (HiGHS)", "maxsat": "Partial MaxSAT (Z3)",
         "sat": "SAT (Z3)", "greedy": "Greedy (thesis)", "greedy_pairs": "Greedy by pairs"}
WORD = {"timeout": "time limit", "error": "failed", "not_a_cover": "no cover"}


def cell(rows: list[dict]) -> str:
    """Size and median time. The worst status wins, so one failure in several repeats stays visible."""
    bad = [r for r in rows if r["status"] in WORD]
    if bad:
        return WORD[bad[0]["status"]]
    mark = r"$^{*}$" if all(r["status"] == "optimal" for r in rows) else ""
    seconds = median(r["solve_s"] + (r["reduction_s"] or 0) for r in rows)
    return f"{max(r['cost'] for r in rows):g}{mark} ({seconds:.2f})"


def table(head: list[str], body: list[list[str]]) -> str:
    out = [r"\begin{tabular}{l" + "r" * (len(head) - 1) + "}", r"\hline", " & ".join(head) + r" \\", r"\hline"]
    return "\n".join(out + [" & ".join(row) + r" \\" for row in body] + [r"\hline", r"\end{tabular}", ""])


def main(summary: str = "") -> None:
    runs = [json.loads(ln) for ln in (tables / "runs.jsonl").read_text().splitlines()]
    names = list(dict.fromkeys(r["instance"] for r in runs))
    head = ["", *(n.capitalize() for n in names)]
    group = defaultdict(list)
    for r in runs:
        group[r["solver"], r["reduced"], r["instance"]].append(r)
    tables.mkdir(parents=True, exist_ok=True)

    for reduced, file in ((False, "solvers_whole.tex"), (True, "solvers_reduced.tex")):
        body = [[LABEL[s], *(cell(group[s, reduced, n]) for n in names)] for s in LABEL if group[s, reduced, names[0]]]
        (tables / file).write_text(
            "% Reasons chosen (median seconds). * proved optimal.\n" + table(head, body))

    first = {n: next(r for r in runs if r["instance"] == n and r["reduced"] and r["residual_sizes"]) for n in names}
    listed = {n: first[n]["file_header"][0] for n in names}
    if summary:
        built = json.loads(Path(summary).read_text())
        listed = {n: built[n]["listed"] for n in names}
    body = [["Active genes in the list", *(str(listed[n]) for n in names)],
            ["Active genes that can be covered", *(str(first[n]["universe"]) for n in names)],
            ["Pairs with an active gene", *(str(first[n]["pairs"]) for n in names)],
            ["Pairs after Rules 1 and 2", *(str(first[n]["residual_sizes"][2]) for n in names)],
            ["Reasons fixed by Rule 1", *(str(first[n]["fixed"]) for n in names)]]
    (tables / "reduction.tex").write_text(table(head, body))
    print("wrote", ", ".join(sorted(p.name for p in tables.glob("*.tex"))))


if __name__ == "__main__":
    tables = out_folder(__file__)
    main(*sys.argv[1:2])
