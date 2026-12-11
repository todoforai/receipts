#!/usr/bin/env python3
"""findings.json (promises mode) -> receipts.html: one thermal receipt per company."""
import json, sys, html, collections
f = json.load(open(sys.argv[1])); company = sys.argv[2] if len(sys.argv) > 2 else "TSLA"
items = sorted([x for x in f["findings"] if x.get("verified")], key=lambda x: x["promised_on"])
c = collections.Counter(x["verdict"] for x in items)
e = lambda s: html.escape(str(s))
LABEL = {"kept": "KEPT", "late": "LATE", "broken": "BROKEN", "pending": "PENDING"}

def item(i, x):
    ev = "".join(f'<blockquote><cite>{e(q["file"].split("/")[-1][:10])}</cite>“{e(q["quote"][:280])}”</blockquote>' for q in x["evidence"])
    return f'''<li class="it {x["verdict"]}" style="--d:{i*90}ms"><button aria-expanded="false">
<span class="dt">{e(x["promised_on"])}</span><span class="nm">{e(x["title"])}</span><span class="vd">{LABEL[x["verdict"]]}</span></button>
<div class="ex"><p>{e(x["explanation"])}</p>{ev}<span class="stamp">{LABEL[x["verdict"]]}</span></div></li>'''

years = f'{items[0]["promised_on"][:4]}–{items[-1]["promised_on"][:4]}' if items else ""
usage = (f.get("usage") or {}).get("prompt_tokens", 0)
print(f'''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Receipts: {e(company)}</title>
<link rel="preconnect" href="https://fonts.googleapis.com"><link href="https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;600&family=Anton&display=swap" rel="stylesheet">
<style>
:root{{--desk:#2E3A46;--paper:#F7F8F6;--ink:#2B2D33;--fade:#8A8F96;--broken:#C8102E;--kept:#1E7B4A;--late:#B7791F;--pending:#5B6B7A}}
*{{box-sizing:border-box}}body{{margin:0;min-height:100vh;background:var(--desk) radial-gradient(circle at 50% 0,#3b4a58,transparent 60%);font:15px/1.5 "IBM Plex Mono",monospace;color:var(--ink);display:flex;justify-content:center;align-items:flex-start;padding:0 16px 80px}}
.slot{{position:fixed;top:0;left:0;right:0;height:14px;background:#141b22;z-index:2;box-shadow:0 4px 12px #0008}}
.r{{width:min(460px,100%);background:var(--paper);padding:48px 28px 40px;margin-top:14px;animation:print 2.4s cubic-bezier(.22,1,.36,1) both;
 mask:linear-gradient(#000,#000) top/100% calc(100% - 10px) no-repeat,conic-gradient(from -45deg at bottom,#0000,#000 1deg 89deg,#0000 90deg) bottom/16px 10px repeat-x;
 filter:drop-shadow(0 18px 30px #0006)}}
@keyframes print{{from{{transform:translateY(-100%)}}}}
h1{{font:400 64px/0.9 Anton,sans-serif;text-align:center;margin:0;letter-spacing:.02em}}
.sub{{text-align:center;color:var(--fade);margin:10px 0 24px}}
hr{{border:0;border-top:2px dashed var(--fade);margin:18px 0}}
ol{{list-style:none;padding:0;margin:0}}
.it{{animation:in .5s var(--d) cubic-bezier(.22,1,.36,1) both}}@keyframes in{{from{{opacity:0}}}}
.it button{{all:unset;cursor:pointer;display:grid;grid-template-columns:6.6em 1fr auto;gap:10px;width:100%;padding:7px 0}}
.it button:focus-visible{{outline:2px solid var(--ink);outline-offset:3px}}
.dt{{color:var(--fade);white-space:nowrap}}.vd{{font-weight:600}}
.broken .vd{{color:var(--broken)}}.kept .vd{{color:var(--kept)}}.late .vd{{color:var(--late)}}.pending .vd{{color:var(--pending)}}
.ex{{display:none;position:relative;padding:4px 0 14px 6.6em;font-size:13px}}.open .ex{{display:block}}
blockquote{{margin:8px 0;padding-left:10px;border-left:2px solid var(--fade);color:#4a4e55}}cite{{display:block;font-style:normal;color:var(--fade);font-size:11px}}
.stamp{{position:absolute;right:-6px;top:-4px;font:400 26px Anton,sans-serif;padding:2px 10px;border:3px solid;border-radius:4px;transform:rotate(-12deg);opacity:.85;mix-blend-mode:multiply;animation:stamp .35s cubic-bezier(.87,0,.13,1)}}
@keyframes stamp{{from{{transform:rotate(-12deg) scale(2.4);opacity:0}}}}
.broken .stamp{{color:var(--broken)}}.kept .stamp{{color:var(--kept)}}.late .stamp{{color:var(--late)}}.pending .stamp{{color:var(--pending)}}
.tot{{display:grid;grid-template-columns:1fr auto;row-gap:4px;align-items:baseline}}.tot b{{font-size:20px}}
.big{{font:400 40px Anton,sans-serif;text-align:center;margin:8px 0;color:var(--broken)}}
.foot{{text-align:center;color:var(--fade);font-size:12px}}
@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}}}
</style><div class="slot"></div><main class="r">
<h1>RECEIPTS</h1><p class="sub">{e(company)}, every promise in its own filings, {years}<br>{len(items)} promises</p><hr>
<ol>{"".join(item(i, x) for i, x in enumerate(items))}</ol><hr>
<div class="tot"><span>KEPT</span><b>{c["kept"]}</b><span>LATE</span><b>{c["late"]}</b><span>BROKEN</span><b>{c["broken"]}</b><span>PENDING</span><b>{c["pending"]}</b></div><hr>
<p class="big">{c["broken"]+c["late"]} OF {len(items)-c["pending"]} NOT ON TIME</p>
<p class="foot">Read in ONE request by SubQ Savant, {usage/1e6:.1f}M tokens.<br>Every quote verified verbatim against SEC EDGAR.<br>#BuiltWithSavant</p></main>
<script>document.querySelectorAll(".it button").forEach(b=>b.onclick=()=>{{const o=b.parentNode.classList.toggle("open");b.setAttribute("aria-expanded",o)}});document.querySelector(".broken button")?.click()</script>''')
