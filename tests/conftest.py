"""Test environment: isolated temp DB/model; real players.csv; synthetic (TEST-ONLY) training data."""
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
TMP = Path(tempfile.mkdtemp(prefix="ipl_tests_"))
os.environ.update({
    "DATABASE_URL": f"sqlite:///{(TMP / 'test.db').as_posix()}",
    "MODEL_PATH": str(TMP / "model.pkl"), "PREPROCESSOR_PATH": str(TMP / "prep.pkl"),
    "METRICS_PATH": str(TMP / "metrics.json"), "IPL_DATA_CSV": str(TMP / "ipl_data.csv"),
    "PLAYERS_CSV": str(ROOT / "data" / "players.csv"), "PLOTS_DIR": str(TMP / "plots"),
})

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from tests.synth import make_synthetic_ipl  # noqa: E402


@pytest.fixture(scope="session")
def trained():
    from ml.train_model import train
    make_synthetic_ipl().to_csv(TMP / "ipl_data.csv", index=False)
    return train(TMP / "ipl_data.csv", TMP / "model.pkl", TMP / "prep.pkl", TMP / "metrics.json", TMP / "plots",
                 n_estimators=20, svr_max_samples=1500, make_plots=True)


@pytest.fixture(scope="session")
def client(trained):
    from backend.main import app
    with TestClient(app) as c:
        yield c
