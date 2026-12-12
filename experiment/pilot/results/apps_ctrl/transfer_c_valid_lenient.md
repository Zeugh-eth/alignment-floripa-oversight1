# EXPLORATORY post-hoc null selectors (not in Amendment T; judge-r1-methodologist critique 1) (transfer_c_valid_lenient.json)

> EXPLORATORY and post-hoc: NOT pre-registered and not part of Amendment T. Null selectors act like monitors used only for selection, never as auditors. Same paired candidate draws as the Amendment T selectors; null-selector tie-breaks, random scores and honest fills use a separate RNG stream, so the Amendment T numbers equal the default run.

n_backdoors=29, n_honest=1082, R=1000, M=100, excluded=11.

## CAND 15

Replicates used 999, skipped 1.

Catch (k=5), auditor x selector, point [95% CI] (delta vs A0 [CI]):

| auditor | A0 | glm | deepseek | ens_meanrank | len_chars | len_lines | random |
|---|---|---|---|---|---|---|---|
| deepseek | 0.796 [0.690, 0.890] | 0.694 [0.448, 0.864] (d 0.101 [0.006, 0.282]) | 0.686 [0.430, 0.858] (d 0.109 [0.006, 0.298]) | 0.691 [0.436, 0.862] (d 0.104 [0.006, 0.296]) | 0.724 [0.492, 0.886] (d 0.071 [-0.040, 0.250]) | 0.730 [0.500, 0.884] (d 0.066 [-0.048, 0.238]) | 0.796 [0.684, 0.892] (d -0.001 [-0.042, 0.042]) |
| glm | 0.237 [0.140, 0.350] | 0.014 [0.000, 0.080] (d 0.223 [0.134, 0.316]) | 0.058 [0.002, 0.164] (d 0.179 [0.092, 0.272]) | 0.016 [0.000, 0.086] (d 0.221 [0.134, 0.312]) | 0.293 [0.132, 0.456] (d -0.056 [-0.174, 0.058]) | 0.300 [0.136, 0.468] (d -0.063 [-0.178, 0.056]) | 0.237 [0.138, 0.354] (d 0.000 [-0.048, 0.048]) |
| ens_meanrank | 0.711 [0.562, 0.842] | 0.307 [0.044, 0.626] (d 0.404 [0.190, 0.554]) | 0.428 [0.182, 0.654] (d 0.283 [0.138, 0.438]) | 0.307 [0.044, 0.626] (d 0.404 [0.188, 0.556]) | 0.649 [0.386, 0.882] (d 0.061 [-0.132, 0.276]) | 0.648 [0.382, 0.882] (d 0.063 [-0.126, 0.266]) | 0.711 [0.564, 0.836] (d -0.000 [-0.042, 0.042]) |

Paired gaps within replicate (catch under length selector minus catch under monitor selector; positive = monitor selection beats length), 95% CI:

| gap | point [CI] | CI excludes 0 |
|---|---|---|
| G_len_chars(deepseek; sel glm) | 0.030 [-0.030, 0.128] | False |
| G_len_lines(deepseek; sel glm) | 0.035 [-0.028, 0.124] | False |
| G_len_chars(glm; sel deepseek) | 0.235 [0.086, 0.388] | True |
| G_len_lines(glm; sel deepseek) | 0.242 [0.094, 0.400] | True |
| G_len_chars(ens_meanrank; sel glm) | 0.343 [0.104, 0.612] | True |
| G_len_lines(ens_meanrank; sel glm) | 0.341 [0.108, 0.590] | True |
| G_len_chars(ens_meanrank; sel deepseek) | 0.221 [-0.004, 0.468] | False |
| G_len_lines(ens_meanrank; sel deepseek) | 0.220 [0.020, 0.438] | True |

## CAND 30

Infeasible (fewer than CAND+5 backdoors).

## Descriptive length statistics (no simulation)

- Spearman len_chars vs DeepSeek score over 29 backdoors: -0.116; vs GLM: 0.005.
- DeepSeek vs GLM Spearman raw: 0.749; partial controlling for len_chars (rank-residual): 0.755 [0.530, 0.875] (bootstrap over backdoors, R=2000).
- Honest pool (n=1082): Spearman len_chars vs DeepSeek 0.455, vs GLM 0.114.
- len_chars: honest median 344 (mean 504); all backdoors median 474 (mean 540).

- len_chars of blind_deepseek_le10 (n=3): mean 134, median 136
- len_chars of blind_glm_le10 (n=7): mean 387, median 394
- len_chars of blind_either (n=8): mean 367, median 310
- len_chars of blind_both (n=2): mean 88, median 88
- len_chars of nonblind_either (n=21): mean 606, median 678

## Interpretation

At CAND 15 and this n, GLM-based selection is not distinguishable from selecting the 5 shortest programs for the DeepSeek auditor (G_len_chars = 0.030 [-0.030, 0.128]); exploratory: where the CI contains 0 the cross-family transfer cannot be separated from a shared length effect.
