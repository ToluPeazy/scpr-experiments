# Enrichment with direct annotations only

**Used in:** Functional enrichment, earlier draft; kept for comparison  
**Status:** Sizes and optima final. Times provisional: one repeat on a shared cloud machine

With each gene annotated only to the GO terms that name it directly, what are the optimal term sets for the four gene lists, and which exact methods find them within 60 seconds? The current draft uses parent terms instead (02_parent_terms).

## What you need

- This repository, installed as the main README says.
- `data/enrichment/source/`: the source files of 00_sources
- `data/enrichment/direct_terms/`: the four instances, made by step 1
- Time: about 15 minutes
- Machine behind the stored results: shared two-core cloud machine

## Steps

Run these in this folder. New results go to `new/`, so the stored ones in `results/` stay as they are.

**1. Build the instances and compare them with the stored ones**

```
python build_instances.py --check
```

**2. Run six solvers on each instance, whole and reduced**

```
python run.py config.toml --out new
```

Makes [`runs.jsonl`](results/runs.jsonl).

**3. Make the tables**

```
python make_tables.py ../../../data/enrichment/direct_terms/summary.json --out new
```

Makes [`reduction.tex`](results/reduction.tex), [`solvers_whole.tex`](results/solvers_whole.tex), [`solvers_reduced.tex`](results/solvers_reduced.tex).

**4. List the GO terms behind each optimum**

```
python select_terms.py --out new
```

Makes [`selected_terms.csv`](results/selected_terms.csv).

`--ties` also finds out whether a term is in every optimal set. That takes about an hour and fills the last column, which compare leaves out.

All steps in one go, from the top folder: `python reproduce.py run enrichment/01_direct_terms`, then `python reproduce.py compare enrichment/01_direct_terms`.

## What you should see

- Fewest other genes: lung 1,970, cervical 4,071, colitis 1,850, kidney 1,745.
- Every run that proves an optimum gives these numbers, with and without the reduction.

## Quick check

`python reproduce.py check enrichment/01_direct_terms` builds the four instances again, tests all stored answers and makes the tables again. A second.

## Limits

- Direct annotations miss genes that are annotated only to a more specific term.
- One repeat for each run. Raise `repeats` in config.toml before quoting any time.
- Several term sets can tie, so another solver version may name different terms with the same counts.

## Files

[`build_instances.py`](build_instances.py), [`check.py`](check.py), [`config.toml`](config.toml), [`make_tables.py`](make_tables.py), [`run.py`](run.py), [`select_terms.py`](select_terms.py). `reproduce.py docs` writes this page from [`experiment.toml`](experiment.toml); change that file, not this one.
