"""Qt window of Stencil Studio: the web page of the Studio in a QWebEngineView, with the colours of the application.

    dialog = StudioDialog(parent, theme, loading_text("fr"))
    dialog.export_downloaded.connect(import_in_lsp)
    dialog.load("http://127.0.0.1:8765/")

It is a view: the server and the opening are in `controllers/studio.py`. The SVG / DXF exports of the page
are downloaded into a temporary folder then announced by `export_downloaded(path)`; the other files (PDF,
PNG...) open "Save as".
"""
import json
import os
import tempfile

from PyQt6.QtCore import QStandardPaths, QTimer, QUrl, Qt, pyqtSignal
from PyQt6.QtGui import QColor, QPalette
from PyQt6.QtWidgets import QDialog, QFileDialog, QLabel, QStackedLayout

from ..timing import log

try:
    from PyQt6.QtWebEngineWidgets import QWebEngineView
    from PyQt6.QtWebEngineCore import QWebEngineDownloadRequest, QWebEnginePage, QWebEngineProfile
    HAVE_WEBENGINE = True
    WEBENGINE_ERROR = ""
except Exception as _e:  # pragma: no cover  (ImportError, but also DLL / version errors)
    HAVE_WEBENGINE = False
    WEBENGINE_ERROR = f"{type(_e).__name__}: {_e}"

# Maximum delay (ms) before showing the page even if the theme has not answered.
REVEAL_TIMEOUT_MS = 4000
# Extensions imported into the vector editor instead of being saved.
IMPORTED_EXTENSIONS = (".svg", ".dxf")


class StudioDialog(QDialog):
    """Window of the Studio web page.

    `theme` holds the colours of the page (see `ui/themes.py`); `loading` is the text shown while the page loads.
    The signal `export_downloaded` carries the path of a downloaded SVG or DXF file.
    """

    export_downloaded = pyqtSignal(str)

    def __init__(self, parent, theme, loading):
        super().__init__(parent)
        self.theme = theme
        self.opened_once = False      # first visible opening: maximised window
        self.revealed = False
        self.setWindowFlags(Qt.WindowType.Window)
        self.setWindowTitle("Stencil Studio")
        self.resize(1500, 900)
        self._tmp = tempfile.mkdtemp(prefix="stencil_studio_")
        self._loading_text = loading
        self._splash = None
        self.view = None
        # Stack: loading message / web page. The layout gives the view ITS FINAL SIZE even when
        # it is not shown: no more page drawn in a small rectangle before enlarging.
        self._lay = QStackedLayout(self)
        self._lay.setContentsMargins(0, 0, 0, 0)
        self._loading = QLabel(loading, self)     # fills the window while the page is not ready
        self._loading.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._lay.addWidget(self._loading)
        self.setAutoFillBackground(True)
        self._loaded = False
        self._paint_background()           # the window appears right away in the LSP theme colours

    def has_page(self):
        """Tell whether the web view exists.

        Returns:
            True once `load` has been called.
        """
        return self.view is not None

    def load(self, url):
        """Create the web view and load `url` in it (the slow part).

        Apart from `__init__` so that the window can be displayed first, instead of leaving the screen frozen during
        the creation. Does nothing if the view already exists.

        Args:
            url: Address of the local server.
        """
        if self.view is not None:
            return
        store = os.path.join(QStandardPaths.writableLocation(QStandardPaths.StandardLocation.AppDataLocation),
                             "StencilStudio")
        os.makedirs(store, exist_ok=True)
        self.profile = QWebEngineProfile("StencilStudio", self)
        self.profile.setPersistentStoragePath(store)
        self.profile.setCachePath(os.path.join(store, "cache"))
        self.profile.downloadRequested.connect(self._on_download)
        self.view = QWebEngineView(self)
        self.view.setPage(QWebEnginePage(self.profile, self.view))
        self._lay.addWidget(self.view)
        log("vue web créée")
        # Avoids the "flash" of the Studio's original theme: the page stays hidden until the
        # LSP theme has been applied to it (see _apply_theme / _reveal_view).
        self._paint_background()
        QTimer.singleShot(REVEAL_TIMEOUT_MS, self._reveal_view)   # safety net if the theme does not answer
        self.view.loadFinished.connect(self._on_load_finished)
        self.view.load(QUrl(url))
        log("chargement de la page lancé")

    def set_theme(self, theme):
        """Apply new colours (the application changed its theme).

        Args:
            theme: Colours of the page (see `ui/themes.py`).
        """
        self.theme = theme
        self._apply_theme(True)

    def _paint_background(self):
        """Background of the window and page in the theme colours (before any rendering of the page)."""
        bg = self.theme.get("bg", "#232323")
        self.setStyleSheet(f"QDialog {{ background-color: {bg}; }}")
        pal = self.palette()                           # dark background from the first render (no white)
        pal.setColor(QPalette.ColorRole.Window, QColor(bg))
        self.setPalette(pal)
        self._loading.setStyleSheet(f"color: {self.theme.get('mut', '#a8a8a8')}; font-size: 16px;")
        if self.view is not None:
            self.view.page().setBackgroundColor(QColor(bg))

    def show_splash(self):
        """Show a small "Loading..." message while the window of the Studio, still invisible, loads its page.

        It is a plain Qt window, without web content: nothing of the loading is shown on screen.
        """
        t = self.theme
        lbl = QLabel(self._loading_text, None, Qt.WindowType.SplashScreen | Qt.WindowType.FramelessWindowHint)
        lbl.setStyleSheet(f"background-color: {t.get('panel', '#303030')}; color: {t.get('fg', '#f2f2f2')};"
                          f" border: 1px solid {t.get('line', '#4d4d4d')}; padding: 22px 44px; font-size: 16px;")
        lbl.adjustSize()
        parent = self.parentWidget()
        if parent is not None:
            c = parent.frameGeometry().center()
            lbl.move(c.x() - lbl.width() // 2, c.y() - lbl.height() // 2)
        lbl.show()
        self._splash = lbl

    def _hide_splash(self):
        lbl, self._splash = self._splash, None
        if lbl is not None:
            lbl.close()

    def _reveal_view(self):
        """Show the web page instead of the loading message (only once)."""
        if self.view is not None and not self.revealed:
            self.revealed = True
            log("page affichée")
            self._lay.setCurrentWidget(self.view)
            self._hide_splash()
            self.setWindowOpacity(1.0)       # the window was invisible during loading

    def _on_load_finished(self, ok=True):
        """Page loaded: apply the theme, then make it visible."""
        if ok is False:
            self._reveal_view()
            return
        log("page chargée")
        self._loaded = True
        self._apply_theme(True, reveal=True)

    def _apply_theme(self, ok=True, reveal=False):
        """Pass the theme colours to the page (`window.setTheme`)."""
        if ok is False:
            return
        try:
            self._paint_background()
            if not self._loaded:
                return                      # page not yet loaded: applied by _on_load_finished
            js = f"window.setTheme && window.setTheme({json.dumps(self.theme)})"
            if reveal:
                # Page shown only once the theme is applied (short delay to let the repaint happen).
                self.view.page().runJavaScript(js, lambda _r: QTimer.singleShot(80, self._reveal_view))
            else:
                self.view.page().runJavaScript(js)
        except RuntimeError:                # view destroyed during closing
            self._reveal_view()

    # -- downloads from the page
    def _on_download(self, req):
        name = req.downloadFileName() or "export"
        if os.path.splitext(name)[1].lower() in IMPORTED_EXTENSIONS:
            req.setDownloadDirectory(self._tmp)
            req.setDownloadFileName(name)
            req.isFinishedChanged.connect(lambda r=req: self._finished(r))
            req.accept()
            return
        home = QStandardPaths.writableLocation(QStandardPaths.StandardLocation.DocumentsLocation)
        path, _ = QFileDialog.getSaveFileName(self, "Enregistrer", os.path.join(home, name))
        if not path:
            req.cancel()
            return
        req.setDownloadDirectory(os.path.dirname(path))
        req.setDownloadFileName(os.path.basename(path))
        req.accept()

    def _finished(self, req):
        if not req.isFinished():
            return
        if req.state() != QWebEngineDownloadRequest.DownloadState.DownloadCompleted:
            return
        self.downloaded(os.path.join(req.downloadDirectory(), req.downloadFileName()))

    def downloaded(self, path):
        """SVG / DXF export ready: go back to the application.

        The Studio is only hidden and keeps its state, so it reopens at once.

        Args:
            path: Downloaded file.
        """
        self.hide()
        self.export_downloaded.emit(path)
