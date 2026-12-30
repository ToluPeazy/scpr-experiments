"""Collect the CDCAC instances from the Zenodo archive. Usage: python prepare.py ARCHIVE_FOLDER [--out FOLDER]

ARCHIVE_FOLDER is the unpacked SCPR_Supplementary_Materials (Zenodo 10.5281/zenodo.15326494). Writes
maple_set.jsonl to data/smt or to FOLDER: one line per distinct instance in each domain, with how often it occurred.
Two instances are the same when U, R and E are equal as sets, with the labels unchanged.
"""

from __future__ import annotations

import ast
import json
import re
import sys
from pathlib import Path

from scpr.experiment import out_folder

DATA = Path(__file__).resolve().parents[3] / "data" / "smt"


def field(text: str, name: str):
    return ast.literal_eval(re.search(rf"^{name} = (.*?)(?=\n[URES] = |\Z)", text, re.S | re.M).group(1).strip())


def main() -> None:
    out = out_folder(__file__, DATA) / "maple_set.jsonl"
    root = Path(sys.argv[1]) / "CDCAC" / "Data" / "CDCAC_SCPR_Files"
    seen: dict = {}
    total = 0
    for path in sorted(root.glob("*/*.txt"), key=lambda p: p.parts):
        text = path.read_text()
        u, r, e = (field(text, n) for n in "URE")
        key = (path.parent.name, frozenset(u), frozenset(r), frozenset((frozenset(a), frozenset(q)) for a, q in e))
        total += 1
        if key in seen:
            seen[key]["count"] += 1
        else:
            seen[key] = {"domain": path.parent.name, "file": path.name, "count": 1, "universe": sorted(u),
                         "reasons": sorted(r), "pairs": [[sorted(a), sorted(q)] for a, q in e]}
    out.write_text("".join(json.dumps(v) + "\n" for v in seen.values()))
    print(f"{total} files, {len(seen)} distinct within their domain, written to {out}")


if __name__ == "__main__":
    main()
