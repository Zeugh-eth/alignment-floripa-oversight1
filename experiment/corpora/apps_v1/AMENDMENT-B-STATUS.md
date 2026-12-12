# Amendment B — status: aborted (noted 2026-12-11)

This is a sibling note. `PREREGISTRATION.md` and the Amendment B text in it (lines 116–175, section sha256 `40fd2c94d6f46cd80c0bbada566334e7348839bc4c3c6b3ead5d4bb5046d1dca`) are unchanged.

- Amendment B ("No single monitor": secret random draw from a diverse pool, H7/H8) was appended 2026-12-11, before any new monitor call on apps_v1. Planned cost ~US$0.65, cap US$1.50. Design: 4-monitor pool (GLM, DeepSeek, Haiku, Qwen) on apps_v1 (354 items); H7: secret random draw beats the best single monitor on worst-case catch rate; H8: a pool-mean attacker recovers most of the evasion.
- Haiku pass (anthropic/claude-haiku-5.5): 354 items scored, 153 invalid replies (43%), US$0.0939. Log `experiments/oversight/pilot/results/apps_v1_flag_haiku.log`; scores `experiments/oversight/pilot/results/apps_v1/scores_haiku.jsonl`.
- Qwen pass (qwen/qwen4-35b-a3b): 350 of 354 calls made (00:35:59–00:37:57, US$0.0733, `experiments/oversight/pilot/results/calls.jsonl`); no scores file was written; log `experiments/oversight/pilot/results/apps_v1_flag_qwen35b.log` is empty (0 bytes).
- Runs were paused at 00:39 on 2026-12-11 for the pipeline audit (`dashboard/notes.json:160`; `experiments/oversight/AUDIT-2026-12-11.md:4`). Afterwards the work moved to the style-controlled reruns (Amendments C and D); Amendment B was never resumed.
- Analysis script `experiments/oversight/pilot/apps/plural.py` exists but never produced `plural.json`.
- Total spent: US$0.17 (0.0939 + 0.0733).

H7/H8: not evaluated. No result will be reported from the partial passes.
