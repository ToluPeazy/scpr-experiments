"""Quick check. gene_ids.csv is made again from the stored MyGene.info answer; the GO files are counted."""

from collections import Counter

from make_sources import gene_ids
from scpr import go
from scpr.experiment import Check

if __name__ == "__main__":
    text = (go.SOURCE / "gene_ids.csv").read_text(encoding="utf-8")
    direct, graph = go.go_terms(), go.read_obo(go.GRAPH)
    c = Check()
    c.equal("gene_ids.csv comes out the same", gene_ids() == text, True)
    c.equal("genes per list", {k: len(v) for k, v in go.gene_lists().items()}, {"lung": 81, "cervical": 94, "colitis": 56, "kidney": 85})
    c.equal("names matched", dict(Counter(ln.rsplit(",", 1)[1] for ln in text.splitlines()[1:])),
            {"official symbol": 302, "earlier name or alias": 14})
    c.equal("terms with a direct annotation", len(direct), 9431)
    c.equal("terms in the GO graph", len(graph), 30927)
    c.done()
