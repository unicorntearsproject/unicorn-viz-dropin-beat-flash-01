"""Optional config validation for the beat-flash-01 drop-in.

Returned strings are fatal: core refuses to start on any of them, so only
malformed config (wrong types, unknown mode) is returned.  A ``max_hz`` above
the 3 Hz safety cap is not an error: the runtime governor clamps it to 3.0, and
this module logs one warning saying so.
"""
from __future__ import annotations

import logging
from typing import Any

log = logging.getLogger(__name__)

_NUMERIC = ('max_hz', 'max_brightness', 'flash_duration', 'beat_threshold')


def validate_config(config_data: dict[str, Any]) -> list[str]:
    """Validate the ``[beat_flash]`` section, returning any error strings."""
    errors: list[str] = []
    section = config_data.get('beat_flash')
    if section is None:
        return errors
    if not isinstance(section, dict):
        return ['[beat_flash] must be a table']

    for key in ('enabled', 'start_enabled'):
        if key in section and not isinstance(section[key], bool):
            errors.append(f'[beat_flash] {key} must be a boolean')

    for key in _NUMERIC:
        if key in section and not isinstance(section[key], (int, float)):
            errors.append(f'[beat_flash] {key} must be a number')

    if 'beat_division' in section and not isinstance(section['beat_division'], int):
        errors.append('[beat_flash] beat_division must be an integer')

    max_hz = section.get('max_hz')
    if isinstance(max_hz, (int, float)) and float(max_hz) > 3.0:
        # Not returned: core treats every message as fatal, and the governor
        # clamps the value safely on its own.
        log.warning(
            '[beat_flash] max_hz = %s exceeds the 3 Hz photosensitivity safety '
            'cap; it is clamped to 3.0', max_hz,
        )

    mode = section.get('mode')
    if mode is not None and str(mode).lower() not in ('full', 'edge', 'pulse'):
        errors.append("[beat_flash] mode must be one of: full, edge, pulse")

    return errors
