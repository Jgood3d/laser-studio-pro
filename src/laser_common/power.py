"""Prevent sleep during an engraving, without Qt (Laser Studio and the Compagnon).

    handle = inhibit_sleep("Engraving in progress", who="Laser Studio Compagnon")
    ...
    handle.release()

Windows: SetThreadExecutionState; macOS: caffeinate; Linux: systemd-inhibit (logind). Laser Studio first tries
D-Bus through Qt (laser_studio/core/power.py). Always safe: on failure, a NullInhibitor (the engraving goes on,
without blocking). The blocking is lifted at the end of the process in all cases.
"""
import logging
import os
import subprocess
import sys
import threading

log = logging.getLogger("laser_common.power")

LINUX_START_CHECK = 2.0      # seconds: a systemd-inhibit refusal (polkit) stops right away


class NullInhibitor:
    """No means available: does nothing."""

    def release(self):
        """Nothing to release."""


class WindowsInhibitor:
    """Sleep blocking through SetThreadExecutionState (`keep_display`: screen kept on too)."""
    ES_CONTINUOUS = 0x80000000
    ES_SYSTEM_REQUIRED = 0x00000001
    ES_DISPLAY_REQUIRED = 0x00000002

    def __init__(self, keep_display):
        import ctypes
        self._set = ctypes.windll.kernel32.SetThreadExecutionState
        flags = self.ES_CONTINUOUS | self.ES_SYSTEM_REQUIRED
        if keep_display:
            flags |= self.ES_DISPLAY_REQUIRED
        self._set(flags)

    def release(self):
        """Give Windows back its normal sleep management."""
        self._set(self.ES_CONTINUOUS)


class _ProcessInhibitor:
    """Blocking held by a child process, stopped by release()."""

    def release(self):
        if self._proc.poll() is None:
            self._proc.terminate()
            try:
                self._proc.wait(timeout=2)
            except Exception:  # timeout or process already dead: force kill
                self._proc.kill()


class MacInhibitor(_ProcessInhibitor):
    """Sleep blocking through caffeinate (`keep_display`: screen kept on too)."""
    def __init__(self, keep_display):
        args = ["caffeinate", "-i", "-w", str(os.getpid())]
        if keep_display:
            args.insert(2, "-d")
        self._proc = subprocess.Popen(args, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


class LinuxSystemdInhibitor(_ProcessInhibitor):
    """systemd-inhibit --what=sleep:idle[:handle-lid-switch] … tail --pid=<pid> -f /dev/null. A refusal from logind
    (polkit: a service without a session needs a rule, see packaging/compagnon) is logged, without making the
    caller wait.
    """

    def __init__(self, reason, who, lid=False):
        what = "sleep:idle:handle-lid-switch" if lid else "sleep:idle"
        args = ["systemd-inhibit", f"--what={what}", f"--who={who}", f"--why={reason}", "--mode=block",
                "tail", f"--pid={os.getpid()}", "-f", "/dev/null"]
        self._proc = subprocess.Popen(args, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
        self.refused = None
        threading.Thread(target=self._check_start, name="veille", daemon=True).start()

    def _check_start(self):
        # This thread alone reads and closes stderr: "tail" keeps it open until the end of the process, so a read
        # only ends if systemd-inhibit refused (positive code, tail never started).
        with self._proc.stderr:
            try:
                self._proc.wait(timeout=LINUX_START_CHECK)
            except subprocess.TimeoutExpired:
                return                                 # still there: the block holds
            if self._proc.returncode > 0:              # negative: stopped by release() (signal)
                self.refused = self._proc.stderr.read().decode("utf-8", "replace").strip()
                log.warning("Mise en veille non bloquée (systemd-inhibit, code %s) : %s", self._proc.returncode,
                            self.refused)


def inhibit_sleep(reason="Gravure en cours", keep_display=False, who="Laser Studio Pro"):
    """Block sleep (and, with `keep_display`, turning off the screen; on Linux, closing the lid). Return an object
    with release(); NullInhibitor if nothing worked (reason logged).

    Args:
        reason: shown by the system to explain the block.
        keep_display: also keep the screen on (and, on Linux, ignore the lid).
        who: name of the application, used on Linux.

    Returns:
        An inhibitor with a `release()` method; `NullInhibitor` on failure.
    """
    try:
        if sys.platform == "win32":
            return WindowsInhibitor(keep_display)
        if sys.platform == "darwin":
            return MacInhibitor(keep_display)
        if sys.platform.startswith("linux"):
            return LinuxSystemdInhibitor(reason, who, keep_display)
    except Exception as e:  # system API unavailable or refusal: the engraving continues without blocking sleep
        log.warning("Mise en veille non bloquée : %s", e)
    return NullInhibitor()
