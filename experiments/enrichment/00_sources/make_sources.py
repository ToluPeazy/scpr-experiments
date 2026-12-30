"""Make the three source files of the enrichment experiments from what the databases gave.

Usage: python make_sources.py [BIOMART_FOLDER GO_BASIC.obo] [--out FOLDER]

  gene_ids.csv                      from mygene_2026-12-29.json, stored in data/enrichment/source: the four published
                                    lists and the records that MyGene.info returned for each name. A record whose
                                    official symbol is the listed name wins; otherwise the record found by an earlier
                                    name is taken.
  go_bp_ensembl116.tsv.gz           from BIOMART_FOLDER, tab-separated BioMart tables with the columns of COLUMNS:
                                    for each biological process term, the genes annotated to it
  go_bp_graph_2026-11-13.obo.gz     from GO_BASIC.obo: the biological process terms and the fields of KEEP

Without the two downloads only gene_ids.csv is made. Without --out the files go to data/enrichment/source.
"""

from __future__ import annotations

import csv
import gzip
import io
import json
import sys
from collections import defaultdict
from pathlib import Path

from scpr.experiment import out_folder
from scpr.go import SOURCE

COLUMNS = ("entrezgene_id", "go_id", "name_1006", "namespace_1003")
KEEP = ("id", "name", "namespace", "is_a", "relationship", "is_obsolete", "replaced_by")


def gene_ids() -> str:
    out = io.StringIO()
    w = csv.writer(out, lineterminator="\n")
    w.writerow(["dataset", "geo_accession", "listed_symbol", "entrez_id", "current_symbol", "matched_on"])
    for name, d in json.loads((SOURCE / "mygene_2026-12-29.json").read_text(encoding="utf-8")).items():
        for symbol in d["listed"]:
            found = [r for r in d["records"] if r["query"] == symbol and r["entrezgene"]]
            official = [r for r in found if r["symbol"] == symbol]
            record, = official or found              # stops if a name is not exactly one gene
            w.writerow([name, d["geo_accession"], symbol, record["entrezgene"], record["symbol"],
                        "official symbol" if official else "earlier name or alias"])
    return out.getvalue()


def annotations(folder: Path) -> str:
    name, genes = {}, defaultdict(set)
    for path in sorted(folder.glob("*.tsv")):
        with open(path, encoding="utf-8", newline="") as fh:
            for row in csv.DictReader(fh, delimiter="\t", quoting=csv.QUOTE_NONE):
                gene, term, label, space = (row[c] for c in COLUMNS)
                if gene and term and space == "biological_process":
                    name.setdefault(term, label)
                    genes[term].add(int(float(gene)))
    lines = [f"{t}\t{name[t]}\t{' '.join(sorted(map(str, genes[t]), key=int))}" for t in sorted(genes)]
    return "go_id\tname\tentrez_ids\n" + "\n".join(lines) + "\n"


def graph(path: Path) -> str:
    out = ["! Biological process terms of Gene Ontology release 2026-11-13 (go-basic.obo), cut to the fields that scpr.go reads.",
           "! Gene Ontology Consortium, CC BY 4.0, https://geneontology.org", ""]
    for block in path.read_text(encoding="utf-8").split("\n\n"):
        lines = block.strip().split("\n")
        if lines[0] != "[Term]" or "namespace: biological_process" not in lines:
            continue
        kept = [ln for ln in lines[1:] if ln.split(": ")[0] in KEEP]
        out += ["[Term]", *(ln for ln in kept if not ln.startswith("relationship") or " part_of " in ln), ""]
    return "\n".join(out) + "\n"


def main() -> None:
    folder = out_folder(__file__, SOURCE)
    (folder / "gene_ids.csv").write_text(gene_ids(), encoding="utf-8", newline="\n")
    made = ["gene_ids.csv"]
    if len(sys.argv) == 3:
        for name, text in (("go_bp_ensembl116.tsv.gz", annotations(Path(sys.argv[1]))),
                           ("go_bp_graph_2026-11-13.obo.gz", graph(Path(sys.argv[2])))):
            with gzip.GzipFile(folder / name, "wb", mtime=0) as fh:
                fh.write(text.encode())
            made.append(name)
    print("wrote", ", ".join(made), "to", folder)


if __name__ == "__main__":
    main()
