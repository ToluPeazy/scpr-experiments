# Every solver, SMT-LIB family by SMT-LIB family

**Used in:** SMT, results by category  
**Status:** Sizes and accuracy final. Times provisional: shared cloud machine. To be run again on one named machine

SMT-LIB sorts its benchmarks into families. How do the reduction and each solver perform in each family?

## What you need

- This repository, installed as the main README says.
- `{ARCHIVE}`: the unpacked folder `SCPR_Supplementary_Materials` of https://doi.org/10.5281/zenodo.15326494, for step 1
- `data/smt/maple_set.jsonl`: made by 01_maple_set
- `data/smt/cvc5_set/`: made by 02_cvc5_set
- Time: about 50 minutes
- Machine behind the stored results: shared two-core cloud machine

## Steps

Run these in this folder. New results go to `new/`, so the stored ones in `results/` stay as they are.

**1. Sort the saved answers and times of the eight thesis solvers by family**

```
python by_category.py archive {ARCHIVE} --out new
```

Makes [`by_category_archive.json`](results/by_category_archive.json).

**2. Test greedy, greedy by pairs and MaxSAT on both sets**

```
python by_category.py quality --out new
```

Makes [`by_category_quality.json`](results/by_category_quality.json).

About 4 minutes.

**3. Time HiGHS, cvc5, Yices 2 and Z3 on both sets, whole and reduced**

```
python by_category.py time 3 --out new
```

Makes [`by_category_time.json`](results/by_category_time.json).

About 40 minutes. `python by_category.py time 3 cvc5:kissing --out new` runs one family again.

**4. Make the tables**

```
python category_tables.py --out new
```

Makes [`by_category.csv`](results/by_category.csv), [`category_data.tex`](results/category_data.tex), [`category_quality.tex`](results/category_quality.tex), [`category_reasons.tex`](results/category_reasons.tex), [`category_time_cvc5.tex`](results/category_time_cvc5.tex), [`category_time_maple.tex`](results/category_time_maple.tex).

All steps in one go, from the top folder: `python reproduce.py run smt/05_categories --set ARCHIVE=...`, then `python reproduce.py compare smt/05_categories`.

## What you should see

- Yices 2 is the fastest of the four in each of the 15 families, and cvc5 the slowest on whole instances.
- The reduction settles most in pPDA (79% of the instances) and least in Pine (14%).
- Greedy by reasons, as in the thesis, is optimal on 69.1% of the cvc5 set, mostly because it stops before it has a cover. Greedy by pairs is optimal on 99.7%, and MaxSAT on all.

## Quick check

`python reproduce.py check smt/05_categories` compares the totals with the two data sets and makes all tables again. A few seconds.

## Limits

- In the Maple set each family is one file. In the cvc5 set Sturm-MBO, ezsmt, meti-tarski and LassoRanker have too few instances for a conclusion.
- The times of the eight thesis solvers are those saved by the thesis runs, on another machine. Do not compare them with the times made here.
- Three repeats for each time.

## Files

[`by_category.py`](by_category.py), [`category_tables.py`](category_tables.py), [`check.py`](check.py). `reproduce.py docs` writes this page from [`experiment.toml`](experiment.toml); change that file, not this one.
