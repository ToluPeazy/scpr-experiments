# Data: where it comes from and on which terms

The instances made for this project are licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), like the Zenodo archive that they extend. Material from other sources keeps its own terms. `SHA256SUMS.csv` has a checksum for each file.

| Files | Source | Terms |
|---|---|---|
| `foundations/`, `smt/maple_set.jsonl`, `enrichment/thesis/` | A. T. Babatunde, supplementary files for the SCPR, [10.5281/zenodo.15326494](https://doi.org/10.5281/zenodo.15326494) | CC BY 4.0 |
| `smt/cvc5_set/`, `smt/benchmarks.csv` | Recorded for this project from the SMT-LIB benchmarks of the 2024 release, [10.5281/zenodo.11061097](https://doi.org/10.5281/zenodo.11061097). The files give the names of the benchmarks and the covering problems, not the benchmarks themselves | CC BY 4.0 |
| Gene lists in `enrichment/source/gene_ids.csv` and `mygene_2026-12-29.json` | D. Sun, Y. Liu, X.-S. Zhang and L.-Y. Wu, "CEA: Combination-based gene set functional enrichment analysis", *Scientific Reports* 8:13085 (2018), [10.1038/s41598-018-31396-4](https://doi.org/10.1038/s41598-018-31396-4) | CC BY 4.0 |
| Gene records in the same two files | [MyGene.info](https://mygene.info), queried on 29 December 2026 | [Terms of MyGene.info](https://mygene.info/terms) |
| `enrichment/source/go_bp_ensembl116.tsv.gz` | [Ensembl](https://www.ensembl.org) release 116 through BioMart, with Gene Ontology annotations | [No restrictions from Ensembl](https://www.ensembl.org/info/about/legal/disclaimer.html); Gene Ontology data CC BY 4.0 |
| `enrichment/source/go_bp_graph_2026-11-13.obo.gz` | [Gene Ontology](https://geneontology.org) release 2026-11-13, cut to the biological process terms and seven fields | CC BY 4.0 |
| `enrichment/direct_terms/` | Built from the four sources above | CC BY 4.0 for what this project adds |
