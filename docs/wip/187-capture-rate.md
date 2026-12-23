# Lane 187-capture-rate: "100" gives 50-73 pictures a second

Goal: how much of "the picture lags on a strong PC" is ours, proven by measurement, and fixed. The capture-rate fix can
ship alone as 1.8.7. Branch `lane/187-capture-rate` from origin/main e557756c. Not live-verified (no goggles here).

## Status

- [x] 1. Reproduced without goggles, chains and sender measured before and after (tables below)
- [x] 2. Users' reports: [187-capture-rate-reports.md](187-capture-rate-reports.md)
- [x] 3. Cause found in ddagrab's source, proven by a counter-test and controls
- [x] 4. Fix chosen by measurement
- [x] 5. `eyepiece-pc/capture_pace.py`, wired in the Goggles 3 sender and the Goggles 2 / Integra bridge; tests, NEG OK
- [x] 6. Other causes of lag, ordered
- [ ] Live check by the lead (scenario below)

## Answer

It is ours. ffmpeg's screen grabber waits too coarsely on Windows: 100 asked gave 65-73 here on a strong PC, and on the
program's real chain 60 and 50 fall short too, with uneven gaps. Of the sessions in the reports that asked 100 with this
grabber, 35 of 37 stayed under 95.

## Cause (proven)

`vsrc_ddagrab.c` `ddagrab_request_frame()` waits for the next tick with `av_usleep()`, in the shipped build `Sleep()`. ffmpeg
never asks Windows for a finer timer, and since Windows 10 2004 a request of another process (ours, a game) does not count
for it, so each wait ends on a 15.6 ms step. A late tick is skipped, not caught up.

`ddagrab` alone, 4K 30 Hz monitor, one minute each, ms between pictures (ddagrab's own time stamps):

| asked | pictures/s | p50 | p95 | p99 | max |
|---|---|---|---|---|---|
| 30 (the monitor's rate) | 30.0 | 31.1 | 50.2 | 61.0 | 63.6 |
| 50 | 50.0 | 18.9 | 33.4 | 34.3 | 46.7 |
| 60 | 60.0 | 16.1 | 29.8 | 33.3 | 46.6 |
| 100 | 73.1 | 15.0 | 32.9 | 33.3 | 34.5 |
| 120 | 75.9 | 14.9 | 28.4 | 33.0 | 33.8 |
| 200 | 89.1 | 11.3 | 27.9 | 29.9 | 33.1 |
| 240 | 88.6 | 11.5 | 28.2 | 30.4 | 33.1 |

Counter-test, 100 asked, 6-10 s each:

| change | pictures/s | p95 | max |
|---|---|---|---|
| none | 71.3 | 33.0 | 34.2 |
| OUR process asks for a 1 ms timer (control) | 71.7 | 33.0 | 34.3 |
| a thread injected into ffmpeg that asks for no timer (control) | 73.3 | 33.0 | 34.8 |
| the same thread asks for a 1 ms timer (`timeBeginPeriod(1)`) | 100.0 | 13.6 | 16.9 |

The injected thread was a lab tool (E:/ggl-187/caprate.py), it is not in the program.

## Before and after

The program's real encoder command, one minute each, taken at ffmpeg's output pipe (`tools/capture-rate/measure.py`). Old ->
new. "Delay" = from a change on the screen at a random moment to the moment the sender knows that the picture with it is
complete (the wait for the next grab is in it; goggles and link are not).

| chain | asked | pictures/s | p95 between pictures, ms | max, ms | delay p50, ms | delay p95, ms | processor cores |
|---|---|---|---|---|---|---|---|
| 4K, copy path, NVENC | 50 | 39.2 -> **50.0** | 36.7 -> 22.0 | 52.0 -> 37.5 | 61.9 -> 46.9 | 83.4 -> 56.9 | 1.68 -> 2.22 |
| 4K, copy path, NVENC | 60 | 41.7 -> **60.0** | 36.2 -> 22.5 | 47.0 -> 33.2 | 59.9 -> 42.7 | 82.0 -> 52.9 | 1.74 -> 2.91 |
| 4K, copy path, NVENC | 100 | 53.4 -> **75.5** | 34.8 -> 14.2 | 45.7 -> 22.1 | 50.1 -> 40.8 | 70.7 -> 47.1 | 2.30 -> 3.36 |
| 1920x1080, copy path, NVENC | 50 | 46.7 -> **50.0** | 35.0 -> 22.5 | 46.9 -> 38.3 | 56.2 -> 44.4 | 77.2 -> 54.5 | 0.78 -> 0.71 |
| 1920x1080, copy path, NVENC | 60 | 57.1 -> **60.0** | 31.2 -> 19.1 | 41.7 -> 36.6 | 48.1 -> 35.9 | 68.2 -> 44.8 | 0.96 -> 0.99 |
| 1920x1080, copy path, NVENC | 100 | 65.0 -> **98.5** | 27.4 -> 13.1 | 39.9 -> 27.4 | 42.7 -> 25.1 | 58.1 -> 42.7 | 0.93 -> 1.67 |
| 1920x1080, no copy, NVENC | 60 | 58.4 -> **60.0** | 38.1 -> 20.0 | 78.5 -> 26.5 | 53.6 -> 30.9 | 91.4 -> 38.7 | 0.10 -> 0.09 |
| 1920x1080, no copy, NVENC | 100 | 68.9 -> **100.0** | 34.8 -> 12.8 | 74.2 -> 25.4 | 66.3 -> 20.3 | 92.2 -> 25.8 | 0.08 -> 0.07 |
| 1920x1080, processor (libx264) | 50 | 46.6 -> **50.0** | 34.2 -> 22.1 | 49.1 -> 31.6 | 54.8 -> 45.7 | 74.8 -> 54.8 | 1.13 -> 1.44 |

The product's own `session()` with the real ffmpeg against the stand-in receiver of the tests, 40 s each, pictures as the
receiver got them (`late-dropped 0` in every run). Row 1920x1080 = that part of the 4K desktop, copy path:

| screen | asked | pictures/s received | p95, ms | max, ms |
|---|---|---|---|---|
| 4K | 60 | 41.9 -> **60.0** | 36.4 -> 19.6 | 49.5 -> 36.0 |
| 4K | 100 | 60.3 -> **77.6** | 32.9 -> 14.3 | 42.1 -> 23.1 |
| 1920x1080 | 60 | 58.3 -> **59.9** | 31.2 -> 19.7 | 50.8 -> 51.7 |
| 1920x1080 | 100 | 67.5 -> **97.6** | 27.4 -> 13.9 | 35.2 -> 32.8 |

- 100 on a 4K desktop stops at 75.5/s: the copy path needs 13.3 ms a picture (download, then scale by the processor). That is
  the next limit, not the clock.
- Cost: work follows the pictures. Processor time per picture changed by -15 to +19 % over the copy chains (4K at 100: +3 %), so
  the total goes up with the pictures: 2.30 -> 3.36 cores for 53 -> 75.5/s. Never more than one grab per asked picture. Graphics
  load, coarse (nvidia-smi every 2 s, the card kept changing its clock): 4K at 100 32 -> 44 %, 1080p no copy at 100 21 -> 27 %.
- All 36 processor threads busy with other work, 1080p copy path, 2 x 12 s: 60 stays 60.0/s (p95 19 ms), 100 gives 98.4-98.9/s
  (p95 13 ms); a higher thread priority changed nothing and was left out.

## The fix

ddagrab never waits; this program says when to grab. ddagrab is asked for 1000 a second, so its own wait is always over and
its AcquireNextFrame timeout is 0 ms, and it is asked for a picture only when a token came in on ffmpeg's stdin. A token is one
32x32 raw picture (4096 bytes); `Pacer` writes one per picture with `time.sleep`, which is precise on Windows since Python 3.11.
Graph: `movie=pipe:0 -> hwupload [tick]; ddagrab=framerate=1000 [grab]; [grab][tick] streamselect=map=0, <the old chain>`.

- Never more grabs than asked: one token, one grab. When ffmpeg is slower, the missed ticks are left out, not sent later.
- The encoder's stream header (SPS, PPS) is byte for byte the same and the decoded picture differs from the old one no more
  than the old one from itself, on h264_nvenc and libx264 copy, h264_nvenc no-copy and the bridge's NVENC chain.
- One test run of six pictures per chain (0.6 s here) at the first start; a chain that refuses the graph keeps the old pace
  and the log says `Even capture: off, ... (why)`. The bridge does it in its encoder test, before the goggles.
- `SHRAMKO_CAPTURE_PACE=0` switches it off (for the A/B of a live check, not a user option).
- Same idea as Sunshine: it paces its Desktop Duplication loop with a CREATE_WAITABLE_TIMER_HIGH_RESOLUTION timer and asks
  for a 0.5 ms timer in its own process (src/platform/windows/display_base.cpp, misc.cpp, read 23.12.2026).

Load-bearing details, each found by a measurement that failed first (they are in the module's docstring too):
the token source stands first in the graph and is already bgra (else every picture leaves one whole period old: 20.8 ms at 50);
[grab] is the first input of streamselect; on a chain without hwdownload the tokens carry `range=tv` (else NVENC refuses), on a
chain with hwdownload they carry none (else the bridge's stream turns full range).

Rejected:
- Ask ddagrab for more and thin out (240 or 500 -> 100 with `select`): 53/s with p95 33 ms when the screen changes 30 times a
  second, worse than today's 71. It works only when the screen itself changes faster than the target (the user of B-093).
- Our own ffmpeg build with one `timeBeginPeriod(1)`: 100.0/s but less even (p95 13.6 against 10.6 ms), and a new binary, its
  sources and licences to ship.
- `gfxcapture`: a picture only when the screen changes, 3/s on this desktop, and a yellow frame on Windows 10.

## Step-down 100 -> 50

The product's `StepPolicy` fed with constant rates, 15 minutes: since 1.6.7 a capture of 64/s does NOT become 50 (the bar is 55).
A 4K screen by the copy path is at the edge: three runs of the old pace gave 49.6, 53.4 and 60.3/s; the first two step to 50
after 21 s and stay there for good, and "50" gives 39.2/s on that screen. With tokens it gives 75.5/s and stays at 100. Before
1.6.7 the bar was 95, over the capture's own ceiling: 26 sessions of those versions stepped down for a low rate, 5 since.

## Causes of lag in the reports

56 different sessions with a stream, 44 PCs, 04-23.12.2026. A session can be in several rows. "Lag words" = the message or the
report's own problem text speaks of lag, delay, stutter or fps.

| cause | sessions | with lag words | whose | evidence |
|---|---|---|---|---|
| under 95 pictures of 100 asked | 35 of 37 | 19 | ours | this lane; load under 90 % in 18 of the 25 with a known load |
| step 100 -> 50 for a low rate | 31 | 18 | ours: made by the row above | 10 of them name a low value of 58-95 |
| the picture goes through the processor (copy path) | 24 | 10 | ours | 4K here: 13.3 ms a picture, so 75/s at best; no GPU scale on NVIDIA |
| monitor at 60 Hz or less | 12 | 4 | the PC | more than 60 new pictures do not exist |
| GPU at 95-100 % | 10 | 8 | the PC, partly ours | something takes the whole GPU; the program asks for no GPU priority (its effect was not measured) |
| late pictures dropped at the PC | 8 | 3 | cannot tell | sender, link or goggles behind for a moment |
| the screen is larger than 1080p | 7 | 4 | ours | the copy path's scale by the processor |
| the processor encodes | 5 | 2 | the PC | the log confirms libx264; why the hardware one was not used was not looked into |
| slow link (send to push p95 over 20 ms) | 3 of 45 | 1 | the link | the other 42 have 7-20 ms, so for them the cable does not explain the lag |
| heat | 1 | 0 | the PC | GPU 87 C |

One more that no report can show: the sender knows that a picture is complete only when the next one starts (Annex-B, AUD), so
every picture waits one period: 16.7 ms at 60, 10 ms at 100, longer with the old uneven capture. `--web360` sessions have the
sized hand-over without that wait (`sized_cut_applies`); it was kept off the desktop because of late drops at 100 on a 60 Hz
desktop, measured with the uneven capture. Worth measuring again on top of this lane. It is ours.

## Not proven

- Nothing here was seen in goggles.
- Intel (h264_qsv) and AMD (h264_amf) chains: the graph is built and tested as text, never run (this PC has NVIDIA only). If a
  driver refuses it, the test run keeps the old pace; the log line says so.
- New pictures over 30 a second: the monitor here runs at 30 Hz and was not switched. Rates over 30 are ddagrab's repeated
  pictures, which take the same path. B-093 (240 Hz monitor) is the field evidence that new pictures come through.
- Windows 11: the reports (almost all Windows 11) show the same ceiling. That it may ignore precise timers of a covered window is
  Microsoft's documentation; the flag against it is set, its effect was not measured.
- A game taking the whole GPU: not measured. The fix cannot help a GPU that has no time left.
- Somebody used the PC during a part of the runs (idle time 56 s at one check, 2194 s before): no game was running.

## Live scenario for the lead

Goggles 3, any PC with a monitor of 100 Hz or more, 1920x1080, a game or https://testufo.com full screen. No writes beyond the
normal start.
1. `SHRAMKO_CAPTURE_PACE=0`, `--fps 100`, 2 minutes. Note `send ... fps avg` and `[goggles] rx`: expected 60-75.
2. The same without the variable. Expected: the line `Even capture: on` once, `send` 98-100, `rx` 98-100, `late-dropped` not
   higher than in run 1, no `autotune step-down`.
3. `--fps 60`, then `--fps 50`, 1 minute each: `rx` 59-60 and 49-50.
4. By eye: motion in run 2 smoother than in run 1, colours and sharpness the same.
5. Stop with Ctrl+C or the window's button: no ffmpeg.exe is left.
6. Integra or Goggles 2 with `--capture=ddagrab`: the log says `bridge path: Even capture: on`, picture as before.
7. If the laptop with an Intel screen is at hand: step 2 there; `Even capture: on` or `off` with the reason, both are fine.

## Requests to the lead

- `tests/test_gui_community.py` has two red tests that this lane does not touch (it changes neither CONTRIBUTORS.md nor the feed;
  e557756c, the base, added two names there): `test_snapshot_lists_exactly_the_people_of_contributors_md` asks for
  `python tools/community/build_feed.py`; `test_every_line_of_the_real_list_has_a_date_and_its_own_readable_clause` rejects a
  line that starts "Wrote a Mac...": its text needs an edit, the script does not fix it.
- `--tune-full` (diagnostic) still measures with ffmpeg's own pace.
- The installer needs nothing new: the module is in the spec's `hiddenimports`.

## Cost notes

- Most turns: waiting for one-minute measurements and one related-test run that a 580 s limit cut off. Cheaper: start the related
  tests in the background without a limit, and measure 20 s per setting (the numbers did not change with 60 s).
