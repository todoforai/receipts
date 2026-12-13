#!/usr/bin/env python3
"""Lay printer/stamp sounds on the silent render. Times mirror the timeline in print.html."""
import subprocess, sys
rows, t = [], 2.0
for i in range(10):
    rows.append(t); t += 1.5 + (4.6 if i == 7 else 0)
tot = t + 0.2
ev = [("feed.mp3", 0.2, 0.7, 1.5)]
for r in rows: ev += [("print.mp3", r, 0.55, 0.6), ("stamp.mp3", r + 0.95, 1.0, 0.7)]
ev += [("boom.mp3", rows[7] + 1.3 + 1.4, 0.9, 1.5), ("print.mp3", tot, 0.55, 0.8),
       ("stamp.mp3", tot + 0.6, 1.0, 0.7), ("boom.mp3", tot + 0.6, 0.6, 1.5), ("boom.mp3", tot + 2.6, 0.5, 1.5)]
args, fl = ["ffmpeg", "-y", "-loglevel", "error", "-i", "receipts-silent.mp4"], []
for k, (f, at, vol, dur) in enumerate(ev, 1):
    args += ["-i", f]
    fl.append(f"[{k}:a]atrim=0:{dur},afade=t=out:st={dur-0.12}:d=0.12,volume={vol},adelay={int(at*1000)}:all=1[a{k}]")
fl.append("".join(f"[a{k}]" for k in range(1, len(ev) + 1)) + f"amix=inputs={len(ev)}:normalize=0,volume=3.5,alimiter=limit=0.9,apad[a]")
subprocess.run(args + ["-filter_complex", ";".join(fl), "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", sys.argv[1] if len(sys.argv) > 1 else "receipts.mp4"], check=True)
