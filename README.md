# Football score simulator

Pick a match and the page plays it 20,000 times (a Monte Carlo simulation) to give a predicted score, win/draw/loss chances and the odds of each scoreline.

- **Leagues:** Bundesliga, Premier League, La Liga, Serie A, Ligue 1, Eredivisie, Primeira Liga
- **Results included up to:** 20 September 2026
- **Accuracy on 1,641 matches it had not seen:** 51% correct results, 11% exact scores (always picking the home team gets 42%)
- **Not automatic:** injuries. Use the missing-player sliders; the size of their effect is an assumption.

## Files

- `index.html` is the whole website.
- `scripts/build.sh` downloads newer results and rebuilds it. After a rebuild, update the dates written in `scripts/page.html` and in `export.py`.

Data: [openfootball](https://github.com/openfootball/football.json) (public domain). Predictions are chances, not certainties.
