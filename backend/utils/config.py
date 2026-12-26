"""Central configuration. Every value can be overridden with environment variables / .env."""
from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

try:
    from dotenv import load_dotenv
except ImportError:  # python-dotenv is optional
    load_dotenv = None

ROOT = Path(os.getenv("PROJECT_ROOT", Path(__file__).resolve().parents[2]))
if load_dotenv:
    load_dotenv(ROOT / ".env")


def _p(name: str, default: str) -> Path:
    p = Path(os.getenv(name, default))
    return p if p.is_absolute() else ROOT / p


@dataclass(frozen=True)
class Settings:
    database_url: str = field(default_factory=lambda: os.getenv("DATABASE_URL", f"sqlite:///{(ROOT / 'data' / 'ipl_app.db').as_posix()}"))
    model_path: Path = field(default_factory=lambda: _p("MODEL_PATH", "models/ipl_score_model.pkl"))
    metrics_path: Path = field(default_factory=lambda: _p("METRICS_PATH", "models/metrics.json"))
    data_csv: Path = field(default_factory=lambda: _p("IPL_DATA_CSV", "data/ipl_data.csv"))
    players_csv: Path = field(default_factory=lambda: _p("PLAYERS_CSV", "data/players.csv"))
    cors_origins: list[str] = field(default_factory=lambda: [o.strip() for o in os.getenv(
        "CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173").split(",") if o.strip()])


settings = Settings()
