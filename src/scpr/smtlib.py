"""Write SCPR instances as standard SMT-LIB 2.6 queries, so that any solver can check them.

"Is there a cover of cost at most k?" is one query. With k equal to the optimum it is sat; with k one lower it
is unsat. The two answers together prove the optimum, whichever solver gives them.
"""

from __future__ import annotations

from scpr import Instance


def body(instance: Instance, k: int) -> str:
    """Declarations and assertions, without set-logic or check-sat."""
    y = {r: f"y{i}" for i, r in enumerate(sorted(instance.reasons, key=str))}
    out = [f"(declare-const {v} Bool)" for v in y.values()]

    def active(p) -> str:
        names = [y[r] for r in sorted(p.reasons, key=str)]
        return "true" if not names else names[0] if len(names) == 1 else f"(and {' '.join(names)})"

    for e in sorted(instance.universe, key=str):
        ways = [active(p) for p in instance.pairs if e in p.covers]
        out.append(f"(assert {ways[0] if len(ways) == 1 else '(or ' + ' '.join(ways) + ')' if ways else 'false'})")
    terms = [f"(ite {v} 1 0)" for v in y.values()]
    total = "0" if not terms else terms[0] if len(terms) == 1 else f"(+ {' '.join(terms)})"
    out.append(f"(assert (<= {total} {k if k >= 0 else f'(- {-k})'}))")
    return "\n".join(out)


def query(instance: Instance, k: int, status: str) -> str:
    """One complete file, in the style of the SMT-LIB benchmark library."""
    return (f"(set-info :smt-lib-version 2.6)\n(set-logic QF_LIA)\n(set-info :status {status})\n"
            f"{body(instance, k)}\n(check-sat)\n(exit)\n")


def batch(items: list[tuple[Instance, int]]) -> str:
    """Many queries in one script, each in its own scope, so that start-up time is paid once."""
    parts = ["(set-logic QF_LIA)"]
    parts += [f"(push 1)\n{body(inst, k)}\n(check-sat)\n(pop 1)" for inst, k in items]
    return "\n".join(parts + ["(exit)", ""])
