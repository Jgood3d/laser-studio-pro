"""(Optional) contract between the generators window and the page of a tool, lent to plugins by plugin_ui.

A page which follows it has no buttons of its own: it creates `self.page_state = PageState(self, reset_tip=…)`
and writes its state there; the window shows it in its common footer ("Import" enabled or greyed out and its
text, state of the preview or error in the middle). It also has, if needed, `reset_settings()`, called by
"Reset". "Import" calls `accept()` of the page, like its former OK button.

A page without `page_state` receives a neutral one from the window: "Import" always enabled.
"""
from PyQt6.QtCore import QObject, pyqtSignal

LEVELS = ("", "busy", "error")


class PageState(QObject):
    """State of a page, read by the window at each `changed`:

    - `ready`: "Import" enabled;
    - `import_text`: text of the button ("Poser 10 porte-clés"), "" for "Import";
    - `status`: text in the middle of the footer ("Aperçu à jour", the error message…);
    - `level`: "" (information), "busy" (computation in progress) or "error" (in red, with Import greyed out by
      the page);
    - `reset_tip`: tooltip of "Reset" (what is put back, what stays).
    """
    changed = pyqtSignal()

    def __init__(self, parent=None, reset_tip=""):
        super().__init__(parent)
        self.ready = True
        self.import_text = ""
        self.status = ""
        self.level = ""
        self.reset_tip = reset_tip

    def update(self, **values):
        """Change the given values (ready=…, status=…); `changed` only if one really changes.

        Args:
            values: new values among ready, import_text, status and level (one of LEVELS).

        Raises:
            AttributeError: unknown value name.
            ValueError: unknown level.
        """
        changed = False
        for name, value in values.items():
            if name not in ("ready", "import_text", "status", "level"):
                raise AttributeError(name)
            if name == "level" and value not in LEVELS:
                raise ValueError(value)
            if getattr(self, name) != value:
                setattr(self, name, value)
                changed = True
        if changed:
            self.changed.emit()
