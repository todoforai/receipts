// Renders every site/**/og-src.html to og.png (1200x630) in one browser.
import { chromium } from "playwright";
import fs from "fs"; import path from "path";
const site = path.resolve(process.argv[2] || "site");
const jobs = JSON.parse(fs.readFileSync(`${site}/og-jobs.json`));
const b = await chromium.launch(); const p = await b.newPage({ viewport: { width: 1200, height: 630 } });
for (const [src, out] of jobs) {
  await p.goto(`file://${site}/${src}`, { waitUntil: "networkidle" });
  await p.screenshot({ path: `${site}/${out}` }); fs.unlinkSync(`${site}/${src}`);
}
await b.close(); fs.unlinkSync(`${site}/og-jobs.json`); console.log(`${jobs.length} og images`);
