"""List, explain, run and check the experiments.

    python reproduce.py list                              every experiment, and the paper that uses it
    python reproduce.py show foundations/02               question, steps, expected result, limits
    python reproduce.py check                             quick checks of the stored results (a few minutes)
    python reproduce.py check foundations/02              the same for one experiment
    python reproduce.py run foundations/02 --set ARCHIVE_ZIP=C:\\data\\scpr.zip
                                                          all steps again; results go to new/, never over results/
    python reproduce.py run foundations/02 --step 3       one step
    python reproduce.py compare foundations/02            new/ against results/
    python reproduce.py docs                              write the pages and data/SHA256SUMS.csv again

Each experiment is a folder below experiments/ with an experiment.toml. That file is the only place where the steps are
written down: this script and the README of the experiment both come from it.
"""

from __future__ import annotations

import argparse
import csv
import gzip
import hashlib
import json
import os
import platform
import shlex
import subprocess
import sys
import time
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parent
HOME = ROOT / "experiments"
NEEDED = ("title", "paper", "question", "status", "time", "machine", "expect", "limits", "check", "steps")


def load() -> dict[str, dict]:
    """{"foundations/02_size_grid": contents of its experiment.toml}, in order."""
    files = sorted(p for p in HOME.glob("*/*/experiment.toml") if not p.parent.name.startswith("_"))
    return {p.parent.relative_to(HOME).as_posix(): tomllib.loads(p.read_text(encoding="utf-8")) for p in files}


def pick(name: str | None) -> dict[str, dict]:
    every = load()
    found = {k: v for k, v in every.items() if not name or k.startswith(name.strip("/\\").replace("\\", "/"))}
    if not found:
        raise SystemExit(f"no experiment starts with '{name}'. There are: {', '.join(every)}")
    return found


def call(name: str, command: str, places: dict[str, str]) -> int:
    """Run one command line in the folder of the experiment. `{NAME}` is replaced after the line is split."""
    words = shlex.split(command)
    for key, value in places.items():
        words = [w.replace("{" + key + "}", value) for w in words]
    missing = [w for w in words if "{" in w]
    if missing:
        raise SystemExit(f"  this step needs {' '.join(missing)}: add --set NAME=value (see 'python reproduce.py show {name}')")
    if words[0] == "python":
        words[0] = sys.executable
    env = {k: v for k, v in os.environ.items() if k != "PYTHONSAFEPATH"} | {"PYTHONUTF8": "1"}   # steps import neighbouring files
    return subprocess.run(words, cwd=HOME / name, env=env, check=False).returncode


def commit() -> str:
    try:
        got = subprocess.run(["git", "describe", "--always", "--dirty"], cwd=ROOT, capture_output=True, text=True, check=False)
    except FileNotFoundError:
        return "git not installed"
    return got.stdout.strip() or "not a git checkout"


def run(name: str, exp: dict, places: dict[str, str], only: int | None) -> None:
    new = HOME / name / "new"
    new.mkdir(exist_ok=True)
    for k, step in enumerate(exp["steps"], 1):
        if only and k != only:
            continue
        print(f"\n[{name}] step {k}: {step['what']}", flush=True)
        if step.get("by_hand"):
            print("  By hand.", step.get("note", "").strip(), *step.get("run", []), sep="\n    ")
            continue
        for command in step["run"]:
            print("  $", command, flush=True)
            start = time.time()
            code = call(name, command, places)
            with open(new / "log.txt", "a", encoding="utf-8") as fh:
                fh.write(f"{time.strftime('%Y-%m-%d %H:%M:%S')}  step {k}  exit {code}  {time.time() - start:.0f} s  commit {commit()}  "
                         f"Python {platform.python_version()}  {platform.platform()}  {command}"
                         + "".join(f"  {k}={v}" for k, v in places.items() if "{" + k + "}" in command) + "\n")
            if code:
                raise SystemExit(f"  the command ended with code {code}")
    print(f"\nThe results are in experiments/{name}/new. Next: python reproduce.py compare {name}")


def values(path: Path, times: list[str]):
    """Contents of a results file, without the columns named in `times` and without the order of its lines."""
    raw = gzip.open(path, "rt", encoding="utf-8") if path.suffix == ".gz" else open(path, encoding="utf-8", newline=None)
    kind = path.name.removesuffix(".gz").rsplit(".", 1)[-1]

    def strip(x):
        if isinstance(x, dict):
            return {k: strip(v) for k, v in x.items() if k not in times}
        return [strip(v) for v in x] if isinstance(x, list) else x
    with raw as fh:
        if kind == "csv":
            return sorted(json.dumps(strip(r), sort_keys=True) for r in csv.DictReader(fh))
        if kind == "jsonl":
            return sorted(json.dumps(strip(json.loads(ln)), sort_keys=True) for ln in fh)
        return strip(json.load(fh)) if kind == "json" else fh.read()


def compare(name: str, exp: dict) -> None:
    here, times = HOME / name, exp.get("times", [])
    print(f"[{name}]" + (f"  not compared, because they change from run to run: {', '.join(times)}" if times else ""))
    for step in exp["steps"]:
        for path in step.get("makes", []):
            old, new = here / path, here / "new" / Path(path).name
            if not new.exists():               # two files of one step can share a name, as in new/first and new/extension
                new = here / "new" / Path(path).parent.name / Path(path).name
            if not new.exists():
                print(f"  not made    {Path(path).name}")
            elif step.get("timed") and new.suffix == ".tex":
                print(f"  has times   {new.name}: compare it by eye with {path}")
            else:
                note = "  (a run close to its time limit can end either way)" if step.get("timed") else ""
                same = values(old, times) == values(new, times)
                print(f"  {'same      ' if same else 'DIFFERENT '}  {new.name}{'' if same else note}")


def check(name: str, exp: dict) -> bool:
    print(f"[{name}] {exp['title']}", flush=True)
    start = time.time()
    good = not call(name, exp["check"], {})
    print(f"  {'passed' if good else 'FAILED'} in {time.time() - start:.0f} s", flush=True)
    return good


def readme(name: str, exp: dict) -> str:
    here = HOME / name
    out = [f"# {exp['title']}", "", f"**Used in:** {exp['paper']}  ", f"**Status:** {exp['status']}", "", exp["question"].strip(), ""]
    out += ["## What you need", "", "- This repository, installed as the main README says."]
    out += [f"- `{{{k}}}`: {v}" for k, v in exp.get("places", {}).items()]
    out += [f"- `{k}`: {v}" for k, v in exp.get("data", {}).items()]
    out += [f"- Time: {exp['time']}", f"- Machine behind the stored results: {exp['machine']}", ""]
    out += ["## Steps", "", "Run these in this folder. New results go to `new/`, so the stored ones in `results/` stay as they are.", ""]
    for k, step in enumerate(exp["steps"], 1):
        out += [f"**{k}. {step['what']}**" + (" (by hand)" if step.get("by_hand") else ""), ""]
        if step.get("run"):
            out += ["```", *step["run"], "```", ""]
        if step.get("makes"):
            out += ["Makes " + ", ".join(f"[`{Path(p).name}`]({p})" for p in step["makes"]) + ".", ""]
        if step.get("note"):
            out += [step["note"].strip(), ""]
    names = " ".join(f"--set {k}=..." for k in exp.get("places", {}))
    out += [f"All steps in one go, from the top folder: `python reproduce.py run {name}{' ' + names if names else ''}`, then "
            f"`python reproduce.py compare {name}`.", ""]
    out += ["## What you should see", "", *(f"- {x}" for x in exp["expect"]), ""]
    out += ["## Quick check", "", f"`python reproduce.py check {name}` " + exp["checks"].strip(), ""]
    out += ["## Limits", "", *(f"- {x}" for x in exp["limits"]), ""]
    scripts = sorted(p.name for p in here.iterdir() if p.suffix in (".py", ".toml", ".patch") and p.name != "experiment.toml")
    out += ["## Files", "", ", ".join(f"[`{p}`]({p})" for p in scripts) + ". `reproduce.py docs` writes this page from "
            "[`experiment.toml`](experiment.toml); change that file, not this one.", ""]
    return "\n".join(out)


def index(every: dict[str, dict]) -> str:
    out = ["# Experiments", "", "Each folder holds one experiment: its question, its steps, the result to expect and its limits.", "",
           "| Experiment | Used in | Status |", "|---|---|---|"]
    out += [f"| [{name}]({name}/README.md): {e['title']} | {e['paper']} | {e['status']} |" for name, e in every.items()]
    return "\n".join([*out, "", "To add one, copy `_template` and follow [CONTRIBUTING.md](../CONTRIBUTING.md).", ""])


def checksums() -> str:
    # sorted as text, because Windows sorts paths without regard to case
    files = sorted(p.relative_to(ROOT).as_posix() for p in (ROOT / "data").rglob("*")
                   if p.is_file() and p.name not in ("SHA256SUMS.csv", "README.md"))
    return "file,sha256\n" + "".join(f"{f},{hashlib.sha256((ROOT / f).read_bytes()).hexdigest()}\n" for f in files)


def pages() -> dict[Path, str]:
    """Every file that is written from other files, with the text it should have."""
    every = load()
    return {ROOT / "data" / "SHA256SUMS.csv": checksums(), HOME / "README.md": index(every), **{HOME / n / "README.md": readme(n, e) for n, e in every.items()}}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command", choices=("list", "show", "check", "run", "compare", "docs"))
    ap.add_argument("experiment", nargs="?")
    ap.add_argument("--set", action="append", default=[], metavar="NAME=VALUE")
    ap.add_argument("--step", type=int)
    args = ap.parse_args()
    if args.command == "docs":
        for path, text in pages().items():
            path.write_text(text, encoding="utf-8", newline="\n")
        return
    if args.command in ("show", "run", "compare") and not args.experiment:
        raise SystemExit(f"name the experiment: python reproduce.py {args.command} foundations/02")
    found = pick(args.experiment)
    if args.command == "check":
        failed = [n for n, e in found.items() if not check(n, e)]
        if failed:
            raise SystemExit(f"failed: {', '.join(failed)}")
        return
    if args.command == "run" and len(found) > 1:
        raise SystemExit(f"'{args.experiment}' fits several experiments: {', '.join(found)}")
    for name, exp in found.items():
        if args.command == "list":
            print(f"{name:34} {exp['title']}\n{'':34} {exp['paper']}; {exp['status']}")
        elif args.command == "show":
            print(readme(name, exp))
        elif args.command == "run":
            places = {k: str(Path(v).expanduser().resolve()) for k, v in (x.split("=", 1) for x in args.set)}
            run(name, exp, places, args.step)
        else:
            compare(name, exp)


if __name__ == "__main__":
    main()
