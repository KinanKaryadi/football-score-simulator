# Football score simulator

Pick a match and the page plays it 20,000 times (a Monte Carlo simulation) to give a predicted score, win/draw/loss chances and the odds of each scoreline.

**Website:** https://kinankaryadi.github.io/football-score-simulator/

- **Leagues:** Bundesliga, Premier League, La Liga, Serie A, Ligue 1, Eredivisie, Primeira Liga
- **Updates itself twice a day:** new results, plus injuries and suspensions for matches today and tomorrow (no injury feed for Primeira Liga)
- **Accuracy on 1,641 matches it had not seen:** 51% correct results, 11% exact scores (always picking the home team gets 42%). This was measured without injury news.
- **Assumption:** the size of the injury effect (about 3% per player above or below the usual number missing) is a judgement, not measured.

## How it runs

- `.github/workflows/update.yml` runs `scripts/update.py`, which rebuilds `index.html`.
- It needs one repository secret, `API_FOOTBALL_KEY`, from a free API-Football account. Never put the key in a file here.
- `scripts/backtest.py` repeats the accuracy test.

Data: [openfootball](https://github.com/openfootball/football.json) (public domain) and [API-Football](https://www.api-football.com/). Predictions are chances, not certainties.
