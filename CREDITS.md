# Credits for reused code

This file records third-party code reused (copied or ported) into this repository, so the
authorship is visible next to the files that reuse it. Licenses and pinned commits are in
[THIRD_PARTY.md](THIRD_PARTY.md) and [NOTICE](NOTICE); the community (code and help) is in
[CONTRIBUTORS.md](CONTRIBUTORS.md).

## DJI Goggles N3 PC-screen path

- **nitinbngowda / OpenN3Display** — <https://github.com/nitinbngowda/OpenN3Display> —
  GPL-3.0-or-later (commit `a5dc3e0`, v0.6.3). This is the user-confirmed project for showing a
  PC screen on the DJI Goggles N3, on firmware `01.00.0900`.
  - `orchestrator/n3_screen.py` (lane 187-n3-whole) ports OpenN3Display's whole PC-screen chain,
    step for step: `src/openn3display/stream_checks.py` (the ordered checks usb/adb/compat/analog/
    encoder/network), `src/openn3display/device.py` (session ADB, push the receiver with the SHA-256
    gate, stop the DJI screen, launch the receiver, wait for LISTEN, the driverless USB-ADB forward,
    restore the DJI screen) and `src/openn3display/streamer.py` (the H.264 Annex-B helpers `AUD`/
    `analyze_au`/`split_aus`, the `[u32 LE length][AU]` wire framing, the low-latency FFmpeg command
    line `build_ffmpeg_cmd`, and the capture -> frame -> send loop). It prefers the usb-adb
    "Plug and play" transport (no static IP, no Administrator). `orchestrator/n3_video0.py` is the
    earlier, superseded port of `streamer.py` and the device steps.
  - `goggles-mods/dist-n3-video0/n3_video0_rx` is OpenN3Display's standalone receiver
    (`device/prebuilt/n3_video0_rx`, SHA-256 `e782bdf8…0689`), **rebuilt by us from source byte for
    byte** (NDK r26b, `goggles-mods/dist-n3-video0/build.sh`); no binary is taken from their repo.
    Corresponding GPL source sits next to it in `goggles-mods/dist-n3-video0/src/` (OpenN3Display
    `device/video0-rx/n3_video0_rx.c`, `v0_link.h`, `v0_rx_serve.h` at the pinned commit). We push
    it to our own folder `/data/local/tmp/shramko-n3/` (never their `odji`, so a separately
    installed OpenN3Display is untouched) with zero `/vendor` or `/system` writes, nothing at boot.
