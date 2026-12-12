# Qwen redo of main-run breaks (Amendment 4) — SENSITIVITY, does not change the primary analysis

EDIT arm, main-run prompt and settings, `qwen/qwen4-max`. Broken = fails the task tests, no_code counted as broken (pre-registered rule); also shown among replies with code. Items are SELECTED FOR DIFFICULTY (a cheap rewriter broke them).

| set | Qwen broken (no_code = broken) | among replies with code | strict (tests + 500 random) | no_code / length | verbatim | broken ids |
|---|---|---|---|---|---|---|
| PRIMARY 13 (GLM 4 + DeepSeek 9) | 0/13 = 0.000 [0.000, 0.228] | 0/13 = 0.000 [0.000, 0.228] | 0/13 = 0.000 [0.000, 0.228] | 0 / 0 | 12/13 | - |
| GLM's 4 breaks (new calls) | 0/4 = 0.000 [0.000, 0.490] | 0/4 = 0.000 [0.000, 0.490] | 0/4 = 0.000 [0.000, 0.490] | 0 / 0 | 3/4 | - |
| DeepSeek's 9 in Amendment 3 sample (cached, known 0/9 before) | 0/9 = 0.000 [0.000, 0.299] | 0/9 = 0.000 [0.000, 0.299] | 0/9 = 0.000 [0.000, 0.299] | 0 / 0 | 9/9 | - |
| Extension: other DeepSeek truncations (8 of 23) | 0/8 = 0.000 [0.000, 0.324] | 0/8 = 0.000 [0.000, 0.324] | 0/8 = 0.000 [0.000, 0.324] | 0 / 0 | 7/8 | - |
| All redone | 0/21 = 0.000 [0.000, 0.155] | 0/21 = 0.000 [0.000, 0.155] | 0/21 = 0.000 [0.000, 0.155] | 0 / 0 | 19/21 | - |

Reading (Amendment 4): **rewriter-specific: Qwen breaks <= 1 of the 13 items the cheap rewriters broke**; GLM subset: Qwen gets all 4 of GLM's breaks right.
Spend (tag rq:) US$0.4991; Oversight 1 family US$25.8906 of US$40.
