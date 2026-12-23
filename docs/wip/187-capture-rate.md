# Lane 187-capture-rate: "100" gives 58-73 pictures a second

Goal: how much of "the picture lags on a strong PC" is ours, proven by measurement, and fixed. The capture-rate fix can
ship alone as 1.8.7. Branch `lane/187-capture-rate` from origin/main e557756c. Not live-verified (no goggles here).

## Status

- [x] 1a. Reproduced without goggles on this PC (Windows 10 22H2, RTX 4090, monitor 4K 30 Hz, shipped ffmpeg 9.1)
- [x] 3. Cause found in ddagrab's source and proven by a counter-test and a control
- [ ] 1b. The program's own encoder chains and sender against the stand-in receiver, before and after
- [ ] 2. Users' reports: target and measured rate by version
- [ ] 4-5. Fix: ddagrab paced by tokens from our process (prototype works), tests, negative control
- [ ] 6. Other causes of lag, ordered by number of reports
- [ ] Live scenario for the lead

## Cause (proven)

`vsrc_ddagrab.c` `ddagrab_request_frame()` waits for the next tick with `av_usleep()` = `Sleep()`. ffmpeg never asks Windows
for a finer timer, and since Windows 10 2004 a request of another process (ours, a game) does not count for it, so each
wait ends on a 15.6 ms step. A late tick is skipped, not caught up: 100 asked cannot be reached.

`ddagrab` alone, 4K, 30 screen changes a second, ms between pictures (ddagrab's own time stamps):

| run | pictures/s | p50 | p95 | p99 | max |
|---|---|---|---|---|---|
| 50 asked | 50.0 | 19.3 | 33.5 | 34.1 | 34.3 |
| 60 asked | 60.0 | 16.7 | 29.1 | 33.2 | 33.5 |
| 100 asked | 71.3 | 15.0 | 33.0 | 33.4 | 34.2 |
| 120 / 200 / 240 asked | 78.2 / 90.2 / 90.9 | 13.2 / 9.7 / 10.1 | 28-29 | 31-33 | 33-34 |
| 100 asked, OUR process asks for a 1 ms timer (control) | 71.7 | 14.9 | 33.0 | 33.6 | 34.3 |
| 100 asked, a thread in ffmpeg that asks for no timer (control) | 73.3 | 14.7 | 33.0 | 33.3 | 34.8 |
| 100 asked, 1 ms timer asked INSIDE ffmpeg | 100.0 | 10.0 | 13.6 | 14.7 | 16.9 |
| 240 asked, thinned to 100 by `select` | 53.6 | 17.4 | 33.4 | 33.6 | 34.6 |

So 50 and 60 are hit on average but uneven as well, and "ask for more and thin out" is no general fix: it depends on how
often the screen changes.

## Fix (design)

Nothing in the shipped ffmpeg raises its own timer except the AMF grabber. Instead ddagrab never waits: it is asked for
1000 (its wait is always over, its AcquireNextFrame timeout is 0 ms) and grabs only when a token arrives. The tokens are
32x32 raw pictures on ffmpeg's stdin, one per picture, written by our process, whose `time.sleep` is precise. Graph:
`movie=pipe:0 -> hwupload [tick]; ddagrab=framerate=1000 [grab]; [grab][tick]streamselect=map=0`.
The order of the filters matters: the token source must come first and must need no pixel conversion (ffmpeg appends an
automatic `scale` at the end of its run list, then the grab runs BEFORE the token and every picture is one period old).

## Cost notes

