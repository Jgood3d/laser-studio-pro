"""Stencil Studio in Laser Studio Pro: opening of the Studio window and theme followed live.

The window is loaded at the first click, with a fallback to a separate process or to the web browser.

    studio = StencilStudioController(window, theme=current_colors, language="fr", dialogs=dialogs)
    studio.export_ready.connect(vector_editor.importer.import_stencil_export)
    action.triggered.connect(studio.open)

The controller knows nothing of Laser Studio Pro: it receives its colours (`theme()` -> dictionary, see
`ui/themes.py`), its language and its dialog boxes (`dialogs.info` / `dialogs.warning`), and announces each
SVG / DXF export with `export_ready(path)`.
"""
import json
import os
import sys
import webbrowser

from PyQt6.QtCore import QObject, QProcess, pyqtSignal
from PyQt6.QtWidgets import QApplication

from ..timing import log, restart
from ..ui import dialog as dialog_module
from ..ui.dialog import StudioDialog
from ..ui.themes import loading_text
from ..ui.window import EXPORT_PREFIX

# Port fixe si libre : garde les réglages du navigateur intégré d'une session à l'autre.
PREFERRED_PORT = 8765
# Messages de Qt qui signalent un QtWebEngine importé trop tard (fenêtre séparée possible).
LATE_WEBENGINE_ERRORS = ("ShareOpenGLContexts", "QtWebEngineWidgets must be imported")


def _server():
    """Server module, imported at the first click.

    It loads OpenCV, SciPy, NumPy..., which the startup of the application does not wait for. The AI model is
    loaded at the first cut-out (`subject_ai.mask`).
    """
    from .. import server
    return server


def diagnostic():
    """Information for a bug report when QtWebEngine does not load.

    Returns:
        A few lines of text: version, Python, import state of QtWebEngine and folder of the Studio.
    """
    from .. import core
    main = getattr(sys.modules.get("__main__"), "__file__", "?")
    return (f"Studio {core.VERSION} | compilé : {bool(getattr(sys, 'frozen', False))} | Python {sys.version.split()[0]}\n"
            f"programme principal : {main}\n"
            f"QtWebEngineWidgets déjà importé : {'PyQt6.QtWebEngineWidgets' in sys.modules} | "
            f"QtWebEngineCore : {'PyQt6.QtWebEngineCore' in sys.modules}\n"
            f"dossier du Studio : {os.path.dirname(os.path.dirname(os.path.abspath(__file__)))}")


class StencilStudioController(QObject):
    """Opens the Stencil Studio window and reports its exports.

    `window` is the parent window; `theme()` returns the current colours of the page; `language` is that of the
    loading message; `dialogs` shows the messages. The signal `export_ready` carries the path of an exported file.
    """

    export_ready = pyqtSignal(str)

    def __init__(self, window, *, theme, language, dialogs, parent=None):
        super().__init__(parent)
        self.window = window
        self._theme = theme
        self.language = language
        self.dialogs = dialogs
        self.dialog = None
        self._process = None
        self._server = None               # (serveur, port)
        app = QApplication.instance()
        if app is not None:
            app.aboutToQuit.connect(self.shutdown)

    # -- serveur et fenêtre

    def _url(self):
        if self._server is None:
            log("serveur : démarrage")
            self._server = _server().start_server(PREFERRED_PORT)
            log(f"serveur local démarré (port {self._server[1]})")
        return f"http://127.0.0.1:{self._server[1]}/"

    def _new_dialog(self):
        dlg = StudioDialog(self.window, self._theme(), loading_text(self.language))
        dlg.export_downloaded.connect(self.export_ready)
        self.dialog = dlg
        return dlg

    def set_theme(self, colors):
        """Follow a theme change of the application.

        Args:
            colors: Colours of the new theme (see `ui/themes.py`).
        """
        if self.dialog is not None:
            self.dialog.set_theme(colors)

    def shutdown(self):
        """Stop the local server, if started."""
        if self._server is None:
            return
        srv, self._server = self._server[0], None
        srv.shutdown()
        srv.server_close()

    # -- ouverture

    def open(self):
        """"Tools > Stencil Studio": create the window at the first call, then show it again."""
        if not dialog_module.HAVE_WEBENGINE:
            self._open_without_webengine()
            return
        restart()
        log("clic : ouverture demandée")
        dlg = self.dialog or self._new_dialog()        # coque légère, la partie lente vient après l'affichage
        dlg.set_theme(self._theme())
        if not dlg.opened_once:
            dlg.opened_once = True
            dlg.setWindowOpacity(0.0)    # invisible : ni flash blanc, ni page dessinée à moitié pendant le chargement
            dlg.showMaximized()
            QApplication.processEvents()
            dlg.show_splash()            # message de chargement ; la page rend la fenêtre visible
        else:
            dlg.showMaximized()          # réouvertures : toujours maximisé
        dlg.raise_()
        dlg.activateWindow()
        if not dlg.has_page():
            QApplication.processEvents()      # la fenêtre (fond au thème) s'affiche avant la création de la vue web
            log("fenêtre affichée")
            dlg.load(self._url())

    def _open_without_webengine(self):
        """Open the Studio when QtWebEngine is unavailable.

        In a separate window if Qt only refused it (imported too late), otherwise in the web browser, with the
        explanation.
        """
        if self._process is not None and self._process.state() != QProcess.ProcessState.NotRunning:
            return                    # déja ouverte
        err = dialog_module.WEBENGINE_ERROR or "?"
        late = any(text in err for text in LATE_WEBENGINE_ERRORS)
        if late and self._open_external():
            return
        webbrowser.open(self._url())
        if late:
            hint = ("PyQt6-WebEngine est bien installé, mais Qt l'exige AVANT la création de la fenêtre de LSP.\n"
                    "Dans le fichier principal de LSP, tout en haut (avant QApplication), ajoute :\n"
                    "    from PyQt6 import QtWebEngineWidgets  # noqa")
        else:
            hint = ("Installe-le avec CE Python (celui qui lance LSP) :\n"
                    f"    \"{sys.executable}\" -m pip install -U PyQt6 PyQt6-WebEngine\n"
                    "(les versions de PyQt6, PyQt6-Qt6, PyQt6-WebEngine et PyQt6-WebEngine-Qt6 doivent être les mêmes)")
        self.dialogs.info(
            "Stencil Studio",
            "Le moteur web de Qt n'a pas pu être chargé : le Studio s'ouvre dans le navigateur.\n"
            "Les fichiers exportés iront dans le dossier Téléchargements (à importer dans LSP).\n\n"
            f"Raison : {err}\n\n{hint}\n\n--- Diagnostic (à me transmettre) ---\n{diagnostic()}")

    def _open_external(self):
        """Start the Studio in its own process (its own Qt window); its exports come back through `export_ready`.

        Returns:
            True if the process started within 5 s.
        """
        package_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        proc = QProcess(self)
        proc.setWorkingDirectory(os.path.dirname(package_dir))
        proc.setProgram(sys.executable)
        args = ["--theme", json.dumps(self._theme()), "--lang", self.language]
        if getattr(sys, "frozen", False):      # LSP compilé : on relance l'exécutable avec un argument (voir main.py)
            proc.setArguments(["--stencil-studio", *args])
        else:
            proc.setArguments(["-m", f"{os.path.basename(package_dir)}.ui.window", *args])
        state = {"buf": b"", "got": False}

        def read():
            state["buf"] += bytes(proc.readAllStandardOutput())
            while b"\n" in state["buf"]:
                line, state["buf"] = state["buf"].split(b"\n", 1)
                line = line.decode("utf-8", "replace").strip()
                if line.startswith(EXPORT_PREFIX):
                    state["got"] = True
                    self.export_ready.emit(line[len(EXPORT_PREFIX):])

        def done(code, _status):
            if code != 0 and not state["got"]:
                err = bytes(proc.readAllStandardError()).decode("utf-8", "replace")[-600:]
                self.dialogs.warning("Stencil Studio", "La fenêtre séparée du Studio n'a pas pu démarrer.\n\n" + err)

        proc.readyReadStandardOutput.connect(read)
        proc.finished.connect(done)
        proc.start()
        self._process = proc
        return proc.waitForStarted(5000)
