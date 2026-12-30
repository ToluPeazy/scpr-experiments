"""Start each SMT solver on an SMT-LIB file, with default settings and one thread."""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
import time
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path

CVC5 = [sys.executable, "-P", str(Path(__file__).with_name("cvc5_run.py"))]     # the pip package has no program file


def _program(name: str) -> str | None:
    """Where pip puts programs differs: beside Python, in Scripts, or in bin, which is not on the path on Windows."""
    places = [os.environ.get("PATH", ""), str(Path(sys.executable).parent), *(str(Path(sys.prefix) / d) for d in ("bin", "Scripts"))]
    return shutil.which(name, path=os.pathsep.join(places))


COMMANDS = {
    "cvc5": lambda: CVC5 if _installed("cvc5") else None,
    "yices2": lambda: [p, "--incremental"] if (p := _program("yices-smt2")) else None,
    "z3": lambda: [p] if (p := _program("z3")) else None,
    "mathsat": lambda: [p] if (p := _program("mathsat")) else None,
}
PACKAGES = {"cvc5": "cvc5", "yices2": "yices-solver", "z3": "z3-solver"}


def _installed(package: str) -> bool:
    try:
        return bool(version(package))
    except PackageNotFoundError:
        return False


def available() -> dict[str, str]:
    """Solver name -> version, for the solvers found on this machine."""
    return {n: version(PACKAGES[n]) if n in PACKAGES else "see mathsat -version"
            for n, find in COMMANDS.items() if find()}


def needed() -> dict[str, str]:
    """`available`, or a stop if one of the three solvers of the paper is missing: a table must not lose a column unseen."""
    found = available()
    missing = [n for n in PACKAGES if n not in found]
    if missing:
        raise SystemExit(f"not found: {', '.join(missing)}. Install them with: pip install -e .[smt]")
    return found


def solve(name: str, path: Path, limit_s: float) -> tuple[list[str], float]:
    """Answers in order, and wall time. An empty list means the limit was reached."""
    command = COMMANDS[name]()
    start = time.perf_counter()
    try:
        # MathSAT reads the script from standard input; the others take a file name.
        if name == "mathsat":
            with open(path) as fh:
                got = subprocess.run(command, stdin=fh, capture_output=True, text=True, timeout=limit_s)
        else:
            got = subprocess.run([*command, str(path)], capture_output=True, text=True, timeout=limit_s)
    except subprocess.TimeoutExpired:
        return [], limit_s
    seconds = time.perf_counter() - start
    if "error" in got.stdout.lower() or got.returncode not in (0, 1):
        raise RuntimeError(f"{name} on {path.name}: {(got.stdout + got.stderr)[:300]}")
    return got.stdout.split(), seconds


BATCH = 50      # instances per solver process; cvc5 slows down as one process answers more push/pop scopes


def prove(name: str, items: list, folder: Path, start_up: float, limit_s: float = 600) -> float:
    """Prove the optimum of every (instance, optimum) pair with two queries each. Returns seconds without start-up."""
    from . import smtlib
    total, path = 0.0, folder / "batch.smt2"
    for a in range(0, len(items), BATCH):
        part = items[a:a + BATCH]
        path.write_text(smtlib.batch([x for i, k in part for x in ((i, k), (i, k - 1))]))
        got, seconds = solve(name, path, limit_s)
        if got != ["sat", "unsat"] * len(part):
            raise SystemExit(f"{name} disagrees with the known optimum, or ran out of time")
        total += seconds - start_up
    return total
