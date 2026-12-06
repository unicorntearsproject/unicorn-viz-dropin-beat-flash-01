"""The strobe asks the app-wide flash budget before arming a flash.

Regression test: beat-flash and effects that flash the whole frame each had
their own 3 Hz cap, so together they could exceed the ceiling.  The governor
now takes a ``permit`` callable (core's ``vj_api.request_full_frame_flash``).
"""
from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

_GOV = Path(__file__).resolve().parents[1] / 'governor.py'
_spec = importlib.util.spec_from_file_location('beat_flash_governor_budget_test', _GOV)
gov = importlib.util.module_from_spec(_spec)
sys.modules[_spec.name] = gov
_spec.loader.exec_module(gov)


def _beat(g, permit):
    """One rising beat edge followed by a low frame, far apart in time."""
    level = g.update(0.001, 1.0, permit=permit)
    g.update(1.0, 0.0, permit=permit)
    return level


def test_a_refused_permit_skips_the_flash() -> None:
    g = gov.FlashGovernor()
    assert _beat(g, lambda: False) == 0.0


def test_a_granted_permit_flashes_and_is_asked_once_per_flash() -> None:
    g = gov.FlashGovernor()
    asked: list[int] = []

    def permit() -> bool:
        asked.append(1)
        return True

    assert _beat(g, permit) > 0.0
    assert len(asked) == 1


def test_the_permit_is_not_consumed_while_the_own_cooldown_blocks() -> None:
    g = gov.FlashGovernor()
    asked: list[int] = []

    def permit() -> bool:
        asked.append(1)
        return True

    g.update(0.001, 1.0, permit=permit)       # arms, starts the cooldown
    g.update(0.001, 0.0, permit=permit)
    g.update(0.001, 1.0, permit=permit)       # inside the cooldown: not asked
    assert len(asked) == 1


def test_without_a_permit_the_governor_behaves_as_before() -> None:
    g = gov.FlashGovernor()
    assert _beat(g, None) > 0.0
