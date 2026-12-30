"""Build the four enrichment instances from the gene lists and the GO table, direct annotations only.

    python build_instances.py           # writes data/enrichment/direct_terms/
    python build_instances.py --check   # rebuilds and compares, writes nothing

U  = genes of the list that have at least one GO biological process term
R  = every other annotated protein-coding gene that shares a term with a gene in U
E  = one pair for each GO term that annotates a gene in U: (term's genes in U, term's genes outside the list)

Listed genes are never reasons, as in Definition 1 of the paper. The thesis instances did count them.
"""

from __future__ import annotations

import argparse
import json
import tempfile
from pathlib import Path

from scpr.go import SOURCE, build, gene_lists, go_terms
from scpr.io import write_instance

OUT = SOURCE.parent / "direct_terms"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    check = ap.parse_args().check
    terms, summary = go_terms(), {}
    OUT.mkdir(exist_ok=True)
    for name, genes in gene_lists().items():
        inst, used = build(set(genes), terms)
        summary[name] = {"listed": len(genes), "covered": len(inst.universe),
                         "not_annotated": sorted(genes[g] for g in set(genes) - inst.universe),
                         "reasons": len(inst.reasons), "pairs": len(inst.pairs)}
        target = OUT / f"{name}.txt"
        if check:
            with tempfile.TemporaryDirectory() as tmp:
                write_instance(inst, Path(tmp) / "new.txt")
                same = (Path(tmp) / "new.txt").read_text() == target.read_text()
            print(f"{name}: {'identical' if same else 'DIFFERENT'}")
            if not same:
                raise SystemExit(1)
        else:
            write_instance(inst, target)
            (OUT / f"{name}.terms.txt").write_text("\n".join(used) + "\n")
            print(name, summary[name])
    if not check:
        (OUT / "summary.json").write_text(json.dumps(summary, indent=1) + "\n")


if __name__ == "__main__":
    main()
