# AI-Based IPL First-Innings Score Prediction and Player Analytics System

A full-stack MCA major project: a **FastAPI + scikit-learn** backend, a **React + Vite + Tailwind + Recharts** frontend and a **SQLite** database.
It predicts the final first-innings score of an IPL match from the current match situation and provides analytics over an IPL player-profile dataset.

> ## ⚠️ One file you must add
> **The original IPL ball-by-ball CSV used by the notebook is required to train the model.**
> It was not in the uploaded files and has *not* been invented. Put it at `data/ipl_data.csv` (see [`data/README.md`](data/README.md)) and run `python -m ml.train_model`.
> Until then the app runs normally, but **Score Prediction, What-If, Data Analytics and Model Performance show a clear "not available" message** instead of fake numbers. Player features work immediately.

## Problem statement
Predicting the final score of a T20 innings while it is in progress is useful for analysts, broadcasters and fans, but run rate alone ignores wickets, recent momentum and team strength.

## Objectives
1. Build a regression model that predicts the first-innings total from the live match state.
2. Compare six algorithms with proper, leak-free evaluation and deploy Random Forest.
3. Serve predictions through a validated REST API.
4. Provide interactive analytics, what-if analysis and prediction history.
5. Provide a searchable player-profile module from the supplied PDF.

## Existing system
The source notebook trains models in Google Colab (hard-coded `/content/...` paths, Drive mounting, a 40-line if/elif one-hot encoder, no validation, no persistence of preprocessing, no UI, and a random *row-level* split of ball-by-ball data).

## Proposed system
A production-style application. Key improvements over the notebook:

| Notebook | This project |
|---|---|
| Colab + Google Drive, hard-coded paths | Local paths from `.env`, runs on Windows |
| Random row split (rows of the same match in train *and* test → inflated scores) | **Split by match** (`GroupShuffleSplit`) |
| Manual if/elif one-hot encoding in `predict_score` | `ColumnTransformer` + `OneHotEncoder` inside one `Pipeline`, saved with the model |
| Unscaled SVR / MLP / Lasso | Scaling inside the pipeline (fitted on training data only) |
| `seaborn.barplot(x, y)` (deprecated positional args), `data.corr()` on mixed dtypes | Removed / replaced by matplotlib + explicit metrics |
| No validation | Pydantic validation (range, cricket-notation overs, team names, cross-field rules) |
| No API / UI / DB / tests | FastAPI, React UI, SQLite, 33 backend + 8 frontend tests |

## Advantages
Leak-free evaluation · identical train/serve preprocessing · honest uncertainty (empirical error band, *not* a fake probability) · graceful handling of missing files/values · modular code.

## System architecture
```
React (Vite, Tailwind, Recharts) --Axios--> FastAPI --+--> services/prediction_service --> models/ipl_score_model.pkl (Pipeline)
        localhost:5173                  localhost:8000  +--> services/analytics_service --> data/ipl_data.csv, models/metrics.json
                                                        +--> services/player_service, history_service --> SQLite (players, prediction_history)
ml/train_model.py  ->  models/*.pkl, models/metrics.json, models/plots/*.png
scripts/parse_players_pdf.py  ->  data/players.csv  ->  (auto-import on first start)  ->  SQLite
```

## Modules (frontend pages)
Dashboard · Score Prediction · What-If Prediction · Player Analytics · Player Search (+ compare) · Data Analytics · Model Performance · Prediction History · About.

## Technology stack
Python 3.10+, FastAPI, Pydantic v2, SQLAlchemy 2, SQLite, pandas, scikit-learn, joblib, matplotlib, pypdf · Node 18+, React 18, Vite 5, Tailwind CSS 3, Recharts, Axios, React Router.

## Machine-learning methodology
* **Dataset:** IPL ball-by-ball records 2008-2017 (you supply it). **Target:** `total`.
* **Preprocessing (`ml/preprocessing.py`):** drop `mid/date/venue/batsman/bowler/striker/non-striker` as features; keep the 8 consistent franchises (renamed franchises are mapped, e.g. Delhi Capitals → Delhi Daredevils); keep `overs ≥ 5`; coerce numerics; remove invalid/duplicate rows.
* **Features (fixed order):** `batting_team, bowling_team, runs, wickets, overs, runs_last_5, wickets_last_5`. Teams are one-hot encoded with a fixed category list.
* **Feature engineering:** none beyond one-hot encoding (faithful to the notebook). Run rate etc. are derived only for display.
* **Split:** 80/20, grouped by match id, `random_state=42`.
* **Algorithms:** Decision Tree, Linear Regression, Random Forest, Lasso (LassoCV), SVR (RBF, target-scaled; trained on ≤20,000 sampled training rows because SVR is O(n²) - configurable), MLP (logistic activation as in the notebook, scaled, early stopping).
* **Metrics:** R², MAE, MSE, RMSE on the held-out matches (plus train R² to expose over-fitting). All numbers are computed at training time and written to `models/metrics.json` - nothing is hard-coded.
* **Random Forest selection:** Random Forest is always the deployed model (project requirement). If another model has a higher R² in your run, the UI says so openly.
* **Reference only:** the original notebook printed RF test R² ≈ 93.1 %, Decision Tree ≈ 86.1 %, MLP ≈ 84.7 %, Linear ≈ 65.9 %, Lasso ≈ 65.0 %, SVR ≈ 57.5 % - but with a leaky random-row split. Expect your numbers to be somewhat lower (honest) after retraining.
* **Prediction range:** `prediction ± RMSE` measured on held-out matches for the same stage of the innings (5-10, 10-15, 15-20 overs). This is a typical-error band, **not** a probability or confidence level.
* **Players are not model features:** the PDF has no match-level link to the ball-by-ball data, so using it would be invalid.

## Dataset description
* `ipl_data.csv` - ball-by-ball match state rows (you provide).
* `players.csv` - 566 unique players parsed from the PDF: `Player_Name, DOB, Batting_Hand, Bowling_Skill, Country`. 95 players have no DOB/country, 64 no bowling skill, 3 no batting hand - all kept as *missing* (shown as "Unknown"). `Right_hand`/`Right_Hand` → "Right Hand", `Left_hand`/`Left_Hand` → "Left Hand", `NULL` → missing, `Zimbabwea` (PDF typo) → `Zimbabwe`, DOB `24-Feb-91` → `1991-02-24`. Bowling type (Pace/Spin) is derived purely from the skill text.

## Installation (Windows, VS Code terminal)
```bat
cd IPL-Score-Prediction
python -m venv .venv
.venv\Scripts\activate
pip install -r backend\requirements.txt
copy .env.example .env
cd frontend
npm install
copy .env.example .env
cd ..
```
Or simply double-click **`run_project.bat`** (does all of the above, trains if the CSV exists, and starts both servers).

## Train the model
```bat
:: with data\ipl_data.csv in place, from the project root
python -m ml.train_model
python -m ml.evaluate_model        :: optional re-evaluation
```
Outputs: `models/ipl_score_model.pkl` (preprocessing + Random Forest in one Pipeline), `models/preprocessor.pkl`, `models/metrics.json`, `models/plots/*.png`.
Useful flags: `--n-estimators 150 --min-samples-leaf 2 --svr-max-samples 20000 --no-plots`.
(`min_samples_leaf=2` keeps the saved model file reasonably small.) Restart the backend after retraining.

## Start the backend
```bat
.venv\Scripts\activate
uvicorn backend.main:app --reload --port 8000
```
Swagger UI: http://localhost:8000/docs · Health: http://localhost:8000/api/health

## Start the frontend
```bat
cd frontend
npm run dev
```
Open **http://localhost:5173**. (API URL is `VITE_API_URL` in `frontend/.env`, default `http://localhost:8000`.)

## Run tests
```bat
python -m pytest -q              :: backend + ML (33 tests)
cd frontend && npm test          :: frontend validation (8 tests)
```
The backend tests train a tiny model on a *synthetic, test-only* generator (`tests/synth.py`) inside a temp folder, so they never touch your real data or model.

## API documentation
| Method | Endpoint | Description |
|---|---|---|
| POST | `/api/predict` | Predict final score. Body: `batting_team, bowling_team, overs (5-20, cricket notation), runs, wickets (0-10), runs_last_5, wickets_last_5 (0-10)` |
| POST | `/api/predict/compare` | `{scenario_a, scenario_b}` → both predictions + difference (What-If) |
| GET | `/api/teams` | Valid team names |
| GET | `/api/players?search&country&batting_hand&bowling_skill&page&page_size` | Paged, filtered list (`Unknown` selects missing values) |
| GET | `/api/players/search?q=` | Name suggestions |
| GET | `/api/players/filters` | Filter options |
| GET | `/api/players/compare?names=A&names=B` | 2-4 players side by side |
| GET | `/api/players/{player_name}` | Player profile |
| GET | `/api/analytics/overview` | Dataset statistics + 6 charts + model summary |
| GET | `/api/analytics/teams` | Team average / batting / bowling impact |
| GET | `/api/analytics/models` | Model comparison, feature importance, error by stage |
| GET | `/api/analytics/players` | Player distributions |
| POST | `/api/history` | Save a prediction (re-validated server-side) |
| GET | `/api/history?search&team&limit` | List saved predictions |
| DELETE | `/api/history/{id}` / `/api/history` | Delete one / clear all |
| GET | `/api/health` | DB, model, dataset and player status |

Errors are always `{"error": {"code", "message", "details"}}` - 422 validation, 404 not found, 503 model/dataset missing, 500 unexpected.

## Database design (SQLite via SQLAlchemy)
`players(id PK, name UNIQUE, dob NULL, batting_hand NULL, bowling_skill NULL, country NULL)` ·
`prediction_history(id PK, created_at, batting_team, bowling_team, overs, runs, wickets, runs_last_5, wickets_last_5, predicted_score)`.
Created automatically on startup; players are imported from `data/players.csv` when the table is empty (`python -m backend.database.seed_players --reset` to reload).

## Project structure
```
IPL-Score-Prediction/
├─ backend/  main.py, api/, services/, schemas/, database/, models/, utils/, requirements.txt
├─ frontend/ package.json, vite.config.js, src/{components,pages,services/api.js,hooks,lib}, App.jsx
├─ ml/       preprocessing.py, train_model.py, evaluate_model.py
├─ scripts/  parse_players_pdf.py
├─ data/     Players.pdf, players.csv, README.md   (+ ipl_data.csv  <- YOU ADD)
├─ models/   (created by training)   ├─ notebooks/ original notebook
├─ tests/    ├─ docs/MCA_DOCUMENTATION.md
└─ .env.example, README.md, run_project.bat
```

## Screenshots (placeholders)
`docs/screenshots/dashboard.png` · `prediction.png` · `what-if.png` · `players.png` · `analytics.png` · `models.png` · `history.png`

## Troubleshooting
| Symptom | Fix |
|---|---|
| "Trained model not found" / 503 on predict | Add `data/ipl_data.csv`, run `python -m ml.train_model`, restart backend |
| "Dataset not found" on analytics | Same as above (the CSV must be at `data/ipl_data.csv`) |
| Red "API offline" badge | Backend not running or wrong `VITE_API_URL`; start `uvicorn ...` on port 8000 |
| CORS error in browser | Add your frontend origin to `CORS_ORIGINS` in `.env`, restart backend |
| `ModuleNotFoundError: backend` | Run commands from the project root, not from inside `backend/` |
| `python` / `npm` not recognised | Install Python 3.10+ and Node 18+, tick "Add to PATH", reopen the terminal |
| PowerShell blocks `activate` | `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` or use `cmd` |
| Training takes long | Lower `--svr-max-samples` or `--n-estimators`; SVR is the slow step |
| Model unpickle error after upgrading scikit-learn | Retrain with the installed version |
| Port busy | `uvicorn ... --port 8001` and set `VITE_API_URL` accordingly |

## Limitations & future enhancements
Data covers 2008-2017 only; no pitch/toss/player-strength features; second-innings chase model; player-level features once a valid historical join exists; gradient-boosting and hyper-parameter search; authentication and multi-user history; Docker deployment.

## Conclusion
The project turns a research notebook into a validated, tested, full-stack application while keeping its ML objective, and reports only metrics that it actually computes from your data.
