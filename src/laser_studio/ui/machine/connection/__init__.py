"""Connection panel to the engraver: port, refresh, connection.

Usage:

    from laser_studio.ui.machine.connection import ConnectionPanel

    panel = ConnectionPanel(ports_model)
    panel.connect_requested.connect(engraver.toggle_connection)
    panel.set_connected(True)
"""

from laser_studio.ui.machine.connection.help_dialog import port_help_dialog
from laser_studio.ui.machine.connection.panel import ConnectionPanel

__all__ = ["ConnectionPanel", "port_help_dialog"]
