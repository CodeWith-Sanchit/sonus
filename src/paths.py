"""Single source of truth for where Sonus reads bundled files and stores data.

RESOURCE_DIR: read-only bundled files (static/, docs/, src/voice_descriptions.json).
DATA_DIR: writable data (models/, voices/, sfx/, presets/, outputs/).
"""

import os
import sys

_REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _is_frozen() -> bool:
    return bool(getattr(sys, "frozen", False))


def _resolve_resource_dir() -> str:
    if _is_frozen():
        return getattr(sys, "_MEIPASS", _REPO_ROOT)
    return _REPO_ROOT


def _user_data_dir() -> str:
    home = os.path.expanduser("~")
    if sys.platform == "darwin":
        return os.path.join(home, "Library", "Application Support", "Sonus")
    if sys.platform.startswith("win"):
        base = os.environ.get("APPDATA") or os.path.join(home, "AppData", "Roaming")
        return os.path.join(base, "Sonus")
    base = os.environ.get("XDG_DATA_HOME") or os.path.join(home, ".local", "share")
    return os.path.join(base, "sonus")


def _resolve_data_dir() -> str:
    override = os.environ.get("SONUS_HOME")
    if override:
        return os.path.abspath(os.path.expanduser(override))
    if not _is_frozen():
        return _REPO_ROOT
    return _user_data_dir()


RESOURCE_DIR = _resolve_resource_dir()
DATA_DIR = _resolve_data_dir()


def resource_path(*parts: str) -> str:
    return os.path.join(RESOURCE_DIR, *parts)


def _data_subdir(*parts: str) -> str:
    path = os.path.join(DATA_DIR, *parts)
    os.makedirs(path, exist_ok=True)
    return path


def models_dir() -> str:
    return _data_subdir("models")


def voices_dir() -> str:
    return _data_subdir("voices")


def sfx_dir() -> str:
    return _data_subdir("sfx")


def presets_dir() -> str:
    return _data_subdir("presets")


def outputs_dir() -> str:
    return _data_subdir("outputs")
