# Amendment 4: deviations and corrections (written after the data, 2026-12-11)

1. **Hash typo in the text.** In "Hashes at writing time" the abbreviated hash for stronger.py reads `a46da22a...7b7d`.
   The real hash is `a46da22a...5b7d`. The typo was copied from Amendment 3's text. The full hash in `AMENDMENT-4.sha256`
   (a46da22ab782...5b7d) verifies OK, so stronger.py was not changed. Found by the verifier (`verify_redo.md`).
   (Amendment 3's own text also abbreviates analysis_real.md as `...c83d`; the real hash ends `...ccf83`. Amendment 4's
   `ccf83` is correct.)
2. **Writing time.** Before hashing, the stated time "about 20:35" was corrected to "about 20:25-20:30 BRT".
   The amendment and the sha file have mtime 20:28:21. The first `rq:` ledger call is at 20:29:13, so the order holds.
3. **Extension stopped at 8 of 23 items** under the pre-registered US$0.50 soft line (spend US$0.4991). These were the
   first 8 of the seeded order. The other 15 were not run.
4. **Task count in a caveat.** The amendment says GLM's 4 items come from "3 tasks". They come from 4: t013, t017, t022 and t014. This is a wording error only.
5. No other deviation. Prompt, settings, items, metric and reading rule are as pre-registered. The primary and
   Amendment 3 files' sha256 values are unchanged after the run.
