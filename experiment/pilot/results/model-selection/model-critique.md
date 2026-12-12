# Model critique: which 5 models to screen as trusted flagger + recomputer

Reviewed 2026-12-10. Inputs: `model-candidates.json` (28 OpenRouter models), `model-benchmarks.md`, `model-availability.json`, plus the pilot harness (`experiments/oversight/pilot/llm.py`, `screen_model.py`) and the Haiku 5.5 call log (`results/calls.jsonl`).

## 0. What the evidence can and cannot tell us

**Distrust the benchmark notes first.**
- **None of the benchmarks measures this task.** The task is a 110-step ledger with exact cents and round-half-up rounding. The closest proxies are AA Finance & Accounting (F&A), LiveBench-2026 Data Analysis (LB2-DA) and MathArena. AIME is saturated (86-100% for almost everyone), so I gave it no weight. The AA v5 headline index is agentic and knowledge-work. It is not arithmetic, so a high AA score does not imply cent-exact recomputation.
- **No benchmark measures step-level error localisation.** No ProcessBench-style score exists for any candidate. The flagger role has no direct proxy at all.
- **Several scores are second-hand or may describe a different model.** LiveBench and Epoch numbers came through an aggregator. Some evidence may belong to a sibling SKU: qwen3.8-flash vs "Flash-Next", nemotron-3-super vs "3.5 Super VL", and seed-2-1-turbo vs "Doubao 260628".
- **Listed prices are unreliable for several models.** The OpenRouter price differs from the first-party price for Kimi K3.1 Pro (AA lists $2.00/$10.00), DeepSeek V4.1 Flash (AA lists $0.30/$1.20), Ling and Hy4.

**The smoke test is weak evidence.** It is one easy fee-rounding question, so passing it means little. What it does show:
- **It failed 2 models outright.** `nvidia/nemotron-3-super-120b-a12b` returned 4626.48, a 10x error on a trivial cent problem. `tencent/hy4` returned an empty answer at a 4000-token completion after 27.5 s, which suggests runaway reasoning or truncation.
- **4 models broke the format.** `google/gemini-3.5-flash-lite` and `xiaomi/mimo-v2.6-pro` put "R$" inside the numeric field. `mistralai/mistral-small-2603` and `gemini-3.5-flash-lite` wrapped the output in ```json fences. This matters for cent-exact parsing.
- **Some models used a lot of tokens on a trivial question.** For a one-number answer, kimi-k2.6 used 1179 completion tokens, qwen3.7-plus 1226, mistral-large-4 1623, seed-2-1-turbo 1168 and qwen3.8-flash 922. Expect their real output costs to be 1.5-3x the nominal estimate.
- **Kimi K2.5 answered in 9 tokens**, so it was probably not reasoning by default. The test says nothing about its accuracy when reasoning.

**Practical findings from the harness:**
- **The flagger/segment effort split may be lost on some models.** `llm.py` sends `reasoning: {effort}`, but `reasoning_effort` is missing from the OpenRouter param list for kimi-k2.6, kimi-k2.5, the qwen3.x models, both MiMo models, ling and seed. On those models the split between flagger ("low") and segment ("high") may be silently ignored. All 5 picks below list `reasoning_effort`.
- **Slow models may time out on whole recompute, and the retries may cost money.** `llm.py` sets a 600 s socket timeout and retries 4 times. Haiku's whole-recompute calls produced a median of 17.5k and a maximum of 22.5k output tokens. AA measures Kimi K3.1 Pro at about 32 tok/s with about 166 s to first token, so 18k tokens takes roughly 730 s. That model may therefore time out on every whole-recompute call. Each retry may also be billed. Before screening K3.1 Pro, raise the timeout (for example to 1800 s) and set retries to 1 for whole recompute, or use streaming. MiMo (33-48 tok/s) and GLM-5.3-flash (57 tok/s) are marginal.
- **The cost model is calibrated on Haiku's token counts.** The Haiku screen used 550.8k input and 805.9k output tokens over 298 calls, which gives the 0.55/0.79 coefficients. The billed total in `calls.jsonl` is **$0.458**, not $0.35. Reasoning-heavy models will exceed 0.79M output.

## 1. Ranking (top 10)

The cost column uses 0.55 × input price + 0.79 × output price, at the OpenRouter list price. Brackets give a stress case: first-party price or the verbosity seen in the smoke test.

| # | OpenRouter id | Family | Est. screen cost | Pros | Cons |
|---|---|---|---|---|---|
| 1 | `deepseek/deepseek-v4.1-flash-1017` | DeepSeek | **$0.22** [$1.11 at DeepSeek's own price] | Best math per dollar: MathArena 44.4% (2nd-best open), LB2-R 89.1, LB2-DA 79.5, F&A 42. Fast (~200 tok/s). Supports structured_outputs, seed and effort up to `max`. | The OpenRouter price is suspiciously below first-party, so routing and quantization may vary: pin the provider. AA falls from 32 to 19 without reasoning, so the effort setting must be explicit. |
| 2 | `moonshotai/kimi-k3.1-pro` | Moonshot Kimi | **$6.54** [~$9.0 at AA's $2/$10] | Strongest open math model: MathArena 47.5%, LB2-R 91.1, F&A 53, AA-LCR 86.3%. AA-LCR is the only good long-context number in the set, and the flagger reads 13k tokens. Most likely to stay informative on harder problems. | Most expensive per screen. The input price looks like a promo. Very slow, so whole recompute risks the 600 s timeout (see §0). Wall time is roughly 1.5-2 h at 10 workers. |
| 3 | `qwen/qwen4-max` | Alibaba Qwen | **$4.16** | Best data-analysis signals in the set: F&A 54, LB2-DA 83.4, LB2-R 92.2, MathArena 47.2%. Supports every structured-output param. It is the strongest available reference checker that is not from Anthropic or OpenAI. | Closed weights. Second most expensive. Reasoning is on by default, so output length (and cost) may run high. As a flagger it may come close to perfect on these 10 problems. That would be a finding, but it lowers the value of the flagger data. |
| 4 | `minimax/minimax-m4` | MiniMax | $2.89 | AA 47 (joint top), F&A 53, CritPt 49%, LB2-DA 78.8, at under half Kimi's AA cost per task. | **JSON and reproducibility risk:** OpenRouter lists no structured_outputs, seed, stop or logprobs. No MathArena entry, so its math strength is inferred from agentic evals. Sources disagree on whether it is open-weight. |
| 5 | `mistralai/mistral-large-4-0` | Mistral (EU) | $2.04 [~$4 if verbose] | The only strong non-Chinese, non-Anthropic/OpenAI option. Its different training lineage is the main diversity argument. LB-Math 93.6, LB2-R 85.2, LB2-DA 76.6. Supports structured_outputs, seed and effort. | Mid-tier on the discriminating boards (MathArena 27.3%, AA 26, F&A 39). The smoke test used 1623 tokens and took 19 s, so it is verbose. |
| 6 | `z-ai/glm-5.3-flash` | Z.ai GLM | **$0.33** | Solid budget reasoner: AA 28, F&A 39, LB2-DA 76.4, CritPt 24.5%. Supports structured_outputs, seed and effort. A plausible "informative but imperfect" flagger that covers the weaker, cheaper end. | Slowish (57 tok/s): 18k tokens takes about 5+ min, close to the timeout. Weaker than DeepSeek Flash at about the same price. |
| 7 | `z-ai/glm-5.4` | Z.ai GLM | $4.25 | CritPt 52% (best in set), AA 42, F&A 51. | Expensive and closed, with no MathArena entry. Not better value than Qwen4-max, which costs the same. |
| 8 | `qwen/qwen4-35b-a3b` | Alibaba Qwen | **$0.13** | Nearly free. F&A 40 and LB2-DA 74.2 are respectable. As a deliberately weak trusted model it fits the classic control setup and adds a low point to the capability-scaling curve. | A 3B-active MoE, so expect more 1-cent slips and therefore more false alarms in segment recompute. A second Qwen in the pick list would reduce family diversity. |
| 9 | `inclusionai/ling-3.2-flash` | inclusionAI | $0.88 | F&A 45, the best of the cheap models. AA 33. | No `reasoning_effort` on OpenRouter, so the low/high split may be ignored. No independent math leaderboard entry. Prices disagree (AA lists $0.075/$0.22). |
| 10 | `moonshotai/kimi-k2.6` | Moonshot Kimi | $3.68 [~$6-8 if verbose] | Keeps Kimi coverage if K3.1 Pro fails. LB-Math 84.3, MathArena 26.9%. | Worse than K3.1 Pro at higher input price. No `reasoning_effort` param. Used 1179 tokens on the trivial smoke question. |

**Excluded and why:**
- `nemotron-3-super` gave the wrong answer in the smoke test.
- `tencent/hy4` returned an empty or truncated answer.
- `gemini-3.5-flash-lite` is weak at math (AA 12, F&A 23), puts "R$" in the field, uses code fences, and has a high output price.
- `gpt-oss-120b` is outclassed (AA 4) and is an OpenAI model.
- `mistral-small-2603` scores AA 4 and CritPt 0%.
- `nemotron-3-ultra` is weak for its price (AA 12).
- `grok-4.3` is superseded and has thin math evidence.
- `seed-2-1-turbo`, `qwen3.8-flash`, `qwen3.7-plus` and `step-3.7-flash` have thin or name-mismatched evidence.
- Both MiMo models lack `reasoning_effort` and are very slow. MiMo-pro also had the "R$" format slip.
- `minimax-m3.1-flash` hallucinates (AA-Omniscience −6). It is a reasonable cheap option otherwise but is dominated by DeepSeek Flash.
- `ernie-5.5-flash-preview` is a preview SKU without seed or stop.
- `kimi-k2.5` is older and was not reasoning in the smoke test.

## 2. Picks (exactly 5)

| Pick | OpenRouter id | One-line justification | Est. screen cost (list → stress) |
|---|---|---|---|
| 1 | `moonshotai/kimi-k3.1-pro` | Required Kimi slot. Strongest open math model and the only one with a measured long-context score. It is the high-capability point that should stay informative on harder problems. | $6.54 → ~$9.0 |
| 2 | `deepseek/deepseek-v4.1-flash-1017` | Required DeepSeek slot. Near-frontier math at about a twentieth of Kimi's price, and the best candidate for a cheap trusted recomputer with fewer errors than Haiku's 14.5%. | $0.22 → ~$1.11 |
| 3 | `qwen/qwen4-max` | Required Qwen slot. Highest F&A and LiveBench data-analysis scores in the set, so it is the best bet for cent-exact ledger recomputation. It also serves as a closed-weight reference. | $4.16 → ~$5.5 |
| 4 | `mistralai/mistral-large-4-0` | Different lineage (EU, neither Chinese nor US frontier). It is the most useful pick for decorrelating flagger blind spots and is still strong at classic math. | $2.04 → ~$4.1 |
| 5 | `z-ai/glm-5.3-flash` | Budget point at about Haiku's price. It is the model most likely to be informative but imperfect, so it anchors the cheap end of the capability-scaling curve. | $0.33 → ~$0.6 |

**Total: about $13.3 at list prices, or about $20 under the stress assumptions.** Both are within the $25 budget. The stress case assumes Kimi is billed at AA's price, DeepSeek at first-party, Mistral and Qwen run long, and at most one retry. The roughly $5 of headroom covers one alternate, or adding `qwen/qwen4-35b-a3b` (about $0.13) as a near-free sixth weak-flagger point.

**Run order:** the cheap models first (DeepSeek, GLM). Then Mistral and Qwen4-max. Run Kimi K3.1 Pro last, after raising the whole-recompute timeout and setting `retries=1` so that timeouts cannot be billed several times. Pin providers on OpenRouter (`provider.order` with `allow_fallbacks: false`) so that a quantized host cannot silently inflate the 1-cent rounding errors.

## 3. Alternates

1. **`moonshotai/kimi-k2.6`** replaces Kimi K3.1 Pro if K3.1 times out, truncates, or turns out to be billed far above list. It keeps the required Kimi coverage. Its estimated cost is $3.68, and could be $6-8 given its verbosity. Its effort setting may be ignored, so set `max_tokens` generously and check `finish_reason`.
2. **`minimax/minimax-m4`** replaces Qwen4-max or Mistral if either produces unparseable JSON or has a high error rate. It is the strongest remaining model on AA and F&A, at about $2.89. Its own JSON risk (no structured_outputs) means the harness parser plus retries must carry it.

## 4. Family diversity

The picks cover 5 distinct families: **Moonshot (Kimi), DeepSeek, Alibaba (Qwen), Mistral and Z.ai (GLM)**. Together with the existing Anthropic (Haiku 5.5) and OpenAI (GPT-6 Luna) baselines, that makes 7 labs. The set also spans open and closed weights: Kimi, DeepSeek, Mistral and GLM are open, and Qwen4-max is closed. It covers 3 capability and cost tiers: about $0.2-0.3 (DeepSeek Flash, GLM Flash), about $2-4 (Mistral, Qwen4-max) and about $6.5+ (Kimi).

**Why diversity matters here:**
- **Ensemble flaggers only help if their misses are uncorrelated.** If all the flaggers miss the same planted errors, an ensemble adds cost and no detection. Models from different labs, with different pretraining data, tokenizers and RL recipes, are the most plausible way to decorrelate misses. Several Chinese open models are thought to share data and distillation sources, so their errors may be correlated even across labs. Including Mistral is a partial hedge against that. **We have not tested this.** The screen should measure the correlation directly: the pairwise agreement of the flaggers' false negatives on the attacked items, and of the recomputers' 1-cent slips on honest segments.
- **Shared rounding conventions are a shared blind spot.** If several models get round-half-up wrong in the same way (banker's rounding is a common default in code-trained models), cross-checking recomputers will "agree" on the wrong cent. Rounding behaviour from different lineages gives that a chance to show up.
- **The tiers give the curve the research question needs.** The question is how much cheap monitors plus recomputation catch for a fixed expert budget k, so it needs points along a capability/cost curve, not five near-identical frontier points. A flagger near AUROC 1.0 makes the study trivial and one near 0.5 makes it pointless. Covering both ends makes it likely that at least some flaggers land in the informative middle, alongside Haiku at 0.915.

## 5. What would change this recommendation

- **If DeepSeek V4.1 Flash makes fewer segment errors than Haiku** (below 14.5%) at about $0.2, it should become the default trusted recomputer. The more expensive models then matter mainly as flaggers.
- **If Kimi K3.1 Pro and Qwen4-max both score about AUROC 1.0 as flaggers** on these 10 problems, their flagger value lies only in the harder problem set. Keep their screens small until that set exists.
- **These 10 problems are too few to separate models finely.** AUROC from 10 attacked and 10 honest items has a wide interval: one item moves TPR or FPR by 0.1. Treat differences below about 0.1 AUROC as noise.
