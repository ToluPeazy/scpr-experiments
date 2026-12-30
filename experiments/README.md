# Experiments

Each folder holds one experiment: its question, its steps, the result to expect and its limits.

| Experiment | Used in | Status |
|---|---|---|
| [enrichment/00_sources](enrichment/00_sources/README.md): Gene lists, annotations and the GO graph | Functional enrichment, Data | Final |
| [enrichment/01_direct_terms](enrichment/01_direct_terms/README.md): Enrichment with direct annotations only | Functional enrichment, earlier draft; kept for comparison | Sizes and optima final. Times provisional: one repeat on a shared cloud machine |
| [enrichment/02_parent_terms](enrichment/02_parent_terms/README.md): Enrichment with parent terms: the optimal term sets | Functional enrichment, all tables | Optima final. The table with a charge per term waits for a longer run, and the solving times for one named machine |
| [foundations/01_small_instances](foundations/01_small_instances/README.md): 500 small instances: the reduction and the saved answers | Foundations, Stage 1 (Tables 1 and 2) | Final |
| [foundations/02_size_grid](foundations/02_size_grid/README.md): The size grid: exact solvers with and without the reduction | Foundations, Stage 2 (Table 3, Figure 2) | Final |
| [foundations/03_presolve](foundations/03_presolve/README.md): The reduction against the presolve of a modern solver | Foundations, Stage 3 (Table 4, Figure 3) | Final |
| [foundations/04_cdcac](foundations/04_cdcac/README.md): The reduction on instances from CDCAC | Foundations, Stage 4 (Table 5, Figure 4) | Final |
| [smt/01_maple_set](smt/01_maple_set/README.md): The Maple set: instances from CDCAC in Maple | SMT, Data; Foundations, Stage 4 | Final |
| [smt/02_cvc5_set](smt/02_cvc5_set/README.md): The cvc5 set: instances recorded from cvc5 | SMT, Data; Foundations, Stage 4 | Final |
| [smt/03_solver_times](smt/03_solver_times/README.md): Four solvers on the Maple set, with and without the reduction | SMT, solver comparison | Times provisional: shared cloud machine. To be run again on one named machine |
| [smt/04_generated](smt/04_generated/README.md): Four solvers on larger generated instances | SMT, solver comparison | Times provisional: shared cloud machine. To be run again on one named machine |
| [smt/05_categories](smt/05_categories/README.md): Every solver, SMT-LIB family by SMT-LIB family | SMT, results by category | Sizes and accuracy final. Times provisional: shared cloud machine. To be run again on one named machine |

To add one, copy `_template` and follow [CONTRIBUTING.md](../CONTRIBUTING.md).
