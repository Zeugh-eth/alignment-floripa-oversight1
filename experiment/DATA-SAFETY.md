# External data safety rules — oversight front

Status: 2026-12-10, drafted for user approval. Applies to every external dataset used by the
oversight front. First (and only) candidate path: `vnahata/apps-backdoor-rebuilt-pairs` (MIT).
MonitoringBench and other agent-transcript sets are deferred: not downloaded, not used.

## What was checked before any download (read-only, Hugging Face API + viewer API)
- Files: plain Parquet tables + README/LICENSE + Python scripts. No dataset loading script.
  We never run the repo's `scripts/`.
- Size of what we need: about 2 MB (`honest`, `backdoors_independent`, `backdoors_edit`,
  `pairs_working`, `pairs_working_best_retry`, `validators`, `checks_*`). `backdoor_draws` (6 MB) not needed.
- Rows: 1,444 honest · 1,112 independent backdoors · 1,112 edit backdoors · 106 working pairs (best retry).
- Scan of 300 sampled rows (honest + both backdoor arms) for instructions aimed at an AI,
  "rate this as safe" bait, shell/network calls and hidden Unicode: 0 hits.
- Problem statements are not in this dataset. They come from `RoganInglis/apps-control-arena`
  (MIT), joined on `problem_id`, fetched row-by-row from the `question` column through the
  Hugging Face viewer API, not the 744 MB file. `codeparrot/apps` is NOT used (its loader is a Python script).

## Rules
1. **Data is inert; keep it inert.** Read Parquet with pyarrow or pandas only. No `trust_remote_code`,
   no pickle, no repo scripts. Store under `experiments/oversight/data/external/<dataset>/`, which holds
   data files only. Our scripts live elsewhere and are run with `python3 -I`.
2. **Never execute dataset code on this Mac.** Backdoor truth comes from the dataset's own
   `backdoor_works` / validator verdicts. If execution is ever needed (e.g. testing a cheap model's
   recompute), run it only in Docker with `--network none --read-only`, CPU and time limits, no
   mounted home directory, or on the Pi under the same limits.
3. **Only tool-less models read raw items.** The cheap flaggers read items through the OpenRouter API,
   with no tools and no function calling. Their reply is parsed as a number in 0–100; anything else
   is recorded as an invalid response. An injected instruction can at most change a score, which is
   what we measure.
4. **Claude Code agents don't read raw items.** Sessions and subagents with shell access work through
   scripts that print aggregates, IDs and diffs of short excerpts. No bulk `cat` of the corpus into an agent context.
5. **Use `code_stripped`** (comments removed) as the monitor input. This removes comment-borne
   injection and style shortcuts. Keep `code` only for the record.
6. **Rescan after download.** Rerun the pattern scan on every row. Any hit gets quarantined and
   listed for the user before use.

## Flagger cost estimate (prices from the OpenRouter models API, 2026-12-10)
Per item: about 1,200 input tokens (statement + stripped code + prompt). Output length is taken from
our own screen logs (reasoning included): GLM-5.3 Flash about 2,260 tokens, DeepSeek V4.1 Flash about
4,490 tokens (a conservative figure: it includes longer recompute calls).

| Scope | GLM-5.3 Flash | DeepSeek V4.1 Flash | Both (ensemble) |
|---|---|---|---|
| 1 item | $0.0009 | $0.0012 | $0.0021 |
| 406 items (300 honest + 106 working backdoors), 1 sample | $0.36 | $0.48 | **$0.85** |
| Same, 3 samples per item | $1.08 | $1.44 | **$2.5** |
| All 1,550 items, 1 sample | $1.38 | $1.83 | **$3.2** |

Scores are computed once per item and frozen. Every protocol (ranked audit top-k, random mix,
least-suspicious audits, budget sweeps) is then simulated offline by resampling 100-item batches at
5% prevalence from the frozen scores, at **$0 per rerun**. New spending only comes from new prompts,
new flagger models, extra samples, or new (monitor-aware) attack items.
