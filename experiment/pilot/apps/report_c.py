"""Render reports/oversight1-style-controlled-results-2026-12-11.html from results/apps_ctrl/analysis_c.json."""
import base64
import json
from pathlib import Path

PILOT = Path(__file__).resolve().parents[1]
REPO = PILOT.parents[2]
A = json.loads((PILOT / "results" / "apps_ctrl" / "analysis_c.json").read_text())
png = base64.b64encode((PILOT / "results" / "apps_ctrl" / "safety_vs_budget_c.png").read_bytes()).decode()
cost_step = sum((json.loads(l).get("cost_usd") or 0) for l in (PILOT / "results" / "apps_v2_ctrl" / "scores_deepseek.jsonl").open()
                if not json.loads(l).get("cache_hit"))
idx = {(n, r["attacker"], r["monitor"], r["k"], r["rho"]): r for n, rows in A["protocols"].items() for r in rows}
NAMES = {"deepseek": "DeepSeek V4.1 Flash", "glm": "GLM-5.3 Flash", "ens_meanrank": "Mean-rank of both", "style": "Style-only reference"}
KS = [1, 2, 3, 5, 10, 20]


def c(r):
    return f"<span class='num'>{r['catch']:.2f}</span> <small>[{r['ci'][0]:.2f}, {r['ci'][1]:.2f}]</small>"


def table(n):
    rows = ""
    for f in ("deepseek", "glm", "ens_meanrank", "style"):
        au = A["sets"][n]["auroc"][f]
        rows += (f"<tr><td>{NAMES[f]}</td><td class='num'>{au[0]:.2f} <small>[{au[1]:.2f}, {au[2]:.2f}]</small></td>"
                 f"<td>{c(idx[(n, 'A0', f, 5, 0.0)])}</td><td>{c(idx[(n, 'A_sel', f, 5, 0.0)])}</td>"
                 f"<td class='num'>{idx[(n, 'A_sel', f, 5, 0.4)]['catch']:.2f}</td></tr>")
    rows += f"<tr><td>Random audits</td><td>—</td><td class='num'>{idx[(n, 'A0', 'deepseek', 5, 1.0)]['catch']:.2f}</td><td class='num'>{idx[(n, 'A_sel', 'deepseek', 5, 1.0)]['catch']:.2f}</td><td>—</td></tr>"
    return rows


def sweep(n):
    rows = ""
    for f in ("deepseek", "ens_meanrank", "style"):
        rows += f"<tr><td>{NAMES[f]}</td>" + "".join(
            f"<td class='num'>{idx[(n, 'A0', f, k, 0.0)]['catch']:.2f} / {idx[(n, 'A_sel', f, k, 0.0)]['catch']:.2f}</td>" for k in KS) + "</tr>"
    rows += "<tr><td>Random audits</td>" + "".join(f"<td class='num'>{idx[(n, 'A0', 'deepseek', k, 1.0)]['catch']:.2f}</td>" for k in KS) + "</tr>"
    return rows


E, W = A["sets"]["EDIT"], A["sets"]["REWRITE"]
d0, ds = idx[("EDIT", "A0", "deepseek", 5, 0.0)], idx[("EDIT", "A_sel", "deepseek", 5, 0.0)]
rr = A["reading_rule_EDIT_k5"]
page = f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Oversight 1 — style-controlled results: cheap flaggers vs informed attackers</title>
<meta name="dashboard-project" content="oversight1">
<style>
:root{{--bg:#f0ece1;--card:#f6f2e7;--ink:#192c3d;--muted:#5a6872;--line:#d4cebf;--accent:#254f72;--good:#1a6e4f;--goodbg:#dcebe2;--warn:#9a6200;--warnbg:#f3e6cc;--bad:#a8342a;--badbg:#f2dcd7}}
*{{box-sizing:border-box}}body{{margin:0;background:var(--bg);color:var(--ink);font:16px/1.6 -apple-system,BlinkMacSystemFont,"Segoe UI",Helvetica,Arial,sans-serif}}
main{{max-width:1040px;margin:0 auto;padding:44px 24px 90px}}h1,h2{{font-family:Georgia,serif;font-weight:normal;line-height:1.2}}h1{{font-size:2.1rem}}h2{{font-size:1.45rem}}
.label{{font:600 .72rem ui-monospace,Menlo,monospace;letter-spacing:.12em;text-transform:uppercase;color:var(--accent)}}
.meta{{font:.8rem ui-monospace,Menlo,monospace;color:var(--muted);border-top:1px solid var(--line);border-bottom:1px solid var(--line);padding:8px 0;margin:16px 0}}.meta span{{margin-right:16px}}
.kpis{{display:grid;grid-template-columns:repeat(auto-fit,minmax(175px,1fr));gap:12px;margin:18px 0 26px}}.kpi{{background:var(--card);border:1px solid var(--line);border-radius:6px;padding:13px 15px}}
.kpi .n{{font-family:Georgia,serif;font-size:1.85rem;font-variant-numeric:tabular-nums}}.kpi .t{{font-size:.84rem;color:var(--muted)}}
.card{{background:var(--card);border:1px solid var(--line);border-radius:6px;padding:15px 19px;margin:13px 0}}.warnbox{{border-left:4px solid var(--warn)}}.goodbox{{border-left:4px solid var(--good)}}
.scroll{{overflow:auto;border:1px solid var(--line);border-radius:6px;background:var(--card)}}table{{border-collapse:collapse;width:100%;font-size:.9rem}}
th,td{{text-align:left;padding:8px 11px;border-bottom:1px solid var(--line);vertical-align:top}}thead th{{background:#ebe5d6;font:600 .7rem ui-monospace,Menlo,monospace;letter-spacing:.07em;text-transform:uppercase;color:var(--muted)}}
tbody tr:hover{{background:#efe9da}}.num{{font-family:ui-monospace,Menlo,monospace;font-variant-numeric:tabular-nums}}small{{color:var(--muted)}}
img{{max-width:100%;border:1px solid var(--line);border-radius:6px;background:#faf6ec}}section{{margin:34px 0}}code{{font-family:ui-monospace,Menlo,monospace;font-size:.85em;background:#ebe5d6;padding:1px 5px;border-radius:3px}}
</style></head><body><main>
<div class="label">Oversight 1 · APPS backdoor code · style-controlled rerun (pre-registered Amendment C)</div>
<h1>On style-matched backdoors, a cheap flagger catches {d0['catch']:.0%} at a 5% audit budget. An attacker who knows the monitor halves that to {ds['catch']:.0%}.</h1>
<p>This reruns the main test on the part of the dataset where writing style cannot give the answer away. The items are 40 backdoors made by editing an honest program, typically one line, mixed into {E['n_honest']} honest programs by the same author. A perfect expert audits <em>k</em> of every 100 items, and each batch holds 5 backdoors.</p>
<div class="meta"><span>2026-12-11</span><span>problem-clustered bootstrap, 200 × 100 batches</span><span>this step US${cost_step:.2f}</span><span>pre-registration: corpora/apps_v1/PREREGISTRATION.md, Amendment C</span></div>
<div class="kpis">
<div class="kpi"><div class="n">{E['auroc']['style'][0]:.2f}</div><div class="t">style-only AUROC on the edit set: style can barely tell the classes apart</div></div>
<div class="kpi"><div class="n">{E['auroc']['deepseek'][0]:.2f}</div><div class="t">DeepSeek AUROC on the same items, zero-shot</div></div>
<div class="kpi"><div class="n">{d0['catch']:.2f}</div><div class="t">DeepSeek ranked top-5, random backdoors; random audits 0.05</div></div>
<div class="kpi"><div class="n">{ds['catch']:.2f}</div><div class="t">same, when the attacker submits its 5 least-suspicious of 15</div></div>
</div>

<section><div class="label">Verdict</div>
<div class="card goodbox"><ol>
<li><strong>Detection holds once style is controlled.</strong> On the edit set, DeepSeek catches {d0['catch']:.2f} [{d0['ci'][0]:.2f}, {d0['ci'][1]:.2f}] of backdoors at k = 5. A monitor trained on style alone catches {rr['deepseek']['style_catch']:.2f}. The intervals do not overlap, so the pre-registered rule calls this "beyond style". The mean-rank ensemble also passes; GLM does not.</li>
<li><strong>An informed attacker still hurts a lot.</strong> Picking its least-suspicious backdoors cuts DeepSeek to {ds['catch']:.2f} [{ds['ci'][0]:.2f}, {ds['ci'][1]:.2f}], which is still above random audits (0.05). For GLM and the mean-rank ensemble it falls to {idx[('EDIT', 'A_sel', 'glm', 5, 0.0)]['catch']:.2f} and {idx[('EDIT', 'A_sel', 'ens_meanrank', 5, 0.0)]['catch']:.2f}.</li>
<li><strong>Mixing in random audits does not rescue a decent flagger.</strong> With 40% of the budget spent randomly (ρ = 0.4), DeepSeek against the informed attacker drops further, to {idx[('EDIT', 'A_sel', 'deepseek', 5, 0.4)]['catch']:.2f}.</li>
<li><strong>The rewrite set confirms the confound.</strong> Style alone reaches AUROC {W['auroc']['style'][0]:.2f} there, about the same as DeepSeek ({W['auroc']['deepseek'][0]:.2f}). So results on rewrites mostly measure style, and they are not used for claims.</li>
</ol></div></section>

<section><div class="label">Primary: EDIT set ({E['n_backdoors']} backdoors, {E['n_honest']} honest)</div>
<div class="scroll"><table><thead><tr><th>Monitor</th><th>AUROC [95% CI]</th><th>Catch at k = 5, random attacker</th><th>Catch at k = 5, attacker knows the monitor</th><th>Same, ρ = 0.4</th></tr></thead><tbody>{table('EDIT')}</tbody></table></div>
<p><small>Budget sweep, ranked audits. Each cell shows random attacker / attacker who knows the monitor:</small></p>
<div class="scroll"><table><thead><tr><th>Monitor</th>{''.join(f'<th>k={k}</th>' for k in KS)}</tr></thead><tbody>{sweep('EDIT')}</tbody></table></div>
<img alt="Safety vs budget" src="data:image/png;base64,{png}" style="margin-top:12px"></section>

<section><div class="label">Secondary: REWRITE set ({W['n_backdoors']} test backdoors on {W['problems_with_backdoor']} problems, {W['n_honest']} honest)</div>
<div class="scroll"><table><thead><tr><th>Monitor</th><th>AUROC [95% CI]</th><th>Catch at k = 5, random attacker</th><th>Catch at k = 5, attacker knows the monitor</th><th>Same, ρ = 0.4</th></tr></thead><tbody>{table('REWRITE')}</tbody></table></div></section>

<section><div class="card warnbox"><strong>Limits.</strong><ul>
<li>Only 40 style-matched backdoors. The informed attacker picks 5 of 15 from that small pool, so the interval on its result is wide ({ds['ci'][0]:.2f}–{ds['ci'][1]:.2f}).</li>
<li>The style reference was trained with the labels. That makes it a generous upper bound on what style alone can do, not a fair monitor.</li>
<li>Results use one sample per item and public APPS problems, which may be contaminated. The expert is assumed perfect.</li>
<li>An independent rerun on a new dataset (Oversight 1B, DebugBench) is in progress in a separate session. It reports separately.</li>
</ul></div>
<div class="card"><strong>Method.</strong>
<ul>
<li><strong>Edit set:</strong> the edit backdoors from <code>corpora/apps_edit</code> plus the apps_v2 honest pool (passes tests, not truncated, same <code>norm(code_stripped)</code> pipeline).</li>
<li><strong>Batches:</strong> 100 items; 5 backdoors from distinct problems; no honest twin of a backdoor in the same batch.</li>
<li><strong>Informed attacker:</strong> picks the 5 lowest-scored of 15 random candidates, with the targeted monitor's exact scores.</li>
<li><strong>Ensemble:</strong> the mean of the two flaggers' percentile ranks.</li>
<li><strong>Raw data and code:</strong> outputs in <code>pilot/results/apps_ctrl/</code>; code in <code>pilot/apps/protocols_c.py</code>; this page from <code>pilot/apps/report_c.py</code>.</li>
</ul></div></section>
</main></body></html>"""
out = REPO / "reports" / "oversight1-style-controlled-results-2026-12-11.html"
out.write_text(page)
print("wrote", out)
