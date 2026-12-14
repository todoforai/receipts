# Receipts

**Company targets checked against later SEC filings.**
Live: **https://receipts.todofor.ai** · `#BuiltWithSavant`

We gave [SubQ Savant](https://subq.ai) 10-Ks and quarterly releases from Tesla, Nvidia, Meta, Boeing, Intel and Rivian (14M tokens in total) with one job: find every dated, checkable promise and settle it from the company's own later filings.

Result: **35 of 74 settled promises were not kept on time.** For example, Tesla 2020: *"comfortably exceed 500,000"*, then 499,647 delivered (final 10-K, up from 499,550 initially reported).

## How it uses Savant's long context

**One company, one request.** A company's selected filings (0.8M–3.2M tokens) goes into a **single** `subq-savant-1.4` call. No chunking, no RAG, no agent loop.

That is the point. Settling a promise means connecting two documents that can be years apart and share no keywords:

> 2014 10-K: *"first airplane delivery, targeted for 2020"* → 2022 letter: *"now expected in 2025"* → 2025 letter: *"now anticipates first delivery in 2027 … pre-tax earnings charge of $4.9 billion."*

A retriever has to guess what to look for before it has read anything. Promises get quietly dropped, re-dated or reworded ("in line with guidance"), and the follow-up rarely repeats the original wording. Savant reads everything at once, so a 2016 target and the 2021 letter that stops mentioning it are in the same context.

| ticker | input tokens | one request | settled | not on time |
|---|---|---|---|---|
| TSLA | 2.60M | 19 min | 18 | 11 |
| NVDA | 2.35M | 13 min | 11 | 7 |
| META | 1.68M | 12 min | 10 | 2 |
| BA   | 3.23M | 9 min | 8 | 6 |
| INTC | 3.16M | 16 min | 10 | 2 |
| RIVN | 0.78M | 10 min | 17 | 7 |

## No invented quotes

Each verdict comes with verbatim quotes and a filing date. `onepass.py` checks **every quote word for word** against the source files (normalizing only whitespace and curly quotes) and drops any finding whose quote does not exist. If a quote turns up in a different filing than the one cited, the citation is re-pointed to the real one. The site shows only verified findings.

The machine verdicts (KEPT / LATE / BROKEN / PENDING) were spot-checked by hand against the companies' reported numbers. All BROKEN items are listed with their evidence on the site.

## Run it

```sh
export SUBQ_API_KEY=...                     # https://console.subq.ai
./fetch_edgar.py TSLA data/tsla             # 10-Ks + 8-K item 2.02 shareholder letters from EDGAR
./onepass.py data/tsla --mode promises --n 40 --effort high --out runs-tsla.json
./onepass.py data/tsla --mode promises --out runs-tsla.json --reground   # re-verify quotes only, no API call
python3 build_site.py                       # -> site/
cd tools && npm i && npx playwright install chromium-headless-shell && cd .. && node tools/og.mjs site   # share images
```

`./queue.sh tsla nvda meta` runs several tickers in sequence, to stay under the 5M input-tokens/min limit.

Notes from building it:
- Requests of 2–3M tokens take 7–20 minutes. Use **SSE streaming**, otherwise the idle connection gets dropped.
- `max_tokens` includes reasoning. With `--effort max` and a 64K budget the reasoning used it all and the answer came back empty, so `--max-out` defaults to 200K.
- If a history is larger than the budget, the **newest** filings are kept, because outcomes live in the later documents.

`onepass.py` is generic: `--mode bugs` (codebase bug hunt) and `--mode drift` (docs vs. code) use the same single-request engine and the same grounding.

## Files

- `onepass.py`: pack sources, one streaming Savant call, ground quotes
- `fetch_edgar.py`: SEC EDGAR downloader
- `build_site.py`, `site.css`: static site (no backend, any web server)
- `tools/og.mjs`: per-promise share images
- `runs-*.json`: Savant findings with editorial corrections, including Tesla’s final 2020 delivery figure

Verdicts are machine-generated from public SEC filings and are not investment advice.

Built by [TODOforAI](https://todofor.ai) for the SubQ Contextmaxxing Competition.
