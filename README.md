# beat-flash-01 — BPM-Locked Strobe (Safety-Governed)

**Version 0.10.3**


A global post-FX pass that flashes the frame on detected beats, drawn after
any colour grade and before video-postfx layers in the post chain. Loaded by
default, but **inactive at boot** (`start_enabled = false`) for
photosensitivity safety — the operator opts in with the toggle hotkey or
`start_enabled = true`.

## Safety first

All timing and intensity limits live in a GL-free `FlashGovernor` that hard-caps
the strobe regardless of config or external control:

- **≤ 3 Hz** flash rate (WCAG 2.x / ITU-R BT.1702 general-flash threshold).
  Beats faster than the cap are dropped.
- **Capped brightness** (≤ 0.8) so a flash never fully whites out the frame:
  in every mode a flash closes at most `max_brightness` of each pixel's gap
  to white.
- **Non-overlapping flashes** — flash duration is clamped below the minimum
  inter-flash interval.

These ceilings cannot be raised via config, OSC, or MIDI.  The governor
also asks core's app-wide flash budget (`vj_api.request_full_frame_flash`)
before each flash; full-frame flashes from other sources that do not ask it
are outside both limits.

## Controls

Toggle, mode cycle and brightness up/down hotkeys are listed in the in-app
help overlay (`H`); `HELP_ENTRIES` in `beat_flash_controller.py` is their
single source.  The same verbs are on the Control Room FX page.

## Configuration

```toml
[beat_flash]
enabled = true          # load the drop-in (default true)
start_enabled = false   # OFF at boot (photosensitivity); toggle hotkey / set true
max_hz = 3.0            # hard-capped at 3.0 for safety
max_brightness = 0.78   # hard-capped at 0.8
flash_duration = 0.22   # seconds; clamped below the min inter-flash interval
beat_division = 1       # flash every Nth beat
mode = "full"           # full | edge | pulse
color = [1.0, 1.0, 1.0] # flash colour (RGB 0–1)
beat_threshold = 0.45   # beat signal rising-edge threshold
```

## Modes

- **full** — full-frame screen-blend flash.
- **edge** — flash weighted to the frame border (vignette strobe).
- **pulse** — brief overall brightness lift.

## Integration

Runs through `App._apply_post_chain` (postfx → color-grade → **beat-flash** →
video-postfx).
Timing is advanced on the main thread via `update(dt, audio)`; `apply` renders
the current governed level. Registered as the `beat_flash` subsystem.

## Dependencies

Core only: `moderngl`, `numpy`. No new dependencies.

See `docs/` for operations, configuration, integration, and troubleshooting.

## Changelog

- **0.10.3** — `destroy()` releases each GL object under its own guard, so one failed release no longer leaves the others allocated.
- **0.10.2** — The strobe draws on core's app-wide full-frame flash budget (`vj_api.request_full_frame_flash`), so it and effects that flash the whole frame share one 3 Hz ceiling instead of each having their own. On a core without that API the governor's own cap applies as before.
- **0.10.1** — The brightness cap now bounds the picture, not just the flash level: in every mode a flash closes at most `max_brightness` (≤ 0.8) of each pixel's gap to white, so full and pulse no longer white out mid-tones (full mode at the default 0.78: mid-gray 128 → 227, was 255; black → 199, was 235). `max_hz` above 3 now logs a warning and is clamped to 3.0 instead of stopping the app at startup.
- **0.10.0** — Control Room panel (P1 of `docs/planning/control-room-drop-in-integration-plan-2026-09-05.md`): registered on the shared **FX** page from `set_vj_api()` — mode, max Hz, live level and brightness meters, TOGGLE / MODE / − / + buttons calling the same `toggle()` / `cycle_mode()` / `adjust_brightness()` as the `Ctrl+Shift+Alt+B/N/-/=` hotkeys and flashing the same text. Unregistered in `destroy()`.
- **0.9.0** — Stronger shipped defaults: `max_brightness` `0.7` → `0.78`
  (closer to the 0.8 safety ceiling) and `flash_duration` `0.12` → `0.22`
  seconds (longer hold, still well under the non-overlap clamp). The flash
  now reads as a clearly punchier hit on a typical beat instead of a token
  bump; `max_hz`, `beat_division`, and `mode` were already at their
  strongest useful settings (3.0 Hz cap, every beat, full-frame) so those
  were left untouched. All values remain fully overridable via
  `[beat_flash]` in `config.toml`.
- **0.8.0** — initial versioned release.
