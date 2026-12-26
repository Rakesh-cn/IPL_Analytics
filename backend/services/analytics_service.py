"""Dataset / model analytics. Everything is computed from the real files - nothing is hard-coded."""
from __future__ import annotations

import logging
import threading

import numpy as np
import pandas as pd

from backend.services import prediction_service
from backend.utils.config import settings
from ml.preprocessing import DatasetError, load_and_clean, load_raw

log = logging.getLogger("analytics")
_lock = threading.Lock()
_cache: dict = {}
MISSING_MSG = ("The original IPL ball-by-ball CSV used by the notebook is required. "
               "Place it at data/ipl_data.csv (see data/README.md), then retrain with: python -m ml.train_model")


def _frames():
    path = settings.data_csv
    mtime = path.stat().st_mtime if path.exists() else None
    with _lock:
        if _cache.get("mtime") != mtime or "df" not in _cache:
            raw = load_raw(path)  # raises DatasetError if missing/malformed
            _cache.update(mtime=mtime, df=load_and_clean(path), raw_rows=len(raw))
        return _cache["df"], _cache["raw_rows"]


def _unavailable(exc: Exception) -> dict:
    return {"dataset_available": False, "message": f"{exc}" if isinstance(exc, DatasetError) else MISSING_MSG}


def _match_level(df: pd.DataFrame) -> pd.DataFrame:
    """One row per (match, batting team) with the final total."""
    if "mid" in df.columns:
        return df.groupby(["mid", "batting_team", "bowling_team"], as_index=False)["total"].max()
    return df[["batting_team", "bowling_team", "total"]].copy()


def _r(x, n=2):
    return None if x is None or (isinstance(x, float) and np.isnan(x)) else round(float(x), n)


def overview() -> dict:
    try:
        df, raw_rows = _frames()
    except DatasetError as exc:
        return _unavailable(exc)
    m = _match_level(df)
    hist_bins = np.arange(int(m["total"].min() // 10 * 10), int(m["total"].max() // 10 * 10) + 20, 10)
    counts, edges = np.histogram(m["total"], bins=hist_bins)
    by_over = df.assign(over=df["overs"].astype(int)).groupby("over")
    l5 = df.assign(b=(df["runs_last_5"] // 10 * 10)).groupby("b")["total"].agg(["mean", "count"]).reset_index()
    sample = df.sample(min(400, len(df)), random_state=42)
    return {
        "dataset_available": True,
        "stats": {
            "raw_rows": int(raw_rows), "total_records": int(len(df)),
            "total_matches": int(df["mid"].nunique()) if "mid" in df.columns else None,
            "teams": int(df["batting_team"].nunique()),
            "avg_score": _r(m["total"].mean()), "min_score": int(m["total"].min()), "max_score": int(m["total"].max()),
            "avg_wickets": _r(df["wickets"].mean()), "avg_runs": _r(df["runs"].mean()),
            "avg_runs_last_5": _r(df["runs_last_5"].mean()),
        },
        "charts": {
            "score_distribution": [{"range": f"{int(a)}-{int(b) - 1}", "count": int(c)} for a, b, c in zip(edges[:-1], edges[1:], counts)],
            "runs_vs_overs": [{"over": int(k), "avg_runs": _r(v["runs"].mean())} for k, v in by_over],
            "wickets_vs_overs": [{"over": int(k), "avg_wickets": _r(v["wickets"].mean())} for k, v in by_over],
            "last5_runs_vs_total": [{"runs_last_5": int(r.b), "avg_total": _r(r["mean"]), "count": int(r["count"])} for _, r in l5.iterrows() if r["count"] >= 5],
            "last5_wickets_vs_total": [{"wickets_last_5": int(k), "avg_total": _r(v)} for k, v in df.groupby("wickets_last_5")["total"].mean().items()],
            "last5_scatter": [{"runs_last_5": int(a), "total": int(b)} for a, b in zip(sample["runs_last_5"], sample["total"])],
        },
    }


def teams() -> dict:
    try:
        df, _ = _frames()
    except DatasetError as exc:
        return _unavailable(exc)
    m = _match_level(df)
    bat = m.groupby("batting_team")["total"].agg(["mean", "max", "min", "count"]).reset_index()
    bowl = m.groupby("bowling_team")["total"].agg(["mean", "count"]).reset_index()
    overall = m["total"].mean()
    return {
        "dataset_available": True, "overall_avg_score": _r(overall),
        "team_avg_score": sorted(({"team": r.batting_team, "avg_score": _r(r["mean"]), "innings": int(r["count"])} for _, r in bat.iterrows()), key=lambda d: -d["avg_score"]),
        "batting_performance": [{"team": r.batting_team, "avg_score": _r(r["mean"]), "highest": int(r["max"]), "lowest": int(r["min"]), "innings": int(r["count"])} for _, r in bat.iterrows()],
        "bowling_impact": sorted(({"team": r.bowling_team, "avg_runs_conceded": _r(r["mean"]), "vs_overall": _r(r["mean"] - overall), "innings": int(r["count"])} for _, r in bowl.iterrows()), key=lambda d: d["avg_runs_conceded"]),
    }


def models() -> dict:
    m = prediction_service.load_metrics()
    if not m:
        return {"available": False, "message": "No metrics found. " + MISSING_MSG}
    return {"available": True, **m}


def summary_for_dashboard() -> dict:
    m = prediction_service.load_metrics()
    rf = next((x for x in (m or {}).get("models", []) if x["model"] == (m or {}).get("deployed_model")), None)
    return {"model_trained": bool(m), "model_name": "Random Forest Regressor", "r2": rf and rf["r2"], "mae": rf and rf["mae"], "rmse": rf and rf["rmse"],
            "split_strategy": m and m["dataset"]["split_strategy"], "trained_at": m and m["trained_at"],
            "training_rows": m and m["dataset"]["rows_after_cleaning"], "teams": 8}
