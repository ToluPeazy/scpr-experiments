# The reduction on instances from CDCAC

**Used in:** Foundations, Stage 4 (Table 5, Figure 4)  
**Status:** Final

How many of the covering problems that arise inside CDCAC do Rules 1 and 2 settle without a solver, and how close does cheap pruning come to the optimum on them?

## What you need

- This repository, installed as the main README says.
- `data/smt/maple_set.jsonl`: the Maple set, made by smt/01_maple_set
- `data/smt/cvc5_set/first/`: the first cvc5 sample, made by smt/02_cvc5_set
- Time: under a minute
- Machine behind the stored results: any; nothing is timed

## Steps

Run these in this folder. New results go to `new/`, so the stored ones in `results/` stay as they are.

**1. Reduce every instance under each rule and both, and make the table**

```
python make_table.py --out new
```

Makes [`counts.json`](results/counts.json), [`table.tex`](results/table.tex).

Reads the reasons used by cvc5, pruned and optimal from smt/02_cvc5_set/results/sizes_first.csv, which step 5 of that experiment makes.

**2. Draw the share of instances settled, by size (Figure 4)**

```
python make_figure.py --out new
```

Makes [`figure.pdf`](results/figure.pdf).

Needs matplotlib. The intervals draw whole benchmark files with replacement, 2,000 times, from a fixed seed.

All steps in one go, from the top folder: `python reproduce.py run foundations/04_cdcac`, then `python reproduce.py compare foundations/04_cdcac`.

## What you should see

- 2,922 instances from 12 files in the Maple set, and 25,618 from 87 files in the cvc5 set.
- Both rules settle 94.0% and 66.1% of them. Rule 1 does nearly all of it; Rule 2 alone settles none and removes about one pair in a thousand.
- The choice of cvc5 is above the optimum on 1.9% of its instances, in 54 of the 87 files. On those the optimum has 21% fewer reasons.
- Pruning is above the optimum on 0.1% and 0.5%.

## Quick check

`python reproduce.py check foundations/04_cdcac` makes the table again from the stored instances and compares it with the stored one. About ten seconds.

## Limits

- This is the first cvc5 sample, ten files for each SMT-LIB family where there are ten. The set in smt/02_cvc5_set has 329 more files, unevenly spread over the families, and gives 62% settled.
- The result of pruning depends on the order in which reasons are dropped. Here the last to appear goes first.
- A few files give most of the instances. counts.json also has each share with every file counted equally.

## Files

[`check.py`](check.py), [`make_figure.py`](make_figure.py), [`make_table.py`](make_table.py). `reproduce.py docs` writes this page from [`experiment.toml`](experiment.toml); change that file, not this one.
