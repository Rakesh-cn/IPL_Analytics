from tests.constants import VALID


def test_history_lifecycle(client):
    client.delete("/api/history")
    r = client.post("/api/history", json={**VALID, "predicted_score": 171})
    assert r.status_code == 201
    hid = r.json()["id"]
    client.post("/api/history", json={**VALID, "batting_team": "Chennai Super Kings", "predicted_score": 150})
    assert len(client.get("/api/history").json()) == 2
    assert len(client.get("/api/history", params={"team": "Chennai Super Kings"}).json()) == 1
    assert len(client.get("/api/history", params={"search": "171"}).json()) == 1
    assert client.delete(f"/api/history/{hid}").status_code == 200
    assert client.delete(f"/api/history/{hid}").status_code == 404
    assert client.delete("/api/history").json()["detail"]["deleted"] == 1
    assert client.get("/api/history").json() == []


def test_history_validation(client):
    assert client.post("/api/history", json={**VALID, "predicted_score": -1}).status_code == 422
    assert client.post("/api/history", json={**VALID, "overs": 2}).status_code == 422
