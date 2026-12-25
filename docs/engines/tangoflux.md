# TangoFlux Engine

Fast flow-matching text-to-audio and sound-effects generation at 44.1 kHz (up to 30 s). Modern, higher-fidelity alternative to AudioLDM for SFX, ambience, and short audio clips.

## Model

| Model Key | HF Repo | Size | Capabilities |
|---|---|---|---|
| `tangoflux` | `declare-lab/TangoFlux` | ~2.1 GB | text-to-sfx, text-to-music |

## Install Dependencies

Use `--no-deps` so pip does not fail on TangoFlux's pinned `torch==2.4.0` requirement (no wheels on Python 3.13) or overwrite Sonus's pinned `huggingface-hub==1.3.4`.

```bash
venv/bin/python -m pip install --no-deps git+https://github.com/declare-lab/TangoFlux.git
```

> Do **not** install `datasets` — newer versions upgrade `huggingface-hub` to 2.x and break `transformers`/`diffusers`. Sonus automatically stubs the unused top-level `datasets` import at load time.

## Download

```bash
hf download declare-lab/TangoFlux --local-dir models/tangoflux/tangoflux
```

*(Both `models/tangoflux/` and `models/tangoflux/tangoflux/` are detected as long as `tangoflux.safetensors`, `vae.safetensors`, and `config.json` are present.)*

## Usage

```bash
curl -X POST http://localhost:8000/v1/audio/speech \
  -H "Content-Type: application/json" \
  -d '{"model":"tangoflux","input":"Hammer slowly hitting a wooden table","voice":"default","duration":10}' \
  --output sfx.wav
```

## Parameters

| Parameter | Type | Default | Range | Description |
|---|---|---|---|---|
| `duration` | float | 10.0 | 1–30 s | Output duration in seconds |
| `num_inference_steps` | int | 50 | 1–100 | Flow-matching steps. 25 is faster; 50 is recommended. |

## Notes

- Native sample rate is 44.1 kHz, converted to 24 kHz WAV by Sonus.
- Only reported as available in **Manage Models** when both `tangoflux` is installed and weights (`tangoflux.safetensors`, `vae.safetensors`, `config.json`) exist locally.
- Remove the `models/tangoflux/` folder (or click **Remove** in Manage Models) to discard weights while keeping other engines intact.
- If `pip` ever reports `externally-managed-environment` with `(venv)` active, invoke it via `venv/bin/python -m pip ...` (fixes stale venv script shebangs).
