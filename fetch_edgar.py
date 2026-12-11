#!/usr/bin/env python3
"""Download every earnings letter (8-K item 2.02, exhibit 99) and 10-K of a company from SEC EDGAR as plain text."""
import json, re, sys, time, html, pathlib, urllib.request
UA = {"User-Agent": "contextmax research marcellhavlik@todofor.ai"}
get = lambda u: (time.sleep(0.15), urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=60).read())[1]

def text(raw):
    s = raw.decode("utf8", "ignore")
    s = re.sub(r"(?is)<(script|style).*?</\1>", " ", s)
    s = re.sub(r"(?i)<br\s*/?>|</(p|div|tr|li|h\d)>", "\n", s)
    s = html.unescape(re.sub(r"<[^>]+>", " ", s))
    return "\n".join(l for l in (re.sub(r"[ \t\xa0]+", " ", l).strip() for l in s.splitlines()) if l)

def filings(cik):
    sub = json.loads(get(f"https://data.sec.gov/submissions/CIK{cik:010d}.json"))
    pages = [sub["filings"]["recent"]] + [json.loads(get(f"https://data.sec.gov/submissions/{f['name']}")) for f in sub["filings"]["files"]]
    for p in pages:
        yield from zip(p["form"], p["filingDate"], p["accessionNumber"], p["primaryDocument"], p["items"])

def main(ticker, out):
    tickers = json.loads(get("https://www.sec.gov/files/company_tickers.json"))
    cik = next(int(v["cik_str"]) for v in tickers.values() if v["ticker"] == ticker.upper())
    out = pathlib.Path(out); out.mkdir(parents=True, exist_ok=True)
    for form, date, acc, doc, items in filings(cik):
        base = f"https://www.sec.gov/Archives/edgar/data/{cik}/{acc.replace('-', '')}"
        try:
            if form == "10-K":
                (out / f"{date}_10-K.txt").write_text(text(get(f"{base}/{doc}")))
            elif form == "8-K" and "2.02" in items:
                idx = json.loads(get(f"{base}/index.json"))["directory"]["item"]
                for d in [i["name"] for i in idx if re.search(r"(ex|exhibit)[-_]?99", i["name"], re.I) and i["name"].endswith((".htm", ".html", ".txt"))]:
                    (out / f"{date}_letter_{d.rsplit('.',1)[0]}.txt").write_text(text(get(f"{base}/{d}")))
            else: continue
            print(date, form, file=sys.stderr)
        except Exception as e: print("skip", date, form, e, file=sys.stderr)

if __name__ == "__main__": main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else f"data/{sys.argv[1]}")
