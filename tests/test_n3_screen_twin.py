"""S2 twin: the N3 screen chain (orchestrator/n3_screen.py) must do, step for step,
what OpenN3Display v0.6.3 does. A fake N3 (USB state, shell, adb forward, sockets)
records every command, in order, with every wait; the recorded trace is compared
with a transcript of v0.6.3's chain. Nothing talks to a real device or network.

Negative control (test at the bottom): the earlier 1.8.x path (orchestrator/n3_video0.py)
driven through the same kind of fake does NOT match the v0.6.3 chain -- it never turns
session ADB on and never sets up the driverless USB forward -- so it fails this twin.
The whole file also fails on the lane base (n3_screen.py absent): neg_control.py proof.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "orchestrator"))

import n3_screen  # noqa: E402


RX = n3_screen.DEVICE_RX
SCRATCH = n3_screen.DEVICE_SCRATCH
LOG = n3_screen.DEVICE_LOG
PIN = n3_screen.RECEIVER_SHA256
PORT_HEX = "%04X" % n3_screen.VIDEO_PORT  # 15C4


class FakeN3(n3_screen.DevicePort):
    """A healthy N3 on firmware 01.00.0900 going cleanly through the whole chain.

    Returns each polled terminal condition on the first poll, so the trace is
    deterministic. Records every call the chain makes, in order.
    """

    def __init__(self, fw="01.00.0900"):
        self.trace = []
        self._adb_on = False          # developer access starts off; enable_developer_access turns it on
        self._rx_pushed = False
        self._ui_stopped = False      # the DJI screen; setprop 0 stops it, setprop 1 brings it back
        self._fw = fw
        self.clock = 0.0

    # -- recording helpers --
    def _rec(self, entry):
        self.trace.append(entry)

    # -- DevicePort --
    def shell(self, cmd, timeout=20.0):
        self._rec("shell: " + cmd)
        if cmd == "id":
            return (0, "uid=0(root) gid=0(root)") if self._adb_on else (0, "uid=2000(shell)")
        if cmd.startswith("echo DEV="):
            return (0, "DEV=e3t_zv300\nFW=%s" % self._fw)
        if cmd.startswith("pgrep -x s2_sdr_daemon"):
            return (0, "IDLE")
        if cmd.startswith("sha256sum %s" % RX):
            return (0, PIN) if self._rx_pushed else (0, "")
        if cmd.startswith("mkdir -p"):
            return (0, "")
        if cmd.startswith("chmod 755 %s && sha256sum" % RX):
            return (0, PIN)
        if cmd.startswith("pkill"):
            return (0, "")
        if cmd.startswith("pgrep -f"):
            return (0, "")                      # nothing of ours is running
        if cmd == "setprop dji.glasses_service 0":
            self._ui_stopped = True
            return (0, "")
        if cmd == "getprop init.svc.dji_glasses":
            return (0, "stopped") if self._ui_stopped else (0, "running")
        if cmd.startswith("grep -c 0x1c00"):
            return (0, "0")
        if cmd.startswith("nohup %s" % RX):
            return (0, "")
        if cmd.startswith('grep -i ":%s' % PORT_HEX):
            return (0, "   1: 00000000:15C4 00000000:0000 0A")   # LISTEN
        if cmd.startswith("tail -n"):
            return (0, "")
        if cmd.startswith("rm -rf"):
            return (0, "")
        if cmd == "setprop dji.glasses_service 1":
            self._ui_stopped = False
            return (0, "")
        if cmd == "getprop dji.glasses_service":
            return (0, "1")
        if cmd.startswith("grep -q 0x1c00"):
            return (0, "0")
        return (0, "")

    def enable_developer_access(self):
        self._rec("enable_developer_access")
        self._adb_on = True
        return True, ""

    def adb_forward(self, local_port, remote_port):
        self._rec("adb-forward: tcp:%d->tcp:%d" % (local_port, remote_port))
        return True, ""

    def adb_remove_forward(self, local_port):
        self._rec("adb-remove-forward: tcp:%d" % local_port)

    def ping_host(self, host):
        self._rec("ping: " + host)
        return True

    def usb_state(self):
        self._rec("usb_state")
        return "ready"

    def bind_winusb(self):
        self._rec("bind_winusb")
        return True, ""

    def detect_encoder(self, only="", first=True):
        self._rec("detect_encoder: only=%r" % only)
        return ["d3d11-nvenc"]

    def receiver_bytes(self):
        self._rec("receiver_bytes")
        return (ROOT / "goggles-mods" / "dist-n3-video0" / "n3_video0_rx").read_bytes()

    def push_file(self, local_bytes, remote_path):
        self._rec("push: %d bytes -> %s" % (len(local_bytes), remote_path))
        self._rx_pushed = True
        return True, ""

    def ensure_host_ip(self):
        self._rec("ensure_host_ip")
        return "HASIP"

    def connect_stream(self, host, port):
        self._rec("connect_stream: %s:%d" % (host, port))
        raise AssertionError("the twin does not run the real stream")

    def sleep(self, seconds):
        self._rec("sleep: %g" % seconds)

    def now(self):
        self.clock += 0.001
        return self.clock

    def find_ffmpeg(self):
        return "ffmpeg"


# The v0.6.3 chain, transcribed step for step from OpenN3Display src/openn3display/
# {stream_checks,device}.py and adapted by this lane's decisions D1-D4, for the default
# usb-adb "Plug and play" transport. Written as LITERAL strings on purpose: it must not be
# derived from n3_screen's own constants, so if the module's command text, order or waits
# drift from this transcript the twin fails. Every command, in order, with every wait.
EXPECTED_USB_ADB = [
    # run_checks: usb, adb(=enable developer access), compat, analog, encoder, (network skipped)
    "usb_state",
    "shell: id",
    "enable_developer_access",
    "shell: id",
    "shell: echo DEV=$(getprop ro.product.device); "
    "echo FW=$(getprop dji.prop.external_version)$(getprop ro.build.version.incremental)",
    "shell: pgrep -x s2_sdr_daemon >/dev/null 2>&1 && echo ON || echo IDLE",
    "detect_encoder: only=''",
    # sync_receiver: SHA before push, push, SHA after (D3 folder: our own shramko-n3)
    "receiver_bytes",
    'shell: sha256sum /data/local/tmp/shramko-n3/n3_video0_rx 2>/dev/null | cut -d" " -f1',
    "shell: mkdir -p /data/local/tmp/shramko-n3",
    "push: 38000 bytes -> /data/local/tmp/shramko-n3/n3_video0_rx",
    'shell: chmod 755 /data/local/tmp/shramko-n3/n3_video0_rx && '
    'sha256sum /data/local/tmp/shramko-n3/n3_video0_rx | cut -d" " -f1',
    # verify_device_receiver: SHA again right before launch
    'shell: sha256sum /data/local/tmp/shramko-n3/n3_video0_rx 2>/dev/null | cut -d" " -f1',
    # stop any old receiver of ours (D3: by folder path; pgrep bracketed so it never self-matches)
    "shell: pkill -f 'shramko-n3/n3_video0_rx' 2>/dev/null || true",
    "shell: pgrep -f '[s]hramko-n3/n3_video0_rx' 2>/dev/null",
    # stop_stock_ui
    "shell: setprop dji.glasses_service 0",
    "shell: getprop init.svc.dji_glasses",
    "shell: grep -c 0x1c00 /proc/net/unix 2>/dev/null",
    "sleep: 1",
    # launch receiver (OpenN3Display's exact argv)
    "shell: nohup /data/local/tmp/shramko-n3/n3_video0_rx --port 5572 --width 1920 --height 1080 "
    "--nframes 8 --max-queued 3 --hud > /data/local/tmp/shramko-n3/v0.log 2>&1 </dev/null &",
    # wait for LISTEN on TCP 5572 (0x15C4)
    'shell: grep -i ":15C4 .* 0A " /proc/net/tcp /proc/net/tcp6 2>/dev/null',
    # driverless USB-ADB forward (D1: no static IP, no Administrator)
    "adb-forward: tcp:5572->tcp:5572",
]

EXPECTED_RESTORE = [
    "shell: pkill -f 'shramko-n3/n3_video0_rx' 2>/dev/null || true",
    "shell: pgrep -f '[s]hramko-n3/n3_video0_rx' 2>/dev/null",
    "adb-remove-forward: tcp:5572",
    "shell: rm -rf /data/local/tmp/shramko-n3",
    "shell: setprop dji.glasses_service 1",
    "shell: getprop dji.glasses_service",
    "shell: getprop init.svc.dji_glasses",
    "shell: grep -q 0x1c00 /proc/net/unix 2>/dev/null; echo $?",
]


# The same chain for the shipped rndis-tcp transport (the proven bring-up, one host-address
# prompt): check_network sets the host address and pings instead of the USB forward; the video
# goes to 192.168.60.2. Literal transcript, independent of n3_screen's constants.
EXPECTED_RNDIS = [
    "usb_state",
    "shell: id",
    "enable_developer_access",
    "shell: id",
    "shell: echo DEV=$(getprop ro.product.device); "
    "echo FW=$(getprop dji.prop.external_version)$(getprop ro.build.version.incremental)",
    "shell: pgrep -x s2_sdr_daemon >/dev/null 2>&1 && echo ON || echo IDLE",
    "detect_encoder: only=''",
    "ensure_host_ip",
    "ping: 192.168.60.2",
    "receiver_bytes",
    'shell: sha256sum /data/local/tmp/shramko-n3/n3_video0_rx 2>/dev/null | cut -d" " -f1',
    "shell: mkdir -p /data/local/tmp/shramko-n3",
    "push: 38000 bytes -> /data/local/tmp/shramko-n3/n3_video0_rx",
    'shell: chmod 755 /data/local/tmp/shramko-n3/n3_video0_rx && '
    'sha256sum /data/local/tmp/shramko-n3/n3_video0_rx | cut -d" " -f1',
    'shell: sha256sum /data/local/tmp/shramko-n3/n3_video0_rx 2>/dev/null | cut -d" " -f1',
    "shell: pkill -f 'shramko-n3/n3_video0_rx' 2>/dev/null || true",
    "shell: pgrep -f '[s]hramko-n3/n3_video0_rx' 2>/dev/null",
    "shell: setprop dji.glasses_service 0",
    "shell: getprop init.svc.dji_glasses",
    "shell: grep -c 0x1c00 /proc/net/unix 2>/dev/null",
    "sleep: 1",
    "shell: nohup /data/local/tmp/shramko-n3/n3_video0_rx --port 5572 --width 1920 --height 1080 "
    "--nframes 8 --max-queued 3 --hud > /data/local/tmp/shramko-n3/v0.log 2>&1 </dev/null &",
    'shell: grep -i ":15C4 .* 0A " /proc/net/tcp /proc/net/tcp6 2>/dev/null',
    "ping: 192.168.60.2",
]


def test_twin_start_matches_openn3display_v063_rndis_chain():
    fake = FakeN3()
    screen = n3_screen.N3Screen(fake, n3_screen.N3ScreenConfig(transport="rndis-tcp"), log=lambda *_: None)
    ok, msg = screen.start_receiver()
    assert ok, msg
    assert screen.cfg.effective_host() == "192.168.60.2"
    assert fake.trace == EXPECTED_RNDIS, "\nGOT:\n  " + "\n  ".join(fake.trace)


def test_twin_start_matches_openn3display_v063_usb_adb_chain():
    fake = FakeN3()
    screen = n3_screen.N3Screen(fake, n3_screen.N3ScreenConfig(transport="usb-adb"), log=lambda *_: None)
    ok, msg = screen.start_receiver()
    assert ok, msg
    assert fake.trace == EXPECTED_USB_ADB, "\nGOT:\n  " + "\n  ".join(fake.trace)


def test_twin_restore_brings_the_dji_screen_back():
    fake = FakeN3()
    screen = n3_screen.N3Screen(fake, n3_screen.N3ScreenConfig(transport="usb-adb"), log=lambda *_: None)
    screen.start_receiver()
    fake.trace.clear()
    ok, msg = screen.restore_stock_ui()
    assert ok, msg
    assert fake.trace == EXPECTED_RESTORE, "\nGOT:\n  " + "\n  ".join(fake.trace)


def test_usb_adb_path_sets_no_network_address_and_no_ping():
    """D1: the default (plug and play) path never touches a host address or RNDIS ping."""
    fake = FakeN3()
    screen = n3_screen.N3Screen(fake, n3_screen.N3ScreenConfig(transport="usb-adb"), log=lambda *_: None)
    screen.start_receiver()
    joined = "\n".join(fake.trace)
    assert "ensure_host_ip" not in joined
    assert "ping:" not in joined
    assert "127.0.0.1" == screen.cfg.effective_host()


def test_firmware_and_device_checked_before_the_first_display_change():
    """The compat (device id + firmware) check must come before setprop dji.glasses_service 0."""
    fake = FakeN3()
    screen = n3_screen.N3Screen(fake, n3_screen.N3ScreenConfig(transport="usb-adb"), log=lambda *_: None)
    screen.start_receiver()
    compat = next(i for i, e in enumerate(fake.trace) if e.startswith("shell: echo DEV="))
    stop = next(i for i, e in enumerate(fake.trace) if e == "shell: setprop dji.glasses_service 0")
    push = next(i for i, e in enumerate(fake.trace) if e.startswith("push:"))
    assert compat < stop and compat < push


def test_encoder_settings_are_v063_verbatim_not_the_train181_mix():
    """The FFmpeg command line is v0.6.3's: qsv without the train-181 extras, bufsize 400K."""
    nvenc = " ".join(n3_screen.build_ffmpeg_cmd("ffmpeg", encoder="d3d11-nvenc"))
    assert "-preset p1" in nvenc and "-tune ull" in nvenc and "-zerolatency 1" in nvenc
    assert "-bufsize 400K" in nvenc and "-b:v 12M" in nvenc and "-g 120" in nvenc
    qsv = " ".join(n3_screen.build_ffmpeg_cmd("ffmpeg", encoder="qsv-zc"))
    assert "-profile:v" not in qsv and "-forced_idr" not in qsv and "-idr_interval" not in qsv and "-refs" not in qsv
    assert "-low_delay_brc 1" in qsv and "-bufsize 400K" in qsv


def test_disallowed_firmware_stops_at_compat_before_any_display_change():
    """Coord pt 3: the firmware check protects the goggles. A firmware with no confirmed picture
    stops the chain at the compat check, before the DJI screen is touched, and names 01.00.0900
    (never 'not supported')."""
    fake = FakeN3(fw="01.00.1100")
    screen = n3_screen.N3Screen(fake, n3_screen.N3ScreenConfig(transport="usb-adb"), log=lambda *_: None)
    ok, msg = screen.start_receiver()
    assert not ok
    assert "01.00.0900" in msg and "not supported" not in msg.lower()
    assert "shell: setprop dji.glasses_service 0" not in fake.trace
    assert not any(e.startswith("push:") for e in fake.trace)


def test_wire_framing_is_u32le_length_prefixed_and_idr_detected():
    au = n3_screen.AUD + b"\x00\x00\x01\x65rest"           # nal_unit_type 5 = IDR
    import struct
    framed = n3_screen.frame_au(au)
    assert framed[:4] == struct.pack("<I", len(au)) and framed[4:] == au
    nal_type, is_idr = n3_screen.analyze_au(au)
    assert is_idr == 1 and nal_type == 5


# -------------------------------------------------------------- negative control


def test_negative_control_the_earlier_1_8_x_path_is_not_the_v063_chain():
    """The earlier path (orchestrator/n3_video0.py) does not turn session ADB on and does not
    set up the driverless USB forward, so it cannot produce the v0.6.3 chain this twin requires."""
    import n3_video0

    sent = []

    def rec_one_shot(cmd):
        sent.append(cmd)
        if cmd.startswith("sha256sum %s" % n3_video0.DEVICE_RX):
            return ""                        # force a push, then report the pin after it
        if "base64 -d" in cmd:
            return n3_video0.RECEIVER_SHA256
        if cmd.startswith("getprop init.svc.dji_glasses"):
            return "stopped"
        if cmd.startswith("grep -i"):
            return "   1: 00000000:15C4 ... 0A"
        if cmd.startswith("pgrep"):
            return "123"
        if "getprop init.svc.dji_glasses" in cmd:
            return "running"
        return ""

    class _NullSock:
        def setsockopt(self, *a):
            pass

        def sendall(self, *a):
            pass

        def close(self):
            pass

    # Drive the old path far enough to record its command stream; the stream itself is a no-op.
    try:
        n3_video0.run(log=lambda *_: None, one_shot=rec_one_shot,
                      connector=lambda a: _NullSock(), ffmpeg="ffmpeg",
                      _stop=__import__("threading").Event())
    except Exception:
        pass
    joined = "\n".join(sent)
    # v0.6.3 hallmarks the old path lacks:
    assert n3_screen.ENABLE_ADB_CMD not in joined, "old path should not enable session ADB"
    assert "sys.usb.config none" not in joined
    assert not any(c.startswith("adb forward") for c in sent), "old path has no driverless USB forward"
    # It issued commands over the old channel but never produced the v0.6.3 session-ADB chain.
    assert sent, "the old path should have issued at least one command"


# -- D2 enable transcript: faithful on root ADB, deliberately divergent on sys.usb.config (B-063) --
# The twin above fakes enable_developer_access to a single recorded step. This closes that gap: it
# compares the REAL bring-up transcript (orchestrator/n3_transport.RealN3Device + n3_onebutton) with
# OpenN3Display v0.6.3's enable_adb_session (device.py:725-730, read-only copy at tag v0.6.3). Both
# turn root session ADB on; v0.6.3 adds a `sys.usb.config` composition toggle, ours never does (D2 /
# bug B-063: a sys.usb.config write bricked a user's USB, so we leave the composition untouched and
# bring adb up over the stock RNDIS link instead). A reboot returns either to stock.
REF_V063_ENABLE = (
    "sh /data/dji/boot-adb.sh 2>/dev/null || "
    "(/system/bin/adb kill-server 2>/dev/null; setprop service.adb.root 1; "
    "setprop sys.usb.config none; sleep 1; "
    "setprop sys.usb.config rndis,mass_storage,bulk,acm,adb)"
)


def test_enable_both_turn_root_adb_on_but_only_v063_writes_sys_usb_config():
    import n3_onebutton
    ours = n3_onebutton.ADB_TCP_ON
    # Faithful where it must be: both ask for a root session ADB.
    assert "setprop service.adb.root 1" in REF_V063_ENABLE
    assert "setprop service.adb.root 1" in ours
    # The deliberate divergence (D2 / B-063): v0.6.3 toggles the USB composition, we never do.
    assert "sys.usb.config" in REF_V063_ENABLE
    assert "sys.usb.config" not in ours, "D2/B-063: our enable must never write sys.usb.config"
    # Instead we bring adb up on the stock link over TCP (the shipped analog bring-up).
    assert "service.adb.tcp.port %d" % n3_onebutton.ADB_PORT in ours
    assert "stop adbd" in ours and "start adbd" in ours


def test_enable_developer_access_transcript_is_the_proven_analog_bringup(monkeypatch):
    """The real RealN3Device.enable_developer_access does, in order: bind WinUSB (never Zadig), open
    the control channel, make the PC reachable (fw 0900 DHCPs it), save the goggles' adb settings,
    send ADB_TCP_ON over the channel, then `adb connect 192.168.60.2:5555`. No sys.usb.config write."""
    import n3_adb
    import n3_onebutton
    import n3_transport

    events = []
    monkeypatch.setattr(n3_transport.RealN3Device, "bind_winusb", lambda self: (events.append("bind"), (True, ""))[1])
    monkeypatch.setattr(n3_adb, "run", lambda log=None, **k: (events.append("open"), 0)[1])
    monkeypatch.setattr(n3_transport.RealN3Device, "ensure_host_ip", lambda self: (events.append("host_ip"), "HASIP")[1])
    monkeypatch.setattr(n3_onebutton, "read_adb_props", lambda shot: (events.append("read_props"), {"service.adb.root": "0"})[1])
    monkeypatch.setattr(n3_adb, "one_shot", lambda cmd, **k: (events.append(("shot", cmd)), "")[1])

    class _FakeAdb:
        def _run(self, cmd, **k):
            events.append(("adb", list(cmd)))
            class R:  # noqa: D401
                returncode, stdout, stderr = 0, "", ""
            return R()
    monkeypatch.setattr(n3_transport.RealN3Device, "_ensure_adb", lambda self: _FakeAdb())

    dev = n3_transport.RealN3Device(firmware="01.00.0900", log=lambda *_: None)
    ok, msg = dev.enable_developer_access()
    assert ok, msg

    # Exact ordered transcript of the bring-up.
    assert events == [
        "bind",                                            # WinUSB bound by us (D4), before the first open
        "open",                                            # control channel opens over that WinUSB driver
        "host_ip",                                         # PC reachable on the goggles network (no prompt on 0900)
        "read_props",                                      # the goggles' adb settings kept for rollback
        ("shot", n3_onebutton.ADB_TCP_ON),                 # root session ADB over the stock link -- no sys.usb.config
        ("adb", ["connect", n3_transport.ADB_TCP_SERIAL]),  # adb attaches over 192.168.60.2:5555
    ], events
    # Idempotent: a second call (the chain's check_adb) issues nothing new.
    before = len(events)
    assert dev.enable_developer_access() == (True, "")
    assert len(events) == before
