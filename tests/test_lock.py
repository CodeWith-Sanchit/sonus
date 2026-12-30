import asyncio
import os
import threading
import time
import wave

import httpx
import pytest

import server


def _write_tiny_wav(path: str, sample_rate: int = 24000, frames: int = 240) -> None:
    with wave.open(path, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(b"\x00\x00" * frames)


class FakeTTSEngine:
    engine_name = "fake"

    def __init__(self, delay: float = 0.08, fail_once: bool = False):
        self.delay = delay
        self.fail_once = fail_once
        self._lock = threading.Lock()
        self.active = 0
        self.max_active = 0
        self.calls = 0

    def claims(self, model: str) -> bool:
        return model == "fake-model"

    def list_models(self) -> list[dict]:
        return [
            {
                "id": "fake-tts",
                "name": "Fake TTS",
                "engine": self.engine_name,
                "model": "fake-model",
                "mode": "speaker",
                "capabilities": ["speaker"],
                "available": True,
                "voices": {},
                "languages": ["en"],
            }
        ]

    def list_voices(self) -> dict:
        return {"en": ["fake_voice"]}

    def validate(self, req: dict) -> None:
        return None

    def generate(self, req: dict, out_dir: str) -> str:
        with self._lock:
            self.calls += 1
            self.active += 1
            self.max_active = max(self.max_active, self.active)
            should_fail = self.fail_once and self.calls == 1
        try:
            time.sleep(self.delay)
            if should_fail:
                raise RuntimeError("boom")
            out_path = os.path.join(out_dir, "out.wav")
            _write_tiny_wav(out_path)
            return out_path
        finally:
            with self._lock:
                self.active -= 1


class FakeSTTEngine:
    engine_name = "fake_stt"

    def __init__(self, shared_tracker: FakeTTSEngine, delay: float = 0.08):
        self.tracker = shared_tracker
        self.delay = delay

    def claims(self, model: str) -> bool:
        return model == "fake-stt"

    def list_models(self) -> list[dict]:
        return [
            {
                "id": "fake-stt",
                "engine": self.engine_name,
                "model": "fake-stt",
                "available": True,
            }
        ]

    def validate(self, req: dict) -> None:
        return None

    def transcribe(self, path: str, model: str, language: str | None, temperature: float) -> dict:
        with self.tracker._lock:
            self.tracker.active += 1
            self.tracker.max_active = max(self.tracker.max_active, self.tracker.active)
        try:
            time.sleep(self.delay)
            return {"text": "ok"}
        finally:
            with self.tracker._lock:
                self.tracker.active -= 1


@pytest.fixture
def patched_postprocess(monkeypatch):
    monkeypatch.setattr(server, "normalize_loudness", lambda path: None)
    monkeypatch.setattr(server, "trim_silence", lambda path: None)
    monkeypatch.setattr(server, "get_audio_duration", lambda path: 0.1)


def test_concurrent_speech_requests_are_serialized(monkeypatch, patched_postprocess):
    fake = FakeTTSEngine(delay=0.06)
    monkeypatch.setattr(server, "TTS_ENGINES", [fake])
    server._tts_semaphore = asyncio.Semaphore(1)

    async def _run():
        transport = httpx.ASGITransport(app=server.app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            tasks = [
                client.post(
                    "/v1/audio/speech",
                    json={
                        "model": "fake-tts",
                        "input": f"hello {i}",
                        "voice": "fake_voice",
                        "response_format": "wav",
                    },
                    headers={"x-auto-ssml": "false"},
                )
                for i in range(4)
            ]
            return await asyncio.gather(*tasks)

    responses = asyncio.run(_run())
    assert all(r.status_code == 200 for r in responses)
    assert fake.calls == 4
    assert fake.max_active == 1


def test_failed_request_releases_lock(monkeypatch, patched_postprocess):
    fake = FakeTTSEngine(delay=0.02, fail_once=True)
    monkeypatch.setattr(server, "TTS_ENGINES", [fake])
    server._tts_semaphore = asyncio.Semaphore(1)

    async def _run():
        transport = httpx.ASGITransport(app=server.app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            payload = {
                "model": "fake-tts",
                "input": "hello",
                "voice": "fake_voice",
                "response_format": "wav",
            }
            r1 = await client.post(
                "/v1/audio/speech", json=payload, headers={"x-auto-ssml": "false"}
            )
            r2 = await client.post(
                "/v1/audio/speech", json=payload, headers={"x-auto-ssml": "false"}
            )
            return r1, r2

    r1, r2 = asyncio.run(_run())
    assert r1.status_code == 500
    assert r2.status_code == 200
    assert fake.max_active == 1


def test_tts_and_stt_share_lock(monkeypatch, patched_postprocess, tmp_path):
    fake_tts = FakeTTSEngine(delay=0.06)
    fake_stt = FakeSTTEngine(fake_tts, delay=0.06)
    monkeypatch.setattr(server, "TTS_ENGINES", [fake_tts])
    monkeypatch.setattr(server, "STT_ENGINES", [fake_stt])
    server._tts_semaphore = asyncio.Semaphore(1)

    wav = tmp_path / "sample.wav"
    _write_tiny_wav(str(wav))
    wav_bytes = wav.read_bytes()

    async def _run():
        transport = httpx.ASGITransport(app=server.app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            t1 = client.post(
                "/v1/audio/speech",
                json={
                    "model": "fake-tts",
                    "input": "hello",
                    "voice": "fake_voice",
                    "response_format": "wav",
                },
                headers={"x-auto-ssml": "false"},
            )
            t2 = client.post(
                "/v1/audio/transcriptions",
                data={"model": "fake-stt"},
                files={"file": ("sample.wav", wav_bytes, "audio/wav")},
            )
            return await asyncio.gather(t1, t2)

    r1, r2 = asyncio.run(_run())
    assert r1.status_code == 200
    assert r2.status_code == 200
    assert fake_tts.max_active == 1
