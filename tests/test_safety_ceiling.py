"""Regression tests for the 2026-11-27 audit P2-1 and P2-2 (beat-flash-01).

P2-1: the brightness cap must bound the rendered output, not only the
governor level.  At the peak of a flash, in every mode, a pixel may move at
most ``max_brightness`` of its gap to white, so nothing short of white becomes
white.  Measured offscreen on flat gray sources.

P2-2: ``max_hz`` above 3 is clamped with a warning, not a fatal validation
error (core refuses to start on any validator message).
"""
from __future__ import annotations

import importlib.util
import logging
import sys
import types
from pathlib import Path

import numpy as np
import pytest

_ROOT = Path(__file__).resolve().parents[1]


def _load(name: str, file: str) -> types.ModuleType:
    spec = importlib.util.spec_from_file_location(name, _ROOT / file)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


ctrl_mod = _load('beat_flash_controller_ceiling_test', 'beat_flash_controller.py')
validator = _load('beat_flash_validator_ceiling_test', 'config_validator.py')

_SIZE = 16
_SOURCES = (0, 64, 92, 128, 191, 230)


@pytest.fixture(scope='module')
def ctx():
    moderngl = pytest.importorskip('moderngl')
    try:
        c = moderngl.create_standalone_context(require=330, backend='egl')
    except Exception as exc:  # pragma: no cover - environment dependent
        pytest.skip(f'no headless GL context: {exc}')
    yield c
    c.release()


def _peak_output(ctx, mode: str, brightness: float, src_value: int) -> np.ndarray:
    """Render one peak-flash frame over a flat ``src_value`` gray source."""
    c = ctrl_mod.BeatFlashController(
        ctx, _SIZE, _SIZE,
        {'start_enabled': True, 'mode': mode, 'max_brightness': brightness},
    )
    try:
        c.update(1e-6, types.SimpleNamespace(beat=1.0))
        assert c.is_active()
        data = np.full((_SIZE, _SIZE, 4), src_value, dtype=np.uint8)
        data[..., 3] = 255
        src = ctx.texture((_SIZE, _SIZE), 4, data.tobytes())
        dst_tex = ctx.texture((_SIZE, _SIZE), 4)
        dst = ctx.framebuffer(color_attachments=[dst_tex])
        try:
            assert c.apply(src, dst, 0.0, 0.0, 0.0, 0.0, 0.0)
            out = np.frombuffer(dst.read(components=3), dtype=np.uint8)
            return out.reshape(_SIZE, _SIZE, 3).astype(np.int32)
        finally:
            dst.release()
            dst_tex.release()
            src.release()
    finally:
        c.destroy()


@pytest.mark.parametrize('mode', ['full', 'edge', 'pulse'])
@pytest.mark.parametrize('brightness', [0.78, 0.8])
def test_peak_flash_never_whites_out(ctx, mode: str, brightness: float) -> None:
    for s in _SOURCES:
        out = _peak_output(ctx, mode, brightness, s)
        ceiling = s + (255 - s) * brightness
        assert out.max() <= ceiling + 1.5, (mode, brightness, s, int(out.max()))
        assert out.max() < 255, (mode, brightness, s)


def test_max_brightness_above_cap_is_still_bounded(ctx) -> None:
    """A requested brightness of 5 is clamped to 0.8, and so is the output."""
    out = _peak_output(ctx, 'full', 5.0, 128)
    assert out.max() <= 128 + 127 * 0.8 + 1.5


def test_max_hz_above_cap_is_a_warning_not_an_error(caplog) -> None:
    with caplog.at_level(logging.WARNING):
        errors = validator.validate_config({'beat_flash': {'max_hz': 5.0}})
    assert errors == []
    assert any('max_hz' in r.getMessage() for r in caplog.records)


def test_max_hz_above_cap_still_clamps_to_three() -> None:
    gov_mod = sys.modules['beat_flash_governor']
    assert gov_mod.FlashGovernor(max_hz=5.0).max_hz == 3.0


def test_bad_types_are_still_errors() -> None:
    errors = validator.validate_config({'beat_flash': {'max_hz': 'fast'}})
    assert errors
