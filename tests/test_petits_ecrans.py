"""Petits écrans : la vraie fenêtre et ses dialogues tiennent sur un portable 15" à 150 % (1280 × 672 pixels logiques
de surface utile) et sur un 1366 × 768 (1366 × 728).

L'écran simulé doit être déclaré avant la QApplication (QT_QPA_PLATFORM=offscreen:configfile=…) : chaque surface
est vérifiée dans son propre processus, avec ses préférences en mémoire et un dossier XDG jetable. On y vérifie :
  - la fenêtre principale (agrandie : la surface moins une barre de titre de 31 px) et les dialogues Paramètres,
    Recadrer, À propos et Texte : taille minimale et taille d'ouverture dans l'écran, barre de titre comprise,
    boutons de validation au-dessus du bord ;
  - le bouton « » » des barres d'outils dessiné quand des boutons sont rangés dessous ;
  - avec le graveur simulé connecté et les trois outils du menu Outils ouverts, l'arrêt d'urgence entier dans
    l'écran.
"""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SURFACES = ((1280, 672, 1.5), (1366, 728, 1.0))

CHILD = r"""
import json, os, sys, tempfile, time
from unittest import mock
sys.path.insert(0, {src!r})
W, H = {width}, {height}
TITLE = 31
from PyQt6.QtWidgets import QApplication, QDialog, QDialogButtonBox, QMessageBox, QToolBar, QToolButton
app = QApplication([])
from laser_studio.core import preferences
memory = preferences.in_memory()
memory.__enter__()
from laser_studio.ui.fonts import load_bundled_fonts
load_bundled_fonts()
from laser_studio.ui.app.theme import apply_app_theme
apply_app_theme(app, "new_dusk")
for name in ("information", "warning", "question", "critical"):
    mock.patch.object(QMessageBox, name, return_value=QMessageBox.StandardButton.Yes).start()
mock.patch.object(QDialog, "exec", return_value=0).start()
mock.patch("laser_studio.controllers.project.get_autosave_dir", return_value=tempfile.mkdtemp()).start()
from laser_studio.ui.app import main_window
problems = []


def pump(seconds=0.3):
    end = time.monotonic() + seconds
    while True:
        app.processEvents()
        if time.monotonic() >= end:
            break
        time.sleep(0.01)


def check(name, w):
    m = w.minimumSizeHint().expandedTo(w.minimumSize())
    if m.width() > W or m.height() + TITLE > H:
        problems.append(f"{{name}} : minimum {{m.width()}} x {{m.height() + TITLE}}")
    if w.width() > W or w.height() + TITLE > H:
        problems.append(f"{{name}} : ouverte à {{w.width()}} x {{w.height() + TITLE}}")
    top = 0 if w.isMaximized() or name == "main" else max(0, w.frameGeometry().y())
    for box in w.findChildren(QDialogButtonBox):
        if box.isVisible():
            bottom = top + TITLE + box.mapTo(w, box.rect().bottomLeft()).y()
            if bottom > H:
                problems.append(f"{{name}} : boutons sous le bord ({{bottom}} > {{H}})")
    for bar in w.findChildren(QToolBar):
        ext = [b for b in bar.findChildren(QToolButton) if b.objectName() == "qt_toolbar_ext_button"]
        if bar.isVisible() and ext and ext[0].isVisible():
            image = ext[0].grab().toImage()
            if len({{image.pixel(x, y) for x in range(image.width()) for y in range(image.height())}}) <= 1:
                problems.append(f"{{name}} : bouton « » » de {{bar.objectName()}} invisible")


win = main_window.FullLaserStudio()
win.setGeometry(0, TITLE, W, H - TITLE)
win.show()
win.tabs.show(win.tab_vector_editor)
pump(1.0)
check("main", win)

# Un texte choisi (la barre d'édition la plus longue) : aucun bouton du rail ni de la barre d'édition rangé hors de
# vue (densité compacte, barre d'édition en icônes seules), l'indice de l'outil dans la barre d'état.
from laser_studio.models.vector_objects import TextObject
label = TextObject("Essai", font_family="Rubik", size_mm=10, layer_id=win.layer_manager.engrave_layer().id)
win.vector_document.add(label)
win.vector_canvas.select_objects([label])
pump(0.8)
tab = win.tab_vector_editor
for bar in (tab.create_toolbar, tab.edit_toolbar):
    hidden = [a.text() for a in bar.actions() if a.isVisible() and not a.isSeparator()
              and (bar.widgetForAction(a) is None or not bar.widgetForAction(a).isVisible())]
    if hidden:
        problems.append(f"{{bar.objectName()}} : rangés sous « » » : {{hidden}}")
if not win.statusBar().hint_label.isVisible() or tab.hint_label.isVisible():
    problems.append("indice de l'outil pas dans la barre d'état")
# Colonne de droite de Préparer resserrée, colonnes d'icônes de la liste des objets à la largeur de leur icône.
from laser_studio.ui.vector_editor.tab import NARROW_SIDE_WIDTH
from PyQt6.QtCore import Qt
from PyQt6.QtTest import QTest
if tab.side_drawer.content.width() > NARROW_SIDE_WIDTH:
    problems.append(f"colonne de droite de Préparer à {{tab.side_drawer.content.width()}} px")
# Tiroir : Ctrl+B replie la colonne, le canevas s'élargit ; Ctrl+B la rend à sa largeur.
width, column = win.vector_canvas.viewport().width(), tab.side_drawer.content.width()
win.activateWindow()
QTest.keyClick(win.vector_canvas.viewport(), Qt.Key.Key_B, Qt.KeyboardModifier.ControlModifier)
pump(0.4)
if not tab.side_drawer.is_folded() or win.vector_canvas.viewport().width() < width + column - 40:
    problems.append("Ctrl+B ne replie pas la colonne de Préparer")
QTest.keyClick(win.vector_canvas.viewport(), Qt.Key.Key_B, Qt.KeyboardModifier.ControlModifier)
pump(0.4)
if tab.side_drawer.is_folded() or abs(tab.side_drawer.content.width() - column) > 2:
    problems.append("Ctrl+B ne rend pas la colonne de Préparer")
tree = tab.objects_panel.tree
if tree.header().sectionSize(0) > tree.sizeHintForColumn(0):
    problems.append("colonne de l'œil plus large que son icône")
# Menus derrière ☰ : la barre de menus ne prend plus de place, ses raccourcis marchent toujours.
if win.menuBar().height() != 0 or not win.header.menu_button.isVisible():
    problems.append("barre de menus pas repliée derrière ☰")
if [a.text() for a in win.header.menu_button.menu().actions()] != [a.text() for a in win.menuBar().actions()]:
    problems.append("le menu ☰ ne donne pas les menus de la fenêtre")
from PyQt6.QtWidgets import QMenu
win.activateWindow()
pump(0.2)
shortcut = next(a for menu in win.menuBar().findChildren(QMenu) for a in menu.actions()
                if a.shortcut().toString() == "F5")
fired = []
shortcut.triggered.connect(lambda: fired.append(True))
QTest.keyClick(win.vector_canvas.viewport(), Qt.Key.Key_F5)
end = time.monotonic() + 30
while (not fired or win.job.running) and time.monotonic() < end:
    pump(0.1)
if not fired:
    problems.append("F5 (menu Job) ne marche plus, barre de menus repliée")
# Alt + la lettre soulignée du premier menu l'ouvre, barre repliée (lettre lue dans le titre : toutes les langues).
first = win.menuBar().actions()[0]
letter = first.text()[first.text().index("&") + 1]
key = getattr(Qt.Key, f"Key_{{letter.upper()}}")
QTest.keyClick(win.vector_canvas.viewport(), key, Qt.KeyboardModifier.AltModifier)
pump(0.3)
if not first.menu().isVisible():
    problems.append(f"Alt+{{letter}} n'ouvre pas le premier menu, barre de menus repliée")
first.menu().close()
pump(0.2)

win.window_controller.show_settings_window("machine_params")
pump(0.5)
settings = win.window_controller.forms._settings_windows["settings"]
check("settings", settings)
settings.close()

from PIL import Image
from laser_studio.ui.vector_editor.image.crop_dialog import CropDialog
from laser_studio.ui.about import AboutDialog
from laser_studio.ui.vector_editor.text_dialog import TextInsertDialog
text = TextObject("Essai", font_family="Rubik", size_mm=10, layer_id=win.layer_manager.engrave_layer().id)
for name, make in (("crop", lambda: CropDialog(Image.new("RGB", (800, 600)), None, 0.1, win)),
                   ("about", lambda: AboutDialog(win)),
                   ("text", lambda: TextInsertDialog(win.layer_manager, text_obj=text, parent=win,
                                                     on_preview=lambda: None))):
    dialog = make()
    dialog.show()
    pump(0.5)
    check(name, dialog)
    dialog.close()

from laser_common.grbl.simulator import SIMULATED_PORT
win.engraver.refresh_ports()
ports = win.machine_panel.connection_panel.ports_combo
ports.setCurrentIndex(next(i for i in range(ports.count()) if SIMULATED_PORT in ports.itemText(i)))
win.engraver.toggle_connection()
end = time.monotonic() + 30
while not win.connection.is_connected() and time.monotonic() < end:
    pump(0.1)
if not win.connection.is_connected():
    problems.append("graveur simulé pas connecté")
for tab in (win.tab_relief, win.tab_png2svg, win.tab_separation):
    win.tabs.show(tab)
    pump(0.3)
win.tabs.show(win.tab_vector_editor)
pump(0.8)
button = win.header.emergency_button
right = button.mapTo(win, button.rect().topRight()).x()
if not button.isVisible() or right >= W or win.width() > W or button.width() < button.sizeHint().width():
    problems.append(f"arrêt d'urgence pas entier : bord droit {{right}}, fenêtre {{win.width()}} pour {{W}}")
win.connection.shutdown()
print("PROBLEMS " + json.dumps(problems, ensure_ascii=False))
sys.stdout.flush()
os._exit(0)          # sans le nettoyage de PyQt à la sortie : seul le résultat compte ici
"""


class SmallScreenTests(unittest.TestCase):
    def test_windows_fit_small_screens(self):
        try:
            import PyQt6.QtWidgets  # noqa: F401
            import PIL  # noqa: F401
        except ImportError:
            self.skipTest("environnement : PyQt6 ou Pillow absent")
        for width, height, ratio in SURFACES:
            with self.subTest(surface=f"{width}x{height}"), tempfile.TemporaryDirectory() as folder:
                screen = os.path.join(folder, "screen.json")
                with open(screen, "w", encoding="utf-8") as f:
                    json.dump({"screens": [{"name": "s", "x": 0, "y": 0, "width": width, "height": height,
                                            "logicalDpi": 96, "logicalBaseDpi": 96, "dpr": ratio}]}, f)
                env = {**os.environ, "QT_QPA_PLATFORM": f"offscreen:configfile={screen}",
                       "LASER_STUDIO_SIMULATION": "1", "XDG_CONFIG_HOME": os.path.join(folder, "c"),
                       "XDG_DATA_HOME": os.path.join(folder, "d"), "XDG_CACHE_HOME": os.path.join(folder, "k")}
                script = CHILD.format(src=os.path.join(REPO, "src"), width=width, height=height)
                result = subprocess.run([sys.executable, "-c", script], capture_output=True, text=True,
                                        timeout=300, env=env, cwd=folder)
                lines = [line for line in result.stdout.splitlines() if line.startswith("PROBLEMS ")]
                self.assertTrue(lines, result.stderr[-3000:])
                self.assertEqual(json.loads(lines[-1][len("PROBLEMS "):]), [])


class SmallScreenPartsTests(unittest.TestCase):
    """Les pièces, sans la fenêtre : outils regroupés dans l'en-tête, panneau du bas replié sur une fenêtre basse."""

    @classmethod
    def setUpClass(cls):
        try:
            sys.path.insert(0, os.path.join(REPO, "src"))
            from PyQt6.QtWidgets import QApplication
        except ImportError:
            raise unittest.SkipTest("environnement : PyQt6 absent") from None
        cls.app = QApplication.instance() or QApplication([])

    def test_open_tools_are_grouped_behind_one_button(self):
        """Un outil ouvert : son bouton et sa croix. Dès deux : un seul « Outils (N) ▾ » dont le menu les ouvre."""
        from PyQt6.QtWidgets import QTabWidget, QWidget
        from laser_studio.i18n import tr
        from laser_studio.ui.app.header import AppHeader
        from laser_studio.ui.app.tabs import MainTabs
        view, header = QTabWidget(), AppHeader()
        self.addCleanup(view.deleteLater)
        self.addCleanup(header.deleteLater)
        tabs = MainTabs(view, QWidget(), splitter=None, bottom_panel=None, preview_splitter=None,
                        vector_editor=None, recenter_vector_editor=None, png2svg=None)
        editor, relief, vectorize = QWidget(), QWidget(), QWidget()
        for tab, title in ((editor, "Edit"), (relief, "Relief"), (vectorize, "Vectorize")):
            view.addTab(tab, title)
        view.setTabVisible(2, False)
        tabs.bind_header(header)
        tabs.set_closable((relief, vectorize))
        self.assertIsNone(header.tools_button)
        self.assertEqual(header.buttons[relief].text(), "Relief")
        tabs.show(vectorize)
        grouped = header.tools_button
        self.assertEqual(grouped.text(), tr("header.tools").format(count=2) + " ▾")
        self.assertIs(header.buttons[relief], grouped)
        self.assertTrue(grouped.isChecked())                                  # l'outil affiché en fait partie
        tabs.show(editor)
        header.tools_button.menu().actions()[0].trigger()
        self.assertIs(view.currentWidget(), relief)
        header.close_requested.emit(relief)                                   # la croix : celui affiché
        self.assertIsNone(header.tools_button)
        self.assertEqual(list(header.buttons), [editor, vectorize])

    def test_the_tool_hint_gives_way_to_messages_in_the_status_bar(self):
        """Indice de l'outil dans la barre d'état : une ligne raccourcie, entière en infobulle ; un message passe
        devant, l'indice revient quand il s'efface."""
        from PyQt6.QtWidgets import QMainWindow
        from laser_studio.ui.statusbar.status_bar import StatusBar
        window = QMainWindow()
        self.addCleanup(window.deleteLater)
        bar = StatusBar(window)
        window.setStatusBar(bar)
        window.resize(400, 300)
        window.show()
        hint = "Click: select · " * 20
        bar.set_hint(hint)
        self.app.processEvents()
        self.assertTrue(bar.hint_label.isVisible())
        self.assertEqual(bar.hint_label.toolTip(), hint)
        self.assertTrue(bar.hint_label.text().endswith("…"))
        bar.show_info("Saved")
        self.assertFalse(bar.hint_label.isVisible())
        bar.show_info("")
        self.assertTrue(bar.hint_label.isVisible())
        bar.set_hint("")
        self.assertFalse(bar.hint_label.isVisible())

    def test_side_drawer_folds_to_a_strip_and_remembers_it(self):
        """Tiroir : replié, seule la bande reste ; déplié, la colonne reprend sa largeur ; l'état est retenu."""
        from PyQt6.QtWidgets import QLabel, QSplitter
        from laser_studio.core import preferences
        from laser_studio.ui.widgets.side_drawer import STRIP_WIDTH, SideDrawer
        with preferences.in_memory():
            splitter = QSplitter()
            self.addCleanup(splitter.deleteLater)
            splitter.addWidget(QLabel("canvas"))
            drawer = SideDrawer(QLabel("column"), "test")
            splitter.addWidget(drawer)
            splitter.resize(1000, 400)
            splitter.setSizes([700, 300])
            splitter.show()
            self.app.processEvents()
            drawer.button.click()
            self.app.processEvents()
            self.assertTrue(drawer.is_folded())
            self.assertEqual(splitter.sizes()[1], STRIP_WIDTH)
            self.assertTrue(SideDrawer(QLabel(), "test").is_folded())               # retenu
            drawer.toggle()
            self.app.processEvents()
            self.assertFalse(drawer.is_folded())
            self.assertAlmostEqual(splitter.sizes()[1], 300, delta=2)

    def test_bottom_panel_stays_folded_on_a_short_window(self):
        """Première visite de « Graver » : panneau du bas déplié d'office, sauf si la fenêtre est trop basse."""
        from PyQt6.QtWidgets import QTabWidget, QWidget
        from laser_studio.ui.app.tabs import BOTTOM_PANEL_MIN_WINDOW_HEIGHT, MainTabs
        for height, unfolded in ((BOTTOM_PANEL_MIN_WINDOW_HEIGHT - 1, False), (BOTTOM_PANEL_MIN_WINDOW_HEIGHT, True)):
            with self.subTest(height=height):
                view, window, panel = QTabWidget(), QWidget(), mock.Mock()
                self.addCleanup(view.deleteLater)
                self.addCleanup(window.deleteLater)
                window.resize(1280, height)
                engrave = QWidget()
                view.addTab(QWidget(), "Edit")
                view.addTab(engrave, "Engrave")
                tabs = MainTabs(view, window, splitter=None, bottom_panel=panel, preview_splitter=None,
                                vector_editor=None, recenter_vector_editor=None, png2svg=None)
                tabs.keep_bottom_panel_on(engrave)
                view.setCurrentWidget(engrave)
                self.assertEqual(mock.call(False) in panel.set_collapsed.call_args_list, unfolded)


if __name__ == "__main__":
    unittest.main()
