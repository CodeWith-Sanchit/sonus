# Faster-Whisper Engine (STT)

Cross-platform speech-to-text transcription powered by [CTranslate2](https://github.com/SYSTRAN/faster-whisper). Runs on CPU and CUDA without MLX, making it the recommended STT engine for Linux, Windows, Docker, and cloud notebooks.

---

## Models

| Model ID | HuggingFace Repo | Size | Notes |
|---|---|---|---|
| `faster-whisper-tiny` | `Systran/faster-whisper-tiny` | ~75 MB | Fastest, lowest accuracy |
| `faster-whisper-base` | `Systran/faster-whisper-base` | ~150 MB | Balanced default for quick checks |
| `faster-whisper-small` | `Systran/faster-whisper-small` | ~500 MB | Good accuracy on CPU |
| `faster-whisper-medium` | `Systran/faster-whisper-medium` | ~1.5 GB | Higher accuracy, slower on CPU |
| `faster-whisper-large-v3` | `Systran/faster-whisper-large-v3` | ~3 GB | Best accuracy, best with GPU |

---

## Requirements

```bash
pip install faster-whisper
```

- Cross-platform (`mlx_required: false`) — works on Linux, macOS, Windows, and Docker.
- Automatically selects device and quantization via `device="auto"` and `compute_type="auto"`.

---

## Download

```bash
hf download Systran/faster-whisper-base --local-dir models/faster-whisper/base
```

Replace `base` with `tiny`, `small`, `medium`, or `large-v3`. Both `models/faster-whisper/<size>/` and `models/faster-whisper/faster-whisper-<size>/` are detected locally; if not downloaded, the engine falls back to the HuggingFace repo ID.

---

## Usage

### OpenAI-compatible transcription endpoint

```bash
curl -X POST http://localhost:8000/v1/audio/transcriptions \
  -F "file=@speech.mp3" \
  -F "model=faster-whisper-base" \
  -F "language=en" \
  -F "temperature=0.0"
```

### Response

```json
{
  "text": "Hello world, this was transcribed locally.",
  "segments": [
    {
      "id": 0,
      "start": 0.0,
      "end": 2.4,
      "text": "Hello world, this was transcribed locally."
    }
  ],
  "detected_language": "en"
}
```

### Parameters

| Field | Required | Notes |
|---|---|---|
| `file` | **Yes** | Audio file to transcribe |
| `model` | **Yes** | One of the `faster-whisper-*` model IDs above |
| `language` | No | Optional ISO language code (auto-detected if omitted) |
| `temperature` | No | Sampling temperature (default `0.0`) |

---

## Notes

- Uses `beam_size=5` during decoding.
- Listed in `GET /v1/stt/models` as `available: true` when both `faster-whisper` is installed and the local model directory exists under `models/faster-whisper/`.
