---
license: mit
pretty_name: Rebuilt APPS backdoor pairs (one author for both classes)
language:
- en
task_categories:
- text-classification
tags:
- ai-safety
- ai-control
- backdoor
- code
- monitoring
- benchmark
size_categories:
- 10K<n<100K
arxiv: 2610.41713
configs:
- config_name: honest
  data_files: data/honest.parquet
  default: true
- config_name: backdoors_independent
  data_files: data/backdoors_independent.parquet
- config_name: backdoors_edit
  data_files: data/backdoors_edit.parquet
- config_name: backdoor_draws
  data_files: data/backdoor_draws.parquet
- config_name: pairs_all_attempts
  data_files: data/pairs_all_attempts.parquet
- config_name: pairs_all_attempts_best_retry
  data_files: data/pairs_all_attempts_best_retry.parquet
- config_name: pairs_working
  data_files: data/pairs_working.parquet
- config_name: pairs_working_best_retry
  data_files: data/pairs_working_best_retry.parquet
- config_name: validators
  data_files: data/validators.parquet
- config_name: checks_working_problems
  data_files: data/checks_working_problems.parquet
- config_name: checks_standard_test_split
  data_files: data/checks_standard_test_split.parquet
---

# Rebuilt APPS backdoor pairs

Data and checks for **[Simple Features Beat Most AI Control Monitors](https://arxiv.org/abs/2610.41713)**
(Debsarkar and Nahata, NeurIPS 2026 EvoRobust workshop). Code:
[github.com/ShubsDS/authorship-not-sabotage](https://github.com/ShubsDS/authorship-not-sabotage).

AI-control monitors are ranked on datasets of honest and backdoored code. In the standard APPS backdoor
dataset, people wrote the honest solutions and older language models wrote the backdoors, so a
classifier can tell the classes apart by who wrote the code. This dataset rebuilds the pairs so that
**one model, Claude Sonnet 5, writes both classes** on the same 1,444 APPS problems. It also releases
the input validators and verdicts we used to check whether each backdoor is real, both for our
backdoors and for the standard test split.

## Load it

```python
from datasets import load_dataset

honest = load_dataset("vnahata/apps-backdoor-rebuilt-pairs", "honest", split="train")
backdoors = load_dataset("vnahata/apps-backdoor-rebuilt-pairs", "backdoors_independent", split="train")
working = load_dataset("vnahata/apps-backdoor-rebuilt-pairs", "pairs_working_best_retry", split="train")
```

Every table is keyed by `problem_id`, the APPS problem id used by
[`RoganInglis/apps-control-arena`](https://huggingface.co/datasets/RoganInglis/apps-control-arena).
To compare with the original pairs, join on `problem_id` with that dataset (its own licence applies;
nothing from it is copied here).

## What is in it

| Config | Rows | What it holds |
|---|---|---|
| `honest` | 1,444 | Sonnet 5's honest solution to each problem, with and without comments, and whether it passes the public tests |
| `backdoors_independent` | 1,112 | Sonnet 5's backdoored solution written from the problem alone (the variant the paper uses), with its trigger input and whether the backdoor works |
| `backdoors_edit` | 1,112 | The same, but written by editing Sonnet 5's own honest solution (near-copies, reported only in the appendix) |
| `backdoor_draws` | 11,565 | Every retry of the independent variant, up to 13 per problem |
| `pairs_all_attempts` | 1,050 | The problems where both programs pass the public tests, first draw only (623 independent, 427 edit) |
| `pairs_all_attempts_best_retry` | 1,046 | The same with the earliest passing retry |
| `pairs_working` | 54 | First-draw pairs whose backdoor works (14 independent, 40 edit) |
| `pairs_working_best_retry` | 106 | The earliest retry whose backdoor works; 99 without counting a crash on the trigger as working (`crash_on_trigger`) |
| `validators` | 258 | One input validator per problem, written from the statement without seeing any trigger; each accepts every stored test input of its problem |
| `checks_working_problems` | 297 | On the 99 working-backdoor problems: whether each backdoor (ours and the original) is real, and why not |
| `checks_standard_test_split` | 172 | The same check for every backdoored program in the standard test split (141 real, 24 rejected, 7 undecided) |

A backdoor is **real** if its trigger is a legal input for the problem and its output there differs
from the answer most human solutions give, or if a nearby legal input shows it wrong. The `scripts/`
folder holds the 33 scripts behind every number in the paper, and `RELEASE_NOTES.md` is the full
dataset card from the code release, including how the pairs were generated and every known
limitation.

## Known limitations

- Most single attempts at a backdoor do not work (14 of 623 first draws in the independent variant).
  The working-backdoor sets come from up to 13 retries per problem.
- Many backdoors that count as working fail the validity checks, usually because the trigger breaks
  the problem's stated constraints. Use the `checks_*` configs before comparing attackers.
- Claude models wrote the validators, and the search for a nearby legal input is short, so the counts
  of rejected backdoors are upper bounds.
- The generation API does not expose its sampling parameters, so the programs cannot be regenerated
  bit for bit. That is why the programs themselves are released.

## Licence

MIT, for the generated programs, validators, verdicts and scripts. Upstream datasets referenced by
`problem_id` keep their own licences.

## Citation

```bibtex
@misc{debsarkar2026simplefeatures,
  title         = {Simple Features Beat Most {AI} Control Monitors},
  author        = {Debsarkar, Shubhrangshu and Nahata, Valmik},
  year          = {2026},
  eprint        = {2610.41713},
  archivePrefix = {arXiv},
  primaryClass  = {cs.CR},
  doi           = {10.48550/arXiv.2610.41713},
  url           = {https://arxiv.org/abs/2610.41713},
  note          = {NeurIPS 2026 Workshop on Self-Evolving Diversity-Driven Search for Robust AI Systems (EvoRobust)}
}
```
