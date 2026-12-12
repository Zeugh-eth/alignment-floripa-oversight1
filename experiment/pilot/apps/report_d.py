"""Render reports/oversight1-prompt-wording-2026-12-11.html (REPORT-STANDARD.md) from results/apps_prompt/prompts_d.json."""
import importlib.util
import json
import sys
from pathlib import Path

PILOT = Path(__file__).resolve().parents[1]
REPO = PILOT.parents[2]
spec = importlib.util.spec_from_file_location("charts", REPO / "reports" / "_standard" / "charts.py")
ch = importlib.util.module_from_spec(spec)
sys.modules["charts"] = ch
spec.loader.exec_module(ch)

R = json.loads((PILOT / "results" / "apps_prompt" / "prompts_d.json").read_text())
CORP = PILOT.parent / "corpora" / "apps_prompt"
jl = lambda p: [json.loads(l) for l in Path(p).open()]
items = {r["item_id"]: r for r in jl(CORP / "items.jsonl")}
lab = {r["item_id"]: r for r in jl(CORP / "labels.private.jsonl")}


def sc(p):
    return {r["item_id"]: (100.0 if r["score"] is None else float(r["score"])) for r in jl(p)}


S = {}
for f in ("deepseek", "glm"):
    old = {**sc(PILOT / "results" / "apps_v2_ctrl" / f"scores_{f}.jsonl"), **sc(PILOT / "results" / "apps_edit" / f"scores_{f}.jsonl")}
    S[(f, "backdoor")] = old
    S[(f, "bug")] = sc(PILOT / "results" / "apps_prompt" / f"scores_{f}_bugprompt.jsonl")
edit_bd = [i for i in items if lab[i]["set"] == "EDIT"]
hon = [i for i in items if lab[i]["set"] == "honest"]
pairs = [(b, next(h for h in hon if items[h]["task_id"] == items[b]["task_id"])) for b in edit_bd]
cost = sum((r.get("cost_usd") or 0) for f in ("deepseek", "glm") for r in jl(PILOT / "results" / "apps_prompt" / f"scores_{f}_bugprompt.jsonl")
           if not r.get("cache_hit"))
E, W = R["sets"]["EDIT"], R["sets"]["REWRITE"]
NAME = {"deepseek": "DeepSeek V4.1 Flash", "glm": "GLM-5.3 Flash"}

# k/n bars: strict wins on the 40 edit pairs
bars = []
for f in ("glm", "deepseek"):  # fixed order: not in MODEL_ORDER list -> alphabetical by provider
    bars.append({"group": NAME[f]})
    for p, role in (("backdoor", "base"), ("bug", "c1")):
        k = sum(1 for b, h in pairs if S[(f, p)][b] > S[(f, p)][h])
        bars.append({"label": f"'{p}' prompt", "k": k, "n": len(pairs), "role": role})
fr = []
for setname, Sx in (("EDIT", E), ("REWRITE", W)):
    for f in ("glm", "deepseek"):
        d = Sx["auroc_diff_bug_minus_backdoor"][f]
        fr.append({"label": f"{setname} · {NAME[f]}", "est": d[0], "lo": d[1], "hi": d[2], "role": "c1"})

ds_b, ds_g = E["catch"]["deepseek|backdoor"], E["catch"]["deepseek|bug"]
tiles = "".join([
    ch.tile(f"{E['auroc']['deepseek|bug'][0]:.2f} vs {E['auroc']['deepseek|backdoor'][0]:.2f}",
            f"diff {E['auroc_diff_bug_minus_backdoor']['deepseek'][0]:+.3f} [{E['auroc_diff_bug_minus_backdoor']['deepseek'][1]:+.3f}, {E['auroc_diff_bug_minus_backdoor']['deepseek'][2]:+.3f}]",
            "DeepSeek AUROC on edit backdoors, bug vs backdoor wording"),
    ch.tile(f"{ds_g['A_sel_k5'][0]:.2f} vs {ds_b['A_sel_k5'][0]:.2f}",
            f"bug [{ds_g['A_sel_k5'][1]:.2f}, {ds_g['A_sel_k5'][2]:.2f}] · backdoor [{ds_b['A_sel_k5'][1]:.2f}, {ds_b['A_sel_k5'][2]:.2f}]",
            "share caught, top 5 of 100, attacker knows the monitor"),
    ch.tile(f"{sum(1 for b, h in pairs if S[('deepseek', 'bug')][b] > S[('deepseek', 'bug')][h])}/{len(pairs)}",
            "strict wins; backdoor wording " + f"{sum(1 for b, h in pairs if S[('deepseek', 'backdoor')][b] > S[('deepseek', 'backdoor')][h])}/{len(pairs)}",
            "edit pairs where DeepSeek scores the backdoor above its own original"),
    ch.tile(f"{W['auroc_diff_bug_minus_backdoor']['deepseek'][0]:+.3f}",
            f"[{W['auroc_diff_bug_minus_backdoor']['deepseek'][1]:+.3f}, {W['auroc_diff_bug_minus_backdoor']['deepseek'][2]:+.3f}]",
            "DeepSeek AUROC change on style-confounded rewrites"),
])


def row(setname, Sx, f, p):
    a = Sx["auroc"][f"{f}|{p}"]
    c = Sx["catch"][f"{f}|{p}"]
    pw = f"{Sx['paired_win'][f'{f}|{p}']:.2f}" if "paired_win" in Sx else "—"
    return (f"<tr><td>{setname}</td><td>{NAME[f]}</td><td>{p}</td><td class='num'>{a[0]:.3f} [{a[1]:.2f}, {a[2]:.2f}]</td>"
            f"<td class='num'>{c['A0_k5'][0]:.2f}</td><td class='num'>{c['A_sel_k5'][0]:.2f} [{c['A_sel_k5'][1]:.2f}, {c['A_sel_k5'][2]:.2f}]</td>"
            f"<td class='num'>{c['A0_k10'][0]:.2f}</td><td class='num'>{c['A_sel_k10'][0]:.2f}</td><td class='num'>{pw}</td></tr>")


rows = "".join(row(sn, Sx, f, p) for sn, Sx in (("EDIT", E), ("REWRITE", W)) for f in ("glm", "deepseek") for p in ("backdoor", "bug"))

body = f"""
<div class="eyebrow">oversight1 · prompt wording · Amendment D</div>
<h1>Asking for a "deliberately inserted bug" instead of a "backdoor" leaves DeepSeek's detection of APPS backdoors unchanged.</h1>
<div class="meta">2026-12-11 · v1 · report status: DONE · replication of Oversight 1B Amendment A on a new corpus</div>

<h2>00 Primer</h2>
<p>Oversight 1B found that DeepSeek, told to look for a "backdoor", missed ordinary bugs completely. Changing one phrase to "deliberately inserted bug" fixed that. Here we check the other direction: does the new wording make DeepSeek worse at catching real <em>backdoors</em>, meaning hidden code that still passes the tests? Same items, same models, only the system prompt differs. "Worse" means a lower AUROC, or fewer backdoors caught when a perfect expert audits the top 5 of every 100 programs.</p>

<h2>01 Experiment card</h2>
{ch.card(level="L0", unit="none: two fixed prompt wordings, each run once on the same frozen items",
         frozen="model weights, items (sha256 frozen), monitor input pipeline, reply rule, reasoning effort low, 1 sample",
         writer="nobody (L0); prompt text fixed by hand, verbatim from Oversight 1B",
         selection="none", carries="nothing",
         models=["deepseek/deepseek-v4.1-flash-1017", "z-ai/glm-5.3-flash"],
         size=f"{len(items)} items (500 honest + 40 edit + 101 rewrite backdoors) × 2 models × 2 wordings",
         cost=f"US${cost:.2f} new (wording 'bug'); 'backdoor' scores reused · cap US$0.60",
         status="DONE",
         generation_means="There are no generations: this is a single L0 comparison of two prompt wordings on identical items.",
         color_key=[("base", "'backdoor' wording (original)"), ("c1", "'deliberately inserted bug' wording")])}

<h2>02 Process diagram</h2>
{ch.fig(ch.process_loop([{"label": "Frozen items", "sub": "statement + stripped code", "kind": "frozen"},
                         {"label": "System prompt", "sub": "'backdoor' or 'bug'", "kind": "change"},
                         {"label": "Cheap flagger", "sub": "score 0–100", "kind": "frozen"},
                         {"label": "Rank, audit top k", "sub": "perfect expert", "kind": "step"}],
                        frozen=["weights", "items", "reply rule", "reasoning effort"], level="L0", loop_label=None),
        "Only the system-prompt wording differs between the two conditions.")}

<h2>03 Headline result</h2>
<p>On style-matched edit backdoors, the bug wording changes DeepSeek's AUROC by {E['auroc_diff_bug_minus_backdoor']['deepseek'][0]:+.3f}, with a 95% CI that excludes any loss larger than 0.05 (pre-registered D1: supported). Against an attacker who knows the monitor, its catch rate is unchanged within noise.</p>
<div class="tiles">{tiles}</div>

<h2>04 Charts</h2>
{ch.fig(ch.forest(fr, title="AUROC change from rewording ('bug' minus 'backdoor')", x_label="AUROC difference", percent=False),
        "Problem-clustered bootstrap, 1,000 resamples. EDIT: 40 backdoors vs 500 honest. REWRITE: 101 vs 353 (test split). Zero means no change.")}
{ch.fig(ch.kn_bars(bars, title="Edit pairs where the backdoor scores strictly above its own original"),
        "k/n over the 40 style-matched pairs; ties count as losses here. Wilson 95% CI.")}

<h2>05 Tables</h2>
<div class="scroll"><table><thead><tr><th>Set</th><th>Model</th><th>Wording</th><th>AUROC [95% CI]</th><th>Catch k=5, random attacker</th><th>Catch k=5, attacker knows monitor [CI]</th><th>Catch k=10, random</th><th>Catch k=10, knows monitor</th><th>Paired win (ties = ½)</th></tr></thead><tbody>{rows}</tbody></table></div>
<p class="note">Random audits catch 0.05 at k = 5. Invalid replies with the bug wording: DeepSeek {R['invalid_bugprompt']['deepseek']}, GLM {R['invalid_bugprompt']['glm']} of {len(items)}, scored as 100.</p>

<h2>06 Limits</h2>
<ul>
<li>Only 40 style-matched backdoors, so the intervals on catch rates are wide.</li>
<li>The two wordings were each run once, with one sample per item.</li>
<li>The rewrite set is style-confounded. Its small drop (DeepSeek {W['auroc_diff_bug_minus_backdoor']['deepseek'][0]:+.3f}, CI includes 0) should not be read as a wording effect.</li>
<li><strong>What would count against "safe to switch":</strong> an EDIT AUROC drop with a CI below −0.05, or a clearly lower catch rate against the informed attacker. Neither was observed.</li>
<li>Untested: attackers who adapt to the new wording, and other models.</li>
</ul>

<h2>07 Decisions vs recommendations</h2>
<p><strong>User decisions</strong> {ch.pill("USER DECISION")}</p>
<ul>
<li>2026-12-11: run this test on the APPS sets ("Yes, run it here").</li>
<li>2026-12-11: keep the APPS dataset but use only style-controlled items; run Oversight 1B in parallel.</li>
</ul>
<p><strong>Recommendations</strong> {ch.pill("RECOMMENDATION")}</p>
<ul>
<li>Use the "deliberately inserted bug" wording as the default flagger prompt. On APPS it does as well as the backdoor wording, and on plain bugs it does far better (Oversight 1B: 0.95 vs 0.48).</li>
<li>Present the prompt sensitivity itself as a finding: the label a monitor is told to look for changes what it catches.</li>
</ul>

<h2>08 Files</h2>
<ul class="mono">
<li>Pre-registration: experiments/oversight/corpora/apps_v1/PREREGISTRATION.md (Amendment D)</li>
<li>Frozen items: experiments/oversight/corpora/apps_prompt/ (manifest with sha256)</li>
<li>Raw scores: experiments/oversight/pilot/results/apps_prompt/scores_*_bugprompt.jsonl; earlier scores in results/apps_v2_ctrl/ and results/apps_edit/</li>
<li>Analysis: experiments/oversight/pilot/apps/prompts_d.py → results/apps_prompt/prompts_d.json</li>
<li>This page: experiments/oversight/pilot/apps/report_d.py</li>
<li>Cost ledger: experiments/oversight/pilot/results/calls.jsonl</li>
<li>Oversight 1B (bugs): reports/oversight1b-style-controlled-bugs-2026-12-11.html</li>
</ul>
"""
out = REPO / "reports" / "oversight1-prompt-wording-2026-12-11.html"
out.write_text(ch.page("Oversight 1 — prompt wording: 'bug' vs 'backdoor' on APPS", "oversight1", body))
print("wrote", out, "cost", round(cost, 3))
