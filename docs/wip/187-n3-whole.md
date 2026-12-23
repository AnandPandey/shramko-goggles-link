# 187-n3-whole — the DJI Goggles N3 PC screen, taken whole from OpenN3Display v0.6.3

Lane `lane/187-n3-whole`. BASE = origin/train-187. Rules: `.claude/skills/goggles/references/no-device.md`,
`one-button.md`. Reference (read only): OpenN3Display a5dc3e0, tag v0.6.3, GPL-3.0-or-later (nitinbngowda).

Goal: our one-button N3 start on firmware 01.00.0900 does, step for step, what OpenN3Display v0.6.3 does,
with one button and nothing installed by hand (no Zadig). Release 1.8.7 waits for this lane.

## READY FOR ADVERSARY 336dc410f91e9772d4b64c43b60b1e4dc82aea68
Handed to the independent code adversary. The chain is proven faithful to v0.6.3 by the twin + negative
control; the receiver is byte-identical to v0.6.3; the window button runs the new chain (not the old
n3_video0/n3_adb path and not Zadig); the "N3 not supported" window texts are gone. What a device would
still prove (on-wire developer-enable and the actual picture) is in "NOT proven" below — that is the
hardware field step (no-device rule 4), not a code gap.

## Status
- [x] S0 step table (this file) — committed fea56b5e
- [x] S1 port + hardware adapter
      - receiver rebuilt byte-for-byte from v0.6.3 source (e782bdf8 == their shipped binary).
      - orchestrator/n3_screen.py = the faithful v0.6.3 chain, fully injectable; check_compat enforces the
        firmware gate before the first display change.
      - orchestrator/n3_transport.py = the real-hardware DevicePort: binds WinUSB on MI_04 ourselves, opens
        the control channel over that WinUSB driver (n3_adb.open_link WinUSB-first), root adb over the stock
        RNDIS link, v0.6.3 receiver, shell/push/forward over deploy_goggles3.Adb, encoder/ffmpeg over
        eyepiece_pc. Committed 94d28c7a (adapter+wiring), 336dc410 (WinUSB control channel).
- [x] S1 button wiring: shramko_goggles_link.n3_stream_mode runs n3_transport.run_screen (the new chain),
      not the old n3_video0/n3_adb path. GUI (gui/goggles.py, gui/jsapi.py) already routes through the
      launcher flag; the N3 button stays visible always. Firmware gate + Keep pre-flight before the first
      byte; the DJI screen is given back on every exit. Covered by tests/test_n3_button_wiring.py.
- [x] S2 strict twin + negative control — 44afce25; the twin now has literal usb-adb AND rndis-tcp
      transcripts (every command, order, wait, check); neg_control NEG OK (old n3_video0 path lacks the
      hallmarks). Receiver separation pinned (tests/test_n3_receiver_separation.py).
- [x] S3 (driver/permission states) — b842ca79 (7 states + one-button-law BANNED-phrase check).
- [x] S5 window texts — 21f63de4: en.json + 14 languages + shell.html defaults + inline fallback + faq.html;
      no window text calls the N3 "not supported (yet)"; firmware 01.00.0900 named; other firmware -> firmware
      page. Non-English NEEDS NATIVE CHECK (list below).
- [x] GUI wiring test — tests/test_n3_button_wiring.py.
- [ ] HARDWARE field step (the only thing left, needs an N3): see NOT proven.
- S4 release gate folded into S2's twin+neg-control gate; S6 dropped by coordinator.

## Decisions (agent, with reason)
- D1. Transport default = **rndis-tcp** with one Windows host-address prompt (the brief's sanctioned
  "else: one Windows permission prompt"), not usb-adb. The N3's proven developer-access bring-up (the analog
  one-button, n3_onebutton) turns on root adb over the stock RNDIS link; usb-adb (adb forward, no IP) would
  need a USB-adb composition we cannot prove on the N3 here. usb-adb stays in n3_screen as a future no-prompt
  option once proven on hardware. The twin covers both transports strictly.
- D2. Developer access is the **proven analog bring-up** (open the control channel, then root adb over TCP on
  the stock RNDIS link), NOT a `sys.usb.config` toggle. The USB composition is never changed, so bug B-063
  cannot recur. (Earlier S0 text proposed the sys.usb.config toggle; that was dropped for the proven,
  no-composition-change path.) NOT re-run on our hardware — see NOT proven.
- D3. The receiver is pushed to **our own** folder `/data/local/tmp/shramko-n3`, not their `odji`, so a
  separately installed OpenN3Display is never touched. Same bytes, chmod, SHA-256 gate; only the path differs.
- D4. We bind WinUSB on MI_04 ourselves (`winpnp.bind_winusb`), and the control channel opens over that
  WinUSB driver (n3_adb.open_link WinUSB-first, libusb0 only as fallback). Never Zadig, never "run as
  administrator by hand". Their Zadig step is replaced, not kept.
- D5. The 181-models installed-Analog-Keep refusal is **kept** as a read-only pre-flight before the chain
  (owner safety-first: do not regress a protection), on top of the faithful chain like the firmware gate.
  v0.6.3's own check_analog (running-check) is also ported in n3_screen.
- D6. The report/check **diagnostics** (orchestrator/n3_report, device_profiles zv300) keep their factual
  "not officially supported by DJI" wording — a separate read-only diagnostic surface, pinned by test_n3_report
  / test_e3t_goggles3; goggles.the_n3_is_not_officially_supported already names the firmware. S5 changed only
  the window "being built / FAQ" texts the owner named.
- D7. The N3 "being built" item is exempt from lane 1.6.8's no-number rule so it can name firmware 01.00.0900
  (a version, not a date or a benchmark); every other item stays bare. Owner's instruction via coordinator.

## NEEDS NATIVE CHECK (S5 translations, 13 languages)
Keys changed: `faq.dji_goggles_3_goggles_2_and`, `shell.building_phone` (N3 line removed), `shell.building_n3_t`,
`shell.building_n3`. English is source; the following were translated by the agent and need a native pass:
cs, de, fr, hu, id, it, nl, pl, pt-BR, ru, tr, uk, zh-Hans. "DJI Goggles N3", "01.00.0900", "01.00.0400"
are left verbatim. ru/uk use "прошивка", de "Firmware", tr "yazılım sürümü", zh-Hans "固件".

## NOT proven (carried to the report — the hardware field step)
- On-wire developer-enable: the control-channel enable + root-adb bring-up is not run on an N3 here. The code
  is the shipped analog mechanism over self-bound WinUSB; the first N3 owner's run proves it (no-device rule 4).
- No live N3: no picture produced here. Proof is the twin (S2) + negative control, not a device run.
- D2/B-063: the no-composition-change bring-up is not re-run on our hardware. Upstream + our analog path use it.
- Latency: no native dxgi-nvenc sender ported; FFmpeg path only (v0.6.3 args verbatim).
- If the N3 enable needs a different transport than rndis-tcp on hardware, it is one cfg flip
  (n3_transport.run_screen transport=) + the usb-adb twin transcript already exists.

## Step table (theirs = OpenN3Display v0.6.3; ours)
| step | theirs | ours | difference | reason |
|---|---|---|---|---|
| driver (MI_04) | Zadig -> WinUSB; else inbox | `winpnp.bind_winusb` MI_04; control channel opens over that WinUSB (open_link WinUSB-first, libusb0 fallback) | we bind, no Zadig, no admin | one-button law; D4 |
| entry: developer access | their N3 bring-up | proven analog bring-up (control channel + root adb over stock RNDIS), no composition change | none (no sys.usb.config) | D2 (B-063 cannot recur) |
| checks before start | `run_checks`: usb, adb, compat(device+fw), analog-off, encoder, network — stop at first fail | same keys, same order, same waits; + our firmware gate and Keep pre-flight before the first byte | our gates on top | no-device rule 1; coord pt 3; D5 |
| compat gate | device id + fw in manifest, before any byte | `n3_firmware` gate (0900/0400) before any byte, in check_compat over the session | gate data source | firmware check precedes first byte |
| transport | usb-adb or rndis-tcp | rndis-tcp default (one host-IP prompt); usb-adb kept for a proven future | default rndis-tcp | D1 |
| receiver | push `n3_video0_rx` to `odji`, chmod 755, SHA-256; v0.6.3 build | push to `shramko-n3`, chmod 755, SHA-256; v0.6.3 build (e782bdf8) | folder name | D3 |
| stop stock UI / launch / LISTEN / sender / stop / screen back | v0.6.3 sequence | same sequence; FFmpeg args v0.6.3-verbatim; `[u32 LE len][Annex-B AU]`; DJI screen back on every exit | FFmpeg path only (no native sender) | no-device rule 1; coord pt 3 |

## Cost notes
- Most turns went to the hardware-enable question: the N3's control channel is the blackbox bulk channel
  (n3_adb), opened over libusb0 (Zadig). Finding that, and that the clean 0x64 enable is Goggles-3-only,
  took reading goggles_usb.enable/_open_windows + duml.enable_plan. Cheaper next time: this doc now states
  the N3 uses the blackbox channel and that the one-button fix is WinUSB-first in n3_adb.open_link.
- The adapter was first built reusing n3_adb (libusb0), which silently needed Zadig and contradicted the
  WinUSB bind. The fix (open_link WinUSB-first) is small; the lesson is to check the driver each primitive
  opens over before composing, not after.
- S5 was entangled with per-language pinning tests (test_gui_168/169) and a no-number rule that forbids the
  firmware version; reading those guards before editing (NUMBERS/WORDS/SOON/BANNED) is the cheap order.
