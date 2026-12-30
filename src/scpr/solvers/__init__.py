"""Solver registry: name -> "module:function". Each function takes (instance, seed=None, **params) and
returns an Answer. A solver never reduces, times or checks itself; the runner does that."""

SOLVERS = {
    # exact
    "compact_ip": "scpr.solvers.compact_ip:solve",
    "chained_ip": "scpr.solvers.chained_ip:solve",
    "sat": "scpr.solvers.z3_solvers:solve_sat",
    "maxsat": "scpr.solvers.z3_solvers:solve_maxsat",
    # heuristic
    "greedy": "scpr.solvers.greedy:solve",
    "greedy_pairs": "scpr.solvers.greedy:solve_pairs",
}

# The four metaheuristics of the thesis are not ported. Their saved answers are rechecked instead, in
# experiments/foundations/01_small_instances and experiments/smt/01_maple_set.
