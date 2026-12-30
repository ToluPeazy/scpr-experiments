"""Run one solver on one instance, in its own process, and record only what was checked.

Three rules:
1. A solver that fails or runs out of time gets a status and no answer.
2. Every run starts from the untouched instance and shares nothing with another run.
3. An answer is recorded as "optimal" or "feasible" only if it is a cover.
"""

from __future__ import annotations

import importlib
import json
import multiprocessing as mp
import platform
import time
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path

from .core import Answer, Instance
from .reduction import reduce_instance
from .solvers import SOLVERS
from .validate import covered, is_cover

STATUSES = ("optimal", "feasible", "not_a_cover", "timeout", "error")


@dataclass(frozen=True)
class Record:
    instance: str
    solver: str
    status: str                       # one of STATUSES
    cost: float | None = None         # only for optimal and feasible
    selected: tuple | None = None     # the answer itself, so that anyone can recheck it
    elements_covered: int | None = None
    universe: int = 0
    reduced: bool = False
    fixed: int | None = None          # number of reasons fixed by Rule 1
    residual_sizes: tuple | None = None
    reduction_s: float | None = None
    solve_s: float | None = None
    limit_s: float = 0.0
    seed: int | None = None
    params: dict = field(default_factory=dict)
    detail: str = ""

    def __post_init__(self) -> None:
        if self.status not in STATUSES:
            raise ValueError(f"unknown status {self.status!r}")


def _load(solver: str):
    module, _, func = SOLVERS.get(solver, solver).partition(":")
    return getattr(importlib.import_module(module), func)


def _child(conn, instance: Instance, solver: str, reduce: bool, seed, params: dict) -> None:
    try:
        solve = _load(solver)
        info: dict = {}
        target, lift = instance, frozenset
        if reduce:
            t0 = time.perf_counter()
            red = reduce_instance(instance)
            info = {"reduction_s": time.perf_counter() - t0, "fixed": len(red.fixed),
                    "residual_sizes": red.residual.sizes}
            target, lift = red.residual, red.lift
        t0 = time.perf_counter()
        answer = solve(target, seed=seed, **params) if target.universe else Answer(frozenset(), True)
        info["solve_s"] = time.perf_counter() - t0
        conn.send(("ok", lift(answer.selected), answer.proved_optimal, info))
    except BaseException as exc:  # the parent must hear about every failure
        conn.send(("error", f"{type(exc).__name__}: {exc}"[:500], None, {}))
    finally:
        conn.close()


def run(instance: Instance, solver: str, limit_s: float = 60.0, reduce: bool = False,
        seed: int | None = None, **params) -> Record:
    """`solver` is a name in SOLVERS or "package.module:function"."""
    base = dict(instance=instance.name, solver=solver, universe=len(instance.universe), reduced=reduce,
                limit_s=limit_s, seed=seed, params=params)
    ctx = mp.get_context("spawn")     # the same behaviour on Windows, macOS and Linux
    here, there = ctx.Pipe(duplex=False)
    proc = ctx.Process(target=_child, args=(there, instance, solver, reduce, seed, params), daemon=True)
    proc.start()
    there.close()
    try:
        # Read before joining: a child blocked on a full pipe would otherwise look like a timeout.
        message = here.recv() if here.poll(limit_s) else None
    except EOFError:
        message = ("error", "the solver process died without a message (out of memory?)", None, {})
    finally:
        if proc.is_alive():
            proc.join(0.5)
        if proc.is_alive():
            proc.terminate()
        proc.join()
        here.close()

    if message is None:
        return Record(status="timeout", **base)
    kind, payload, proved, info = message
    if kind == "error":
        return Record(status="error", detail=payload, **base)
    n = len(covered(instance, payload) & instance.universe)
    if not is_cover(instance, payload):
        return Record(status="not_a_cover", elements_covered=n, detail=f"returned {len(payload)} reasons",
                      **base, **info)
    return Record(status="optimal" if proved else "feasible", cost=instance.cost(payload),
                  selected=tuple(sorted(payload, key=str)), elements_covered=n, **base, **info)


def environment() -> dict:
    """What someone needs to know to repeat a run."""
    def ver(package: str) -> str | None:
        try:
            return version(package)
        except PackageNotFoundError:
            return None
    return {"python": platform.python_version(), "system": platform.platform(),
            "machine": platform.processor() or platform.machine(),
            **{p: ver(p) for p in ("scpr", "numpy", "scipy", "z3-solver")}}


def append(path: str | Path, record: Record, **extra) -> None:
    """Add one line of JSON to a results file."""
    row = {"time": datetime.now(timezone.utc).isoformat(timespec="seconds"), **asdict(record), **extra}
    with open(path, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(row) + "\n")
