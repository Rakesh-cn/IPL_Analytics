"""Re-evaluate the saved model on the same match-grouped hold-out split used in training.
Usage: python -m ml.evaluate_model"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import joblib  # noqa: E402
import numpy as np  # noqa: E402
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score  # noqa: E402

from ml.preprocessing import DATA_CSV, FEATURES, MODEL_PATH, TARGET, DatasetError, load_and_clean, split_data  # noqa: E402


def main() -> int:
    try:
        if not Path(MODEL_PATH).exists():
            raise DatasetError(f"Model file not found: {MODEL_PATH}. Run: python -m ml.train_model")
        _, test_df, strategy = split_data(load_and_clean(DATA_CSV))
    except DatasetError as exc:
        print(f"ERROR: {exc}", file=sys.stderr); return 1
    model = joblib.load(MODEL_PATH)
    pred = model.predict(test_df[FEATURES]); y = test_df[TARGET]
    res = {"split": strategy, "test_rows": len(test_df), "r2": r2_score(y, pred),
           "mae": mean_absolute_error(y, pred), "rmse": float(np.sqrt(mean_squared_error(y, pred)))}
    print(json.dumps(res, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
