"""Run the enrichment benchmark. Usage: python run.py CONFIG.toml [--out FOLDER]

Appends one JSON line per run. Every answer in the file has passed the cover check in scpr.runner.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import tomllib
from pathlib import Path

from scpr import run
from scpr.experiment import out_folder
from scpr.io import read_header, read_instance, sha256
from scpr.runner import append, environment

HERE = Path(__file__).resolve().parent
DATA = HERE.parents[2] / "data" / "enrichment"


def commit() -> str:
    got = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=HERE, capture_output=True, text=True)
    return got.stdout.strip() or "not a git checkout"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("config", type=Path)
    out = out_folder(__file__) / "runs.jsonl"
    args = ap.parse_args()
    cfg = tomllib.loads(args.config.read_text(encoding="utf-8"))
    done = set()          # an interrupted run carries on where it stopped; nothing is overwritten
    if out.exists():
        done = {(r["instance"], r["solver"], r["reduced"], r["repeat"]) for r in map(json.loads, out.read_text().splitlines())}
    env, rev = environment(), commit()
    for name in cfg["instances"]:
        path = DATA / cfg["data"] / f"{name}.txt"
        inst = read_instance(path)
        meta = {"file_sha256": sha256(path), "file_header": read_header(path), "pairs": len(inst.pairs),
                "commit": rev, "environment": env}
        for repeat in range(cfg["repeats"]):
            for solver in cfg["solvers"]:
                for reduced in cfg["reduced"]:
                    if (name, solver, reduced, repeat) in done:
                        continue
                    rec = run(inst, solver, limit_s=cfg["limit_s"], reduce=reduced, seed=cfg["seed"])
                    append(out, rec, repeat=repeat, **meta)
                    cost = f"{rec.cost:g}" if rec.cost is not None else "-"
                    print(f"{name:9} {solver:13} {'reduced' if reduced else 'whole':8} {rec.status:12} {cost:>5}"
                          f"  {rec.solve_s if rec.solve_s is None else round(rec.solve_s, 3)}", flush=True)


if __name__ == "__main__":
    main()
