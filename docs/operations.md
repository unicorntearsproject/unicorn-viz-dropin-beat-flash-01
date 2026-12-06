# beat-flash-01 Operations

Owner: Drop-in Maintainers
Status: active
Last updated: 2026-12-06

## Purpose

Flash the frame on detected beats as a safety-governed, BPM-locked strobe.

## Lifecycle

- Loaded by `app.py` during GL setup (after color-grade) when present.
- Registered as the `beat_flash` subsystem + key handler.
- Advanced each frame via `update(dt, audio)` (arms flashes on beats);
  rendered via `App._apply_post_chain` when `is_active()` is true.
- Released via `destroy()` at shutdown.

## Live operation

The strobe is off by default.  Toggle it, cycle the mode (full → edge →
pulse) and nudge the brightness ceiling (still hard-capped) from the
hotkeys listed in the in-app help overlay (`H`; the drop-in's
`HELP_ENTRIES` is the only place they are documented) or from the Beat
Flash panel on the Control Room FX page.

## Safety

The `FlashGovernor` enforces ≤ 3 Hz, capped brightness, and non-overlapping
flashes. These ceilings are absolute and cannot be exceeded by config or any
control surface. When toggled off the envelope is reset immediately.

The governor limits this pass only.  The app-wide 3 Hz budget shared with
every other full-frame flash source is core's
`vj_api.request_full_frame_flash`, which the governor asks before arming
each flash; flashes drawn by other effects or overlays that do not ask it
are outside both.
