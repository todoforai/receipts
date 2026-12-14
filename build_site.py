#!/usr/bin/env python3
"""runs-<ticker>.json -> static site in site/: wall, one receipt per company, one share page (+OG image) per promise."""
import json, html, pathlib, collections, sys
SITE = pathlib.Path("site"); BASE = "https://receipts.todofor.ai"
NAMES = {"tsla": "Tesla", "nvda": "Nvidia", "meta": "Meta", "ba": "Boeing", "intc": "Intel", "rivn": "Rivian"}
LABEL = {"kept": "KEPT", "late": "LATE", "broken": "BROKEN", "pending": "PENDING"}
EDGAR = "https://www.sec.gov/cgi-bin/browse-edgar?action=getcompany&type=8-K&dateb=&owner=include&count=40&CIK="
e = lambda s: html.escape(str(s))
CSS = (pathlib.Path(__file__).parent / "site.css").read_text()

def page(title, body, desc, og=None, url=""):
    og = og or f"{BASE}/og.png"
    return f'''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(title)}</title><meta name="description" content="{e(desc)}">
<meta property="og:title" content="{e(title)}"><meta property="og:description" content="{e(desc)}"><meta property="og:image" content="{og}">
<meta property="og:url" content="{BASE}{url}"><meta name="twitter:card" content="summary_large_image"><meta name="twitter:image" content="{og}">
<link rel="icon" href="data:image/svg+xml,<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 100 100'><text y='.9em' font-size='90'>🧾</text></svg>">
<link rel="preconnect" href="https://fonts.googleapis.com"><link href="https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;600&family=Anton&display=swap" rel="stylesheet">
<style>{CSS}</style><body>{body}</body></html>'''

def stats(items):
    c = collections.Counter(x["verdict"] for x in items)
    settled = len(items) - c["pending"]
    return c, settled, c["broken"] + c["late"]

def quote(q): return f'<blockquote><cite>{e(q["file"].split("/")[-1][:10])}</cite>“{e(q["quote"].lstrip("*†‡ ")[:320])}”</blockquote>'

def row(t, i, x):
    return f'''<li class="it {x["verdict"]}" id="p{i}" style="--d:{i*70}ms"><button aria-expanded="false">
<span class="dt">{e(x["promised_on"])}</span><span class="nm">{e(x["title"])}</span><span class="vd">{LABEL[x["verdict"]]}</span></button>
<div class="ex"><p>{e(x["explanation"])}</p>{"".join(quote(q) for q in x["evidence"])}
<a class="share" href="/{t}/{i}/">Share this receipt</a><span class="stamp">{LABEL[x["verdict"]]}</span></div></li>'''

def receipt(t, items, usage, cls="r"):
    c, settled, missed = stats(items)
    yrs = f'{items[0]["promised_on"][:4]}–{items[-1]["promised_on"][:4]}'
    return f'''<article class="{cls}"><h1>RECEIPTS</h1><p class="sub">{e(NAMES[t])} ({t.upper()}), promises from its own SEC filings, made {yrs}</p><hr>
<ol>{"".join(row(t, i, x) for i, x in enumerate(items))}</ol><hr>
<dl class="tot"><dt>Kept</dt><dd>{c["kept"]}</dd><dt>Late</dt><dd>{c["late"]}</dd><dt>Broken</dt><dd>{c["broken"]}</dd><dt>Pending</dt><dd>{c["pending"]}</dd></dl><hr>
<p class="big">{missed} of {settled} not on time</p>
<p class="foot">Read in one request by SubQ Savant, {usage/1e6:.1f}M tokens.<br>Every quote checked word for word against the filings.</p></article>'''

def single(t, x):
    return f'''<article class="r one {x["verdict"]}"><p class="co">{e(NAMES[t])} · {t.upper()}</p><hr>
<p class="pd">Promised {e(x["promised_on"])}</p><h2>{e(x["title"])}</h2>{quote(x["evidence"][0])}
<p class="ex1">{e(x["explanation"])}</p>{"".join(quote(q) for q in x["evidence"][1:])}<hr>
<p class="foot">receipts.todofor.ai/{t}</p><span class="stamp">{LABEL[x["verdict"]]}</span></article>'''

SCRIPT = '<script>document.querySelectorAll(".it button").forEach(b=>b.onclick=()=>{const o=b.parentNode.classList.toggle("open");b.setAttribute("aria-expanded",o)});const h=location.hash&&document.querySelector(location.hash+" button");(h||document.querySelector(".broken button"))?.click()</script>'
NAV = '<header class="top"><a href="/">🧾 Receipts</a><a href="https://github.com/todoforai/receipts">Source</a></header>'
FOOT = '<footer class="credit">Built with <a href="https://subq.ai">SubQ Savant</a> for #BuiltWithSavant by <a href="https://todofor.ai">TODOforAI</a>. Verdicts are machine-generated from public SEC filings; every quote is copied word for word from the company’s own filings.</footer>'

def main():
    data = {}
    for t in NAMES:
        p = pathlib.Path(f"runs-{t}.json")
        if not p.exists(): continue
        d = json.load(open(p))
        items = sorted([x for x in d["findings"] if x.get("verified")], key=lambda x: x["promised_on"])
        if items: data[t] = (items, (d.get("usage") or {}).get("prompt_tokens", 0))
    play = SITE / "play"
    play.mkdir(parents=True, exist_ok=True)
    for name, source in [("index.html", "your-call.html"), ("card.png", "card.png")]:
        (play / name).write_bytes((pathlib.Path("video") / source).read_bytes())
    og_jobs = []
    for t, (items, usage) in data.items():
        c, settled, missed = stats(items)
        out = SITE / t; out.mkdir(parents=True, exist_ok=True)
        (out / "index.html").write_text(page(f"Receipts: {NAMES[t]} missed {missed} of {settled} promises",
            NAV + '<div class="slot"></div><main class="desk">' + receipt(t, items, usage) + "</main>" + FOOT + SCRIPT,
            f"Selected targets {NAMES[t]} set in its SEC filings, checked against what happened next.", f"{BASE}/{t}/og.png", f"/{t}/"))
        og_jobs.append((f"{t}/og-src.html", f"{t}/og.png"))
        (out / "og-src.html").write_text(page("og", f'<main class="og"><div class="ogl"><h1>RECEIPTS</h1><p>{e(NAMES[t])}</p></div><div class="ogr"><b>{missed}/{settled}</b><span>promises not on time</span></div></main>', ""))
        for i, x in enumerate(items):
            o = out / str(i); o.mkdir(exist_ok=True)
            desc = f'{NAMES[t]} promised on {x["promised_on"]}: {x["title"]}. Verdict: {LABEL[x["verdict"]]}.'
            (o / "index.html").write_text(page(f'{NAMES[t]}: {x["title"]} ({LABEL[x["verdict"]]})',
                NAV + f'<main class="desk solo">{single(t, x)}<a class="back" href="/{t}/#p{i}">All {len(items)} {NAMES[t]} promises</a></main>' + FOOT,
                desc, f"{BASE}/{t}/{i}/og.png", f"/{t}/{i}/"))
            (o / "og-src.html").write_text(page("og", f'<main class="ogone">{single(t, x)}</main>', ""))
            og_jobs.append((f"{t}/{i}/og-src.html", f"{t}/{i}/og.png"))
    cards = "".join(f'''<a class="mini {('hot' if stats(v[0])[2]*2 > stats(v[0])[1] else '')}" href="/{t}/" style="--d:{k*160}ms"><span class="mt">{t.upper()}</span><span class="mn">{e(NAMES[t])}</span>
<span class="ms">{stats(v[0])[2]}<small>/{stats(v[0])[1]}</small></span><span class="ml">not on time</span></a>''' for k, (t, v) in enumerate(data.items()))
    total_tok = sum(u for _, u in data.values()); total = sum(stats(v[0])[1] for v in data.values()); miss = sum(stats(v[0])[2] for v in data.values())
    (SITE / "index.html").write_text(page("Receipts: what companies promised vs. what happened",
        NAV + f'''<div class="slot"></div><main class="home"><section class="hero"><h1>RECEIPTS</h1>
<div>Tesla · 2020 vehicle deliveries</div>
<div class="example broken"><small>JAN 2020 · TARGET</small><p>“For full year 2020, vehicle deliveries should comfortably exceed 500,000 units.”</p>
<small>FEB 2021 · FINAL COUNT IN THE 10-K</small><div class="result"><strong>499,647</strong><span class="stamp">MISSED</span></div></div>
<a href="/tsla/12/">Read the Tesla excerpts →</a></section>
<div class="summary"><h2>{miss} of {total} settled targets were late or missed.</h2>Explore the receipts by company ↓</div>
<section class="wall">{cards}</section>
<section class="how"><h2>How it works</h2><p>SubQ Savant read {total_tok/1e6:.0f} million tokens of annual reports and earnings releases in {len(data)} requests, one per company. That puts the original target, revisions and final result in the same context.</p><p>We check each quoted passage against the filings. The verdicts are AI interpretations, not a complete list or a ranking. Pending targets don’t count toward the totals.</p>
<pre>
git clone https://github.com/todoforai/receipts && cd receipts
./fetch_edgar.py AAPL data/AAPL && ./onepass.py data/AAPL --mode promises</pre></section></main>''' + FOOT,
        f"{miss} of {total} corporate promises not kept on time. Every quote from the companies' own SEC filings."))
    og_jobs.append(("og-src-home.html", "og.png"))
    (SITE / "og-src-home.html").write_text(page("og", f'<main class="og"><div class="ogl"><h1>RECEIPTS</h1><p>{len(data)} companies, one request each</p></div><div class="ogr"><b>{miss}/{total}</b><span>not on time</span></div></main>', ""))
    json.dump(og_jobs, open(SITE / "og-jobs.json", "w"))
    print(f"{len(data)} companies, {sum(len(v[0]) for v in data.values())} promise pages, {len(og_jobs)} OG images", file=sys.stderr)

if __name__ == "__main__": main()
