# Lane 187-small (version 1.8.7)

Branch `lane/187-small` from `origin/train-187` (be91bd65). Small fixes that already work for other projects: items 6, 8,
9, 11 and 14 of the vault note "чужие доработки для очков (2026-12-23)". No goggles, no adb, no installer, no PR.
This PC has one video card, an RTX 4090: no Intel and no AMD encoder, no Mac. What that leaves open is under "Not proven".

## Status

- [x] Item 8: two more key pictures at 0.5 s and 1.5 s on the Integra route (NVENC)
- [ ] Item 9: Mac, minimumFrameInterval shorter than 1/fps
- [ ] Item 14: N3 on 01.00.1000 and newer, what is known about the way back
- [ ] Item 11: older AMD cards, N3 route and Goggles 3 route; gdigrab when ddagrab refuses (N3)
- [ ] Item 6: Intel, N3 route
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

## Not proven

- Item 8 on goggles: whether an Integra ever ignores the three first key pictures. The source saw it on Goggles 2.

## Live scenario (Integra)

1. Goggles on, More > DJI Virtual Flight open, this PC (RTX 4090), the build of the train.
2. Start. Pass: the picture is there within 2 s of "READY". Write down the time.
3. Stop, Start again, five times in a row, without leaving Virtual Flight. Pass: no Start stays black; no "oversize" line in
   the run log.

## Cost notes
