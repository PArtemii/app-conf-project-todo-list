from fastapi.testclient import TestClient


def test_get_version(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "postgresql://127.0.0.1:1/db")

    from main import app

    client = TestClient(app)
    response = client.get("/version")
    assert response.status_code == 200
    assert "version" in response.json()
    assert "team" in response.json()
    assert response.json()["version"] == "0.2.0"
    assert response.json()["team"] == "404"
