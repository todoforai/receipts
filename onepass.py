#!/usr/bin/env python3
"""onepass: load a whole codebase (+docs, sites) into ONE SubQ Savant request and get grounded findings."""
import argparse, json, os, re, subprocess, sys, urllib.request, pathlib, time

API = "https://api.subq.ai/v1/chat/completions"
MODEL = "subq-savant-1.4"
SKIP = re.compile(r"(^|/)(node_modules|dist|build|\.git|vendor|coverage|__snapshots__|fixtures|recordings|examples|\.changeset|i18n|locales|__fixtures__)/|\.(lock|min\.js|map|png|jpe?g|gif|webp|ico|svg|woff2?|ttf|pdf|zip|gz|mp4|wasm|bin)$|(package-lock|pnpm-lock|yarn)\.")
CHARS_PER_TOKEN = 3.3

PROMPTS = {
 "bugs": """You see the ENTIRE repository below in one context. Find real, high-confidence bugs that only show up when you follow code ACROSS files:
a caller violating a callee's contract, config keys read under a different name than written, error paths that leak/swallow state, races between modules,
dead feature flags, type/units mismatches across boundaries. Ignore style, naming, missing tests, and anything speculative.""",
 "promises": """You see a company's ENTIRE official history below (every annual report and quarterly shareholder letter, oldest to newest).
Extract every concrete, checkable forward-looking PROMISE (product launch, date, volume, price, capability, cost target) and settle it using LATER documents.
Verdict: "kept" (later doc confirms it happened roughly on time), "late" (happened, clearly later than promised), "broken" (deadline passed, didn't happen or quietly dropped/reworded),
"pending" (deadline not yet passed). Prefer promises that were repeated or moved over many years. Be fair: credit kept promises as carefully as broken ones.
Coverage matters more than brevity: walk EVERY document in date order and list ALL concrete dated or quantified targets, especially
autonomy/self-driving/robotaxi, new vehicle programs, new factories and cell/battery programs, cost and price targets, volume and capacity targets.
A promise only counts as "kept" if a later document confirms it happened as promised (same scope, roughly same date); a reduced-scope or pilot version is "late" or "broken", say which and why.
For each multi-year saga (a target that was re-promised several times), output ONE item with promised_on = the FIRST promise and include every re-promise as evidence.""",
 "drift": """You see a whole company at once below: its code, its docs, its website/marketing and pricing. Find DRIFT: places where the sources contradict each other.
Promises in marketing/docs the code doesn't implement, documented flags/params/limits that differ from the code, prices or limits that disagree between pages,
half-shipped features (UI exists, backend missing or vice versa). Every finding must cite at least two sources that disagree.""",
}
FORMATS = {"promises": """Return ONLY a JSON array (max {n} items, most notable first). Each item:
{{"title": short headline, "topic": str, "promised_on": "YYYY-MM-DD", "due": str, "verdict": "kept"|"late"|"broken"|"pending",
  "explanation": one or two sentences on what happened,
  "evidence": [{{"file": exact path from a FILE header, "line": int, "quote": exact verbatim snippet (one line, copied character-for-character)}}]}}
evidence[0] is the promise itself; the rest are the LATER documents that settle it (none if pending).
Every quote MUST be copied verbatim from the cited file; findings with invented quotes are discarded."""}
FORMAT = """Return ONLY a JSON array (max {n} items, best first). Each item:
{{"title": str, "severity": "high"|"medium"|"low", "explanation": str,
  "evidence": [{{"file": exact path from a FILE header, "line": int, "quote": exact verbatim snippet (one line, copied character-for-character)}}],
  "fix": str}}
Every quote MUST be copied verbatim from the cited file; findings with invented quotes are discarded."""

def collect(roots, max_tokens, skip=None):
    files = []
    for root in roots:
        if root.startswith("http"):
            txt = subprocess.run(["curl", "-sL", "-m", "30", f"https://r.jina.ai/{root}"], capture_output=True, text=True).stdout
            files.append((root, txt)); continue
        r = pathlib.Path(root)
        names = subprocess.run(["git", "-C", root, "ls-files"], capture_output=True, text=True).stdout.split() if (r / ".git").exists() else \
                [str(p.relative_to(r)) for p in r.rglob("*") if p.is_file()]
        for n in sorted(names):
            p = r / n
            if SKIP.search(n) or (skip and re.search(skip, n)) or not p.is_file() or p.stat().st_size > 2_000_000: continue
            try: files.append((f"{r.name}/{n}", p.read_text()))
            except (UnicodeDecodeError, OSError): pass
    budget, out, used = max_tokens * CHARS_PER_TOKEN, [], 0
    dated = all(re.match(r"\d{4}-\d{2}-\d{2}_", n.split("/")[-1]) for n, _ in files)
    # filings: keep the NEWEST that fit (promises need their outcome), packed oldest->newest; code: source first, tests last
    files.sort(key=lambda f: f[0].split("/")[-1], reverse=True) if dated else files.sort(key=lambda f: (bool(re.search(r"(test|spec|e2e)", f[0])), f[0]))
    for name, txt in files:
        size = len(txt) + 6 * txt.count("\n") + len(name) + 30  # line-number prefixes + header
        if used + size > budget: print(f"budget hit, skipped {name}", file=sys.stderr); continue
        out.append((name, txt)); used += size
    return sorted(out, key=lambda f: f[0].split("/")[-1]) if dated else out

def pack(files):
    return "\n".join(f"===== FILE: {n} =====\n" + "\n".join(f"{i}| {l}" for i, l in enumerate(t.splitlines(), 1)) for n, t in files)

def call(system, user, effort, max_out=200_000):
    """Streamed (SSE) so long prefill/reasoning doesn't hit idle timeouts on the proxy."""
    body = json.dumps({"model": MODEL, "reasoning_effort": effort, "max_tokens": max_out, "stream": True,
                       "stream_options": {"include_usage": True},
                       "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}]}).encode()
    req = urllib.request.Request(API, body, {"Authorization": f"Bearer {os.environ['SUBQ_API_KEY']}", "Content-Type": "application/json"})
    content, usage, n, finish = [], None, 0, None
    with urllib.request.urlopen(req, timeout=900) as r:
        for line in r:
            line = line.decode().strip()
            if not line.startswith("data:") or line == "data: [DONE]": continue
            ch = json.loads(line[5:])
            usage = ch.get("usage") or usage
            for c in ch.get("choices", []):
                content.append((c.get("delta") or {}).get("content") or "")
                finish = c.get("finish_reason") or finish
            n += 1
            if n % 500 == 0: print(f"  ...{n} chunks", file=sys.stderr, flush=True)
    if not finish: print("STREAM CUT before finish (server caps responses at ~30 min): lower --effort or shrink the context", file=sys.stderr)
    return {"choices": [{"message": {"content": "".join(content)}, "finish_reason": finish}], "usage": usage}

def parse(content):
    m = re.search(r"\[.*\]", content or "", re.S)
    return json.loads(m.group(0)) if m else []

NORM = lambda s: re.sub(r"\s+", " ", s.translate(str.maketrans("’‘“”\xa0", "''\"\" "))).strip().lower()

def ground(findings, files):
    """Keep only findings whose every quote exists verbatim (whitespace/quote-style normalized) in the sources.
    If the model cited the wrong file but the quote exists elsewhere, re-point it to the real file."""
    src = {n: NORM(t) for n, t in files}
    for f in findings:
        for e in f.get("evidence", []):
            q = NORM(e.get("quote", ""))
            if q and q not in src.get(e.get("file"), ""):
                e["file"] = next((n for n, t in src.items() if q in t), None)
        f["verified"] = bool(f.get("evidence")) and all(NORM(e.get("quote", "")) and e["file"] for e in f["evidence"])
    return findings

def main():
    a = argparse.ArgumentParser()
    a.add_argument("sources", nargs="+", help="repo dirs and/or URLs")
    a.add_argument("--mode", choices=PROMPTS, default="bugs")
    a.add_argument("--max-tokens", type=int, default=3_800_000)
    a.add_argument("--n", type=int, default=25)
    a.add_argument("--effort", default="high", choices=["low", "high", "max"])
    a.add_argument("--out", default="findings.json")
    a.add_argument("--max-out", type=int, default=200_000)
    a.add_argument("--reground", action="store_true", help="re-verify an existing --out file")
    a.add_argument("--skip", help="regex of paths to leave out, e.g. tests")
    a.add_argument("--dry", action="store_true", help="pack only, print size")
    o = a.parse_args()
    files = collect(o.sources, o.max_tokens, o.skip)
    ctx = pack(files)
    print(f"{len(files)} files, ~{len(ctx)/CHARS_PER_TOKEN/1e6:.2f}M tokens in ONE request", file=sys.stderr)
    if o.dry: return
    if o.reground:
        d = json.load(open(o.out)); d["findings"] = ground(d["findings"], files); json.dump(d, open(o.out, "w"), indent=2)
        print(sum(f["verified"] for f in d["findings"]), "/", len(d["findings"]), "verified", file=sys.stderr); return
    t = time.time()
    r = call(PROMPTS[o.mode] + "\n\n" + FORMATS.get(o.mode, FORMAT).format(n=o.n), ctx, o.effort, o.max_out)
    if not r["choices"][0]["message"]["content"] and r["choices"][0]["finish_reason"] == "length": print("EMPTY ANSWER: reasoning used the whole budget, raise --max-out or lower --effort", file=sys.stderr)
    findings = ground(parse(r["choices"][0]["message"]["content"]), files)
    json.dump({"usage": r.get("usage"), "seconds": round(time.time() - t), "findings": findings}, open(o.out, "w"), indent=2)
    ok = [f for f in findings if f["verified"]]
    print(f"{len(ok)}/{len(findings)} findings verified, usage={r.get('usage')}, {time.time()-t:.0f}s", file=sys.stderr)
    for f in ok: print(f"[{f.get('severity') or f.get('verdict')}] {f['title']}\n  " + "\n  ".join(f"{e['file']}:{e['line']}" for e in f["evidence"]))

if __name__ == "__main__": main()
