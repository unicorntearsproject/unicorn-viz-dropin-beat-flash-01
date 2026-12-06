"""Teardown regression for beat-flash-01 (audit 2026-11-27 P3-6).

Pure Python with fake GL objects: a failed release of the first object must
not leave the others allocated.
"""
from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

_MOD = Path(__file__).resolve().parents[1] / 'beat_flash_controller.py'
_spec = importlib.util.spec_from_file_location('beat_flash_controller_p3crfx', _MOD)
ctrl_mod = importlib.util.module_from_spec(_spec)
sys.modules[_spec.name] = ctrl_mod
_spec.loader.exec_module(ctrl_mod)


class _Fake:
    def __init__(self, fail: bool = False) -> None:
        self.fail = fail
        self.released = False

    def release(self) -> None:
        if self.fail:
            raise RuntimeError('release failed')
        self.released = True


def test_destroy_releases_the_rest_when_the_first_release_raises() -> None:
    c = object.__new__(ctrl_mod.BeatFlashController)
    c._vj_api = None
    c._vao = _Fake(fail=True)
    c._vbo = _Fake()
    c._prog = _Fake()
    c.destroy()
    assert c._vbo.released
    assert c._prog.released
