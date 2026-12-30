"""Generate the 500 small instances of the thesis from their sizes and numbers.

Usage: python generate.py [--out FOLDER]

Reads small500_sizes.csv in data/foundations: the number of each instance and |U|, |R| and |E|. The thesis drew these
three sizes without a seed, so they are stored. The rest follows from the number (scpr.generators.thesis). Writes
small500.jsonl to data/foundations or to FOLDER.
"""

from __future__ import annotations

import csv
import json
from pathlib import Path

from scpr.experiment import out_folder
from scpr.generators.thesis import thesis_instance

DATA = Path(__file__).resolve().parents[3] / "data" / "foundations"


def lines() -> list[str]:
    out = []
    with open(DATA / "small500_sizes.csv", newline="") as fh:
        for r in csv.DictReader(fh):
            n, u, q, e = (int(r[k]) for k in ("number", "U", "R", "E"))
            out.append(json.dumps({"row": n + 1, "universe": u, "reasons": q, "pairs": thesis_instance(n, u, q, e)}))
    return out


if __name__ == "__main__":
    text = lines()
    (out_folder(__file__, DATA) / "small500.jsonl").write_text("\n".join(text) + "\n")
    print(len(text), "instances")
