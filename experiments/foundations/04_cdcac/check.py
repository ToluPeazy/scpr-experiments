"""Quick check: makes the table and the counts again from the stored instances."""

import json
from pathlib import Path

from scpr.experiment import Check

RESULTS = Path(__file__).resolve().parent / "results"

if __name__ == "__main__":
    counts = json.loads((RESULTS / "counts.json").read_text(encoding="utf-8"))
    c = Check()
    c.equal("instances", [counts[k]["instances"] for k in ("maple", "cvc5")], [2922, 25618])
    c.equal("files", [counts[k]["files"] for k in ("maple", "cvc5")], [12, 87])
    c.tables(__file__, ["make_table.py"], also=(".tex", ".json"))
    c.done()
