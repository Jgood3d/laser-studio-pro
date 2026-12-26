"""Empêcher la mise en veille pendant une gravure, sans Qt (Laser Studio et le Compagnon).

    handle = inhibit_sleep("Gravure en cours", who="Laser Studio Compagnon")
    ...
    handle.release()

Windows : SetThreadExecutionState ; macOS : caffeinate ; Linux : systemd-inhibit (logind). Laser Studio essaie
d'abord D-Bus par Qt (laser_studio/core/power.py). Toujours sûr : en cas d'échec, un NullInhibitor (la gravure
continue, sans blocage). Le blocage est levé à la fin du processus dans tous les cas.
"""
import logging
import os
import subprocess
import sys
import threading

log = logging.getLogger("laser_common.power")

LINUX_START_CHECK = 2.0      # secondes : systemd-inhibit refusé (polkit) s'arrête aussitôt


class NullInhibitor:
    """Aucun moyen disponible : ne fait rien."""

    def release(self):
        """Rien à libérer."""


class WindowsInhibitor:
    """Blocage de la veille par SetThreadExecutionState (`keep_display` : écran allumé aussi)."""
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
        """Rend à Windows sa gestion normale de la veille."""
        self._set(self.ES_CONTINUOUS)


class _ProcessInhibitor:
    """Blocage tenu par un processus fils, arrêté par release()."""

    def release(self):
        if self._proc.poll() is None:
            self._proc.terminate()
            try:
                self._proc.wait(timeout=2)
            except Exception:  # timeout ou processus déjà mort : forcer kill
                self._proc.kill()


class MacInhibitor(_ProcessInhibitor):
    """Blocage de la veille par caffeinate (`keep_display` : écran allumé aussi)."""
    def __init__(self, keep_display):
        args = ["caffeinate", "-i", "-w", str(os.getpid())]
        if keep_display:
            args.insert(2, "-d")
        self._proc = subprocess.Popen(args, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


class LinuxSystemdInhibitor(_ProcessInhibitor):
    """systemd-inhibit --what=sleep:idle[:handle-lid-switch] … tail --pid=<pid> -f /dev/null. Un refus de logind
    (polkit : un service sans session a besoin d'une règle, voir packaging/compagnon) est journalisé, sans faire
    attendre l'appelant."""

    def __init__(self, reason, who, lid=False):
        what = "sleep:idle:handle-lid-switch" if lid else "sleep:idle"
        args = ["systemd-inhibit", f"--what={what}", f"--who={who}", f"--why={reason}", "--mode=block",
                "tail", f"--pid={os.getpid()}", "-f", "/dev/null"]
        self._proc = subprocess.Popen(args, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
        self.refused = None
        threading.Thread(target=self._check_start, name="veille", daemon=True).start()

    def _check_start(self):
        # Ce fil seul lit et ferme stderr : « tail » le garde ouvert jusqu'à la fin du processus, une lecture
        # ne finit donc que si systemd-inhibit a refusé (code positif, tail jamais lancé).
        with self._proc.stderr:
            try:
                self._proc.wait(timeout=LINUX_START_CHECK)
            except subprocess.TimeoutExpired:
                return                                 # toujours là : le blocage tient
            if self._proc.returncode > 0:              # négatif : arrêté par release() (signal)
                self.refused = self._proc.stderr.read().decode("utf-8", "replace").strip()
                log.warning("Mise en veille non bloquée (systemd-inhibit, code %s) : %s", self._proc.returncode,
                            self.refused)


def inhibit_sleep(reason="Gravure en cours", keep_display=False, who="Laser Studio Pro"):
    """Bloque la mise en veille (et, avec `keep_display`, l'extinction de l'écran ; sous Linux, la fermeture du
    capot). Renvoie un objet avec release() ; NullInhibitor si rien n'a marché (raison journalisée)."""
    try:
        if sys.platform == "win32":
            return WindowsInhibitor(keep_display)
        if sys.platform == "darwin":
            return MacInhibitor(keep_display)
        if sys.platform.startswith("linux"):
            return LinuxSystemdInhibitor(reason, who, keep_display)
    except Exception as e:  # API système indisponible ou refus : la gravure continue sans blocage
        log.warning("Mise en veille non bloquée : %s", e)
    return NullInhibitor()
