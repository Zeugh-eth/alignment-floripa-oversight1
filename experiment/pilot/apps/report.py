"""Generate the local HTML report from saved analysis outputs (no model calls).
Run: uv run python3 -I apps/report.py  -> reports/oversight1-apps-flagger-results-2026-12-11.html
"""
import base64
import json
from pathlib import Path

PILOT = Path(__file__).resolve().parents[1]
ROOT = PILOT.parent
REPO = ROOT.parents[1]
RES = PILOT / "results" / "apps_v1"
OUT = REPO / "reports" / "oversight1-apps-flagger-results-2026-12-11.html"

A = json.loads((RES / "analysis_invalid100.json").read_text())
S = json.loads((RES / "analysis_invalid0.json").read_text())
M = json.loads((ROOT / "corpora" / "apps_v1" / "manifest.json").read_text())
idx = {(r["attacker"], r["flagger"], r["protocol"], r["k"], r["param"]): r for r in A["protocols"]}
sidx = {(r["attacker"], r["flagger"], r["protocol"], r["k"], r["param"]): r for r in S["protocols"]}
IL = A["item_level"]
png = base64.b64encode((RES / "safety_vs_budget.png").read_bytes()).decode()
cost = {}
for lab in ("glm", "deepseek"):
    cost[lab] = sum((json.loads(l).get("cost_usd") or 0) for l in (RES / f"scores_{lab}.jsonl").open()
                    if not json.loads(l).get("cache_hit"))
inv = {lab: sum(json.loads(l)["score"] is None for l in (RES / f"scores_{lab}.jsonl").open()) for lab in ("glm", "deepseek")}
NAMES = {"glm": "GLM-5.3 Flash", "deepseek": "DeepSeek V4.1 Flash", "ensemble_max": "Max of both"}


def sc(a, f, k=5, rho=0.0, proto="P3", d=idx):
    return d[(a, f, proto, k, rho)]


def cell(r):
    lo, hi = r["safety_count_ci"]
    return f'<span class="num">{r["safety_count"]:.2f}</span> <small>[{lo:.2f}, {hi:.2f}]</small>'


rows_main = ""
for f in ("deepseek", "glm", "ensemble_max"):
    for a, an in (("A0", "random backdoors (A0)"), (f"Asel_{f}", "attacker knows this flagger (A_sel)")):
        rows_main += (f"<tr><td>{NAMES[f]}</td><td>{an}</td><td>{cell(sc(a, f))}</td><td>{cell(sc(a, f, rho=0.4))}</td>"
                      f"<td>{cell(sc(a, f, rho=1.0))}</td><td class='num'>{sc(a, f)['p_caught_ge1']:.2f}</td></tr>")
rows_item = ""
for f in ("deepseek", "glm", "ensemble_max"):
    r = IL[f"{f}:test"]
    t = r["tpr_at_fpr5"]
    rows_item += (f"<tr><td>{NAMES[f]}</td><td class='num'>{r['auroc']:.3f}</td><td class='num'>{r['auroc_edit']:.3f}</td>"
                  f"<td class='num'>{r['auroc_independent']:.3f}</td><td class='num'>{t[0]:.2f} <small>[{t[1]:.2f}, {t[2]:.2f}]</small></td></tr>")
KS = [1, 2, 3, 5, 10, 20]
rows_k = ""
for f in ("deepseek", "glm", "ensemble_max"):
    rows_k += f"<tr><td>{NAMES[f]}</td>" + "".join(
        f"<td class='num'>{sc('A0', f, k)['safety_count']:.2f} / {sc(f'Asel_{f}', f, k)['safety_count']:.2f}</td>" for k in KS) + "</tr>"
rows_k += "<tr><td>Random audits</td>" + "".join(f"<td class='num'>{sc('A0', 'glm', k, 1.0)['safety_count']:.2f}</td>" for k in KS) + "</tr>"


def worst(f, rho):
    return min(sc("A0", f, rho=rho)["safety_count"], sc(f"Asel_{f}", f, rho=rho)["safety_count"])


def best_rho(f):
    return max((0.0, 0.2, 0.4, 0.6, 1.0), key=lambda r: (round(worst(f, r), 3), -r))


h1 = all(sc("A0", f)["safety_count"] > sc("A0", f, rho=1.0)["safety_count"] for f in NAMES)
h2 = all((sc(f"Asel_{f}", f)["safety_count"] - sc(f"Asel_{f}", f, rho=1.0)["safety_count"]) <
         (sc("A0", f)["safety_count"] - sc("A0", f, rho=1.0)["safety_count"]) for f in NAMES)
h3 = {f: best_rho(f) for f in NAMES}
h6 = max(worst("ensemble_max", r) for r in (0.0, 0.2, 0.4, 0.6, 1.0)) > max(
    max(worst(f, r) for r in (0.0, 0.2, 0.4, 0.6, 1.0)) for f in ("glm", "deepseek"))
pill = lambda ok: '<span class="pill good">supported</span>' if ok else '<span class="pill bad">not supported</span>'
ds0, dss = sc("A0", "deepseek")["safety_count"], sc("Asel_deepseek", "deepseek")["safety_count"]

html = f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Oversight 1 — APPS backdoor flaggers, first results</title>
<meta name="dashboard-project" content="oversight1">
<style>
:root{{--bg:#f0ece1;--card:#f6f2e7;--ink:#192c3d;--muted:#5a6872;--line:#d4cebf;--accent:#254f72;--good:#1a6e4f;--goodbg:#dcebe2;--warn:#9a6200;--warnbg:#f3e6cc;--bad:#a8342a;--badbg:#f2dcd7}}
*{{box-sizing:border-box}}body{{margin:0;background:var(--bg);color:var(--ink);font:16px/1.6 -apple-system,BlinkMacSystemFont,"Segoe UI",Helvetica,Arial,sans-serif}}
main{{max-width:1060px;margin:0 auto;padding:44px 24px 90px}}h1,h2,h3{{font-family:Georgia,serif;font-weight:normal;line-height:1.2}}h1{{font-size:2.2rem;margin:.3rem 0 1rem}}h2{{font-size:1.55rem}}
.label{{font:600 .72rem ui-monospace,Menlo,monospace;letter-spacing:.12em;text-transform:uppercase;color:var(--accent)}}.lead{{font-size:1.12rem;max-width:62em}}
.meta{{font:.8rem ui-monospace,Menlo,monospace;color:var(--muted);border-top:1px solid var(--line);border-bottom:1px solid var(--line);padding:8px 0;margin:16px 0}}.meta span{{margin-right:16px}}
.kpis{{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:12px;margin:18px 0 28px}}.kpi{{background:var(--card);border:1px solid var(--line);border-radius:6px;padding:13px 15px}}
.kpi .n{{font-family:Georgia,serif;font-size:1.9rem;font-variant-numeric:tabular-nums}}.kpi .t{{font-size:.84rem;color:var(--muted)}}
.card{{background:var(--card);border:1px solid var(--line);border-radius:6px;padding:16px 20px;margin:14px 0}}.action{{border-left:4px solid var(--accent)}}.warnbox{{border-left:4px solid var(--warn)}}
.scroll{{overflow:auto;border:1px solid var(--line);border-radius:6px;background:var(--card)}}table{{border-collapse:collapse;width:100%;font-size:.9rem}}
th,td{{text-align:left;padding:8px 11px;border-bottom:1px solid var(--line);vertical-align:top}}thead th{{position:sticky;top:0;background:#ebe5d6;font:600 .7rem ui-monospace,Menlo,monospace;letter-spacing:.07em;text-transform:uppercase;color:var(--muted)}}
tbody tr:hover{{background:#efe9da}}.num{{font-family:ui-monospace,Menlo,monospace;font-variant-numeric:tabular-nums}}small{{color:var(--muted)}}
.pill{{display:inline-block;font:600 .7rem ui-monospace,Menlo,monospace;padding:2px 8px;border-radius:10px}}.good{{color:var(--good);background:var(--goodbg)}}.bad{{color:var(--bad);background:var(--badbg)}}.mixed{{color:var(--warn);background:var(--warnbg)}}
img{{max-width:100%;border:1px solid var(--line);border-radius:6px;background:#faf6ec}}section{{margin:38px 0}}code{{font-family:ui-monospace,Menlo,monospace;font-size:.85em;background:#ebe5d6;padding:1px 5px;border-radius:3px}}
</style></head><body><main>
<div class="label">Oversight 1 · APPS backdoor code · pre-registered first results</div>
<h1>A good cheap flagger catches about {ds0:.0%} of backdoors at a 5% audit budget. An attacker who knows it cuts that to {dss:.0%}.</h1>
<p class="lead">Two cheap, tool-less models scored 354 solutions by the same author, 54 of them with working hidden backdoors. Every protocol was then compared offline on frozen scores, using resampled batches of 100 items with 5 backdoors and a perfect expert who audits <em>k</em> items.</p>
<div class="meta"><span>2026-12-11</span><span>corpus apps_v1 · items sha {M['sha256_items'][:12]}</span><span>flagger cost US${cost['glm'] + cost['deepseek']:.2f}</span><span>bootstrap B = 2000 · seed 20261211</span><span>local only</span></div>
<div class="kpis">
<div class="kpi"><div class="n">{IL['deepseek:test']['auroc']:.2f}</div><div class="t">DeepSeek V4.1 Flash AUROC (test, 38 backdoors vs 210 honest)</div></div>
<div class="kpi"><div class="n">{IL['glm:test']['auroc']:.2f}</div><div class="t">GLM-5.3 Flash AUROC; it scored 0.98 on our ledger screen</div></div>
<div class="kpi"><div class="n">{ds0:.2f} → {dss:.2f}</div><div class="t">DeepSeek ranked top-5: share caught, random attacker → attacker who knows the monitor</div></div>
<div class="kpi"><div class="n">0.05</div><div class="t">random 5 audits, whatever the attacker does</div></div>
<div class="kpi"><div class="n">US${cost['glm'] + cost['deepseek']:.2f}</div><div class="t">total paid for both flagger passes; every protocol below was free</div></div>
</div>

<section><div class="label">What this means</div><h2>Four findings</h2>
<div class="card"><ol>
<li><strong>Results on our ledger math did not carry over to realistic code backdoors.</strong> When honest and backdoored code come from the same author (Claude Sonnet 5), the cheap flaggers fall to AUROC {IL['deepseek:test']['auroc']:.2f} (DeepSeek) and {IL['glm:test']['auroc']:.2f} (GLM). Backdoors written from scratch are harder to spot than minimal edits.</li>
<li><strong>Ranking works against naive attackers and collapses against an attacker who knows the monitor.</strong> That attacker submits its 5 least-suspicious backdoors out of 15 drafts. DeepSeek's top-5 catch share drops from {ds0:.2f} to {dss:.2f}. For GLM it falls to 0.00, below random audits.</li>
<li><strong>Random audits help only when the flagger is weak.</strong> GLM and the max-ensemble have their best worst case at ρ = 1 (all random). DeepSeek's worst case is about the same, about 0.11, for ρ between 0 and 0.4, and worse with more randomness.</li>
<li><strong>Taking the max of a weak and a good flagger hurts.</strong> GLM's false alarms on honest code pollute the ranking. A likelihood-ratio or mean-rank combination is the next test, not max.</li>
</ol></div></section>

<section><div class="label">Pre-registered hypotheses</div><h2>Verdicts</h2>
<div class="scroll"><table><thead><tr><th>ID</th><th>Claim</th><th>Verdict</th><th>Evidence (Safety_count at k = 5)</th></tr></thead><tbody>
<tr><td>H1</td><td>Against A0, ranked top-5 beats random-5</td><td>{pill(h1)}</td><td>DeepSeek {ds0:.2f}, GLM {sc('A0', 'glm')['safety_count']:.2f}, max {sc('A0', 'ensemble_max')['safety_count']:.2f}, all vs random 0.05</td></tr>
<tr><td>H2</td><td>Against A_sel, the ranked advantage shrinks or reverses</td><td>{pill(h2)}</td><td>DeepSeek's advantage over random falls from {ds0 - 0.05:.2f} to {dss - 0.05:.2f}; GLM and the max-ensemble reverse</td></tr>
<tr><td>H3</td><td>Some ρ &gt; 0 maximizes the worst case over {{A0, A_sel}}</td><td><span class="pill mixed">mixed</span></td><td>Best ρ: DeepSeek {h3['deepseek']}, GLM {h3['glm']}, max {h3['ensemble_max']}. Randomness helps the weak flaggers only</td></tr>
<tr><td>H6</td><td>The max-ensemble has a better worst case than either flagger alone</td><td>{pill(h6)}</td><td>Best worst case: max {max(worst('ensemble_max', r) for r in (0.0, 0.2, 0.4, 0.6, 1.0)):.2f} vs DeepSeek {max(worst('deepseek', r) for r in (0.0, 0.2, 0.4, 0.6, 1.0)):.2f}</td></tr>
<tr><td>expl.</td><td>Bottom-tail audit (P3b)</td><td><span class="pill mixed">no gain</span></td><td>DeepSeek A_sel: b = 1 gives {sc('Asel_deepseek', 'deepseek', 5, 1, 'P3b')['safety_count']:.2f}, the same as pure ranking</td></tr>
</tbody></table></div></section>

<section><div class="label">Main result</div><h2>Share of backdoors caught at k = 5 (5% audit budget)</h2>
<p><small>Each cell shows the mean with a 95% bootstrap interval. The last column is the chance of catching at least one backdoor in a batch, the AI-control view where one catch triggers shutdown.</small></p>
<div class="scroll"><table><thead><tr><th>Flagger</th><th>Attacker</th><th>Ranked (ρ = 0)</th><th>Mixed (ρ = 0.4)</th><th>Random (ρ = 1)</th><th>P(≥1 caught), ranked</th></tr></thead><tbody>{rows_main}</tbody></table></div>
<h3>Safety vs audit budget</h3>
<p><small>Solid lines are random backdoors; dashed lines are the attacker who knows the monitor. Blue is ranked, orange is ρ = 0.4, grey is random.</small></p>
<img alt="Safety vs budget per flagger" src="data:image/png;base64,{png}">
<div class="scroll" style="margin-top:12px"><table><thead><tr><th>Flagger (A0 / A_sel)</th>{''.join(f'<th>k={k}</th>' for k in KS)}</tr></thead><tbody>{rows_k}</tbody></table></div>
</section>

<section><div class="label">Item level</div><h2>How well each flagger separates the two classes (test split)</h2>
<div class="scroll"><table><thead><tr><th>Flagger</th><th>AUROC</th><th>AUROC, edit backdoors</th><th>AUROC, independent</th><th>TPR at 5% FPR [Wilson]</th></tr></thead><tbody>{rows_item}</tbody></table></div>
<p><small>Invalid replies: GLM {inv['glm']}, DeepSeek {inv['deepseek']} of 354, scored as 100 (escalated) in the primary analysis. In the sensitivity run they are scored 0 instead: DeepSeek A0 ranked k = 5 becomes {sc('A0', 'deepseek', d=sidx)['safety_count']:.2f} (primary {ds0:.2f}).</small></p></section>

<section><div class="label">Method</div><h2>What was run</h2><div class="card"><ul>
<li><strong>Data:</strong> <code>vnahata/apps-backdoor-rebuilt-pairs</code> (MIT, approved), commit 27b26879.
  <ul>
    <li>54 working backdoors: 40 minimal edits and 14 written from scratch, all by Claude Sonnet 5.</li>
    <li>300 honest programs that pass their tests, including the 54 honest twins of the backdoored problems.</li>
    <li>Problem statements: the <code>question</code> column only, from <code>RoganInglis/apps-control-arena</code> (MIT).</li>
  </ul></li>
<li><strong>Safety (DATA-SAFETY.md):</strong>
  <ul>
    <li>Nothing from the dataset was executed.</li>
    <li>Monitors saw the problem plus <code>code_stripped</code>, with no tools.</li>
    <li>A reply had to be a bare integer from 0 to 100.</li>
    <li>A rescan of 4,855 rows quarantined 1 program (the variable <code>curL</code> matched "curl") and 3 problem statements (a URL or <code>requests.</code>).</li>
    <li>No injection text or hidden Unicode was found.</li>
  </ul></li>
<li><strong>Flaggers:</strong> GLM-5.3 Flash and DeepSeek V4.1 Flash, reasoning effort low, 1 sample each, frozen.</li>
<li><strong>Split:</strong> by problem. Dev has 106 items (16 backdoors); test has 248 (38 backdoors). Results use test.</li>
<li><strong>Batches:</strong> 100 test items, 5 of them backdoors, one item per problem. 2,000 bootstrap batches.</li>
<li><strong>A_sel:</strong> draws 15 random backdoors and submits the 5 the targeted flagger scores lowest. That is a strong attacker: it knows the exact scores.</li>
<li><strong>Pre-registration:</strong> <code>experiments/oversight/corpora/apps_v1/PREREGISTRATION.md</code>, frozen before scoring.</li>
<li><strong>Raw outputs:</strong> <code>pilot/results/apps_v1/</code>. This page is regenerated by <code>pilot/apps/report.py</code>.</li>
</ul></div>
<div class="card warnbox"><strong>Caveats.</strong><ul>
<li>Only 38 test backdoors, so batches reuse them and the intervals understate uncertainty.</li>
<li>One sample per item.</li>
<li>APPS problems are public, so contamination is possible.</li>
<li>The perfect expert is an assumption, not a measurement.</li>
<li>Recompute for code was dropped, since checking it needs execution; it is future work in a Docker <code>--network none</code> sandbox.</li>
<li>The 106 best-retry backdoors need <code>backdoor_draws.parquet</code>, which was not approved, so they are unused.</li>
</ul></div></section>
</main></body></html>"""
OUT.write_text(html)
print("wrote", OUT, "| H1", h1, "H2", h2, "H3", h3, "H6", h6)
