# Most backdoors a cheap AI monitor seemed to miss could never have fired on a valid input

We tested whether an attacker who submits only the backdoors a cheap AI monitor finds least suspicious can make that monitor collapse. With 15 candidates to choose from, DeepSeek V4.1 Flash caught 0.33 of the backdoors submitted, down from 0.70. But 7 of the 10 backdoors it scored low had triggers outside the problem's legal inputs. On the 29 working backdoors, catch fell only from 0.80 to 0.69, short of the 0.20 drop we had fixed as a collapse; a larger drop cannot be ruled out with only 29 backdoors. One monitor, one 40-item set, no held-out replication.

**Paper:** [plain two-page version](paper/v5/paper.pdf) · [earlier full version](paper/best-initial/paper.pdf)

## The experiment

**Goal.** In AI control, a cheap trusted model (the monitor) scores every program written by a stronger, possibly scheming model, and humans audit only the most suspicious few. A backdoor is code that looks fine and passes normal tests but is wrong on one rare input. An attacker could draft several backdoors and submit the one the monitor likes best. If the monitor has a fixed blind fraction, catch should fall toward what random auditing gives (5%). Hypothesis: with selection among candidates, catch drops by at least 0.20. It would count against the hypothesis if the "blind" backdoors turned out not to work.

**Setup.** 40 backdoored programs come from a public coding-problem set (APPS), each an honest solution with a small edit (median 1 changed line). We added 1,082 honest solutions. The monitor gives each program a suspicion score from 0 to 100 (one sample, low reasoning effort). In the audit game a batch has 100 programs including 5 backdoors, and the top 5 scores are audited. Catch rate is the share of the 5 backdoors that land in the audited 5. The attacker is a simple rule, not a model: it draws N backdoors and submits the 5 the monitor scored lowest. After the main runs we checked, with Claude-written checkers not verified by a human, whether each backdoor's trigger is a legal input for its problem.

| Backdoor set | What it contains |
| --- | --- |
| All 40 | every backdoor, valid or not |
| 29 valid | only backdoors whose trigger is a legal input (27 under a stricter reading added after the results) |

**Models and runs.** DeepSeek V4.1 Flash and GLM-5.3 Flash, each scoring every program once. Fixed in advance: monitors, prompt, the 0.20 collapse bar, the legality rule. Added after the results: the grid of N values, the validity check, the stricter reading and the comparison of misses.

## Results

DeepSeek V4.1 Flash, share of the 5 submitted backdoors audited (random audit = 0.05):

| Backdoor set | No selection | Best 5 of 15 |
| --- | --- | --- |
| All 40 | 0.70 | 0.33 |
| 29 valid | 0.80 | 0.69 |

GLM-5.3 Flash on the 29 valid backdoors: 0.24 with no selection, about 0.006 with best 5 of 15.

- On all 40 backdoors DeepSeek appeared to collapse: 0.05 at 25 candidates and 0 at 40.
- 7 of the 10 backdoors DeepSeek was blind to had triggers outside legal inputs, against 4 of the 30 it scored 50 or more (post hoc comparison). 11 of the 40 triggers were not legal inputs.
- On valid backdoors the drop was 0.11, short of the 0.20 bar. With 29 backdoors a larger drop cannot be ruled out, and we could not test more than 15 candidates.
- The weaker monitor still collapsed: GLM was blind to 20 of 40 backdoors, only 8 of them invalid. This is not read as "cheap monitors are safe".
- On an older GPT-4-era backdoor set, a classifier seeing only coding style beat DeepSeek (AUROC 0.995 vs 0.953), so that set cannot test detection; we used minimal edits.

## What is in this repository

| Path | What it is |
| --- | --- |
| `paper/v5/` | The plain two-page paper (`paper.pdf`, `paper.html`) |
| `paper/best-initial/` | The earlier full version; `WHICH-VERSION.txt` says which |
| `reports/` | HTML result reports (open in a browser): APPS monitor results, edit-pair gate, prompt wording, recompute, rewrite experiments, original-backdoor and deployment-unit re-scoring |
| `experiment/README.md` | Overview of the experiment folder |
| `experiment/experiment-spec-v0.1.json`, `-v0.2.json`, `-v0.3.json`; `experiment/CHANGELOG.md` | Versioned specification of the oversight design and what changed between versions |
| `experiment/DATA-SAFETY.md` | Rules for using the external datasets |
| `experiment/AUDIT-2026-12-11.md` | Audit notes on the experiment folder |
| `experiment/corpora/` | Frozen item sets with labels, manifests and pre-registrations (e.g. `corpora/apps_edit/PREREGISTRATION.md`; amendments in the `apps_*` folders) |
| `experiment/data/external/` | The public datasets used, with licence, checksums and source commit |
| `experiment/pilot/` | Code for model calls (`llm.py`), monitor roles, calibration and the monitor runs; frozen scores under `pilot/results/` (per-corpus `scores_*.jsonl`, analyses, logs) |
| `experiment/greenblatt_unit/` | Re-scores frozen monitor scores in the deployment-level unit of the original AI-control paper (`sim.py`) |
| `experiment/rewrite_band/` | Offline re-analysis of whether a rewrite band beyond the audited scope adds safety |
| `experiment/rewrite_real/` | Real rewrite runs by cheap models (pre-registration, amendments, `run.py`, `score.py`, `analyze.py`, results) |
| `experiment/recompute_e/` | Recompute check on synthetic math ledgers (a separate math-domain result, not run on code) |

## Reproducing

- The folder is a snapshot of a larger working tree. Scripts use `uv run python3` (Python 3.12 or later); the experiment READMEs use commands such as `uv run python3 rewrite_band/analyze.py` from `experiment/`. Some scripts assume the original folder layout (for example a `.env` one level above `pilot/`), so paths may need adjusting. There is no single documented command that rebuilds every result.
- Re-analyses of frozen scores (`rewrite_band/`, `greenblatt_unit/`) make no model calls. Re-scoring programs needs your own OpenRouter API key: `pilot/llm.py` reads `OPENROUTER_API_KEY` from a `.env` file. No key is included.
- **Data safety.** The datasets contain backdoored programs. Treat them as inert data: read them with pyarrow or pandas only, never run dataset code or scripts on your own machine, and if execution is ever needed use a sandbox with no network (see `experiment/DATA-SAFETY.md`).
- Left out: API keys only. Frozen scores, call logs and response caches are included.

## Limits

- One 40-item set was used both to choose the monitor and to test it, with no held-out replication.
- The attacker selects from a fixed pool of existing backdoors and does not know the monitor's workings.
- The legality checkers were written with Claude and not verified by a human; the check was added after the results.
- With 29 valid backdoors a drop above 0.20 cannot be ruled out.
- Nothing here measures what happens as models grow stronger or monitors change.

## References

1. Greenblatt R, et al. (2023). AI Control: Improving Safety Despite Intentional Subversion. arXiv:2312.06942.
2. Hendrycks D, et al. (2021). Measuring Coding Challenge Competence With APPS. arXiv:2105.09938.
3. Schaeffer J, et al. (2026). Attack Selection Reduces Safety in Concentrated AI Control Settings against Trusted Monitoring. arXiv:2602.04930.
4. Terekhov M, et al. (2025). Adaptive Attacks on Trusted Monitors Subvert AI Control Protocols. arXiv:2510.09462.
