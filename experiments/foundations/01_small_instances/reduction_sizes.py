"""The reduction on all three data sets: the thesis code against the rules as the paper states them.

Usage: python reduction_sizes.py [--out FOLDER]

Writes sizes.json and table1.tex. Reads only files in data/, and takes about four minutes,
nearly all of it spent proving the optimum of each small and enrichment instance three times.
"""

from __future__ import annotations

import json
from pathlib import Path

from scpr import Instance
from scpr.experiment import out_folder
from scpr.reduction import reduce_instance
from scpr.solvers import compact_ip

HERE = Path(__file__).resolve().parent
DATA = HERE.parents[2] / "data"
THESIS = {"small": (26288, 6257, 17855)}  # Table 5.3, after reduction


def thesis_one_pass(universe: list, pairs: list):
    """The archived code's behaviour, list for list: one pass of each rule, R left alone, and fixed reasons
    left inside the pairs. Repeated labels in a list count separately, as they did there."""
    def minus(xs, ys):
        xs = list(xs)
        for y in ys:
            if y in xs:
                xs.remove(y)
        return xs

    fixed, left, kept = [], list(universe), list(pairs)
    for u in universe:
        holding = [p for p in pairs if u in p[0]]
        if len(holding) == 1:
            a, r = holding[0]
            if holding[0] in kept:
                kept.remove(holding[0])
            left = minus(left, a)
            fixed += [x for x in dict.fromkeys(r) if x not in fixed]
    alive = list(kept)
    for p in kept:
        for q in alive:
            if q != p and set(p[0]) <= set(q[0]) and set(minus(q[1], fixed)) <= set(p[1]):
                alive.remove(p)
                break
    return left, alive, set(fixed)


def optimum(pairs, universe, fixed=frozenset()) -> int:
    """Fixed reasons are free in the remainder: subtract them first, then add their number once."""
    universe = set(universe)
    rest = [(set(a) & universe, set(r) - set(fixed)) for a, r in pairs]
    free = set().union(*(a for a, r in rest if not r)) if rest else set()
    universe -= free
    rest = [(a & universe, r) for a, r in rest if r and a & universe]
    if not universe:
        return len(fixed)
    reasons = set().union(*(r for _, r in rest))
    return len(fixed) + len(compact_ip.solve(Instance.build(rest, universe, reasons)).selected)


def read_text(path: Path):
    rows = [ln.split() for ln in path.read_text().splitlines() if ln.strip()]
    return [([int(x) for x in rows[k + 1]], [int(x) for x in rows[k + 3]]) for k in range(3, len(rows), 4)]


def load():
    small = [json.loads(ln) for ln in open(DATA / "foundations" / "small500.jsonl")]
    yield "small", [(list(range(1, q["universe"] + 1)), q["reasons"], [tuple(p) for p in q["pairs"]]) for q in small], True
    cdcac = [json.loads(ln) for ln in open(DATA / "smt" / "maple_set.jsonl")]
    yield "cdcac", [(q["universe"], len(q["reasons"]), [tuple(p) for p in q["pairs"]]) for q in cdcac], False
    for name in ("lung", "cervical", "colon", "kidney"):
        pairs = read_text(DATA / "enrichment" / "thesis" / f"{name}.txt")
        yield name, [(sorted({u for a, _ in pairs for u in a}), len({x for _, r in pairs for x in r}), pairs)], True


def main() -> None:
    folder, out = out_folder(__file__), {}
    for name, group, prove in load():
        t = {k: [0, 0, 0] for k in ("before", "thesis_code", "rules")}
        settled, fixed, kept = {"thesis_code": 0, "rules": 0}, {"thesis_code": 0, "rules": 0}, {"thesis_code": 0, "rules": 0}
        for universe, n_reasons, pairs in group:
            left, alive, c = thesis_one_pass(universe, pairs)
            red = reduce_instance(Instance.build(pairs, universe))
            rest = [(p.covers, p.reasons) for p in red.residual.pairs]
            for key, sizes in (("before", (len(universe), n_reasons, len(pairs))), ("thesis_code", (len(left), n_reasons, len(alive))),
                               ("rules", red.residual.sizes)):
                t[key] = [x + y for x, y in zip(t[key], sizes)]
            for key, u, c_ in (("thesis_code", left, c), ("rules", red.residual.universe, red.fixed)):
                settled[key] += not u
                fixed[key] += len(c_)
            if prove:
                best = optimum(pairs, universe)
                kept["thesis_code"] += optimum(alive, left, c) == best
                kept["rules"] += optimum(rest, red.residual.universe, red.fixed) == best
        out[name] = {"instances": len(group), "U_R_E": t, "settled": settled, "fixed_reasons": fixed, **({"optimum_kept": kept} if prove else {})}
        print(name, json.dumps(out[name]), flush=True)
    assert tuple(out["small"]["U_R_E"]["thesis_code"]) == THESIS["small"], "the thesis's Table 5.3 did not reproduce"
    (folder / "sizes.json").write_text(json.dumps(out, indent=1) + "\n")
    s = out["small"]["U_R_E"]
    row = lambda label, k, f: label + " & " + " & ".join(f(x) for x in s[k]) + r" \\"
    tex = [r"\begin{tabular}{lrrr}", r"\hline", r" & $|U|$ & $|R|$ & $|E|$ \\", r"\hline"]
    for label, k in (("Before reduction", "before"), ("Thesis code, one pass", "thesis_code"), ("Rules 1 and 2, repeated", "rules")):
        tex += [row(label + ", total", k, lambda x: f"{x:,}"), row(r"\quad mean", k, lambda x: f"{x / 500:.2f}")]
    (folder / "table1.tex").write_text("\n".join([*tex, r"\hline", r"\end{tabular}", ""]))


if __name__ == "__main__":
    main()
