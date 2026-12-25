import logging
import os
import time
import warnings

import numpy as np
import soundfile as sf

warnings.filterwarnings("ignore", category=UserWarning)
warnings.filterwarnings("ignore", category=FutureWarning)

os.environ.setdefault("PYTORCH_ENABLE_MPS_FALLBACK", "1")

logger = logging.getLogger("tangoflux")

_TANGOFLUX_AVAILABLE = False
try:
    import sys
    import types

    import torch

    # tangoflux imports `datasets.{load_dataset, Audio}` at module top level even though
    # inference never uses it. Newer `datasets` requires huggingface_hub >= 2.0 which
    # conflicts with transformers/diffusers; stub it temporarily if unimportable.
    _stubbed_datasets = False
    if "datasets" not in sys.modules:
        try:
            import datasets  # noqa: F401
        except Exception:
            _stub = types.ModuleType("datasets")
            _stub.load_dataset = None  # type: ignore[attr-defined]
            _stub.Audio = None  # type: ignore[attr-defined]
            sys.modules["datasets"] = _stub
            _stubbed_datasets = True

    try:
        from tangoflux import TangoFluxInference
    finally:
        if _stubbed_datasets:
            sys.modules.pop("datasets", None)

    _TANGOFLUX_AVAILABLE = True
except ImportError:
    pass

try:
    from fastapi import HTTPException
except ImportError as exc:
    raise ImportError("fastapi is not installed. Run: pip install -r requirements.txt") from exc

from src.cache import ModelCache
from src.utils import clean_memory, convert_to_wav_24k, model_path

from .base import BaseEngine, register

MODELS_DIR = os.path.join(os.getcwd(), "models", "tangoflux")

_MODELS: dict[str, dict] = {
    "tangoflux": {
        "hf": "declare-lab/TangoFlux",
        "name": "TangoFlux",
        "description": (
            "Flow-matching text-to-audio / SFX generator (44.1 kHz, up to 30 s; "
            "downloads ~3 GB flan-t5-large cache on first run)"
        ),
        "size": "3.8 GB",
        "capabilities": ["text_to_sfx", "text_to_music"],
    },
}

_TANGOFLUX_SAMPLE_RATE = 44100

_DEFAULT_DURATION = 10.0
_MAX_DURATION = 30.0
_MIN_DURATION = 1.0
_DEFAULT_STEPS = 50

_install_commands: dict[str, list[str]] = {
    "tangoflux": [
        "venv/bin/python -m pip install --no-deps git+https://github.com/declare-lab/TangoFlux.git",
        "hf download declare-lab/TangoFlux --local-dir models/tangoflux/tangoflux",
    ],
}

_model_cache: ModelCache = ModelCache(ttl=120, tag="tangoflux")


def _get_device() -> str:
    if not _TANGOFLUX_AVAILABLE:
        return "cpu"
    if torch.cuda.is_available():
        return "cuda"
    if torch.backends.mps.is_available():
        return "mps"
    return "cpu"


def _load_model(resolved_path: str) -> "TangoFluxInference":
    import json

    device = _get_device()
    dtype = torch.float16 if device in ("mps", "cuda") else torch.float32
    logger.info("Loading TangoFlux model from %s on %s (%s)", resolved_path, device, dtype)
    if os.path.isdir(resolved_path):
        from diffusers import AutoencoderOobleck
        from safetensors.torch import load_file
        from tangoflux.model import TangoFlux

        instance = object.__new__(TangoFluxInference)
        clean_memory()

        instance.vae = AutoencoderOobleck()
        vae_weights = load_file(os.path.join(resolved_path, "vae.safetensors"))
        instance.vae.load_state_dict(vae_weights, assign=True)
        del vae_weights
        instance.vae.to(device=device, dtype=dtype)
        clean_memory()

        with open(os.path.join(resolved_path, "config.json"), encoding="utf-8") as f:
            config = json.load(f)
        instance.model = TangoFlux(config)
        weights = load_file(os.path.join(resolved_path, "tangoflux.safetensors"))
        instance.model.load_state_dict(weights, strict=False, assign=True)
        del weights
        instance.model.to(device=device, dtype=dtype)
        # tangoflux/model.py creates float32 noise latents inside inference_flow();
        # cast inputs to match transformer dtype to avoid MPS mixed-dtype matmul crash.
        if dtype != torch.float32:

            def _cast_inputs(_mod, args, kwargs):
                new_args = tuple(
                    a.to(dtype) if torch.is_tensor(a) and a.is_floating_point() else a
                    for a in args
                )
                new_kwargs = {
                    k: (v.to(dtype) if torch.is_tensor(v) and v.is_floating_point() else v)
                    for k, v in kwargs.items()
                }
                return new_args, new_kwargs

            instance.model.transformer.register_forward_pre_hook(_cast_inputs, with_kwargs=True)
        clean_memory()
        return instance
    return TangoFluxInference(name=resolved_path, device=device)


def _resolve_model_dir(model_key: str) -> str | None:
    for candidate in (model_path(MODELS_DIR, model_key), MODELS_DIR):
        if not candidate:
            continue
        if (
            os.path.isfile(os.path.join(candidate, "tangoflux.safetensors"))
            and os.path.isfile(os.path.join(candidate, "vae.safetensors"))
            and os.path.isfile(os.path.join(candidate, "config.json"))
        ):
            return candidate
    return None


@register
class TangoFluxEngine(BaseEngine):
    @property
    def engine_name(self) -> str:
        return "tangoflux"

    def claims(self, model: str) -> bool:
        return model in _MODELS

    def list_models(self) -> list[dict]:
        return [
            {
                "id": model_key,
                "name": _MODELS[model_key]["name"],
                "engine": "tangoflux",
                "model": model_key,
                "mode": "generation",
                "capabilities": _MODELS[model_key]["capabilities"],
                "description": _MODELS[model_key]["description"],
                "size": _MODELS[model_key]["size"],
                "available": (
                    _resolve_model_dir(model_key) is not None and _TANGOFLUX_AVAILABLE
                ),
                "mlx_required": False,
                "voices": {},
                "languages": ["en"],
                "install": {
                    "source": "HuggingFace",
                    "url": f"https://huggingface.co/{_MODELS[model_key]['hf']}",
                    "commands": _install_commands[model_key],
                },
            }
            for model_key in _MODELS
        ]

    def list_voices(self) -> dict:
        return {}

    def validate(self, request: dict) -> None:
        model_key = request["model"]
        if model_key not in _MODELS:
            raise HTTPException(
                status_code=422,
                detail=f"Unknown model '{model_key}'. Valid: {sorted(_MODELS)}",
            )

        text = request.get("text") or ""
        if not text.strip():
            raise HTTPException(
                status_code=422,
                detail="'input' (text prompt) is required for audio generation",
            )

        duration = request.get("duration", _DEFAULT_DURATION)
        if not (_MIN_DURATION <= duration <= _MAX_DURATION):
            raise HTTPException(
                status_code=422,
                detail=(
                    f"Duration must be between {_MIN_DURATION}s "
                    f"and {_MAX_DURATION}s (got {duration}s)"
                ),
            )

        steps = request.get("num_inference_steps", _DEFAULT_STEPS)
        if not (1 <= steps <= 100):
            raise HTTPException(
                status_code=422,
                detail="num_inference_steps must be between 1 and 100",
            )

    def generate(self, request: dict, tmp_dir: str) -> str:
        if not _TANGOFLUX_AVAILABLE:
            raise HTTPException(
                status_code=422,
                detail=(
                    "TangoFlux engine requires the tangoflux package. "
                    "Run: pip install git+https://github.com/declare-lab/TangoFlux.git"
                ),
            )

        model_key = request["model"]
        text = request["text"]
        duration = int(round(request.get("duration", _DEFAULT_DURATION)))
        duration = max(int(_MIN_DURATION), min(int(_MAX_DURATION), duration))
        steps = int(request.get("num_inference_steps", _DEFAULT_STEPS))
        req_id = request.get("req_id", "")

        resolved = _resolve_model_dir(model_key)
        if not resolved:
            resolved = _MODELS[model_key]["hf"]
            logger.info("model_not_found_locally model=%s fallback=%s", model_key, resolved)

        t0 = time.time()

        try:
            model = _model_cache.get_or_load(
                model_key,
                lambda: _load_model(resolved),
            )
        except HTTPException:
            raise
        except Exception as e:
            logger.error("model_load_failed req_id=%s model=%s: %s", req_id, model_key, e)
            raise HTTPException(
                status_code=500,
                detail=(
                    f"Model load failed: {e}. "
                    "Ensure tangoflux is installed and model is downloaded."
                ),
            )

        clean_memory()

        try:
            audio = model.generate(text, steps=steps, duration=duration)
        except Exception as e:
            logger.error("generation_failed req_id=%s model=%s: %s", req_id, model_key, e)
            raise HTTPException(status_code=500, detail=f"Generation failed: {e}")

        _model_cache.touch()

        if torch.is_tensor(audio):
            audio_np = audio.detach().float().cpu().numpy()
        else:
            audio_np = np.asarray(audio, dtype=np.float32)

        channels = 1
        if audio_np.ndim == 2:
            # TangoFlux returns (channels, samples); soundfile expects (samples, channels)
            if audio_np.shape[0] in (1, 2) and audio_np.shape[1] > audio_np.shape[0]:
                audio_np = audio_np.T
            if audio_np.shape[1] == 1:
                audio_np = audio_np.squeeze(axis=1)
            else:
                channels = audio_np.shape[1]

        wav_path = os.path.join(tmp_dir, "audio_000.wav")
        sf.write(wav_path, audio_np, _TANGOFLUX_SAMPLE_RATE)

        raw_path = os.path.join(tmp_dir, "audio_raw.wav")
        os.rename(wav_path, raw_path)

        if not convert_to_wav_24k(raw_path, wav_path, channels=channels):
            raise HTTPException(
                status_code=500,
                detail="Failed to convert TangoFlux output to 24kHz WAV",
            )

        elapsed = time.time() - t0
        logger.info(
            "req_id=%s model=%s duration=%ds steps=%d elapsed=%.2fs",
            req_id,
            model_key,
            duration,
            steps,
            elapsed,
        )

        if not os.path.exists(wav_path):
            raise HTTPException(status_code=500, detail="Generation produced no output file")

        return wav_path
