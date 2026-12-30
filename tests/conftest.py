import sys
import types

# Allow importing server.py in minimal CI environments without MLX/ONNX/PyTorch engine deps.
if "src.engines" not in sys.modules:
    fake_engines = types.ModuleType("src.engines")
    fake_engines.__path__ = []
    sys.modules["src.engines"] = fake_engines

    fake_engines_base = types.ModuleType("src.engines.base")
    fake_engines_base.discover = lambda: []
    fake_engines_base.register = lambda cls: cls
    sys.modules["src.engines.base"] = fake_engines_base

if "src.stt" not in sys.modules:
    fake_stt = types.ModuleType("src.stt")
    fake_stt.__path__ = []
    sys.modules["src.stt"] = fake_stt

    fake_stt_base = types.ModuleType("src.stt.base")
    fake_stt_base.discover = lambda: []
    fake_stt_base.register = lambda cls: cls
    sys.modules["src.stt.base"] = fake_stt_base
