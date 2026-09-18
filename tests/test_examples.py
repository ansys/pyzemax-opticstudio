from __future__ import annotations

from contextlib import contextmanager
from pathlib import Path
import runpy
import sys
from types import ModuleType, SimpleNamespace

import pytest


EXAMPLES_DIR = Path(__file__).resolve().parents[1] / "examples"


class _ClosedStateMixin:
    def __init__(self, state: dict[str, bool]):
        object.__setattr__(self, "_state", state)

    def __getattribute__(self, name):
        if name not in {"_state", "__dict__", "__getattribute__", "__setattr__"}:
            state = object.__getattribute__(self, "_state")
            if state["closed"]:
                raise RuntimeError("System has been closed, and is now unusable.")
        return object.__getattribute__(self, name)

    def __setattr__(self, name, value):
        object.__getattribute__(self, "__dict__")[name] = value


class _FakeWavefrontOutput:
    def plot(self, **kwargs):
        return None


class _FakeAnalyses:
    def run_wavefront_map(self):
        return _FakeWavefrontOutput()


class _FakeDesign(_ClosedStateMixin):
    analyses = _FakeAnalyses()

    def infer_as(self, kind):
        return self


class _FakeViewer(_ClosedStateMixin):
    def __init__(self, state: dict[str, bool]):
        super().__init__(state)
        self._designs = [_FakeDesign(state), _FakeDesign(state)]

    def __len__(self):
        return len(self._designs)

    def __iter__(self):
        return iter(self._designs)

    def compare_design_images(self, *args, **kwargs):
        return None

    def compare_design_models(self, *args, **kwargs):
        return None


class _FakeOpticalSystem(_ClosedStateMixin):
    def convert_semi_diameters(self, mode):
        return None

    def global_search(self, duration):
        return _FakeViewer(object.__getattribute__(self, "_state"))

    def infer_as(self, kind):
        return self


class _FakeZOS(_ClosedStateMixin):
    def load(self, path):
        return _FakeOpticalSystem(object.__getattribute__(self, "_state"))


class _FakeLaunchZOS:
    def __init__(self):
        self._state = {"closed": False}

    def __enter__(self):
        return _FakeZOS(self._state)

    def __exit__(self, exc_type, exc, tb):
        self._state["closed"] = True
        return False


class _FakeAxes:
    pass


class _FakeAxesGrid(list):
    def flatten(self):
        return self


class _FakeFigure:
    def suptitle(self, *args, **kwargs):
        return None

    def sca(self, ax):
        return None


class _FakePyplot(ModuleType):
    def subplots(self, nrows, ncols, constrained_layout=True):
        return _FakeFigure(), _FakeAxesGrid(_FakeAxes() for _ in range(nrows * ncols))

    def show(self):
        return None


@contextmanager
def _fake_temp_log_level(level):
    yield


def _install_fake_modules(monkeypatch):
    pyplot = _FakePyplot("matplotlib.pyplot")
    matplotlib = ModuleType("matplotlib")
    matplotlib.pyplot = pyplot

    zmx = ModuleType("ansys.zemax.opticstudio")
    zmx.auto_configure = lambda: None
    zmx.launch_zos = _FakeLaunchZOS
    zmx.temp_log_level = _fake_temp_log_level
    zmx.SeqDrawXYFanRayTraceOptions = type("SeqDrawXYFanRayTraceOptions", (), {})
    zmx.LOGGER = SimpleNamespace(info=lambda *args, **kwargs: None)

    ansys = ModuleType("ansys")
    zemax = ModuleType("ansys.zemax")
    ansys.zemax = zemax
    zemax.opticstudio = zmx

    monkeypatch.setitem(sys.modules, "matplotlib", matplotlib)
    monkeypatch.setitem(sys.modules, "matplotlib.pyplot", pyplot)
    monkeypatch.setitem(sys.modules, "ansys", ansys)
    monkeypatch.setitem(sys.modules, "ansys.zemax", zemax)
    monkeypatch.setitem(sys.modules, "ansys.zemax.opticstudio", zmx)


def test_cell_phone_global_search_leaves_no_closed_zos_objects_in_globals(monkeypatch):
    _install_fake_modules(monkeypatch)

    namespace = runpy.run_path(str(EXAMPLES_DIR / "cell_phone_global_search.py"))

    class _FakeAnimation:
        pass

    for name, value in namespace.items():
        try:
            isinstance(value, _FakeAnimation)
        except RuntimeError as exc:  # pragma: no cover - exercised by the broken example behavior
            pytest.fail(f"Sphinx-gallery inspection hit a closed ZOS-backed global {name!r}: {exc}")

    assert namespace["zos"] is None
    assert namespace["opsys"] is None
    assert namespace["out"] is None
    assert namespace["design"] is None
