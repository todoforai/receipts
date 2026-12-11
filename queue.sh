#!/bin/sh
# Runs tickers one by one (rate limit: 5M input tokens/min), regrounds + renders each.
cd "$(dirname "$0")"
for t in "$@"; do
  ./onepass.py ${DATA:-data}/$t --mode promises --n 40 --effort high --max-out 200000 --out runs-$t.json > log-$t.txt 2>&1
  ./onepass.py ${DATA:-data}/$t --mode promises --out runs-$t.json --reground >> log-$t.txt 2>&1
  echo "$t done: $(tail -1 log-$t.txt)" >> queue.log
done
echo ALLDONE >> queue.log
