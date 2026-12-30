"""Draw the benchmark files for the cvc5 set. Usage: python draw_sample.py QF_NRA_FOLDER [--out FOLDER]

QF_NRA_FOLDER is the QF_NRA folder of the 2024 SMT-LIB release (Zenodo 10.5281/zenodo.11061097). The families are taken
in alphabetical order, the files of the Maple set are left out, and each family is shuffled with one generator that
starts from SEED.

  sample.json      the first 10 files of each family, or all of them if there are fewer
  extension.json   up to 40 more from each family that gave fewer than 150 distinct problems in its first 10 files, in
                   turns, so that a stopped run leaves the families level. Which families these are is read from the
                   stored problems of the first sample.
"""

from __future__ import annotations

import csv
import gzip
import json
import random
import sys
from collections import Counter
from pathlib import Path

from scpr.experiment import out_folder

DATA = Path(__file__).resolve().parents[3] / "data" / "smt"
SEED, FIRST, MORE, ENOUGH = 20261229, 10, 40, 150


def draw(root: Path) -> tuple[list[str], list[str]]:
    maple = {r["smtlib_2024_file"] for r in csv.DictReader(open(DATA / "benchmarks.csv"))}
    rng, order = random.Random(SEED), {}
    for family in sorted(p.name for p in root.iterdir() if p.is_dir()):
        files = sorted(p.relative_to(root).as_posix() for p in (root / family).rglob("*.smt2"))
        files = [f for f in files if f not in maple]
        rng.shuffle(files)
        order[family] = files
    with gzip.open(DATA / "cvc5_set" / "first" / "instances.jsonl.gz", "rt") as fh:
        gave = Counter(json.loads(line)["file"].split("/")[0] for line in fh)
    more = [v[FIRST:FIRST + MORE] for f, v in order.items() if gave[f] < ENOUGH]
    turns = [v[k] for k in range(MORE) for v in more if k < len(v)]
    return [f for v in order.values() for f in v[:FIRST]], turns


def main() -> None:
    folder = out_folder(__file__)
    for name, files in zip(("sample.json", "extension.json"), draw(Path(sys.argv[1]))):
        (folder / name).write_text(json.dumps(files, indent=1) + "\n")
        print(name, len(files), "files")


if __name__ == "__main__":
    main()
