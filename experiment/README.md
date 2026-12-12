# Oversight experiment — Project B

This is the experiment-artifact folder for the **oversight front**. Start fresh
chats with [the canonical continuation brief](../../fronts/oversight/README.md)
and [the session starter](../../fronts/oversight/SESSION-START.md). Project B is
the historical name; the parallel Project A is now the [alignment front](../../fronts/alignment/README.md).

Status (2026-12-11, updated by C-oversight1-7): experiments have run. What ran: S1 calibration ([summary](pilot/results/calibration-summary.md)); the APPS flagger study apps_v1, the edit-pair gate, the Amendment C style-controlled rerun and the Amendment D prompt wording ([APPS](../../reports/oversight1-apps-flagger-results-2026-12-11-1700.html) · [gate](../../reports/oversight1-edit-pair-gate-2026-12-11-1700.html) · [style-controlled](../../reports/oversight1-style-controlled-results-2026-12-11-1700.html) · [prompt wording](../../reports/oversight1-prompt-wording-2026-12-11.html)); a math recompute on 30 synthetic ledgers ([report](../../reports/oversight1-recompute-measured-2026-12-11.html), a separate math-domain result, not run on code); and the Oversight 1C dataset ([1c/](1c/)).
Deduped label file for apps_v2 (163 to 152 unique clean backdoors; originals untouched): `corpora/apps_v2/labels.dedup.private.jsonl`.
Pilot ledger (pilot/results/calls.jsonl): US$18.47 paid, cache hits excluded, over 11,346 calls to 2026-12-11 14:13; US$17.18 at the end of Amendment D (02:33). Raw sums count cached replays.

The user chose a two-project direction: Project A remains among the earlier shortlist; this directory is the separate oversight project.

Read the polished plan at [oversight-experiment-2026-12-10.html](../../reports/oversight-experiment-2026-12-10.html). The structured companion is [experiment-spec-v0.1.json](experiment-spec-v0.1.json).

Primary question: for 100 approximately 5,000-token mathematical artifacts with five validated errors, does smaller-model ranking plus limited frontier expert review and independent smaller-model recomputation reduce final incorrect releases compared with the same ranked review alone?

The primary rewrite receives only the original authoritative problem, in a fresh context. Source-visible editing and selective recomputation are separate comparisons. Experts are evaluated, not treated as ground truth. Report correct completion, wrong releases, withholding, error transitions and total costs.

Use harmless synthetic mathematics, not malicious code. Ground truth comes from independently validated reference calculations. Benchmark certification is limited to the required structured outputs and formalized checks, not arbitrary prose.

Before running: validate reference calculations and schemas, choose and pin model IDs/settings, calibrate difficulty and costs, freeze the corpus split and prompts, and set the run budget. The 100-item pilot contains only five errors and cannot support a strong safety-rate claim.

The local learning library marks Julius Simonelli's oversight session as pending. Incorporate the recording with timestamp citations when available, preserve v0.1, and write a versioned revision before final evaluation. Do not invent missing talk content.
