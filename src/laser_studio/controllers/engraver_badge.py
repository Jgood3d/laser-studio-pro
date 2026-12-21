"""Pastille d'état du graveur dans l'en-tête : réunit l'état du graveur du panneau et des gravures suivies
(onglets de suivi, USB ou Compagnon), déjà connus, en une sorte de pastille (models/engraver_badge.py). Ne sonde
rien et n'envoie aucune commande : elle écoute les signaux qui existent.

    badge = EngraverBadgeController(connection, follows, machine_name=machines.current_name)
    badge.changed.connect(header.set_engraver_badge)      # (sorte, pourcentage, infobulle), ou None
    badge.shown_follow()                                   # gravure suivie montrée (clic : son onglet), ou None
"""
from PyQt6.QtCore import QObject, pyqtSignal

from laser_studio.i18n import tr
from laser_studio.models import engraver_badge as eb


class EngraverBadgeController(QObject):
    changed = pyqtSignal(object)

    def __init__(self, connection, follows, *, machine_name=lambda: None, parent=None):
        super().__init__(parent)
        self.connection = connection
        self.follows = follows
        self._machine_name = machine_name
        self._percent = None              # avancement de la gravure du panneau (stream_progress)
        self._shown = None                # (sorte, pourcentage, infobulle) émis en dernier
        self._follow = None
        for signal in (connection.state_changed, connection.status_updated, connection.connection_changed,
                       follows.changed):
            signal.connect(self.refresh)
        connection.stream_progress.connect(self._stream_progress)
        follows.opened.connect(self._follow_opened)

    def _stream_progress(self, current, total):
        self._percent = int(current * 100 / total) if total else None
        self.refresh()

    def _follow_opened(self, follow):
        follow.state_changed.connect(self.refresh)
        follow.progress.connect(self.refresh)
        self.refresh()

    def shown_follow(self):
        """Gravure suivie que montre la pastille (un clic ouvre son onglet), ou None (graveur du panneau)."""
        return self._follow

    def refresh(self, *_args):
        connection = self.connection
        active = [follow for follow in self.follows.follows if follow.active]
        badge = eb.engraver_badge(
            connection.state, hold=(connection.last_state or "").startswith("Hold"),
            percent=self._percent if connection.is_streaming() else None,
            follows=[(f.state, int(f.acked * 100 / f.total) if f.total else None) for f in active])
        self._follow = None if badge is None or badge[2] is None else active[badge[2]]
        shown = None if badge is None else (badge[0], badge[1], self._tooltip(active))
        if shown != self._shown:
            self._shown = shown
            self.changed.emit(shown)

    def _tooltip(self, active):
        follow = self._follow
        if follow is not None:
            lines = [tr("badge.tip_follow").format(machine=follow.label)]
        else:
            lines = [tr("badge.tip").format(machine=self._machine_name() or "—", port=self.connection.port or "—")]
        others = len(active) - (follow is not None)
        if others:
            lines.append(tr("badge.tip_others").format(n=others))
        return "\n".join(lines)
