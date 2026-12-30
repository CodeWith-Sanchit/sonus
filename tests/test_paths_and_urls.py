import os
import socket

import pytest
from fastapi.testclient import TestClient

import server


def test_resolve_safe_sfx_path_allows_valid_file(monkeypatch, tmp_path):
    sfx_dir = tmp_path / "sfx"
    sfx_dir.mkdir()
    ok_file = sfx_dir / "chime.wav"
    ok_file.write_bytes(b"RIFF")
    monkeypatch.setattr(server, "SFX_DIR", str(sfx_dir))

    assert server._resolve_safe_sfx_path("chime.wav") == os.path.realpath(ok_file)


def test_resolve_safe_sfx_path_rejects_absolute_path(monkeypatch, tmp_path):
    sfx_dir = tmp_path / "sfx"
    sfx_dir.mkdir()
    outside = tmp_path / "secret.wav"
    outside.write_bytes(b"RIFF")
    monkeypatch.setattr(server, "SFX_DIR", str(sfx_dir))

    assert server._resolve_safe_sfx_path(str(outside)) is None
    assert server._resolve_safe_sfx_path("/etc/passwd") is None


def test_resolve_safe_sfx_path_rejects_traversal(monkeypatch, tmp_path):
    sfx_dir = tmp_path / "sfx"
    sfx_dir.mkdir()
    outside = tmp_path / "outside.wav"
    outside.write_bytes(b"RIFF")
    monkeypatch.setattr(server, "SFX_DIR", str(sfx_dir))

    assert server._resolve_safe_sfx_path("../outside.wav") is None


def test_resolve_safe_sfx_path_rejects_symlink_escape(monkeypatch, tmp_path):
    sfx_dir = tmp_path / "sfx"
    sfx_dir.mkdir()
    outside = tmp_path / "outside.wav"
    outside.write_bytes(b"RIFF")
    link = sfx_dir / "link.wav"
    link.symlink_to(outside)
    monkeypatch.setattr(server, "SFX_DIR", str(sfx_dir))

    assert server._resolve_safe_sfx_path("link.wav") is None


def test_resolve_safe_sfx_path_rejects_similar_prefix_sibling(monkeypatch, tmp_path):
    sfx_dir = tmp_path / "sfx"
    sfx_dir.mkdir()
    sibling = tmp_path / "sfx_evil"
    sibling.mkdir()
    evil_file = sibling / "boom.wav"
    evil_file.write_bytes(b"RIFF")
    monkeypatch.setattr(server, "SFX_DIR", str(sfx_dir))

    assert server._is_within_dir(str(evil_file), str(sfx_dir)) is False
    assert server._resolve_safe_sfx_path("../sfx_evil/boom.wav") is None


def test_validate_public_url_rejects_private_and_loopback(monkeypatch):
    def _mock_getaddrinfo(host, port, type=0):
        mapping = {
            "localhost": "127.0.0.1",
            "private.local": "10.0.0.5",
            "linklocal.local": "169.254.169.254",
            "ipv6loop.local": "::1",
        }
        ip = mapping[host]
        fam = socket.AF_INET6 if ":" in ip else socket.AF_INET
        return [(fam, socket.SOCK_STREAM, 6, "", (ip, port))]

    monkeypatch.setattr(server.socket, "getaddrinfo", _mock_getaddrinfo)

    for url in (
        "file:///etc/passwd",
        "ftp://example.com/a.wav",
        "http://localhost/a.wav",
        "http://private.local/a.wav",
        "http://linklocal.local/latest/meta-data/",
        "http://ipv6loop.local/a.wav",
    ):
        with pytest.raises(ValueError):
            server._validate_public_url(url)


def test_stage_voice_url_rejects_private_address(monkeypatch):
    def _mock_getaddrinfo(host, port, type=0):
        return [(socket.AF_INET, socket.SOCK_STREAM, 6, "", ("127.0.0.1", port))]

    monkeypatch.setattr(server.socket, "getaddrinfo", _mock_getaddrinfo)
    monkeypatch.delenv("SONUS_API_KEY", raising=False)

    client = TestClient(server.app)
    r = client.post("/voice/stage/url", json={"url": "http://internal.test/voice.wav"})
    assert r.status_code == 422
    assert "disallowed" in r.json()["detail"].lower()


def test_redirect_handler_rechecks_target_url(monkeypatch):
    def _mock_getaddrinfo(host, port, type=0):
        ip = "93.184.216.34" if host == "public.example" else "127.0.0.1"
        return [(socket.AF_INET, socket.SOCK_STREAM, 6, "", (ip, port))]

    monkeypatch.setattr(server.socket, "getaddrinfo", _mock_getaddrinfo)
    handler = server._SafeRedirectHandler()
    req = server.urllib.request.Request("http://public.example/audio.wav")

    with pytest.raises(ValueError):
        handler.redirect_request(req, None, 302, "Found", {}, "http://127.0.0.1/secret.wav")
