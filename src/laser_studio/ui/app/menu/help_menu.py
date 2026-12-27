"""Help menu: version, action search, documentation, videos (YouTube), first steps, diagnostic log, then
"À propos et soutien" (about and support: support, community, ko-fi).
"""

from PyQt6.QtWidgets import QMenu

from laser_studio.i18n import tr


class HelpMenu(QMenu):
    """Help menu: version (not clickable), then the dialog boxes."""

    def __init__(self, actions, parent=None):
        super().__init__(tr("menu.help"), parent)
        self.addAction(actions.version)
        self.addSeparator()
        self.addAction(actions.search)
        self.addAction(actions.documentation)
        self.addAction(actions.videos)
        self.addAction(actions.first_steps)
        self.addAction(actions.diagnostic_log)
        self.addSeparator()
        self.addAction(actions.about)
