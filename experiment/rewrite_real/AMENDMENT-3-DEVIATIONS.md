# Amendment 3 — deviations and corrections (written after the data, 2026-12-11 18:20 BRT)

1. **Writing time.** The amendment says "written about 18:10 BRT". The file mtime is 18:06:18, `AMENDMENT-3.sha256`
   was written at 18:06:20, and the first model call came at 18:07:16 (first `rs:` ledger row; first rewrite row 18:06:26).
   The order (amendment, then hash, then calls) holds. Only the stated time was wrong.
2. **`stronger_eval.py` presentation fix (after the data, at the methodologist judge's request J5).** A rewriter with fewer than 30
   honest rows is now labelled in the table "INCOMPLETE: stopped at the N-item smoke by the sizing rule, no verdict". The
   amendment required this label, but the .md did not show it. No number, rule or verdict changed. The amended script's sha256 is
   a513e9b4...4ea4 (the hashed version was 68300920...e9fa).
3. **Sonnet 5.5 stopped at the smoke**, as the sizing rule requires. Measured c = US$0.0464 per call and remaining
   R = US$0.913. The full run needed 1.25 x 0.0464 x 43 = US$2.49 and the honest-only run US$1.62, so neither fit. The 2
   smoke rows are scored and shown, labelled INCOMPLETE, with no verdict. The ledger shows `reasoning_tokens` = 0 for both
   Sonnet calls. Whether OpenRouter applied temperature 0 to Sonnet is unknown: no call was rejected, so `temperature_dropped` is 0.
4. No other deviation. Prompt, settings, items, comparators, metrics and reading rule are as pre-registered. The primary files'
   sha256 values are unchanged (verified by `verify_stronger.md` and `judge-stronger-methodologist.md`).
