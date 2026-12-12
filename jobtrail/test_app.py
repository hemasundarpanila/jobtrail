import pytest
from app import create_app


@pytest.fixture
def client(tmp_path):
    return create_app(str(tmp_path / "t.db")).test_client()


def test_list_and_search(client):
    assert client.get("/api/jobs").get_json()["total"] == 7
    r = client.get("/api/jobs?q=google").get_json()
    assert r["total"] == 1 and r["jobs"][0]["company"] == "Google"


def test_add_validates(client):
    bad = client.post("/api/jobs", json={"title": "x", "company": "y", "type": "remote", "url": "nope"})
    assert bad.status_code == 400
    ok = {"title": "Dev", "company": "Acme", "type": "remote", "url": "https://acme.com/jobs"}
    assert client.post("/api/jobs", json=ok).status_code == 201
    assert client.post("/api/jobs", json=ok).status_code == 409  # duplicate link


def test_status_and_stats(client):
    jid = client.get("/api/jobs").get_json()["jobs"][0]["id"]
    assert client.patch(f"/api/jobs/{jid}/status", json={"status": "interview"}).status_code == 200
    assert client.patch(f"/api/jobs/{jid}/status", json={"status": "bogus"}).status_code == 400
    s = client.get("/api/stats").get_json()
    assert s["counts"]["interview"] == 1 and s["interview_rate"] == 100
