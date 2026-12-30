from fastapi.testclient import TestClient

import server


def test_cors_does_not_allow_wildcard_origin():
    client = TestClient(server.app)
    r = client.options(
        "/v1/models",
        headers={
            "Origin": "https://evil.example",
            "Access-Control-Request-Method": "GET",
        },
    )
    assert r.headers.get("access-control-allow-origin") != "*"


def test_rejects_disallowed_origin_on_state_changing_request(monkeypatch):
    monkeypatch.delenv("SONUS_CORS_ORIGINS", raising=False)
    monkeypatch.delenv("SONUS_API_KEY", raising=False)
    client = TestClient(server.app)
    r = client.delete("/outputs", headers={"Origin": "https://evil.example"})
    assert r.status_code == 403
    assert r.json()["detail"] == "Origin not allowed"


def test_allows_same_origin_on_state_changing_request(monkeypatch):
    monkeypatch.delenv("SONUS_CORS_ORIGINS", raising=False)
    monkeypatch.delenv("SONUS_API_KEY", raising=False)
    client = TestClient(server.app, base_url="http://localhost:8000")
    r = client.post("/v1/preview-ssml", json={"text": "hi"}, headers={"Origin": "http://localhost:8000"})
    assert r.status_code == 200


def test_allows_configured_cors_origin_on_state_changing_request(monkeypatch):
    monkeypatch.setenv("SONUS_CORS_ORIGINS", "https://trusted.example")
    monkeypatch.delenv("SONUS_API_KEY", raising=False)
    client = TestClient(server.app)
    r = client.post(
        "/v1/preview-ssml",
        json={"text": "hi"},
        headers={"Origin": "https://trusted.example"},
    )
    assert r.status_code == 200


def test_api_key_protects_api_routes_and_exempts_ui_and_health(monkeypatch):
    monkeypatch.setenv("SONUS_API_KEY", "secret-token-123")
    client = TestClient(server.app)

    assert client.get("/health").status_code == 200
    assert client.get("/").status_code == 200
    assert client.get("/v1/models").status_code == 401
    assert (
        client.get("/v1/models", headers={"Authorization": "Bearer wrong-token"}).status_code == 401
    )
    assert (
        client.get("/v1/models", headers={"Authorization": "Bearer secret-token-123"}).status_code
        == 200
    )


def test_is_loopback_host():
    assert server._is_loopback_host("127.0.0.1") is True
    assert server._is_loopback_host("localhost") is True
    assert server._is_loopback_host("::1") is True
    assert server._is_loopback_host("0.0.0.0") is False
    assert server._is_loopback_host("192.168.1.10") is False


def test_app_version_matches_pyproject():
    import tomllib

    with open("pyproject.toml", "rb") as f:
        expected = tomllib.load(f)["project"]["version"]
    assert server.app.version == expected
