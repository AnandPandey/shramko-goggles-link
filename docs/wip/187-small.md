# Lane 187-small (version 1.8.7)

Branch `lane/187-small` from `origin/train-187` (be91bd65). Small fixes that already work for other projects: items 6, 8,
9, 11 and 14 of the vault note "чужие доработки для очков (2026-12-23)". No goggles, no adb, no installer, no PR.
This PC has one video card, an RTX 4090: no Intel and no AMD encoder, no Mac. What that leaves open is under "Not proven".

## Status

- [x] Item 8: two more key pictures at 0.5 s and 1.5 s on the Integra route (NVENC)
- [x] Item 9: Mac, minimumFrameInterval shorter than 1/fps, with a limit at the asked rate
- [x] Item 14: N3 on 01.00.1000 and newer, what is known about the way back, with its limit
- [x] Item 11: older AMD cards, N3 route and Goggles 3 route; gdigrab when ddagrab refuses (N3)
- [x] Item 6: Intel, N3 route (needs the commit of item 11: the encoder test and its steps)
- [ ] Item 6: Intel, Goggles 2 / Integra route
- [ ] Fast gates (ruff, links), push

## Item 8

- `bridge_goggles2.keyframe_expr`: IDRs at 0, 0.1, 0.2 s as before, then at 0.5 s and 1.5 s, then every 30 s.
- The engine starts the encoder when the session is up (`_session`: state `ready` -> `start_encoder`), so picture n is about
  n / fps after the session opened. Every new encoder of a session gets the same start.
- Goggles 2 (mode 160) is not changed: goggles-bridge's own command already sends an IDR every 0.1 s for 3 s.
  libx264 has one IDR a second, AMF one every 3 s: neither waits 30 s.
- Frame limit (56,000 bytes), NVENC on the RTX 4090, 4 s of made pictures each, old against new rule
  (`C:/dev/ggl-wt/logs-187/small-kf.txt`): scrolling text 100 fps, largest frame 43,154 -> 45,351 bytes; 60 fps 47,265 -> 47,265;
  testsrc2 43,392 and 47,216 with the new rule. Pure noise is over the limit with both rules in the same way
  (130 KB, no key picture needed).
- First seconds: the pictures right after 0.5 s are larger on text (mean of 0.5-1 s 15.7 -> 18.2 KB at 100 fps, 16.2 -> 22.4 KB at
  60 fps) and stay inside the buffer.

## Item 9

- `minimumFrameInterval` = 1/(1.2 x fps) in `mac-app/.../ScreenSource.swift` and `macos-native/sgl-capture.swift`. The value is the
  proposal of eyepiece-pc issue #11: its author measured `--fps 120` on a 100 Hz screen, 94-100 pictures a second instead of 86-90.
- A shorter interval alone would send 120 a second on a 120 Hz Mac asked for 100: neither file limits the rate. `CapturePace`
  (one period of credit, nothing saved up in a pause) is in front of the encoder in both. A picture over the rate is kept
  for the timer that repeats the last one on a still screen.
- `mac/mac_capture.swift` was right already with its usual `--capture-fps 240` and has its own limiter; only `--capture-fps` at
  or just over `--fps` gave the bad interval, that is closed.
- Not changed: `macos-native/vtbench.swift` (a bench, not in the program).

## Item 14

- The sentence is in `n3_firmware.DOWNGRADE_TEXT` (every console refusal on 01.00.1000 and newer), in the window's refusal of the
  one-button analog (14 languages; the 13 others are machine translations) and in `docs/n3-firmware.md`.
- It says: known from an analysis of the firmware files only, nobody reported doing it. No advice, no promise.

## Item 11

- Goggles 3 route (`eyepiece_pc.probe`, `probe_amf`): h264_amf refused with `ultralowlatency` is tested once more with `lowlatency`; the
  session and the window use the word that encoded. NV12 on the processor, `-bf 0` and gdigrab after ddagrab were there already.
- N3 route: `n3_video0.choose_encoder` tests the stream's own command (3 pictures, thrown away) before the root channel is opened,
  so a PC that cannot encode changes nothing on the goggles. Steps: `LADDERS`. The first step is the command of 1.8.6. No
  `--n3-encoder`: NVIDIA first, then AMD, then Intel (a PC without NVIDIA had no picture from the window before). A chosen encoder
  stays with its own card. All of it is behind `--experimental-n3-stream`, as today.
- Goggles 2 / Integra: goggles-bridge's AMF command uses `-usage transcoding`, the refusal of `ultralowlatency` cannot happen there.
- On this PC (RTX 4090, FFmpeg 9.1) the first step passes in 1.2 s, nvenc-cpu with gdigrab in 0.9 s; AMF is refused (no amfrt64.dll).

## Item 6, N3

- `qsv-zc` (zero copy, vpp_qsv) stays the first Intel step; where it fails (UHD 620, HD 520: 80070057) `qsv-sys` copies the picture to
  memory and encodes with the same h264_qsv settings, in one `-filter_complex` graph; then gdigrab.
- There is no processor step on this route, so there is nothing to compare the delay with.
- Checked here with NVENC in the place of the missing Intel encoder: the same graph gives 120 of 120 pictures.

## Not proven

- Item 11: no AMD card here. The words and the order come from people's tests on their PCs (issues #13, #20, #34 of OpenN3Display);
  nobody reported a picture in the goggles with `lowlatency`. olezkas had one with gdigrab and Intel.

- Item 9: nothing was compiled or run (no Mac here). The formulas are run from the Swift text in Python
  (`tests/test_187_mac_frame_interval.py`); the Swift tests `CapturePaceTests.swift` run in the macOS CI of the train's pull request.

- Item 8 on goggles: whether an Integra ever ignores the three first key pictures. The source saw it on Goggles 2.

## Live scenario (Integra)

1. Goggles on, More > DJI Virtual Flight open, this PC (RTX 4090), the build of the train.
2. Start. Pass: the picture is there within 2 s of "READY". Write down the time.
3. Stop, Start again, five times in a row, without leaving Virtual Flight. Pass: no Start stays black; no "oversize" line in
   the run log.

## Cost notes
