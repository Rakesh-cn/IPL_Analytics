import json
from pathlib import Path


def test_analytics_endpoints(client):
    o = client.get("/api/analytics/overview").json()
    assert o["dataset_available"] and o["stats"]["teams"] == 8 and o["stats"]["total_matches"] == 120
    assert len(o["charts"]["score_distribution"]) > 3 and o["model"]["model_trained"]
    t = client.get("/api/analytics/teams").json()
    assert len(t["team_avg_score"]) == 8
    m = client.get("/api/analytics/models").json()
    assert m["available"] and len(m["models"]) == 6 and m["feature_importance"]
    p = client.get("/api/analytics/players").json()
    assert p["total_players"] == 566 and sum(x["count"] for x in p["by_country"]) == 566


def test_dataset_missing_is_graceful(client, monkeypatch, tmp_path):
    from backend.services import analytics_service as a
    from backend.utils.config import Settings
    monkeypatch.setattr(a, "settings", Settings(data_csv=tmp_path / "none.csv"))
    a._cache.clear()
    d = client.get("/api/analytics/overview").json()
    assert d["dataset_available"] is False and "required" in d["message"] or "not found" in d["message"].lower()


def test_training_outputs(trained):
    names = {m["model"] for m in trained["models"]}
    assert {"Decision Tree", "Linear Regression", "Random Forest", "Lasso Regression",
            "Support Vector Regression", "Neural Network (MLP)"} == names
    assert trained["dataset"]["split_strategy"] == "group-by-match"
    for m in trained["models"]:
        assert set(m) >= {"r2", "mae", "mse", "rmse"}
    assert trained["deployed_model"] == "Random Forest"


def test_no_match_leakage(trained):
    from ml.preprocessing import load_and_clean, split_data
    import os
    tr, te, _ = split_data(load_and_clean(os.environ["IPL_DATA_CSV"]))
    assert set(tr["mid"]).isdisjoint(set(te["mid"]))


def test_cleaning_rules():
    import pandas as pd
    from ml.preprocessing import clean, DatasetError
    import pytest
    rows = [dict(mid=1, batting_team="Mumbai Indians", bowling_team="Kings XI Punjab", runs=50 + i, wickets=1, overs=6.1 + i / 10,
                 runs_last_5=30, wickets_last_5=0, total=170) for i in range(60)]
    rows += [dict(mid=2, batting_team="Deccan Chargers", bowling_team="Mumbai Indians", runs=40, wickets=1, overs=6.1, runs_last_5=30, wickets_last_5=0, total=150),
             dict(mid=2, batting_team="Mumbai Indians", bowling_team="Kings XI Punjab", runs=20, wickets=0, overs=3.1, runs_last_5=20, wickets_last_5=0, total=150)]
    out = clean(pd.DataFrame(rows))
    assert len(out) == 60 and (out["overs"] >= 5).all()
    with pytest.raises(DatasetError):
        clean(pd.DataFrame(rows[:5]))


def test_pdf_parser_edge_cases():
    from scripts.parse_players_pdf import parse_line
    assert parse_line("E Lewis                    Left_Hand")["Country"] == ""
    r = parse_line("RW Price         12-Jun-76 Right_Hand    Slow left-arm orthodox Zimbabwea")
    assert r["Country"] == "Zimbabwe" and r["DOB"] == "1976-06-12"
    r = parse_line("J Dala                                       Right-arm Medium")
    assert r["Batting_Hand"] == "" and r["Bowling_Skill"] == "Right-arm medium"
    r = parse_line("AG Paunikar 18-Apr-88 Right_hand NULL India")
    assert r["Bowling_Skill"] == "" and r["Batting_Hand"] == "Right Hand"
    assert parse_line("Ishan Kishan 18-Jul-98 Left_Hand NULL India")["DOB"] == "1998-07-18"
