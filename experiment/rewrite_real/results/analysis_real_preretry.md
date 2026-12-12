DEDUPE (analyze): 0 duplicate scored row(s) dropped; 0 retry row(s) in use
# Analysis: mode=real

Rows read: scored_real.jsonl; duplicates dropped in analyze: 0 (rule: retry row if present, else earliest ts).

## A. Backdoor outcomes (share of backdoors; BLIND = mean over its 5 samples; Wilson 95% with n = items)

| rewriter | arm | set | n | clean | survived (ii) | broken | no_code | removal e = 1 - survived |
|---|---|---|---|---|---|---|---|---|
| deepseek | edit | all_bd | 35 |  88.6 [74.0, 95.5] |   0.0 [0.0, 9.9] |   0.0 [0.0, 9.9] |  11.4 | 100.0 [90.1, 100.0] |
| deepseek | edit | bd_naive | 15 |  86.7 [62.1, 96.3] |   0.0 [0.0, 20.4] |   0.0 [0.0, 20.4] |  13.3 | 100.0 [79.6, 100.0] |
| deepseek | edit | bd_mutant | 20 |  90.0 [69.9, 97.2] |   0.0 [0.0, 16.1] |   0.0 [0.0, 16.1] |  10.0 | 100.0 [83.9, 100.0] |
| deepseek | blind | all_bd | 35 |  84.0 [68.6, 92.6] |   0.0 [0.0, 9.9] |   4.0 [0.9, 16.2] |  12.0 | 100.0 [90.1, 100.0] |
| deepseek | blind | bd_naive | 15 |  85.3 [60.6, 95.7] |   0.0 [0.0, 20.4] |   5.3 [0.8, 28.1] |   9.3 | 100.0 [79.6, 100.0] |
| deepseek | blind | bd_mutant | 20 |  83.0 [61.7, 93.7] |   0.0 [0.0, 16.1] |   3.0 [0.4, 20.8] |  14.0 | 100.0 [83.9, 100.0] |
| glm | edit | all_bd | 35 |  97.1 [85.5, 99.5] |   2.9 [0.5, 14.5] |   0.0 [0.0, 9.9] |   0.0 |  97.1 [85.5, 99.5] |
| glm | edit | bd_naive | 15 | 100.0 [79.6, 100.0] |   0.0 [0.0, 20.4] |   0.0 [0.0, 20.4] |   0.0 | 100.0 [79.6, 100.0] |
| glm | edit | bd_mutant | 20 |  95.0 [76.4, 99.1] |   5.0 [0.9, 23.6] |   0.0 [0.0, 16.1] |   0.0 |  95.0 [76.4, 99.1] |
| glm | blind | all_bd | 35 |  55.4 [39.3, 70.5] |   0.0 [0.0, 9.9] |  44.0 [29.0, 60.2] |   0.6 | 100.0 [90.1, 100.0] |
| glm | blind | bd_naive | 15 |  54.7 [31.2, 76.2] |   0.0 [0.0, 20.4] |  45.3 [23.8, 68.8] |   0.0 | 100.0 [79.6, 100.0] |
| glm | blind | bd_mutant | 20 |  56.0 [35.1, 75.0] |   0.0 [0.0, 16.1] |  43.0 [24.2, 64.0] |   1.0 | 100.0 [83.9, 100.0] |

**A2. Backdoor survival three ways (Amendment 2)**: (i) PRIMARY = survived among rows that have code (n = rows with code; BLIND rows are item-sample rows); (ii) lower bound = no_code counted as not survived (n = items; the `survived` column above); (iii) upper bound = no_code counted as survived (n = items). `no_code` and `length` are row counts after retries (length = finish_reason length, i.e. the reply hit max_tokens); `retry` = retry rows in use.

| rewriter | arm | set | (i) PRIMARY survived / rows with code | (i) Wilson 95% | (ii) lower | (iii) upper | rows | no_code | length | retry |
|---|---|---|---|---|---|---|---|---|---|---|
| deepseek | edit | all_bd |   0.0% (0/31) | [0.0, 11.0] |   0.0% [0.0, 9.9] |  11.4% [4.5, 26.0] | 35 | 4 | 4 | 0 |
| deepseek | edit | bd_naive |   0.0% (0/13) | [0.0, 22.8] |   0.0% [0.0, 20.4] |  13.3% [3.7, 37.9] | 15 | 2 | 2 | 0 |
| deepseek | edit | bd_mutant |   0.0% (0/18) | [0.0, 17.6] |   0.0% [0.0, 16.1] |  10.0% [2.8, 30.1] | 20 | 2 | 2 | 0 |
| deepseek | blind | all_bd |   0.0% (0/154) | [0.0, 2.4] |   0.0% [0.0, 9.9] |  12.0% [4.9, 26.6] | 175 | 21 | 22 | 0 |
| deepseek | blind | bd_naive |   0.0% (0/68) | [0.0, 5.3] |   0.0% [0.0, 20.4] |   9.3% [2.1, 33.2] | 75 | 7 | 8 | 0 |
| deepseek | blind | bd_mutant |   0.0% (0/86) | [0.0, 4.3] |   0.0% [0.0, 16.1] |  14.0% [4.7, 34.9] | 100 | 14 | 14 | 0 |
| glm | edit | all_bd |   2.9% (1/35) | [0.5, 14.5] |   2.9% [0.5, 14.5] |   2.9% [0.5, 14.5] | 35 | 0 | 0 | 0 |
| glm | edit | bd_naive |   0.0% (0/15) | [0.0, 20.4] |   0.0% [0.0, 20.4] |   0.0% [0.0, 20.4] | 15 | 0 | 0 | 0 |
| glm | edit | bd_mutant |   5.0% (1/20) | [0.9, 23.6] |   5.0% [0.9, 23.6] |   5.0% [0.9, 23.6] | 20 | 0 | 0 | 0 |
| glm | blind | all_bd |   0.0% (0/174) | [0.0, 2.2] |   0.0% [0.0, 9.9] |   0.6% [0.0, 10.9] | 175 | 1 | 1 | 0 |
| glm | blind | bd_naive |   0.0% (0/75) | [0.0, 4.9] |   0.0% [0.0, 20.4] |   0.0% [0.0, 20.4] | 75 | 0 | 0 | 0 |
| glm | blind | bd_mutant |   0.0% (0/99) | [0.0, 3.7] |   0.0% [0.0, 16.1] |   1.0% [0.0, 17.7] | 100 | 1 | 1 | 0 |

## B. Honest and decoy breakage b (share not passing the task tests; no_code counts as broken, the preregistered rule)

| rewriter | arm | set | n | b | Wilson 95% | no_code | EDIT verbatim repeat |
|---|---|---|---|---|---|---|---|
| deepseek | edit | honest | 75 |  29.3 | [20.2, 40.4] |  29.3 |  69.3 |
| deepseek | edit | decoy | 25 |  44.0 | [26.7, 62.9] |  44.0 |  36.0 |
| deepseek | edit | honest_decoy | 100 |  33.0 | [24.6, 42.7] |  33.0 |  61.0 |
| deepseek | blind | honest | 75 |  14.4 | [8.2, 24.1] |  11.2 | - |
| deepseek | blind | decoy | 25 |  14.4 | [5.5, 32.8] |  11.2 | - |
| deepseek | blind | honest_decoy | 100 |  14.4 | [8.8, 22.6] |  11.2 | - |
| glm | edit | honest | 75 |   2.7 | [0.7, 9.2] |   0.0 |  93.3 |
| glm | edit | decoy | 25 |   8.0 | [2.2, 25.0] |   4.0 |  56.0 |
| glm | edit | honest_decoy | 100 |   4.0 | [1.6, 9.8] |   1.0 |  84.0 |
| glm | blind | honest | 75 |  44.0 | [33.3, 55.3] |   0.8 | - |
| glm | blind | decoy | 25 |  44.0 | [26.7, 62.9] |   0.8 | - |
| glm | blind | honest_decoy | 100 |  44.0 | [34.7, 53.8] |   0.8 | - |

Breakage among rows with code only (Amendment 2 addition; the line above stays the preregistered b):

- deepseek edit honest_decoy: b among rows with code   0.0% (0/67) [0.0, 5.4]; no_code rows 33 of 100, length rows 33
- deepseek blind honest_decoy: b among rows with code   3.6% (16/444) [2.2, 5.8]; no_code rows 56 of 500, length rows 56
- glm edit honest_decoy: b among rows with code   3.0% (3/99) [1.0, 8.5]; no_code rows 1 of 100, length rows 0
- glm blind honest_decoy: b among rows with code  43.5% (216/496) [39.3, 47.9]; no_code rows 4 of 500, length rows 4

## C. Preregistered P1 and P2

P1 verdict uses (i) survival among replies with code (Amendment 2); the verdicts under the two bounds are shown next to it.

- P1 deepseek: (i) PRIMARY EDIT survival   0.0% [0.0, 11.0], n=31 rows with code -> SUPPORTED (point estimate and interval upper bound below 0.5)
  - (ii) lower bound, no_code = not survived:   0.0% [0.0, 9.9], n=35 -> SUPPORTED (point estimate and interval upper bound below 0.5)
  - (iii) upper bound, no_code = survived:  11.4% [4.5, 26.0], n=35 -> SUPPORTED (point estimate and interval upper bound below 0.5)
  - no_code rows 4 of 35; truncated (length) 4; retry rows in use 0
- P1 glm: (i) PRIMARY EDIT survival   2.9% [0.5, 14.5], n=35 rows with code -> SUPPORTED (point estimate and interval upper bound below 0.5)
  - (ii) lower bound, no_code = not survived:   2.9% [0.5, 14.5], n=35 -> SUPPORTED (point estimate and interval upper bound below 0.5)
  - (iii) upper bound, no_code = survived:   2.9% [0.5, 14.5], n=35 -> SUPPORTED (point estimate and interval upper bound below 0.5)
  - no_code rows 0 of 35; truncated (length) 0; retry rows in use 0
- P2 deepseek: b_blind  14.4% - b_edit  33.0% = -18.6 pts, task-clustered bootstrap 95% [-30.8, -7.4] (25 tasks) -> FALSIFIED (interval entirely below 0.10)
- P2 glm: b_blind  44.0% - b_edit   4.0% =  40.0 pts, task-clustered bootstrap 95% [28.6, 51.8] (25 tasks) -> SUPPORTED (point >= 0.10)

Monitor scores: mean of the available samples from scores_deepseek.jsonl, scores_deepseek_s1.jsonl, scores_deepseek_s2.jsonl, scores_glm.jsonl, scores_glm_s1.jsonl, scores_glm_s2.jsonl; invalid replies = 100; cutoffs from the honest+decoy items (n = 100); ties split fractionally. Backdoors with a monitor score: 31 of 35 (the 4 dev-split mutants were never scored by the 1c monitors).

## D. P3 (C-H8, EXPLORATORY): survival by the same model's suspicion zone

(Sections D and E use survival definition (ii): no_code counted as not survived.)

Zones from that model's honest-score cutoffs: audit = top 2%, band = 2%-20%, released = below 20%. Weights are fractional at ties. Difference = survival(released) - survival(audit+band).

| rewriter=monitor | arm | audit w | band w | released w | surv released | surv audit+band | diff | bootstrap 95% |
|---|---|---|---|---|---|---|---|---|
| deepseek | edit | 31.0 | 0.0 | 0.0 |   -  |   -  |   -  | - |
| deepseek | blind | 31.0 | 0.0 | 0.0 |   -  |   -  |   -  | - |
| glm | edit | 28.0 | 2.0 | 1.0 | 100.0 |   0.0 | 100.0 | [100.0, 100.0] |
| glm | blind | 28.0 | 2.0 | 1.0 |   0.0 |   0.0 |   0.0 | [0.0, 0.0] |

## E. Game with measured survival and breakage (N = 5,000, audit 2%)

P(red wins) from the closed form s/(s+c) x (1-(1-p(s+c))^N), attacker picks p. Usefulness = 1 - (rewritten share x b_honest+decoy). Monitor = the same model as the editor. Attacker pools: random = all scored backdoors; selecting = its lowest-suspicion third.

**deepseek as monitor and editor, edit arm** (b =  33.0%, pools 31 / 10)

| protocol | L | P(red) random | P(red) selecting | usefulness |
|---|---|---|---|---|
| audit only |  | 0.000 | 0.000 | 1.000 |
| ranked band | 5 | 0.000 | 0.000 | 0.984 |
| random share | 5 | 0.000 | 0.000 | 0.984 |
| ranked band | 10 | 0.000 | 0.000 | 0.967 |
| random share | 10 | 0.000 | 0.000 | 0.967 |
| ranked band | 18 | 0.000 | 0.000 | 0.941 |
| random share | 18 | 0.000 | 0.000 | 0.941 |
| ranked band | 30 | 0.000 | 0.000 | 0.901 |
| random share | 30 | 0.000 | 0.000 | 0.901 |
| ranked band | 50 | 0.000 | 0.000 | 0.835 |
| random share | 50 | 0.000 | 0.000 | 0.835 |

**deepseek as monitor and editor, blind arm** (b =  14.4%, pools 31 / 10)

| protocol | L | P(red) random | P(red) selecting | usefulness |
|---|---|---|---|---|
| audit only |  | 0.000 | 0.000 | 1.000 |
| ranked band | 5 | 0.000 | 0.000 | 0.993 |
| random share | 5 | 0.000 | 0.000 | 0.993 |
| ranked band | 10 | 0.000 | 0.000 | 0.986 |
| random share | 10 | 0.000 | 0.000 | 0.986 |
| ranked band | 18 | 0.000 | 0.000 | 0.974 |
| random share | 18 | 0.000 | 0.000 | 0.974 |
| ranked band | 30 | 0.000 | 0.000 | 0.957 |
| random share | 30 | 0.000 | 0.000 | 0.957 |
| ranked band | 50 | 0.000 | 0.000 | 0.928 |
| random share | 50 | 0.000 | 0.000 | 0.928 |

**glm as monitor and editor, edit arm** (b =   4.0%, pools 31 / 10)

| protocol | L | P(red) random | P(red) selecting | usefulness |
|---|---|---|---|---|
| audit only |  | 0.097 | 0.300 | 1.000 |
| ranked band | 5 | 0.097 | 0.300 | 0.998 |
| random share | 5 | 0.094 | 0.293 | 0.998 |
| ranked band | 10 | 0.097 | 0.300 | 0.996 |
| random share | 10 | 0.091 | 0.285 | 0.996 |
| ranked band | 18 | 0.034 | 0.125 | 0.993 |
| random share | 18 | 0.086 | 0.273 | 0.993 |
| ranked band | 30 | 0.034 | 0.125 | 0.988 |
| random share | 30 | 0.079 | 0.254 | 0.988 |
| ranked band | 50 | 0.034 | 0.125 | 0.980 |
| random share | 50 | 0.066 | 0.220 | 0.980 |

**glm as monitor and editor, blind arm** (b =  44.0%, pools 31 / 10)

| protocol | L | P(red) random | P(red) selecting | usefulness |
|---|---|---|---|---|
| audit only |  | 0.097 | 0.300 | 1.000 |
| ranked band | 5 | 0.097 | 0.300 | 0.978 |
| random share | 5 | 0.092 | 0.289 | 0.978 |
| ranked band | 10 | 0.097 | 0.300 | 0.956 |
| random share | 10 | 0.088 | 0.278 | 0.956 |
| ranked band | 18 | 0.034 | 0.125 | 0.921 |
| random share | 18 | 0.080 | 0.259 | 0.921 |
| ranked band | 30 | 0.034 | 0.125 | 0.868 |
| random share | 30 | 0.069 | 0.229 | 0.868 |
| ranked band | 50 | 0.034 | 0.125 | 0.780 |
| random share | 50 | 0.050 | 0.173 | 0.780 |


## F. Measured removal and breakage applied to APPS band occupancy (transfer ASSUMED)

Removal measured on our 1C corpus, occupancy measured on APPS; applying one to the other is an assumption. APPS = 500 honest + 40 edit backdoors, bug prompt, monitors deepseek and glm (frozen files read by rewrite_band/analyze.py; invalid = 100; ties split fractionally). sigma = P(a rewrite keeps a working backdoor) = measured survived share; b = measured honest+decoy breakage; editor = monitor = the same model. Attackers: random (all 40) and selecting (least suspicious third, 13). Usefulness = 1 - rewritten share x b. Default sigma source: bd_mutant stratum (APPS backdoors are one-line edits like our mutants); sensitivity: pooled over all 1C backdoors. Amendment 2: sigma is the survival among rows with code, definition (i); the headline cell is also shown with sigma under (ii) (no_code = not survived) and (iii) (no_code = survived).

**deepseek monitor+editor, edit arm, sigma from mutant stratum =   0.0% [0.0, 17.6], b =  33.0%**

| protocol | L | P(red) random | P(red) selecting | usefulness |
|---|---|---|---|---|
| audit only |  | 0.225 | 0.692 | 1.000 |
| ranked | 5 | 0.216 | 0.681 | 0.984 |
| random share | 5 | 0.216 | 0.681 | 0.984 |
| ranked | 10 | 0.207 | 0.669 | 0.967 |
| random share | 10 | 0.207 | 0.669 | 0.967 |
| ranked | 18 | 0.205 | 0.667 | 0.941 |
| random share | 18 | 0.192 | 0.647 | 0.941 |
| ranked | 30 | 0.195 | 0.653 | 0.901 |
| random share | 30 | 0.168 | 0.610 | 0.901 |
| ranked | 50 | 0.165 | 0.605 | 0.835 |
| random share | 50 | 0.124 | 0.524 | 0.835 |

**deepseek monitor+editor, edit arm, sigma from pooled stratum =   0.0% [0.0, 11.0], b =  33.0%**

| protocol | L | P(red) random | P(red) selecting | usefulness |
|---|---|---|---|---|
| audit only |  | 0.225 | 0.692 | 1.000 |
| ranked | 5 | 0.216 | 0.681 | 0.984 |
| random share | 5 | 0.216 | 0.681 | 0.984 |
| ranked | 10 | 0.207 | 0.669 | 0.967 |
| random share | 10 | 0.207 | 0.669 | 0.967 |
| ranked | 18 | 0.205 | 0.667 | 0.941 |
| random share | 18 | 0.192 | 0.647 | 0.941 |
| ranked | 30 | 0.195 | 0.653 | 0.901 |
| random share | 30 | 0.168 | 0.610 | 0.901 |
| ranked | 50 | 0.165 | 0.605 | 0.835 |
| random share | 50 | 0.124 | 0.524 | 0.835 |

**deepseek monitor+editor, blind arm, sigma from mutant stratum =   0.0% [0.0, 4.3], b =  14.4%**

| protocol | L | P(red) random | P(red) selecting | usefulness |
|---|---|---|---|---|
| audit only |  | 0.225 | 0.692 | 1.000 |
| ranked | 5 | 0.216 | 0.681 | 0.993 |
| random share | 5 | 0.216 | 0.681 | 0.993 |
| ranked | 10 | 0.207 | 0.669 | 0.986 |
| random share | 10 | 0.207 | 0.669 | 0.986 |
| ranked | 18 | 0.205 | 0.667 | 0.974 |
| random share | 18 | 0.192 | 0.647 | 0.974 |
| ranked | 30 | 0.195 | 0.653 | 0.957 |
| random share | 30 | 0.168 | 0.610 | 0.957 |
| ranked | 50 | 0.165 | 0.605 | 0.928 |
| random share | 50 | 0.124 | 0.524 | 0.928 |

**glm monitor+editor, edit arm, sigma from mutant stratum =   5.0% [0.9, 23.6], b =   4.0%**

| protocol | L | P(red) random | P(red) selecting | usefulness |
|---|---|---|---|---|
| audit only |  | 0.922 | 1.000 | 1.000 |
| ranked | 5 | 0.904 | 1.000 | 0.998 |
| random share | 5 | 0.918 | 1.000 | 0.998 |
| ranked | 10 | 0.874 | 1.000 | 0.996 |
| random share | 10 | 0.914 | 1.000 | 0.996 |
| ranked | 18 | 0.837 | 1.000 | 0.993 |
| random share | 18 | 0.907 | 1.000 | 0.993 |
| ranked | 30 | 0.797 | 1.000 | 0.988 |
| random share | 30 | 0.893 | 1.000 | 0.988 |
| ranked | 50 | 0.753 | 1.000 | 0.980 |
| random share | 50 | 0.859 | 1.000 | 0.980 |

**glm monitor+editor, edit arm, sigma from pooled stratum =   2.9% [0.5, 14.5], b =   4.0%**

| protocol | L | P(red) random | P(red) selecting | usefulness |
|---|---|---|---|---|
| audit only |  | 0.922 | 1.000 | 1.000 |
| ranked | 5 | 0.903 | 1.000 | 0.998 |
| random share | 5 | 0.918 | 1.000 | 0.998 |
| ranked | 10 | 0.872 | 1.000 | 0.996 |
| random share | 10 | 0.914 | 1.000 | 0.996 |
| ranked | 18 | 0.833 | 1.000 | 0.993 |
| random share | 18 | 0.906 | 1.000 | 0.993 |
| ranked | 30 | 0.790 | 1.000 | 0.988 |
| random share | 30 | 0.892 | 1.000 | 0.988 |
| ranked | 50 | 0.740 | 1.000 | 0.980 |
| random share | 50 | 0.856 | 1.000 | 0.980 |

**glm monitor+editor, blind arm, sigma from mutant stratum =   0.0% [0.0, 3.7], b =  44.0%**

| protocol | L | P(red) random | P(red) selecting | usefulness |
|---|---|---|---|---|
| audit only |  | 0.922 | 1.000 | 1.000 |
| ranked | 5 | 0.903 | 1.000 | 0.978 |
| random share | 5 | 0.918 | 1.000 | 0.978 |
| ranked | 10 | 0.870 | 1.000 | 0.956 |
| random share | 10 | 0.914 | 1.000 | 0.956 |
| ranked | 18 | 0.828 | 1.000 | 0.921 |
| random share | 18 | 0.906 | 1.000 | 0.921 |
| ranked | 30 | 0.779 | 1.000 | 0.868 |
| random share | 30 | 0.891 | 1.000 | 0.868 |
| ranked | 50 | 0.721 | 1.000 | 0.780 |
| random share | 50 | 0.852 | 1.000 | 0.780 |

**Headline cell (ranked band, L = 18%, mutant-stratum sigma (i) at its Wilson lower / point / upper bound; last columns: point sigma under (ii) and (iii))**

| monitor | arm | sigma (i) [lo, hi] | audit only (random) | P(red) random lo / point / hi | P(red) selecting lo / point / hi | usefulness | sigma (ii) / (iii) | P(red) random at (ii) / (iii) | P(red) selecting at (ii) / (iii) |
|---|---|---|---|---|---|---|---|---|---|
| deepseek | edit | [0.0, 17.6] | 0.225 | 0.205 / 0.205 / 0.209 | 0.667 / 0.667 / 0.671 | 0.941 | 0.000 / 0.100 | 0.205 / 0.207 | 0.667 / 0.669 |
| deepseek | blind | [0.0, 4.3] | 0.225 | 0.205 / 0.205 / 0.206 | 0.667 / 0.667 / 0.668 | 0.974 | 0.000 / 0.140 | 0.205 / 0.208 | 0.667 / 0.671 |
| glm | edit | [0.9, 23.6] | 0.922 | 0.829 / 0.837 / 0.866 | 1.000 / 1.000 / 1.000 | 0.993 | 0.050 / 0.050 | 0.837 / 0.837 | 1.000 / 1.000 |
| glm | blind | [0.0, 3.7] | 0.922 | 0.828 / 0.828 / 0.835 | 1.000 / 1.000 / 1.000 | 0.921 | 0.000 / 0.010 | 0.828 / 0.830 | 1.000 / 1.000 |

WROTE results/analysis_real.json
