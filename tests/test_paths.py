import importlib
import os
import subprocess
import sys

import pytest

import src.paths as paths_module

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SUBDIRS = ["models", "voices", "sfx", "presets", "outputs"]


@pytest.fixture
def fresh(monkeypatch):
    monkeypatch.delenv("SONUS_HOME", raising=False)

    def load():
        return importlib.reload(paths_module)

    yield load
    monkeypatch.undo()
    importlib.reload(paths_module)


def test_default_is_repo_root(fresh):
    p = fresh()
    assert p.RESOURCE_DIR == REPO_ROOT
    assert p.DATA_DIR == REPO_ROOT


def test_sonus_home_moves_all_dirs(fresh, monkeypatch, tmp_path):
    monkeypatch.setenv("SONUS_HOME", str(tmp_path))
    p = fresh()
    assert p.DATA_DIR == str(tmp_path)
    got = [p.models_dir(), p.voices_dir(), p.sfx_dir(), p.presets_dir(), p.outputs_dir()]
    for name, path in zip(SUBDIRS, got):
        assert path == os.path.join(str(tmp_path), name)
        assert os.path.isdir(path)
    assert p.RESOURCE_DIR == REPO_ROOT


def test_resource_path(fresh):
    p = fresh()
    assert p.resource_path("static") == os.path.join(REPO_ROOT, "static")
    assert os.path.isdir(p.resource_path("docs"))


def test_frozen_resource_dir(fresh, monkeypatch, tmp_path):
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    monkeypatch.setattr(sys, "_MEIPASS", str(tmp_path / "bundle"), raising=False)
    monkeypatch.setattr(os.path, "expanduser", lambda p: str(tmp_path / "home"))
    p = fresh()
    assert p.RESOURCE_DIR == str(tmp_path / "bundle")


@pytest.mark.parametrize(
    "platform,expected",
    [
        ("darwin", ("Library", "Application Support", "Sonus")),
        ("win32", ("AppData", "Roaming", "Sonus")),
        ("linux", (".local", "share", "sonus")),
    ],
)
def test_frozen_data_dir_per_platform(fresh, monkeypatch, tmp_path, platform, expected):
    home = str(tmp_path / "home")
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    monkeypatch.setattr(sys, "_MEIPASS", str(tmp_path / "bundle"), raising=False)
    monkeypatch.setattr(sys, "platform", platform)
    monkeypatch.setattr(os.path, "expanduser", lambda p: home)
    monkeypatch.delenv("APPDATA", raising=False)
    monkeypatch.delenv("XDG_DATA_HOME", raising=False)
    p = fresh()
    assert p.DATA_DIR == os.path.join(home, *expected)


def test_frozen_env_overrides(fresh, monkeypatch, tmp_path):
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    monkeypatch.setattr(sys, "_MEIPASS", str(tmp_path), raising=False)
    monkeypatch.setattr(sys, "platform", "linux")
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path / "xdg"))
    assert fresh().DATA_DIR == os.path.join(str(tmp_path / "xdg"), "sonus")
    monkeypatch.setattr(sys, "platform", "win32")
    monkeypatch.setenv("APPDATA", str(tmp_path / "roam"))
    assert fresh().DATA_DIR == os.path.join(str(tmp_path / "roam"), "Sonus")


def test_independent_of_cwd(tmp_path):
    code = (
        "import src.paths as p;"
        "print(p.RESOURCE_DIR);print(p.DATA_DIR);print(p.resource_path('static'))"
    )
    env = {k: v for k, v in os.environ.items() if k != "SONUS_HOME"}
    env["PYTHONPATH"] = REPO_ROOT
    out = subprocess.run(
        [sys.executable, "-c", code],
        cwd=str(tmp_path),
        env=env,
        capture_output=True,
        text=True,
        check=True,
    ).stdout.split("\n")
    assert out[0] == REPO_ROOT
    assert out[1] == REPO_ROOT
    assert out[2] == os.path.join(REPO_ROOT, "static")


def test_utils_and_presets_use_paths(tmp_path):
    pytest.importorskip("fastapi")
    home = str(tmp_path / "x")
    code = (
        "import src.utils as u, src.presets as pr;"
        "print(u.MODELS_DIR);print(u.VOICES_DIR);print(u.SFX_DIR);print(pr.PRESETS_DIR)"
    )
    env = dict(os.environ, PYTHONPATH=REPO_ROOT, SONUS_HOME=home)
    out = subprocess.run(
        [sys.executable, "-c", code],
        cwd=str(tmp_path),
        env=env,
        capture_output=True,
        text=True,
        check=True,
    ).stdout.split("\n")[-5:-1]
    assert out == [os.path.join(home, d) for d in ("models", "voices", "sfx", "presets")]


def test_utils_dirs_follow_sonus_home(tmp_path):
    home = str(tmp_path / "y")
    code = "import src.utils as u;print(u.MODELS_DIR);print(u.VOICES_DIR);print(u.SFX_DIR)"
    env = dict(os.environ, PYTHONPATH=REPO_ROOT, SONUS_HOME=home)
    out = subprocess.run(
        [sys.executable, "-c", code],
        cwd=str(tmp_path),
        env=env,
        capture_output=True,
        text=True,
        check=True,
    ).stdout.split("\n")[-4:-1]
    assert out == [os.path.join(home, d) for d in ("models", "voices", "sfx")]
