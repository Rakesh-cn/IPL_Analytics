"""Train, compare and persist the IPL first-innings score models.

Usage (from the project root):
    python -m ml.train_model
    python -m ml.train_model --data data/ipl_data.csv --n-estimators 150
"""
from __future__ import annotations

import argparse
import json
import logging
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import joblib  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import sklearn  # noqa: E402
from sklearn.compose import TransformedTargetRegressor  # noqa: E402
from sklearn.ensemble import RandomForestRegressor  # noqa: E402
from sklearn.linear_model import LassoCV, LinearRegression  # noqa: E402
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score  # noqa: E402
from sklearn.neural_network import MLPRegressor  # noqa: E402
from sklearn.pipeline import Pipeline  # noqa: E402
from sklearn.preprocessing import StandardScaler  # noqa: E402
from sklearn.svm import SVR  # noqa: E402
from sklearn.tree import DecisionTreeRegressor  # noqa: E402

from ml.preprocessing import (  # noqa: E402
    DATA_CSV, FEATURES, METRICS_PATH, MODEL_PATH, PLOTS_DIR, PREPROCESSOR_PATH, TARGET, TEAMS,
    DatasetError, load_and_clean, make_preprocessor, split_data,
)

log = logging.getLogger("ml.train")
SEED = 42
RF_NAME = "Random Forest"


def build_models(n_estimators: int = 150, min_samples_leaf: int = 2) -> dict[str, tuple[object, bool]]:
    """name -> (estimator, needs_scaling). SVR / MLP / Lasso need scaled inputs; scaling is
    done inside the Pipeline so test data is never used to fit it."""
    scaled_target = lambda est: TransformedTargetRegressor(regressor=est, transformer=StandardScaler())  # noqa: E731
    return {
        "Decision Tree": (DecisionTreeRegressor(random_state=SEED), False),
        "Linear Regression": (LinearRegression(), False),
        RF_NAME: (RandomForestRegressor(n_estimators=n_estimators, min_samples_leaf=min_samples_leaf,
                                        n_jobs=-1, random_state=SEED), False),
        "Lasso Regression": (LassoCV(cv=5, max_iter=10000, random_state=SEED), True),
        "Support Vector Regression": (scaled_target(SVR(C=10.0)), True),
        "Neural Network (MLP)": (scaled_target(MLPRegressor(hidden_layer_sizes=(64, 32), activation="logistic",
                                                            max_iter=500, early_stopping=True, random_state=SEED)), True),
    }


def _metrics(y_true, y_pred) -> dict:
    mse = mean_squared_error(y_true, y_pred)
    return {"r2": float(r2_score(y_true, y_pred)), "mae": float(mean_absolute_error(y_true, y_pred)),
            "mse": float(mse), "rmse": float(np.sqrt(mse))}


def _feature_importance(pipe: Pipeline) -> tuple[list[dict], list[dict]]:
    names = [n.replace("batting_team_", "Batting: ").replace("bowling_team_", "Bowling: ")
             for n in pipe.named_steps["prep"].get_feature_names_out()]
    imp = pipe.named_steps["model"].feature_importances_
    detail = sorted(({"feature": n, "importance": float(v)} for n, v in zip(names, imp)),
                    key=lambda d: -d["importance"])
    grouped: dict[str, float] = {}
    for n, v in zip(names, imp):
        key = "Batting team" if n.startswith("Batting:") else "Bowling team" if n.startswith("Bowling:") else n
        grouped[key] = grouped.get(key, 0.0) + float(v)
    return detail, sorted(({"feature": k, "importance": v} for k, v in grouped.items()), key=lambda d: -d["importance"])


def _plots(results, grouped_imp, y_test, y_pred, plots_dir: Path) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    plots_dir.mkdir(parents=True, exist_ok=True)
    names = [r["model"] for r in results]
    fig, ax = plt.subplots(1, 2, figsize=(12, 4.5))
    ax[0].barh(names, [r["r2"] for r in results], color="#2563eb"); ax[0].set_title("R² on held-out matches")
    ax[1].barh(names, [r["rmse"] for r in results], color="#f97316"); ax[1].set_title("RMSE (runs)")
    for a in ax: a.invert_yaxis()
    fig.tight_layout(); fig.savefig(plots_dir / "model_comparison.png", dpi=120); plt.close(fig)

    fig, ax = plt.subplots(figsize=(7, 4))
    ax.barh([d["feature"] for d in grouped_imp][::-1], [d["importance"] for d in grouped_imp][::-1], color="#16a34a")
    ax.set_title("Random Forest feature importance (grouped)"); fig.tight_layout()
    fig.savefig(plots_dir / "feature_importance.png", dpi=120); plt.close(fig)

    idx = np.random.default_rng(SEED).choice(len(y_test), size=min(1500, len(y_test)), replace=False)
    fig, ax = plt.subplots(figsize=(5, 5))
    ax.scatter(np.asarray(y_test)[idx], np.asarray(y_pred)[idx], s=6, alpha=.4)
    lim = [min(y_test), max(y_test)]; ax.plot(lim, lim, "r--"); ax.set_xlabel("Actual"); ax.set_ylabel("Predicted")
    ax.set_title("Random Forest: actual vs predicted"); fig.tight_layout()
    fig.savefig(plots_dir / "actual_vs_predicted.png", dpi=120); plt.close(fig)


def train(csv_path=DATA_CSV, model_path=MODEL_PATH, preprocessor_path=PREPROCESSOR_PATH,
          metrics_path=METRICS_PATH, plots_dir=PLOTS_DIR, test_size: float = 0.2,
          n_estimators: int = 150, min_samples_leaf: int = 2, svr_max_samples: int = 20000,
          make_plots: bool = True) -> dict:
    df = load_and_clean(csv_path)
    train_df, test_df, strategy = split_data(df, test_size, SEED)
    X_tr, y_tr = train_df[FEATURES], train_df[TARGET]
    X_te, y_te = test_df[FEATURES], test_df[TARGET]
    log.info("Rows: %d | train %d | test %d | split=%s", len(df), len(train_df), len(test_df), strategy)

    results, fitted = [], {}
    for name, (est, scaled) in build_models(n_estimators, min_samples_leaf).items():
        pipe = Pipeline([("prep", make_preprocessor(scaled)), ("model", est)])
        Xf, yf = X_tr, y_tr
        if name == "Support Vector Regression" and len(X_tr) > svr_max_samples:  # SVR is O(n²)
            sub = X_tr.sample(svr_max_samples, random_state=SEED)
            Xf, yf = sub, y_tr.loc[sub.index]
        t0 = time.time(); pipe.fit(Xf, yf); secs = time.time() - t0
        res = {"model": name, **_metrics(y_te, pipe.predict(X_te)),
               "train_r2": float(r2_score(y_tr, pipe.predict(X_tr))), "fit_seconds": round(secs, 2)}
        results.append(res); fitted[name] = pipe
        log.info("%-26s R2=%.4f MAE=%.2f RMSE=%.2f (train R2=%.4f)", name, res["r2"], res["mae"], res["rmse"], res["train_r2"])

    best = max(results, key=lambda r: r["r2"])["model"]
    if best != RF_NAME:
        log.warning("Best model by R² is '%s', not Random Forest. Random Forest is still deployed "
                    "(project requirement); see metrics.json for the comparison.", best)
    rf = fitted[RF_NAME]
    pred = rf.predict(X_te)
    detail, grouped = _feature_importance(rf)

    bins = [(5, 10), (10, 15), (15, 20.01)]
    by_over = []
    for lo, hi in bins:
        m = (X_te["overs"] >= lo) & (X_te["overs"] < hi)
        if m.sum():
            by_over.append({"bucket": f"{lo}-{int(round(hi))}", "n": int(m.sum()),
                            "mae": float(mean_absolute_error(y_te[m], pred[m.values])),
                            "rmse": float(np.sqrt(mean_squared_error(y_te[m], pred[m.values])))})

    for p in (model_path, preprocessor_path, metrics_path):
        Path(p).parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(rf, model_path, compress=3)                        # preprocessing + model together
    joblib.dump(rf.named_steps["prep"], preprocessor_path, compress=3)  # fitted preprocessor alone

    out = {
        "trained_at": datetime.now(timezone.utc).isoformat(),
        "sklearn_version": sklearn.__version__,
        "dataset": {"rows_after_cleaning": int(len(df)), "matches": int(df["mid"].nunique()) if "mid" in df else None,
                    "train_rows": int(len(train_df)), "test_rows": int(len(test_df)), "split_strategy": strategy,
                    "test_size": test_size, "random_state": SEED},
        "features": FEATURES, "teams": TEAMS,
        "models": results, "best_model_by_r2": best, "deployed_model": RF_NAME,
        "random_forest_params": rf.named_steps["model"].get_params(),
        "feature_importance": detail, "feature_importance_grouped": grouped,
        "rmse_by_over_bucket": by_over,
        "residual_rmse": float(np.sqrt(mean_squared_error(y_te, pred))),
        "target_stats": {"mean": float(df[TARGET].mean()), "min": float(df[TARGET].min()), "max": float(df[TARGET].max())},
    }
    Path(metrics_path).write_text(json.dumps(out, indent=2, default=str), encoding="utf-8")
    if make_plots:
        _plots(results, grouped, y_te, pred, Path(plots_dir))
    log.info("Saved %s, %s, %s", model_path, preprocessor_path, metrics_path)
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--data", default=str(DATA_CSV)); ap.add_argument("--n-estimators", type=int, default=150)
    ap.add_argument("--min-samples-leaf", type=int, default=2); ap.add_argument("--svr-max-samples", type=int, default=20000)
    ap.add_argument("--no-plots", action="store_true")
    a = ap.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    try:
        out = train(a.data, n_estimators=a.n_estimators, min_samples_leaf=a.min_samples_leaf,
                    svr_max_samples=a.svr_max_samples, make_plots=not a.no_plots)
    except DatasetError as exc:
        print(f"\nERROR: {exc}\n", file=sys.stderr); return 1
    print(pd.DataFrame(out["models"]).round(4).to_string(index=False))
    print(f"\nBest by R²: {out['best_model_by_r2']} | Deployed: {out['deployed_model']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
