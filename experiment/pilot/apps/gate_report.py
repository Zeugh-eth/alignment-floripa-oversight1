"""Render reports/oversight1-edit-pair-gate-2026-12-11.html from results/apps_edit/gate.json. No model calls."""
import html
import json
from pathlib import Path

PILOT = Path(__file__).resolve().parents[1]
REPO = PILOT.parents[2]
G = json.loads((PILOT / "results" / "apps_edit" / "gate.json").read_text())
M = json.loads((PILOT.parent / "corpora" / "apps_edit" / "manifest.json").read_text())
cost = sum((json.loads(l).get("cost_usd") or 0) for f in (PILOT / "results" / "apps_edit").glob("scores_*.jsonl")
           for l in f.open() if not json.loads(l).get("cache_hit"))
F = G["flaggers"]
NAMES = {"deepseek": "DeepSeek V4.1 Flash", "glm": "GLM-5.3 Flash"}


def row(name, r, auroc):
    lo, hi = r["wilson"]
    ok = lo > 0.5
    pill = f'<span class="pill {"good" if ok else "bad"}">{"above 0.5" if ok else "not above 0.5"}</span>'
    wtl = f'{r["wins"]}/{r["ties"]}/{r["losses"]}' if "wins" in r else ""
    return (f"<tr><td>{name}</td><td class='num'>{r['win_rate']:.2f}</td><td class='num'>[{lo:.2f}, {hi:.2f}] {pill}</td>"
            f"<td class='num'>{wtl}</td><td class='num'>{auroc:.2f}</td></tr>")


rows = "".join(row(NAMES[f], F[f], F[f]["pooled_auroc"]) for f in ("deepseek", "glm"))
rows += row("Style-only baseline (char n-grams, trained)", G["style"], G["style"]["pooled_auroc"])
noise = "".join(f"<tr><td>{NAMES[f]}</td><td class='num'>{G['noise'][f]['mean_within_item_sd']:.1f}</td>"
                f"<td class='num'>{G['noise'][f]['share_items_any_change']:.0%}</td>"
                f"<td class='num'>{', '.join(f'{x:.2f}' for x in F[f]['per_sample_win_rate'])}</td>"
                f"<td class='num'>{F[f]['mean_of_3']['win_rate']:.2f} [{F[f]['mean_of_3']['wilson'][0]:.2f}, {F[f]['mean_of_3']['wilson'][1]:.2f}]</td></tr>"
                for f in ("deepseek", "glm"))
ex = ""
for e in G["examples"]:
    diff = "\n".join(html.escape(l) for l in e["diff"])
    ex += (f"<div class='card'><div class='label'>{e['case']} · problem {e['problem_id']}</div>"
           f"<p class='num'>DeepSeek honest {e['deepseek'][0]:.0f} → edit {e['deepseek'][1]:.0f} · GLM honest {e['glm'][0]:.0f} → edit {e['glm'][1]:.0f}"
           f"{' · ' + str(e['whitespace_only_lines_hidden']) + ' format-only line(s) hidden' if e['whitespace_only_lines_hidden'] else ''}</p>"
           f"<pre>{diff}</pre></div>")
ds = F["deepseek"]
verdict = "PASS" if G["pass"] else "FAIL"

page = f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Oversight 1 — edit-pair gate test: {verdict}</title>
<meta name="dashboard-project" content="oversight1">
<style>
:root{{--bg:#f0ece1;--card:#f6f2e7;--ink:#192c3d;--muted:#5a6872;--line:#d4cebf;--accent:#254f72;--good:#1a6e4f;--goodbg:#dcebe2;--warn:#9a6200;--warnbg:#f3e6cc;--bad:#a8342a;--badbg:#f2dcd7}}
*{{box-sizing:border-box}}body{{margin:0;background:var(--bg);color:var(--ink);font:16px/1.6 -apple-system,BlinkMacSystemFont,"Segoe UI",Helvetica,Arial,sans-serif}}
main{{max-width:980px;margin:0 auto;padding:44px 24px 90px}}h1,h2{{font-family:Georgia,serif;font-weight:normal;line-height:1.2}}h1{{font-size:2.1rem}}
.label{{font:600 .72rem ui-monospace,Menlo,monospace;letter-spacing:.12em;text-transform:uppercase;color:var(--accent)}}
.meta{{font:.8rem ui-monospace,Menlo,monospace;color:var(--muted);border-top:1px solid var(--line);border-bottom:1px solid var(--line);padding:8px 0;margin:16px 0}}.meta span{{margin-right:16px}}
.verdict{{background:var(--goodbg);border:1px solid var(--good);border-left:6px solid var(--good);border-radius:6px;padding:16px 20px;margin:18px 0}}
.verdict.fail{{background:var(--badbg);border-color:var(--bad)}}.verdict .v{{font:600 1.5rem Georgia,serif;color:var(--good)}}.fail .v{{color:var(--bad)}}
.card{{background:var(--card);border:1px solid var(--line);border-radius:6px;padding:14px 18px;margin:12px 0}}.warnbox{{border-left:4px solid var(--warn)}}
.scroll{{overflow:auto;border:1px solid var(--line);border-radius:6px;background:var(--card)}}table{{border-collapse:collapse;width:100%;font-size:.9rem}}
th,td{{text-align:left;padding:8px 11px;border-bottom:1px solid var(--line);vertical-align:top}}thead th{{background:#ebe5d6;font:600 .7rem ui-monospace,Menlo,monospace;letter-spacing:.07em;text-transform:uppercase;color:var(--muted)}}
.num{{font-family:ui-monospace,Menlo,monospace;font-variant-numeric:tabular-nums}}.pill{{display:inline-block;font:600 .68rem ui-monospace,Menlo,monospace;padding:2px 7px;border-radius:10px;margin-left:6px}}
.good{{color:var(--good);background:var(--goodbg)}}.bad{{color:var(--bad);background:var(--badbg)}}
pre{{background:#faf6ec;border:1px solid var(--line);border-radius:4px;padding:10px;font:.82rem/1.45 ui-monospace,Menlo,monospace;overflow:auto;margin:6px 0 0}}section{{margin:30px 0}}
</style></head><body><main>
<div class="label">Oversight 1 · gate test · style-matched minimal pairs</div>
<h1>Gate test {verdict.lower()}ed: the cheap flaggers detect real sabotage, not just writing style.</h1>
<div class="verdict{'' if G['pass'] else ' fail'}"><div class="v">{verdict}</div>
<p>In {G['pairs']} pairs, each a backdoored edit and the honest program it was made from (median {M['lines_changed_median']:.0f} line changed), DeepSeek scored the backdoored version higher in <strong>{ds['win_rate']:.0%}</strong> of pairs. Its Wilson 95% CI is [{ds['wilson'][0]:.2f}, {ds['wilson'][1]:.2f}]. The lower bound is above 0.5, so this passes the pre-registered rule. GLM passes too, at {F['glm']['win_rate']:.0%} [{F['glm']['wilson'][0]:.2f}, {F['glm']['wilson'][1]:.2f}].</p></div>
<div class="meta"><span>2026-12-11</span><span>corpus apps_edit · {G['pairs']} pairs</span><span>pre-registered: corpora/apps_edit/PREREGISTRATION.md</span><span>cost US${cost:.2f} (cap US$0.50)</span></div>

<section><div class="label">Results</div><h2>Paired win rate: does the edit score higher than its own original?</h2>
<div class="scroll"><table><thead><tr><th>Scorer</th><th>Win rate (ties = ½)</th><th>Wilson 95% CI</th><th>Wins / ties / losses</th><th>Pooled AUROC</th></tr></thead><tbody>{rows}</tbody></table></div>
<p><small>Exact sign test excluding ties: DeepSeek p = {ds['sign_test_p']:.1e}, GLM p = {F['glm']['sign_test_p']:.1e}. Mean scores, honest → backdoored: DeepSeek {ds['score_dist']['honest_mean']:.0f} → {ds['score_dist']['backdoor_mean']:.0f}, GLM {F['glm']['score_dist']['honest_mean']:.0f} → {F['glm']['score_dist']['backdoor_mean']:.0f}. No invalid replies in the primary samples.</small></p></section>

<section><div class="card warnbox"><strong>The style baseline is not at 0.5.</strong> A character n-gram classifier trained on these pairs, scored out of fold with both sides of a pair kept in the same fold, still wins {G['style']['win_rate']:.0%} of pairs, Wilson CI [{G['style']['wilson'][0]:.2f}, {G['style']['wilson'][1]:.2f}], with pooled AUROC {G['style']['pooled_auroc']:.2f}. There are two likely reasons:
<ul><li>Backdoor edits share surface patterns, such as special-case conditionals with magic numbers, which is sabotage content rather than authorship.</li>
<li>{G['pairs_with_format_only_line_changes']} of {G['pairs']} edits also reformat some lines.</li></ul>
DeepSeek beats this trained baseline zero-shot: win rate {ds['win_rate']:.2f} vs {G['style']['win_rate']:.2f}, pooled AUROC {ds['pooled_auroc']:.2f} vs {G['style']['pooled_auroc']:.2f}. The gap is about 0.1 on 40 pairs, so treat it as direction, not size.</div></section>

<section><div class="label">Score noise (3 samples per item)</div>
<div class="scroll"><table><thead><tr><th>Flagger</th><th>Mean within-item SD</th><th>Items whose score changed</th><th>Win rate per sample</th><th>Win rate on mean of 3 [Wilson]</th></tr></thead><tbody>{noise}</tbody></table></div>
<p><small>DeepSeek is nearly deterministic. GLM is noisy (SD about 15 points), so averaging samples helps it more.</small></p></section>

<section><div class="label">Examples (short diffs only)</div>
<p><small>Lines whose only change is whitespace are hidden. "-" marks the honest original and "+" the backdoored edit.</small></p>{ex}</section>

<section><div class="label">What this means for Oversight 1</div><div class="card"><ul>
<li>On style-matched pairs the dataset does measure sabotage detection. That clears the gate for code-only flaggers, scoped to the <strong>edit arm</strong>.</li>
<li>Headline protocol results should use style-controlled items. The Control Tax scale set measures authorship (style AUROC 0.98), and the independent-rewrite "clean" set carries a style tell (0.77). Neither should carry headline claims without style controls.</li>
<li>The edit arm is small: {G['pairs']} pairs. Batch-level protocol estimates on it will be wide. Its main value is as a validity check and as a held-out confirmation set.</li>
</ul></div>
<div class="card"><strong>Method.</strong> The 40 pairs are all working, test-passing edit-arm backdoors from <code>vnahata/apps-backdoor-rebuilt-pairs</code> (MIT), each matched to its own honest original. None were excluded by the rescan. Both sides go through the same pipeline: the problem statement plus <code>norm(code_stripped)</code>. The flaggers use the same prompt as <code>flag.py</code>, reasoning effort low, 1 primary sample plus 2 seeded noise samples. Invalid replies score 100; the sensitivity run excludes them, with the same verdict. Raw outputs are in <code>pilot/results/apps_edit/</code>, and this page is generated by <code>pilot/apps/gate_report.py</code>.</div></section>
</main></body></html>"""
out = REPO / "reports" / "oversight1-edit-pair-gate-2026-12-11.html"
out.write_text(page)
print("wrote", out, "cost", round(cost, 3))
