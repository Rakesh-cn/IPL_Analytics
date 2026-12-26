@echo off
setlocal
cd /d "%~dp0"
echo ===== IPL Score Prediction - one-click start (Windows) =====

if not exist .venv ( echo Creating virtual environment... & python -m venv .venv || goto :err )
call .venv\Scripts\activate || goto :err
python -m pip install --upgrade pip >nul
pip install -r backend\requirements.txt || goto :err
if not exist .env copy .env.example .env >nul

if not exist data\players.csv python scripts\parse_players_pdf.py

if not exist models\ipl_score_model.pkl (
  if exist data\ipl_data.csv (
    echo Training model - this can take several minutes...
    python -m ml.train_model || goto :err
  ) else (
    echo.
    echo WARNING: data\ipl_data.csv not found. The original IPL ball-by-ball CSV is required to train the model.
    echo The app will still start; prediction and dataset analytics will show a "not available" message.
    echo.
  )
)

start "IPL Backend (FastAPI)" cmd /k "cd /d %~dp0 && call .venv\Scripts\activate && uvicorn backend.main:app --reload --port 8000"

cd frontend
if not exist .env copy .env.example .env >nul
if not exist node_modules ( call npm install || goto :err )
start "IPL Frontend (Vite)" cmd /k "npm run dev"

timeout /t 8 >nul
start http://localhost:5173
echo Backend: http://localhost:8000/docs   Frontend: http://localhost:5173
goto :eof

:err
echo.
echo Setup failed. See the Troubleshooting section of README.md
pause
