"""Central tabs of the window and bottom panel.

    tabs = MainTabs(window.main_tabs_view, window, splitter=window.center_v_splitter,
                    bottom_panel=window.bottom_panel, ...)
    tabs.show(window.tab_separation)
    tabs.toggle_current_fullscreen()

Role of MainTabs: show a tab (even hidden or in full screen), open the displayed tab in full screen, and remember
the position of the splitters (tabs / bottom panel, 2D preview / statistics). The bottom panel itself is
ui/app/bottom_panel.py.
"""
from PyQt6.QtCore import QObject, Qt
from PyQt6.QtWidgets import QDialog, QPushButton, QVBoxLayout

from laser_studio.core.preferences import ui_preferences
from laser_studio.i18n import tr
from laser_studio.ui.widgets import FullscreenWindow
from laser_studio.ui.app.header import ENGRAVING

# Hauteur de fenêtre (px) sous laquelle le panneau du bas n'est pas déplié d'office à la première visite de
# « Graver » : sur un petit écran, il prendrait la moitié de l'aperçu. Il s'ouvre toujours pour une alarme, une
# gravure lancée ou un clic sur la pastille du graveur (show_bottom_page).
BOTTOM_PANEL_MIN_WINDOW_HEIGHT = 850


class MainTabs(QObject):
    """Central tabs (`view`, QTabWidget) of the window `window`.

    - `splitter`: tabs / bottom panel splitter; `bottom_panel`: the panel (BottomPanel), whose expanded sizes are
      remembered;
    - `preview_splitter`: 2D preview / statistics splitter, whose position is remembered with that of `splitter`;
    - `vector_editor` and `png2svg`: tabs with a particular full screen (separate window, own title);
      `recenter_vector_editor()` recentres the canvas once the editor has moved.
    """

    def __init__(self, view, window, *, splitter, bottom_panel, preview_splitter,
                 vector_editor, recenter_vector_editor, png2svg, parent=None):
        super().__init__(parent)
        self.view = view
        self.window = window
        self.splitter = splitter
        self.bottom_panel = bottom_panel
        self.preview_splitter = preview_splitter
        self.vector_editor = vector_editor
        self._recenter_vector_editor = recenter_vector_editor
        self.png2svg = png2svg
        self._closable = ()
        self._removable = {}               # onglet -> on_close() : vrai si l'onglet peut être retiré
        self._header = None                # AppHeader : les étapes en boutons, à la place de la barre d'onglets
        self._bottom_tab = None            # seul onglet sous lequel le panneau du bas apparaît (None : tous)
        self._bottom_unfolded = False      # déplié la première fois que « Graver » s'affiche
        view.tabCloseRequested.connect(self._close_tab)

    # -- panneau du bas, sous un seul onglet

    def keep_bottom_panel_on(self, tab):
        """The bottom panel (engraver, G-Code, queue) only appears under the tab `tab` ("Graver").

        Args:
            tab: the only tab under which the bottom panel appears.
        """
        self._bottom_tab = tab
        self.view.currentChanged.connect(lambda _index: self._place_bottom_panel())
        self._place_bottom_panel()

    def _place_bottom_panel(self):
        shown = self.view.currentWidget() is self._bottom_tab
        self.bottom_panel.setVisible(shown)
        if shown and not self._bottom_unfolded:
            # Déplié par défaut, mais seulement une fois affiché : sa hauteur se règle sur celle de la fenêtre.
            self._bottom_unfolded = True
            if self.window.height() >= BOTTOM_PANEL_MIN_WINDOW_HEIGHT:
                self.bottom_panel.set_collapsed(False)

    def show_bottom_page(self, key):
        """Show the tab of the bottom panel, then the panel expanded on its page `key`: engraver pill, alarm,
        engraving launched, queue.

        Args:
            key: key of the page of the bottom panel.
        """
        if self._bottom_tab is not None:
            self.show(self._bottom_tab)
        self.bottom_panel.show_page(key)

    def toggle_bottom_panel(self, shown):
        """Ctrl+J: expand (`shown`) or collapse the panel; elsewhere than under its tab, show it expanded.

        Args:
            shown: True to expand the panel, False to collapse it.
        """
        if self._bottom_tab is not None and self.view.currentWidget() is not self._bottom_tab:
            self.show(self._bottom_tab)
            shown = True
        self.bottom_panel.set_collapsed(not shown)

    # -- étapes en boutons (en-tête de la fenêtre)

    def bind_header(self, header):
        """Replace the tab bar with the buttons of `header` (AppHeader): one per shown tab, with a cross for
        closable tabs; kept in agreement with the displayed tab, the order and the titles.

        Args:
            header: AppHeader whose step buttons replace the tab bar.
        """
        self._header = header
        self.view.tabBar().hide()
        header.step_requested.connect(self.show)
        header.close_requested.connect(lambda tab: self._close_tab(self.view.indexOf(tab)))
        self.view.currentChanged.connect(lambda _index: self._refresh_header())
        self.view.tabBar().tabMoved.connect(lambda _a, _b: self._refresh_header())
        self._refresh_header()

    def _refresh_header(self):
        if self._header is None:
            return
        view = self.view
        # Fermable : True (outil), ENGRAVING (onglet de gravure, ajouté par add_removable), False (étape).
        steps = [(view.widget(i), view.tabText(i),
                  ENGRAVING if view.widget(i) in self._removable else view.widget(i) in self._closable)
                 for i in range(view.count()) if view.isTabVisible(i)]
        steps.sort(key=lambda step: bool(step[2]))    # les étapes d'abord, puis les onglets ouverts en cours de route
        self._header.set_steps(steps, view.currentWidget())

    # -- onglets fermables (ouverts depuis le menu Outils)

    def set_closable(self, tabs):
        """Closing cross (as in VS Code) on the tabs `tabs` only; closing a tab hides it, the Tools menu reopens it
        (show).

        Args:
            tabs: tab widgets that get a closing cross.
        """
        self._closable = tuple(tabs)
        self.view.setTabsClosable(True)
        self.refresh_close_buttons()

    def refresh_close_buttons(self):
        """Remove the cross of the tabs which do not close (Qt puts one on each added tab)."""
        bar = self.view.tabBar()
        for index in range(self.view.count()):
            widget = self.view.widget(index)
            if widget not in self._closable and widget not in self._removable:
                bar.setTabButton(index, bar.ButtonPosition.RightSide, None)
        self._refresh_header()

    def _close_tab(self, index):
        widget = self.view.widget(index)
        if widget in self._closable:
            self.view.setTabVisible(index, False)
        elif widget in self._removable and self._removable[widget]():
            del self._removable[widget]
            self.view.removeTab(index)
            widget.deleteLater()
        self._refresh_header()

    # -- onglets ajoutés en cours de route (suivi d'une gravure)

    def close(self, tab):
        """Close `tab` as its cross does (on_close of add_removable decides); True if it is removed.

        Args:
            tab: tab widget to close.

        Returns:
            True if it is no longer in the tabs.
        """
        index = self.view.indexOf(tab)
        if index != -1:
            self._close_tab(index)
        return self.view.indexOf(tab) == -1

    def add_removable(self, tab, title, on_close):
        """Add the tab `tab` (at the end, with a cross) and show it; the cross calls `on_close()`, and the tab is
        only removed if it returns true.

        Args:
            tab: widget to add and show.
            title: tab title.
            on_close: function called by the cross, returning True to let the tab be removed.
        """
        self._removable[tab] = on_close
        self.view.setTabsClosable(True)
        self.view.addTab(tab, title)
        self.refresh_close_buttons()
        self.show(tab)

    def set_title(self, tab, title):
        """Set the title of the tab.

        Args:
            tab: tab widget, ignored if it is not in the tabs.
            title: new title.
        """
        index = self.view.indexOf(tab)
        if index != -1:
            self.view.setTabText(index, title)
            self._refresh_header()

    # -- afficher un onglet

    def show(self, tab):
        """Show the tab `tab`, made visible if it was hidden. If it is open in full screen (taken out of the tabs),
        its window is brought to the front.

        Args:
            tab: tab widget to show, or to bring to the front if it is in full screen.
        """
        index = self.view.indexOf(tab)
        if index != -1:
            self.view.setTabVisible(index, True)
            self.view.setCurrentWidget(tab)
            self._refresh_header()
        else:
            tab.window().raise_()
            tab.window().activateWindow()

    # -- plein écran

    def toggle_current_fullscreen(self):
        """Full screen of the displayed tab ("Full screen" button of the toolbar, F11).

        The vector editor keeps its own window (open_vector_editor_fullscreen), vectorization its title; the
        other tabs go through the common window, with the title of the tab.
        """
        tab = self.view.currentWidget()
        if tab is None:
            return
        if tab is self.vector_editor:
            self.open_vector_editor_fullscreen()
        elif tab is self.png2svg:
            self.open_fullscreen(tab, tr("png2svg.fullscreen_title"), tr("png2svg.close_fullscreen"),
                                 tr("png2svg.tab_title"))
        else:
            title = self.view.tabText(self.view.indexOf(tab))
            self.open_fullscreen(tab, title, tr("vector.close_fullscreen"), title)

    def open_fullscreen(self, tab, window_title, close_text, tab_title, on_restored=None):
        """Take `tab` out of the tabs into a FullscreenWindow, and put it back at the same place when it closes
        (then call `on_restored`). No effect if the tab is already in full screen.

        Args:
            tab: tab widget to take out.
            window_title: title of the full screen window.
            close_text: text of its closing button.
            tab_title: title given back to the tab on return.
            on_restored: function called once the tab is back, or None.
        """
        index = self.view.indexOf(tab)
        if index == -1:
            return
        fullscreen = FullscreenWindow(self.window, tab, window_title, close_text)

        def restore():
            self.view.insertTab(index, tab, tab_title)
            self.view.setCurrentWidget(tab)
            tab.setVisible(True)
            tab.updateGeometry()
            self.view.update()
            self.window.update()
            self.window.repaint()
            self.refresh_close_buttons()
            if on_restored is not None:
                on_restored()

        fullscreen.content_released.connect(restore)
        fullscreen.show_maximized()

    def open_vector_editor_fullscreen(self):
        """Open the vector editor (text/shapes/SVG) in a separate, maximized window, to work more comfortably.
        Closing this window (dedicated button, Esc, or the cross) puts the editor back at its normal place in the
        tab.
        """
        tab = self.vector_editor
        idx = self.view.indexOf(tab)
        if idx == -1:
            return  # déjà sorti (fenêtre plein écran probablement déjà ouverte)

        dialog = QDialog(self.window)
        # Fenêtre indépendante à part entière (pas une simple boîte de
        # dialogue) : ça lui donne les boutons minimiser/agrandir/fermer
        # standards de Windows et un vrai comportement plein écran.
        dialog.setWindowFlags(Qt.WindowType.Window)
        dialog.setWindowTitle(tr("vector.fullscreen_title"))

        dlg_layout = QVBoxLayout(dialog)
        dlg_layout.setContentsMargins(4, 4, 4, 4)

        btn_close_fullscreen = QPushButton(tr("vector.close_fullscreen"))
        btn_close_fullscreen.setProperty("role", "primary")       # couleurs du thème (theme.py)
        btn_close_fullscreen.clicked.connect(dialog.close)
        dlg_layout.addWidget(btn_close_fullscreen)

        dlg_layout.addWidget(tab)
        tab.setVisible(True)

        def restore(_result=None):
            dlg_layout.removeWidget(tab)
            tab.setParent(None)
            self.view.insertTab(idx, tab, tr("ui.tab_vector_editor"))
            self.view.setCurrentWidget(tab)
            tab.setVisible(True)
            self.refresh_close_buttons()
            self._recenter_vector_editor()

        dialog.finished.connect(restore)
        dialog.show()
        dialog.setWindowState(Qt.WindowState.WindowMaximized)
        # Recentre la vue sur le contenu une fois la fenêtre maximisée.
        self._recenter_vector_editor()

    # -- panneau du bas et séparateurs

    def save_splitter_sizes(self, *_args):
        """Remember the position of the splitters.

        Args:
            _args: ignored arguments of the connected signals.
        """
        prefs = ui_preferences()
        if self.bottom_panel.is_collapsed():
            sizes = self.bottom_panel.expanded_sizes
        else:
            sizes = self.splitter.sizes()
        if sizes and all(v > 0 for v in sizes):
            prefs.set("center_v_splitter_sizes", sizes)
        # Aperçu 2D / colonne de droite (position du job, statistiques) : un côté peut être replié.
        sizes = self.preview_splitter.sizes()
        if sum(sizes) > 0:
            prefs.set("preview_2d_side_sizes", sizes)

    def load_splitter_sizes(self):
        """Restore the position of the splitters."""
        prefs = ui_preferences()
        # Tailles de l'ancienne colonne de gauche, supprimée : plus utilisées.
        prefs.remove("main_splitter_sizes")
        prefs.remove("left_v_splitter_sizes")
        center_v_sizes = prefs.get("center_v_splitter_sizes")
        if center_v_sizes:
            try:
                loaded_sizes = [int(s) for s in center_v_sizes]
                if all(v > 0 for v in loaded_sizes):
                    self.bottom_panel.expanded_sizes = loaded_sizes
                    if not self.bottom_panel.is_collapsed():
                        self.splitter.setSizes(loaded_sizes)
            except (TypeError, ValueError):
                pass
        # Moitié / moitié d'une version précédente : remplacé par la colonne étroite par défaut.
        prefs.remove("preview_2d_splitter_sizes")
        preview_sizes = prefs.get("preview_2d_side_sizes")
        if preview_sizes:
            try:
                loaded_sizes = [int(s) for s in preview_sizes]
                if len(loaded_sizes) == 2 and min(loaded_sizes) >= 0 and sum(loaded_sizes) > 0:
                    self.preview_splitter.setSizes(loaded_sizes)
            except (TypeError, ValueError):
                pass
