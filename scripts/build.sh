#!/bin/sh
# Downloads the latest free results, tests the model, and rebuilds ../index.html
# Needs: python3 with numpy and scipy
set -e
cd "$(dirname "$0")"
mkdir -p data
for s in 2024-25 2025-26 2026-27; do for l in de en es it fr nl pt; do
  curl -sf -o "data/${s}_$l.1.json" "https://raw.githubusercontent.com/openfootball/football.json/master/$s/$l.1.json"
done; done
python3 backtest.py
python3 export.py
python3 - <<'P'
s=open('page.html').read(); d=open('data.json').read().replace('</','<\\/')
open('../index.html','w').write(s.replace('/*DATA*/',d))
P
