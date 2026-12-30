"""Quick check. Each SMT solver proves the optimum of 200 instances again, whole and reduced. Times are not compared."""

import random
import tempfile
from pathlib import Path

from run_cdcac import load
from scpr import engines, reduce_instance
from scpr.experiment import Check
from scpr.solvers import compact_ip

if __name__ == "__main__":
    c, whole, reduced = Check(), [], []
    for i in random.Random(0).sample(load(), 200):
        k, red = len(compact_ip.solve(i).selected), reduce_instance(i)
        whole.append((i, k))
        if red.residual.universe:
            reduced.append((red.residual, k - len(red.fixed)))
    solvers = engines.needed()
    c.equal("SMT solvers found", sorted(set(solvers) & {"cvc5", "yices2", "z3"}), ["cvc5", "yices2", "z3"])
    with tempfile.TemporaryDirectory() as tmp:
        for name in solvers:
            for label, items in (("whole", whole), ("reduced", reduced)):
                engines.prove(name, items, Path(tmp), 0.0)          # stops with an error on any wrong answer
                print(f"  ok   {name} proves the optimum of {len(items)} {label} instances")
    c.tables(__file__, ["make_tables.py"])
    c.done()
