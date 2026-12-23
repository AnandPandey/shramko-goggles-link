"""Developer tool, not in the installer: how many pictures a second the program's own ffmpeg command captures and encodes,
and how even they are. No goggles, no stream: the encoded pictures are counted at the pipe and thrown away.

    python tools/capture-rate/measure.py --ffmpeg C:/path/ffmpeg.exe --fps 50 --fps 60 --fps 100 --seconds 60

One JSON line per run: `grab` = ms between two grabs (ddagrab's own time stamps), `out` = ms between two encoded pictures
at the pipe. --pace self (ffmpeg paces itself, before 1.8.7), tokens (capture_pace) or both. --size WxH grabs only that part
of the screen, so a 1080p screen can be measured on a larger monitor. --sps prints the stream's SPS and PPS."""
import argparse
import json
import re
import subprocess
import sys
import threading
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'eyepiece-pc'))
import capture_pace  # noqa: E402
import eyepiece_pc  # noqa: E402

WARM_S = 2.0        # the start is not the steady rate


def spacing(times):
    times = [t for t in times if t >= times[0] + WARM_S] if times else []
    gaps = sorted((b - a) * 1000 for a, b in zip(times, times[1:]))
    if len(gaps) < 10:
        return {'n': len(times)}

    def p(q):
        return round(gaps[min(len(gaps) - 1, int(q / 100.0 * len(gaps)))], 1)
    return {'n': len(times), 'per_s': round(len(gaps) / (times[-1] - times[0]), 1), 'p5': p(5), 'p50': p(50), 'p95': p(95),
            'p99': p(99), 'max': round(gaps[-1], 1)}


def run(ffmpeg, fps, encoder, chain, pace, seconds, size='', sps=False):
    cmd = eyepiece_pc.encoder_command(ffmpeg, 'desktop', fps, 48, 0, 1, encoder=encoder, capture='ddagrab',
                                      gpu_path=chain == 'native', native=chain == 'native')
    at = cmd.index('-filter_complex') + 1
    if size:
        cmd[at] = cmd[at].replace('draw_mouse=1', 'draw_mouse=1:video_size=' + size)
    if pace == 'tokens':
        cmd = capture_pace.paced_command(cmd)
        at = cmd.index('-filter_complex') + 1
    cmd[at] = cmd[at].replace('draw_mouse=1' + (':video_size=' + size if size else ''),
                              'draw_mouse=1' + (':video_size=' + size if size else '') + ',showinfo@grab=checksum=0', 1)
    cmd[cmd.index('-loglevel') + 1] = 'info'
    cmd.insert(1, '-nostats')
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, bufsize=0,
                         stdin=subprocess.PIPE if pace == 'tokens' else subprocess.DEVNULL)
    grabs, outs, errors, first = [], [], [], bytearray()

    def read_log():
        for line in p.stderr:
            m = re.search(rb'showinfo@grab .*? n: *\d+ pts: *(\d+) ', line)
            if m:
                grabs.append(int(m.group(1)) / 1e6)
            elif b'rror' in line:
                errors.append(line.decode('utf-8', 'replace').strip())
    log = threading.Thread(target=read_log, daemon=True)
    log.start()
    pacer = capture_pace.Pacer(p.stdin, fps) if pace == 'tokens' else None
    if pacer:
        pacer.start()
    threading.Timer(seconds + WARM_S + 1.0, p.kill).start()
    tail, size_out = b'', 0
    while True:
        data = p.stdout.read(1 << 20)
        if not data:
            break
        now = time.perf_counter()
        size_out += len(data)
        if len(first) < 4096:
            first += data
        both = tail + data
        outs += [now] * both.count(b'\0\0\1\x09')
        tail = both[-3:]
    p.wait()
    log.join(2)
    row = {'fps': fps, 'encoder': encoder, 'chain': chain, 'pace': pace, 'size': size, 'grab': spacing(grabs),
           'out': spacing(outs), 'mbit': round(size_out * 8 / 1e6 / (seconds + WARM_S), 1)}
    if pacer:
        row['skipped'] = pacer.skipped
    if errors and len(outs) < 10:
        row['error'] = errors[-1][:200]
    if sps:
        nals = re.split(b'\0\0\0?\1', bytes(first))
        row['sps'] = [n.hex() for n in nals if n and n[0] & 31 in (7, 8)][:2]
    return row


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--ffmpeg', required=True)
    ap.add_argument('--fps', type=int, action='append', required=True)
    ap.add_argument('--encoder', default='h264_nvenc')
    ap.add_argument('--chain', choices=('copy', 'native'), default='copy')
    ap.add_argument('--pace', choices=('self', 'tokens', 'both'), default='both')
    ap.add_argument('--seconds', type=float, default=60)
    ap.add_argument('--size', default='')
    ap.add_argument('--sps', action='store_true')
    a = ap.parse_args()
    for fps in a.fps:
        for pace in ('self', 'tokens') if a.pace == 'both' else (a.pace,):
            print(json.dumps(run(a.ffmpeg, fps, a.encoder, a.chain, pace, a.seconds, a.size, a.sps)), flush=True)


if __name__ == '__main__':
    main()
