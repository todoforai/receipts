#!/bin/sh
# Bug hunt: one Savant request per repo, source only (tests/docs skipped).
cd "$(dirname "$0")"
T='(^|/)(test|tests|__tests__|e2e|specs?|docs?|bench)/|\.(test|spec|bench)\.|\.mdx?$'
A=data/ai/packages; O=data/opencode/packages
./onepass.py $A/ai $A/provider $A/provider-utils $A/openai $A/anthropic $A/google $A/openai-compatible $A/gateway $A/mcp $A/react \
  --mode bugs --n 20 --effort low --skip "$T" --out bugs-ai.json > log-bugs-ai.txt 2>&1 &
./onepass.py $O/core $O/server $O/cli $O/protocol $O/sdk $O/util \
  --mode bugs --n 20 --effort low --skip "$T" --out bugs-opencode.json > log-bugs-opencode.txt 2>&1 &
wait; echo BUGSDONE > bugs.done
