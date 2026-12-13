// Frame-exact render of video/print.html: seek(t) per frame -> PNG -> ffmpeg (H.264, 1080x1080, 30fps).
import { chromium } from "playwright"; import { spawn } from "child_process"; import path from "path";
const [src, out, fps = 30] = [path.resolve(process.argv[2]), process.argv[3], +process.argv[4] || 30];
const b = await chromium.launch(); const p = await b.newPage({ viewport: { width: 1080, height: 1080 } });
await p.goto(`file://${src}`, { waitUntil: "networkidle" }); await p.evaluate(() => document.fonts.ready);
const dur = await p.evaluate(() => DUR), n = Math.round(dur * fps);
const ff = spawn("ffmpeg", ["-y", "-loglevel", "error", "-f", "image2pipe", "-framerate", fps, "-i", "-", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "16", "-preset", "slow", "-movflags", "+faststart", out], { stdio: ["pipe", "inherit", "inherit"] });
for (let i = 0; i < n; i++) { await p.evaluate(t => seek(t), i / fps); ff.stdin.write(await p.screenshot({ type: "png" })); }
ff.stdin.end(); await new Promise(r => ff.on("close", r)); await b.close(); console.log(`${out}: ${n} frames, ${dur.toFixed(1)}s`);
