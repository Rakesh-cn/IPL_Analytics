# Data folder

| File | Status | Description |
|------|--------|-------------|
| `players.csv` | **Included** | Parsed from `Players.pdf` by `python scripts/parse_players_pdf.py` (566 players). Missing values are left empty. |
| `Players.pdf` | **Included** | Your original player PDF. |
| `ipl_data.csv` | **NOT included - you must add it** | The IPL ball-by-ball dataset (seasons 2008-2017, ~76,014 rows) used by the notebook (Kaggle: *IPL Dataset Season 2008 to 2017*). It was not part of the uploaded files and has deliberately **not** been fabricated. |

## Required columns of `ipl_data.csv`
`mid, date, venue, batting_team, bowling_team, batsman, bowler, runs, wickets, overs, runs_last_5, wickets_last_5, striker, non-striker, total`

(Only `batting_team, bowling_team, runs, wickets, overs, runs_last_5, wickets_last_5, total` are mandatory; `mid` is strongly recommended because it allows a leak-free split by match.)

Save the file as `data/ipl_data.csv` (the notebook called it `ipl_colab.csv`), then run `python -m ml.train_model`.
`ipl_app.db` (SQLite) is created automatically on first backend start.
