# Gene lists, annotations and the GO graph

**Used in:** Functional enrichment, Data  
**Status:** Final

Where do the genes and annotations of the enrichment paper come from, and how do the three source files follow from what the databases gave?

## What you need

- This repository, installed as the main README says.
- `{BIOMART}`: folder with the BioMart tables of step 2
- `{GO_OBO}`: `go-basic.obo` of the Gene Ontology release of 13 November 2026 (SHA-256 `6d670bd7e04246f1057acdca152f84c2536efc2f074715163904b6df8513592c`), step 3
- `data/enrichment/source/mygene_2026-12-29.json`: the four gene lists and the MyGene.info records for each name
- Time: about an hour by hand for the downloads, then a minute
- Machine behind the stored results: any; nothing is timed

## Steps

Run these in this folder. New results go to `new/`, so the stored ones in `results/` stay as they are.

**1. Take the gene lists from the paper that published them, and look up each name in MyGene.info** (by hand)

The lists are in the supplement of Sun et al. (2018), Scientific Reports 8:13085, https://doi.org/10.1038/s41598-018-31396-4: lung cancer GSE4115, cervical cancer GSE9750, ulcerative colitis GSE11223 and clear-cell renal cell carcinoma GSE36895. The query used the scopes `symbol,alias`, species human, and the fields `symbol,entrezgene,type_of_gene,name`. The stored JSON file holds the lists and the answer, so this step does not have to be repeated.

**2. Export the GO annotations from Ensembl BioMart, release 116** (by hand)

Dataset `hsapiens_gene_ensembl`. Filters: gene type `protein_coding` and chromosomes 1 to 22, X, Y and MT. Attributes, in this order: `ensembl_gene_id`, `entrezgene_id`, `hgnc_symbol`, `go_id`, `name_1006`, `namespace_1003`, `go_linkage_type`. Save as tab-separated files that end in `.tsv`, one for each chromosome or one for all, with these internal names as the header line. All evidence codes are kept.

**3. Download the GO graph** (by hand)

`go-basic.obo` of release 2026-11-13 from https://release.geneontology.org. Gene Ontology data is CC BY 4.0.

**4. Make the three source files**

```
python make_sources.py {BIOMART} {GO_OBO} --out new
```

Makes [`gene_ids.csv`](../../../data/enrichment/source/gene_ids.csv), [`go_bp_ensembl116.tsv.gz`](../../../data/enrichment/source/go_bp_ensembl116.tsv.gz), [`go_bp_graph_2026-11-13.obo.gz`](../../../data/enrichment/source/go_bp_graph_2026-11-13.obo.gz).

All steps in one go, from the top folder: `python reproduce.py run enrichment/00_sources --set BIOMART=... --set GO_OBO=...`, then `python reproduce.py compare enrichment/00_sources`.

## What you should see

- Four published lists with 81, 94, 56 and 85 genes (lung, cervical, colitis, kidney). Each of the 316 names is one gene: 302 by official symbol, 14 by an earlier name.
- 9,431 biological process terms with a direct annotation.
- 30,927 biological process terms in the GO graph.

## Quick check

`python reproduce.py check enrichment/00_sources` makes gene_ids.csv again from the stored MyGene.info answer and counts the terms in the two GO files. A second.

## Limits

- MyGene.info changes daily, so its answer of 29 December 2026 is stored. A new query may match a name differently.
- Ensembl replaces its current release every few months. Use release 116, from the Ensembl archive once it is no longer current.
- The lists come from microarray studies and are used as published.

## Files

[`check.py`](check.py), [`make_sources.py`](make_sources.py). `reproduce.py docs` writes this page from [`experiment.toml`](experiment.toml); change that file, not this one.
