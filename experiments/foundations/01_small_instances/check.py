"""Quick check. The instances are generated again, and every reduced size and optimum is computed again."""

import json
from pathlib import Path

from generate import lines
from reduction_sizes import DATA, THESIS, load, optimum, thesis_one_pass
from scpr import Instance
from scpr.experiment import Check
from scpr.reduction import reduce_instance

RESULTS = Path(__file__).resolve().parent / "results"

if __name__ == "__main__":
    sizes, checked = (json.loads((RESULTS / f"{n}.json").read_text()) for n in ("sizes", "checked"))
    name, group, _ = next(load())
    old, new, total = [0, 0, 0], [0, 0, 0], 0
    for universe, n_reasons, pairs in group:
        left, alive, _ = thesis_one_pass(universe, pairs)
        old = [x + y for x, y in zip(old, (len(left), n_reasons, len(alive)))]
        new = [x + y for x, y in zip(new, reduce_instance(Instance.build(pairs, universe)).residual.sizes)]
        total += optimum(pairs, universe)
    c = Check()
    stored = (DATA / "foundations" / "small500.jsonl").read_text().splitlines()
    c.equal("instances that the generator gives exactly", sum(a == b for a, b in zip(lines(), stored, strict=True)), 500)
    c.equal("sizes after the thesis code (thesis Table 5.3)", old, list(THESIS["small"]))
    c.equal("sizes after Rules 1 and 2", new, sizes["small"]["U_R_E"]["rules"])
    c.equal("mean optimum", total / len(group), checked["mean_optimum"])
    c.done()
