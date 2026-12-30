"""scpr solve FILE [--solver NAME] [--reduce] [--limit SECONDS]   and   scpr reduce FILE"""

from __future__ import annotations

import argparse

from .io import read_instance
from .reduction import reduce_instance
from .runner import run
from .solvers import SOLVERS


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="scpr", description="Set Covering Problem with Reasons")
    sub = ap.add_subparsers(dest="command", required=True)
    s = sub.add_parser("solve", help="solve an instance and check the answer")
    s.add_argument("file")
    s.add_argument("--solver", choices=sorted(SOLVERS), default="compact_ip")
    s.add_argument("--reduce", action="store_true", help="apply Rules 1 and 2 first")
    s.add_argument("--limit", type=float, default=60.0)
    r = sub.add_parser("reduce", help="report what the reduction removes")
    r.add_argument("file")
    args = ap.parse_args(argv)
    instance = read_instance(args.file)
    print("|U|, |R|, |E| =", *instance.sizes)
    if args.command == "reduce":
        red = reduce_instance(instance)
        print("after reduction =", *red.residual.sizes, "| reasons fixed:", len(red.fixed),
              "| Rule 1 firings:", red.rule1_firings, "| pairs removed by Rule 2:", red.rule2_removed)
        return 0
    rec = run(instance, args.solver, limit_s=args.limit, reduce=args.reduce)
    print(f"{rec.solver}: {rec.status}", f"cost {rec.cost:g}" if rec.cost is not None else rec.detail)
    return 0 if rec.status in ("optimal", "feasible") else 1


if __name__ == "__main__":
    raise SystemExit(main())
