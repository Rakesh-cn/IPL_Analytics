"""Loads the trained Random Forest pipeline and produces predictions."""
from __future__ import annotations

import json
import logging
import threading

import joblib
import pandas as pd

from backend.utils.config import settings
from backend.utils.errors import ModelNotAvailable
from ml.preprocessing import FEATURES, TEAMS, overs_to_balls

log = logging.getLogger("prediction")
_lock = threading.Lock()
_cache: dict = {}
DISCLAIMER = ("Statistical estimate from a model trained on IPL 2008-2017 data; "
              "it is not a probability and not a guarantee.")


def load_model(force: bool = False):
    """Load (and cache) the model pipeline. Raises ModelNotAvailable with a helpful message."""
    with _lock:
        if _cache.get("model") is not None and not force:
            return _cache["model"]
        path = settings.model_path
        if not path.exists():
            raise ModelNotAvailable(
                f"Trained model not found at '{path.name}'. Place the original IPL ball-by-ball CSV at "
                "data/ipl_data.csv and run: python -m ml.train_model")
        try:
            _cache["model"] = joblib.load(path)
        except Exception as exc:  # noqa: BLE001
            raise ModelNotAvailable(f"Model file could not be loaded ({exc}). Re-train with: python -m ml.train_model") from exc
        _cache.pop("metrics", None)
        return _cache["model"]


def model_status() -> dict:
    return {"model_loaded": settings.model_path.exists(), "metrics_available": settings.metrics_path.exists()}


def load_metrics() -> dict | None:
    if "metrics" not in _cache:
        if not settings.metrics_path.exists():
            return None
        try:
            _cache["metrics"] = json.loads(settings.metrics_path.read_text(encoding="utf-8"))
        except Exception:  # noqa: BLE001
            log.exception("Bad metrics file"); return None
    return _cache["metrics"]


def predict_score(batting_team: str, bowling_team: str, overs: float, runs: int, wickets: int,
                  runs_last_5: int, wickets_last_5: int) -> int:
    """Predict the final first-innings score (rounded integer).

    Inputs are validated by `PredictionInput`; encoding (one-hot of both teams, fixed feature order)
    is done by the pipeline that was fitted in training, so train/serve transformations are identical."""
    from backend.schemas.schemas import PredictionInput
    p = PredictionInput(batting_team=batting_team, bowling_team=bowling_team, overs=overs, runs=runs,
                        wickets=wickets, runs_last_5=runs_last_5, wickets_last_5=wickets_last_5)
    return _predict_raw(p)


def _predict_raw(p) -> int:
    model = load_model()
    row = pd.DataFrame([{f: getattr(p, f) for f in FEATURES}], columns=FEATURES)
    return int(round(float(model.predict(row)[0])))


def _range_halfwidth(overs: float) -> tuple[int, str]:
    """Empirical +/- RMSE on held-out matches for the over bucket (from training metrics)."""
    m = load_metrics()
    if not m:
        return 0, "unavailable (metrics file missing)"
    for b in m.get("rmse_by_over_bucket", []):
        lo, hi = (float(x) for x in b["bucket"].split("-"))
        if lo <= overs < hi or (hi >= 20 and overs >= lo):
            return int(round(b["rmse"])), f"±1 RMSE on held-out matches for overs {b['bucket']} (typical error band, not a probability)"
    return int(round(m.get("residual_rmse", 0))), "±1 overall hold-out RMSE (typical error band, not a probability)"


def predict_detailed(p) -> dict:
    score = _predict_raw(p)
    balls = overs_to_balls(p.overs)
    crr = p.runs * 6 / balls if balls else 0.0
    rem_balls = max(120 - balls, 0)
    half, basis = _range_halfwidth(p.overs)
    remaining = max(score - p.runs, 0)
    return {
        "predicted_score": score,
        "range_low": max(score - half, p.runs), "range_high": score + half, "range_basis": basis,
        "current_score": f"{p.runs}/{p.wickets}", "current_overs": p.overs,
        "current_run_rate": round(crr, 2), "projected_run_rate": round(score / 20, 2),
        "expected_remaining_runs": remaining,
        "required_rate_from_now": round(remaining * 6 / rem_balls, 2) if rem_balls else None,
        "naive_run_rate_projection": int(round(p.runs + crr * rem_balls / 6)),
        "model_name": "Random Forest Regressor", "disclaimer": DISCLAIMER,
    }


def teams() -> list[str]:
    return list(TEAMS)
