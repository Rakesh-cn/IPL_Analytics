import pytest
from tests.constants import VALID


def test_valid_prediction(client):
    r = client.post("/api/predict", json=VALID)
    assert r.status_code == 200
    d = r.json()
    assert isinstance(d["predicted_score"], int) and d["predicted_score"] >= VALID["runs"]
    assert d["range_low"] <= d["predicted_score"] <= d["range_high"]
    assert d["current_score"] == "113/2" and d["current_run_rate"] == pytest.approx(113 * 6 / 75, abs=0.01)
    assert "not a probability" in d["range_basis"] or "RMSE" in d["range_basis"]


def test_predict_score_function(trained):
    from backend.services.prediction_service import predict_score
    s = predict_score("Delhi Capitals", "Chennai Super Kings", 10.2, 68, 3, 29, 1)  # alias accepted
    assert isinstance(s, int)


@pytest.mark.parametrize("patch", [
    {"overs": 4.9}, {"overs": 20.5}, {"overs": 12.8},
    {"wickets": 11}, {"wickets": -1}, {"runs": -5}, {"runs_last_5": -1}, {"wickets_last_5": 11},
    {"bowling_team": "Mumbai Indians"}, {"batting_team": "Nowhere FC"},
    {"runs_last_5": 200}, {"wickets": 1, "wickets_last_5": 2},
])
def test_invalid_inputs_rejected(client, patch):
    r = client.post("/api/predict", json={**VALID, **patch})
    assert r.status_code == 422
    assert r.json()["error"]["code"] == "validation_error"


def test_missing_values(client):
    body = {k: v for k, v in VALID.items() if k != "runs"}
    r = client.post("/api/predict", json=body)
    assert r.status_code == 422 and "runs" in r.json()["error"]["message"]


def test_compare_scenarios(client):
    b = {**VALID, "runs": 130, "runs_last_5": 70}
    r = client.post("/api/predict/compare", json={"scenario_a": VALID, "scenario_b": b})
    assert r.status_code == 200
    d = r.json()
    assert d["difference"] == d["scenario_b"]["predicted_score"] - d["scenario_a"]["predicted_score"]


def test_teams_and_health(client):
    assert len(client.get("/api/teams").json()["teams"]) == 8
    h = client.get("/api/health").json()
    assert h["status"] == "ok" and h["model_loaded"] and h["players_loaded"] > 500


def test_model_missing_returns_503(client, monkeypatch, tmp_path):
    from backend.services import prediction_service as ps
    from backend.utils.config import Settings
    monkeypatch.setattr(ps, "settings", Settings(model_path=tmp_path / "nope.pkl"))
    ps._cache.clear()
    r = client.post("/api/predict", json=VALID)
    assert r.status_code == 503 and "train_model" in r.json()["error"]["message"]
