# Lane 187-one-button

The one-button law (U:/.../.claude/skills/goggles/references/one-button.md, owner 23.12.2026):
the program never asks anyone to install anything or to do a manual step Windows/macOS
can do for them. This lane fixes the Windows part for Integra, Goggles 2 and N3, and builds
the guard that stops new violations.

Branch `lane/187-one-button` off `origin/train-187`. Keep out of lane/187-capture-rate
(eyepiece_pc.py / bridge pacing), lane/190-foreign-mods (deploy_goggles3.py,
tinkerglass_guard.py), lane/187-small (encoders, keyframes, n3_video0.py).

## Design (settled)

- Goggles 3 already binds Microsoft WinUSB itself when MI_04 has no driver
  (winpnp.bind_winusb, setup_winusb, reach_service_mode's NoDriver loop). Integra/Goggles 2
  and N3 must do the same on MI_04.
- goggles-bridge's own `ControlUsb` (upstream usb_transport.py) is libusb0-only on Windows:
  `_windows_backend` hash-checks DJI's libusb0_device.dll (5.0.0.7). So WinUSB cannot go
  through upstream; it goes through OUR goggles_usb.WinUsbLink, which already speaks bulk
  0x04/0x85 and is what the Goggles 3 path uses.
- Driver routing for the bridge inner transport (new `BridgeOpener` in bridge_goggles2.py):
  - MI_04 service `libusb0*` (DJI's driver, person installed it) -> upstream ControlUsb,
    byte for byte as today (control_opener). Never replaced.
  - MI_04 service `winusb` -> our WinUsbLink behind a thin adapter (WinUsbBridgeInner).
  - no driver -> the launcher binds WinUSB first (bridge_path, mirror of Goggles 3), then
    the open sees `winusb`.
  - any other driver the person installed -> never replaced; used if usable, else a
    bridge-specific message (no install request).
- The device-selection safety (one-device rule, --goggles choice, bus_name match) stays in
  check_pick/device_selector; BridgeOpener carries `.by_name` like ControlOpener and forwards
  it (DJI path) / passes it as `strict` (WinUSB path).
- GuardedTransport, TEMPLATES, 56,000-byte limit, the two identity stages: untouched.
- Screen safety: WinUsbLink.write now verifies the full byte count went out (short write =
  UsbGone), parity with upstream ControlUsb's short-write guard.
- Give-back: --restore-usb already removes WinUSB from MI_03..07; it must also be offered when
  DJI Assistant 2 cannot see the goggles. Not given back at every Stop (that would be a
  permission prompt each run).

## Status

- [x] S0 status file + plan (this commit)
- [x] S1 goggles_usb.WinUsbLink short-write guard (+ unit test, neg control)
- [x] S2 bridge_goggles2: BridgeOpener (DJI->upstream unchanged, WinUSB->WinUsbLink),
      driver_problem accepts WinUSB, wiring in run_bridge/ask_model_first (+ tests, neg control)
- [x] S3 launcher bridge_path: bind WinUSB on MI_04 when no driver (mirror Goggles 3), never
      replace a person's driver, never the ambiguous e3t device; refuse a non-bridge model as before (+ test)
- [ ] S4 (lead re-scope 23.12): DRIVER ONLY. n3_adb.open_link opens on every driver goggles_usb
      supports and binds WinUSB when there is none, no Zadig; refuse_usb stays before the first
      byte. Do NOT touch the N3 activation order, the network-address step, the receiver or
      n3_video0.py (lane 187-n3-whole replaces that chain with OpenN3Display's). Push S4, then S5-S9.
- [ ] S5 give-back: offer restore in the window when Assistant 2 cannot see the goggles; doc why not every Stop
- [ ] S6 texts: window, console, README, docs/FAQ.md, docs/n3-activation-test.md, docs/warnings.md
      -> no install/admin/by-hand/set-address request; frozen-build NO_CAPTURE_TEXT,
      NO_ENCODER_TEXT, "FFmpeg not found", AMD_DRIVER_TEXT carry no `winget install`
- [ ] S7 GUARD: test scanning every user-visible text (i18n, gui texts, console say/print,
      README, FAQ, warnings, n3-activation-test) for install/manual requests, allowlist with
      reason+owner, Mac Guidance.swift + Linux noted "1.9.0"; neg control on origin/main
- [ ] S8 tests for all driver states with fakes (DJI 5.x, DJI 4.x, libusb0, WinUSB, none,
      prompt declined, prompt timed out, re-plug mid-stream, two DJI, Goggles 3 named e3t on
      the Integra path); the DJI-driver start of an Integra must be unchanged
- [ ] S9 live scenario in this file (how to test the no-driver case on this PC without losing
      DJI's driver, how to get back, what is PASS, what must be filmed)

## Live scenario (S9 - to fill)

## Cost notes
