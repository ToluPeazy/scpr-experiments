# 500 small instances: the reduction and the saved answers

**Used in:** Foundations, Stage 1 (Tables 1 and 2)  
**Status:** Final

How were the 500 small random instances of the thesis made, how much do Rules 1 and 2 remove from them, do they keep the optimum, and are the answers that the thesis saved for eight solvers correct?

## What you need

- This repository, installed as the main README says.
- `{ARCHIVE}`: the unpacked folder `SCPR_Supplementary_Materials` of https://doi.org/10.5281/zenodo.15326494
- `data/foundations/small500_sizes.csv`: the number and the three sizes of each instance
- `data/foundations/small500.jsonl`: the 500 instances, made by step 1
- `data/enrichment/thesis/`: the four enrichment instances of the thesis, as archived on Zenodo
- Time: about 10 minutes
- Machine behind the stored results: any; nothing is timed

## Steps

Run these in this folder. New results go to `new/`, so the stored ones in `results/` stay as they are.

**1. Generate the 500 instances from their sizes and numbers**

```
python generate.py --out new
```

Makes [`small500.jsonl`](../../../data/foundations/small500.jsonl).

**2. Test the saved answers of the eight solvers against the archived instances**

```
python recheck.py {ARCHIVE} --out new
```

Makes [`checked.json`](results/checked.json), [`checked.tex`](results/checked.tex).

Also reads the 500 instances from the archive and writes them in the same form as step 1, which shows that the two agree.

**3. Apply the thesis code and Rules 1 and 2, and prove each optimum before and after**

```
python reduction_sizes.py --out new
```

Makes [`sizes.json`](results/sizes.json), [`table1.tex`](results/table1.tex).

This step reads the stored instances and needs no archive.

All steps in one go, from the top folder: `python reproduce.py run foundations/01_small_instances --set ARCHIVE=...`, then `python reproduce.py compare foundations/01_small_instances`.

## What you should see

- Step 1 gives exactly the 500 archived instances.
- The thesis code gives the sizes of the thesis, Table 5.3: 26,288 elements, 6,257 reasons, 17,855 pairs.
- Rules 1 and 2, repeated until nothing changes, leave 26,103 elements, 6,042 reasons and 16,968 pairs.
- Both keep the optimum on all 500 instances. The mean optimum is 2.644.
- Saved answers before the reduction: the integer program and SAT are optimal on 500, partial MaxSAT on 498, greedy and MLSES-CC on 455.

## Quick check

`python reproduce.py check foundations/01_small_instances` generates and reduces all 500 instances again and proves every optimum again. About a minute.

## Limits

- The thesis drew the three sizes of each instance without a seed, so they are stored and cannot be drawn again. The generator uses |U| from 10 to 100, |R| from 5 to 20 and |E| from 10 to 150.
- The answers of the genetic algorithm, simulated annealing, particle swarm and MLSES-CC come from the thesis runs. They are tested here and not run again.
- reduction_sizes.py also reports the Maple set and the four thesis enrichment instances, from the files in data/.

## Files

[`check.py`](check.py), [`generate.py`](generate.py), [`recheck.py`](recheck.py), [`reduction_sizes.py`](reduction_sizes.py). `reproduce.py docs` writes this page from [`experiment.toml`](experiment.toml); change that file, not this one.
