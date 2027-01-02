# Football score simulator

Pick a match and the page plays it 20,000 times (a Monte Carlo simulation) to give a predicted score, win/draw/loss chances and how confident the pick is.

**Website:** https://kinankaryadi.github.io/football-score-simulator/

- **Leagues:** Bundesliga, Premier League, La Liga
- **Updates itself every two hours**, with no accounts or keys. Each update locks the predictions for the next three days; they are not changed after kick-off.

## Accuracy

Tested on 2,131 matches from 2024/25 and 2025/26, after fixing the recipe on earlier seasons:

| Confidence | Share of matches | Right result |
|---|---|---|
| Very strong (70% or more) | 13% | 80% |
| All strong picks (60% or more) | 27% | 71% |
| Every match | 100% | 53% |
| Safer call: the favourite wins or draws | 100% | 78% |

Exact score: 11%. On every match, bookmakers' odds alone got 53%, the statistics model alone 52%, and always picking the home team 43%.

In January 2027 eight other designs were compared on 2019/20 to 2023/24 (logistic models on result, handicap and goal-total odds, boosted trees, a forest, and their average). None was more accurate than the current blend. Calling a draw whenever its chance passed a threshold made results worse at every threshold.

## Practice staking

`scripts/money.py` tests three staking rules at average bookmaker prices from 2019/20 to 2025/26, starting from 100. All of them lost: one unit on every strong pick ended at 78, quarter-Kelly sizing on the blended model at 90, and quarter-Kelly on the statistics model alone at 1. The stake sizer on the page is for practice money only.

## How it works

1. A Poisson regression on goals, shots, shots on target, corners, club strength (Elo), form, rest days, home record and past meetings, learned from about 15,000 matches since 2012.
2. When bookmakers' odds are out, their margin is removed and the result is blended: 80% odds, 20% the model above. Before that, the model is used alone.
3. Injury news covers the Premier League. It only changes a prediction when there are no odds yet, and the size of that effect (about 3% per player) is a judgement, not measured.

`.github/workflows/update.yml` runs `scripts/update.py`, which rebuilds `index.html`. `scripts/backtest.json` holds the accuracy results.

## Data

- [openfootball](https://github.com/openfootball/football.json) and [football-datasets](https://github.com/datasets/football-datasets): public domain
- [open-matchday](https://github.com/oladeeayo/open-matchday): latest results and odds, non-commercial use
- [Club Football Match Data](https://github.com/xgabora/Club-Football-Match-Data-2000-2025): past odds for testing, MIT
- [Wikipedia](https://en.wikipedia.org/) season articles: CC BY-SA 4.0, as is the copy of those results in `scripts/state.json`
- [FPL-Core-Insights](https://github.com/olbauday/FPL-Core-Insights): Premier League injuries and suspensions

For personal, non-commercial use. Predictions are chances, not certainties.
