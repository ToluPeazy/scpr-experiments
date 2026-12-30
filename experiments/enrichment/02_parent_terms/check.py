"""Quick check. All four instances are built again, the stored answers are tested, and colitis is solved again."""

import json
from pathlib import Path

import solve
from scpr.experiment import Check

if __name__ == "__main__":
    lines = (Path(__file__).resolve().parent / "results" / "optimum.jsonl").read_text().splitlines()
    stored, c = {r["list"]: r for r in map(json.loads, lines)}, Check()
    for name, inst, used in solve.instances():
        r, pair = stored[name], dict(zip(used, inst.pairs))
        c.equal(f"{name}: checksum of the instance", solve.checksum(inst, used)[:12], r["sha256"][:12])
        c.equal(f"{name}: sizes after the reduction", solve.sizes(inst), {k: r[k] for k in ("after_rules", "after_bound", "groups", "greedy_other_genes")})
        chosen = [pair[t] for t in r["go_ids"]]
        c.equal(f"{name}: stored terms cover every listed gene", frozenset().union(*(p.covers for p in chosen)) == inst.universe, True)
        c.equal(f"{name}: other genes in the stored terms", len(frozenset().union(*(p.reasons for p in chosen))), r["optimum_other_genes"])
        if name == "colitis":
            pairs = {i: (p.covers, p.reasons) for i, p in enumerate(inst.pairs)}
            status, best, _ = solve.cp_sat(pairs, inst.universe, 0, 300)
            c.equal("colitis solved again: status, other genes, terms",
                    (status, len(frozenset().union(*(pairs[k][1] for k in best))), len(best)), ("OPTIMAL", 3297, 40))
    c.tables(__file__, ["make_tables.py"])
    c.done()
