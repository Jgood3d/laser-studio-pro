"""Settings window opened from the menu bar (Machine & Profiles, GRBL configuration).

The window hosts an already built settings page (its widgets remain the same objects: all the code which reads
them keeps working) in a scrollable area. Not modal: the window can be kept open while working. Closing it only
hides it; its size and position are remembered between two sessions.
"""
from PyQt6.QtCore import QSize
from PyQt6.QtWidgets import QDialog, QScrollArea, QVBoxLayout

from laser_studio.core.preferences import ui_preferences
from laser_studio.ui.widgets.screen_fit import available_size, fit_to_screen


class SettingsWindow(QDialog):
    """Non modal window showing one settings page."""

    def __init__(self, parent, title, page, key, default_width=560):
        super().__init__(parent)
        self._key = key
        self.page = page
        self.setWindowTitle(title)
        self.setModal(False)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(4, 4, 4, 4)
        if isinstance(page, QScrollArea) or getattr(page, "scrolls_itself", False):
            self.scroll = page                      # déjà défilante : pas de double ascenseur
        else:
            self.scroll = QScrollArea()
            self.scroll.setWidgetResizable(True)
            self.scroll.setWidget(page)
        layout.addWidget(self.scroll)
        self._apply_initial_size(default_width)

    def _apply_initial_size(self, width):
        try:
            height = int(self.screen().availableGeometry().height() * 0.85)
        except (AttributeError, TypeError):
            height = 700
        needed = self._content_width()
        if needed:
            width = max(width, needed)
        self.resize(width, min(max(height, 420), 1000))
        saved = ui_preferences().get(f"settings_window/{self._key}/geometry")
        if saved:
            self.restoreGeometry(saved)
            # Taille mémorisée plus étroite que la page (ancienne largeur fixe
            # de 560 px, police plus grande) : élargie, sinon la page est coupée.
            if needed and self.width() < needed:
                self.resize(needed, self.height())
        # Petit écran (portable à 125 ou 150 %) : la page (minimum des Paramètres : 1180 × 720) et la fenêtre
        # restent dans l'écran, boutons compris ; les pages défilent.
        try:
            margins = self.layout().contentsMargins()
            room = available_size(self) - QSize(margins.left() + margins.right(), margins.top() + margins.bottom())
            self.page.setMinimumSize(self.page.minimumSize().boundedTo(room))
            fit_to_screen(self)
        except (AttributeError, TypeError):     # pas d'écran connu : la taille calculée plus haut reste
            pass

    def _content_width(self):
        """Width which shows the whole page without horizontal scroll bar: its ideal width, plus the vertical scroll
        bar, the frame and the margins. At most 90 % of the screen. None if it cannot be computed.

        Returns:
            The width in pixels, at most 90 % of the screen, or None if it cannot be computed.
        """
        try:
            content = self.scroll.widget()
            content.ensurePolished()
            frame = 2 * self.scroll.frameWidth()
            scrollbar = self.scroll.verticalScrollBar().sizeHint().width()
            margins = self.layout().contentsMargins()
            width = (content.sizeHint().width() + frame + scrollbar
                     + margins.left() + margins.right())
            screen_width = self.screen().availableGeometry().width()
        except (AttributeError, TypeError):
            return None
        return min(width, int(screen_width * 0.9))

    def _remember_geometry(self):
        ui_preferences().set(f"settings_window/{self._key}/geometry", self.saveGeometry())

    def closeEvent(self, event):
        """Remember the geometry before closing.

        Args:
            event: Qt close event.
        """
        self._remember_geometry()
        super().closeEvent(event)

    def done(self, result):
        """Remember the geometry before closing.

        Args:
            result: Qt dialog result code.
        """
        self._remember_geometry()
        super().done(result)

    def bring_to_front(self):
        """Show the window in front of the others."""
        self.show()
        self.raise_()
        self.activateWindow()
