import sys
import types

from anonymization.engines.gpu_support import detect_thinc_gpu_support


def _install_fake_thinc(util_obj):
    fake_thinc = types.ModuleType("thinc")
    fake_thinc.util = util_obj
    sys.modules["thinc"] = fake_thinc


def test_detect_thinc_gpu_support_when_has_gpu_callable(monkeypatch) -> None:
    monkeypatch.setitem(sys.modules, "thinc", None)
    _install_fake_thinc(types.SimpleNamespace(has_gpu=lambda: True))
    assert detect_thinc_gpu_support() is True


def test_detect_thinc_gpu_support_when_has_gpu_boolean(monkeypatch) -> None:
    monkeypatch.setitem(sys.modules, "thinc", None)
    _install_fake_thinc(types.SimpleNamespace(has_gpu=False))
    assert detect_thinc_gpu_support() is False
