def test_total_and_missing_not_invented(client):
    d = client.get("/api/players?page_size=100").json()
    assert d["total"] == 566
    p = client.get("/api/players/E Lewis").json()
    assert p["batting_hand"] == "Left Hand" and p["dob"] is None and p["country"] is None
    assert set(p["missing_fields"]) == {"dob", "bowling_skill", "country"}


def test_search_case_insensitive(client):
    r = client.get("/api/players/search", params={"q": "kohli"}).json()
    assert {x["name"] for x in r} >= {"V Kohli", "T Kohli"}
    assert client.get("/api/players?search=KOHLI").json()["total"] >= 2


def test_filters(client):
    d = client.get("/api/players", params={"country": "Australia", "batting_hand": "Left Hand", "page_size": 100}).json()
    assert d["total"] > 0 and all(p["country"] == "Australia" and p["batting_hand"] == "Left Hand" for p in d["items"])
    unk = client.get("/api/players", params={"country": "Unknown"}).json()
    assert unk["total"] == 95
    opts = client.get("/api/players/filters").json()
    assert "Right Hand" in opts["batting_hands"] and "Unknown" not in opts["countries"]


def test_normalised_hand_values(client):
    assert set(client.get("/api/players/filters").json()["batting_hands"]) == {"Left Hand", "Right Hand"}


def test_age_and_detail(client):
    p = client.get("/api/players/V Kohli").json()
    assert p["dob"] == "1988-11-05" and p["age"] >= 36 and p["bowling_category"] == "Pace"


def test_not_found_and_compare(client):
    assert client.get("/api/players/Nobody Here").status_code == 404
    r = client.get("/api/players/compare", params=[("names", "V Kohli"), ("names", "MS Dhoni")])
    assert r.status_code == 200 and len(r.json()) == 2
    assert client.get("/api/players/compare", params=[("names", "V Kohli")]).status_code == 422


def test_sql_injection_safe(client):
    r = client.get("/api/players", params={"search": "'; DROP TABLE players; --"})
    assert r.status_code == 200 and r.json()["total"] == 0
    assert client.get("/api/players").json()["total"] == 566
