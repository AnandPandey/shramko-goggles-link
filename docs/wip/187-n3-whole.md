# 187-n3-whole — the DJI Goggles N3 PC screen, taken whole from OpenN3Display v0.6.3

Lane `lane/187-n3-whole`. BASE = origin/train-187. Rules: `.claude/skills/goggles/references/no-device.md`,
`one-button.md`. Reference (read only): OpenN3Display a5dc3e0, tag v0.6.3, GPL-3.0-or-later (nitinbngowda).

Goal: our one-button N3 start on firmware 01.00.0900 does, step for step, what OpenN3Display v0.6.3 does.
Prefer the mode that needs neither Administrator nor a network address (their usb-adb "Plug and play").

## Status
- [x] S0 step table (this file) — committed fea56b5e
- [~] S1 port — DONE: receiver rebuilt byte-for-byte from v0.6.3 source (e782bdf8 == their shipped
      binary), and orchestrator/n3_screen.py = the faithful v0.6.3 chain, fully injectable.
      NOT DONE: the concrete DevicePort adapter that wires the chain to real hardware
      (winpnp.bind_winusb merge, real adb push/forward, the MI_04 USB RCE session-ADB trigger,
      gpu encoder probe, host-IP for the rndis fallback), and the launcher/GUI change so the N3
      button actually runs N3Screen. Until that exists, the window button does NOT run this chain.
- [x] S2 strict twin + negative control — committed 44afce25 (7 twin tests; neg_control NEG OK)
- [x] S3 (first pass) driver/permission states — committed b842ca79 (7 tests; one-button law checked)
- [ ] S5 (first pass) window texts — NOT STARTED. See "S5 handoff" below.
- [ ] READY FOR ADVERSARY — NOT reached (S1 adapter/button wiring and S5 remain).
- [ ] second pass: other S3 states (OpenN3Display installed/open, cable pulled mid-start), lane/n3-readme, doc translations
- S4 release gate, S6 run sheet: S6 dropped by coordinator; S4 folded into S2's twin+neg-control gate.

## For the next worker — exactly what is left
1. S1 adapter + button (the releasable piece). Write a concrete `n3_screen.DevicePort`:
   - driver: merge lane/187-one-button (`winpnp.bind_winusb`, `goggles_usb.WinUsbLink`), bind MI_04.
   - session ADB: the MI_04 USB RCE trigger (OpenN3Display `run_in_dji_services` / `vp.rce_cmd`);
     `shell()` and `adb_forward()` over the real adb once session ADB is on. `receiver_bytes()` reads
     goggles-mods/dist-n3-video0/n3_video0_rx; `push_file()` = adb push; `detect_encoder()` = the
     existing gpu probe; `ensure_host_ip()` only for the rndis fallback (reuse n3_adb's PS, one prompt).
   - launcher: route the N3 button / `--experimental-n3-stream` (or a new non-experimental flag) to
     `n3_screen.N3Screen(adapter).run()` instead of n3_adb+n3_video0. Keep the firmware gate
     (`n3_firmware.gate_refusal`) and `refuse_usb` before the first byte (coord pt 3).
   - then extend the twin states to the real adapter and run the GUI/launcher tests.
2. S5 window texts (N3 only; leave Goggles-3 service-mode "not supported yet" alone):
   - en.json keys about the N3 screen: `goggles.n3_picture_experimental`,
     `goggles.the_n3_is_not_officially_supported`, `goggles.show_my_screen_on_the_n3`,
     `goggles.i_understand_this_is_experimental_n3` (coord pt 3: drop the risk box/beta step),
     `faq.dji_goggles_3_goggles_2_and` (337), `py.home.n3` (377), and move the N3 out of the
     "building" list (`shell.building_n3*` 676/677, and `shell.building_phone` 674 "N3 is not
     supported yet"). Replace with "DJI Goggles N3, firmware 01.00.0900"; on other firmware name
     the firmware and the way to it, never "not supported".
   - every language file in gui/ui/i18n/ (14 files) gets the same keys (GUI contract parity).
   - pinned tests to update in the SAME commit: test_gui_168_building.py (building_n3*),
     test_gui_169_phone_item.py (NO_N3 per language), and any gui_contract honesty scan.
   - do NOT touch: test_b020_n3_beta_line, test_n3_report TEXT_140_SERVICE, test_e3t_goggles3,
     test_goggles3_hand_over, test_selinux_no_answer, test_setup_link_lost (all Goggles-3 context).

## Decisions (agent, with reason)
- D1. Transport default = **usb-adb** (adb forward, host 127.0.0.1), not rndis-tcp. Their SETUP.md and CLI show
  it needs no static IP and no Administrator; it is ~10 ms slower. This removes the host-address step that
  stopped 2 of 6 users without Administrator (B-047, #441). rndis-tcp stays as a fallback only.
- D2. Session ADB is enabled the way v0.6.3 does (`enable_adb_session`: the MI_04 USB RCE trigger toggles
  `sys.usb.config` to add `adb`, keeping `rndis,mass_storage,bulk,acm`). This supersedes the train-181
  B-063 avoidance (our nc-on-RNDIS-4444 channel): OpenN3Display does exactly this toggle and works for
  every reported user on 0900, and it is what makes adb push/forward (hence the no-admin mode) possible.
  NOT re-tested on our hardware — see NOT proven.
- D3. The receiver is pushed to **our own** folder `/data/local/tmp/shramko-n3`, not their `odji`
  (lead decision 4, review 39), so a separately installed OpenN3Display is never touched. Same bytes,
  same chmod, same SHA-256 gate; only the path differs.
- D4. We bind WinUSB on MI_04 ourselves (`winpnp.bind_winusb`, merged from lane/187-one-button), never
  Zadig and never "run as administrator" (one-button law). Their Zadig step is replaced, not kept.

## Step table (theirs = OpenN3Display v0.6.3; ours after S1)
| step | theirs | ours (S1) | difference | reason |
|---|---|---|---|---|
| driver (MI_04) | Zadig → WinUSB; else inbox after Persistent Root | `winpnp.bind_winusb` MI_04, open on any driver | we bind, no Zadig, no admin prompt for the driver | one-button law; D4 |
| entry: session ADB | `enable_adb_session`: MI_04 RCE toggles `sys.usb.config …,adb`, root | same toggle via our RCE over MI_04 | none (was: nc on RNDIS 4444) | D2 (supersedes B-063 path) |
| checks before start | `run_checks`: usb, adb, compat(device+fw), analog-off, encoder, network — stop at first fail | same keys, same order, same waits | none | no-device rule 1 |
| compat gate | device id in manifest + fw in `supported_firmware`, before any byte | our `n3_firmware` gate (0900/0400) before any byte + device-id check | gate data source differs; both refuse off-list fw before first byte | firmware check must precede first byte (coord pt 3) |
| transport | usb-adb (`adb forward tcp:5572`, 127.0.0.1) or rndis-tcp (192.168.60.2, needs IP) | default usb-adb; rndis-tcp fallback | default is usb-adb | D1 |
| host address (rndis only) | `assign_windows_rndis_ip` 192.168.60.1, elevates once | only on rndis fallback; wait for DHCP then one prompt | not on the default path | D1 removes it from the common case |
| receiver | push `n3_video0_rx` to `odji`, chmod 755, SHA-256; **v0.6.3 build** | push to `shramko-n3`, chmod 755, SHA-256; **v0.6.3 build** | folder name | D3 |
| stop stock UI | `setprop dji.glasses_service 0`; signal menu helper/supervisor; poll stopped & 0x1c00==0; sleep 1; clear lock/arm; escalate pkill via dji_services | same sequence | none | no-device rule 1 |
| launch receiver | `nohup n3_video0_rx --port 5572 --width --height --nframes 8 --max-queued 3 [--hud]`; poll `/proc/net/tcp` for LISTEN; exit-before-LISTEN check | same | none | — |
| usb-adb forward | `adb forward tcp:5572 tcp:5572` after LISTEN | same | none | D1 |
| sender | FFmpeg low-latency (common_in/nvenc/qsv/amf/common_out) OR native dxgi-nvenc; AU split; `[u32 LE len][AU]`; TCP_NODELAY | FFmpeg path, **v0.6.3 args verbatim** (qsv without our extra `-profile/-refs/-forced_idr/-idr_interval`; bufsize 400K) | no native dxgi-nvenc sender (FFmpeg only) | native C++ sender not ported this pass; FFmpeg path is faithful. Listed NOT proven for latency |
| stop | SIGKILL receiver (full path), `setprop dji.glasses_service 1`, remove our folder, `adb forward --remove` | same | none | — |
| stock screen back | `restore_stock_ui`: stop rx, menu-UI aware, radio-lock check, setprop 1, verify running, stability | same | none | no-device rule 1; screen must return on stop (coord pt 3) |
| 1.7.3 (for the record) | — | path that gave 2 users a picture: OMX `/vendor` mod from their 0.4.x over the nc/RNDIS channel; 1.8.1 swapped the receiver for v0.4.2 video0 but kept nc/RNDIS entry and the host-IP step; that mix stalled at the address for users (no-device "Как это вышло") | we leave that path only as history | rule 6: not changed blind; S1 replaces it with the whole v0.6.3 chain under the twin |

## NOT proven (carried to the report)
- B-063: the `sys.usb.config …,adb` toggle (D2) is not re-run on our hardware. Upstream does it and works.
- No live N3: no picture produced here. Proof is the twin (S2) + negative control, not a device run.
- Latency: no native dxgi-nvenc sender ported; FFmpeg path only.

## Cost notes
- Most turns went to reading the two codebases (ours n3_adb/n3_video0, theirs device.py/
  stream_checks.py/streamer.py/app.py) to derive the step table and the exact command strings.
  Cheaper next time: the step table (S0) is now the map — a worker starts from it, not the source.
- The twin's first run failed only because the fake marked the DJI screen "stopped" at launch, not
  at `setprop 0`; one trace-diff print found it. A fake that mirrors the real state transitions from
  the start saves a round-trip.
- S5 cost nothing to start because a grep first showed it is entangled with per-language pinning
  tests and mostly Goggles-3 text; stopping before editing avoided a broken-gate cleanup. Reading
  the pinning tests before editing i18n is the cheap order.
