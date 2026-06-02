import os
import sys
import importlib
import tempfile

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "backend"))


@pytest.fixture
def client(monkeypatch):
    tmpdir = tempfile.mkdtemp()
    monkeypatch.setenv("PUSH_TOKEN", "secret")
    monkeypatch.setenv("CLOUD_DATA_PATH", os.path.join(tmpdir, "data.json"))
    monkeypatch.setenv("CLOUD_MAX_RECORDS", "5")
    import cloud_server
    importlib.reload(cloud_server)
    cloud_server.app.testing = True
    return cloud_server.app.test_client()


def _push(client, token, record=None, profile=None):
    return client.post(
        "/api/push",
        json={"record": record or {"temperature": 25, "light": 100}, "profile": profile},
        headers={"X-Push-Token": token},
    )


def test_push_rejects_bad_token(client):
    r = _push(client, "wrong")
    assert r.status_code == 401


def test_push_accepts_good_token(client):
    r = _push(client, "secret")
    assert r.status_code == 200
    assert client.get("/api/current").get_json()["temperature"] == 25


def test_latest_returns_records(client):
    for i in range(3):
        _push(client, "secret", record={"temperature": float(i), "light": i})
    body = client.get("/api/latest").get_json()
    assert len(body) == 3
    assert body[-1]["temperature"] == 2.0


def test_current_empty_returns_empty_object(client):
    assert client.get("/api/current").get_json() == {}


def test_max_records_caps_at_configured_limit(client):
    for i in range(12):
        _push(client, "secret", record={"temperature": float(i), "light": i})
    body = client.get("/api/latest?n=100").get_json()
    assert len(body) == 5
    assert body[0]["temperature"] == 7.0


def test_profile_round_trip(client):
    _push(client, "secret", profile={"name": "A 区", "tempMin": 2})
    assert client.get("/api/profile").get_json()["name"] == "A 区"


def test_health(client):
    assert client.get("/api/health").get_json() == {"status": "ok"}


def test_latest_rejects_non_integer_n(client):
    r = client.get("/api/latest?n=abc")
    assert r.status_code == 400
    assert r.get_json()["error"] == "invalid n"


def test_push_rejects_when_token_unset(monkeypatch, tmp_path):
    """部署时若忘配置 PUSH_TOKEN，所有 push 必须 401（防止变成开放 API）。"""
    monkeypatch.delenv("PUSH_TOKEN", raising=False)
    monkeypatch.setenv("CLOUD_DATA_PATH", str(tmp_path / "data.json"))
    monkeypatch.setenv("CLOUD_MAX_RECORDS", "5")
    import cloud_server
    importlib.reload(cloud_server)
    cloud_server.app.testing = True
    client = cloud_server.app.test_client()
    r = client.post(
        "/api/push",
        json={"record": {"temperature": 25, "light": 100}},
        headers={"X-Push-Token": ""},
    )
    assert r.status_code == 401
