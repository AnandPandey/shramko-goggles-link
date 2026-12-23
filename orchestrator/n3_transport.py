# SPDX-License-Identifier: AGPL-3.0-or-later
"""Lane 187-n3-whole: the real-hardware DevicePort for orchestrator/n3_screen.py.

n3_screen.py is the faithful OpenN3Display v0.6.3 chain; this module is the one place that
talks to a real DJI Goggles N3. It composes pieces that already run in production for the N3
analog path (orchestrator/n3_onebutton.py), so the way developer access is turned on and the
screen is reached is the proven one, not a new guess:

  * driver (D4, one-button law): bind the in-box WinUSB driver on the DUML interface ourselves
    (winpnp.bind_winusb); never Zadig, never "run as administrator by hand". A person's own
    driver is remembered and can be given back.
  * developer access (D2): open the USB control channel over the WinUSB driver we bound on MI_04
    (n3_adb.open_link now opens WinUSB first, never Zadig/libusb0), then turn root adb on over the
    stock RNDIS link (adb over TCP on 192.168.60.2:5555), exactly as the shipped analog path does.
    The USB composition is never changed (no sys.usb.config write), so bug B-063 cannot recur. The
    goggles' previous adb settings are read first and put back on stop.
  * transport = usb-adb (D1 default): the video is forwarded over the adb link to 127.0.0.1:5572,
    so it needs no address of its own. The control adb still runs over the stock RNDIS link
    (192.168.60.2:5555); the PC's address on that network is handed out by the goggles on fw 0900
    (no prompt) and, on older firmware only, set by our program after one Windows "Yes" -- never a
    typed address and never "run as administrator". No path asks the person to install anything.
    rndis-tcp (video straight to 192.168.60.2:5572) stays in n3_screen as the fallback.
  * shell / push / adb forward: orchestrator/deploy_goggles3.Adb pinned to the N3's TCP serial.
  * encoder probe and ffmpeg: eyepiece-pc/eyepiece_pc.py.

NOT proven here: nothing in this file was run against a real N3 (no goggles on this PC). The
chain it drives is proven faithful by the twin (tests/test_n3_screen_twin.py); the driver step
(WinUSB bound by us) and the control-channel open over that WinUSB driver are law-compliant by
construction (no Zadig, no libusb0, no sys.usb.config write), but the on-wire developer-enable
and the resulting picture are NOT validated on an N3 from here. A first N3 owner's run is the
next step (no-device.md rule 4); see docs/wip/187-n3-whole.md.

Credit: OpenN3Display (nitinbngowda), GPL-3.0-or-later, tag v0.6.3.
"""
from __future__ import annotations

import os
import sys

import n3_screen


ADB_TCP_SERIAL = "192.168.60.2:5555"   # n3_onebutton HOST:ADB_PORT


class RealN3Device(n3_screen.DevicePort):
    """A DevicePort backed by the proven N3 analog bring-up and real adb over the RNDIS link."""

    def __init__(self, firmware=None, log=n3_screen.say):
        self.firmware = firmware
        self.log = log
        self._adb = None               # deploy_goggles3.Adb, set once developer access is on
        self._saved_adb_props = None    # the goggles' adb settings before we changed them (rollback)
        self._channel_open = False      # the USB control channel (closed on stop)
        self._dev_access_ok = False     # enable_developer_access is idempotent: it runs once

    # -- helpers --
    def _shot(self, cmd):
        import n3_adb
        return n3_adb.one_shot(cmd)

    def _ensure_adb(self):
        if self._adb is None:
            import deploy_goggles3 as deploy
            self._adb = deploy.Adb(deploy.find_adb(log=self.log), serial=ADB_TCP_SERIAL)
        return self._adb

    # -- DevicePort: driver --
    def _mi04(self):
        """The DUML control interface node (MI_04) of the goggles, or None."""
        import winpnp
        import goggles_usb
        return next((n for n in winpnp.usb_nodes() if n.get("mi") == goggles_usb.DUML_MI), None)

    def usb_state(self):
        """'ready' if the DUML control interface (MI_04) is on WinUSB, 'needs_driver' if it needs
        binding, 'absent'/'no_interface' otherwise. Read-only."""
        if sys.platform != "win32":
            return "unknown"
        try:
            import winpnp
            nodes = winpnp.usb_nodes()
            if not winpnp.dji_devices(nodes):
                return "absent"
            node = self._mi04()
            if node is None:
                return "no_interface"
            return "ready" if (node.get("service") or "").lower() == "winusb" else "needs_driver"
        except Exception:  # noqa: BLE001
            return "unknown"

    def bind_winusb(self):
        """Bind the in-box WinUSB driver on the DUML control interface (MI_04) ourselves (D4, one-button
        law), through the launcher's elevated helper -- one Windows "Yes", never Zadig, never a typed
        instruction. A no-op when MI_04 is already on WinUSB (no second prompt). The control channel
        (n3_adb.open_link) then opens over that WinUSB driver."""
        try:
            if self.usb_state() == "ready":
                return True, ""
            node = self._mi04()
            if node is None:
                return False, "The goggles' control interface was not found on USB."
            import shramko_goggles_link as launcher
            ok = launcher.setup_winusb(node["id"], "WinUsb Device", "N3 control interface")
            return (True, "") if ok else (False, "The USB driver for the goggles was not set up.")
        except Exception as exc:  # noqa: BLE001
            return False, "Could not set up the USB driver: %s" % (type(exc).__name__)

    # -- DevicePort: developer access (the proven analog bring-up) --
    def enable_developer_access(self):
        """Idempotent. Binds WinUSB first (so the control channel opens over OUR driver, never Zadig),
        opens the channel, makes the PC reachable on the goggles' USB network (fw 0900 DHCPs it; else
        one Windows "Yes", never a typed address), then turns root adb on and connects."""
        if self._dev_access_ok:
            return True, ""
        ok, msg = self.bind_winusb()                     # WinUSB before the FIRST open over MI_04
        if not ok:
            return False, msg
        import n3_adb
        import n3_onebutton
        code = n3_adb.run(log=self.log, firmware=self.firmware)   # opens the control channel over WinUSB
        if code:
            return False, "Could not open the command channel to the goggles."
        self._channel_open = True
        # The PC must be reachable on the goggles' 192.168.60.x network to talk to adb. fw 0900 hands the
        # address out itself (no prompt); otherwise our program sets it after one Windows "Yes".
        outcome = self.ensure_host_ip()
        if outcome in ("NOTFOUND", "INACTIVE", "ERROR", "DENIED"):
            return False, "The PC could not get an address on the goggles' USB network, so the goggles could not be reached."
        # Keep the goggles' adb settings, then turn root adb on over that link.
        try:
            self._saved_adb_props = n3_onebutton.read_adb_props(self._shot)
            self._shot(n3_onebutton.ADB_TCP_ON)
        except Exception as exc:  # noqa: BLE001
            return False, "Could not turn developer access on: %s" % (type(exc).__name__)
        adb = self._ensure_adb()
        adb._run(["connect", ADB_TCP_SERIAL], timeout=10, targeted=False)
        self._dev_access_ok = True
        return True, ""

    # -- DevicePort: shell / push / forward over real adb --
    def shell(self, cmd, timeout=20.0):
        adb = self._ensure_adb()
        r = adb._run(["shell", cmd], timeout=int(max(1, timeout)))
        return r.returncode, (r.stdout or "") + (r.stderr or "")

    def adb_forward(self, local_port, remote_port):
        try:
            self._ensure_adb().forward(local_port)   # tcp:p -> tcp:p
            return True, ""
        except Exception as exc:  # noqa: BLE001
            return False, "adb forward failed: %s" % (type(exc).__name__)

    def adb_remove_forward(self, local_port):
        try:
            self._ensure_adb()._run(["forward", "--remove", "tcp:%d" % local_port], timeout=5)
        except Exception:
            pass

    def push_file(self, data, remote_path):
        import tempfile
        tmp = None
        try:
            with tempfile.NamedTemporaryFile(delete=False, suffix=".bin") as tf:
                tf.write(data)
                tmp = tf.name
            self._ensure_adb().push(tmp, remote_path)
            return True, ""
        except Exception as exc:  # noqa: BLE001
            return False, "%s" % (type(exc).__name__)
        finally:
            if tmp:
                try:
                    os.unlink(tmp)
                except OSError:
                    pass

    # -- DevicePort: network (rndis-tcp), encoder, ffmpeg, receiver --
    def ping_host(self, host):
        import n3_video0
        import subprocess
        flag = "-n" if sys.platform == "win32" else "-c"
        try:
            r = subprocess.run(["ping", flag, "1", host], capture_output=True, timeout=5)
            return r.returncode == 0
        except Exception:
            return False

    def ensure_host_ip(self):
        import n3_adb
        return n3_adb.ensure_host_ip(log=self.log)

    def detect_encoder(self, only="", first=True):
        """The FFmpeg encoder modes that work here, mapped to n3_screen's names."""
        try:
            sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(__file__)), "eyepiece-pc"))
            import eyepiece_pc as ep
            ff = ep.find_ffmpeg()
            got = []
            for enc in ep.gpu_probe_encoders():     # ('h264_qsv', 'h264_nvenc', 'h264_amf')
                name = {"h264_nvenc": "d3d11-nvenc", "h264_qsv": "qsv-zc", "h264_amf": "amf-d3d11"}.get(enc)
                if name and ep.probe_gpu_path(ff, enc, n3_screen.DEFAULT_FPS, (1920, 1080)):
                    got.append(name)
                    if first:
                        break
            return got or ["d3d11-nvenc"]
        except Exception:
            return ["d3d11-nvenc"]

    def receiver_bytes(self):
        import deploy_goggles3 as deploy
        return (deploy.DIST_N3_VIDEO0 / "n3_video0_rx").read_bytes()

    def connect_stream(self, host, port):
        import socket
        return socket.create_connection((host, port), timeout=6)

    def find_ffmpeg(self):
        sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(__file__)), "eyepiece-pc"))
        import eyepiece_pc as ep
        return ep.find_ffmpeg()

    # -- stop: put the goggles back exactly as the analog path does --
    def on_stop(self):
        """Put the adb settings back and close the USB control channel. Called by run_screen's finally."""
        import n3_adb
        import n3_onebutton
        try:
            if self._saved_adb_props is not None and self._adb is not None:
                self.shell(n3_onebutton.restore_cmd(self._saved_adb_props))
        except Exception:
            pass
        try:
            if self._channel_open:
                n3_adb.stop_and_revert(log=self.log)
        except Exception:
            pass


def run_screen(firmware=None, encoder=None, log=n3_screen.say, dev=None):
    """Entry the launcher calls for the N3 picture button: drive the v0.6.3 chain over real hardware.

    The firmware gate has already refused off-list firmware before this is reached (launcher). Default
    transport = usb-adb (D1: the video is forwarded over the adb link to 127.0.0.1, no address step of
    its own); the control adb is the proven bring-up over the stock link (the PC's address is DHCP'd on
    fw 0900, else one Windows "Yes" -- never a typed address, never administrator). `dev` reuses a
    device the launcher already prepared (enable is idempotent), so the Keep pre-flight and the chain
    share one bring-up. n3_screen brings the DJI screen back on every exit.
    """
    cfg = n3_screen.N3ScreenConfig(transport="usb-adb")
    if encoder:
        cfg.encoder = encoder
    if dev is None:
        dev = RealN3Device(firmware=firmware, log=log)
    screen = n3_screen.N3Screen(dev, cfg, log=log)
    try:
        return screen.run()
    finally:
        dev.on_stop()
