"""Prevent the computer from sleeping during an engraving.

    from laser_studio.core.power import inhibit_sleep

    handle = inhibit_sleep("Engraving in progress", keep_display=False)
    ...
    handle.release()

Windows, macOS and the Linux fallback (systemd-inhibit) are in laser_common.power, shared with the Compagnon; here,
in addition, blocking through Qt's D-Bus (logind, screen saver), tried first on Linux. If nothing is available, an
empty implementation: the engraving goes on.
"""
from __future__ import annotations

import os
import sys
from typing import Protocol

from laser_common.power import LinuxSystemdInhibitor, MacInhibitor, NullInhibitor, WindowsInhibitor

__all__ = ["NullInhibitor", "SleepInhibitor", "inhibit_sleep", "create_inhibitor", "set_inhibit_factory"]


class SleepInhibitor(Protocol):
    """Sleep blocking in progress, returned by inhibit_sleep."""

    def release(self) -> None:
        """Lift the blocking."""
        ...


# ---------------------------------------------------------------------------
# Linux : logind Inhibit via D-Bus, sinon systemd-inhibit
# ---------------------------------------------------------------------------

class _LinuxDBusInhibitor:
    """Keep open the descriptor returned by login1.Manager.Inhibit."""

    def __init__(self, reason: str, keep_display: bool):
        from PyQt6.QtDBus import QDBusConnection, QDBusInterface, QDBusMessage, QDBusUnixFileDescriptor

        bus = QDBusConnection.systemBus()
        if not bus.isConnected():
            raise RuntimeError("D-Bus system bus unavailable")

        iface = QDBusInterface(
            "org.freedesktop.login1",
            "/org/freedesktop/login1",
            "org.freedesktop.login1.Manager",
            bus,
        )
        if not iface.isValid():
            raise RuntimeError("login1 Manager unavailable")

        what = "sleep:idle"
        reply = iface.call("Inhibit", what, "Laser Studio Pro", reason, "block")
        if reply.type() != QDBusMessage.MessageType.ReplyMessage:
            raise RuntimeError(reply.errorMessage() or "Inhibit failed")

        args = reply.arguments()
        if not args:
            raise RuntimeError("Inhibit returned no file descriptor")
        fd_obj = args[0]
        if isinstance(fd_obj, QDBusUnixFileDescriptor):
            self._fd = os.dup(fd_obj.fileDescriptor())
        else:
            self._fd = int(fd_obj)

        self._screensaver_cookie = None
        if keep_display:
            self._screensaver_cookie = self._inhibit_screensaver(bus, reason)

    def _inhibit_screensaver(self, bus, reason: str):
        try:
            from PyQt6.QtDBus import QDBusInterface, QDBusMessage
            iface = QDBusInterface(
                "org.freedesktop.ScreenSaver",
                "/org/freedesktop/ScreenSaver",
                "org.freedesktop.ScreenSaver",
                bus,
            )
            if not iface.isValid():
                return None
            reply = iface.call("Inhibit", "Laser Studio Pro", reason)
            if reply.type() == QDBusMessage.MessageType.ReplyMessage and reply.arguments():
                return int(reply.arguments()[0])
        except Exception:  # ScreenSaver absent ou D-Bus en échec : pas d'inhibition écran
            return None
        return None

    def release(self) -> None:
        if getattr(self, "_fd", None) is not None:
            try:
                os.close(self._fd)
            except OSError:
                pass
            self._fd = None
        if self._screensaver_cookie is not None:
            try:
                from PyQt6.QtDBus import QDBusConnection, QDBusInterface
                bus = QDBusConnection.systemBus()
                iface = QDBusInterface(
                    "org.freedesktop.ScreenSaver",
                    "/org/freedesktop/ScreenSaver",
                    "org.freedesktop.ScreenSaver",
                    bus,
                )
                if iface.isValid():
                    iface.call("UnInhibit", self._screensaver_cookie)
            except Exception:  # UnInhibit best-effort : le descripteur sleep est déjà fermé
                pass
            self._screensaver_cookie = None


def _linux_inhibit(reason: str, keep_display: bool) -> SleepInhibitor:
    try:
        return _LinuxDBusInhibitor(reason, keep_display)
    except Exception:  # D-Bus / logind indisponible : essayer systemd-inhibit
        pass
    try:
        return LinuxSystemdInhibitor(reason, "Laser Studio Pro", keep_display)
    except Exception:  # systemd-inhibit absent ou échec : pas de blocage
        pass
    return NullInhibitor()


def inhibit_sleep(reason: str = "Gravure en cours", keep_display: bool = False) -> SleepInhibitor:
    """Block sleep (and optionally turning off the screen).

    Return an object with `release()`. Always safe: on failure, returns a `NullInhibitor` (the engraving is not
    blocked).

    Args:
        reason: text shown by the system.
        keep_display: True to also keep the screen on.

    Returns:
        The inhibitor to release.
    """
    try:
        platform = sys.platform
        if platform == "win32":
            return WindowsInhibitor(keep_display)
        if platform == "darwin":
            return MacInhibitor(keep_display)
        if platform.startswith("linux"):
            return _linux_inhibit(reason, keep_display)
    except Exception:  # API système indisponible : la gravure continue sans blocage
        pass
    return NullInhibitor()


# Point d'extension pour les tests : remplacer la fabrique.
_factory = inhibit_sleep


def set_inhibit_factory(factory) -> None:
    """Replace `inhibit_sleep` (tests). Pass `None` to restore.

    Args:
        factory: called like inhibit_sleep(), None to restore it.
    """
    global _factory
    _factory = factory if factory is not None else inhibit_sleep


def create_inhibitor(reason: str = "Gravure en cours", keep_display: bool = False) -> SleepInhibitor:
    """Like `inhibit_sleep`, but goes through the factory (can be overridden in tests).

    Args:
        reason: text shown by the system.
        keep_display: True to also keep the screen on.

    Returns:
        The inhibitor to release.
    """
    return _factory(reason, keep_display)
