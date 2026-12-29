# Football score simulator

Pick a match and the page plays it 20,000 times (a Monte Carlo simulation) to give a predicted score, win/draw/loss chances and the odds of each scoreline.

**Website:** https://kinankaryadi.github.io/football-score-simulator/

- **Men's Europe:** Bundesliga, Premier League, La Liga, Serie A, Ligue 1, Eredivisie, Primeira Liga
- **Women's:** Women's Super League, Liga F, Frauen-Bundesliga
- **ASEAN:** Super League Indonesia, Thai League 1, Malaysia Super League, V.League 1
- **Updates itself twice a day**, with no accounts or keys. Injury news covers the Premier League only.
- **Accuracy:** 52% correct results and 11% exact scores on 2,309 men's European matches it had not seen (always picking the home team gets 43%). In a separate test on 713 women's and ASEAN matches, 56% correct results (home team: 46%). In Indonesia it did no better than picking the home team. Injury news was not part of either test.
- **Assumption:** the injury effect (about 3% per player above or below the league average) is a judgement, not measured.

## How it runs

`.github/workflows/update.yml` runs `scripts/update.py`, which rebuilds `index.html`. `scripts/backtest.py` repeats the accuracy tests.

## Data

- [openfootball](https://github.com/openfootball/football.json) and [football-datasets](https://github.com/datasets/football-datasets): public domain
- [Wikipedia](https://en.wikipedia.org/) season articles: CC BY-SA 4.0, as is the copy of those results in `scripts/state.json`
- [open-matchday](https://github.com/oladeeayo/open-matchday): Indonesian and Thai fixtures, non-commercial use
- [FPL-Core-Insights](https://github.com/olbauday/FPL-Core-Insights): Premier League injuries and suspensions

For personal, non-commercial use. Predictions are chances, not certainties.
