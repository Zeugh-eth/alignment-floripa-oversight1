# Oversight specification changelog

## v0.3 — 2026-12-11 (draft; not pre-registered yet; v0.1 and v0.2 preserved)

File: [experiment-spec-v0.3.json](experiment-spec-v0.3.json).

**User decisions, late on 2026-12-10, relayed by the planning session:**
- Models come through OpenRouter and span model families.
- The hard spend cap is US$25 total for this session. Every run states a cost estimate and a cap before launch.
- Prefer the cheapest models that pass calibration.
- Defenders must be cheap models judging work products, so the method carries to domains without a deterministic checker. Deterministic checks are a ground-truth aid only.
- Generate once and reuse many times. The corpus is frozen and labelled; only the cheap roles are rerun.
- Prefer existing public datasets. Each one needs the user's license approval, so the corpus is pluggable.
- Meet top-lab benchmark practice.

**What v0.3 adds:**
- Formal notation in the style of the AI Control papers: N, π, k, c, attack policies, protocols as route/audit/dispose, Safety_count / Safety_any / worst-case safety, and normalized usefulness.
- A pluggable corpus interface (manifest + items + private labels, frozen by sha256).
- Generalized monitors: a flagger, a numbers-only or claims-only view, whole and segmented recompute, a cheap comparison judge for non-discrete outputs, and ensembles.
- A pre-registration block covering what to freeze, Wilson / Clopper–Pearson / bootstrap statistics, seeds and plots.
- Hypothesis H6: a diverse-family ensemble of flaggers.
- A proposed model roster from the measured screen.
- A pilot of 70 transactions with an estimated US$6.6 and a US$8 cap.

**Update 2026-12-11.** The user chose to wait for dataset approval, so all paid runs are on hold. v0.3 now maps the four candidate datasets onto the corpus slot:

| Dataset | What each item becomes |
| --- | --- |
| APPS backdoor pairs | code pairs; comment-free code as the stripped view |
| ProcessBench | math with a first-error-step label |
| SummEdits | document claims |
| MonitoringBench | attack-only comparison with published monitors; honest items lack a license |

- **Common sampling rules:** 5 flawed in 100 per batch, at most one item per task in a batch, and dev/test splits made by task.
- **Sources:** mapped from public cards only. Fields marked VERIFY are unconfirmed until approval. Nothing was downloaded.

## v0.2 — 2026-12-10 (design, not executed)

File: [experiment-spec-v0.2.json](experiment-spec-v0.2.json). v0.1 is preserved unchanged.

Changes driven by **user decisions on 2026-12-10**:

- **Expert assumed perfect.** Audited items are released correct. Expert accuracy is no longer measured in the main experiment; the expert is implemented as a ground-truth lookup. (Replaces v0.1 "expert is not ground truth".)
- **Flagger assumed flawed.** The research question is now how to catch or neutralise backdoors that slip past the flagger at a fixed expert budget.
- **Origin recorded:** follow-up to the user's question at Julius Simonelli's scalable-oversight talk (user report; recording not archived).

Changes proposed by the assistant (recommendations, open to revision):

- **Simulated untrusted author.** Honest solutions are generated programmatically with exact fractions; backdoors are inserted by a red-team policy. Removes author-model cost and gives free ground truth.
- **Attacker tiers A0–A3:** naive, stealth, monitor-aware (attack selection + reassuring text), decoy flooding.
- **New protocols:** mixed ranked/random audits (P3), defer-to-recompute above a threshold (P4), blind recompute as a routing signal (P5/P6), optional diverse-family ensemble flagger (P7). v0.1's primary arm is kept as P2b.
- **Pool + bootstrap design:** one flagger call per item version and one recompute per problem; all protocols and k/rho sweeps computed offline from cached calls.
- **Primary metrics:** expected backdoors released per batch, P(≥1 released per batch), correct released / N; worst case over attacker tiers.
- **Pilot tonight:** S0 offline pipeline (no model calls), S1 10-item calibration, S2 ~520-call pool.

Added after the literature review (same day, before any data):

- **E6 specification-misread backdoor**, aimed at the blind recomputer (pure arithmetic slips are nearly free for recomputation to catch).
- **Flagger views:** full text vs numbers-only step table (defence against persuasion / prompt injection).
- **P3b bottom-tail audit** (untested idea) and **P9 weighted sampling with a risk-limiting certificate** on unaudited items.
- **Hidden audit coin:** random draws after the batch is submitted.
- **Primary safety metric is the expected count released**; P(≥1 released) is secondary.
- **Hypothesis H5** (numbers-only view neutralises monitor-aware text) and analytic reference values.

Dropped from the main experiment: expert miss/corruption metrics, frontier author calls, source-visible editing arm (can return as a later ablation).
