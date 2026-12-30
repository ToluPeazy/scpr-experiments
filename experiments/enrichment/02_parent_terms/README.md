# Enrichment with parent terms: the optimal term sets

**Used in:** Functional enrichment, all tables  
**Status:** Optima final. The table with a charge per term waits for a longer run, and the solving times for one named machine

A gene annotated to a GO term also belongs to every term above it. With annotations passed up along `is_a` and `part_of`, which set of terms covers all listed genes and brings in the fewest other genes?

## What you need

- This repository, installed as the main README says.
- `data/enrichment/source/`: the source files of 00_sources
- Time: about 7 minutes for steps 1 and 2; up to 16 hours for step 3; several hours for step 4
- Machine behind the stored results: shared two-core cloud machine

## Steps

Run these in this folder. New results go to `new/`, so the stored ones in `results/` stay as they are.

**1. Build the instances, reduce them and solve them to a proved optimum with CP-SAT**

```
python solve.py --limit 600 --out new
```

Makes [`optimum.jsonl`](results/optimum.jsonl).

**2. Make the tables**

```
python make_tables.py --out new
```

Makes [`instances.tex`](results/instances.tex), [`optima.tex`](results/optima.tex), [`terms.tex`](results/terms.tex).

terms.tex names the terms of one optimal set. Another optimal set gives another list.

**3. Solve again with a charge of 10, 25, 50 and 100 for each term, then make the tables again**

```
python solve.py --charges 10 25 50 100 --limit 3600 --out new
python make_tables.py --out new
```

Not run yet. It writes charges.jsonl and charges.tex, which have no stored version. Safe to stop and start again: finished rows are skipped.

**4. Time CP-SAT and HiGHS, with and without the reduction**

```
python time_solvers.py --out new
```

Not run yet on one named machine, so nothing is stored. It writes times.jsonl: three repeats with the reduction, at most 30 minutes each, and one run without it, at most 10 minutes. CP-SAT uses eight workers and starts from the greedy answer; HiGHS uses one thread and starts from nothing.

**5. Draw the size of each instance (Figure 1) and the terms of the optimal sets (Figure 2)**

```
python make_figures.py --out new
```

Makes [`reduction.pdf`](results/reduction.pdf), [`selected.pdf`](results/selected.pdf).

Needs matplotlib. Draws from optimum.jsonl.

All steps in one go, from the top folder: `python reproduce.py run enrichment/02_parent_terms`, then `python reproduce.py compare enrichment/02_parent_terms`.

## What you should see

- Other genes and terms at the optimum: lung 3,910 and 62, cervical 5,771 and 55, colitis 3,297 and 40, kidney 2,773 and 58.
- Terms before the reduction, after Rules 1 and 2, and after the bound: lung 1,692, 622, 596; cervical 1,678, 766, 690; colitis 1,390, 507, 232; kidney 1,869, 616, 575.
- Each result line has a checksum of its instance. It must match on any machine.

## Quick check

`python reproduce.py check enrichment/02_parent_terms` builds all four instances again, tests the stored term sets and solves colitis again. About 20 seconds.

## Limits

- An optimum need not be unique. On the lung list two runs gave different sets of 62 terms with the same 3,910 other genes, so compare the counts and not the terms.
- Four gene lists, all from one paper.
- The provisional charge table in the draft came from a trial run of three minutes per case and is not stored here.

## Files

[`check.py`](check.py), [`make_figures.py`](make_figures.py), [`make_tables.py`](make_tables.py), [`solve.py`](solve.py), [`time_solvers.py`](time_solvers.py). `reproduce.py docs` writes this page from [`experiment.toml`](experiment.toml); change that file, not this one.
