"""TEST-ONLY synthetic ball-by-ball generator.

It exists solely so the unit tests can exercise the training pipeline and API without the
real Kaggle CSV. It is written to a pytest temp directory, never to data/ipl_data.csv, and its
output must never be used for the real application or for reported metrics."""
from __future__ import annotations

import numpy as np
import pandas as pd

from ml.preprocessing import TEAMS


def make_synthetic_ipl(n_matches: int = 120, seed: int = 0) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    rows = []
    for mid in range(1, n_matches + 1):
        bat, bowl = rng.choice(TEAMS, 2, replace=False)
        total = int(rng.normal(160, 25)); total = max(total, 70)
        runs_hist, wk_hist, runs, wk = [0] * 6, [0] * 6, 0, 0
        n_balls = 120
        cum_runs = np.sort(rng.integers(0, total + 1, n_balls)); cum_runs[-1] = total
        for i in range(n_balls):
            runs = int(cum_runs[i]); wk = min(10, wk + int(rng.random() < 0.05))
            runs_hist.append(runs); wk_hist.append(wk)
            over, ball = divmod(i, 6)
            rows.append({"mid": mid, "date": "2000-01-01", "venue": "Test", "batting_team": bat, "bowling_team": bowl,
                         "batsman": "x", "bowler": "y", "runs": runs, "wickets": wk, "overs": round(over + (ball + 1) / 10, 1),
                         "runs_last_5": runs - runs_hist[max(0, len(runs_hist) - 31)],
                         "wickets_last_5": wk - wk_hist[max(0, len(wk_hist) - 31)], "striker": 0, "non-striker": 0, "total": total})
    return pd.DataFrame(rows)
