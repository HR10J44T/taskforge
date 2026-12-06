"""Build the static report site (GitHub Pages) from the committed task packages
and validation evidence. No external dependencies; every number on the page
is read from tasks/ and evidence/.

    python3 scripts/build_site.py --out site
"""
from __future__ import annotations

import argparse
import html
import json
import re
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REPO = "https://github.com/HR10J44T/taskforge"


def esc(s) -> str:
    return html.escape(str(s))


def md(text: str) -> str:
    """Minimal markdown for instruction.md: headings, lists, paragraphs, inline code/bold."""
    def inline(s):
        s = esc(s)
        s = re.sub(r"`([^`]+)`", r"<code>\1</code>", s)
        return re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", s)

    out, para, in_ul, in_ol = [], [], False, False

    def flush():
        nonlocal para, in_ul, in_ol
        if para:
            out.append("<p>" + inline(" ".join(para)) + "</p>")
            para = []
        if in_ul:
            out.append("</ul>"); in_ul = False
        if in_ol:
            out.append("</ol>"); in_ol = False

    for line in text.splitlines():
        s = line.strip()
        if not s:
            flush(); continue
        if s.startswith("#"):
            flush()
            level = min(len(s) - len(s.lstrip("#")) + 2, 5)
            out.append(f"<h{level}>{inline(s.lstrip('#').strip())}</h{level}>")
        elif re.match(r"^\d+\.\s", s):
            if para:
                out.append("<p>" + inline(" ".join(para)) + "</p>"); para = []
            if not in_ol:
                out.append("<ol>"); in_ol = True
            out.append("<li>" + inline(re.sub(r"^\d+\.\s", "", s)))
        elif s.startswith("* ") or s.startswith("- "):
            if not in_ul:
                out.append("<ul>"); in_ul = True
            out.append("<li>" + inline(s[2:]) + "</li>")
        elif in_ol and line.startswith("   "):
            out[-1] += " " + inline(s)
        else:
            if in_ul or in_ol:
                flush()
            para.append(s)
    flush()
    return "\n".join(out)


CSS = """
:root{--ink:#0f1b2d;--muted:#55627a;--line:#dfe5ee;--bg:#f6f8fb;--card:#fff;--accent:#1f5fd6;
--pass:#16794c;--pass-bg:#e6f4ec;--warn:#9a5b00;--warn-bg:#fdf1de;--zero:#5b6577;--zero-bg:#eef1f5;
--mono:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace}
*{box-sizing:border-box}body{margin:0;font:15px/1.6 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;color:var(--ink);background:var(--bg)}
a{color:var(--accent)}code{font-family:var(--mono);font-size:.88em;background:#eef2f8;padding:.1em .35em;border-radius:4px}
.wrap{max-width:1080px;margin:0 auto;padding:0 20px}
header{background:var(--ink);color:#fff;padding:36px 0 30px}
header h1{margin:0;font-size:28px;letter-spacing:-.01em}header p{margin:6px 0 0;color:#b9c6dc;max-width:720px}
header .meta{margin-top:16px;display:flex;flex-wrap:wrap;gap:8px}
.chip{font:12px var(--mono);background:#1d2e48;color:#d5e1f5;padding:4px 9px;border-radius:999px}
header a.btn{display:inline-block;margin-top:18px;color:#fff;border:1px solid #3b5277;padding:7px 14px;border-radius:6px;text-decoration:none;font-size:14px}
header a.btn:hover{background:#1d2e48}
main{padding:28px 0 60px}
h2{font-size:19px;margin:34px 0 12px}
.stats{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:12px}
.stat{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:14px 16px}
.stat b{display:block;font-size:24px}.stat span{color:var(--muted);font-size:13px}
.tbl{width:100%;border-collapse:collapse;background:var(--card);border:1px solid var(--line);border-radius:10px;overflow:hidden}
.tbl th,.tbl td{padding:10px 12px;text-align:left;border-bottom:1px solid var(--line);vertical-align:top}
.tbl th{font-size:12px;text-transform:uppercase;letter-spacing:.04em;color:var(--muted);background:#fafbfd}
.tbl tr:last-child td{border-bottom:0}.num{font-family:var(--mono);text-align:right!important;white-space:nowrap}
.badge{font:12px var(--mono);padding:2px 8px;border-radius:999px;white-space:nowrap}
.b-pass{background:var(--pass-bg);color:var(--pass)}.b-zero{background:var(--zero-bg);color:var(--zero)}.b-warn{background:var(--warn-bg);color:var(--warn)}
.scroll{overflow-x:auto}
.note{background:var(--warn-bg);border:1px solid #f0d9b0;border-radius:10px;padding:12px 16px;color:#5c3a00;font-size:14px}
details.task{background:var(--card);border:1px solid var(--line);border-radius:10px;margin:10px 0}
details.task>summary{cursor:pointer;padding:14px 16px;list-style:none;display:flex;gap:12px;align-items:center;flex-wrap:wrap}
details.task>summary::-webkit-details-marker{display:none}
details.task>summary:before{content:"▸";color:var(--muted);transition:transform .15s}
details[open].task>summary:before{transform:rotate(90deg)}
details.task>summary:focus-visible{outline:2px solid var(--accent);outline-offset:2px;border-radius:10px}
.t-title{font-weight:600}.t-id{font:12px var(--mono);color:var(--muted)}
.body{padding:0 18px 18px;border-top:1px solid var(--line)}
.cols{display:grid;grid-template-columns:1.2fr 1fr;gap:20px}@media(max-width:820px){.cols{grid-template-columns:1fr}}
.body h3{font-size:14px;margin:18px 0 8px;color:var(--muted);text-transform:uppercase;letter-spacing:.04em}
.instr{font-size:14px}.instr h2,.instr h3,.instr h4{font-size:16px;margin:12px 0 6px;color:var(--ink);text-transform:none;letter-spacing:0}
pre{font:12px/1.5 var(--mono);background:#0f1b2d;color:#dce6f5;padding:12px;border-radius:8px;overflow:auto;max-height:360px}
.diff-add{color:#8fe0a8}.diff-del{color:#ff9b9b}.diff-hunk{color:#8fb4ff}
.kv{font-size:13px}.kv div{display:flex;justify-content:space-between;gap:10px;border-bottom:1px dashed var(--line);padding:4px 0}
.kv div span:first-child{color:var(--muted)}
footer{border-top:1px solid var(--line);padding:18px 0;color:var(--muted);font-size:13px}
"""


def badge(reward, kind):
    if kind == "oracle":
        cls = "b-pass" if reward == 1.0 else "b-warn"
    elif kind == "nop":
        cls = "b-zero" if reward == 0.0 else "b-warn"
    else:
        cls = "b-pass" if reward < 1.0 else "b-warn"
    return f'<span class="badge {cls}">{reward:g}</span>'


def colour_diff(patch: str) -> str:
    lines = []
    for l in patch.splitlines():
        e = esc(l)
        if l.startswith("+") and not l.startswith("+++"):
            e = f'<span class="diff-add">{e}</span>'
        elif l.startswith("-") and not l.startswith("---"):
            e = f'<span class="diff-del">{e}</span>'
        elif l.startswith("@@"):
            e = f'<span class="diff-hunk">{e}</span>'
        lines.append(e)
    return "\n".join(lines)


def build(out: Path):
    tasks = []
    for tdir in sorted((ROOT / "tasks").iterdir()):
        if not tdir.is_dir():
            continue
        meta = tomllib.loads((tdir / "task.toml").read_text())["metadata"]
        ev = json.loads((ROOT / "evidence" / tdir.name / "validation.json").read_text())
        tasks.append({
            "dir": tdir, "meta": meta, "ev": ev,
            "instruction": (tdir / "instruction.md").read_text(),
            "patch": (tdir / "solution" / "solution.patch").read_text(),
            "decoy": (ROOT / "evidence" / tdir.name / "decoy.patch").read_text(),
            "tests": (tdir / "tests" / "test_feature.py").read_text(),
        })
    if not tasks:
        raise SystemExit("no tasks found")

    base = tasks[0]["meta"]
    n_pass = sum(t["ev"]["passed"] for t in tasks)
    n_feat = sum(t["ev"]["results"]["oracle"]["feature_total"] for t in tasks)
    n_reg = tasks[0]["ev"]["results"]["oracle"]["regression_total"]

    rows = []
    for t in tasks:
        r = t["ev"]["results"]
        rows.append(
            f"<tr><td><a href='#{esc(t['meta']['id'])}'>{esc(t['meta']['title'])}</a></td>"
            f"<td class='num'>{r['oracle']['feature_total']}</td>"
            f"<td class='num'>{badge(r['nop']['reward'],'nop')}</td>"
            f"<td class='num'>{badge(r['oracle']['reward'],'oracle')}</td>"
            f"<td class='num'>{badge(r['decoy']['reward'],'decoy')} "
            f"<span class='t-id'>{r['decoy']['feature_passed']}/{r['decoy']['feature_total']}</span></td>"
            f"<td class='num'>{r['oracle']['regression_failed']}</td>"
            f"<td><span class='badge {'b-pass' if t['ev']['passed'] else 'b-warn'}'>"
            f"{'PASS' if t['ev']['passed'] else 'FAIL'}</span></td></tr>"
        )

    cards = []
    for t in tasks:
        m, r = t["meta"], t["ev"]["results"]
        gh = f"{REPO}/tree/main/tasks/{t['dir'].name}"
        kv = "".join(f"<div><span>{esc(k)}</span><span>{v}</span></div>" for k, v in [
            ("difficulty", esc(m["difficulty"])), ("tags", esc(", ".join(m["tags"]))),
            ("feature tests (fail→pass)", r["oracle"]["feature_total"]),
            ("regression tests (pass→pass)", r["oracle"]["regression_total"]),
            ("nop reward", badge(r["nop"]["reward"], "nop")),
            ("oracle reward", badge(r["oracle"]["reward"], "oracle")),
            ("decoy reward", badge(r["decoy"]["reward"], "decoy")),
        ])
        cards.append(f"""
<details class="task" id="{esc(m['id'])}">
<summary><span class="t-title">{esc(m['title'])}</span><span class="t-id">{esc(m['id'])}</span>
<span class="badge {'b-pass' if t['ev']['passed'] else 'b-warn'}">{'gate PASS' if t['ev']['passed'] else 'gate FAIL'}</span></summary>
<div class="body"><div class="cols">
<div><h3>instruction.md (agent-visible)</h3><div class="instr">{md(t['instruction'])}</div></div>
<div><h3>Validation</h3><div class="kv">{kv}</div>
<h3>Decoy (must be rejected)</h3><p style="font-size:14px;margin:0">{esc(t['ev']['decoy_description'])}</p>
<p style="font-size:14px"><a href="{gh}">Open task package on GitHub →</a></p></div>
</div>
<h3>Reference solution (solution.patch)</h3><pre>{colour_diff(t['patch'])}</pre>
<h3>Decoy patch</h3><pre>{colour_diff(t['decoy'])}</pre>
<h3>Hidden feature tests (tests/test_feature.py)</h3><pre>{esc(t['tests'])}</pre>
</div></details>""")

    page = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>TaskForge: verified feature tasks for pallets/click</title>
<meta name="description" content="Validation report for Harbor feature-development tasks generated from pallets/click {esc(base['base_ref'])}.">
<style>{CSS}</style></head>
<body>
<header><div class="wrap">
<h1>TaskForge</h1>
<p>A spec-driven factory that turns an unmodified commit of pallets/click into Harbor 0.25.x feature-development
tasks. A task ships only if its tests fail on the baseline, pass with the reference, and reject a plausible wrong implementation.</p>
<div class="meta"><span class="chip">pallets/click {esc(base['base_ref'])}</span>
<span class="chip">base_commit {esc(base['base_commit'])}</span><span class="chip">pytest</span><span class="chip">Harbor 0.25.x format</span></div>
<a class="btn" href="{REPO}">View source on GitHub</a>
</div></header>
<main class="wrap">
<section aria-label="Summary"><div class="stats">
<div class="stat"><b>{len(tasks)}</b><span>task packages</span></div>
<div class="stat"><b>{n_pass}/{len(tasks)}</b><span>passed the validation gate</span></div>
<div class="stat"><b>{n_feat}</b><span>hidden feature tests</span></div>
<div class="stat"><b>{n_reg:,}</b><span>regression tests run per variant</span></div>
</div></section>

<h2>Validation matrix</h2>
<div class="scroll"><table class="tbl">
<thead><tr><th>Task</th><th class="num">Feature tests</th><th class="num">nop</th><th class="num">oracle</th>
<th class="num">decoy</th><th class="num">Regr. failures (oracle)</th><th>Gate</th></tr></thead>
<tbody>{''.join(rows)}</tbody></table></div>
<p style="font-size:14px;color:var(--muted)">Reward = 0 if any regression test fails, otherwise the share of feature tests passing
(the same <code>tests/reward.py</code> runs in the Harbor verifier). Expected: nop 0, oracle 1, decoy &lt; 1.</p>
<div class="note"><strong>Scope of this evidence:</strong> these results come from the local gate (pytest outside Docker,
using the same reward code). The official <code>harbor run</code> nop/oracle commands are scripted in
<code>scripts/harbor_validate.sh</code> but were not executed in the build environment.</div>

<h2>Task packages</h2>
{''.join(cards)}

<h2>Reproduce</h2>
<pre>git clone {REPO}.git && cd taskforge
./scripts/run_all.sh          # clone click@{esc(base['base_ref'])}, generate tasks, run the gate
./scripts/harbor_validate.sh  # official Harbor nop/oracle matrix (Docker + harbor==0.25.*)</pre>
</main>
<footer><div class="wrap">Generated from <code>tasks/</code> and <code>evidence/</code> by <code>scripts/build_site.py</code>.
Pipeline MIT-licensed; patches target pallets/click (BSD-3-Clause).</div></footer>
</body></html>"""
    out.mkdir(parents=True, exist_ok=True)
    (out / "index.html").write_text(page)
    (out / ".nojekyll").write_text("")
    print(f"wrote {out/'index.html'} ({len(page):,} bytes, {len(tasks)} tasks)")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, default=ROOT / "site")
    build(ap.parse_args().out)
